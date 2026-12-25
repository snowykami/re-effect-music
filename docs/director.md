# REM 游戏内预览

从仓库根目录执行 `uv run engine/preview.py endless-dreams`。追加 `--at 9.72` 定位到前奏首音，使用 `--isolated` 启动临时地图副本。独立启动器只用于本地单人世界，发布的 JAR 通过 I 手动打开。

## 自由机位与传送点

本地单人作品中以旁观模式按 I 打开导演面板，再用 I 或 Esc 收起。C 保留分镜的眼睛位置、朝向、横滚和视场角，原有播放状态继续。起飞或转头后，视场角和横滚用十个游戏刻过渡到普通旁观视角。再次按 C 回到此刻的分镜。X 退出时恢复最近的旁观位置。

- 输入 `/rem:tp` 或 `/rem:tp list` 查看列表。可用章节编号、章节名称、作品提供的场景名或自己的传送点。传送会暂停在对应时间并进入自由机位。需要接着演出时，按 C 归位，再按空格。
- 《昔涟》另有椅子圈、麦田、逆飞星、四重奏、中控室、晨曦和化蝶。例如 `/rem:tp 中控室` 跳到 88.2 秒。新作品自动支持所有章节，可通过 `Project.Show.viewpoints()` 提供额外的场景名与演出秒数。
- 导演或自由机位下都可以用 `/rem:tp save 名称` 保存，名称限 1–32 个字母、汉字、数字、短横线或下划线。纯数字、内置名及命令关键字保留。重名时保留旧点，确认要替换再用 `/rem:tp remove 名称` 移除并重新保存。
- `/rem:tp last` 只恢复上次自由飞行的位置和朝向，不定位时间。自由机位间的跳转也能用它返回。
- 每个游戏实例的 `config/rem/<作品标识>.views.json` 保存命名机位，`.spectator` 记录最近旁观位置。临时测试和隔离实例各有自己的配置。命令只在未开放局域网的本地导演会话内生效。

## 本局累计粒子

导演面板时间轴右上方并列显示两项。暂停和播完后保留数值，收起面板不影响统计。退出导演模式或从曲尾重新播放时清零，不写历史文件。

- **累计粒子**等于 MC 新增数加上 REM 池中隐藏后重新启用的次数。连续显示、移动或换色不重复算。若不同特效无缝接替同一槽位，或短于一帧的变化未被绘制，就无法区分两次发射。
- **MC 新增**统计播放期间 MC 的 `ParticleGroup.add` 成功入队次数，包含环境粒子。池内复用、逐帧重绘、被拒绝的粒子都不计入。两数之差是播放期间的池内重新启用次数。

## 发音与触发

音频和画面共用谱面时钟。用起音时间减去飞行时长得到发射时刻，避免延迟录音去追画面。落键、触水或击中座位道具时给出一次明确的亮度或形态变化。自由飞行可用隐形直线或曲线，依据起音时相机反投影确定交点。延音控制余辉，装饰粒子避免抢拍。

验收时分别检查起音前一帧、首个不早于起音的采样帧和释放帧。章节边界先按统一精度分配音符，避免在上一幕预发下一幕音符。用同一时刻顺播、跳转和倒序取样核对位置及亮度。

## 开发预览光影

普通预览默认使用 `fast`，关闭 BSL 阴影、反射和云层，保留泛光和 REM 粒子水面反光。检查灯光、水面或天空时可按需开启，重新启动预览后生效。

```sh
uv run engine/preview.py endless-dreams --effects reflections
uv run engine/preview.py endless-dreams --effects shadows,clouds
uv run engine/preview.py endless-dreams --effects full
```

列表表示**开启**的项目。命令行优先于环境变量和仓库根目录的 `.env`。蓝紫柔光试色 `--dream` 默认全开，可显式指定 `--effects`。实机测试和正式导出固定使用完整光影，整合包配置独立。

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
| `REM_<作品>_AUDIO` 等 | 各作品在 `project.json` 的 `assetEnv` 中声明的本地音频/素材路径变量 |
| `REM_WINDOW_SCALE` | 帧缓冲与窗口尺寸比，macOS 默认 2，其他系统默认 1 |
| `REM_PREVIEW_EFFECTS` | 开发预览默认值，填 `fast`、`full` 或逗号分隔的 `shadows,reflections,clouds` |

[操作与快捷键](../README.md#快捷键) · [知识库](README.md)

仅在匹配的本地单人主世界、旁观模式下接管相机。长距离跳转等待区块到达，画面可能还需几帧完成网格绘制。Java Sound 按 48 kHz 输出位置计时，静音时使用单调时钟。变速会变调，未补偿外设延迟。交互预览不修改原版 TPS 或随机刻。极光跟随演出时间，交互预览中的水波和风动使用 BSL 时钟，导出时与演出同步并抑制布景樱叶的随机花瓣。原版实体仍按实际游戏刻推进，逐帧导出不会重放实体物理。

新建的预览与导出实例默认使用 32 区块视距，已有实例保留自己的设置。本地预览和导出可在所选 MC 实例的 `shaderpacks/` 中放入 `BSL_v10.1.10.zip`（启动时自动生成本地微调光影），对外分发整合包则使用自研原创光影 `REM-Stage`。各作品的专属地图、琴台试装与光影微调选项见各自作品文档（例如 [Endless Dreams 场景文档](../works/endless-dreams/docs/scene.md)）。

## 另一台 Mac 的导出测试

以下流程以 Endless Dreams 为例，从仓库根目录执行。仓库包含中英 TTML 和日语译文。客户端、光影原包、原曲、MIDI 和构建缓存需另行准备。

1. 安装 uv、Node.js、FFmpeg 和 FluidSynth。已有 Homebrew 可用 `brew install uv node ffmpeg fluid-synth`。安装完整 JDK 25 和 MuseScore 4，后者提供 BravuraText.otf 与 MS Basic.sf3，也可用 `.env` 指向已有文件。仅运行 MC 导出不需要安装 Studio 的 npm 依赖。
2. 在启动器安装 Minecraft Java 26.3 的 Fabric 实例，安装匹配的 Fabric API、Iris、Sodium，放入 `shaderpacks/BSL_v10.1.10.zip`，启动到主菜单一次以补齐资源。尽量使用与对照机相同的版本。
3. 私下复制 `works/endless-dreams/music/local/` 下的 `midnight-rough.mid` 和 `kivo.mid` 到相同路径。另备同版原曲 MP3，在根目录 `.env` 填写 `REM_ENDLESS_DREAMS_AUDIO` 的本机路径。首次生成字幕会从 GitHub 下载字体，网络受限时同步旧机的 `engine/out/fonts/`。如已有私下传输的 `REM-private-endless-dreams.zip`，可在仓库根目录用 `unzip -n "$HOME/Downloads/REM-private-endless-dreams.zip"` 恢复谱面与字体，仍需单独准备原曲。旧迁移包内的 TTML 不会覆盖仓库歌词。

```sh
uv sync --locked
uv run engine/preview.py endless-dreams --doctor
uv run engine/build.py endless-dreams
uv run works/endless-dreams/scene/world.py
uv run engine/preview.py endless-dreams --background --at 139 --render 720 --qhd --backend opengl --encoder videotoolbox
```

`--doctor` 报告 JDK、客户端、模组和光影路径，不能验证所有素材。最后一条导出 139–151 秒画面，2560×1440、60 fps、完整光影。打开终端打印的临时目录查看 `picture.mp4`。两台机器都接电，使用相同的提交、素材和参数，先预热一次，再跑三次比较接近结束时的累计帧率中位数。不要把首次构建、生成地图和启动客户端的时间计入渲染帧率。

## 动态灯光

在作品的 `Show.draw` 中通过 `Project.Points` 提交世界坐标。每帧按演出秒数重新计算，暂停、跳转和离线导出都不需要维护灯的寿命。

```java
// 琴灯照向四周。颜色为 sRGB，线性强度 0.32，影响半径 1.85 格。
p.pointLight(111.79, 2.29, -147.92, 0xffbf78, .32, 1.85);
// 舞台灯从上方照向台心，最后四项为目标世界坐标和外锥半角（1～90 度）。
p.spotLight(48, 14, -59, 0xc3e4ff, .78, 9, 44, 10, -62, 39);
```

- REM-Midnight 和 REM-Stage 共用 `engine/lighting.glsl`。每帧最多 16 盏场景灯，超额按强度、相机距离和半径筛选。为一组粒子选一个代表位置，避免逐粒子提交。光强小于等于 0.001 时忽略。
- 表面按法线、距离和光锥受光。当前没有逐灯阴影，隔墙可能漏光，室内优先缩短半径。水面高光与涟漪另有 16 个槽位，继续使用 `waterLight` 和 `waterRipple`。
- `Show.modelLightFloor()` 默认返回 -1，保留旧版固定亮度。返回 0～13 可启用环境采样，数值越大暗处补光越强。《昔涟》取 12。模型自发光仍用 `Models.luminous`，需要照亮邻近表面时另提交光源。
- 动态灯不写入存档，不改变生物生成或原版亮度。关闭光影后只保留原版照明和模型自身亮度。常亮灯具仍可在地图放置原版光源。

## 构建和验证

首次准备需要本地音乐素材、uv（根目录执行 `uv sync` 自动准备 Python 3.13 环境与依赖）、中英文字体和 BravuraText、Node、FluidSynth、MS Basic 音色、FFmpeg 及已安装 Fabric API、Iris、Sodium 的 Fabric 26.3 客户端。IDE 的 Java / Python 工程配置可通过 `uv run "engine/build.py" --ide` 重新同步。更新作品后依次执行以下命令。

```sh
uv run "engine/build.py" <作品目录>
uv run "works/<作品目录>/scene/world.py"
uv run "engine/check.py"
uv run "engine/test_reload.py"
uv run "engine/preview.py" --test
```

`test_reload.py` 验证父加载器已有同名作品类时的内存替换、资源更新、共享接口、文件释放与时长收敛。配置 CutProbe 的作品还在 `preview.py --test` 中验证 JAR 原子替换后的实际热重载及暂停位置保持。

`check.py` 以 MC 分镜脚本为参照，逐帧检查位置、朝向、横滚和视场角，同时检查时钟、插值及特效数值。`--test` 用临时世界和静音 PCM 实测按键、鼠标拖动定位及松手恢复播放、声卡时钟、跨段定位、循环和退出，成功后将实机截图保存到 `engine/out/preview-shots/` 并自动回收临时实例。脚本的离线测试账号无法登录 Realms。

修改作品地图生成脚本后重新运行对应 `world.py`，并用 `--isolated` 在临时副本中验收（已有游玩存档不会自动覆盖区块）。参考案例见 [Endless Dreams 场景文档](../works/endless-dreams/docs/scene.md)。

## 接入新作品

1. 参考 [project.json](../works/endless-dreams/mod/project.json)，建立 `works/<作品目录>/mod/project.json`。指定唯一的模组 ID、入口类、轨道名和章节时间。构建器会自动发现各个项目。
2. 在对应的 `mod/src` 实现 [Project](../core/src/rem/api/Project.java)，返回与作品目录相同的 id、匹配的世界名称和 Show。模组由 Fabric 的 `rem:project` 入口发现。不同作品使用不同世界名。可选的 stopTourCommand 用于停止旧版数据包巡游。
3. 提供 `mod/export.cjs`，把需要的工程数据以 JSON 写入标准输出。构建器写入 `engine/out/rem/<作品目录>/show.json`，并从 `engine/out/assets/<作品目录>/` 读取同名 MP3 转为 PCM。本地素材单独保存，不打包进 JAR。修改导出的 JSON 和当前音轨 PCM 后自动重读。修改作品 Java 后构建即可热更新。
4. 镜头使用世界坐标，角度使用度。特效从 Frame.seconds() 求值，通过 Points.dot 提交。需要固定步模拟时调用 Frame.step(tps) 获取步号及步内比例，状态缓存、回溯和随机种子由该特效负责。导出采样可用 Frame.at(index,fps)。当前 REM 粒子池按需增长到 65,536，导演模式下 MC 每组从 77,824 开始概率限流，上限为 81,920。退出导演模式恢复原版阈值。逐帧导出见下节。
5. 在 project.json 配置 `map` 和 `save`，分别对应 `engine/out/maps/` 下的地图模板和实例 saves 下的存档目录，默认都取作品目录名。可选 `prepare` 用数组指定仓库相对 Python 脚本和参数，`assetEnv` 列出素材路径变量。只运行可信作品的构建脚本。准备好预生成 MP3 时可省略脚本。可选 `testProbe` 用于注册作品专属实机探测，`legacyDirector` 仅用于兼容早期 `engine/out/director` 实例目录。
6. 预览按时间戳更新源码、素材和演出数据。用 `--rebuild` 强制运行构建流程，或执行 `uv run engine/build.py --all` 构建全部已配置作品。地图仍按作品单独生成。

### 预览音轨

在作品的 `mod/project.json` 中，`tracks` 决定 M 键切换顺序，第一项为默认音轨，静音由引擎追加。作品的 `Show.trackName` 可从 `trackNames` 读取中文名称。将混音标识加入 `tracks`，再用 `"mixes": {"mix": {"piano": 1.0, "original": 0.6}}` 指定各源轨的线性增益。源轨也要列在 `tracks` 中。构建器直接混合 PCM 并限制峰值，混音无需单独提供 MP3。

执行 `uv run "engine/build.py" --data-only <作品目录>` 更新配置。只改增益时可热加载，增删或重排音轨后需重新启动预览。视频封装按项目的 `exportTracks` 顺序选择音轨，使用 `engine/mux.py --workspace <作品目录>` 选择作品。

预览统一在 MC 中进行，无需启动 Remotion。各作品的本地音频对齐与多语字幕规则由作品自身的 `prepare` / `export.cjs` 决定（参考 [Endless Dreams 素材与对齐](../works/endless-dreams/docs/music.md#分段对齐与多语字幕)）。

### 舞台光影与粒子发光标记

视觉整合包使用自研原创光影 [REM-Stage](../engine/shaders/rem-stage)，不附带 BSL。场景倒影采样屏幕内可见的建筑，超出屏幕的部分回退到天空；演出粒子使用镜像几何和水面遮罩，镜面高度默认按最高水方块 Y=−1 设置。移植到不同水位的作品时需要同步调整 `particle.gsh` 中的 `sea`。

对于通过 Iris uniform 接收显式光源的本地派生光影（最多每帧 16 个最亮采样点），REM 粒子的天光 14、方块光 15 用作发光标记，其他粒子使用同一光照组合时也可能受到影响。具体作品的光源采样实现见 [Endless Dreams 特效参数](../works/endless-dreams/docs/effects.md#蝴蝶线头与水面反光)。

## REM Renderer 导出

本机 26.3 和 Retina 2× 下，960×540 窗口对应 1920×1080 帧缓冲。启动器输出临时目录路径。不要调整窗口、最小化或在导出中重建演出数据。可先用 `--render 120 --at 175` 测两秒画面。全曲步骤如下。

```sh
uv run "engine/preview.py" <作品目录> --render <帧数>
uv run "engine/mux.py" --workspace <作品目录> --clean-source "上一步临时目录/picture.mp4" "engine/out/preview-1080p60.mp4"
```

所有写入 `engine/out/` 的预览文件与审片目录统一使用 `preview-` 前缀，正式全曲成片与母带目录统一使用 `release-` 前缀（传入无前缀路径时会自动补齐对应前缀）。`preview.py` 支持加 `-o engine/out/preview-<批次>` 直接落盘画面或 `--stills` 截图并立即回收临时实例；日常核对分镜、歌词与动作时可加 `--draft` 启用快速审片档（`fast` 光影、12 区块视距、0.5 秒预热，禁止封装为 `release-`）。作品可在 `project.json` 通过 `exportViewDistance` 指定正式导出视距（默认 32）。`mux.py` 支持分段或全曲预览音画封装，省略输出路径时自动按前缀命名，加 `--clean-source` 可在封装后立即清理源临时目录。

导出实例不接管鼠标。加 `--background` 后，MC 启动并进入演出时隐藏窗口，终端每秒显示画面进度、处理速度和预计剩余时间。前台导出也显示在窗口标题栏。帧数按已交给编码器的画面统计，收尾后再封装音轨和章节。进度不进入成片。后台导出仍需要图形桌面，保持电脑唤醒。

默认 `--encoder auto` 在 macOS 探测 VideoToolbox，其他系统探测 NVENC，失败时回退软件编码。可用 `--encoder cpu` 强制软件编码。显式指定 `--encoder videotoolbox` 或 `--encoder nvenc` 时，硬件试编码失败会停止。1080p60 硬编目标 30 Mbps，软编沿用 CRF 15。`--master` 固定使用 1440p120 RGB 无损软编。

2K60 高清预览使用 H.264，目标平均 50 Mbps，峰值参数 65 Mbps；4K120 全曲成片使用 HEVC Main 10，硬编目标 150 Mbps。追加 `--hdr`（默认 `hlg`，可选 `--hdr pq`）可启用 16 位主帧缓冲回读与 Rec.2020 1000 nits 原生 HDR 10-bit 导出（2D 字幕自动锚定 ~190 nits 参考纸白，发光粒子与水面高光保留 1000 nits 动态范围）。可通过 `--aspect` 选择 `16:9`（默认）、`1.85:1`（院线标准宽银幕 `2000×1080` / `2664×1440` / `3840×2076`）、`2:1`（流媒体宽屏 `2160×1080` / `2880×1440` / `3840×1920`）、`2.35:1`（变形宽银幕 `2540×1080` / `3384×1440` / `3840×1632`）或 `21:9`（`2560×1080` / `3440×1440` / `3840×1620`）导出原生无黑边宽屏画幅。封装时加 `--track mix` 可输出单条立体声混音轨，省略该选项时按作品的 `exportTracks` 分轨（具体帧数按作品总时长 × 帧率计算，实操示例见 [Endless Dreams 导出记录](../works/endless-dreams/docs/troubleshooting.md#验收参数与全曲导出命令)）：

```sh
# 2K60 预览（默认 preview- 前缀）
uv run "engine/preview.py" <作品目录> --background --qhd --render <帧数>
uv run "engine/mux.py" --workspace <作品目录> --track mix --clean-source "上一步临时目录/picture.mp4" "engine/out/preview-1440p60.mp4"

# 4K120 成片（--release 强制校验全曲帧数并使用 release- 前缀）
uv run "engine/preview.py" <作品目录> --uhd --render <帧数>
uv run "engine/mux.py" --workspace <作品目录> --track mix --release --clean-source "上一步临时目录/picture.mp4" "engine/out/release-4K120.mp4"
```

导出实例按帧号除以输出帧率求值，REM 在单人地图中重放镜头、粒子和字幕，直接异步回读主颜色缓冲并由专用线程送入 FFmpeg。无需安装 Replay Mod。封装保留视频并加入音轨和章节。输出文件重名时需另选名称。

### 粒子演出的压制与测速

独立导出支持 `--backend opengl` 和 `--backend vulkan`（macOS 导出默认优先启用 `vulkan`）。`--encoder` 单独选择视频编码器。显式指定 `--backend` 时启动器会核对客户端日志，如果无法确认请求的后端已启用，会报错。分段时所有片段使用同一后端，切换前先检查水反、阴影、字幕和接缝。可用下面两条命令在同一台机器上依次测试。

```sh
uv run "engine/preview.py" endless-dreams --background --uhd --at 139 --render 1440 --backend opengl
uv run "engine/preview.py" endless-dreams --background --uhd --at 139 --render 1440 --backend vulkan
```

4K120 保留每个时间采样，输出 SDR BT.709、4:2:0、两秒 GOP。MC 输入为 8 位 RGBA，10 位编码可以减少转换和压制中的量化误差，无法恢复源画面缺失的精度。以下为 [REM 本地参数](../engine/encoding.py)，平台转码后仍需复看。

| 用途 | 建议 |
| --- | --- |
| 快速交付 | VideoToolbox 或 NVENC 目标 150 Mbps，峰值参数 210 Mbps，缓冲 300 Mbit。NVENC 用 P6、HQ、VBR、四分之一分辨率首遍分析、24 帧前瞻、3 个 B 帧和空间 AQ 8。首遍分析不改变最终分辨率。参考 [NVIDIA FFmpeg 指南](https://docs.nvidia.com/video-technologies/video-codec-sdk/13.1/ffmpeg-with-nvidia-gpu/) |
| 有时间做精压 | 直接从 REM 用 `--encoder cpu` 跑 x265 slow、CRF 16、AQ 模式 3，沿用峰值和缓冲参数。暗部优先，体积随复杂度变化。先检查星点、蝴蝶细线与水面暗部，再决定是否值得全曲慢压。参考 [x265 参数](https://x265.readthedocs.io/en/latest/cli.html) |
| 还要调色剪辑 | 可另行从源帧制作 ProRes 422 HQ 中间片，保留更多色度信息，避免多次有损压制。当前导出器未内置该档。参考 [Apple ProRes 白皮书](https://www.apple.com/support/assets/docs/products/finalcutpro/Apple_ProRes_June_2014.pdf) |

[YouTube 上传建议](https://support.google.com/youtube/answer/1722171) 给出的 4K SDR 高帧率 H.264 参考值为 53–68 Mbps，覆盖 48、50、60 fps。B 站和 120 fps 交付需单独核对，不能套用这组数字。

[桌面 RTX 4060](https://www.nvidia.com/en-eu/geforce/graphics-cards/40-series/rtx-4060-4060ti/) 有一个第八代 NVENC。每帧 4K RGBA 回读约 33 MB，另有光影渲染、管道传输与上传开销。[编码器吞吐](https://docs.nvidia.com/video-technologies/video-codec-sdk/13.1/nvenc-application-note/) 不能直接换算成 MC 导出速度。跨机对比时应使用相同地图、光影、视距和粒子密集片段，检查整段耗时、输出帧数并逐帧放大核对暗部细线与粒子拖尾。实测样片对比数据见 [Endless Dreams 导出基准](../works/endless-dreams/docs/troubleshooting.md#本曲压制与导出测速记录)。

## 运行中更新

```sh
# 保留常驻存档，保存后自动构建
uv run "engine/preview.py" ripples-of-past-reverie --watch
# 已有开发客户端时，可在另一个终端单独开启监控，Ctrl+C 停止
uv run "engine/watch.py" ripples-of-past-reverie
# 调整地形、建筑时使用新建的隔离副本
uv run "engine/preview.py" ripples-of-past-reverie --isolated --watch
# 使用分发版光影检查 engine/shaders/rem-stage 下的修改
uv run "engine/preview.py" ripples-of-past-reverie --stage-shader --watch
```

同一作品只运行一个监控器。内置监控随客户端退出。监控器每 250 毫秒扫描一次，连续保存稳定 200 毫秒后执行生成脚本和构建。修改昔涟的 booth、ensemble、pianist、skins、score、loose、props 或 star_art 脚本会自动调用相应生成步骤。新增生成器需在 `engine/watch.py` 登记或手动运行。终端报告构建耗时，导演面板和收起的底栏显示加载结果及客户端耗时。编译失败后修正并保存，监控器会重试。

默认 REM-Midnight 由本机 BSL 派生，预览光影配置沿用最近一次该作品的交互启动选项。用 `uv run "engine/build.py" <作品目录> --shader-only --effects full` 可在运行中切换 BSL 效果，也支持 fast 或逗号分隔的选项。REM-Stage 使用独立源码，不接受 BSL 选项。切换光影系列需要重新启动。Iris 重建渲染管线时画面可能短暂停顿。macOS 下 REM-Stage 在重载后的短暂窗口复用旧区块网格，避免驱动在重建缓冲时崩溃。改变方块材质编号或顶点格式后需重新启动预览。导出、截图及离线包不监控外部开发光影。

隔离地图预览会重新运行作品的 `scene/world.py`，比较两版生成模板的主世界区块，向临时副本每批提交最多 512 个方块。只更新已加载、与旧模板状态相符且不含方块实体的位置。未加载、手改冲突、容器等位置会跳过，稍后进入该区块不会补写。单次最多 32,768 个差异，区块范围和高度范围必须保持一致。超过限制、更新实体、数据包、世界设置或需要完整同步时，重新启动隔离预览。常驻游玩存档不接收方块写入。

独立预览通过 `rem.dataRoot` 读取演出数据，通过 `rem.outDir`（未指定时从 dataRoot 上级推导）监控作品 JAR。JAR 默认按 Project.id 推导；既有作品目录 ID 与模组 ID 不同时，采用 Fabric 入口提供者的实际模组 ID（如 `rem-cyrene.jar`）。每 10 tick 检查修改时间、大小和文件标识，后台等待 200 ms 稳定后读取，在主线程切换。通常约 0.5–0.7 秒加加载耗时更新，并非固定 0.5 秒上限。离线包无开发属性时不监控外部 JAR。

| 修改内容 | 触发命令 | 客户端行为 |
| --- | --- | --- |
| 作品 Java 粒子、灯光、演出 | `uv run "engine/build.py" <作品目录> --mod-only` | 内存 Child-First 加载新作品，免重启 |
| 道具、动作和贴图 | 先运行受影响的 `scene/*.py`，再运行上述 `--mod-only` | 清除模型缓存、释放旧动态纹理并重新预热 |
| 内置 `mod/morph.json` | 先运行生成脚本，再用 `--mod-only` | 随新 JAR 更新变形层 |
| `-Drem.morph` 指定的外部 JSON | 保存该文件 | 自动重载；更换启动参数需要重启 |
| 分镜、导出脚本读取的点云（如昔涟肖像）、已准备的字幕、混音及 PCM | `uv run "engine/build.py" <作品目录> --data-only` | 保留播放位置和暂停状态，更新时长、章节、同名音轨 |
| 开发光影、月亮遮罩、GLSL | `--shader-only` | Iris 切换光影包，加载异常时尝试恢复原包 |
| `engine/sprites.py` | `--mod-only` | 原尺寸更新 REM 粒子图集区域，改尺寸需重启 |
| 当前单音模式的 `performance.json`、MIDI 模式的 `instrument.sf2` | 保存文件 | 重载演奏事件或音色库 |
| 自定义 `.views.json`、`.track` | 保存文件 | 刷新机位列表或音轨偏好 |
| 已登记的地图生成脚本 | `--isolated --watch` 下保存 | 临时存档按旧状态检查后分批更新 |
| 引擎/core/Mixin、启动参数、地图区块重置 | 默认构建并重启；地图先运行生成脚本 | 需要重启客户端 |

作品 JAR 按依赖时间戳复用 Java 编译结果、模型和贴图，Java 变更会重新编译该作品的完整源码。模型在后台预解析，渲染线程保留未变化的道具和贴图。默认构建自动增量更新模组与演出数据；`--mod-only` 跳过素材及 show.json；`--data-only` 使用已有素材导出演出数据和音轨。原始 TTML、MIDI、音频或模型生成脚本变化时，先重新生成相应素材。AI 每次修改作品必须同轮自动完成生成和构建，不得只保存源码或要求常驻客户端重启。

热切换保留自由机位、当前秒数、播放/暂停与有效循环范围；时长缩短时位置和循环范围收敛到新末尾。同名音轨优先保留，删除时回退首轨或静音。JAR 或 JSON 无效时显示“热重载失败，已保留上一版演出”，修复保存后自动恢复。现有作品使用 rem.api、JDK、Gson 和 JOML；引擎接口保持父加载器共享。道具像素贴图使用 NEAREST 动态纹理并在替换/退出时释放。

## AI 编辑地图

目前预览实例未启用 MCP。优先试用 [MCP Fabric](https://github.com/denfry/mcpfabric) 的 26.3 Fabric 版。用 get_status 核对当前实例，以 requireApproval 限制 command 和 world_write。备选 [Mine MCP](https://www.curseforge.com/minecraft/mc-mods/mine-mcp) 默认使用 F8，作者的 26.3 图形测试未完成。接入时先在临时副本确认实例和世界，再测试读取、定点放置、截图和还原。单人命令可拥有控制台权限。使用本地连接，保留主存档备份。REM 的精确秒数和轨道状态需要单独桥接。
