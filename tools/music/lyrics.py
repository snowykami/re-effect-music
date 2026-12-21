"""REM 歌词解析、质检与对照工具：支持 AMLL TTML (.ttml)、网易云逐字 (.yrc)、标准/增强 LRC (.lrc)。"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

TTM_NS = "http://www.w3.org/ns/ttml#metadata"
AMLL_NS = "http://www.example.com/ns/amll"
ROLE_ATTR = f"{{{TTM_NS}}}role"
AGENT_ATTR = f"{{{TTM_NS}}}agent"


def parse_timestamp_ms(value: str) -> int:
    text = value.strip()
    if text.endswith("s"):
        return round(float(text[:-1]) * 1000)
    fields = text.split(":")
    seconds = 0.0
    for item in fields:
        seconds = seconds * 60.0 + float(item)
    return round(seconds * 1000)


def fmt_ms(ms: int) -> str:
    sign = "-" if ms < 0 else ""
    ms = abs(ms)
    mins, rem = divmod(ms, 60_000)
    secs, frac = divmod(rem, 1000)
    return f"{sign}{mins:02d}:{secs:02d}.{frac:03d}"


def parse_ttml(path: Path) -> dict:
    tree = ET.parse(path)
    root = tree.getroot()
    meta: dict[str, object] = {}
    agents: dict[str, str] = {}
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "agent":
            aid = elem.attrib.get("{http://www.w3.org/XML/1998/namespace}id") or elem.attrib.get("id")
            if aid:
                agents[aid] = elem.attrib.get("type", "person")
        elif tag == "meta" and "key" in elem.attrib and "value" in elem.attrib:
            key, val = elem.attrib["key"], elem.attrib["value"]
            if key in meta:
                prev = meta[key]
                meta[key] = [*prev, val] if isinstance(prev, list) else [prev, val]
            else:
                meta[key] = val

    lines = []
    for idx, p in enumerate(root.iterfind(".//{*}p"), 1):
        agent = p.get(AGENT_ATTR, "")
        words = []
        translation = ""
        roman = ""
        bg_lines = []

        for span in p.findall("{*}span"):
            role = span.get(ROLE_ATTR, "")
            if role == "x-translation":
                translation = "".join(span.itertext()).strip()
                continue
            if role == "x-roman":
                roman = "".join(span.itertext()).strip()
                continue
            if role == "x-bg":
                bg_text = "".join(span.itertext()).strip()
                bg_start = parse_timestamp_ms(span.attrib["begin"]) if "begin" in span.attrib else None
                bg_end = parse_timestamp_ms(span.attrib["end"]) if "end" in span.attrib else None
                bg_lines.append({"text": bg_text, "start_ms": bg_start, "end_ms": bg_end})
                continue
            text = "".join(span.itertext())
            if not text.strip() or "begin" not in span.attrib or "end" not in span.attrib:
                continue
            start_ms = parse_timestamp_ms(span.attrib["begin"])
            end_ms = parse_timestamp_ms(span.attrib["end"])
            if span.tail and span.tail.isspace():
                text = text.strip() + " "
            else:
                text = text.strip()
            words.append({"text": text, "start_ms": start_ms, "end_ms": end_ms})

        if words:
            start_ms = parse_timestamp_ms(p.attrib["begin"]) if "begin" in p.attrib else words[0]["start_ms"]
            end_ms = parse_timestamp_ms(p.attrib["end"]) if "end" in p.attrib else words[-1]["end_ms"]
            full_text = "".join(w["text"] for w in words).strip()
        else:
            raw_text = "".join(p.itertext()).strip()
            if not raw_text or "begin" not in p.attrib:
                continue
            start_ms = parse_timestamp_ms(p.attrib["begin"])
            end_ms = parse_timestamp_ms(p.attrib["end"]) if "end" in p.attrib else start_ms
            full_text = raw_text

        lines.append(
            {
                "index": idx,
                "start_ms": start_ms,
                "end_ms": end_ms,
                "agent": agent,
                "text": full_text,
                "translation": translation,
                "roman": roman,
                "words": words,
                "bg": bg_lines,
            }
        )

    return {
        "format": "ttml",
        "path": str(path),
        "meta": meta,
        "agents": agents,
        "lines": lines,
    }


YRC_LINE_RE = re.compile(r"^\[(\d+),(\d+)\](.*)$")
YRC_WORD_RE = re.compile(r"\((\d+),(\d+),\d+\)([^\(]*)")


def parse_yrc(path: Path) -> dict:
    meta_lines = []
    lines = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        if raw.startswith("{") and raw.endswith("}"):
            try:
                obj = json.loads(raw)
                text = "".join(part.get("tx", "") for part in obj.get("c", []))
                meta_lines.append({"t_ms": obj.get("t", 0), "text": text})
            except json.JSONDecodeError:
                pass
            continue
        m = YRC_LINE_RE.match(raw)
        if not m:
            continue
        start_ms = int(m.group(1))
        dur_ms = int(m.group(2))
        body = m.group(3)
        words = []
        for wm in YRC_WORD_RE.finditer(body):
            w_start = int(wm.group(1))
            w_dur = int(wm.group(2))
            w_text = wm.group(3)
            if w_text:
                words.append({"text": w_text, "start_ms": w_start, "end_ms": w_start + w_dur})
        full_text = "".join(w["text"] for w in words).strip() if words else body.strip()
        lines.append(
            {
                "index": len(lines) + 1,
                "start_ms": start_ms,
                "end_ms": start_ms + dur_ms,
                "agent": "",
                "text": full_text,
                "translation": "",
                "roman": "",
                "words": words,
                "bg": [],
            }
        )
    return {
        "format": "yrc",
        "path": str(path),
        "meta": {"credits": meta_lines},
        "agents": {},
        "lines": lines,
    }


LRC_TAG_RE = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")
LRC_META_RE = re.compile(r"^\[([a-zA-Z]+):(.*)\]$")
LRC_WORD_RE = re.compile(r"<(\d+):(\d+(?:\.\d+)?)>([^<]*)")


def parse_lrc(path: Path) -> dict:
    meta: dict[str, str] = {}
    raw_lines = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        timestamps = list(LRC_TAG_RE.finditer(raw))
        if not timestamps:
            mm = LRC_META_RE.match(raw)
            if mm:
                meta[mm.group(1).lower()] = mm.group(2).strip()
            continue
        body = raw[timestamps[-1].end() :].strip()
        if not body:
            continue
        for tm in timestamps:
            start_ms = round((int(tm.group(1)) * 60 + float(tm.group(2))) * 1000)
            words = []
            w_matches = list(LRC_WORD_RE.finditer(body))
            if w_matches:
                for i, wm in enumerate(w_matches):
                    ws = round((int(wm.group(1)) * 60 + float(wm.group(2))) * 1000)
                    we = (
                        round((int(w_matches[i + 1].group(1)) * 60 + float(w_matches[i + 1].group(2))) * 1000)
                        if i + 1 < len(w_matches)
                        else ws + 300
                    )
                    if wm.group(3):
                        words.append({"text": wm.group(3), "start_ms": ws, "end_ms": we})
                text = "".join(w["text"] for w in words).strip()
            else:
                text = body
            raw_lines.append((start_ms, text, words))

    raw_lines.sort(key=lambda item: item[0])
    lines = []
    for i, (start_ms, text, words) in enumerate(raw_lines):
        next_start = raw_lines[i + 1][0] if i + 1 < len(raw_lines) else start_ms + 4000
        end_ms = words[-1]["end_ms"] if words else max(start_ms, next_start)
        lines.append(
            {
                "index": i + 1,
                "start_ms": start_ms,
                "end_ms": end_ms,
                "agent": "",
                "text": text,
                "translation": "",
                "roman": "",
                "words": words,
                "bg": [],
            }
        )
    return {
        "format": "lrc",
        "path": str(path),
        "meta": meta,
        "agents": {},
        "lines": lines,
    }


def load_lyrics(path: Path) -> dict:
    suffix = path.suffix.lower()
    if suffix == ".ttml" or suffix == ".xml":
        return parse_ttml(path)
    if suffix == ".yrc":
        return parse_yrc(path)
    if suffix == ".lrc":
        return parse_lrc(path)
    # 按内容嗅探
    head = path.read_text(encoding="utf-8-sig")[:256].lstrip()
    if head.startswith("<"):
        return parse_ttml(path)
    if YRC_LINE_RE.search(head):
        return parse_yrc(path)
    return parse_lrc(path)


def audit_lyrics(doc: dict) -> dict:
    lines = doc["lines"]
    issues = []
    word_count = 0
    translated = 0
    bg_count = 0
    agents: dict[str, int] = {}
    prev_start = -1
    prev_end = -1
    short_words = 0
    bad_words = 0

    for line in lines:
        s, e = line["start_ms"], line["end_ms"]
        if line["agent"]:
            agents[line["agent"]] = agents.get(line["agent"], 0) + 1
        if line["translation"]:
            translated += 1
        bg_count += len(line["bg"])
        if e < s:
            issues.append(f"第 {line['index']} 行结束早于开始：{fmt_ms(s)} -> {fmt_ms(e)}")
        if s < prev_start:
            issues.append(f"第 {line['index']} 行起始时间倒流：{fmt_ms(s)} < {fmt_ms(prev_start)}")
        if prev_end > s and (prev_end - s) > 20:
            issues.append(f"第 {line['index']} 行与上一行重叠 {prev_end - s} ms（{fmt_ms(s)}）")
        prev_start, prev_end = s, e

        w_prev = -1
        for w in line["words"]:
            word_count += 1
            dur = w["end_ms"] - w["start_ms"]
            if dur <= 0:
                bad_words += 1
            elif dur < 25 and any(c.isalnum() for c in w["text"]):
                short_words += 1
            if w["start_ms"] < w_prev:
                issues.append(f"第 {line['index']} 行内音节时间倒流：{w['text']!r}")
            w_prev = w["start_ms"]

    if bad_words:
        issues.append(f"存在 {bad_words} 个时长 <= 0 ms 的音节/词")
    if short_words:
        issues.append(f"存在 {short_words} 个极短实词音节（< 25 ms，需排查标点或打轴抖动）")

    return {
        "format": doc["format"],
        "line_count": len(lines),
        "word_count": word_count,
        "word_timed": word_count > 0,
        "translated_lines": translated,
        "bg_segments": bg_count,
        "agents": agents,
        "first_ms": lines[0]["start_ms"] if lines else None,
        "last_ms": lines[-1]["end_ms"] if lines else None,
        "issues": issues,
    }


def norm_text(s: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff\u3040-\u30ff]+", "", s.lower())


def compare_lyrics(doc_a: dict, doc_b: dict) -> dict:
    lines_a, lines_b = doc_a["lines"], doc_b["lines"]
    pairs = []
    used_b: set[int] = set()
    for la in lines_a:
        na = norm_text(la["text"])
        best_j = None
        best_diff = 10**9
        for j, lb in enumerate(lines_b):
            if j in used_b:
                continue
            nb = norm_text(lb["text"])
            if na and nb and (na == nb or na in nb or nb in na):
                diff = abs(lb["start_ms"] - la["start_ms"])
                if diff < best_diff:
                    best_diff = diff
                    best_j = j
        if best_j is not None:
            used_b.add(best_j)
            lb = lines_b[best_j]
            pairs.append(
                {
                    "a_index": la["index"],
                    "b_index": lb["index"],
                    "a_start_ms": la["start_ms"],
                    "b_start_ms": lb["start_ms"],
                    "delta_ms": lb["start_ms"] - la["start_ms"],
                    "text": la["text"],
                }
            )
    deltas = [p["delta_ms"] for p in pairs]
    return {
        "a_lines": len(lines_a),
        "b_lines": len(lines_b),
        "matched": len(pairs),
        "median_delta_ms": round(statistics.median(deltas), 1) if deltas else None,
        "min_delta_ms": min(deltas) if deltas else None,
        "max_delta_ms": max(deltas) if deltas else None,
        "pairs": pairs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="REM 歌词解析、质检与对照工具")
    parser.add_argument("path", type=Path, help="歌词文件路径 (.ttml / .yrc / .lrc)")
    parser.add_argument("--compare", type=Path, default=None, help="与另一份歌词对照行首时间差")
    parser.add_argument("--show-lines", type=int, default=0, help="打印前 N 行详情（-1 打印全部）")
    parser.add_argument("--export-json", type=Path, default=None, help="导出标准化 JSON 到指定路径")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出结果")
    args = parser.parse_args()

    doc = load_lyrics(args.path)
    report = audit_lyrics(doc)
    cmp_report = compare_lyrics(doc, load_lyrics(args.compare)) if args.compare else None

    if args.export_json:
        args.export_json.parent.mkdir(parents=True, exist_ok=True)
        args.export_json.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.json:
        out = {"audit": report, "meta": doc["meta"]}
        if cmp_report is not None:
            out["compare"] = cmp_report
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    print(f"# 歌词体检 · {args.path.name} ({report['format'].upper()})")
    if doc["meta"]:
        print(f"- 元数据：{json.dumps(doc['meta'], ensure_ascii=False)}")
    span = f"{fmt_ms(report['first_ms'])} – {fmt_ms(report['last_ms'])}" if report["first_ms"] is not None else "无"
    print(f"- 行数 / 词(音节)数：{report['line_count']} 行 / {report['word_count']} 词（{'逐字' if report['word_timed'] else '逐行'}）")
    print(f"- 覆盖时段：{span}")
    print(f"- 含译文行：{report['translated_lines']} / {report['line_count']}；背景和声段：{report['bg_segments']}")
    if report["agents"]:
        print(f"- 歌手分布：{report['agents']}")
    if report["issues"]:
        print("\n## 告警")
        for issue in report["issues"]:
            print(f"- {issue}")
    else:
        print("- 质检：未发现时间倒流、严重重叠或空时长异常")

    if args.show_lines:
        limit = len(doc["lines"]) if args.show_lines < 0 else args.show_lines
        print(f"\n## 歌词预览（前 {min(limit, len(doc['lines']))} 行）")
        for line in doc["lines"][:limit]:
            who = f"[{line['agent']}] " if line["agent"] else ""
            tr = f" | {line['translation']}" if line["translation"] else ""
            print(f"L{line['index']:02d} {fmt_ms(line['start_ms'])}–{fmt_ms(line['end_ms'])} {who}{line['text']}{tr}")

    if cmp_report is not None:
        print(f"\n## 与 {args.compare.name} 行首对照（B − A）")
        print(
            f"- 匹配行数：{cmp_report['matched']}（A={cmp_report['a_lines']}, B={cmp_report['b_lines']}）"
        )
        print(
            f"- 偏移中位数：{cmp_report['median_delta_ms']} ms，"
            f"范围：{cmp_report['min_delta_ms']} ~ {cmp_report['max_delta_ms']} ms"
        )
        outliers = sorted(cmp_report["pairs"], key=lambda p: abs(p["delta_ms"]), reverse=True)[:5]
        if outliers:
            print("- 偏差最大的 5 行：")
            for p in outliers:
                print(
                    f"  - A#L{p['a_index']} ({fmt_ms(p['a_start_ms'])}) vs B#L{p['b_index']} "
                    f"({fmt_ms(p['b_start_ms'])}) -> {p['delta_ms']:+d} ms | {p['text']}"
                )
    if args.export_json:
        print(f"\n已导出 JSON：{args.export_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
