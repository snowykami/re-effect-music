# 用 Remotion Studio 预演《Endless Dreams》

[作品文档索引](README.md) · [公共知识库](../../../docs/README.md) · [Composition 源码](../../../studio/remotion/src/index.tsx)

> 历史原型记录。当前预览、试听和验收统一使用 Minecraft 客户端与[导演模式](../../../docs/director.md)，Remotion 仅保留作历史参考和后期工具。

工程沿用本地 video-workspace 的 Remotion 4.0.545、React 19.3.1、pnpm 锁定依赖和逐帧编排方式。当前项目可单独安装和启动，无需改动视频工作区。渲染时优先使用该工作区已下载的 macOS ARM64 浏览器。找不到时交由 Remotion 处理。

## 启动

在仓库根目录执行以下命令。已经备好素材和依赖的机器只需进入目录，执行最后一行。

```sh
cd "studio/remotion"
pnpm install --frozen-lockfile
pnpm run prepare-assets
pnpm run studio --port=3173
```

素材准备依赖 uv、作品目录中的 midnight-rough.mid 和 midnight-stage.zip。默认读取本机音乐库的 Midnight Ver. MP3。钢琴文件缺失或过期时会用 FluidSynth、MuseScore MS Basic 和 FFmpeg 渲染。可在本目录用 `uv run "../build.py" --studio "/path/song.mp3" "/path/font.sf3"` 指定音频与音色库。更改 MIDI、琴台或录音后重新准备素材。public 下的音频和 src/scene.json 已忽略。Studio 默认还会监听局域网接口，运行时注意网络可见范围。

## 使用

在 EndlessDreams 的右侧 Default Props 里勾选 piano 切换到 MIDI 钢琴，取消勾选恢复原唱。volume 为 0 到 1。cameraHeight 按格调整机位高度，fovOffset 按度调整垂直视场角，showShotName 在画面上显示章节名，导出前留意关闭。

- 钢琴模式默认启用 lead 和 backing，播放完整钢琴。单独勾选一项可独听主旋律候选或伴奏，都关则静音。独听同步筛选音符特效，青色为主旋律，金色为伴奏。原唱模式显示全部声部。双线分别取主旋律候选和第二钢琴轨，内声仍参与琴键和落雨。
- [voices.py](../music/voices.py) 将六处同键同时的零时长占位和实际演奏合并，保留 1108 个唯一落点。旋律独听移除延音踏板并在下一音截断连奏。完整钢琴沿用原演奏。实体琴台按模板的三个八度排布，超出音域的音只在显示时折回同名键，约 00:43.430 起音交给灯桥。
- lyrics 控制全曲歌词，chinese 单独开关中文意译。默认在 00:18.440 开始的琴台使用世界文字，01:22.060 开始的副歌使用跟随光点，其余段落使用底部字幕。勾选 subtitles 可统一为底部字幕。
- 优先读取[仓库 TTML](../music/lyrics/1911225302.ttml)（[歌词源](https://cdn.liteyuki.org/snowykami/music/lyrics/1911225302.ttml)）。英文按文件中的音节时间高亮，中文使用内嵌译文。缺失时依次尝试 `music/local/` 下的同名文件和 `midnight.yrc`、`midnight.zh-CN.json`。替换后运行 `pnpm run prepare-assets`。

时间轴以 60 fps 编排，分辨率 1920 × 1080，共 14,568 帧。七个 Series 片段将局部帧换回歌曲时间，跨章节共用一个 WebGL 画布。章节边界是编排标记，转场可以跨越边界。修改分段时同时检查曲线时间和声音。

### 人声与钢琴校时

默认开启 `followVocals`。以原唱、歌词和镜头为基准，按乐句调整 MIDI 音符、踏板及对应特效。钢琴全轨、主旋律和伴奏都从调整后的 MIDI 重新合成。关闭可对照原钢琴节拍。人声吐字与原唱伴奏的重拍有时错开，校时优先照顾唱词入口。

[TTML 校时表](../music/ttml-sync.json) 和 [旧版 YRC 校时表](../music/vocal-sync.json) 每项为一对毫秒数，依次为原 MIDI 时间和目标时间，两列都要递增。中间事件线性插值。修改后运行 `pnpm run prepare-assets`。可在 01:31.780–01:36.300 对照第一副歌的词头、游标和落点。游标按最近 360 毫秒的词进度计算尾迹，琴台缩短为 215 毫秒。

## 验证与导出

```sh
pnpm run typecheck
pnpm run still EndlessDreams "out/chorus.png" --frame=5040 --scale=0.5
pnpm run render EndlessDreams "out/transition.mp4" --frames=4860-5039 --scale=0.5
pnpm run render EndlessDreams "out/piano.mp4" --frames=4908-5027 --scale=0.5 --props='{"piano":true}'
```

Remotion 管理播放、音轨、时间轴、参数和导出。项目保留 [MIDI 与结构读取](../../../studio/build.py)、[镜头曲线](../../../studio/camera-track.js)、[本曲机位](../../../studio/score.js)、[粒子轨迹](../../../studio/motion.js)和[场景渲染](../../../studio/stage.js)。旧网页仍可打开。其浏览器本地修改不会自动导入，本工程使用源码里的 20 个机位。Studio 当前只公开全局镜头偏移，各机位仍在源码里编辑。两个固定机位段可叠加 MC 实拍，另有独立静帧供对照。

## 动态实机预览

[MC-BSL-Preview](http://localhost:3173/MC-BSL-Preview) 直接试听原曲 00:16–00:34，默认原唱。[EndlessDreams](http://localhost:3173/EndlessDreams) 默认开启 `bsl`，在 00:15–00:35 和 03:29.170–03:47.440 分别使用首尾两座琴台的实拍，首尾各用 0.75 秒过渡。音符、落键和歌词继续按各自的歌曲时间计算。

底片是 1920 × 1080、24 fps 的实机视频。极光按帧更新，水面及光影按客户端运行时间变化。Studio 以 60 fps 叠加可编辑的演出层，不需要同时运行 MC。关闭 `bsl`、修改 cameraHeight 或 fovOffset、缺少视频时，主合成使用三维预演。录制后的水面不会实时反射后叠加的特效。

先生成[全曲地图](scene.md#全曲地图)，再运行 `python3 "studio/minecraft/capture.py" --video` 和 `python3 "studio/minecraft/capture.py" --returning`，分别生成 public 下的 midnight-bsl.mp4 和 returning-bsl.mp4，需要 FFmpeg 和下述拍摄环境。当前视频采集按本机 Retina 二倍缩放配置。旁观飞行的动态视场角已关闭。

## 实机参照

在 Studio 左栏打开 [MC-BSL-front](http://localhost:3173/MC-BSL-front) 或 [MC-BSL-side](http://localhost:3173/MC-BSL-side)。其余六段可在左栏选择对应的 MC-BSL 静帧。八张 2560 × 1440 静帧由本机客户端、原版材质、Iris 和 BSL 10.1.10 拍摄。极光由 [Aurora.java](../../../studio/minecraft/Aurora.java) 在截图前采样两层末地烛粒子。离开实拍机位时，动态合成 EndlessDreams 使用程序纹理和自制天空着色器，实机存档保留全程地形、建筑和巡游机位。

从根目录运行 `python3 "studio/minecraft/capture.py"` 可重拍。该本机脚本依赖 macOS、Zulu JDK 25 和 /Applications/HMCL 下已备齐的 REM-26.3。它将生成的全曲存档复制到独立临时目录，完成后退出并更新 public 下八张本地参照图。运行日志及测试世界留在打印的目录内。无需向常用实例安装测试模组。

模板坐标 (u,v,w) 对应实机方块 (-23+u,v,w)，其中心为 (u-22.5,v+0.5,w+0.5)。Studio 沿 +Z 取景，+Y 向上，1 单位等于 1 格。换回实机时，预览 X 加 0.5，Z 加随行路程。正面机位取第 19 秒的眼位 (0.5,11,-25)，俯角 8.3659°，垂直视场角 49°。落键、漂浮光点和歌词允许亚格坐标。
