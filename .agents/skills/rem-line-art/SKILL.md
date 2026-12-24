---
name: rem-line-art
description: 为 REM 从本地图片提取线稿、边缘或明暗点画，微调笔画和噪点，按歌曲秒数生成连续粒子变形素材。用于素材制作和重采样。
---

在仓库根目录运行，输出到新的版本目录，保留原图与上一版。

```sh
uv run ".agents/skills/rem-line-art/scripts/extract.py" "a.png" "b.png" --times 8 12 --out "drafts/v1"
```

- 白底黑线用默认 ink。黑底亮线加 `--invert`，透明背景会自动铺底。照片试 `--mode edge`，明暗粒子画用 `--mode tone`。单图默认保持四秒。
- 查看每张 `*-ink.png`。断线就降低 `--threshold 48`，噪点多先试 `--min-area 12` 或增大 `--blur 0.7`。Sobel 会提取粗线两侧，已有线稿优先用 ink。不同图需要不同参数时分别提取，再把选中的黑白稿作为一组输入用 ink、零模糊配对。
- 记录所用命令。按反馈保留满意的参数，每轮只调整相关项。画面稀疏可调 `--count 2400`，为作品其他粒子留预算。所有关键帧一起重算，避免中途丢失对应关系。
- 运动参数直接调输出 morph.json，详见仓库 docs/particle-morph.md。用 MC 导演模式核对起点、中段、终点。只有明确要应用到作品时才写入对应作品目录。
