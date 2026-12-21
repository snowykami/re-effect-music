"""REM 作品音乐素材盘点与元数据台账工具：只读扫描目录，汇总音频、MIDI、乐谱与歌词。"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lyrics as lyrics_mod
import midi as midi_mod
import score as score_mod

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus"}
MIDI_EXTS = {".mid", ".midi"}
SCORE_EXTS = {".musicxml", ".xml", ".mxl", ".mscz"}
LYRIC_EXTS = {".ttml", ".yrc", ".lrc"}


def sha256_short(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def probe_audio(path: Path) -> dict:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"kind": "audio", "note": "未找到 ffprobe"}
    try:
        raw = subprocess.check_output(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration,bit_rate:stream=codec_name,sample_rate,channels",
                "-of",
                "json",
                str(path),
            ],
            stderr=subprocess.DEVNULL,
        )
        data = json.loads(raw.decode("utf-8"))
        fmt = data.get("format", {})
        stream = (data.get("streams") or [{}])[0]
        dur = float(fmt["duration"]) if fmt.get("duration") else None
        return {
            "kind": "audio",
            "duration_s": round(dur, 3) if dur is not None else None,
            "codec": stream.get("codec_name"),
            "sample_rate": int(stream["sample_rate"]) if stream.get("sample_rate") else None,
            "channels": stream.get("channels"),
        }
    except Exception as exc:
        return {"kind": "audio", "error": str(exc)}


def scan_folder(folder: Path) -> list[dict]:
    items = []
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        ext = path.suffix.lower()
        if ext not in (AUDIO_EXTS | MIDI_EXTS | SCORE_EXTS | LYRIC_EXTS | {".pdf"}):
            continue

        entry: dict = {
            "file": path.name,
            "size_bytes": path.stat().st_size,
            "sha256": sha256_short(path),
            "source_url": "",
            "author": "",
            "license": "待核对（仅本地试配，不提交公共仓库）",
            "role": "",
            "notes": "",
        }
        try:
            if ext in AUDIO_EXTS:
                entry["summary"] = probe_audio(path)
            elif ext in MIDI_EXTS:
                s, _ = midi_mod.analyze_midi(path)
                entry["summary"] = {
                    "kind": "midi",
                    "ppq": s["ticks_per_beat"],
                    "duration_s": s["duration_s"],
                    "sounding_tracks": s["sounding_tracks"],
                    "total_notes": s["total_notes"],
                    "tempo_changes": len(s["tempo_changes"]),
                    "warnings": s["warnings"],
                }
            elif ext in SCORE_EXTS:
                fmt, root = score_mod.read_musicxml_root(path)
                if fmt == "mscz":
                    s = score_mod.parse_mscz(root, path)
                    entry["summary"] = {
                        "kind": "score",
                        "format": "mscz",
                        "measures": s["measure_count"],
                        "parts": len(s["parts"]),
                    }
                else:
                    s, _ = score_mod.parse_musicxml(fmt, root, path)
                    entry["summary"] = {
                        "kind": "score",
                        "format": fmt,
                        "measures": s["measure_count"],
                        "parts": len(s["parts"]),
                        "tuplets": len(s["tuplets"]),
                        "repeats": len(s["repeats_and_jumps"]),
                    }
            elif ext in LYRIC_EXTS:
                doc = lyrics_mod.load_lyrics(path)
                aud = lyrics_mod.audit_lyrics(doc)
                entry["summary"] = {
                    "kind": "lyrics",
                    "format": aud["format"],
                    "lines": aud["line_count"],
                    "words": aud["word_count"],
                    "translated_lines": aud["translated_lines"],
                    "issues": aud["issues"],
                }
            elif ext == ".pdf":
                entry["summary"] = {"kind": "sheet_pdf"}
        except Exception as exc:
            entry["summary"] = {"kind": "error", "error": str(exc)}
        items.append(entry)
    return items


def merge_existing(existing_path: Path, scanned: list[dict]) -> list[dict]:
    if not existing_path.exists():
        return scanned
    old = json.loads(existing_path.read_text(encoding="utf-8"))
    by_file = {item["file"]: item for item in old.get("assets", []) if isinstance(item, dict) and "file" in item}
    merged = []
    for item in scanned:
        prev = by_file.get(item["file"])
        if prev:
            for field in ("source_url", "author", "license", "role", "notes"):
                if prev.get(field):
                    item[field] = prev[field]
        merged.append(item)
    return merged


def fmt_brief(s: dict) -> str:
    kind = s.get("kind", "")
    if kind == "audio":
        dur = f"{s['duration_s']}s" if s.get("duration_s") is not None else "?"
        return f"音频 {dur}, {s.get('codec') or '?'}, {s.get('sample_rate') or '?'}Hz"
    if kind == "midi":
        return f"MIDI {s['duration_s']}s, {s['ppq']} PPQ, {s['sounding_tracks']}轨/{s['total_notes']}音"
    if kind == "score":
        return f"乐谱({s['format']}) {s['measures']}小节, {s['parts']}声部"
    if kind == "lyrics":
        return f"歌词({s['format']}) {s['lines']}行/{s['words']}词, 译文{s['translated_lines']}行"
    if kind == "sheet_pdf":
        return "PDF 图形谱（需 OMR 或人工校谱）"
    return s.get("error", kind)


def main() -> int:
    parser = argparse.ArgumentParser(description="REM 作品音乐素材盘点与台账生成工具")
    parser.add_argument("folder", type=Path, help="素材目录（如 works/<song>/music/local）")
    parser.add_argument("-o", "--output", type=Path, default=None, help="写入/增量更新 manifest.json（保留已填人工字段）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()

    scanned = scan_folder(args.folder)
    if args.output:
        scanned = merge_existing(args.output, scanned)
        payload = {
            "folder": str(args.folder),
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "assets": scanned,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps({"folder": str(args.folder), "assets": scanned}, ensure_ascii=False, indent=2))
        return 0

    print(f"# 音乐素材盘点 · {args.folder}")
    print("| 文件 | SHA256 | 摘要 | 告警数 |")
    print("| --- | --- | --- | --- |")
    for item in scanned:
        s = item["summary"]
        warns = len(s.get("warnings", [])) + len(s.get("issues", []))
        print(f"| {item['file']} | `{item['sha256']}` | {fmt_brief(s)} | {warns or '-'} |")

    if args.output:
        print(f"\n已更新素材台账：{args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
