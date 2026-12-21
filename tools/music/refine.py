"""REM 高精度扒谱精修与合成残差复核工具：
1) 无损重采样 TTA 移调多视角集成投票（-1 / 0 / +1 半音，零时间拉伸伪影）；
2) 精确调音校准 + 88 键谐波谱正向复核（剔除混响残音与 +12/+19 泛音鬼音）；
3) 合成残差反向扫描（Analysis-by-Synthesis）定位漏音热区并输出绿/黄/红复核报告。
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import mido
import numpy as np
from scipy.signal import stft

sys.path.insert(0, str(Path(__file__).resolve().parent))
import midi as midi_mod

DEFAULT_SF = Path("/Applications/MuseScore 4.app/Contents/Resources/sound/MS Basic.sf3")
SR = 22050
HOP = 441  # 20 ms 帧移
NFFT = 4096  # ~5.38 Hz 频率分辨率


def load_mono_wav(path: Path, sr: int = SR) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path),
        "-ac", "1", "-ar", str(sr), "-f", "f32le", "-",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype=np.float32).copy()


def estimate_tuning_cents(audio: np.ndarray, sr: int = SR) -> float:
    """估计录音相对 A4=440Hz 的微调偏移（单位：音分，常见管弦乐在 0 ~ +16 cents）。"""
    freqs, _, z = stft(audio, fs=sr, nperseg=8192, noverlap=4096)
    mag = np.mean(np.abs(z), axis=1)
    mask = (freqs >= 220.0) & (freqs <= 1760.0)
    f = freqs[mask]
    m = mag[mask]
    # 对高能量谱峰计算到最近 12-TET 半音的偏差加权中位数
    top = m > np.percentile(m, 92)
    if not np.any(top):
        return 0.0
    midi_f = 69.0 + 12.0 * np.log2(f[top] / 440.0)
    cents = (midi_f - np.round(midi_f)) * 100.0
    valid = np.abs(cents) < 35.0
    if not np.any(valid):
        return 0.0
    return round(float(np.median(cents[valid])), 1)


def pitch_spectrogram(audio: np.ndarray, tuning_cents: float = 0.0, sr: int = SR) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """计算 88 键（MIDI 21..108）基频及前 3 次谐波的对数能量矩阵，返回 (times, f0_db, harm3_db)。"""
    freqs, times, z = stft(audio, fs=sr, nperseg=NFFT, noverlap=NFFT - HOP)
    mag = np.abs(z)  # (F, T)
    a4 = 440.0 * (2.0 ** (tuning_cents / 1200.0))
    df = freqs[1] - freqs[0]
    n_t = mag.shape[1]
    f0_eng = np.zeros((88, n_t), dtype=np.float32)
    h3_eng = np.zeros((88, n_t), dtype=np.float32)

    for idx, p in enumerate(range(21, 109)):
        f0 = a4 * (2.0 ** ((p - 69) / 12.0))
        # 基频取 ±0.35 半音窄带最大值
        lo = max(1, int(math.floor(f0 * (2.0 ** (-0.35 / 12.0)) / df)))
        hi = min(len(freqs) - 1, int(math.ceil(f0 * (2.0 ** (0.35 / 12.0)) / df)))
        if hi >= lo:
            f0_eng[idx] = np.max(mag[lo : hi + 1], axis=0)
        # 奇次谐波 3*f0（用于区分独立高音 vs 低八度基音的 2 倍泛音）
        f3 = 3.0 * f0
        if f3 < sr * 0.48:
            lo3 = max(1, int(math.floor(f3 * (2.0 ** (-0.35 / 12.0)) / df)))
            hi3 = min(len(freqs) - 1, int(math.ceil(f3 * (2.0 ** (0.35 / 12.0)) / df)))
            if hi3 >= lo3:
                h3_eng[idx] = np.max(mag[lo3 : hi3 + 1], axis=0)

    eps = 1e-6
    f0_db = 20.0 * np.log10(f0_eng + eps)
    h3_db = 20.0 * np.log10(h3_eng + eps)
    return times, f0_db, h3_db


def extract_cc64(path: Path, time_scale: float = 1.0) -> list[tuple[float, int]]:
    mid = mido.MidiFile(path)
    tmap = midi_mod.TempoMap(mid)
    out = []
    for tr in mid.tracks:
        tick = 0
        for msg in tr:
            tick += msg.time
            if msg.type == "control_change" and msg.control == 64:
                out.append((tmap.tick_to_seconds(tick) * time_scale, msg.value))
    out.sort(key=lambda x: x[0])
    return out


def run_transkun_tta(audio_path: Path, shifts: list[int], work_dir: Path, device: str = "mps") -> tuple[dict[int, list[dict]], list[tuple[float, int]]]:
    """用无损重采样移调跑多视角 Transkun v2，返回每个 shift 映射回原调的音符列表与原调 CC64。"""
    work_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for k in shifts:
        out_mid = work_dir / f"tta_shift_{k:+d}.mid"
        if out_mid.exists():
            jobs.append((k, None, out_mid))
            continue
        if k == 0:
            inp = audio_path
        else:
            ratio = 2.0 ** (k / 12.0)
            inp = work_dir / f"shifted_{k:+d}.wav"
            # 无损重采样变调变速（无相位声码器失真）
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y", "-i", str(audio_path),
                    "-af", f"aresample=44100:resampler=soxr,asetrate=44100*{ratio:.8f},aresample=44100:resampler=soxr",
                    str(inp),
                ],
                check=True,
            )
        jobs.append((k, inp, out_mid))

    need_run = [(k, inp, out_mid) for k, inp, out_mid in jobs if inp is not None]
    if need_run:
        spec = json.dumps([[str(inp), str(out_mid)] for _, inp, out_mid in need_run])
        runner = (
            "import json, sys, torch\n"
            "if not hasattr(torch.jit, 'script'):\n"
            "    torch.jit.script = lambda fn=None, *a, **kw: fn if fn is not None else (lambda f: f)\n"
            "from transkun.transcribe import main\n"
            f"for inp, outp in json.loads({spec!r}):\n"
            f"    sys.argv = ['transkun', inp, outp, '--device', {device!r}]\n"
            "    print('TTA transcribing:', inp, '->', outp, flush=True)\n"
            "    main()\n"
        )
        subprocess.run(
            ["uvx", "--python", "3.11", "--with", "setuptools<81", "--with", "transkun", "python", "-c", runner],
            check=True,
        )

    views: dict[int, list[dict]] = {}
    cc64: list[tuple[float, int]] = []
    for k, _, out_mid in jobs:
        ratio = 2.0 ** (k / 12.0)
        _, raw_notes = midi_mod.analyze_midi(out_mid)
        mapped = []
        for n in raw_notes:
            p = n["pitch"] - k
            if p < 21 or p > 108:
                continue
            s = n["start_s"] * ratio
            e = n["end_s"] * ratio
            mapped.append(
                {
                    "pitch": p,
                    "note": midi_mod.pitch_name(p),
                    "start_s": s,
                    "end_s": e,
                    "duration_s": max(0.015, e - s),
                    "velocity": n["velocity"],
                    "view": k,
                }
            )
        views[k] = mapped
        if k == 0:
            cc64 = extract_cc64(out_mid, 1.0)
    return views, cc64


def consensus_merge(
    views: dict[int, list[dict]],
    bp_notes: list[dict] | None = None,
    onset_tol: float = 0.055,
) -> list[dict]:
    """跨视角同音高聚类投票，并参考 Basic Pitch 作为跨模型佐证。"""
    by_pitch: dict[int, list[dict]] = defaultdict(list)
    for notes in views.values():
        for n in notes:
            by_pitch[n["pitch"]].append(n)

    bp_by_pitch: dict[int, list[dict]] = defaultdict(list)
    if bp_notes:
        for n in bp_notes:
            bp_by_pitch[n["pitch"]].append(n)

    merged: list[dict] = []
    for pitch, items in by_pitch.items():
        items.sort(key=lambda x: x["start_s"])
        clusters: list[list[dict]] = []
        for item in items:
            placed = False
            for cl in reversed(clusters):
                if item["start_s"] - cl[-1]["start_s"] > onset_tol:
                    break
                if all(c["view"] != item["view"] for c in cl):
                    cl.append(item)
                    placed = True
                    break
            if not placed:
                clusters.append([item])

        for cl in clusters:
            s = statistics.median(c["start_s"] for c in cl)
            e = statistics.median(c["end_s"] for c in cl)
            v = round(statistics.median(c["velocity"] for c in cl))
            bp_hit = any(abs(b["start_s"] - s) <= 0.065 for b in bp_by_pitch.get(pitch, ()))
            merged.append(
                {
                    "pitch": pitch,
                    "note": midi_mod.pitch_name(pitch),
                    "start_s": round(s, 4),
                    "end_s": round(max(s + 0.02, e), 4),
                    "duration_s": round(max(0.02, e - s), 4),
                    "velocity": int(v),
                    "votes": len(cl),
                    "total_views": len(views),
                    "bp_confirmed": bp_hit,
                }
            )
    merged.sort(key=lambda n: (n["start_s"], n["pitch"]))
    return merged


def write_midi(path: Path, notes: list[dict], cc64: list[tuple[float, int]], extra_notes: list[dict] | None = None):
    mid = mido.MidiFile(type=1, ticks_per_beat=1000)
    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("set_tempo", tempo=1_000_000, time=0))
    mid.tracks.append(meta)

    tr = mido.MidiTrack()
    tr.append(mido.MetaMessage("track_name", name="Piano (Refined)", time=0))
    tr.append(mido.Message("program_change", channel=0, program=0, time=0))
    evs: list[tuple[int, int, str, int, int]] = []
    for n in notes:
        s = round(n["start_s"] * 1000)
        e = max(s + 20, round(n["end_s"] * 1000))
        evs.append((s, 2, "note_on", n["pitch"], max(1, min(127, n["velocity"]))))
        evs.append((e, 0, "note_off", n["pitch"], 0))
    for t, val in cc64:
        evs.append((round(t * 1000), 1, "cc64", 64, val))
    evs.sort(key=lambda x: (x[0], x[1], x[3]))
    prev = 0
    for tick, _, kind, a, b in evs:
        dt = max(0, tick - prev)
        prev = tick
        if kind == "cc64":
            tr.append(mido.Message("control_change", channel=0, control=a, value=b, time=dt))
        else:
            tr.append(mido.Message(kind, channel=0, note=a, velocity=b, time=dt))
    mid.tracks.append(tr)

    if extra_notes:
        tr2 = mido.MidiTrack()
        tr2.append(mido.MetaMessage("track_name", name="Recovered Ensemble (Non-Piano)", time=0))
        tr2.append(mido.Message("program_change", channel=1, program=48, time=0))
        evs2 = []
        for n in extra_notes:
            s = round(n["start_s"] * 1000)
            e = max(s + 60, round(n["end_s"] * 1000))
            evs2.append((s, 1, n["pitch"], max(20, min(127, n["velocity"]))))
            evs2.append((e, 0, n["pitch"], 0))
        evs2.sort(key=lambda x: (x[0], x[1], x[2]))
        prev = 0
        for tick, on, p, v in evs2:
            tr2.append(mido.Message("note_on" if on else "note_off", channel=1, note=p, velocity=v, time=max(0, tick - prev)))
            prev = tick
        mid.tracks.append(tr2)

    mid.save(path)


def spectral_verify_and_refine(
    orig_audio: Path,
    candidates: list[dict],
    cc64: list[tuple[float, int]],
    bp_notes: list[dict] | None,
    soundfont: Path,
    work_dir: Path,
) -> tuple[list[dict], list[dict], list[dict], dict]:
    """执行正向频谱复核（剔残音/泛音鬼音）+ 合成残差反向扫描（检漏音）。"""
    orig_wav = load_mono_wav(orig_audio)
    tuning = estimate_tuning_cents(orig_wav)
    times, orig_f0, orig_h3 = pitch_spectrogram(orig_wav, tuning)
    dt = float(times[1] - times[0]) if len(times) > 1 else 0.02

    def frame_idx(sec: float) -> int:
        return max(0, min(len(times) - 1, int(round(sec / dt))))

    # Step A: 正向复核（残音、泛音鬼音、混响防抖）
    kept: list[dict] = []
    pruned: list[dict] = []
    # 先建索引，便于查同时刻低八度/低十二度的强音
    strong_notes = [n for n in candidates if n["votes"] >= 2]

    for n in candidates:
        p = n["pitch"]
        idx = p - 21
        t0 = frame_idx(n["start_s"])
        pre_lo = max(0, t0 - 4)
        pre_hi = max(pre_lo + 1, t0 - 1)
        atk_hi = min(len(times), t0 + 4)

        pre_db = float(np.mean(orig_f0[idx, pre_lo:pre_hi]))
        atk_db = float(np.max(orig_f0[idx, t0:atk_hi]))
        flux = atk_db - pre_db
        h3_db = float(np.max(orig_h3[idx, t0:atk_hi]))

        # 检查是否落在同拍更强基音的 +12（八度）或 +19（十二度）泛音位上
        overtone_parent = None
        for other in strong_notes:
            if other is n:
                continue
            diff = p - other["pitch"]
            if diff in (12, 19) and other["start_s"] - 0.05 <= n["start_s"] <= max(other["end_s"] + 0.35, other["start_s"] + 0.6):
                if other["velocity"] >= n["velocity"] - 5:
                    overtone_parent = other
                    break

        # 混响防抖：同音高 65ms 内重复触发且更弱、瞬态弱
        debounce_hit = False
        for prev in reversed(kept):
            if n["start_s"] - prev["start_s"] > 0.065:
                break
            if prev["pitch"] == p and n["velocity"] <= prev["velocity"] + 5 and flux < 5.0:
                debounce_hit = True
                break

        reason = None
        if debounce_hit:
            reason = f"混响/重触发防抖（距前音 <65ms，起音跃迁 {flux:+.1f} dB）"
        elif n["votes"] == 1:
            if not n["bp_confirmed"]:
                if overtone_parent is not None and h3_db < atk_db - 18.0:
                    reason = f"单视角疑似泛音鬼音（母音 {overtone_parent['note']}，3次谐波弱）"
                elif flux < 3.0 and atk_db < -38.0:
                    reason = f"单视角弱能量残音（起音 {atk_db:.1f} dB，跃迁 {flux:+.1f} dB）"
                elif n["velocity"] < 50 and flux < 4.5:
                    reason = f"单视角低力度残音（vel={n['velocity']}，跃迁 {flux:+.1f} dB）"
            else:
                # 1 票 Transkun + Basic Pitch 确认 -> 保留但标黄
                pass

        n_copy = {
            **n,
            "orig_atk_db": round(atk_db, 1),
            "onset_flux_db": round(flux, 1),
            "confidence": "green" if n["votes"] >= 2 else "yellow",
        }
        if reason:
            pruned.append({**n_copy, "prune_reason": reason})
        else:
            kept.append(n_copy)

    # Step B: 合成残差反向扫描（Analysis-by-Synthesis）
    tmp_mid = work_dir / "_verify_pass.mid"
    write_midi(tmp_mid, kept, cc64)
    with tempfile.TemporaryDirectory() as td:
        syn_wav_path = Path(td) / "syn.wav"
        subprocess.run(["fluidsynth", "-ni", "-F", str(syn_wav_path), str(soundfont), str(tmp_mid)], check=True)
        syn_wav = load_mono_wav(syn_wav_path)

    min_len = min(len(orig_wav), len(syn_wav))
    _, syn_f0, _ = pitch_spectrogram(syn_wav[:min_len], 0.0)
    _, orig_f0_c, _ = pitch_spectrogram(orig_wav[:min_len], tuning)

    # 在已确认音符的起音处标定原曲与合成音频的平均电平差 alpha
    diffs = []
    for n in kept:
        if n["votes"] >= 2:
            ti = min(syn_f0.shape[1] - 1, frame_idx(n["start_s"] + 0.02))
            pi = n["pitch"] - 21
            if orig_f0_c[pi, ti] > -45 and syn_f0[pi, ti] > -55:
                diffs.append(float(orig_f0_c[pi, ti] - syn_f0[pi, ti]))
    gain_offset = statistics.median(diffs) if diffs else 0.0
    syn_aligned = syn_f0 + gain_offset

    # 计算正残差（原曲明显比合成响，且原曲存在起音跃迁）
    residual = np.maximum(0.0, orig_f0_c - np.maximum(syn_aligned, -65.0))
    orig_flux = np.zeros_like(orig_f0_c)
    orig_flux[:, 2:] = orig_f0_c[:, 2:] - orig_f0_c[:, :-2]

    # 标记已解释的音符邻域（含其 +12/+19 泛音区，避免把已有音符的泛音报成漏音）
    explained = np.zeros_like(residual, dtype=bool)
    for n in kept:
        s_i = max(0, frame_idx(n["start_s"] - 0.08))
        e_i = min(residual.shape[1], frame_idx(max(n["end_s"] + 0.25, n["start_s"] + 0.4)))
        pi = n["pitch"] - 21
        explained[pi, s_i:e_i] = True
        for ov in (12, 19, 24):
            if pi + ov < 88:
                explained[pi + ov, s_i:e_i] = True

    # 搜残差漏音热区：原曲绝对能量 > -36 dB、残差 > 14 dB、起音跃迁 > 6 dB
    raw_hot = []
    T = residual.shape[1]
    for pi in range(88):
        p = pi + 21
        for ti in range(2, T - 2):
            if explained[pi, ti]:
                continue
            if orig_f0_c[pi, ti] < -36.0 or residual[pi, ti] < 14.0 or orig_flux[pi, ti] < 6.0:
                continue
            # 局部时间峰 + 音高邻域峰
            if orig_f0_c[pi, ti] < orig_f0_c[pi, ti - 1] or orig_f0_c[pi, ti] < orig_f0_c[pi, ti + 1]:
                continue
            if pi > 0 and orig_f0_c[pi, ti] < orig_f0_c[pi - 1, ti] - 1.0:
                continue
            if pi < 87 and orig_f0_c[pi, ti] < orig_f0_c[pi + 1, ti] - 1.0:
                continue
            score = float(residual[pi, ti] + 0.5 * orig_flux[pi, ti])
            raw_hot.append((score, ti * dt, p, float(orig_f0_c[pi, ti]), float(residual[pi, ti])))

    raw_hot.sort(reverse=True)
    hotspots = []
    for score, sec, p, odb, res in raw_hot:
        # 去重：同音高 0.25s 内或同拍泛音不重复报
        if any(abs(h["time_s"] - sec) < 0.25 and (h["pitch"] == p or abs(h["pitch"] - p) in (12, 19)) for h in hotspots):
            continue
        bp_match = None
        if bp_notes:
            for b in bp_notes:
                if b["pitch"] == p and abs(b["start_s"] - sec) <= 0.09:
                    bp_match = b
                    break
        hotspots.append(
            {
                "time_s": round(sec, 3),
                "time_fmt": midi_mod.fmt_sec(sec),
                "pitch": p,
                "note": midi_mod.pitch_name(p),
                "orig_db": round(odb, 1),
                "residual_db": round(res, 1),
                "score": round(score, 1),
                "bp_match": bp_match is not None,
            }
        )
        if len(hotspots) >= 40:
            break

    # 额外：如果 Basic Pitch 在 Transkun 完全静音的区间（如纯大提琴/长笛段）抓到了强残差音符，单独归入 recovered 轨
    recovered = []
    if bp_notes:
        for b in bp_notes:
            if b["velocity"] < 55 or b["duration_s"] < 0.12 or b["pitch"] < 24 or b["pitch"] > 95:
                continue
            ti = min(T - 1, frame_idx(b["start_s"] + 0.02))
            pi = b["pitch"] - 21
            if not explained[pi, ti] and residual[pi, ti] >= 12.0 and orig_f0_c[pi, ti] >= -36.0:
                recovered.append(b)

    stats = {
        "tuning_cents": tuning,
        "a4_hz": round(440.0 * (2.0 ** (tuning / 1200.0)), 2),
        "gain_offset_db": round(gain_offset, 1),
        "raw_candidates": len(candidates),
        "kept_notes": len(kept),
        "green_notes": sum(1 for n in kept if n["confidence"] == "green"),
        "yellow_notes": sum(1 for n in kept if n["confidence"] == "yellow"),
        "pruned_notes": len(pruned),
        "missed_hotspots": len(hotspots),
        "recovered_non_piano_notes": len(recovered),
        "top_pruned": pruned[:15],
        "top_missed_hotspots": hotspots[:25],
    }
    return kept, pruned, recovered, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="REM TTA 移调投票 + 合成残差复核扒谱工具")
    parser.add_argument("audio", type=Path, help="输入音频文件 (.mp3 / .wav)")
    parser.add_argument("-o", "--out-dir", type=Path, required=True, help="输出目录")
    parser.add_argument("--bp-midi", type=Path, default=None, help="可选 Basic Pitch MIDI 作跨模型佐证与非钢琴补音")
    parser.add_argument("--shifts", default="-1,0,1", help="TTA 移调半音列表（默认 -1,0,1）")
    parser.add_argument("--device", default="mps", help="Transkun 推理设备（默认 mps）")
    parser.add_argument("--soundfont", type=Path, default=DEFAULT_SF, help="用于合成复核与试听的 SoundFont")
    parser.add_argument("--render", action="store_true", help="同时渲染精修版预览与左右声道对比 MP3")
    args = parser.parse_args()

    shifts = [int(x.strip()) for x in args.shifts.split(",") if x.strip()]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    tta_dir = args.out_dir / "tta"

    print(f"[1/3] 运行 TTA {shifts} 视角 Transkun v2...", flush=True)
    views, cc64 = run_transkun_tta(args.audio, shifts, tta_dir, args.device)
    for k, ns in views.items():
        print(f"  shift {k:+d}: {len(ns)} notes", flush=True)

    bp_notes = None
    if args.bp_midi and args.bp_midi.exists():
        _, bp_notes = midi_mod.analyze_midi(args.bp_midi)

    print("[2/3] 跨视角共识聚类 + 频谱/合成残差复核...", flush=True)
    candidates = consensus_merge(views, bp_notes)
    kept, pruned, recovered, stats = spectral_verify_and_refine(
        args.audio, candidates, cc64, bp_notes, args.soundfont, tta_dir
    )

    refined_mid = args.out_dir / "refined-piano.mid"
    write_midi(refined_mid, kept, cc64)
    ensemble_mid = args.out_dir / "refined-with-ensemble.mid"
    if recovered:
        write_midi(ensemble_mid, kept, cc64, recovered)

    report_path = args.out_dir / "audit-report.json"
    report_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("\n# 精修与合成残差复核报告")
    print(f"- 估计基准音高：A4 = {stats['a4_hz']} Hz（偏差 {stats['tuning_cents']:+.1f} cents）")
    print(
        f"- 候选音符：{stats['raw_candidates']} -> 保留 **{stats['kept_notes']}** "
        f"（绿/高置信 {stats['green_notes']}，黄/待审 {stats['yellow_notes']}），"
        f"剔除疑似残音/鬼音 **{stats['pruned_notes']}** 个"
    )
    print(f"- 反向残差检出疑似漏音热区：{stats['missed_hotspots']} 处；残差+BP 补回非钢琴段音符：{stats['recovered_non_piano_notes']} 个")
    if stats["top_pruned"]:
        print("\n## 剔除样例（前 8 条）")
        for p in stats["top_pruned"][:8]:
            print(f"- {midi_mod.fmt_sec(p['start_s'])} {p['note']:4s} (vel={p['velocity']}) | {p['prune_reason']}")
    if stats["top_missed_hotspots"]:
        print("\n## 疑似漏音热区（Top 12，按残差能量排序）")
        for h in stats["top_missed_hotspots"][:12]:
            bp_tag = " [BP命中]" if h["bp_match"] else ""
            print(f"- {h['time_fmt']} {h['note']:4s} | 原谱 {h['orig_db']} dB, 残差 +{h['residual_db']} dB{bp_tag}")

    if args.render:
        print("\n[3/3] 渲染精修版试听与左右声道对比 MP3...", flush=True)
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            targets = [("refined_piano", refined_mid, "refined-piano-preview.mp3", "compare-refined-piano-lr.mp3")]
            if recovered:
                targets.append(("refined_ens", ensemble_mid, "refined-ensemble-preview.mp3", "compare-refined-ensemble-lr.mp3"))
            for tag, mpath, prev_name, cmp_name in targets:
                wav = td / f"{tag}.wav"
                subprocess.run(["fluidsynth", "-ni", "-F", str(wav), str(args.soundfont), str(mpath)], check=True)
                subprocess.run([
                    "ffmpeg", "-v", "error", "-y", "-i", str(wav),
                    "-af", "volume=12dB,alimiter=limit=0.9:level=false:latency=true",
                    "-ar", "44100", "-b:a", "192k", str(args.out_dir / prev_name),
                ], check=True)
                subprocess.run([
                    "ffmpeg", "-v", "error", "-y", "-i", str(args.audio), "-i", str(wav),
                    "-filter_complex",
                    "[0:a]pan=mono|c0=0.5*c0+0.5*c1,volume=-2dB[L];"
                    "[1:a]pan=mono|c0=0.5*c0+0.5*c1,volume=12dB,alimiter=limit=0.9:level=false:latency=true[R];"
                    "[L][R]amerge=inputs=2[out]",
                    "-map", "[out]", "-ar", "44100", "-b:a", "192k", str(args.out_dir / cmp_name),
                ], check=True)
        print(f"已完成渲染输出到：{args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
