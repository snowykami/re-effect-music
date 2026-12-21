"""REM 音乐词谱检索助手：生成多站检索式/直达链接，查询并下载 AMLL TTML 与 LRCLIB 歌词。"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "rem-music-tools/0.1 (https://github.com/snowykami/re-effect-music)"
AMLL_RAW_BASE = "https://raw.githubusercontent.com/amll-dev/amll-ttml-db/main"
AMLL_INDEX_URL = f"{AMLL_RAW_BASE}/metadata/raw-lyrics-index.jsonl"
AMLL_INDEX_CACHE = Path(tempfile.gettempdir()) / "rem-amll-raw-lyrics-index.jsonl"
AMLL_INDEX_TTL = 6 * 3600
LRCLIB_SEARCH = "https://lrclib.net/api/search"

AMLL_FOLDERS = {
    "ncm": "ncm-lyrics",
    "qq": "qq-lyrics",
    "spotify": "spotify-lyrics",
    "am": "am-lyrics",
    "raw": "raw-lyrics",
}


def http_get_json(url: str, timeout: int = 15) -> object:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json, application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_get_bytes(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def build_queries(
    title: str,
    artist: str = "",
    en_title: str = "",
    jp_title: str = "",
    source: str = "",
) -> dict:
    """按项目 docs/music/sources.md 规则生成中/日/英检索式和直达链接。"""
    base_title = title.strip()
    en = (en_title or base_title).strip()
    jp = (jp_title or base_title).strip()
    ctx = " ".join(p for p in [source.strip(), artist.strip()] if p)
    q = urllib.parse.quote

    queries = {
        "zh": [
            f'"{base_title}" {ctx} 扒谱 多轨 MIDI'.replace("  ", " ").strip(),
            f'"{base_title}" {ctx} 总谱 mscz MusicXML'.replace("  ", " ").strip(),
            f'"{base_title}" {ctx} 工程配布 SVP VSQX UST'.replace("  ", " ").strip(),
        ],
        "en": [
            f'"{en}" {ctx} multitrack MIDI recreation'.replace("  ", " ").strip(),
            f'"{en}" {ctx} transcription MusicXML'.replace("  ", " ").strip(),
            f'"{en}" {ctx} piano arrangement sheet music MIDI'.replace("  ", " ").strip(),
        ],
        "jp": [
            f'"{jp}" {ctx} 耳コピ MIDI 配布'.replace("  ", " ").strip(),
            f'"{jp}" {ctx} UST配布'.replace("  ", " ").strip(),
            f'"{jp}" {ctx} バンドスコア ピアノ 楽譜'.replace("  ", " ").strip(),
        ],
    }

    primary = f"{base_title} {artist}".strip()
    primary_en = f"{en} {artist}".strip()
    links = [
        {
            "site": "MidiShow",
            "focus": "中文 / ACG / 游戏 / 多人合奏 MIDI",
            "url": f"https://www.midishow.com/search/result?q={q(base_title)}",
            "note": "试听并展开通道与乐器表，排查原琴/光遇/FF14/简易版",
        },
        {
            "site": "MuseScore",
            "focus": "钢琴 / 室内乐 / 管弦改编 (MSCZ / MusicXML / MIDI)",
            "url": f"https://musescore.com/sheetmusic?text={q(primary_en)}",
            "note": "逐谱核对可下载格式与账户条件",
        },
        {
            "site": "Bilibili",
            "focus": "扒谱 / 调声工程配布 / 总谱滚动视频",
            "url": f"https://search.bilibili.com/all?keyword={q(base_title + ' MIDI 扒谱')}",
            "note": "查简介与置顶评论中的配布条款、网盘密码与有效期",
        },
        {
            "site": "YouTube",
            "focus": "演奏视频配套 MIDI / 钢琴改编",
            "url": f"https://www.youtube.com/results?search_query={q(primary_en + ' MIDI sheet music')}",
            "note": "从视频简介追溯作者主页、MediaFire / Patreon / Ko-fi",
        },
        {
            "site": "Niconico",
            "focus": "日系耳コピ / UST / 调声配布",
            "url": f"https://www.nicovideo.jp/search/{q(jp + ' MIDI')}",
            "note": "核对配布许可与 BPM",
        },
        {
            "site": "BitMidi",
            "focus": "英文歌 / 通用 MIDI 曲库",
            "url": f"https://bitmidi.com/search?q={q(en)}",
            "note": "下载后试听并检查音轨完整性",
        },
        {
            "site": "AMLL TTML DB (GitHub)",
            "focus": "逐字歌词 / 多歌手 / 译文 TTML",
            "url": f"https://github.com/search?q={q(f'repo:amll-dev/amll-ttml-db {base_title}')}&type=code",
            "note": "也可直接用本脚本 `amll` 子命令按平台 ID 拉取",
        },
        {
            "site": "LRCLIB",
            "focus": "开放同步 LRC 歌词（无 TTML 时备选）",
            "url": f"https://lrclib.net/search/{q(primary)}",
            "note": "可直接用本脚本 `lrclib` 子命令检索下载",
        },
    ]

    return {
        "input": {
            "title": base_title,
            "artist": artist,
            "en_title": en,
            "jp_title": jp,
            "source": source,
        },
        "queries": queries,
        "links": links,
        "exclude_keywords": ["原琴", "光遇", "FF14", "蛋仔", "简易版", "新手版", "单手版"],
    }


def cmd_queries(args: argparse.Namespace) -> int:
    data = build_queries(args.title, args.artist, args.en, args.jp, args.source)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    print(f"# 词谱检索包 · {data['input']['title']}")
    if data["input"]["artist"] or data["input"]["source"]:
        meta = " / ".join(p for p in [data["input"]["artist"], data["input"]["source"]] if p)
        print(f"关联信息：{meta}")
    print("\n## 建议检索式")
    for lang, label in [("zh", "中文"), ("en", "英文"), ("jp", "日文")]:
        print(f"\n### {label}")
        for q in data["queries"][lang]:
            print(f"- `{q}`")
    print("\n## 直达检索链接")
    for item in data["links"]:
        print(f"- **{item['site']}**（{item['focus']}）：{item['url']}")
        print(f"  - 注意：{item['note']}")
    print("\n## 筛选排查项")
    print("- 找原调全音域版本时，避开：" + "、".join(data["exclude_keywords"]))
    return 0


def load_amll_index(refresh: bool = False) -> list[dict]:
    need_fetch = refresh or not AMLL_INDEX_CACHE.exists()
    if not need_fetch:
        age = time.time() - AMLL_INDEX_CACHE.stat().st_mtime
        need_fetch = age > AMLL_INDEX_TTL
    if need_fetch:
        raw = http_get_bytes(AMLL_INDEX_URL, timeout=30)
        AMLL_INDEX_CACHE.write_bytes(raw)

    entries = []
    for line in AMLL_INDEX_CACHE.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        meta: dict[str, list[str]] = {}
        for pair in obj.get("metadata", []):
            if isinstance(pair, list) and len(pair) == 2 and isinstance(pair[1], list):
                meta.setdefault(pair[0], []).extend(str(v) for v in pair[1])
        raw_file = obj.get("rawLyricFile", "")
        if raw_file:
            entries.append(
                {
                    "file": raw_file,
                    "raw_url": f"{AMLL_RAW_BASE}/raw-lyrics/{raw_file}",
                    "musicName": meta.get("musicName", []),
                    "artists": meta.get("artists", []),
                    "album": meta.get("album", []),
                    "ncm": meta.get("ncmMusicId", []),
                    "qq": meta.get("qqMusicId", []),
                    "spotify": meta.get("spotifyId", []),
                    "am": meta.get("appleMusicId", []),
                }
            )
    return entries


def cmd_amll(args: argparse.Namespace) -> int:
    if args.song_id and not args.query:
        folder = AMLL_FOLDERS[args.platform]
        rel_path = f"{folder}/{args.song_id}.ttml"
        raw_url = f"{AMLL_RAW_BASE}/{rel_path}"
        try:
            content = http_get_bytes(raw_url)
        except urllib.error.HTTPError as exc:
            print(f"未在 {rel_path} 直接命中（HTTP {exc.code}），尝试查 raw-lyrics 索引...", file=sys.stderr)
            try:
                hits = [
                    e
                    for e in load_amll_index(args.refresh)
                    if args.song_id in e.get(args.platform, [])
                    or args.song_id in (e["ncm"] + e["qq"] + e["spotify"] + e["am"])
                ]
            except Exception as idx_exc:
                print(f"索引查询失败：{idx_exc}", file=sys.stderr)
                return 1
            if not hits:
                print(f"AMLL TTML DB 中未收录 ID={args.song_id}，建议尝试 `lrclib` 或本地歌词缓存。", file=sys.stderr)
                return 1
            chosen = hits[-1]
            content = http_get_bytes(chosen["raw_url"])
            raw_url = chosen["raw_url"]
        except urllib.error.URLError as exc:
            print(f"网络请求失败：{exc.reason}", file=sys.stderr)
            return 1

        if args.output:
            out = Path(args.output)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(content)
            print(f"已下载 AMLL TTML：{out}（{len(content)} 字节，来源 {raw_url}）")
        else:
            print(f"命中：{raw_url}（{len(content)} 字节，追加 -o <路径> 可直接下载）")
        return 0

    if not args.query:
        print("请提供 --id <平台歌曲ID> 或 --query <关键词>", file=sys.stderr)
        return 2

    try:
        entries = load_amll_index(args.refresh)
    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        print(f"拉取 AMLL 索引失败：{exc}", file=sys.stderr)
        return 1

    terms = [t.lower() for t in args.query.split() if t.strip()]
    results = []
    for e in reversed(entries):
        hay = " ".join(e["musicName"] + e["artists"] + e["album"] + e["ncm"] + e["qq"] + e["spotify"] + e["am"]).lower()
        if all(t in hay for t in terms):
            results.append(e)
            if len(results) >= args.limit:
                break

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0
    if not results:
        print(f"AMLL 索引中未搜到匹配项（共检索 {len(entries)} 条）")
        return 0

    for idx, item in enumerate(results, 1):
        name = " / ".join(item["musicName"]) or "-"
        artists = ", ".join(item["artists"]) or "-"
        ids = []
        for k in ("ncm", "qq", "spotify", "am"):
            if item[k]:
                ids.append(f"{k}:{','.join(item[k])}")
        id_str = f" [{'; '.join(ids)}]" if ids else ""
        print(f"{idx}. {name} - {artists}{id_str}\n   {item['raw_url']}")

    if args.download is not None:
        pick = args.download - 1
        if pick < 0 or pick >= len(results):
            print(f"--download 序号超出范围（1–{len(results)}）", file=sys.stderr)
            return 2
        chosen = results[pick]
        content = http_get_bytes(chosen["raw_url"])
        out = Path(args.output or chosen["file"])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(content)
        print(f"\n已下载 AMLL TTML：{out}（{len(content)} 字节）")
    return 0


def cmd_lrclib(args: argparse.Namespace) -> int:
    params = {}
    if args.query:
        params["q"] = args.query
    if args.title:
        params["track_name"] = args.title
    if args.artist:
        params["artist_name"] = args.artist
    if not params:
        print("请至少提供 --query 或 --title", file=sys.stderr)
        return 2

    url = f"{LRCLIB_SEARCH}?{urllib.parse.urlencode(params)}"
    try:
        rows = http_get_json(url)
    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        print(f"LRCLIB 请求失败：{exc}", file=sys.stderr)
        return 1

    if not isinstance(rows, list):
        print("LRCLIB 返回格式异常", file=sys.stderr)
        return 1

    rows = rows[: args.limit]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    if not rows:
        print("LRCLIB 未找到匹配曲目")
        return 0

    for idx, row in enumerate(rows, 1):
        dur = row.get("duration") or 0
        mins, secs = divmod(int(round(dur)), 60)
        has_sync = "有同步LRC" if row.get("syncedLyrics") else "仅纯文本"
        print(
            f"{idx}. [id={row.get('id')}] {row.get('trackName')} - {row.get('artistName')} "
            f"({mins:02d}:{secs:02d}, {has_sync}, 专辑: {row.get('albumName') or '-'})"
        )

    if args.download is not None:
        pick = args.download - 1
        if pick < 0 or pick >= len(rows):
            print(f"--download 序号超出范围（1–{len(rows)}）", file=sys.stderr)
            return 2
        chosen = rows[pick]
        text = chosen.get("syncedLyrics") or chosen.get("plainLyrics") or ""
        if not text:
            print("所选条目没有歌词内容", file=sys.stderr)
            return 1
        out = Path(args.output or f"{chosen.get('id')}.lrc")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + ("\n" if not text.endswith("\n") else ""), encoding="utf-8")
        print(f"\n已保存歌词到：{out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="REM 音乐词谱检索助手（检索式生成 + AMLL TTML / LRCLIB 拉取）"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_q = sub.add_parser("queries", help="按曲名生成多平台检索式和直达搜索链接")
    p_q.add_argument("title", help="歌曲主标题")
    p_q.add_argument("--artist", default="", help="歌手或作曲者")
    p_q.add_argument("--en", default="", help="英文名（可选）")
    p_q.add_argument("--jp", default="", help="日文名（可选）")
    p_q.add_argument("--source", default="", help="所属游戏 / 动画 / OST 名称（可选）")
    p_q.add_argument("--json", action="store_true", help="输出 JSON")
    p_q.set_defaults(func=cmd_queries)

    p_a = sub.add_parser("amll", help="按关键词或平台歌曲 ID 检索并下载 AMLL TTML DB 逐字歌词")
    p_a.add_argument(
        "--platform",
        choices=list(AMLL_FOLDERS),
        default="ncm",
        help="平台目录（默认 ncm=网易云）",
    )
    p_a.add_argument("--id", dest="song_id", default="", help="平台歌曲 ID（如网易云 1911225302）")
    p_a.add_argument("--query", default="", help="按歌名/艺人/专辑/ID 检索 AMLL 索引（无需 GitHub 登录）")
    p_a.add_argument("--download", type=int, default=None, help="检索模式下直接下载第 N 条（从 1 开始）")
    p_a.add_argument("--refresh", action="store_true", help="强制刷新本地 AMLL 索引缓存")
    p_a.add_argument("-o", "--output", default="", help="保存下载的 .ttml 文件路径")
    p_a.add_argument("--limit", type=int, default=10, help="最多返回条数")
    p_a.add_argument("--json", action="store_true", help="输出 JSON")
    p_a.set_defaults(func=cmd_amll)

    p_l = sub.add_parser("lrclib", help="通过 LRCLIB 公开 API 检索并下载同步 LRC 歌词")
    p_l.add_argument("--query", default="", help="自由关键词")
    p_l.add_argument("--title", default="", help="精确歌名")
    p_l.add_argument("--artist", default="", help="精确歌手")
    p_l.add_argument("--limit", type=int, default=8, help="最多返回条数")
    p_l.add_argument("--download", type=int, default=None, help="下载第 N 条（从 1 开始）")
    p_l.add_argument("-o", "--output", default="", help="下载保存路径")
    p_l.add_argument("--json", action="store_true", help="输出 JSON")
    p_l.set_defaults(func=cmd_lrclib)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
