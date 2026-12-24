# Endless Dreams · 排错记录、验收与导出基准

[作品文档索引](README.md) · [通用排错记录](../../../docs/troubleshooting.md) · [导演模式](../../../docs/director.md)

复现本曲单帧可运行 `uv run "engine/preview.py" endless-dreams --at 3.5 --render 3`，在打印的临时目录查看 `picture.mp4`。

## 本曲专属问题与复验时间点

| 现象 | 原因 | 处理与复验 |
| --- | --- | --- |
| **待改** 两段粒子线中，伴奏和主旋律的音点都可能违背钢琴的左低右高顺序 | [Dreams.java](../mod/src/rem/dreams/Dreams.java) 在 prepare 中将引导音移到和弦首位。target 用引导音 n.n 计算整组偏移，组内靠序号 h 向两侧镜像展开。正向镜头看向 +Z，世界 +X 在画面左边，升音反而向左。偏移限幅还会把极端音高挤到相同位置 | 后续以每个音的 chord[h] 映射键盘位置，保留声部和连线身份，分别在两侧按音域安排间距。用两个粒子线区间的上行、下行、并发和弦和增减声部片段复验。每个声部内，低音的屏幕横坐标须小于高音，同音复用位置，转弯时也检查投影方向。本次只记录，未改旧版画面 |
| 水下署名误写成 `Producted by`，重新编译后仍显示旧字 | 文字已由 [credit.py](../scene/credit.py) 写成地图里的白色混凝土方块，旧存档不会同步模板 | 改为 `Produced by`，执行 `uv run "works/endless-dreams/scene/world.py"` 重建地图，再用 `uv run "engine/preview.py" endless-dreams --isolated --at 91.5` 查看至 93.5 秒。逐字核对两行 `Produced by`、`Snowykami`，检查字距和左右裁切。旧素材作废，从新模板重新导出 |
| 首音前琴台下有青色光团 | JOML 的 `new Vector4f()` 默认 w 为 1，水反把空槽当作世界原点的满亮冷光源 | [Dots](../../../engine/src/rem/client/Dots.java) 与 [Director](../../../engine/src/rem/client/Director.java) 对空槽显式清零。在 **3.5 秒**对照关水反画面，琴台下应保持暗色 |
| 舞线有反光，伴飞蝶和落音没有 | `REM-Midnight` 仅接收显式提交的 16 个光源，旧实现先提交的弱光会占满槽位 | 在 [Flock](../mod/src/rem/dreams/Flock.java) 和 [Dreams](../mod/src/rem/dreams/Dreams.java) 补采样并优先保留强光。在 **63.218、142.031 秒**检查两侧金青反光 |
| 远海出现横向台阶 | 预制海面和外围生成层的水位不一致，旧存档还会保留原区块 | [world.py](../scene/world.py) 从 Y=−64 铺 64 层，顶层水方块为 Y=−1。重建模板后用隔离实例在 **239.81 秒**看海平线 |
| 进第一段时蝴蝶凭空出现 | 首次分配之前没有固定停靠点 | 按声部和编号绑定两侧柱顶，错峰展翅起飞，交接时沿用姿态和拍相。在 **67、70.2、74.519 秒**依次检查停靠、起飞、跟线。改柱子时同步 `Flock` 的 `EAST` 和 `WEST` |
| 原曲与 MIDI 首尾错开 | 开头和末尾需要不同偏移，整轨平移会带偏中段 | 统一使用[分段校时](../music/alignment.py)，重建音频及事件。检查 **9.720 秒**首音和 **233.035 秒**末和弦，歌词沿用 TTML 时间 |
| 播放器只听到钢琴 | 默认 `exportTracks` 是两条可切换音轨 | 封装时用 `--workspace endless-dreams --track mix`，直接读取预览 PCM（红石 1.0、原曲 0.6，混后限峰） |

## 验收参数与全曲导出命令

本曲总长 **242.8 秒**，60 fps 为 **14,568 帧**，120 fps 为 **29,136 帧**。本地测试账号配合 `testProbe` 执行 `uv run "engine/preview.py" --test` 时，会将七段分镜、78.598 秒转场和快捷键面板实机截图保存到 `engine/out/shots/`。

```sh
# 2K60 预览（H.264 50 Mbps，原曲＋红石混音）
uv run "engine/preview.py" endless-dreams --background --qhd --render 14568
uv run "engine/mux.py" --workspace endless-dreams --track mix "上一步临时目录/picture.mp4" "engine/out/Endless-Dreams-1440p60-Midnight-mix-50M.mp4"

# 4K120 成片（HEVC Main 10 150 Mbps）
uv run "engine/preview.py" endless-dreams --uhd --render 29136
uv run "engine/mux.py" --workspace endless-dreams --track mix "上一步临时目录/picture.mp4" "engine/out/Endless-Dreams-4K120-Midnight-mix.mp4"
```

## 本曲压制与导出测速记录

### 两秒无损样片压制对照（141 秒起 240 帧）

M5 上从 141 秒截取 240 帧无损 RGB，分别解码、转色并压制，以同源 BT.709 10 位 4:2:0 帧为基准计算 FFmpeg SSIM。测试期间后台仍在渲染全片，耗时包含读取样片，不含 MC 生成源帧。

| 4K120 编码设置 | 耗时 | 文件大小 | SSIM All |
| --- | ---: | ---: | ---: |
| VideoToolbox 150 Mbps | 17.38 秒 | 37.19 MB | 0.996979 |
| x265 slow CRF 16 | 113.97 秒 | 9.14 MB | 0.995844 |

### 导出吞吐实测（M5 + REM-Midnight）

- **1440p60（86–92 秒，360 帧）**：

| 导出器 | 编码器 | 耗时 | 实际码率 |
| --- | --- | ---: | ---: |
| 旧版 | x264 medium | 19.87 秒 | 49.51 Mbps |
| REM Renderer | x264 medium | 19.74 秒 | 49.53 Mbps |
| REM Renderer | VideoToolbox H.264 | 9.59 秒 | 45.64 Mbps |

- **4K120（139–154 秒，1800 帧）**：耗时 **99.09 秒**（短片结果不代表全曲稳定性）。跨机测速命令：

```sh
uv run "engine/preview.py" endless-dreams --background --uhd --encoder nvenc --at 139 --render 1800
uv run "engine/preview.py" endless-dreams --background --uhd --encoder videotoolbox --at 139 --render 1800
```

- **旧版 Replay 基线（1440p60 x264 medium 50 Mbps）**：全曲 14,568 帧用时 579.2 秒（约 25.2 fps），前 4,200 帧复制约 0.59 ms/帧、写出约 7.95 ms/帧；前 14,400 帧平均复制 0.61 ms/帧、写出 10.04 ms/帧。

### M5 单实例后端对照

M5 24 GB 接电，Zulu 25 ARM64，REM-Midnight，139～151 秒，4K120、1,440 帧，VideoToolbox HEVC Main 10 目标 150 Mbps。按 OpenGL、Vulkan、Vulkan、OpenGL 顺序分别冷启动独立客户端。复测命令见[导演模式](../../../docs/director.md#粒子演出的压制与测速)。

| 后端 | FFmpeg 记录的两轮耗时 | 平均吞吐 | 含启动、区块和预热的平均耗时 |
| --- | --- | ---: | ---: |
| OpenGL 4.1 Metal | 66.56、65.74 秒 | 21.77 FPS | 106.53 秒 |
| Vulkan 经 MoltenVK 1.4.2 | 52.48、52.27 秒 | 27.49 FPS | 90.50 秒 |

正式出帧吞吐提高 26.3%，画面导出总等待时间减少 15.1%。不含音轨封装。四份输出均为 1,440 帧，约 147.3 Mbps。首轮两份解码后逐帧 SSIM 均值 0.996730，包含编码差异。不要在同一成片中途更换后端。短片结果不代表长时间持续性能。

另在 139 秒起取 480 帧，用临时诊断版本拆测 OpenGL。完整输出时系统 GPU 使用率采样均值为 92～96%。渲染线程 CPU 时间约 7 毫秒/帧。关闭回读和编码后，纯绘制三轮中位数 44.20 毫秒/帧，保留回读但关闭编码为 44.85 毫秒/帧。关闭全部光影后纯绘制为 4.09 毫秒/帧。各项为独立试验，存在并发重叠，无法相加得出单个 GPU 阶段的耗时。

| 仅改变一项 | 纯绘制毫秒/帧 |
| --- | ---: |
| 关闭阴影 | 34.92 |
| 关闭 BSL 反射 | 36.33 |
| 关闭云层 | 39.73 |
| 关闭光束 | 40.23 |
| 关闭 REM 粒子水反 | 41.33 |
| 关闭 Bloom | 44.12 |

以上改动只用于诊断。保持正式画质，测试 G1、Parallel GC、ZGC 以及 FFmpeg 滤镜线程数 2 和 4，短测吞吐都在 21.46～21.77 FPS，未观察到值得修改默认配置的优势。
