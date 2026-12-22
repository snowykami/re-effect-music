# AI 辅助 Minecraft 布景

[项目知识库](README.md) · [拍摄环境](minecraft.md) · [Endless Dreams 场景参考](../works/endless-dreams/docs/scene.md)

选型目标是让同一处布景经得起正面、侧面、穿行和回望。先用真实方块解决尺寸、轮廓、遮挡和机位，再定灯光与装饰。以下工具依据项目说明和论文筛选。

## 按任务选工具

| 需求 | 方案与交付物 | 项目用法和限制 |
| --- | --- | --- |
| 快速看建筑造型 | [BlockGPT](https://blockgpt.ai/) 支持文字或图片生成、预览、导出 .schem 等格式。[Structmatic](https://structmatic.com/) 列出 .schem、.litematic、.nbt 和世界压缩包 | 适合试灯塔、岸边废墟等单体。BlockGPT 自建作品的免费预览不含文件下载，付费体验有续订条件。先查使用条款、游戏版本和背面细节 |
| AI 辅助搭建可修改建筑 | [VibeSchem](https://github.com/SimoneRecchia/minecraft-schematic-lab) 用 Claude 辅助设计并提供 3D 预览和多格式导出。[Schematica](https://github.com/layercloud-dev/schematica) 提供 Python 几何、网格和高度图工具 | 适合反复修改环径、桥宽、开口和方块配色。保留生成脚本和参数。未验证第三方导出器的 26.3 NBT |
| 原创山水 | [WorldPainter 脚本](https://www.worldpainter.net/trac/wiki/Scripting) 可加载高度图。可用 AI 编写地形函数或画分区草图 | 先确定水位、岸线和远山天际线，再做侵蚀与植被。普通概念图亮度含阴影，不宜直接当高程。按工具实际支持版本导出新世界，用副本测试升级 |
| 现实城市与地貌 | [Arnis](https://github.com/louis-e/arnis/wiki/Getting-Started) 有 Apple Silicon 适用的通用版 | 地理数据生成，适合还原现实地点。地标细节仍需补建 |
| 在世界中批量建造 | [GDPC](https://gdpc.readthedocs.io/en/stable/) 配合 [GDMC HTTP Interface](https://github.com/Niels-NTG/gdmc_http_interface) | 适合读地形后放置树、道路、村落。依赖匹配的服务端模组，尚未确认 26.3。首版离线导出模板即可 |
| 局部精修 | [WorldEdit 7.4.6](https://www.curseforge.com/minecraft/mc-mods/worldedit/files/9187348) 和 [Axiom 6.1.1](https://modrinth.com/mod/axiom/version/6.1.1) 均有 26.3 Fabric 发布 | 前者导入 .schem、复制和替换，后者适合雕刻与局部选区。在搭景实例中按需选用，未验证与光影和回放组合 |

## 生成模型能做到什么

[Dirtflow](https://arxiv.org/abs/2612.20237) 可以根据文字和周围方块补建选区。论文构造的 96 个测试中有 53 次同时满足连接和保留开口的要求。这个数字只针对该模型和该项测试。对拍摄而言，桥口、琴键和镜头净空应当用坐标约束并自动检查。[Dream-Cubed](https://arxiv.org/abs/2604.22847) 可用于跟踪大规模体素世界研究，尚未纳入生产流程。

## 每首歌的布景流程

1. 从录音和分镜标出镜头起止、观众视线、歌词区域和必须保留的空隙。先选三个检查机位，分别看开场、最拥挤的一拍和回望。
2. 用廉价方块搭出轮廓。确定世界原点、朝向、水位和比例，先让镜头走一遍。大地形先出高度图，主舞台单独导出，避免改一段桥就重做整片地形。
3. 让 AI 修改生成脚本或生成可替换的单体。给定方块清单、外形边界、对接点和禁放区。每次只改一个变量，用相同机位对照。把手工精修和可重新生成的区域分开保存。
4. 导入测试世界。原版结构模板用数据包和 /place template，.schem 用 WorldEdit，.litematic 用 Litematica。单独核对每份资源的目标版本和使用条件。陌生数据包先检查函数和自动执行入口。
5. 开光影检查夜景、倒影、亮部和文字可读性。用导演模式或 Replay Mod 短录并回放。确认后冻结静态世界副本，琴键亮灭、晶体下落和线条交织由客户端按音乐时间绘制。

## 参考作品实现

具体作品的地图生成命令、机位坐标、琴台模板尺寸与实体规范保留在各作品目录中，可参考 [Endless Dreams 场景与全曲地图](../works/endless-dreams/docs/scene.md)。
