# AI 辅助 Minecraft 布景

[项目知识库](README.md) · [拍摄环境](minecraft.md) · [Endless Dreams 分镜](music/endless-dreams.md)

选型目标是让同一处布景经得起正面、侧面、穿行和回望。先用真实方块解决尺寸、轮廓、遮挡和机位，再定灯光与装饰。以下工具依据项目说明和论文筛选。全曲存档已在本机 Java 26.3 加载并逐段实拍。

## 按任务选工具

| 需求 | 方案与交付物 | 项目用法和限制 |
| --- | --- | --- |
| 快速看建筑造型 | [BlockGPT](https://blockgpt.ai/) 支持文字或图片生成、预览、导出 .schem 等格式。[Structmatic](https://structmatic.com/) 列出 .schem、.litematic、.nbt 和世界压缩包 | 适合试灯塔、岸边废墟等单体。BlockGPT 自建作品的免费预览不含文件下载，付费体验有续订条件。先查使用条款、游戏版本和背面细节 |
| AI 辅助搭建可修改建筑 | [VibeSchem](https://github.com/SimoneRecchia/minecraft-schematic-lab) 用 Claude 辅助设计并提供 3D 预览和多格式导出。[Schematica](https://github.com/layercloud-dev/schematica) 提供 Python 几何、网格和高度图工具 | 适合反复修改环径、桥宽、开口和方块配色。保留生成脚本和参数。未验证第三方导出器的 26.3 NBT |
| 原创山水 | [WorldPainter 脚本](https://www.worldpainter.net/trac/wiki/Scripting) 可加载高度图。可用 AI 编写地形函数或画分区草图 | 先确定水位、岸线和远山天际线，再做侵蚀与植被。普通概念图亮度含阴影，不宜直接当高程。按工具实际支持版本导出新世界，用副本测试升级 |
| 现实城市与地貌 | [Arnis](https://github.com/louis-e/arnis/wiki/Getting-Started) 有 Apple Silicon 适用的通用版 | 地理数据生成，适合还原现实地点。地标细节仍需补建。本曲暂不需要 |
| 在世界中批量建造 | [GDPC](https://gdpc.readthedocs.io/en/stable/) 配合 [GDMC HTTP Interface](https://github.com/Niels-NTG/gdmc_http_interface) | 适合读地形后放置树、道路、村落。依赖匹配的服务端模组，尚未确认 26.3。首版离线导出模板即可 |
| 局部精修 | [WorldEdit 7.4.6](https://www.curseforge.com/minecraft/mc-mods/worldedit/files/9187348) 和 [Axiom 6.1.1](https://modrinth.com/mod/axiom/version/6.1.1) 均有 26.3 Fabric 发布 | 前者导入 .schem、复制和替换，后者适合雕刻与局部选区。在搭景实例中按需选用，未验证与光影和回放组合 |

## 生成模型能做到什么

[Dirtflow](https://arxiv.org/abs/2612.20237) 可以根据文字和周围方块补建选区。论文构造的 96 个测试中有 53 次同时满足连接和保留开口的要求。这个数字只针对该模型和该项测试。对拍摄而言，桥口、琴键和镜头净空应当用坐标约束并自动检查。[Dream-Cubed](https://arxiv.org/abs/2604.22847) 可用于跟踪大规模体素世界研究，尚未纳入生产流程。

## 每首歌的布景流程

1. 从录音和分镜标出镜头起止、观众视线、歌词区域和必须保留的空隙。先选三个检查机位，分别看开场、最拥挤的一拍和回望。
2. 用廉价方块搭出轮廓。确定世界原点、朝向、水位和比例，先让镜头走一遍。大地形先出高度图，主舞台单独导出，避免改一段桥就重做整片地形。
3. 让 AI 修改生成脚本或生成可替换的单体。给定方块清单、外形边界、对接点和禁放区。每次只改一个变量，用相同机位对照。把手工精修和可重新生成的区域分开保存。
4. 导入测试世界。原版结构模板用数据包和 /place template，.schem 用 WorldEdit，.litematic 用 Litematica。单独核对每份资源的目标版本和使用条件。陌生数据包先检查函数和自动执行入口。
5. 开 BSL 检查夜景、倒影、亮部和文字可读性。用 Replay Mod 短录并回放。确认后冻结静态世界副本，琴键亮灭、晶体下落和线条交织由客户端按音乐时间绘制。

## Endless Dreams 全曲地图

从项目根目录依次运行以下命令。第一步使用本地乐谱、歌词和音频，第二步生成独立存档及 ZIP。生成目录只用于构建，请将游玩或精修副本放在其他目录。

```sh
python3 "engine/build.py"
uv run "works/endless-dreams/scene/world.py"
```

将 `engine/out/maps/Endless-Dreams.zip` 解压到 Java 26.3 的 saves 下，进入 **Endless Dreams · Midnight**。首次进入会到琴台正面。按 F1 隐藏界面，使用 49° 视场角、关闭动态视场角可对照正面实拍。地图自带单人数据包，不需要安装测试模组。

`/function rem:play` 从头巡游，`/function rem:stop` 交还自由视角。下表的命令会中止巡游并跳至指定机位。每秒 20 次采样位置和朝向，运行速度受游戏刻影响。视场角和横滚由 REM 导演模式控制。音乐、歌词、动态音符与极光未写入存档，实拍极光由临时客户端绘制。

| 时间 | 机位 | 命令 |
| --- | --- | --- |
| 00:19 | 月下琴台 | `/function rem:piano` |
| 00:57 | 灯桥引路 | `/function rem:bridge` |
| 01:30 | 星河疾行 | `/function rem:river` |
| 01:52 | 星雨落湖 | `/function rem:rain` |
| 02:19 | 折线浮岛 | `/function rem:islands` |
| 03:00 | 双星穿梭 | `/function rem:twins` |
| 03:34 | 归潮 | `/function rem:returning` |

[布局](../studio/world.js)和[存档生成器](../works/endless-dreams/scene/world.py)使用整格最小角坐标。预生成范围为 X −128 到 127，Z −128 到 1727，水面 Y=0。两座琴台从 Z=0 和 1552 开始。沿 +Z 看，左低右高。每座有 42 个连续的石英白键，键面高 2 格。黑石半砖收边，30 个黑键用原版 block_display 压在键缝上，宽 0.58、高 0.45、长 3.8 格。细缝同样使用展示实体。两者都没有碰撞箱，复制地图时需保留 entities 目录。音域为 MIDI 24–95。

## 早期样例 · 水面上的琴

[生成脚本](../works/endless-dreams/scene/stage.py) · [方块预览](../works/endless-dreams/scene/midnight-stage.png) · [Java 26.3 数据包](../works/endless-dreams/scene/midnight-stage.zip)

在项目根目录运行 `uv run "works/endless-dreams/scene/stage.py"` 会重建 ZIP 和 PNG。样例使用 8 种材料、1,220 个方块，尺寸 X/Y/Z 为 47/28/47。预览按实际坐标绘制，颜色为示意。水面、地形、光影和动态演出均未打包。

在新的 26.3 创造测试世界启用数据包，已有世界则将 ZIP 放入该世界的 datapacks 目录并重新加载。选择开阔水域，在水面上方第一格空气处作为脚下位置，朝南（+Z），保持附近区块加载，开启命令后执行一次：

```mcfunction
/place template rem:midnight ~-23 ~ ~8
```

琴台从前方 8 格开始，向左右各延伸 23 格。放置会替换模板中各方块位置的原有内容，未写入的空隙会保留原物。模板原点为左或右前角之一，局部 X=23 是轴线，Z=0–5 是三组八度，Z=6–36 的中央五格留给镜头，Z=37–40 为双环。环下沿有方块，穿环前抬升机位。若希望琴键下缘浸水，可在测试副本中把放置高度下调一格。

本机读取 26.3 客户端原版模板和版本元数据核对了 DataVersion 5023、数据包版本 121、方块标识及小写 id 字段。已回读 ZIP 和 NBT，逐项比对坐标、方块类型、边界和中央通道。已在独立 26.3 平坦世界放置并用 BSL 实拍，见[实机参照](remotion.md#实机参照)。
