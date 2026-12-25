"""REM 预览产物、遗留审片目录与临时实例通用盘点及一键清理脚本。

分类约定：
1. 核心运行态白名单（永久保护）：
   engine/out/ 下的 assets, covers, director, fonts, ide-bin, maps, packs, references, rem, sets, workspaces
   以及 rem-*.jar, REM-Stage.zip, THIRD_PARTY_LICENSES.txt, last-workspace, REM-private-*.zip
2. 正式成片与母带（永久保护）：
   engine/out/release-* 文件或目录（仅对目录内已完成使命的 .f32 / 临时 .wav / *-checking.mov 中间文件单独回收）
3. 预览与未标记遗留产物（清理目标）：
   engine/out/preview-* 文件或目录、engine/out/ 下未带前缀的散落审片目录与测试音视频/截图/日志、
   系统临时目录下的 rem-* 孤儿实例（rem-preview-*, rem-director-*, rem-test-*, rem-isolated-*, rem-pack-*, rem-stage-*, rem-lyrics-*）。

默认只读盘点；传入 --clean 时将确认可清理且未被进程占用、非近期活跃的项移入 macOS 废纸篓（不清空废纸篓）。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "engine/out"
TEMP_ROOT = Path(tempfile.gettempdir())

PROTECTED_DIRS = {
    "assets",
    "covers",
    "director",
    "fonts",
    "ide-bin",
    "maps",
    "packs",
    "references",
    "rem",
    "sets",
    "workspaces",
}

PROTECTED_FILE_PATTERNS = (
    re.compile(r"^rem-[a-z0-9_-]+\.jar$"),
    re.compile(r"^REM-Stage\.zip$"),
    re.compile(r"^REM-private-[A-Za-z0-9._-]+\.zip$"),
    re.compile(r"^THIRD_PARTY_LICENSES\.txt$"),
    re.compile(r"^last-workspace$"),
    re.compile(r"^\.DS_Store$"),
)

TEMP_PREFIXES = (
    "rem-preview-",
    "rem-director-",
    "rem-test-",
    "rem-isolated-",
    "rem-pack-",
    "rem-stage-",
    "rem-lyrics-",
)

CACHE_PATHS = (
    ROOT / "studio/remotion/node_modules/.cache",
)


@dataclass
class Candidate:
    category: str
    path: Path
    size: int
    mtime: float
    reason: str
    protected_reason: str | None = None


def has_keep_marker(path: Path) -> bool:
    if Path(str(path) + ".keep").exists():
        return True
    if path.is_dir() and (path / ".keep").exists():
        return True
    return False


def is_core_protected(path: Path) -> bool:
    name = path.name
    if path.parent == OUT and path.is_dir() and name in PROTECTED_DIRS:
        return True
    if path.parent == OUT and path.is_file():
        return any(p.match(name) for p in PROTECTED_FILE_PATTERNS)
    return False


def active_command_text() -> str:
    try:
        r = subprocess.run(
            ["ps", "-axo", "command="],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5,
        )
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""


def collect_open_paths(*roots: Path) -> set[Path]:
    """一次性收集指定根目录下正被进程打开的文件路径，避免逐文件调用 lsof 卡顿。"""
    existing = [str(r) for r in roots if r.exists()]
    if not existing:
        return set()
    opened: set[Path] = set()
    try:
        r = subprocess.run(
            ["lsof", "-Fn", *[arg for d in existing for arg in ("+d", d)]],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=8,
        )
        for line in r.stdout.splitlines():
            if line.startswith("n/"):
                opened.add(Path(line[1:]))
    except Exception:
        pass
    return opened


def is_open_path(path: Path, opened_set: set[Path]) -> bool:
    if path in opened_set:
        return True
    if path.is_dir():
        return any(op == path or path in op.parents for op in opened_set)
    return False


def dir_stats(path: Path) -> tuple[int, float, float]:
    """返回 (总字节数, 最新修改时间, 最旧修改时间)，忽略符号链接目标。"""
    total = 0
    newest = path.stat().st_mtime
    oldest = newest
    for root_dir, dirs, files in os.walk(path, followlinks=False):
        base = Path(root_dir)
        for d in list(dirs):
            dp = base / d
            if dp.is_symlink():
                dirs.remove(d)
        for f in files:
            fp = base / f
            if fp.is_symlink():
                continue
            try:
                st = fp.stat()
            except OSError:
                continue
            total += st.st_size
            if st.st_mtime > newest:
                newest = st.st_mtime
            if st.st_mtime < oldest:
                oldest = st.st_mtime
    return total, newest, oldest


def check_protection(
    path: Path,
    mtime: float,
    now: float,
    active_seconds: float,
    ps_text: str,
    opened_set: set[Path] | None = None,
) -> str | None:
    if path.is_symlink():
        return "符号链接"
    if has_keep_marker(path):
        return ".keep 保留标记"
    if path.is_file():
        try:
            if path.stat().st_nlink != 1:
                return "多硬链接文件"
        except OSError:
            return "状态读取失败"
    resolved_str = str(path.resolve())
    raw_str = str(path)
    if raw_str in ps_text or resolved_str in ps_text or (path.parent == OUT and f"out/{path.name}" in ps_text):
        return "活跃进程命令行引用"
    if active_seconds > 0 and (now - mtime) < active_seconds:
        mins = max(1, round((now - mtime) / 60))
        return f"近期活跃 ({mins} 分钟前)"
    if opened_set is not None and is_open_path(path, opened_set):
        return "文件正被进程打开"
    return None


def scan_release_intermediates(
    release_dir: Path,
    now: float,
    active_seconds: float,
    ps_text: str,
) -> list[Candidate]:
    """仅扫描 release-* 目录内部已完成封装后遗留的未压缩中间文件，绝不触碰 .mov/.mp4/.flac 母带。"""
    results: list[Candidate] = []
    for p in sorted(release_dir.iterdir()):
        if p.is_symlink() or not p.is_file():
            continue
        reason = None
        if p.suffix == ".f32":
            reason = "release 目录未压缩浮点中间音轨 (.f32)"
        elif p.name == "piano96.wav" and any(release_dir.glob("*.flac")):
            reason = "release 目录临时合成钢琴源 (piano96.wav)"
        elif p.suffix == ".wav" and p.with_suffix(".flac").is_file():
            reason = f"已封装为 {p.stem}.flac 的临时 WAV"
        elif p.name.endswith("-checking.mov"):
            reason = "未完成校验的临时封装文件"
        if reason:
            st = p.stat()
            prot = check_protection(p, st.st_mtime, now, active_seconds, ps_text)
            results.append(Candidate("release-中间文件", p, st.st_size, st.st_mtime, reason, prot))
    return results


def scan_candidates(
    active_minutes: float,
    include_caches: bool,
    include_temp: bool = True,
) -> tuple[list[Candidate], list[tuple[str, Path, int]]]:
    now = time.time()
    active_seconds = max(0.0, active_minutes * 60.0)
    ps_text = active_command_text()
    candidates: list[Candidate] = []
    kept_summary: list[tuple[str, Path, int]] = []

    if OUT.is_dir():
        for entry in sorted(OUT.iterdir(), key=lambda p: p.name.lower()):
            if entry.name == ".DS_Store":
                continue
            if entry.is_symlink():
                kept_summary.append(("符号链接保护", entry, 0))
                continue
            if is_core_protected(entry):
                sz = dir_stats(entry)[0] if entry.is_dir() else entry.stat().st_size
                kept_summary.append(("核心运行态", entry, sz))
                continue

            name = entry.name
            if name.startswith("release-"):
                sz = dir_stats(entry)[0] if entry.is_dir() else entry.stat().st_size
                kept_summary.append(("正式成片/母带", entry, sz))
                if entry.is_dir():
                    candidates.extend(scan_release_intermediates(entry, now, active_seconds, ps_text))
                continue

            is_tagged_preview = name.startswith("preview-")
            cat = "preview-预览" if is_tagged_preview else "未标记遗留"
            reason = "带 preview- 标记的预览产物" if is_tagged_preview else "engine/out 下未带前缀的遗留产物"

            if entry.is_file():
                st = entry.stat()
                prot = check_protection(entry, st.st_mtime, now, active_seconds, ps_text)
                candidates.append(Candidate(cat, entry, st.st_size, st.st_mtime, reason, prot))
            elif entry.is_dir():
                sz, newest, oldest = dir_stats(entry)
                dir_prot = check_protection(entry, newest, now, active_seconds, ps_text)
                # 如果目录因内部有近期活跃文件被保护，但里面同时存在已过期的旧大文件，则降级逐项扫描目录内过期文件
                if dir_prot and dir_prot.startswith("近期活跃") and (now - oldest) >= active_seconds:
                    for sub in sorted(entry.iterdir(), key=lambda p: p.name.lower()):
                        if sub.name == ".DS_Store":
                            continue
                        if sub.is_file():
                            st = sub.stat()
                            sub_prot = check_protection(sub, st.st_mtime, now, active_seconds, ps_text)
                            candidates.append(
                                Candidate(cat, sub, st.st_size, st.st_mtime, f"{entry.name}/ 内文件", sub_prot)
                            )
                        elif sub.is_dir():
                            sub_sz, sub_newest, _ = dir_stats(sub)
                            sub_prot = check_protection(sub, sub_newest, now, active_seconds, ps_text)
                            candidates.append(
                                Candidate(cat, sub, sub_sz, sub_newest, f"{entry.name}/ 内子目录", sub_prot)
                            )
                else:
                    candidates.append(Candidate(cat, entry, sz, newest, reason, dir_prot))

    if include_temp and TEMP_ROOT.is_dir():
        for entry in sorted(TEMP_ROOT.iterdir(), key=lambda p: p.name.lower()):
            if not entry.name.startswith(TEMP_PREFIXES):
                continue
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir():
                    sz, newest, _ = dir_stats(entry)
                elif entry.is_file():
                    st = entry.stat()
                    sz, newest = st.st_size, st.st_mtime
                else:
                    continue
            except OSError:
                continue
            prot = check_protection(entry, newest, now, active_seconds, ps_text)
            candidates.append(Candidate("系统临时实例", entry, sz, newest, f"$TMPDIR/{entry.name}", prot))

    if include_caches:
        for cache_dir in CACHE_PATHS:
            if cache_dir.exists() and not cache_dir.is_symlink():
                sz, newest, _ = dir_stats(cache_dir)
                prot = check_protection(cache_dir, newest, now, active_seconds, ps_text)
                candidates.append(Candidate("可再生构建缓存", cache_dir, sz, newest, "前端/视频工具缓存", prot))

    return candidates, kept_summary


def fmt_size(num_bytes: int) -> str:
    if num_bytes >= 1e9:
        return f"{num_bytes / 1e9:6.2f} GB ({num_bytes / 1024**3:5.2f} GiB)"
    return f"{num_bytes / 1e6:6.2f} MB"


def move_to_macos_trash(paths: list[Path]) -> tuple[list[Path], list[tuple[Path, str]]]:
    """调用 macOS 原生 FileManager.trashItem 批量安全移入废纸篓（不清空废纸篓，可从 Finder 放回原处）。"""
    if not paths:
        return [], []
    if sys.platform != "darwin":
        raise RuntimeError("当前仅支持在 macOS 上自动移入系统废纸篓")

    swift_code = """
import Foundation
let fm = FileManager.default
let input = FileHandle.standardInput.readDataToEndOfFile()
let lines = String(decoding: input, as: UTF8.self).split(separator: "\\n").map(String.init)
var results: [[String: String]] = []
for p in lines where !p.isEmpty {
    let url = URL(fileURLWithPath: p)
    do {
        var trashed: NSURL?
        try fm.trashItem(at: url, resultingItemURL: &trashed)
        results.append(["path": p, "status": "ok", "trash": trashed?.path ?? ""])
    } catch {
        results.append(["path": p, "status": "error", "error": error.localizedDescription])
    }
}
let out = try! JSONSerialization.data(withJSONObject: results)
FileHandle.standardOutput.write(out)
"""
    payload = "\n".join(str(p) for p in paths)
    proc = subprocess.run(
        ["swift", "-e", swift_code],
        input=payload,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"调用 macOS 废纸篓失败：{proc.stderr.strip()}")
    rows = json.loads(proc.stdout)
    moved: list[Path] = []
    failed: list[tuple[Path, str]] = []
    for row in rows:
        p = Path(row["path"])
        if row["status"] == "ok":
            moved.append(p)
        else:
            failed.append((p, row.get("error", "未知错误")))
    return moved, failed


def main() -> int:
    parser = argparse.ArgumentParser(description="盘点并安全清理 REM 过期预览、遗留目录与孤儿临时实例")
    parser.add_argument(
        "--clean",
        action="store_true",
        help="将未受保护的可清理项移入 macOS 废纸篓（默认仅只读盘点）",
    )
    parser.add_argument(
        "--active-minutes",
        type=float,
        default=60.0,
        help="保护最近 N 分钟内有修改的活跃预览或临时目录，默认 60 分钟（传 0 仅保护进程占用项）",
    )
    parser.add_argument(
        "--no-temp",
        action="store_true",
        help="跳过扫描系统 $TMPDIR 下的 rem-* 临时实例",
    )
    parser.add_argument(
        "--include-caches",
        action="store_true",
        help="同时盘点/清理 studio/remotion/node_modules/.cache 等可再生缓存",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="逐项列出全部系统临时目录明细",
    )
    args = parser.parse_args()

    candidates, kept_summary = scan_candidates(
        active_minutes=args.active_minutes,
        include_caches=args.include_caches,
        include_temp=not args.no_temp,
    )

    print("=== 受保护的核心运行态与 release-* 正式母带 ===")
    kept_total = 0
    for tag, path, sz in kept_summary:
        kept_total += sz
        rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        print(f"  [保护·{tag}] {fmt_size(sz):>20}  {rel}")
    print(f"  受保护总量：{fmt_size(kept_total)}\n")

    cleanable = [c for c in candidates if c.protected_reason is None]
    skipped = [c for c in candidates if c.protected_reason is not None]

    by_cat: dict[str, list[Candidate]] = {}
    for c in cleanable:
        by_cat.setdefault(c.category, []).append(c)

    print("=== 可清理项汇总 ===")
    for cat, items in by_cat.items():
        cat_bytes = sum(x.size for x in items)
        print(f"• {cat}：{len(items)} 项，合计 {fmt_size(cat_bytes)}")
        limit = len(items) if (args.verbose or cat != "系统临时实例") else 10
        for item in sorted(items, key=lambda x: x.size, reverse=True)[:limit]:
            rel = item.path.relative_to(ROOT) if item.path.is_relative_to(ROOT) else item.path
            ts = time.strftime("%m-%d %H:%M", time.localtime(item.mtime))
            print(f"    {fmt_size(item.size):>20}  {ts}  {rel}  ({item.reason})")
        if len(items) > limit:
            print(f"    ... 其余 {len(items) - limit} 个临时实例省略（加 --verbose 查看全部）")

    if skipped:
        skip_bytes = sum(x.size for x in skipped)
        print(f"\n=== 因近期活跃 / 进程占用 / .keep 暂时跳过的预览项（{len(skipped)} 项，{fmt_size(skip_bytes)}）===")
        for item in sorted(skipped, key=lambda x: x.size, reverse=True)[:25]:
            rel = item.path.relative_to(ROOT) if item.path.is_relative_to(ROOT) else item.path
            print(f"    [跳过·{item.protected_reason}] {fmt_size(item.size):>20}  {rel}")

    total_cleanable = sum(x.size for x in cleanable)
    print(f"\n可清理总计：{len(cleanable)} 项，{fmt_size(total_cleanable)}")

    if not args.clean:
        print("（当前为只读盘点模式，未修改任何文件；确认后添加 --clean 移入系统废纸篓）")
        return 0

    if not cleanable:
        print("没有需要清理的项目。")
        return 0

    # 执行清理前二次复核进程与 lsof 占用及修改时间，发生变动立即跳过
    print("\n正在二次核对文件状态与进程占用...")
    ps_now = active_command_text()
    opened_dirs = {x.path.parent for x in cleanable if x.path.is_relative_to(ROOT)}
    opened_now = collect_open_paths(OUT, *opened_dirs)
    verified: list[Candidate] = []
    aborted: list[tuple[Path, str]] = []
    for item in cleanable:
        p = item.path
        if not p.exists() or p.is_symlink():
            aborted.append((p, "路径已不存在或变为符号链接"))
            continue
        cur_sz, cur_mtime = (dir_stats(p)[:2] if p.is_dir() else (p.stat().st_size, p.stat().st_mtime))
        if cur_sz != item.size or abs(cur_mtime - item.mtime) > 1e-3:
            aborted.append((p, "文件大小或修改时间刚发生变动"))
            continue
        prot = check_protection(
            p,
            cur_mtime,
            time.time(),
            max(0.0, args.active_minutes * 60.0),
            ps_now,
            opened_set=opened_now,
        )
        if prot:
            aborted.append((p, prot))
            continue
        verified.append(item)

    print(f"二次校验通过 {len(verified)} 项，正在移入 macOS 废纸篓（不清空废纸篓）...")
    moved, failed = move_to_macos_trash([x.path for x in verified])
    moved_set = set(moved)
    freed_bytes = sum(x.size for x in verified if x.path in moved_set)
    out_moved_bytes = sum(x.size for x in verified if x.path in moved_set and x.path.is_relative_to(ROOT))
    tmp_moved_bytes = freed_bytes - out_moved_bytes

    print(
        f"\n清理完成：已将 {len(moved)} 项移入废纸篓，总计 {fmt_size(freed_bytes)}\n"
        f"  - 项目仓库内移出：{fmt_size(out_moved_bytes)}\n"
        f"  - 系统 $TMPDIR 移出：{fmt_size(tmp_moved_bytes)}\n"
        f"  （提示：文件仍在 macOS 废纸篓中可随时找回，清空废纸篓前系统磁盘剩余空间未必立即释放）"
    )
    if aborted:
        print(f"二次校验跳过 {len(aborted)} 项：")
        for p, why in aborted[:20]:
            print(f"  - {p}: {why}")
    if failed:
        print(f"移入废纸篓失败 {len(failed)} 项：")
        for p, err in failed[:20]:
            print(f"  - {p}: {err}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
