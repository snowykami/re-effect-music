"""REM MIDI 体检、精确换时导出与对照工具。"""

from __future__ import annotations

import argparse
import bisect
import json
from collections import defaultdict
from pathlib import Path

import mido

NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
STAGE_MIN_PITCH = 24  # C1
STAGE_MAX_PITCH = 95  # B6


def pitch_name(pitch: int) -> str:
    octave = pitch // 12 - 1
    return f"{NOTE_NAMES[pitch % 12]}{octave}"


def fmt_sec(sec: float) -> str:
    sign = "-" if sec < 0 else ""
    sec = abs(sec)
    mins, rem = divmod(sec, 60.0)
    return f"{sign}{int(mins):02d}:{rem:06.3f}"


class TempoMap:
    """将 MIDI 绝对 tick 精确换算为秒（微秒级无累计漂移）。"""

    def __init__(self, mid: mido.MidiFile):
        self.ppq = mid.ticks_per_beat
        events: list[tuple[int, int]] = []
        for track in mid.tracks:
            tick = 0
            for msg in track:
                tick += msg.time
                if msg.type == "set_tempo":
                    events.append((tick, msg.tempo))
        events.sort(key=lambda item: item[0])

        # 合并同 tick 的速度事件（保留最后一条）
        merged: list[tuple[int, int]] = [(0, 500_000)]
        for tick, tempo in events:
            if tick == merged[-1][0]:
                merged[-1] = (tick, tempo)
            else:
                merged.append((tick, tempo))

        self.ticks: list[int] = []
        self.tempos: list[int] = []
        self.cum_us: list[float] = []
        elapsed_us = 0.0
        for i, (tick, tempo) in enumerate(merged):
            if i > 0:
                dt = tick - merged[i - 1][0]
                elapsed_us += dt * merged[i - 1][1] / self.ppq
            self.ticks.append(tick)
            self.tempos.append(tempo)
            self.cum_us.append(elapsed_us)

    def tick_to_seconds(self, tick: int) -> float:
        idx = bisect.bisect_right(self.ticks, tick) - 1
        if idx < 0:
            idx = 0
        dt = tick - self.ticks[idx]
        us = self.cum_us[idx] + dt * self.tempos[idx] / self.ppq
        return us / 1_000_000.0

    def changes(self) -> list[dict]:
        return [
            {
                "tick": t,
                "time_s": round(u / 1_000_000.0, 4),
                "bpm": round(60_000_000.0 / tempo, 2),
                "tempo_us": tempo,
            }
            for t, tempo, u in zip(self.ticks, self.tempos, self.cum_us)
        ]


def analyze_midi(path: Path) -> tuple[dict, list[dict]]:
    mid = mido.MidiFile(path)
    tmap = TempoMap(mid)
    time_sigs = []
    key_sigs = []
    markers = []
    lyrics = []
    all_notes: list[dict] = []
    track_reports = []
    warnings: list[str] = []

    for idx, track in enumerate(mid.tracks):
        tick = 0
        name = ""
        channels: set[int] = set()
        programs: dict[int, list[int]] = defaultdict(list)
        active: dict[tuple[int, int], list[tuple[int, int]]] = defaultdict(list)
        track_notes: list[dict] = []
        cc64 = 0
        pitchwheel = 0

        for msg in track:
            tick += msg.time
            if msg.is_meta:
                if msg.type == "track_name" and not name:
                    name = msg.name.strip()
                elif msg.type == "time_signature":
                    time_sigs.append(
                        {
                            "tick": tick,
                            "time_s": round(tmap.tick_to_seconds(tick), 3),
                            "sig": f"{msg.numerator}/{msg.denominator}",
                        }
                    )
                elif msg.type == "key_signature":
                    key_sigs.append(
                        {
                            "tick": tick,
                            "time_s": round(tmap.tick_to_seconds(tick), 3),
                            "key": msg.key,
                        }
                    )
                elif msg.type == "marker":
                    markers.append({"tick": tick, "time_s": round(tmap.tick_to_seconds(tick), 3), "text": msg.text})
                elif msg.type == "lyrics":
                    lyrics.append({"tick": tick, "time_s": round(tmap.tick_to_seconds(tick), 3), "text": msg.text})
                continue

            if hasattr(msg, "channel"):
                ch = msg.channel
                if msg.type == "program_change":
                    if msg.program not in programs[ch]:
                        programs[ch].append(msg.program)
                elif msg.type == "control_change" and msg.control == 64:
                    cc64 += 1
                elif msg.type == "pitchwheel":
                    pitchwheel += 1
                elif msg.type == "note_on" and msg.velocity > 0:
                    channels.add(ch)
                    active[(ch, msg.note)].append((tick, msg.velocity))
                elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                    stack = active.get((ch, msg.note))
                    if stack:
                        s_tick, vel = stack.pop(0)
                        s_sec = tmap.tick_to_seconds(s_tick)
                        e_sec = tmap.tick_to_seconds(tick)
                        note_ev = {
                            "track": idx,
                            "channel": ch,
                            "pitch": msg.note,
                            "note": pitch_name(msg.note),
                            "velocity": vel,
                            "start_tick": s_tick,
                            "duration_ticks": max(0, tick - s_tick),
                            "start_s": round(s_sec, 6),
                            "end_s": round(e_sec, 6),
                            "duration_s": round(max(0.0, e_sec - s_sec), 6),
                        }
                        track_notes.append(note_ev)
                        all_notes.append(note_ev)

        # 未闭合音符收尾
        unclosed = 0
        for (ch, pitch), stack in active.items():
            for s_tick, vel in stack:
                unclosed += 1
                s_sec = tmap.tick_to_seconds(s_tick)
                e_sec = tmap.tick_to_seconds(tick)
                note_ev = {
                    "track": idx,
                    "channel": ch,
                    "pitch": pitch,
                    "note": pitch_name(pitch),
                    "velocity": vel,
                    "start_tick": s_tick,
                    "duration_ticks": max(0, tick - s_tick),
                    "start_s": round(s_sec, 6),
                    "end_s": round(e_sec, 6),
                    "duration_s": round(max(0.0, e_sec - s_sec), 6),
                }
                track_notes.append(note_ev)
                all_notes.append(note_ev)

        # 计算并发度与统计
        pitches = [n["pitch"] for n in track_notes]
        durs = [n["duration_s"] for n in track_notes]
        short_notes = sum(1 for d in durs if d < 0.025)
        out_stage = sum(1 for p in pitches if p < STAGE_MIN_PITCH or p > STAGE_MAX_PITCH)

        max_poly = 0
        if track_notes:
            sweep = []
            for n in track_notes:
                sweep.append((n["start_tick"], 1))
                sweep.append((n["start_tick"] + max(1, n["duration_ticks"]), -1))
            sweep.sort(key=lambda item: (item[0], item[1]))
            cur = 0
            for _, delta in sweep:
                cur += delta
                if cur > max_poly:
                    max_poly = cur

        track_reports.append(
            {
                "index": idx,
                "name": name,
                "channels": sorted(channels),
                "programs": {str(k): v for k, v in sorted(programs.items())},
                "note_count": len(track_notes),
                "min_pitch": min(pitches) if pitches else None,
                "max_pitch": max(pitches) if pitches else None,
                "pitch_range": f"{pitch_name(min(pitches))}–{pitch_name(max(pitches))}" if pitches else "-",
                "max_polyphony": max_poly,
                "first_s": round(min(n["start_s"] for n in track_notes), 3) if track_notes else None,
                "last_s": round(max(n["end_s"] for n in track_notes), 3) if track_notes else None,
                "short_notes_lt25ms": short_notes,
                "out_of_6oct_stage": out_stage,
                "cc64_events": cc64,
                "pitchwheel_events": pitchwheel,
                "unclosed_notes": unclosed,
            }
        )

        if len(channels) > 1:
            warnings.append(f"轨道 #{idx}（{name or '未命名'}）包含多个发音通道 {sorted(channels)}，分轨时需按通道拆分")
        if short_notes > 0:
            warnings.append(f"轨道 #{idx} 存在 {short_notes} 个 <25ms 的极短碎音，需排查转录伪影或重音重叠")
        if out_stage > 0:
            warnings.append(f"轨道 #{idx} 有 {out_stage} 个音符超出 6 八度琴台音域（C1–B6 / 24–95）")
        if unclosed > 0:
            warnings.append(f"轨道 #{idx} 有 {unclosed} 个未闭合的 note_on 事件")

    all_notes.sort(key=lambda n: (n["start_s"], n["track"], n["pitch"]))
    all_pitches = [n["pitch"] for n in all_notes]
    if all_pitches:
        span = max(all_pitches) - min(all_pitches)
        black_notes = sum(1 for p in all_pitches if (p % 12) in (1, 3, 6, 8, 10))
        if span <= 24 and black_notes == 0 and len(all_pitches) >= 30:
            warnings.append("全曲跨度 <= 2 个八度且完全无黑键，疑似“原琴/光遇/简易版”限键谱，请核对原调")

    tempo_changes = tmap.changes()
    if mid.ticks_per_beat == 1000 and len(tempo_changes) == 1 and tempo_changes[0]["tempo_us"] == 1_000_000:
        warnings.append("检测到 1000 PPQ + 60 BPM（1 tick = 1 ms），此文件应为按录音绝对毫秒对齐后的演出谱，而非原始记谱")

    duration_s = round(max((n["end_s"] for n in all_notes), default=mid.length), 3)
    summary = {
        "path": str(path),
        "type": mid.type,
        "ticks_per_beat": mid.ticks_per_beat,
        "duration_s": duration_s,
        "total_tracks": len(mid.tracks),
        "sounding_tracks": sum(1 for tr in track_reports if tr["note_count"] > 0),
        "total_notes": len(all_notes),
        "tempo_changes": tempo_changes,
        "time_signatures": time_sigs,
        "key_signatures": key_sigs,
        "marker_count": len(markers),
        "lyric_event_count": len(lyrics),
        "tracks": track_reports,
        "warnings": warnings,
    }
    return summary, all_notes


def compare_midis(sum_a: dict, notes_a: list[dict], sum_b: dict, notes_b: list[dict]) -> dict:
    first_a = notes_a[0]["start_s"] if notes_a else None
    first_b = notes_b[0]["start_s"] if notes_b else None
    last_a = notes_a[-1]["end_s"] if notes_a else None
    last_b = notes_b[-1]["end_s"] if notes_b else None

    # 抽样对比首、25%、50%、75%、末音的起音偏移（仅当音符数相近时有参考价值）
    anchors = []
    if notes_a and notes_b:
        for frac in (0.0, 0.25, 0.5, 0.75, 0.99):
            ia = min(len(notes_a) - 1, int(len(notes_a) * frac))
            ib = min(len(notes_b) - 1, int(len(notes_b) * frac))
            anchors.append(
                {
                    "percentile": f"{int(frac * 100)}%",
                    "a_s": round(notes_a[ia]["start_s"], 3),
                    "b_s": round(notes_b[ib]["start_s"], 3),
                    "delta_s": round(notes_b[ib]["start_s"] - notes_a[ia]["start_s"], 3),
                }
            )
    return {
        "a_notes": sum_a["total_notes"],
        "b_notes": sum_b["total_notes"],
        "note_diff": sum_b["total_notes"] - sum_a["total_notes"],
        "a_duration_s": sum_a["duration_s"],
        "b_duration_s": sum_b["duration_s"],
        "duration_diff_s": round(sum_b["duration_s"] - sum_a["duration_s"], 3),
        "first_onset_delta_s": round(first_b - first_a, 3) if first_a is not None and first_b is not None else None,
        "last_end_delta_s": round(last_b - last_a, 3) if last_a is not None and last_b is not None else None,
        "anchors": anchors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="REM MIDI 体检、精确换时导出与对照工具")
    parser.add_argument("path", type=Path, help="MIDI 文件路径 (.mid)")
    parser.add_argument("--compare", type=Path, default=None, help="与另一份 MIDI 对照时长/音符数/起音漂移")
    parser.add_argument("--tracks", default="", help="导出 JSON 时仅保留指定轨道号（逗号分隔，如 0,1）")
    parser.add_argument("--export-json", type=Path, default=None, help="导出按精确秒数换算后的音符事件 JSON")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出体检报告")
    args = parser.parse_args()

    summary, notes = analyze_midi(args.path)
    cmp_report = None
    if args.compare:
        sum_b, notes_b = analyze_midi(args.compare)
        cmp_report = compare_midis(summary, notes, sum_b, notes_b)

    if args.export_json:
        selected = {int(x) for x in args.tracks.split(",") if x.strip()} if args.tracks else None
        filtered = [n for n in notes if selected is None or n["track"] in selected]
        args.export_json.parent.mkdir(parents=True, exist_ok=True)
        args.export_json.write_text(
            json.dumps({"meta": summary, "notes": filtered}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    if args.json:
        out = dict(summary)
        if cmp_report is not None:
            out["compare"] = cmp_report
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    print(f"# MIDI 体检 · {args.path.name}")
    print(
        f"- 类型：SMF Type {summary['type']} | 分辨率：{summary['ticks_per_beat']} PPQ | "
        f"总时长：{fmt_sec(summary['duration_s'])} ({summary['duration_s']}s)"
    )
    print(
        f"- 轨道：{summary['sounding_tracks']} 条发音轨 / 共 {summary['total_tracks']} 轨 | "
        f"总起音数：{summary['total_notes']} | Marker：{summary['marker_count']} | Lyrics：{summary['lyric_event_count']}"
    )
    bpms = summary["tempo_changes"]
    if len(bpms) == 1:
        print(f"- 速度：固定 {bpms[0]['bpm']} BPM")
    else:
        lo = min(b["bpm"] for b in bpms)
        hi = max(b["bpm"] for b in bpms)
        preview = ", ".join(f"{fmt_sec(b['time_s'])}={b['bpm']}" for b in bpms[:6])
        more = f" ...（共 {len(bpms)} 次变速）" if len(bpms) > 6 else ""
        print(f"- 速度：变速 {lo}–{hi} BPM（{preview}{more}）")
    if summary["time_signatures"]:
        sigs = ", ".join(f"{fmt_sec(s['time_s'])}={s['sig']}" for s in summary["time_signatures"][:5])
        print(f"- 拍号：{sigs}")
    if summary["key_signatures"]:
        keys = ", ".join(f"{fmt_sec(k['time_s'])}={k['key']}" for k in summary["key_signatures"][:5])
        print(f"- 调号：{keys}")

    print("\n## 轨道明细")
    print("| 轨 | 名称 | 通道 | Program | 起音数 | 最大并发 | 音域 | 起止时间 | CC64 | 弯音 |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for tr in summary["tracks"]:
        if tr["note_count"] == 0 and not tr["name"] and not tr["cc64_events"]:
            continue
        span = f"{fmt_sec(tr['first_s'])}–{fmt_sec(tr['last_s'])}" if tr["first_s"] is not None else "-"
        progs = ",".join(f"ch{k}:{v}" for k, v in tr["programs"].items()) or "-"
        chs = ",".join(map(str, tr["channels"])) or "-"
        print(
            f"| {tr['index']} | {tr['name'] or '-'} | {chs} | {progs} | {tr['note_count']} | "
            f"{tr['max_polyphony']} | {tr['pitch_range']} | {span} | {tr['cc64_events']} | {tr['pitchwheel_events']} |"
        )

    if summary["warnings"]:
        print("\n## 告警与提醒")
        for w in summary["warnings"]:
            print(f"- {w}")

    if cmp_report is not None:
        print(f"\n## 与 {args.compare.name} 对照（B − A）")
        print(
            f"- 音符数：A={cmp_report['a_notes']} vs B={cmp_report['b_notes']}（差 {cmp_report['note_diff']:+d}）"
        )
        print(
            f"- 总时长：A={fmt_sec(cmp_report['a_duration_s'])} vs B={fmt_sec(cmp_report['b_duration_s'])} "
            f"（差 {cmp_report['duration_diff_s']:+.3f}s）"
        )
        if cmp_report["first_onset_delta_s"] is not None:
            print(f"- 首音偏移：{cmp_report['first_onset_delta_s']:+.3f}s；末音偏移：{cmp_report['last_end_delta_s']:+.3f}s")
        if cmp_report["anchors"]:
            print("- 粗位点对照：" + " | ".join(f"{a['percentile']}: {a['delta_s']:+.3f}s" for a in cmp_report["anchors"]))

    if args.export_json:
        print(f"\n已导出音符事件 JSON：{args.export_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
