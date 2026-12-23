# 粒子画与线稿变形

用浏览器打开[算法实验](../experiments/particle-morph.html)，点击两个缩略图换图。拖进度会暂停，调节弧线强度可在同一时刻比较轨迹。实验只验证点集算法，作品验收仍在 Minecraft 导演模式完成。

## 从图片到点集

[公共函数](../experiments/particle-morph.js)把提取、取样、配对、运动分开。单幅粒子画只需要前两步。实验把图片等比放入 512 像素正方形，透明处铺白。

| 输入 | 当前处理 | 局限与可选改进 |
| --- | --- | --- |
| 白底深色线稿 | 按墨色阈值选像素，等权取样 | 粗笔画会分到更多点。若要笔画中心线，可先骨架化，再追踪分支、按弧长取样 |
| 照片或色块 | Sobel 梯度幅值过阈值后取样 | 纹理也会入选，粗线可能有双边。可尝试带平滑、非极大值抑制和双阈值连接的 [Canny](https://docs.opencv.org/doc/doxygen/html/d7/de1/tutorial_js_canny.html) |
| 明暗点画 | 用 255 减灰度作权重，暗处更密 | 按行累计取样可能出现条纹。追求均匀间距时可离线迭代 [加权 Voronoi 点画](https://www.cs.ubc.ca/labs/imager/tr/2002/secord2002b/secord.2002b.pdf) |

## 配对和复现

两端取相同数量的点。逐行扫描对照组直接按取样顺序配对。二维分区交替沿 x、y 排序，两端都按数量对半切，递归直到每组只剩一对。排序实现的时间复杂度为 O(N log² N)。它保证一一对应，无法保证全局最短、无交叉或五官等语义对应。若需要优化总位移，可比较[最优传输的投影方法](https://perso.liris.cnrs.fr/david.coeurjolly/publication/bonneel-19-spot/bonneel-19-spot-lowres.pdf)，另行验证最终分配是否仍是一一对应。

Chrome 内置蝴蝶到花朵，深色笔画、阈值 48、4800 点时，平均起终点直线距离从图宽的 23.6% 降到 8.8%。这是单个样例的端点距离，弧线实际长度会更长。

## 在 Minecraft 中使用

[rem-line-art 技能](../.agents/skills/rem-line-art/SKILL.md)使用仓库现有的 Pillow、NumPy 和 SciPy。下面的命令把两幅图编排为第 2 到 10 秒的往返变形。每次指定新目录，保留上一版黑白稿和坐标。

```sh
uv run ".agents/skills/rem-line-art/scripts/extract.py" "a.png" "b.png" "a.png" --times 2 6 10 --out "drafts/v1"
uv run "engine/preview.py" endless-dreams --morph "drafts/v1/morph.json" --at 2 --isolated
```

默认提取白底深色笔画。可加 `--mode edge` 或 `--mode tone`，输出的黑白稿供检查。脚本在 1024 方形画布上分层取样，交替按两个轴切分，剩余不超过 32 个点时用最小代价指派减少局部平方位移。以首图行号为粒子 ID，后续逐段重排目标点。各段独立的配对表不能直接拼接。

### 运动参数

脚本输出 version 2。frames 是按 time（歌曲绝对秒数）递增的关键帧列表。每帧 points 为同样多的 [x,y]，范围 0 到 1，左上为原点。单图自动保持四秒。首末时间之外不绘制，边界直接显隐。调节下列字段后重新启动预览即可，无需重新提取。

| 字段 | 默认值 | 含义 |
| --- | --- | --- |
| bend | 0.26 | 中段垂直于位移的偏移比例，正负控制方向，范围 −2 到 2 |
| depth | 0.08 | 纵深相对于图宽的振幅，范围 −1 到 1，设为 0 保持平面 |
| distance | 6 | 图心到导演相机的距离，须大于图宽乘纵深绝对值 |
| width | 4 | 方形画布宽度，单位为方块 |
| radius | 0.014 | 粒子半径，单位为方块 |

网页导出的 version 1 也可直接传给 --morph。每行 pairs 为 [x,y,u,v]，默认 0 至 4 秒，无纵深。

[公共运动算法](../core/src/rem/api/Morph.java)按 Frame.seconds() 对当前段做平滑插值，弧线和纵深在两端归零。作品也可调用 Morph.draw(frame, sink) 自行映射到世界坐标。输出以画布中心为原点，向右、向上、向观众为正，单位为图宽。

[游戏绘制层](../engine/src/rem/client/MorphLayer.java)跟随导演机位，使用浅蓝色，切换自由镜头后仍在分镜位置。与原作品共用每帧 65536 点的预算，作品优先。确认采用后将文件放在作品的 mod/morph.json，重新构建模组，资源随作品 JAR 分发。每个作品可内置一条多关键帧轨道，--morph 优先于内置资源。素材在打开导演模式时读取，未接入 show.json 热更新。
