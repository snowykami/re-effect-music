---
name: rem-music-search
description: 为 REM 新曲执行词谱检索、逐字歌词抓取与素材入库建档。触发于“找谱”“搜 MIDI”“拉 AMLL TTML 歌词”“新曲素材入库”或整理 works/<song>/music/local/ 素材清单。
---

# REM 词谱检索与素材入库 SOP

成片配乐在后期加入，找谱的核心标准是**先对齐目标录音的段落顺序、主旋律起音和关键重拍**，不以 MIDI 音色好坏论优劣。

## 1. 先锁定目标录音版本
开始找谱前，向用户确认或从现有笔记读取：
- 曲名（中/英/日别名）、歌手/作曲、所属游戏或动画 OST 卷号；
- 唯一基准录音版本（原唱版、Midnight Ver.、Game Size 等）及平台标识（如网易云歌曲 ID 可配合 `rem-music-download` 下无损原曲与唱片封面，B 站官方 MV 或钢琴翻奏 BV 号可配合 `rem-bili-download` 查简介配布与提取 Hi-Res 音轨）。

## 2. 人机分工检索
全网谱站多有登录、积分或配布密码限制，按以下分工推进，**不要强行绕过登录墙或验证码**：

1. **生成多站检索式与直达链接**（参考 [docs/music/sources.md](../../../docs/music/sources.md)）：
   ```sh
   uv run tools/music/search.py queries "<歌名>" --artist "<艺人>" --en "<英文名>" --jp "<日文名>" --source "<作品/OST>"
   ```
   将生成的检索式和直达链接交给用户，并提醒避开“原琴 / 光遇 / FF14 / 简易版 / 单手版”等限键删节谱。

2. **自动拉取公开歌词**：
   - 从 AMLL TTML DB 按歌名/艺人检索或按平台歌曲 ID 直拉逐字歌词（内置本地索引缓存，无需 GitHub 登录）：
     ```sh
     uv run tools/music/search.py amll --query "<歌名>"
     uv run tools/music/search.py amll --query "<歌名>" --download 1 -o "works/<song>/music/local/<song>.ttml"
     uv run tools/music/search.py amll --platform ncm --id <歌曲ID> -o "works/<song>/music/local/<歌曲ID>.ttml"
     ```
     支持 `--platform ncm | qq | spotify | am | raw`。
   - 无 AMLL TTML 时，用 LRCLIB 拉取开放同步 LRC 作为行首参考：
     ```sh
     uv run tools/music/search.py lrclib --title "<歌名>" --artist "<艺人>"
     uv run tools/music/search.py lrclib --title "<歌名>" --artist "<艺人>" --download 1 -o "works/<song>/music/local/<song>.lrc"
     ```

3. **人工下载的谱面与音频归位**：
   - 所有原始下载文件统一放进 `works/<song>/music/local/`（确认该目录被 `.gitignore` 忽略，**绝不把未确认再分发许可的音频/MIDI/PDF 提交进公共仓库**）。
   - 保留原始下载文件不动，任何重定时、分轨或改调都另存为新文件名（如 `kivo.mid` vs `midnight-aligned.mid`）。

## 3. 入库盘点与建档
素材放入 `works/<song>/music/local/` 后，立刻执行只读盘点，汇总所有音频、MIDI、乐谱与歌词的指纹、时长、轨数与初步告警：

```sh
uv run tools/music/intake.py "works/<song>/music/local"
```

如需沉淀元数据台账（支持增量更新，保留已手填的 `source_url`、`author`、`license`、`role`、`notes`）：

```sh
uv run tools/music/intake.py "works/<song>/music/local" -o "works/<song>/music/local/manifest.json"
```

入库完成后，转入 `rem-music-analyze` 对候选 MIDI、MusicXML 和歌词做深度体检与对照。若全网无可用谱，按 [docs/music/transcription.md](../../../docs/music/transcription.md) 走“15–30 秒难段试分离/试转录 → 核对起音误差”流程。
