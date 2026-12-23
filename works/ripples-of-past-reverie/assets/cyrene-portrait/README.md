# 昔涟 · 抱书持羽

已接入《一页涟漪》星图段，156.222 秒开始从星翼散聚，161.778 秒成形。参考[昔涟角色图与头像](https://wiki.biligame.com/sr/%E6%98%94%E6%B6%9F)，经 AI 辅助重绘后采样。

- [粉蓝成图](cyrene.png)用于配色参考。渐变、星空与辉光没有写入点集。
- [重绘线稿](ink.png)和[采样蒙版](points/00-ink.png)用于局部修线与重新采样。
- [REM 点集](points/morph.json)包含 14,500 个点。第 0 秒和第 4 秒坐标完全相同，仅供静态试放。编排时另存时间配置，保留原始点序。
- [MC 实机截图](mc.png)来自 Endless Dreams 测试舞台，展示浅蓝单色效果。本曲使用粉蓝渐变，原点集仍可用于单独试放。

在仓库根目录临时试放，参数见[粒子画文档](../../../../docs/particle-morph.md)。

```sh
uv run "engine/preview.py" ripples-of-past-reverie --isolated --at 2 --morph "works/ripples-of-past-reverie/assets/cyrene-portrait/points/morph.json"
```
