# 守夜人 · Endless Dreams (Midnight Ver.)

[作品文档索引](README.md) · [音乐序列知识库](../../../docs/music/README.md)

成片以 [Midnight 人声版](https://www.youtube.com/watch?v=govRkN_AH6w) 为准。本地录音长 04:02.798，网易云 ID 为 `1911225302`。[发行介绍](https://music-tw.line.me/album/5312704) 说明了双人声改编。同一张单曲另有 [Instrumental](https://www.youtube.com/watch?v=0RBh_tX5Dfs)，可参考伴奏层次，尚未核对两版时间轴。

## 谱源

[Kivo 的 DEEMO II 钢琴改编](https://www.youtube.com/watch?v=Outd-hDocP8) 发布于 2021-09-18，早于 Midnight 版的 2022-01-21。作者简介提供 [MIDI](https://www.mediafire.com/file/p65hwk7dn4gs3dt/Endless_Dreams.mid/file) 和 [PDF](https://www.mediafire.com/file/iym4o3eena8yahw/Endless_Dreams.pdf/file)。另有 [Yamaha 出版钢琴独奏谱第 20 曲](https://www.ymm.co.jp/p/detail.php?code=GTP01100247&dm=sl&dso=20)。未确认有按 Midnight 录音制作的公开总谱或 MIDI。

## 本地素材、对齐与字幕

素材保存在 `works/endless-dreams/music/local/`，未确认再分发许可，仅在本地试配。环境变量可用 `REM_ENDLESS_DREAMS_AUDIO` 指定本地原曲 MP3。

- `kivo.mid` 为作者原谱，03:49.658，480 PPQ，两个钢琴轨分别有 705 和 409 个起音。用 MuseScore 查看谱面时选这份。
- `midnight-rough.mid` 用于早期按秒驱动画面。保留两个钢琴轨的演奏事件，另加 31 个来自 neo-blog 逐词歌词缓存的行首标记。固定 60 BPM、1000 PPQ，方便按毫秒读取。首个标记为 00:18.250，末个为 03:47.440。标记与音符分别计时。
- `midnight-aligned.mid` 由 [alignment.py](../music/alignment.py) 生成，整合包 `performanceMidi` 亦指向该文件以补充力度与踏板。
- `compare.mp3` 截取录音 00:39–01:09，左声道为原唱，右声道为粗对齐 MIDI 的 MS Basic 钢琴渲染。

### 分段对齐与多语字幕

- **当前 MC 预览对齐**：构建器调用 `studio/build.py --mc` 准备本地素材。钢琴、分轨和音符事件统一使用 [alignment.py](../music/alignment.py) 的首尾映射：首音 9.720 秒，17.120 到 223.463 秒沿用原谱，末和弦 233.035 秒；TTML 保留独立时间，避免整首伴奏随音节伸缩。
- **三语字幕**的第一行英文按音节高亮，第二行先中文再日文。英文和中文来自[仓库 TTML](../music/lyrics/1911225302.ttml)（[歌词源](https://cdn.liteyuki.org/snowykami/music/lyrics/1911225302.ttml)），日文取自 [lyrics.ja.json](../mod/lyrics.ja.json)，按行首毫秒匹配。调整歌词后运行 `uv run engine/build.py endless-dreams`。
- **早期粗对齐估算**：用 12 个音级的能量变化寻找对应乐句，再用起音强度估算偏移。原谱时间 t 和目标时间均以秒计，目标时间约为 `0.98 × t + 偏移`。偏移在原谱 31.1 到 34.9 秒之间由 6.34 线性增加到 7.31，随后到 199.8 秒缓慢降至 7.27，再到 203.7 秒增加到 9.70，区间外沿用最近端点。中段可先试做重拍和旋律特效，前奏、间奏稀疏处和尾奏需听校。

## 形态选型 · 水面上的琴

把琴键、前进的音符线和第一人称安排在同一片水面上。观众先看见一架琴，再从琴键上方穿过，从斜上方跟随两声部的击打点前进，最后回到琴前。贯穿全曲的动作是晶体落下、方块点亮、余波散开。青与琥珀表示两条 MIDI 轨，人声交接另听校。

本地 `works/endless-dreams/music/local/study.mp4` 是 24 秒动态分镜，取四个相似乐句各 6 秒，保留原唱相对响度。画面由粗对齐 MIDI 驱动，展示构图，未使用游戏渲染。下表按逐词歌词的行首定位。响度用包含该行首的整十秒窗口计算单声道 RMS，起音数包含和弦内所有音符。

| 录音 | 起音数 / RMS | 演出设计 |
| --- | --- | --- |
| 00:18.250 | 19 / −20 dBFS | 靠近水面，第一颗晶体落键，先让观众看懂触发关系。 |
| 01:21.910 | 82 / −11 dBFS | 斜俯拍两排音符，音高横向展开。同一声部同时起音取最高音作为落点。 |
| 02:45.130 | 70 / −10 dBFS | 抬高俯拍，两侧分轨，击打后短暂扩散。前方留出待击音符，后方留一段亮线。 |
| 03:29.170 | 25 / −15 dBFS | 回到第一段的构图，镜头后退。03:30–03:40 已降到 −21 dBFS，收掉长线，让最后的余波独自消失。 |

第一处过渡可从 00:41.800 开始。歌词开始寻找答案，视角从看琴变成跟随一个音。01:45–02:05 的间隙留给侧面看舞台结构，02:05.080 再回到轨道。歌词只在乐句落稳时出现，前进时留出消失点。

### B 站参考

- [不背完牛津高阶不改名的红石特效演示](https://www.bilibili.com/video/BV1ba411S7GX/) 01:23 和 01:45。蓝色环境与分散在两侧的星尘衬托中间的亮点。
- [Soma-Komeiji《Flower Dance》](https://www.bilibili.com/video/BV1mt411N7L3/) 第一分 P 的 01:24 和 01:46。高机位让青、金两组待击音符同时可读。
- [Soma-Komeiji《紅蓮華》](https://www.bilibili.com/video/BV1eJ411T7xe/) 00:20 和 01:30。弧线在琴键处收束，击中时点亮对应键位。

本轮按投稿标题、简介和已有抽帧笔记筛选。以下为创作取舍，未逐部核看视频。

- [使一颗心免于哀伤](https://www.bilibili.com/video/BV1B1421t7i3/) 的共切弧适合接旋律。参考[以往抽帧](../../../docs/HANDOFF.md)的 02:11 侧视。
- [六兆年と一夜物语](https://www.bilibili.com/video/BV1Ci4y137Zb/) 的音游模式启发了落点设计。保留落点，去掉计分和判定界面。
- [这么可爱真是抱歉 VR](https://www.bilibili.com/video/BV1Wu4y1G7Yb/) 的简介提到逐字歌词。这里先测试歌词固定在岸边，避免文字贴脸。
- [轻涟](https://www.bilibili.com/video/BV1cG411S787/) 的简介从曲名解释意象。这次选用反复出现的晶体作为动作线索。
- [自动演奏的钢琴](https://www.bilibili.com/video/BV1M54y1S7ii/) 与[远航星的告别](https://www.bilibili.com/video/BV1S1ZEB2EtZ/) 分别提供固定乐器和同步移动的对照。

## 首段试片计划（历史）

选定 Kivo 双轨 MIDI。先做 Midnight 录音 00:39–01:09 的 30 秒试片，方便和现有试听片段比较。

1. **准备实例**。保留 HMCL 的 1.21.11 日常实例。选用独立的 26.3 Fabric 实例和 ARM64 JDK 25，按[拍摄环境清单](../../../docs/minecraft.md)验证 BSL 和 Replay Mod 导出。
2. **校时**。以原唱时间为准，读取 `midnight-rough.mid` 和逐词歌词。检查首尾重音与人声入口。MIDI 内的 31 个标记只表示行首，逐词效果另读 YRC。
3. **编排**。先人工选出旋律和低音事件。用本曲脚本安排旋律轨迹、低音触发的方块亮灭和一句世界空间歌词。通用库只负责读取素材、时间查询和几何计算。
4. **预览**。在简单舞台上固定机位，验证暂停、回跳和重复播放同一时刻时位置一致。AI 和编辑器后续可修改同一份编排。
5. **导出与后期**。先试 60 fps。第 n 帧取录音时间 `39 + n / 60` 秒，n 从 0 到 1799。核对导出首尾画面，后期从原唱第 39 秒铺音。确认镜头和特效同步后再扩至全曲。
