"""从博客公开歌单获取指定录音，保留原编码。"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def fetch(url, dest):
    # 不输出重定向后的临时播放地址。
    subprocess.run(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--location",
            "--proto",
            "=https",
            "--max-redirs",
            "5",
            "--retry",
            "2",
            "--connect-timeout",
            "12",
            "--max-time",
            "180",
            "--output",
            dest,
            url,
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("song_id", type=int)
    parser.add_argument(
        "--workspace",
        required=True,
        type=Path,
        help="作品目录，如 works/ripples-of-past-reverie",
    )
    parser.add_argument("--title", required=True, help="校验歌曲名")
    parser.add_argument("--info", action="store_true", help="仅查看版本")
    args = parser.parse_args()
    base = f"https://blog.sfkm.me/api/v1/music/song/{args.song_id}"
    folder = args.workspace.resolve() / "music/local"
    if folder.parent.parent.parent != (Path.cwd() / "works").resolve():
        parser.error("请从 REM 根目录运行并指定 works 下的作品目录")
    folder.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp) / "source"
        fetch(base, path)
        meta = json.loads(path.read_bytes())["data"]
        info = {
            k: meta[k]
            for k in ("id", "name", "artists", "album", "duration", "playable")
        }
        print(info, flush=True)
        if args.info:
            return
        if (
            not meta["playable"]
            or meta["id"] != args.song_id
            or meta["name"] != args.title
        ):
            parser.error("歌曲不可播放或版本不符，请核对 ID 和歌名")
        fetch(base + "/audio", path)
        probe = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "a:0",
                    "-show_entries",
                    "stream=codec_name,sample_rate,channels:format=duration,bit_rate",
                    "-of",
                    "json",
                    path,
                ]
            )
        )
        stream = probe["streams"][0]
        if abs(float(probe["format"]["duration"]) - meta["duration"] / 1000) > 2:
            parser.error("录音时长与曲目信息不符，请核对是否为试听片段")
        ext = {"flac": "flac", "mp3": "mp3", "aac": "m4a", "alac": "m4a"}.get(
            stream["codec_name"]
        )
        if not ext:
            parser.error("未识别的音频格式")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                path,
                "-map",
                "0:a:0",
                "-f",
                "null",
                "-",
            ],
            check=True,
        )
        dest = folder / f"{args.song_id}.{ext}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if dest.exists():
            if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
                parser.error("本地已有不同录音，未覆盖")
        else:
            dest.hardlink_to(path)
        print(dest, stream, probe["format"], digest)


if __name__ == "__main__":
    main()
