# 制作与导出排错记录

以下时间点取自《Endless Dreams》。复现单帧可运行 `uv run "engine/preview.py" endless-dreams --at 3.5 --render 3`，在打印的临时目录查看 `picture.mp4`。全曲命令见[导演模式](director.md#replay-mod-导出)。

## 光影和地图

| 现象 | 原因 | 处理与复验 |
| --- | --- | --- |
| 首音前琴台下有青色光团 | JOML 的 `new Vector4f()` 默认 w 为 1。水反把空槽当作世界原点的满亮冷光源 | [Dots](../engine/src/rem/client/Dots.java) 与 [Director](../engine/src/rem/client/Director.java) 对空槽、关特效和无导演状态显式返回四个零。3.5 秒对照关水反的画面，琴台下应保持暗色 |
| 舞线有反光，伴飞蝶和落音没有 | REM-Midnight 仅接收显式提交的光源。旧实现只提交主线头和部分尾迹，先提交的弱光也会占满 16 个槽 | 在 [Flock](../works/endless-dreams/mod/src/rem/dreams/Flock.java) 和 [Dreams](../works/endless-dreams/mod/src/rem/dreams/Dreams.java) 补采样，每帧优先保留强光。63.218、142.031 秒检查两侧金青反光。水波光斑不模拟完整轮廓或遮挡 |
| 本地和整合包观感不同 | 本地加载 BSL 微调版 REM-Midnight，分发版使用 REM-Stage，两者反射算法不同 | 先查 `preview.log` 的 `Using shaderpack` 和 `disabling shaders`，比较时统一光影、机位和秒数 |
| 远海出现横向台阶 | 预制海面和外围生成层的水位不一致，旧存档还会保留原区块 | [地图生成器](../works/endless-dreams/scene/world.py) 从 Y=-64 铺 64 层，顶层水方块为 Y=-1。重新生成模板后用隔离实例在 239.81 秒看海平线 |

## 动画和时间

| 现象 | 原因 | 处理与复验 |
| --- | --- | --- |
| 进第一段时蝴蝶凭空出现 | 首次分配之前没有固定停靠点 | 按声部和编号绑定两侧柱顶，错峰展翅起飞，交接时沿用姿态和拍相。67、70.2、74.519 秒依次检查停靠、起飞、跟线。改柱子时同步 Flock 的 EAST 和 WEST |
| 密集音符处振翅过快、尾迹整体转动 | 按段重置相位或用当前帧计算历史粒子会改变旧轨迹 | 振翅按歌曲节拍和个体编号求值，螺旋按粒子出生秒数采样。来回拖动到同一秒对照 |
| 加快游戏刻后环境也加速 | 世界模拟、特效采样和视频帧率共用了时钟 | 世界维持原速，REM 按歌曲秒数采样，导出按帧号除以帧率推进。实体物理仍按游戏刻运行 |
| 原曲与 MIDI 首尾错开 | 开头和末尾需要不同偏移，整轨平移会带偏中段 | 统一使用[分段校时](../works/endless-dreams/music/alignment.py)，重建音频及事件。检查 9.720 秒首音和 233.035 秒末和弦，歌词沿用 TTML 时间 |

## 导出与封装

| 现象 | 原因 | 处理与复验 |
| --- | --- | --- |
| 4K 首帧实测 3840×2020 | macOS 带标题栏窗口受可用桌面高度限制 | [导出器](../engine/render/rem/client/Export.java) 尺寸不符时改用无边框并重设尺寸。先试 `--uhd --render 48`，核对 3840×2160、120 fps 和 48 帧 |
| FFmpeg 仍计时，帧号不动 | 672 帧时发现暂停菜单，另一次 353 帧时发现物品栏，录制逻辑会等界面关闭 | 导出实例自动关闭暂停菜单、物品栏和聊天框，下一次渲染再采集同一时刻。其他界面仍会阻塞采集 |
| 导出占用鼠标、影响其他工作 | MC 进入世界会调用 grabMouse，手动最小化也可能影响渲染 | 导出实例单独加载 ExportMouse 拦截抓取。使用 `--background`，确认日志出现 REM hidden true 且帧数持续增加。交互预览不受影响 |
| 4K 停在 1735 帧，退出码 248 | 日志先出现暂停保存、随后 Stopping! 和退出看门狗超时。触发停止的原因未确认 | 查临时目录的 preview.log、export.log 和 crash-reports。退出超时只说明关机过程卡住。缺少 REM exported 时不要封装，先用 1080p60 复测 |
| 播放器只听到钢琴 | 默认 exportTracks 是两条可切换音轨 | [封装](../engine/mux.py) 用 `--workspace endless-dreams --track mix`，直接读取预览 PCM，红石 1.0、原曲 0.6，混后限峰 |

### 性能定位

在临时目录的 `preview.log` 搜索 `REM ms/frame`。每 300 帧记录一次平均耗时，copy 包括分配缓冲和内存复制，writer 包括 Replay 提交和同步写管道。两者均不含之前的 GPU 回读。对照 `export.log` 中 FFmpeg 的帧率和码率。

M5、REM-Midnight、1440p60、x264 medium 50 Mbps 后台导出时，前 4200 帧复制约 0.59 ms/帧，写出约 7.95 ms/帧。一次 8 秒系统采样中，渲染线程 565 个样本有 247 个位于 OpenGL 换帧，125 个位于 write。换帧含等待 GPU 的时间，不能把全部等待算成可消除的开销。优先在同一镜头比较同步写出、有限队列异步写出和硬件编码，逐项切换并检查丢帧、音画时长与细节。

全曲后台导出 14568 帧用时 579.2 秒，平均约 25.2 帧/秒。前 48 个完整批次共 14400 帧，平均复制 0.61 ms/帧，写出 10.04 ms/帧。Replay 的 FFmpegWriter 在调用线程写入管道，直接换成同步写入的自研实现仍会等待编码器。先测有界异步写出，再评估绕过窗口交换和逐像素截图。

### 成片验收

验收时在临时目录查 `REM exported`，再用以下命令核对成片。当前全曲 242.8 秒，60 fps 为 14568 帧，120 fps 为 29136 帧。混音版应有一条双声道 AAC，章节数据流单独计数。

```sh
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames,duration,channels -of compact "成片.mp4"
```
