# Endless Dreams · 场景与全曲地图

[作品文档索引](README.md) · [通用布景指南](../../../docs/scene.md) · [导演模式](../../../docs/director.md)

## 全曲地图

从项目根目录依次运行以下命令。第一步使用本地乐谱、歌词和音频，第二步生成独立存档及 ZIP。生成目录只用于构建，请将游玩或精修副本放在其他目录。

```sh
uv run "engine/build.py" endless-dreams
uv run "works/endless-dreams/scene/world.py"
```

将 `engine/out/maps/Endless-Dreams.zip` 解压到 Java 26.3 的 saves 下，进入 **Endless Dreams · Midnight**（本地预览存档名为 `Midnight-Stage`，已有的旧实例继续使用 `engine/out/director`）。首次进入会到琴台正面。按 F1 隐藏界面，使用 49° 视场角、关闭动态视场角可对照正面实拍。地图自带单人数据包，不需要安装测试模组。

`/function rem:play` 从头巡游，`/function rem:stop` 交还自由视角。下表的命令会中止巡游并跳至指定机位。每秒 20 次采样位置和朝向，运行速度受游戏刻影响。视场角和横滚由 REM 导演模式控制。音乐、歌词、动态音符与极光未写入存档，实拍极光由客户端绘制。

| 时间 | 机位 | 命令 |
| --- | --- | --- |
| 00:19 | 月下琴台 | `/function rem:piano` |
| 00:57 | 灯桥引路 | `/function rem:bridge` |
| 01:30 | 星河疾行 | `/function rem:river` |
| 01:52 | 星雨落湖 | `/function rem:rain` |
| 02:19 | 折线浮岛 | `/function rem:islands` |
| 03:00 | 双星穿梭 | `/function rem:twins` |
| 03:34 | 归潮 | `/function rem:returning` |

### 坐标、琴台与海床

- [布局](../../../studio/world.js)和[存档生成器](../scene/world.py)使用整格最小角坐标。预生成范围为 X −128 到 127，Z −128 到 1727，水面 Y=0（顶层水方块为 Y=−1）。两座琴台从 Z=0 和 1552 开始。沿 +Z 看，左低右高。
- 每座琴台有 42 个连续的石英白键，键面高 2 格。黑石半砖收边，30 个黑键用原版 `block_display` 压在键缝上，宽 0.58、高 0.45、长 3.8 格。细缝同样使用展示实体。两者都没有碰撞箱，复制地图时需保留 `entities` 目录。音域为 MIDI 24–95。
- 地图生成器通过 [Seabed.java](../../../engine/Seabed.java) 调用本机 26.3 的 `PerlinNoise`。在 [reef.py](../scene/reef.py) 调整水深、浅滩与珊瑚分布，地形固定种子为 `1911225302`。改完重新运行 `world.py`，用 `uv run "engine/preview.py" endless-dreams --isolated --at 84.3` 检查新地图，或 `--at 239.81` 查看修平后的远海海面。已有存档不会自动换海床。

### 琴台试装与本地光影

- 试装琴台时运行 `uv run "experiments/piano_sets.py"`，随后用 `uv run "engine/preview.py" --stage "engine/out/sets/garden" --at 19` 预览花树水庭，改用 `organ` 可预览管风琴拱廊。两者都使用临时存档。
- 本地预览、实机测试、地图拍摄和视频导出默认使用基于 `BSL_v10.1.10.zip` 生成的微调光影 `REM-Midnight`；加 `--dream` 可在独立副本试用额外的蓝紫柔光。对外分发整合包改用独立原创光影 `REM-Stage`。

## 早期样例 · 水面上的琴

[生成脚本](../scene/stage.py) · [方块预览](../scene/midnight-stage.png) · [Java 26.3 数据包](../scene/midnight-stage.zip)

在项目根目录运行 `uv run "works/endless-dreams/scene/stage.py"` 会重建 ZIP 和 PNG。样例使用 8 种材料、1,220 个方块，尺寸 X/Y/Z 为 47/28/47。预览按实际坐标绘制，颜色为示意。水面、地形、光影和动态演出均未打包。

在新的 26.3 创造测试世界启用数据包，已有世界则将 ZIP 放入该世界的 `datapacks` 目录并重新加载。选择开阔水域，在水面上方第一格空气处作为脚下位置，朝南（+Z），保持附近区块加载，开启命令后执行一次：

```mcfunction
/place template rem:midnight ~-23 ~ ~8
```

琴台从前方 8 格开始，向左右各延伸 23 格。放置会替换模板中各方块位置的原有内容，未写入的空隙会保留原物。模板原点为左或右前角之一，局部 X=23 是轴线，Z=0–5 是三组八度，Z=6–36 的中央五格留给镜头，Z=37–40 为双环。环下沿有方块，穿环前抬升机位。若希望琴键下缘浸水，可在测试副本中把放置高度下调一格。

本机读取 26.3 客户端原版模板和版本元数据核对了 DataVersion 5023、数据包版本 121、方块标识及小写 id 字段。已回读 ZIP 和 NBT，逐项比对坐标、方块类型、边界和中央通道。已在独立 26.3 平坦世界放置并用 BSL 实拍，见[实机参照](remotion.md#实机参照)。
