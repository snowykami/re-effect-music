"""REM 乐谱解析与结构体检工具：支持 MusicXML (.musicxml / .xml)、压缩 MXL (.mxl) 与 MuseScore (.mscz)。"""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

STEP_TO_SEMITONE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
FIFTHS_MAJOR = {
    -7: "Cb", -6: "Gb", -5: "Db", -4: "Ab", -3: "Eb", -2: "Bb", -1: "F",
    0: "C", 1: "G", 2: "D", 3: "A", 4: "E", 5: "B", 6: "F#", 7: "C#",
}
NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def pitch_name(midi_num: int) -> str:
    return f"{NOTE_NAMES[midi_num % 12]}{midi_num // 12 - 1}"


def read_musicxml_root(path: Path) -> tuple[str, ET.Element]:
    suffix = path.suffix.lower()
    if suffix == ".mxl":
        with zipfile.ZipFile(path) as zf:
            target = None
            if "META-INF/container.xml" in zf.namelist():
                c_root = ET.fromstring(zf.read("META-INF/container.xml"))
                rf = c_root.find(".//{*}rootfile")
                if rf is not None:
                    target = rf.attrib.get("full-path")
            if not target:
                xmls = [n for n in zf.namelist() if n.endswith((".musicxml", ".xml")) and not n.startswith("META-INF/")]
                if not xmls:
                    raise ValueError(f"MXL 中未找到 MusicXML 文件：{path}")
                target = xmls[0]
            return "mxl", ET.fromstring(zf.read(target))
    if suffix == ".mscz":
        with zipfile.ZipFile(path) as zf:
            mscx = next((n for n in zf.namelist() if n.endswith(".mscx")), None)
            if not mscx:
                raise ValueError(f"MSCZ 中未找到 .mscx 文件：{path}")
            return "mscz", ET.fromstring(zf.read(mscx))
    return "musicxml", ET.parse(path).getroot()


def parse_mscz(root: ET.Element, path: Path) -> dict:
    found = root.find("Score")
    score = found if found is not None else root
    meta = {elem.attrib.get("name", ""): (elem.text or "").strip() for elem in score.findall("metaTag")}
    parts = []
    for p in score.findall("Part"):
        name = (p.findtext("trackName") or p.findtext("Instrument/longName") or "").strip()
        staves = len(p.findall("Staff"))
        parts.append({"name": name, "staves": staves})
    first_staff = score.find("Staff")
    measures = len(first_staff.findall("Measure")) if first_staff is not None else 0
    return {
        "format": "mscz",
        "path": str(path),
        "title": meta.get("workTitle") or meta.get("movementTitle") or "",
        "composer": meta.get("composer") or "",
        "arranger": meta.get("arranger") or "",
        "measure_count": measures,
        "parts": parts,
        "note": "MSCZ 为 MuseScore 内部工程格式；如需精确小节/连音/音符解析，请在 MuseScore Studio 中导出 MusicXML (.musicxml/.mxl) 与 MIDI。",
    }


def parse_musicxml(fmt: str, root: ET.Element, path: Path) -> tuple[dict, list[dict]]:
    title = (root.findtext("work/work-title") or root.findtext("movement-title") or "").strip()
    creators: dict[str, str] = {}
    for c in root.findall("identification/creator"):
        ctype = c.attrib.get("type", "creator")
        if c.text and c.text.strip():
            creators[ctype] = c.text.strip()

    part_meta: dict[str, dict] = {}
    for sp in root.findall("part-list/score-part"):
        pid = sp.attrib.get("id", "")
        mi = sp.find("midi-instrument")
        part_meta[pid] = {
            "id": pid,
            "name": (sp.findtext("part-name") or "").strip(),
            "abbreviation": (sp.findtext("part-abbreviation") or "").strip(),
            "midi_channel": int(mi.findtext("midi-channel")) if mi is not None and mi.findtext("midi-channel") else None,
            "midi_program": int(mi.findtext("midi-program")) if mi is not None and mi.findtext("midi-program") else None,
        }

    key_changes = []
    time_changes = []
    tempo_changes = []
    repeats = []
    tuplets = []
    part_summaries = []
    all_notes = []
    max_measures = 0

    for part in root.findall("part"):
        pid = part.attrib.get("id", "")
        pinfo = part_meta.get(pid, {"id": pid, "name": pid})
        measures = part.findall("measure")
        max_measures = max(max_measures, len(measures))
        divisions = 1
        pitches = []
        note_count = 0
        grace_count = 0
        tied_continuations = 0
        staves = 1
        first_part = len(part_summaries) == 0

        for m in measures:
            m_num = m.attrib.get("number", "?")
            cursor_div = 0
            last_onset_div = 0

            for child in m:
                tag = child.tag.split("}")[-1]
                if tag == "attributes":
                    div_text = child.findtext("divisions")
                    if div_text:
                        divisions = max(1, int(float(div_text)))
                    st_text = child.findtext("staves")
                    if st_text:
                        staves = max(staves, int(st_text))
                    if first_part:
                        key_el = child.find("key")
                        if key_el is not None and key_el.findtext("fifths") is not None:
                            fifths = int(key_el.findtext("fifths"))
                            mode = (key_el.findtext("mode") or "major").strip()
                            key_changes.append({"measure": m_num, "fifths": fifths, "label": f"{FIFTHS_MAJOR.get(fifths, str(fifths))} ({mode})"})
                        time_el = child.find("time")
                        if time_el is not None and time_el.findtext("beats") and time_el.findtext("beat-type"):
                            time_changes.append({"measure": m_num, "sig": f"{time_el.findtext('beats')}/{time_el.findtext('beat-type')}"})
                elif tag == "direction" and first_part:
                    sound = child.find("sound")
                    if sound is not None and "tempo" in sound.attrib:
                        tempo_changes.append({"measure": m_num, "bpm": round(float(sound.attrib["tempo"]), 2)})
                    else:
                        pm = child.find(".//metronome/per-minute")
                        if pm is not None and pm.text:
                            try:
                                tempo_changes.append({"measure": m_num, "bpm": round(float(pm.text.strip()), 2)})
                            except ValueError:
                                pass
                    for jump in ("segno", "coda"):
                        if child.find(f".//{jump}") is not None:
                            repeats.append({"measure": m_num, "kind": jump})
                    if sound is not None:
                        for attr in ("dacapo", "dalsegno", "fine", "tocoda"):
                            if attr in sound.attrib:
                                repeats.append({"measure": m_num, "kind": attr})
                elif tag == "barline" and first_part:
                    rep = child.find("repeat")
                    if rep is not None:
                        repeats.append({"measure": m_num, "kind": f"repeat-{rep.attrib.get('direction', '')}"})
                    end = child.find("ending")
                    if end is not None:
                        repeats.append({"measure": m_num, "kind": f"ending-{end.attrib.get('number', '')}-{end.attrib.get('type', '')}"})
                elif tag == "backup":
                    dur = int(float(child.findtext("duration") or 0))
                    cursor_div = max(0, cursor_div - dur)
                elif tag == "forward":
                    dur = int(float(child.findtext("duration") or 0))
                    cursor_div += dur
                elif tag == "note":
                    is_chord = child.find("chord") is not None
                    is_rest = child.find("rest") is not None
                    is_grace = child.find("grace") is not None
                    dur = int(float(child.findtext("duration") or 0))
                    onset_div = last_onset_div if is_chord else cursor_div
                    if not is_chord and not is_grace:
                        last_onset_div = cursor_div
                        cursor_div += dur

                    tm = child.find("time-modification")
                    if tm is not None and not is_chord:
                        act = tm.findtext("actual-notes")
                        norm = tm.findtext("normal-notes")
                        if act and norm:
                            entry = {"measure": m_num, "part": pinfo["name"] or pid, "ratio": f"{act}:{norm}"}
                            if not tuplets or tuplets[-1] != entry:
                                tuplets.append(entry)

                    if is_rest:
                        continue
                    if is_grace:
                        grace_count += 1
                    ties = {t.attrib.get("type") for t in child.findall("tie")}
                    if "stop" in ties and "start" not in ties:
                        tied_continuations += 1

                    pitch_el = child.find("pitch")
                    if pitch_el is None:
                        continue
                    step = pitch_el.findtext("step")
                    octave = pitch_el.findtext("octave")
                    if not step or octave is None:
                        continue
                    alter = int(round(float(pitch_el.findtext("alter") or 0)))
                    midi_num = (int(octave) + 1) * 12 + STEP_TO_SEMITONE[step] + alter
                    pitches.append(midi_num)
                    note_count += 1
                    all_notes.append(
                        {
                            "part": pid,
                            "measure": m_num,
                            "beat": round(onset_div / divisions + 1.0, 4),
                            "duration_beats": round(dur / divisions, 4),
                            "staff": int(child.findtext("staff") or 1),
                            "voice": (child.findtext("voice") or "1").strip(),
                            "pitch": midi_num,
                            "note": pitch_name(midi_num),
                            "grace": is_grace,
                            "tied_stop": "stop" in ties,
                        }
                    )

        part_summaries.append(
            {
                **pinfo,
                "staves": staves,
                "note_count": note_count,
                "grace_notes": grace_count,
                "tied_continuations": tied_continuations,
                "min_pitch": min(pitches) if pitches else None,
                "max_pitch": max(pitches) if pitches else None,
                "pitch_range": f"{pitch_name(min(pitches))}–{pitch_name(max(pitches))}" if pitches else "-",
            }
        )

    # 按小节汇总连音，避免同一小节大量重复刷屏
    tuplet_summary: dict[tuple[str, str], int] = {}
    for tp in tuplets:
        k = (tp["measure"], tp["ratio"])
        tuplet_summary[k] = tuplet_summary.get(k, 0) + 1

    summary = {
        "format": fmt,
        "path": str(path),
        "title": title,
        "creators": creators,
        "measure_count": max_measures,
        "parts": part_summaries,
        "tempo_changes": tempo_changes,
        "time_signatures": time_changes,
        "key_signatures": key_changes,
        "repeats_and_jumps": repeats,
        "tuplets": [{"measure": m, "ratio": r, "count": c} for (m, r), c in tuplet_summary.items()],
    }
    return summary, all_notes


def main() -> int:
    parser = argparse.ArgumentParser(description="REM 乐谱解析与结构体检工具 (MusicXML / MXL / MSCZ)")
    parser.add_argument("path", type=Path, help="乐谱文件路径 (.musicxml / .xml / .mxl / .mscz)")
    parser.add_argument("--export-json", type=Path, default=None, help="导出结构化谱面与音符事件 JSON")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出体检报告")
    args = parser.parse_args()

    fmt, root = read_musicxml_root(args.path)
    if fmt == "mscz":
        summary = parse_mscz(root, args.path)
        notes = []
    else:
        summary, notes = parse_musicxml(fmt, root, args.path)

    if args.export_json:
        args.export_json.parent.mkdir(parents=True, exist_ok=True)
        args.export_json.write_text(
            json.dumps({"meta": summary, "notes": notes}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    print(f"# 乐谱体检 · {args.path.name} ({summary['format'].upper()})")
    if summary.get("title"):
        print(f"- 标题：{summary['title']}")
    if summary.get("creators"):
        print(f"- 作者信息：{summary['creators']}")
    elif summary.get("composer") or summary.get("arranger"):
        print(f"- 作曲：{summary.get('composer') or '-'} | 编配：{summary.get('arranger') or '-'}")
    print(f"- 总小节数：{summary['measure_count']} | 声部数：{len(summary['parts'])}")

    if summary["format"] == "mscz":
        for p in summary["parts"]:
            print(f"  - 声部：{p['name'] or '-'}（{p['staves']} 谱表）")
        print(f"- 提示：{summary['note']}")
        return 0

    if summary["tempo_changes"]:
        print("- 速度标记：" + ", ".join(f"m.{t['measure']}={t['bpm']} BPM" for t in summary["tempo_changes"][:8]))
    if summary["time_signatures"]:
        print("- 拍号变化：" + ", ".join(f"m.{t['measure']}={t['sig']}" for t in summary["time_signatures"][:8]))
    if summary["key_signatures"]:
        print("- 调号变化：" + ", ".join(f"m.{k['measure']}={k['label']}" for k in summary["key_signatures"][:8]))
    if summary["repeats_and_jumps"]:
        print(
            "- 反复/跳跃（导出 MIDI 时务必核对是否已展开）："
            + ", ".join(f"m.{r['measure']}:{r['kind']}" for r in summary["repeats_and_jumps"][:10])
        )
    if summary["tuplets"]:
        print(
            f"- 连音组（共 {len(summary['tuplets'])} 处小节/比例，重点核对 OMR 节奏）："
            + ", ".join(f"m.{t['measure']}({t['ratio']}×{t['count']})" for t in summary["tuplets"][:12])
        )

    print("\n## 声部明细")
    print("| ID | 名称 | 谱表 | 音符数 | 装饰音 | 延音接续 | 音域 | MIDI Ch/Prog |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for p in summary["parts"]:
        ch_prog = f"{p['midi_channel'] or '-'}/{p['midi_program'] or '-'}"
        print(
            f"| {p['id']} | {p['name'] or '-'} | {p['staves']} | {p['note_count']} | "
            f"{p['grace_notes']} | {p['tied_continuations']} | {p['pitch_range']} | {ch_prog} |"
        )

    if args.export_json:
        print(f"\n已导出谱面 JSON：{args.export_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
