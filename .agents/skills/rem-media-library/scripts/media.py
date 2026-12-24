"""REM 平台资料核对和本地素材入库。"""
import argparse
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

SKILL = Path(__file__).resolve().parents[1]
WORKS = SKILL.parents[2] / "works"
ENV = SKILL.parents[2] / ".env"
PLATFORMS = {
    "bili": ("BILIBILI_COOKIE", "SESSDATA", "/x/web-interface/nav"),
    "ncm": ("NCM_COOKIE", "MUSIC_U", "/login/status"),
}


class MediaError(Exception):
    pass


def credential(key, cookie):
    try:
        fd = os.open(ENV, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return ""
    with os.fdopen(fd, encoding="utf-8") as source:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_size > 131072):
            raise MediaError("请检查 .env 是否为本人专用的普通文件，建议权限 600")
        for line in source:
            name, _, value = line.strip().partition("=")
            if name.strip() != key:
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            if not value:
                return ""
            for part in value.split(";"):
                label, _, token = part.strip().partition("=")
                if label == cookie and re.fullmatch(r'[!-~]+', token) and '"' not in token:
                    return token
            raise MediaError(f"请核对 {key} 中的 {cookie} 字段")
    return ""


def request(platform, path, token=""):
    _, cookie, _ = PLATFORMS[platform]
    headers = {"User-Agent": "REM/1.0"}
    if token:
        headers["Cookie"] = f"{cookie}={token}"
    if platform == "ncm":
        conn = http.client.HTTPConnection("127.0.0.1", 3000, timeout=10)
    else:
        headers["Referer"] = "https://www.bilibili.com/"
        conn = http.client.HTTPSConnection("api.bilibili.com", timeout=10)
    try:
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        if response.status != 200:
            raise MediaError("平台未返回成功响应，已停止查询")
        return json.loads(response.read(2_000_000))
    finally:
        conn.close()


def status(platform, online=False):
    key, cookie, path = PLATFORMS[platform]
    token = credential(key, cookie)
    result = {"platform": platform, "configured": bool(token), "logged_in": None}
    if online and token:
        payload = request(platform, path, token)
        if platform == "bili" and payload.get("code") in (0, -101):
            logged = payload["data"]["isLogin"]
            if isinstance(logged, bool):
                result["logged_in"] = logged
        elif platform == "ncm":
            data = payload["data"]
            if data.get("code") == 200 and "account" in data:
                result["logged_in"] = bool((data["account"] or {}).get("id"))
        if result["logged_in"] is None:
            raise MediaError("无法确认登录状态")
    return result


def metadata(platform, identifier):
    result = {"platform": platform, "id": identifier}
    if platform == "bili":
        if not re.fullmatch("BV[A-Za-z0-9]{10}", identifier):
            raise MediaError("请提供完整 BV 号")
        data = request(platform, "/x/web-interface/view?bvid=" + identifier)["data"]
        result.update(title=data["title"], creator=data["owner"]["name"],
                      duration_s=data["duration"])
    else:
        if not re.fullmatch("[1-9][0-9]{0,17}", identifier):
            raise MediaError("请提供网易云歌曲数字 ID")
        song = request(platform, "/song/detail?ids=" + identifier)["songs"][0]
        result.update(title=song["name"], album=song["al"]["name"],
                      artists=[a["name"] for a in song["ar"]],
                      duration_s=song["dt"] / 1000)
    return result


def probe(source):
    source = Path(source).resolve(strict=True)
    if not source.is_file():
        raise MediaError("请提供本地音视频文件")
    fields = ("format=duration,bit_rate:stream=codec_type,codec_name,sample_rate,"
              "channels,bit_rate,bits_per_raw_sample,bits_per_sample,width,height")
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-format_whitelist", "wav,flac,mp3,ogg,aac,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,aiff",
        "-show_entries", fields, "-of", "json", str(source)
    ], env={"PATH": os.environ.get("PATH", os.defpath)}, stderr=subprocess.DEVNULL, timeout=30)
    data = json.loads(raw)
    streams = [s for s in data["streams"] if s["codec_type"] in ("audio", "video")]
    if not streams:
        raise MediaError("未发现音视频轨道")
    for stream in streams:
        if stream["codec_type"] == "audio":
            codec = stream["codec_name"]
            stream["lossless_codec"] = (codec in ("alac", "flac") or
                                        codec.startswith(("pcm_s", "pcm_u", "pcm_f")))
    return {"format": data["format"], "streams": streams}


def import_media(source, work):
    if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]*", work):
        raise MediaError("作品目录名无效")
    folder = WORKS / work / "music" / "local"
    if not (WORKS / work).is_dir() or folder.resolve() != folder:
        raise MediaError("请指定现有作品，目标目录不能使用符号链接")
    source = Path(source).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in {
        ".wav", ".flac", ".mp3", ".ogg", ".opus", ".aac", ".m4a", ".aiff",
        ".mp4", ".mov", ".mkv", ".webm", ".m4v"
    }:
        raise MediaError("请选择支持的本地音视频文件")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / source.name
    with tempfile.NamedTemporaryFile(dir=folder) as tmp:
        shutil.copyfile(source, tmp.name)
        data = probe(tmp.name)
        try:
            os.link(tmp.name, target)
        except FileExistsError:
            raise MediaError("目标文件已存在，已保留原文件") from None
    return dict(data, path=str(target))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise MediaError("参数无效，请使用 --help 查看用法")


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("metadata", "status", "probe", "import"):
        sub = commands.add_parser(name, allow_abbrev=False)
        if name in ("metadata", "status"):
            sub.add_argument("platform", choices=PLATFORMS)
            if name == "metadata":
                sub.add_argument("identifier")
            else:
                sub.add_argument("--online", action="store_true", help="向对应平台验证登录")
        else:
            sub.add_argument("source")
            if name == "import":
                sub.add_argument("--work", required=True)
    try:
        args = vars(parser.parse_args())
        action = {"metadata": metadata, "status": status, "probe": probe,
                  "import": import_media}[args.pop("command")]
        print(json.dumps(action(**args), ensure_ascii=False))
        return 0
    except Exception as exc:
        message = str(exc) if isinstance(exc, MediaError) else "操作失败，请检查平台响应、本地文件权限或 ffprobe"
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
