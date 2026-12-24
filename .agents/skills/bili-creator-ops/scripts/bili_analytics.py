"""B 站 UP 主赛道分位数对标、账号稿件体检与单视频流量漏斗诊断（基于只读 WBI 接口）。"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
BILI_SCRIPTS = ROOT / ".agents" / "skills" / "rem-bili-download" / "scripts"
sys.path.insert(0, str(BILI_SCRIPTS))
import bili  # noqa: E402


def pct(num: int | float, den: int | float) -> float:
    if not den or den <= 0:
        return 0.0
    return round((float(num) / float(den)) * 100.0, 3)


def quantile_summary(values: list[float]) -> dict[str, float]:
    if not values:
        return {"min": 0.0, "p25": 0.0, "p50": 0.0, "p75": 0.0, "p90": 0.0, "max": 0.0, "mean": 0.0}
    ordered = sorted(values)

    def pick(q: float) -> float:
        if len(ordered) == 1:
            return round(ordered[0], 3)
        pos = (len(ordered) - 1) * q
        lo = int(pos)
        hi = min(lo + 1, len(ordered) - 1)
        frac = pos - lo
        return round(ordered[lo] * (1 - frac) + ordered[hi] * frac, 3)

    return {
        "min": round(ordered[0], 3),
        "p25": pick(0.25),
        "p50": pick(0.50),
        "p75": pick(0.75),
        "p90": pick(0.90),
        "max": round(ordered[-1], 3),
        "mean": round(statistics.fmean(ordered), 3),
    }


def enrich_video_metrics(client: bili.BiliClient, bvid: str) -> dict[str, object]:
    view = client.get_api_json("/x/web-interface/view", {"bvid": bvid})["data"]
    tags_resp = client.get_api_json("/x/tag/archive/tags", {"bvid": bvid}).get("data") or []
    tags = [str(t.get("tag_name")).strip() for t in tags_resp if t.get("tag_name")]

    stat = view.get("stat") or {}
    views = int(stat.get("view") or 0)
    likes = int(stat.get("like") or 0)
    coins = int(stat.get("coin") or 0)
    favs = int(stat.get("favorite") or 0)
    danmaku = int(stat.get("danmaku") or 0)
    replies = int(stat.get("reply") or 0)
    shares = int(stat.get("share") or 0)

    pub_ts = view.get("pubdate")
    pub_utc = (
        time.strftime("%Y-%m-%d %H:%M", time.gmtime(pub_ts))
        if isinstance(pub_ts, (int, float)) and pub_ts > 0
        else None
    )
    title = str(view.get("title") or "")
    return {
        "bvid": bvid,
        "title": title,
        "title_len": len(title),
        "author": (view.get("owner") or {}).get("name"),
        "mid": str((view.get("owner") or {}).get("mid") or ""),
        "pubdate_utc": pub_utc,
        "duration_s": int(view.get("duration") or 0),
        "tid": view.get("tid"),
        "tid_v2": view.get("tid_v2"),
        "tname": view.get("tname") or None,
        "copyright": "original" if view.get("copyright") == 1 else "repost",
        "views": views,
        "likes": likes,
        "coins": coins,
        "favorites": favs,
        "danmaku": danmaku,
        "replies": replies,
        "shares": shares,
        "rates_pct": {
            "like_rate": pct(likes, views),
            "coin_rate": pct(coins, views),
            "fav_rate": pct(favs, views),
            "danmaku_rate": pct(danmaku, views),
            "reply_rate": pct(replies, views),
            "triple_rate": pct(likes + coins + favs, views),
        },
        "tags": tags,
    }


def cmd_benchmark(
    client: bili.BiliClient,
    keyword: str,
    order: str = "click",
    limit: int = 12,
) -> dict[str, object]:
    sr = bili.cmd_search(client, keyword, order=order, limit=min(max(limit, 1), 25))
    bvids = [str(it["bvid"]) for it in sr["items"] if it.get("bvid")][:limit]
    videos: list[dict[str, object]] = []
    tag_counter: Counter[str] = Counter()
    tid_counter: Counter[str] = Counter()

    for bv in bvids:
        try:
            info = enrich_video_metrics(client, bv)
            videos.append(info)
            tag_counter.update(info["tags"])  # type: ignore[arg-type]
            tid_label = f"tid={info['tid']}/v2={info['tid_v2']}"
            tid_counter[tid_label] += 1
        except bili.BiliError:
            continue

    if not videos:
        raise bili.BiliError("未能获取到有效的赛道样本视频")

    return {
        "keyword": keyword,
        "order": order,
        "sample_count": len(videos),
        "benchmarks": {
            "views": quantile_summary([float(v["views"]) for v in videos]),
            "like_rate_pct": quantile_summary([float(v["rates_pct"]["like_rate"]) for v in videos]),  # type: ignore[index]
            "coin_rate_pct": quantile_summary([float(v["rates_pct"]["coin_rate"]) for v in videos]),  # type: ignore[index]
            "fav_rate_pct": quantile_summary([float(v["rates_pct"]["fav_rate"]) for v in videos]),  # type: ignore[index]
            "triple_rate_pct": quantile_summary([float(v["rates_pct"]["triple_rate"]) for v in videos]),  # type: ignore[index]
            "danmaku_rate_pct": quantile_summary([float(v["rates_pct"]["danmaku_rate"]) for v in videos]),  # type: ignore[index]
            "title_len": quantile_summary([float(v["title_len"]) for v in videos]),
        },
        "top_tags": [{"tag": t, "count": c} for t, c in tag_counter.most_common(20)],
        "partition_distribution": [{"partition": p, "count": c} for p, c in tid_counter.most_common()],
        "videos": videos,
    }


def resolve_default_uid(client: bili.BiliClient) -> str:
    nav = client.get_api_json("/x/web-interface/nav", wbi=False)
    mid = (nav.get("data") or {}).get("mid")
    if not mid:
        raise bili.BiliError("未传 UID 且当前 .env BILIBILI_COOKIE 未登录，请传入目标 UP 主数字 UID")
    return str(mid)


def cmd_account(
    client: bili.BiliClient,
    uid: str | None = None,
    order: str = "pubdate",
    limit: int = 12,
) -> dict[str, object]:
    target_uid = str(uid).strip() if uid else resolve_default_uid(client)
    if not target_uid.isdigit():
        raise bili.BiliError("UID 必须为纯数字")

    ps = min(max(limit, 1), 25)
    arc = client.get_api_json(
        "/x/space/wbi/arc/search",
        {"mid": target_uid, "ps": ps, "pn": 1, "order": order},
        wbi=True,
        need_buvid=True,
    )
    vlist = (((arc.get("data") or {}).get("list") or {}).get("vlist")) or []
    bvids = [str(row.get("bvid")) for row in vlist if row.get("bvid")][:ps]
    if not bvids:
        raise bili.BiliError(f"未在 UID={target_uid} 空间检索到公开投稿")

    videos = [enrich_video_metrics(client, bv) for bv in bvids]
    total_views = sum(int(v["views"]) for v in videos)
    top_by_views = max(videos, key=lambda x: int(x["views"]))
    top_by_coin_rate = max(videos, key=lambda x: float(x["rates_pct"]["coin_rate"]))  # type: ignore[index]

    return {
        "uid": target_uid,
        "author": videos[0]["author"],
        "order": order,
        "sample_count": len(videos),
        "concentration": {
            "total_sample_views": total_views,
            "top1_bvid": top_by_views["bvid"],
            "top1_title": top_by_views["title"],
            "top1_view_share_pct": pct(int(top_by_views["views"]), total_views),
            "highest_coin_rate_bvid": top_by_coin_rate["bvid"],
            "highest_coin_rate_title": top_by_coin_rate["title"],
            "highest_coin_rate_pct": top_by_coin_rate["rates_pct"]["coin_rate"],  # type: ignore[index]
        },
        "summary": {
            "views": quantile_summary([float(v["views"]) for v in videos]),
            "coin_rate_pct": quantile_summary([float(v["rates_pct"]["coin_rate"]) for v in videos]),  # type: ignore[index]
            "fav_rate_pct": quantile_summary([float(v["rates_pct"]["fav_rate"]) for v in videos]),  # type: ignore[index]
            "triple_rate_pct": quantile_summary([float(v["rates_pct"]["triple_rate"]) for v in videos]),  # type: ignore[index]
        },
        "videos": videos,
    }


def cmd_diagnose(
    client: bili.BiliClient,
    target: str,
    benchmark_kw: str | None = None,
    limit: int = 12,
) -> dict[str, object]:
    parsed = bili.parse_video_target(target, client=client)
    if not parsed.get("bvid"):
        view, _ = bili.fetch_view_detail(client, target)
        bvid = str(view["bvid"])
    else:
        bvid = str(parsed["bvid"])

    video = enrich_video_metrics(client, bvid)
    if not benchmark_kw:
        benchmark_kw = " ".join(video["tags"][:3]) if video["tags"] else str(video["title"])[:12]

    bench = cmd_benchmark(client, benchmark_kw, order="click", limit=limit)
    bm = bench["benchmarks"]
    v_views = float(video["views"])
    v_coin = float(video["rates_pct"]["coin_rate"])  # type: ignore[index]
    v_fav = float(video["rates_pct"]["fav_rate"])  # type: ignore[index]

    findings: list[str] = []
    if (v_coin >= bm["coin_rate_pct"]["p50"] or v_fav >= bm["fav_rate_pct"]["p50"]) and v_views < bm["views"]["p50"]:  # type: ignore[index]
        findings.append(
            "高内容认可度、低曝光突破（酒香巷子深）：硬币率或收藏率已达同赛道高播中位数以上，但播放量偏低；主要瓶颈在【封面手机小图辨识度】、【标题前18字点击钩子】或【缺少官方活动话题扶持】。"
        )
    elif v_views >= bm["views"]["p50"] and v_coin < bm["coin_rate_pct"]["p25"]:  # type: ignore[index]
        findings.append(
            "高点击破圈、低硬币转化：流量入口打开了，但深度价值共鸣偏弱；建议在最高能画面处配章节标记与置顶技术幕后揭秘引导三连。"
        )
    elif v_views >= bm["views"]["p75"] and v_coin >= bm["coin_rate_pct"]["p50"]:  # type: ignore[index]
        findings.append("点击与深度互动双优：处于赛道头部表现区间，可将该稿件的封面构图与标题句式沉淀为系列模板。")
    else:
        findings.append("曝光与互动均低于赛道高播中位数：需同时排查发布时段（是否转码完再定时发）、前15秒留存画面与封面标题吸引力。")

    bench_top_tags = [row["tag"] for row in bench["top_tags"][:10]]  # type: ignore[index]
    missing_hot_tags = [t for t in bench_top_tags if t not in video["tags"]]  # type: ignore[operator]

    return {
        "video": video,
        "benchmark_keyword": benchmark_kw,
        "benchmark_medians": {
            "views_p50": bm["views"]["p50"],  # type: ignore[index]
            "views_p75": bm["views"]["p75"],  # type: ignore[index]
            "coin_rate_p50_pct": bm["coin_rate_pct"]["p50"],  # type: ignore[index]
            "fav_rate_p50_pct": bm["fav_rate_pct"]["p50"],  # type: ignore[index]
            "triple_rate_p50_pct": bm["triple_rate_pct"]["p50"],  # type: ignore[index]
        },
        "diagnosis": findings,
        "suggested_hot_tags_not_used": missing_hot_tags[:8],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--env", type=Path, help="指定 .env 路径（默认仓库根目录 .env）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_bm = sub.add_parser("benchmark", help="对标同赛道高播视频的播放与三连分位数、标签池和分区", allow_abbrev=False)
    p_bm.add_argument("keyword", help="赛道检索关键词")
    p_bm.add_argument("--order", choices=bili.SEARCH_ORDERS, default="click")
    p_bm.add_argument("--limit", type=int, default=12)

    p_acc = sub.add_parser("account", help="分析指定 UP 主（默认当前登录账号）稿件互动率与爆款集中度", allow_abbrev=False)
    p_acc.add_argument("uid", nargs="?", help="目标 UP 主数字 UID（省略则用当前登录账号）")
    p_acc.add_argument("--order", choices=("pubdate", "click", "stow"), default="pubdate")
    p_acc.add_argument("--limit", type=int, default=12)

    p_diag = sub.add_parser("diagnose", help="诊断单支视频在同赛道基准下的流量漏斗卡点", allow_abbrev=False)
    p_diag.add_argument("target", help="BV 号或视频链接")
    p_diag.add_argument("--benchmark", dest="benchmark_kw", help="对标赛道关键词（省略则按稿件前3个标签自动匹配）")
    p_diag.add_argument("--limit", type=int, default=10)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        ns = parser.parse_args(argv)
        cfg = bili.load_runtime_config(env_path=ns.env)
        client = bili.BiliClient(
            api_base=str(cfg["api_base"]),
            cookie_jar=dict(cfg["cookie_jar"]),  # type: ignore[arg-type]
        )
        if ns.command == "benchmark":
            res = cmd_benchmark(client, ns.keyword, order=ns.order, limit=ns.limit)
        elif ns.command == "account":
            res = cmd_account(client, uid=ns.uid, order=ns.order, limit=ns.limit)
        elif ns.command == "diagnose":
            res = cmd_diagnose(client, ns.target, benchmark_kw=ns.benchmark_kw, limit=ns.limit)
        else:
            raise bili.BiliError(f"未知命令：{ns.command}")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        msg = str(exc) if isinstance(exc, bili.BiliError) else "分析请求失败，请检查网络连接或参数"
        print(json.dumps({"error": msg}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
