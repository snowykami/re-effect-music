---
name: rem-blog-audio
description: 通过 Snowykami 的 neo-blog 公开歌曲接口核对录音版本、下载原曲到 REM 本地素材目录、检查音质和完整性。适用于博客音源入库、原唱对齐与混音准备。
---

# 博客原曲入库

在 REM 根目录执行。先从作品笔记、博客歌曲链接或本地博客歌词缓存核实网易云歌曲 ID。同曲中英文、伴奏、翻唱与现场版可能各有 ID。用起句、歌手和时长确认，若仍有歧义先询问。

需要 Python 3.11+、curl、FFmpeg 和 ffprobe。先看元数据，再用相同参数去掉 `--info` 下载。示例为《昔涟》中文单曲。

```sh
uv run python .agents/skills/rem-blog-audio/scripts/download.py 3316968660 --workspace works/ripples-of-past-reverie --title 昔涟 --info
uv run python .agents/skills/rem-blog-audio/scripts/download.py 3316968660 --workspace works/ripples-of-past-reverie --title 昔涟
```

- 只使用公开可播放歌曲的默认音质。接口按博客设置和已有权限返回音源，检查实际编码、时长和 SHA-256。不要把 MP3 转码成 FLAC 充当无损。
- 不读取密钥或登录 Cookie，不展示或保存临时播放地址。遇到不可播放、版本不一致或片段，停止并请用户提供对应录音。
- 输出在 `works/<作品>/music/local/<ID>.<扩展名>`，保留原文件。相同内容可复用，同名不同内容会报错。用 `git check-ignore` 确认忽略目录，不提交音频。
- 用 `uv run tools/music/intake.py works/<作品>/music/local` 核对素材。对齐时保留原谱，用独立文件输出试配和分声道试听。
