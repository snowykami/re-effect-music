---
name: rem-music-analyze
description: 解析、体检并对照 REM 项目中的 MIDI、MusicXML/MXL/MSCZ 乐谱和 TTML/YRC/LRC 歌词，输出结构化 JSON 与对齐预检报告。触发于“分析 MIDI”“检查乐谱”“解析歌词”“对照两份谱/歌词”“排查音域或变速”。
---

# REM 乐谱、MIDI 与歌词解析体检 SOP

在写分镜、映射琴台、编排粒子线或做录音对齐前，先用 `tools/music/` 对素材做结构化体检，避免把错轨、限键、未展开反复或时间倒流带进演出工程。

## 1. MIDI 体检、导出与双谱对照
```sh
# 体检单份 MIDI：轨数、通道、音域、最大并发、变速表、CC64、碎音与限键告警
uv run tools/music/midi.py "<file.mid>"

# 对照原谱与对齐谱（或两份候选 MIDI）的音符数、时长与粗位点漂移
uv run tools/music/midi.py "<原谱.mid>" --compare "<对齐谱.mid>"

# 按精确 Tempo Map 换算为绝对秒数导出 JSON（可按轨号过滤）
uv run tools/music/midi.py "<file.mid>" --tracks 0,1 --export-json "<out.json>"
```

重点核对项：
- **单轨多通道**：报告告警同一轨有多个发音通道时，不能直接按 `track` 分声部，需按 `channel` 拆分。
- **6 八度琴台音域**：REM 标准琴台为 MIDI `24–95`（`C1–B6`），关注 `out_of_6oct_stage` 计数，决定移八度还是保留原音高仅做粒子映射。
- **原谱 vs 毫秒对齐谱**：`1000 PPQ + 60 BPM`（1 tick = 1 ms）属于按录音时间重定时后的演出谱，看记谱时值应回查原谱（如 480 PPQ）。
- **碎音与限键**：`<25ms` 碎音多为转录伪影或重叠触发；跨度 <= 2 八度且无黑键需怀疑是“原琴/光遇/简易版”。

## 2. MusicXML / MXL / MSCZ 乐谱解析
```sh
# 体检小节数、调号/拍号/速度变化、反复记号、连音组（五/六连音等）与声部音域
uv run tools/music/score.py "<score.musicxml|score.mxl|score.mscz>"

# 导出按小节与拍位组织的谱面 JSON
uv run tools/music/score.py "<score.musicxml|score.mxl>" --export-json "<out.json>"
```

重点核对项：
- **反复与跳跃（`repeat` / `ending` / `segno` / `coda`）**：从 MuseScore 导出 MIDI 前务必确认反复已按目标录音展开。
- **OMR 识别谱的连音组与装饰音**：检查报告列出的 `tuplets` 小节（如五连音、六连音），确认没有挤占下一拍。
- **MSCZ 工程**：工具只读元数据和声部概况；需要精确小节和音符数据时，先用 MuseScore Studio 导出 `.musicxml` / `.mxl` 和 `.mid`。

## 3. TTML / YRC / LRC 歌词解析与对照
```sh
# 体检单份歌词：行数、逐字/逐行精度、译文覆盖、多歌手分布、时间倒流/重叠告警
uv run tools/music/lyrics.py "<lyrics.ttml|lyrics.yrc|lyrics.lrc>" --show-lines 10

# 对照两份歌词（如 AMLL TTML vs 网易云 YRC）的行首偏移中位数与最大偏差行
uv run tools/music/lyrics.py "<a.ttml>" --compare "<b.yrc>"

# 导出标准化 JSON
uv run tools/music/lyrics.py "<a.ttml>" --export-json "<out.json>"
```

重点核对项：
- **不要拿歌词硬拉整首伴奏**：钢琴和音符特效以按乐句校好的 MIDI 为准，TTML 保留独立时间戳；对照发现整体偏移 > 150 ms 或单句跳变时，优先检查是否用错了录音版本。
- **多歌手与和声**：多人合唱看 `agents` 与 `bg_segments` 字段，不要按钢琴轨数推断演唱者。

## 4. 后续衔接
- 若发现谱面与目标录音存在匀速或分段变速漂移，按 [docs/music/transcription.md](../../../docs/music/transcription.md#如何与最终录音同步) 记录锚点或用 DTW 对齐，并输出左右声道对照音频听校（60 fps 下 1 帧 ≈ 16.7 ms）。
- 导出给分镜/客户端使用的临时 JSON 放进作品的 `music/local/` 或会话 scratch 目录，不要污染公共仓库。
