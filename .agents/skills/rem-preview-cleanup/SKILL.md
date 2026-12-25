---
name: rem-preview-cleanup
description: 通用盘点与清理 REM 项目的 preview-* 预览短片、未标记遗留审片目录、release-* 目录内的临时中间音频及系统 $TMPDIR 下的 rem-* 孤儿实例。永久保护核心运行态、地图存档、音源素材、.keep 标记与 release-* 正式母带。
---

从仓库根目录运行 `python3 ".agents/skills/rem-preview-cleanup/scripts/audit.py"`（默认只读盘点，加 `--include-caches` 一并检查前端/Remotion 构建缓存）。

## 前缀与保护规则

- **`preview-` 前缀（可一键回收）**：所有写入 `engine/out/` 的预览短片、截图拼图和分轮审片目录（以及 `preview.py -o` / `mux.py` 默认输出）均以 `preview-` 开头；系统 `$TMPDIR` 中的导出/测试临时实例使用 `rem-preview-*`、`rem-test-*`、`rem-isolated-*` 前缀。
- **`release-` 前缀（永久保护）**：正式全曲成片与母带目录（如 `mux.py --release` 输出或 `engine/out/release-*`）永久保留。若 `release-*` 目录内残留已完成封装的 `.f32`、`piano96.wav` 或已有同名 `.flac` 成品的临时 `.wav`，脚本会单独列为 `release-中间文件` 回收，绝不触碰 `.mov` / `.mp4` / `.flac` 母带。
- **核心运行态白名单（永久保护）**：`engine/out/` 下的 `assets`、`covers`、`director`、`fonts`、`ide-bin`、`maps`、`packs`、`references`、`rem`、`sets`、`workspaces`，以及 `rem-*.jar`、`REM-Stage.zip`、`REM-private-*.zip`、`THIRD_PARTY_LICENSES.txt`、`last-workspace`。需要手动保留的任意文件或目录可附加同名 `.keep`（或目录内 `.keep`）。
- **未标记遗留兜底**：`engine/out/` 下既不在白名单、也不带 `preview-` / `release-` 前缀的散落目录或文件会被归为 `未标记遗留` 告警并纳入清理候选，防止无前缀目录堆积失控。

## 执行清理流程

1. 先跑只读盘点：`python3 ".agents/skills/rem-preview-cleanup/scripts/audit.py" --include-caches`，核对受保护列表与可清理列表。
2. 脚本默认自动跳过**活跃进程命令行引用**、**`lsof` 正在打开**以及**最近 60 分钟内修改**的产物，不干扰并行渲染会话。若刚确认某批新建的 `preview-*` 已废弃需立即清走，可显式传 `--active-minutes 0`（仍严格保护进程占用项）。
3. 确认清理范围后运行 `python3 ".agents/skills/rem-preview-cleanup/scripts/audit.py" --clean`（可选 `--include-caches`）。脚本会在执行前二次复核文件大小、修改时间与 `lsof` 占用，通过 macOS 原生 `FileManager.trashItem` 批量移入系统废纸篓（不清空废纸篓，可随时从 Finder 放回原处）。
4. 报告实际移入废纸篓的项数、仓库与 `$TMPDIR` 各自释放的大小及跳过项，并提醒清空废纸篓前系统磁盘剩余空间未必立即增加。
