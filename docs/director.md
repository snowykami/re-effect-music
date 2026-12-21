# REM 游戏内预览

从仓库根目录执行 `uv run engine/preview.py endless-dreams`。追加 `--at 9.72` 定位到前奏首音，使用 `--isolated` 启动临时地图副本。独立启动器只用于本地单人世界，发布的 JAR 通过 I 手动打开。

## 工作区与设备

`--list` 列出作品，`--last` 打开上次预览，`--doctor` 显示所选作品的设备路径和依赖。显式选择优先于 `REM_WORKSPACE`。只有一个项目时自动选择，多个项目时在终端选择。新实例放在 `engine/out/workspaces/<作品目录>/`，仅加载当前作品模组。已有的 Endless Dreams 实例继续使用 `engine/out/director`。启动不会覆盖已有存档。

复制 [.env.example](../.env.example) 到根目录 `.env`，只填写需要覆盖的项。环境变量优先于文件，未指定时自动发现。路径支持空格、用户主目录及仓库相对路径。不要同步 `.env`、虚拟环境或旧设备的运行目录。换机需另行准备本地素材和地图，手工编辑的存档应单独备份迁移。

| 配置项 | 用途 |
| --- | --- |
| `REM_JAVA_HOME` | JDK 25+，自动检查 JAVA_HOME、PATH、系统常见 JDK 安装目录 |
| `REM_MC_HOME` | 包含 versions、assets、libraries 的目录，自动查找 .minecraft、macOS Application Support、Windows APPDATA、HMCL 常见位置 |
| `REM_MC_VERSION` | versions 下的 Fabric 26.3 配置目录名，自动发现优先 REM-26.3 |
| `REM_MC_INSTANCE` | 包含 mods、shaderpacks 的目录，默认先看版本目录，再看 MC 根目录 |
| `REM_BRAVURA`、`REM_SOUNDFONT` | BravuraText.otf 和 MS Basic.sf3 的文件路径 |
| `REM_FONT_EN`、`REM_FONT_ZH`、`REM_FONT_JA` | 本地预览的英、中、日字体路径。默认下载并校验 EB Garamond Italic 和 Noto Sans CJK SC、JP |
| `REM_ENDLESS_DREAMS_AUDIO` | 本地原曲 MP3 |
| `REM_WINDOW_SCALE` | 帧缓冲与窗口尺寸比，macOS 默认 2，其他系统默认 1 |

[操作与快捷键](../README.md#快捷键) · [知识库](README.md)

仅在匹配的本地单人主世界、旁观模式下接管相机。长距离跳转等待区块到达，画面可能还需几帧完成网格绘制。Java Sound 按 48 kHz 输出位置计时，静音时使用单调时钟。变速会变调，未补偿外设延迟。交互预览不修改原版 TPS 或随机刻。极光跟随演出时间，交互预览中的水波和风动使用 BSL 时钟，导出时与演出同步并抑制布景樱叶的随机花瓣。原版实体仍按实际游戏刻推进，逐帧导出不会重放实体物理。

新建的预览与导出实例默认使用 32 区块视距，已有实例保留自己的设置。试装琴台时运行 `uv run "experiments/piano_sets.py"`，随后用 `uv run "engine/preview.py" --stage "engine/out/sets/garden" --at 19` 预览花树水庭，改用 `organ` 可预览管风琴拱廊。两者都使用临时存档。

本地预览、实机测试、地图拍摄和视频导出默认使用 REM-Midnight。把 BSL_v10.1.10.zip 放入所选 MC 实例的 `shaderpacks/`，启动时自动生成微调版。`--dream` 可在独立副本试用额外的蓝紫柔光。运行 `uv run engine/preview.py --at 239.81` 查看修平后的海面，存档仍为 Midnight-Stage。

## 构建和验证

首次准备需要本地音乐素材、uv（根目录执行 `uv sync` 自动准备 Python 3.13 环境与依赖）、中英文字体和 BravuraText、Node、FluidSynth、MS Basic 音色、FFmpeg 及已安装 Fabric API、Iris、Sodium 的 Fabric 26.3 客户端，导出另需 Replay Mod。IDE 的 Java / Python 工程配置可通过 `uv run "engine/build.py" --ide` 重新同步。更新作品后依次执行以下命令。

```sh
uv run "engine/build.py" endless-dreams
uv run "works/endless-dreams/scene/world.py"
uv run "engine/check.py"
uv run "engine/preview.py" --test
```

`check.py` 以 MC 分镜脚本为参照，逐帧检查位置、朝向、横滚和视场角，同时检查时钟、插值及特效数值。`--test` 用临时世界和静音 PCM 实测按键、鼠标拖动定位及松手恢复播放、声卡时钟、跨段定位、循环和退出，成功后将七段分镜、78.598 秒转场和快捷键面板的实机截图保存到 `engine/out/shots/`。脚本的离线测试账号无法登录 Realms。

《Endless Dreams》的地图生成器通过 [Seabed.java](../works/endless-dreams/scene/Seabed.java) 调用本机 26.3 的 `PerlinNoise`。在 [reef.py](../works/endless-dreams/scene/reef.py) 调整水深、浅滩与珊瑚分布。地形固定种子为 1911225302。改完重新运行 `world.py`，用 `uv run "engine/preview.py" --isolated --at 84.3` 检查新地图。已有存档不会自动换海床。

## 接入新作品

1. 参考 [project.json](../works/endless-dreams/mod/project.json)，建立 `works/<作品目录>/mod/project.json`。指定唯一的模组 ID、入口类、轨道名和章节时间。构建器会自动发现各个项目。
2. 在对应的 `mod/src` 实现 [Project](../core/src/rem/api/Project.java)，返回与作品目录相同的 id、匹配的世界名称和 Show。模组由 Fabric 的 `rem:project` 入口发现。不同作品使用不同世界名。可选的 stopTourCommand 用于停止旧版数据包巡游。
3. 提供 `mod/export.cjs`，把需要的工程数据以 JSON 写入标准输出。构建器写入 `engine/out/rem/<作品目录>/show.json`，并从 `engine/out/assets/<作品目录>/` 读取同名 MP3 转为 PCM。本地素材单独保存，不打包进 JAR。修改导出的 JSON 和当前音轨 PCM 后自动重读。修改 Java 后需重建并重启。
4. 镜头使用世界坐标，角度使用度。特效从 Frame.seconds() 求值，通过 Points.dot 提交。需要固定步模拟时调用 Frame.step(tps) 获取步号及步内比例，状态缓存、回溯和随机种子由该特效负责。导出采样可用 Frame.at(index,fps)。当前 REM 粒子池按需增长到 65,536，导演模式下 MC 每组从 77,824 开始概率限流，上限为 81,920。退出导演模式恢复原版阈值。逐帧导出见下节。
5. 在 project.json 配置 `map` 和 `save`，分别对应 `engine/out/maps/` 下的地图模板和实例 saves 下的存档目录，默认都取作品目录名。可选 `prepare` 用数组指定仓库相对 Python 脚本和参数，`assetEnv` 列出素材路径变量。只运行可信作品的构建脚本。准备好预生成 MP3 时可省略脚本。Endless Dreams 专属实机测试使用 `testProbe`，旧实例兼容项 `legacyDirector` 仅用于原作品。
6. 预览按时间戳更新源码、素材和演出数据。用 `--rebuild` 强制运行构建流程，或执行 `uv run engine/build.py --all` 构建全部已配置作品。地图仍按作品单独生成。

### 预览音轨

在作品的 `mod/project.json` 中，`tracks` 决定 M 键切换顺序，第一项为默认音轨，静音由引擎追加。作品的 `Show.trackName` 可从 `trackNames` 读取中文名称。将混音标识加入 `tracks`，再用 `"mixes": {"mix": {"piano": 1.0, "original": 0.6}}` 指定各源轨的线性增益。源轨也要列在 `tracks` 中。构建器直接混合 PCM 并限制峰值，混音无需单独提供 MP3。

执行 `python3 "engine/build.py" --data-only` 更新配置。只改增益时可热加载，增删或重排音轨后需重新启动预览。视频封装按项目的 `exportTracks` 顺序选择音轨，使用 `engine/mux.py --workspace endless-dreams` 选择作品。

预览统一在 MC 中进行。构建器调用 `studio/build.py --mc` 准备本地素材，不需要启动 Remotion。钢琴、分轨和音符事件统一使用 alignment.py 的首尾映射，首音 9.720 秒，17.120 到 223.463 秒沿用原谱，末和弦 233.035 秒，TTML 保留独立时间，避免整首伴奏随音节伸缩。第一行英文按音节高亮。第二行中文取自 TTML，日文取自 `works/endless-dreams/mod/lyrics.ja.json`（当前为本地暂译），按行首毫秒匹配。调整译文后运行 `uv run engine/build.py --data-only endless-dreams`。

视觉整合包仍使用 [REM-Stage](../engine/shaders/rem-stage)，不附带 BSL。以下效果仅适用于 REM-Stage。场景倒影采样屏幕内可见的建筑，超出屏幕的部分回退到天空。演出粒子使用镜像几何和水面遮罩，镜面高度按最高水方块 Y=-1 设置。移植到不同水位的作品时需要同步调整 `particle.gsh` 中的 sea。


### 蝴蝶与水面

蝶身、主尾迹和三螺旋共用平滑轨迹。击拍前最多 150 ms 发出短流光，落点仍按 MIDI 计算。REM-Midnight 通过 Iris 选取每帧最亮的 16 个采样点，按水波法线估算蝶身、近端尾迹、舞线、伴飞蝴蝶、落音和击拍的反光。该近似不追踪遮挡，也不逐粒子镜像。REM 粒子的天光 14、方块光 15 用作派生光影的发光标记，其他粒子使用同一光照组合时也可能受到影响。

## Replay Mod 导出

本机 26.3、Replay Mod 2.6.28 和 Retina 2× 下，960×540 窗口对应 1920×1080 帧缓冲。启动器输出临时目录路径。不要调整窗口、最小化或在导出中重建演出数据。可先用 `--render 120 --at 175` 测两秒画面。全曲步骤如下。

```sh
uv run "engine/preview.py" --render 14568
uv run "engine/mux.py" "上一步临时目录/picture.mp4" "engine/out/Endless-Dreams-1080p60.mp4"
```

导出实例不接管鼠标。加 `--background` 后，MC 启动并进入演出时隐藏窗口，终端每秒显示画面进度、处理速度和预计剩余时间。前台导出也显示在窗口标题栏。帧数按已交给编码器的画面统计，收尾后再封装音轨和章节。进度不进入成片。后台导出仍需要图形桌面，保持电脑唤醒。

2K60 高清预览使用 H.264，目标平均 50 Mbps，峰值参数 65 Mbps。下列命令使用原曲＋红石混音。

```sh
uv run "engine/preview.py" endless-dreams --background --qhd --render 14568
uv run "engine/mux.py" --workspace endless-dreams --track mix "上一步临时目录/picture.mp4" "engine/out/Endless-Dreams-1440p60-Midnight-mix-50M.mp4"
```

《Endless Dreams》4K120 全曲使用 HEVC，目标 50 Mbps。用 `--track mix` 封装一条原曲和红石同时播放的立体声音轨。省略该选项时按作品的 `exportTracks` 分轨。

```sh
uv run "engine/preview.py" endless-dreams --uhd --render 29136
uv run "engine/mux.py" --workspace endless-dreams --track mix "上一步临时目录/picture.mp4" "engine/out/Endless-Dreams-4K120-Midnight-mix.mp4"
```

导出实例按帧号除以输出帧率求值，REM 在单人地图中重放镜头、粒子和字幕，交由 Replay Mod 的 FFmpegWriter 编码。没有生成或读取 .mcpr 网络回放。封装保留视频并加入音轨和章节。输出文件重名时需另选名称。

## 运行中更新

独立预览通过 rem.dataRoot 直接读取 `engine/out/rem/<作品目录>/`。每 10 个客户端 tick 检查一次文件状态，发现变化后后台等待 200 ms，读取并校验，再由主线程切换。演出暂停时也可更新。更新失败保留旧版，修正文件再保存即可。切换音轨时重新读取对应 PCM。总时长、音轨列表变化需按 X 后按 I，Java 代码和 JAR 变化需重启。

修改分镜源文件后，在仓库根目录执行以下命令单独导出演出数据和已有的预览音轨。原始 MIDI 或音频素材变化需先运行 `uv run "studio/build.py" --mc`。地图方块不会随演出文件变动。

```sh
uv run "engine/build.py" --data-only
```

## AI 编辑地图

目前预览实例未启用 MCP。优先试用 [MCP Fabric](https://github.com/denfry/mcpfabric) 的 26.3 Fabric 版。用 get_status 核对当前实例，以 requireApproval 限制 command 和 world_write。备选 [Mine MCP](https://www.curseforge.com/minecraft/mc-mods/mine-mcp) 默认使用 F8，作者的 26.3 图形测试未完成。接入时先在临时副本确认实例和世界，再测试读取、定点放置、截图和还原。单人命令可拥有控制台权限。使用本地连接，保留主存档备份。REM 的精确秒数和轨道状态需要单独桥接。
