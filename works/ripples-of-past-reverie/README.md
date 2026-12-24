# 昔涟 · Ripples of Past Reverie

星图终章 · [昔涟抱书持羽粒子画](assets/cyrene-portrait/README.md)（161.778 秒成形）

[第二版分镜提案 · 一页涟漪](storyboard-v2.md) · [官方中文正片时间表](official-mv.md) · [整体脚本第一稿 · 等你回头的那座城](storyboard.md) · [与官方短片的对照笔记](reference.md)

当前主线《一页涟漪》按 [MIDI 演出镜头表](mod/export.cjs)运行。第二版提案保留作旧稿。SnowyKami 在首尾水庭坐奏，风筝和列车不参与演出。跨景用翻页、萤火、五线谱、花瓣和水波遮挡换景。连续运动的镜头共享端点，特写切入时重新计算速度。各段时间使用歌曲秒数。

| 时间 | 画面 | 音乐关系 |
| --- | --- | --- |
| 0–31.111 | [水庭](scene/reverie.py)推向书中琴 | [简化双谱表](scene/score.py)按降 B 大调标记调号，每页三组大谱表，前奏每三小节翻页。0.6–6.5 秒左下角按音轨显示署名，14 秒推近琴谱，18.667 秒切入琴手侧脸，21 秒转向琴键，27 秒带出[树下照片](mod/src/rem/cyrene/Opening.java)。金色星标跟随起音，旋律亮粉色，伴奏亮冰蓝色，长音保持高亮 |
| 31.111–50.667 | [树下相册](mod/src/rem/cyrene/Chairs.java) | 旋律花瓣从相册右页飞出，伴奏星点在椅前短落，起音时点亮座面。37 秒从奖杯跟随音符环绕至望远镜，41 秒看日记，43.472 秒从「请」字起跟随三只蝶绕树穿林，末次和弦点亮蝶翼 |
| 50.667–76 | [午夜麦田](scene/meadow.py) | 冰蓝流星穿线或落麦，前两处落星先唤起两只小蝶，后续十六只随起音离开麦田，汇成大蝶后散入极光 |
| 76–111.111 | [樱花水道至海湾](scene/halls.py) | 80–90.667 秒切至[露天四重奏](mod/src/rem/cyrene/Ensemble.java)，低声部拨竖琴，重拍带动打击乐，高声部交给里拉琴和双管。87.111 秒拉回 Luna 中控室，89.111 秒切到推杆。光束展开成五线谱，90.667 秒借霞光切回水道，91.111 秒起接入[九词分镜](storyboard-nine-words.md)，花瓣化鸟，托星成心 |
| 111.111–130.667 | 秋千上的书与[光弦竖琴](mod/src/rem/cyrene/Harp.java) | 115–118 秒靠近竖琴。左手伴奏拨弦，右手旋律从书页飞出。120 秒起翻页逐渐加快，125.333 秒起纸张按起音离开书脊，书芯随之变薄 |
| 130.667–138 | 星空琴台 | 星尘由中央向两翼聚成 88 键，镜头从斜侧回到正面，落条最多提前 1.8 秒入场，触键时两侧散出随力度变化的星点 |
| 138–172 | 星图 | 保持钢琴演奏，七枚属性图案收笔后各自动起来，火星上卷、雷光闪动、风旋带起微尘。余光收束后直接聚成昔涟画像，仅两侧外发随风轻拂，发饰、五官和书页保持稳定，最后化蝶 |
| 172–结尾 | 水庭 | 跟随[最后一只蝶](mod/src/rem/cyrene/Farewell.java)退回水面，182.330 秒的末音触发金色涟漪 |

更换 MIDI 后，先用 [prepare.py](music/prepare.py) 更新演出数据，再从仓库根目录运行 `uv run works/ripples-of-past-reverie/scene/score.py`，同步生成开头和尾奏的谱面贴图及游标坐标。随后运行 `uv run works/ripples-of-past-reverie/scene/pianist.py`，从同一版音符和本地 cyrene.mid 的 CC64 烘焙双手与踏板。掌心跟随邻近音群，琴键仍逐音触发。换踏前后各留约 0.1 秒给脚踝旋转。

[纤细版皮肤](assets/skins/lineup.png)由 [skins.py](scene/skins.py) 生成，琴手参考 [SnowyKami 自设](https://github.com/snowykami/stickers/blob/main/ref/oc_master_ref.png)。改色后先运行皮肤脚本，再运行琴手脚本。合奏复用粉发和金发皮肤，另以紫色和蓝色重配竖琴手和双管手。四重奏和秋千共用 `concert_harp` 琴架，两段各按音域分配 15 根粒子弦，里拉琴用 7 根。换谱或皮肤后运行 `uv run works/ripples-of-past-reverie/scene/ensemble.py` 重建四人和乐器，换谱还需核对 `Harp.java` 的定弦与起音测试。

[Luna 导播间](scene/booth.py)参考[自设图](https://github.com/snowykami/stickers/blob/main/ref/luna_master_ref.png)。观察窗外直接渲染乐队，桌面时间轴跟随最后一小节，顶部预监复用相册截图，声场、天气与负载按节拍示意。左墙时钟用约一秒的同一窗口采样本地服务端（S）和客户端（C）游戏刻，波形按速率示意，未就绪显示 --，离线导出用 REF 标注两条 20 TPS 参考线。R 显示客户端实际帧率或离线导出目标帧率，A 显示 REM 的 PCM 采样率（kHz），实时静音时显示 --。区块图显示乐台周围 7×5 个客户端区块，青色表示已加载，金框标记乐台。右墙显示谱面卷帘、六次烟花的生效区间和晨曦倒计时，推杆启动后切换为行程百分比。更换谱面后重新生成导播间图集。正反打两组命令方块随推杆依次点亮指示灯，仅展示模型，不执行指令。运行 `uv run works/ripples-of-past-reverie/scene/booth.py` 重建皮肤、动作和设备。推杆位移与手臂共用 89.333–90.444 秒的动作区间，调整后检查穿窗及“光”的衔接。

合奏段的[山城与花台](scene/terraces.py)由存档方块搭建，台面中心为 (44.5, 9, -62)，面向北侧神殿。台口嵌纹、鼓垫、乐手和乐器由导演模式叠加。修改后运行 `uv run works/ripples-of-past-reverie/scene/world.py`，用导演模式检查 79–92 秒的进出场、屋顶和琴弦遮挡。

### 星光与画像

- 相册到麦田的[蝶群航迹](mod/src/rem/cyrene/Crossing.java)按演出时间重建，沿老树西侧穿过林窗。麦田保留 REM-Midnight，主渠和支渠接到木桥下方，田边补浅水塘。固定星空随相机平移消除近景视差。普通流星在画面顶部往下 33% 处响应起音，前四颗流星在 54.889、57.556、62.222、65.778 秒触麦。第五次由蝶翼粉光点麦，72.889 秒的长音在同一株麦穗上触发金色涟漪和逆行星，沿 2.22 秒的延音升入极光。星尘与蝴蝶按绝对时间求值。
- 138.222 秒起由 21 次真实起音接力，每枚图案分三笔画出。画面从左到右依次为物理、火、冰、雷、风、量子和虚数。155.111–161.778 秒，1,470 个主粒子离开轮廓，子粒子错峰渐显，24 支笔沿线条落成 14,500 点画像。画像停留 4.89 秒后从 166.667 秒起按八次起音分成 32 只粉蓝蝴蝶。
- 蝶群原先沿画面平移，双翼一直正对镜头。现按三维航迹切线定朝向，转弯时由横向加速度计算侧倾，沿身体纵轴拍翅。起飞点取自画像相邻点的重心。麦田中那只大蝶是星座轮廓，保留平面构图。
- 换画像后从仓库根目录运行 `uv run works/ripples-of-past-reverie/scene/star_art.py` 更新属性轮廓、画像笔序与蝶群分组，检查 138–172 秒实机片段。

[粒子回归检查](test/ParticleCheck.java) 读取已构建的演出数据，用 Java 25 在仓库根目录执行。将 Gson 的实际路径替换到类路径中。

```sh
java -cp "engine/out/rem-engine.jar:engine/out/rem-cyrene.jar:/path/to/gson.jar" "works/ripples-of-past-reverie/test/ParticleCheck.java"
```

按每秒 60 帧正序和倒序比较各测试区间的机位、模型姿态、字幕衬底和粒子指令，留影另按 MIDI 核对座面命中数，并检查单帧预算。最终画面以 MC 导演模式为准。

### 切镜预加载

导演模式使用 16 区块或更高视距即可自动启用。旁观玩家固定在区块 (2, 3)，摄影机单独运动。开播时检查镜头端点和周围一圈区块，提前解析镜头中的道具模型。低于 16 区块或目标区块等待超过 15 秒时回退到玩家跟随。作品设置不会改写用户视距。自由机位从旁观玩家所在地开始。

旧逻辑在玩家与摄影机三维距离超过 48 格时暂停时钟，再传送并等待区块，垂直升降也会触发。完整光影、16 区块、静音单调时钟实测，七个切点各播放前后 1 秒，旧版七次进入等待，预加载版两轮均为零。当前星河到星图已改为连续运镜，剩余六个跨景切点。此测试检查播放时钟连续性，不能保证每帧都赶上显示器刷新。

从仓库根目录运行 `uv run engine/preview.py ripples-of-past-reverie --test`。输出中 waiting 为进入等待状态的采样次数，elapsed 为实际耗时，maxStep 为相邻采样观察到的最大演出时间差，单位均按秒计时。调整机位后需复测并检查远景。

### 预览排错


- 旧水反用亮度符号选择青色或琥珀色，粉色会误判。现在由 `waterLight` 传入 RGB，触水改调 `waterRipple`，以演出秒数减起音时间作为波龄。水面法线与高光共用波峰。两类光源共享 16 个槽，满额保留较亮的光源。未注册的普通粒子不会自动产生倒影。
- 旧椅脚、立柱和包边有共面重叠。修改 [道具源文件](scene/props.py) 时留出面间距，移动镜头检查细边。相册与书的纸面也要错开。
- [散页](mod/src/rem/cyrene/Pages.java)使用 [loose.py](scene/loose.py) 生成封皮、书芯和散页模型，首次进入秋千段时以 120 Hz 预积分，按绝对时间插值。纸面弯曲使用分段骨骼，风场和重力作用于整张纸，未做逐顶点布料碰撞。
- 麦田使用午夜 18000 刻。演出时间和世界时钟分开，切章检查时看天空与流星是否同时出现。

```sh
uv run engine/preview.py ripples-of-past-reverie --background --stills 1 5 12 23 28 34 44 59 71 78 85 92 104 116 127 143 162 181
```

转场实机复查可用 `--stills 2.4 3.55 4.444 30.91 31.111 31.31 130.4 130.667 130.9`。道具展示台用 `--props`，3 秒切换相册。模型接口见[道具建模](../../docs/props.md)。

录音选用张韶涵、HOYO-MiX 的[中文单曲](https://music.163.com/#/song?id=3316968660)与 Cassie Wei、HOYO-MiX 的[英文单曲](https://music.163.com/#/song?id=3316971855)，均为 192 kHz / 24-bit 超清母带无损 FLAC，186.671 秒。底谱为用户提供的《昔涟.mid》，署名与授权待核实。此版是基于底谱的改编。音频和谱面只保存在被忽略的 `music/local/`。

从仓库根目录运行。将原始 MIDI 复制为 `works/ripples-of-past-reverie/music/local/source.mid`，原文件指纹由脚本检查。依赖见[导演模式](../../docs/director.md)，仅合成试听无需启动 MC。

```sh
uv run python .agents/skills/rem-music-download/scripts/ncm.py download 3316968660 --work ripples-of-past-reverie --level jymaster --title 昔涟
uv run python .agents/skills/rem-music-download/scripts/ncm.py download 3316971855 --work ripples-of-past-reverie --level jymaster --title "Ripples of Past Reverie"
uv run engine/build.py ripples-of-past-reverie
uv run works/ripples-of-past-reverie/scene/world.py
uv run engine/preview.py ripples-of-past-reverie
```

生成的 `cyrene.mid` 保留双轨、480 PPQ 和歌词，主体按录音脉冲设为 67.5 BPM。前八拍右手延后一个十六分音符，左手弱拍收轻，去掉 15 个零时长重复音。在原谱第 120 拍（从零计）插入四拍 F 属和声过门，176 秒后跟随尾奏渐慢。MIDI 至 183.63 秒，试听留出约 3 秒余音。本作使用 88 键琴台，保留原音高。

运行 `uv run works/ripples-of-past-reverie/music/audition.py` 可从导演模式最终混音生成中文 `cyrene-mix.mp3` 和英文 `cyrene-mix-en.mp3`。独奏见 `cyrene-piano.mp3`。用 `cyrene-compare.mp3` 左原曲、右钢琴核对 1:44–1:53 的过门与 2:51–3:03 的尾句。

## 双语试听

独立地图模板为 Ripples-Reverie-Fields，首次进入会复制为 Ripples-Reverie-Fields-v12。重新造景后用 `uv run engine/preview.py ripples-of-past-reverie --isolated` 查看新模板。按 1–9 跳段。三轨 PCM 位于 `engine/out/rem/ripples-of-past-reverie/`。

[海床](scene/seabed.py)在建图时调用本机 MC 的原版 PerlinNoise。水庭、樱湾和秋千栈桥使用浅滩与局部珊瑚礁，中央倒影区留白。调整后运行 `uv run works/ripples-of-past-reverie/scene/world.py` 重建模板，再用 `uv run works/ripples-of-past-reverie/test/check_seabed.py` 检查区块和含水状态。检查镜头可选 0.9、78、96.1、99.3、112.3、175.7 和 181.8 秒。

中文原唱沿用 TTML 逐字起音。[歌词分镜](mod/export.cjs)按每句首字的毫秒数选择版式。书中琴与人物近景采用屏幕竖排，麦田四句按[场景坐标](mod/src/rem/cyrene/WorldLyrics.java)布置，末句从画面下缘交接到水面后逐字化开。镜头移动快或中英连唱时保留经典字幕。英文译文固定在下缘。关闭粒子特效时回退到经典字幕。

按 M 切换钢琴、钢琴＋中文、钢琴＋英文、钢琴＋英文（日语念白）及静音。两版原唱均含伴奏。[混音配置](mod/project.json)分别将中文、英文原唱按 0.255、0.285 与单位增益的钢琴混合。[念白与母带处理](music/narration.py)在加入对应语言的念白后给三版混音补偿 2.6 dB，四倍过采样限幅。纯钢琴保留独奏动态，无念白。

[中文 TTML](https://blog.sfkm.me/api/v1/music/song/3316968660/lyric/ttml) 与 [英文 TTML](https://blog.sfkm.me/api/v1/music/song/3316971855/lyric/ttml) 来自博客公开接口，均署名 ITManCHINA。英文录音为 Cassie Wei、HOYO-MiX 的 Ripples of Past Reverie。中文原唱的 28 行逐字歌词配[博客 AI 英译](https://blog.sfkm.me/api/v1/music/song/3316968660/lyric/translations?source=ttml-amll&lang=en)，[本地缓存](music/lyrics/3316968660.en.json)按原文和出现次数匹配。英文原唱的 39 行逐音节歌词配英文 TTML 自带中译，日语念白版配[日译稿](music/lyrics/3316971855.ja.json)和带假名的粒子字。原文随演唱高亮，译文按原文整行切换。纯钢琴和静音沿用中文版。原始 TTML 保存在 music/lyrics。英文里仅标整词的多音节词由 [prepare.py](music/prepare.py) 的 CUTS 估算内部分界，保留词首尾时间和拼写。复查首句、约 59 秒的快句和 172 秒起的尾句时可切到钢琴＋英文。
