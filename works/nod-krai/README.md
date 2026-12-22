# 挪德卡莱 Nod-Krai · 谱源收藏

[音乐知识库](../../docs/music/README.md) · [通用资源站](../../docs/music/sources.md) · [音画同步](../../docs/music/transcription.md)

参考录音为 [AURORA × HOYO-MiX，博客 00:13.47 起](https://blog.sfkm.me/music?id=2756019200&start=13.47)，播放器显示全长 4:20。用[官方主题曲现场介绍](https://ys.mihoyo.com/main/m/news/detail/159109)核对曲名与演出阵容，搜索时排除战斗曲、地区组曲和预告片配乐。

## 钢琴与弦乐

| 谱源 | 已知内容 | 适合用途 |
| --- | --- | --- |
| [Dougcroft · 钢琴与提琴组](https://piano.cmdragon.cn/en/library/1vgbxlyvt) | 10 页，在线阅谱 | 优先看钢琴如何分担主唱旋律、弦乐如何接续长音 |
| [MuseScore 28026565](https://musescore.com/user/60428209/scores/28026565) / [28290610](https://musescore.com/user/78244414/scores/28290610) | 钢琴独奏，分别标注 4:16、4:17 | 与录音对照乐句。时长接近仍需核对段落和速度 |
| [stariwardsword/ari · 单曲 PDF](https://drive.google.com/file/d/18jx3ue26Sk93Py3AZbB9ZQ6nSbyaZULS/view?usp=drive_open) | [公开谱夹](https://drive.google.com/drive/folders/1amMPMDG0hj0J1oXZ2evobJW0WIzCD4xW)中的 7 页钢琴谱，已查看前两页 | [演奏与作者说明](https://www.youtube.com/watch?v=PQaRj2WiCyI)提到免费分享，翻奏或据此制谱时请署名 |
| [Leah Wang · Flat 双长笛谱](https://flat.io/score/6b083ef8bef9c67efb5ee8fa-nod-krai) | 两个长笛声部 | 候选旋律参考，尚未确认对应录音、覆盖段落及导出权限 |
| [TheFlyingTree · mymusic5](https://www.mymusic5.com/7h3f1yin97r33/321766) | 付费钢琴改编，作者注明增写了引子 | 参考装饰音和后段层次。同步前先标出新增小节 |

## 交响总谱与人声

- [B 站总谱扒谱与解析](https://www.bilibili.com/video/BV1WoYNzxETP/) · [YouTube 全曲扒谱视频](https://www.youtube.com/watch?v=sRg6cp92GOo)。可对照乐器进出和旋律交接。尚未确认有可下载的完整多轨工程。
- [neillknight · 独唱与五声部合唱](https://musescore.com/user/129684342/scores/41442663)。页面标注 1:21、37 小节、6 声部，适合研究局部人声分工。MuseScore 各版本的 MIDI、MusicXML 导出权限均待确认。

## MIDI 候选

| 来源 | 获取条件与限制 |
| --- | --- |
| [TheFlyingTree 改编 · MidiShow](https://www.midishow.com/zh-tw/midi/theflyingtree-midi-download-227400) | 四喜猫丸上传，4:44，3016 音符，单发音轨。改编另加引子，不能直接套用原曲时间 |
| [Grim Cat Piano · Patreon](https://www.patreon.com/grimpiano/posts/genshin-impact-157483060) · [试听](https://www.youtube.com/watch?v=jLLvuwzINmk) | 帖子列出 `Genshin Impact - Nod-Krai Main Theme.mid`，需会员解锁。优先试听并核对结构 |
| [LinnaSnow · MidiShow](https://www.midishow.com/midi/nod-krai-midi-download-254689) | 页面标注 3:46、120 BPM、1666 个音符，3 轨中仅 1 轨有音符。已适配游戏音域，比参考录音短 34 秒，适合试触发 |
| [Aki Be · Ko-fi](https://ko-fi.com/s/5ed814a920) | 适配 21 键等游戏布局，需检查音域压缩和移调 |

## 用 MIDI 驱动画面，后期加入原曲

优先核对主唱旋律和换段，撤下按总时长优先推荐的钢琴版。用 3:46 的游戏版时先查是否缺段，不能仅按总时长缩放。

### Google Drive 钢琴谱初查

开头 4/4，四分音符每分钟 76 拍，前四小节左手休止，第 5 小节加入伴奏。假定首音与第一句 TTML 起点 0.835 秒重合，以每拍 60/76 秒推算。下表比较候选乐句入口，正值表示谱面推算较晚。

| 谱面位置 | 推算时间（秒） | TTML 句首（秒） | 相差 |
| --- | ---: | ---: | ---: |
| 第 3 小节首拍 | 7.151 | 7.092 | +59 ms |
| 第 5 小节首拍 | 13.467 | 13.396 | +71 ms |
| 第 7 小节首拍 | 19.782 | 19.691 | +91 ms |
| 第 9 小节第 3 拍 | 27.677 | 27.541 | +136 ms |

第 19 小节改为 103 BPM。按上述假设，该小节起点为 57.677 秒，第九句歌词起于 58.175 秒。尚未确认该句对应哪一拍，不能直接把差值当作误差。以上只验证开头时间结构，TTML 不能验证实际音高或逐音起点。

本地 neo-blog 的 TTML 缓存中，第三句从 13.396 秒开始，第四句在 25.611 秒结束。可用这两句对照钢琴谱和独唱声部，单独标记旋律起音，再到后半段检查是否漂移。歌词时间用于定位乐句，不能直接替代音符时值。

### 本地转换实验

使用上方 stariwardsword/ari 的七页钢琴谱，作曲署名 HOYO-MiX。文件在 `works/nod-krai/music/local/`，仅供本地试验，不随仓库分发。

- `stariwardsword.pdf` 是原谱。`nod.omr` 与 `nod.mxl` 是 Audiveris 5.11.0 的原始识别工程和未校订结果。
- `Nod-Krai.musicxml` 是初校版。修正了部分低音、谱号、连音组和时值，去掉误识别的反复跳转与延长标记，补入速度。部分踏板、连线、跨谱表写法及力度未复原。
- `Nod-Krai.mscz` 与 `Nod-Krai.mid` 由 MuseScore Studio 4.7.3 导出。`Nod-Krai.mp3` 用 FluidSynth 和 MS Basic 钢琴音色渲染，包含尾音。

已核对 103 小节、首段 76 BPM、第 19 小节 103 BPM。从 MSCZ 再导出的 MIDI 与直接导出的一致。初校版共 1757 个符头，与 PDF 符号计数相同，仍需逐音校对。第 8、9、29、64、65 小节的高低音归属建议对照原谱再听。MIDI 从首音开始，未加录音前导，也未做全曲对齐。
