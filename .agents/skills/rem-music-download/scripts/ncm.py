"""对接 Catamint/ncm-api-enhanced 的 REM 音乐检索、元数据、封面、歌词与多音质下载工具。"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

SKILL_DIR = Path(__file__).resolve().parents[1]
ROOT = SKILL_DIR.parents[2]
WORKS = ROOT / "works"
ENV_PATH = ROOT / ".env"
DEFAULT_API_URL = "http://127.0.0.1:3000"

QUALITY_LEVELS = (
    "standard",
    "higher",
    "exhigh",
    "lossless",
    "hires",
    "jyeffect",
    "sky",
    "dolby",
    "jymaster",
)

SEARCH_TYPES = {
    "song": 1,
    "album": 10,
    "artist": 100,
    "playlist": 1000,
    "mv": 1004,
    "lyric": 1006,
}

TIER_FIELD_NAMES = (
    ("jymaster", "jm", "超清母带"),
    ("dolby", "db", "杜比全景声"),
    ("sky", "sk", "沉浸环绕声"),
    ("jyeffect", "je", "高清环绕声"),
    ("hires", "hr", "Hi-Res 无损"),
    ("lossless", "sq", "SQ 无损"),
    ("exhigh", "h", "极高 (320k)"),
    ("higher", "m", "较高 (192k)"),
    ("standard", "l", "标准 (128k)"),
)

FEE_LABELS = {
    0: "free",
    1: "vip",
    4: "paid_album",
    8: "free_low_bitrate",
}

CODEC_EXT_MAP = {
    "flac": "flac",
    "mp3": "mp3",
    "aac": "m4a",
    "alac": "m4a",
    "vorbis": "ogg",
    "opus": "opus",
    "pcm_s16le": "wav",
    "pcm_s24le": "wav",
    "pcm_s32le": "wav",
    "pcm_f32le": "wav",
}


class NcmError(Exception):
    """可安全展示给用户的受控异常。"""


def parse_env_file(env_path: Path) -> tuple[dict[str, str], dict[str, object]]:
    """安全读取根目录 .env，不执行 shell，不打印凭据内容。"""
    meta: dict[str, object] = {"exists": False, "mode_octal": None, "mode_secure": None}
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(env_path, flags)
    except FileNotFoundError:
        return {}, meta
    except OSError as exc:
        raise NcmError("无法安全读取 .env，请确认其为普通文件而非符号链接") from exc

    with os.fdopen(fd, encoding="utf-8") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise NcmError(".env 必须是普通文件")
        if hasattr(os, "getuid") and info.st_uid != os.getuid():
            raise NcmError(".env 文件所有者与当前用户不一致")
        if info.st_size > 262_144:
            raise NcmError(".env 文件体积异常，已拒绝读取")
        mode = stat.S_IMODE(info.st_mode)
        meta.update(
            exists=True,
            mode_octal=f"{mode:04o}",
            mode_secure=(mode & 0o077) == 0,
        )
        values: dict[str, str] = {}
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            if "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1].strip()
            if key:
                values[key] = val
        return values, meta


def normalize_cookie(raw_cookie: str) -> tuple[str, list[str]]:
    """校验并规范化 NCM_COOKIE 为 '; ' 分隔，兼容 ncm-api-enhanced server.js 解析规则。"""
    text = raw_cookie.strip()
    if not text:
        return "", []
    if text.lower().startswith("cookie:"):
        text = text[7:].strip()
    if any(ch in text for ch in ("\r", "\n", "\x00")):
        raise NcmError("NCM_COOKIE 含有非法控制字符，请检查 .env 单行格式")

    pairs: list[tuple[str, str]] = []
    keys: list[str] = []
    # 既支持完整 'MUSIC_U=xxx; __csrf=yyy'，也兼容单独填写 MUSIC_U token 值的情况
    if "=" not in text:
        if not re.fullmatch(r"[A-Za-z0-9._~+/=-]+", text):
            raise NcmError("NCM_COOKIE 格式无效，请填写 MUSIC_U=... 或完整 Cookie 字符串")
        return f"MUSIC_U={text}", ["MUSIC_U"]

    for segment in text.split(";"):
        part = segment.strip()
        if not part:
            continue
        if "=" not in part:
            raise NcmError("NCM_COOKIE 中存在缺少 '=' 的片段，请检查 .env")
        name, _, value = part.partition("=")
        name = name.strip()
        value = value.strip()
        if not name or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise NcmError("NCM_COOKIE 含有无效字段名，请检查 .env")
        if not value:
            continue
        if any(ord(c) < 0x21 or ord(c) > 0x7E or c in ('"', ";", "\\") for c in value):
            raise NcmError(f"NCM_COOKIE 字段 {name} 含有非法字符，请检查 .env")
        pairs.append((name, value))
        if name not in keys:
            keys.append(name)

    if not pairs:
        return "", []
    return "; ".join(f"{k}={v}" for k, v in pairs), keys


def load_runtime_config(
    env_path: Path | None = None,
    api_url_override: str | None = None,
) -> dict[str, object]:
    target_env = env_path or ENV_PATH
    env_values, env_meta = parse_env_file(target_env)
    raw_cookie = env_values.get("NCM_COOKIE", "")
    cookie_header, cookie_keys = normalize_cookie(raw_cookie)

    api_url = (
        api_url_override
        or env_values.get("NCM_API_URL")
        or os.environ.get("NCM_API_URL")
        or DEFAULT_API_URL
    ).strip().rstrip("/")
    parsed = urllib.parse.urlsplit(api_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise NcmError("NCM_API_URL 必须是有效的 http:// 或 https:// 地址")

    return {
        "api_url": api_url,
        "cookie": cookie_header,
        "cookie_keys": cookie_keys,
        "env_meta": env_meta,
    }


def parse_ncm_id(raw: str, label: str = "ID") -> str:
    """支持纯数字 ID 或网易云歌曲/专辑 URL（含 #/song?id=...）。"""
    value = str(raw).strip()
    if re.fullmatch(r"[1-9][0-9]{0,17}", value):
        return value
    if "music.163.com" in value:
        parsed = urllib.parse.urlsplit(value)
        for query_text in (
            parsed.query,
            urllib.parse.urlsplit(parsed.fragment).query if "?" in parsed.fragment else "",
        ):
            params = urllib.parse.parse_qs(query_text)
            if "id" in params and params["id"]:
                candidate = params["id"][0].strip()
                if re.fullmatch(r"[1-9][0-9]{0,17}", candidate):
                    return candidate
        match = re.search(r"/(?:song|album)/([1-9][0-9]{0,17})", value)
        if match:
            return match.group(1)
    raise NcmError(f"请提供有效的网易云数字 {label} 或 music.163.com 链接")


class _SafeMediaRedirectHandler(urllib.request.HTTPRedirectHandler):
    """下载外部音频/封面重定向时仅允许 http/https，拒绝跳转至内网/本机地址并剥离凭据。"""

    def __init__(self, allow_loopback: bool = False):
        super().__init__()
        self.allow_loopback = allow_loopback

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_media_url(newurl, allow_loopback=self.allow_loopback)
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            redirected.headers.pop("Cookie", None)
            redirected.unredirected_hdrs.pop("Cookie", None)
        return redirected


def validate_media_url(url: str, allow_loopback: bool = False) -> str:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise NcmError("媒体直链协议无效")
    host = parsed.hostname
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        if host.lower() == "localhost" and not allow_loopback:
            raise NcmError("拒绝连接非预期本机媒体地址")
    else:
        if not allow_loopback and (
            addr.is_loopback or addr.is_private or addr.is_link_local
        ):
            raise NcmError("拒绝连接内网或回环媒体地址")
    return url


class NcmClient:
    """封装对 Catamint/ncm-api-enhanced 的 HTTP 调用。"""

    def __init__(
        self,
        api_url: str = DEFAULT_API_URL,
        cookie: str = "",
        timeout: float = 15.0,
        allow_loopback_media: bool = False,
    ):
        self.api_url = api_url.rstrip("/")
        self.cookie = cookie
        self.timeout = timeout
        self.allow_loopback_media = allow_loopback_media

    def get_json(
        self,
        route: str,
        params: dict[str, object] | None = None,
        with_cookie: bool = True,
        bypass_cache: bool = False,
    ) -> dict:
        query_dict: dict[str, str] = {}
        for k, v in (params or {}).items():
            if v is None:
                continue
            if isinstance(v, bool):
                query_dict[k] = "true" if v else "false"
            else:
                query_dict[k] = str(v)
        if bypass_cache or (with_cookie and self.cookie):
            query_dict.setdefault("timestamp", str(int(time.time() * 1000)))

        url = f"{self.api_url}/{route.lstrip('/')}"
        if query_dict:
            url = f"{url}?{urllib.parse.urlencode(query_dict)}"

        headers = {
            "Accept": "application/json",
            "User-Agent": "REM-MusicDownload/1.0",
        }
        if with_cookie and self.cookie:
            headers["Cookie"] = self.cookie

        req = urllib.request.Request(url, headers=headers, method="GET")
        opener = urllib.request.build_opener()
        try:
            with opener.open(req, timeout=self.timeout) as resp:
                if resp.status != 200:
                    raise NcmError(f"ncm-api 服务返回异常状态码 {resp.status}")
                body = resp.read(10_000_000)
        except urllib.error.HTTPError as exc:
            code = exc.code
            try:
                err_payload = json.loads(exc.read(65536).decode("utf-8", "replace"))
                msg = err_payload.get("msg") or err_payload.get("message") or ""
            except Exception:
                msg = ""
            finally:
                exc.close()
            detail = f"（{msg}）" if msg else ""
            raise NcmError(f"ncm-api 接口 {route} 返回 HTTP {code}{detail}") from None
        except urllib.error.URLError:
            raise NcmError(
                f"无法连接 ncm-api-enhanced 服务（{self.api_url}），请确认本机服务已启动"
            ) from None

        try:
            data = json.loads(body.decode("utf-8"))
        except Exception:
            raise NcmError(f"ncm-api 接口 {route} 返回了非 JSON 数据") from None

        code = data.get("code")
        if code is not None and code != 200:
            # /login/status 的顶层可能只有 data.code
            inner_code = (data.get("data") or {}).get("code") if isinstance(data.get("data"), dict) else None
            if inner_code != 200:
                msg = data.get("msg") or data.get("message") or f"code={code}"
                raise NcmError(f"网易云接口返回错误：{msg}")
        return data

    def download_media(self, url: str, dest: Path, max_bytes: int = 500_000_000) -> int:
        """从 CDN 下载音频或封面流，绝不附带 NCM_COOKIE。"""
        validate_media_url(url, allow_loopback=self.allow_loopback_media)
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Referer": "https://music.163.com/",
            },
            method="GET",
        )
        opener = urllib.request.build_opener(
            _SafeMediaRedirectHandler(allow_loopback=self.allow_loopback_media)
        )
        total = 0
        try:
            with opener.open(req, timeout=max(self.timeout, 60.0)) as resp:
                if resp.status != 200:
                    raise NcmError(f"媒体资源下载失败（HTTP {resp.status}）")
                with dest.open("wb") as out_file:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > max_bytes:
                            raise NcmError("下载体积超出上限，已中止")
                        out_file.write(chunk)
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise NcmError(f"媒体资源下载失败（HTTP {code}）") from None
        except urllib.error.URLError:
            raise NcmError("媒体资源下载连接失败，请检查网络连通性") from None

        if total == 0:
            raise NcmError("下载到的媒体文件为空")
        return total


def resolve_output_dir(
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
) -> Path:
    chosen = sum(bool(x) for x in (work, workspace, out_dir))
    if chosen > 1:
        raise NcmError("--work、--workspace 与 --out-dir 请只指定其中一个")
    if work:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", work):
            raise NcmError("作品目录名格式无效")
        work_root = WORKS / work
        if not work_root.is_dir() or work_root.is_symlink():
            raise NcmError(f"未找到作品目录 works/{work}")
        folder = work_root / "music" / "local"
        if folder.exists() and folder.is_symlink():
            raise NcmError("目标 music/local 目录不能为符号链接")
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    if workspace:
        ws_path = Path(workspace)
        if not ws_path.is_absolute():
            ws_path = ROOT / ws_path
        ws_resolved = ws_path.resolve()
        works_resolved = WORKS.resolve()
        if ws_resolved.parent != works_resolved or not ws_resolved.is_dir():
            raise NcmError("--workspace 必须指向已存在的 works/<作品目录>")
        folder = ws_resolved / "music" / "local"
        if folder.exists() and folder.is_symlink():
            raise NcmError("目标 music/local 目录不能为符号链接")
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    if out_dir:
        folder = Path(out_dir).expanduser().resolve()
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    raise NcmError("请通过 --work <作品名>、--workspace <作品路径>、--out-dir <目录> 或 -o <文件> 指定保存位置")


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", name).strip().strip(".")
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        raise NcmError("生成的文件名为空，请调整 --name 模板")
    return cleaned[:180]


def format_basename(template: str, meta: dict[str, object], actual_level: str = "") -> str:
    artists = " & ".join(meta.get("artists") or []) or "Unknown"
    mapping = {
        "id": str(meta["id"]),
        "title": str(meta.get("title") or meta["id"]),
        "artists": artists,
        "album": str((meta.get("album") or {}).get("name") or ""),
        "level": actual_level or "",
    }
    try:
        rendered = template.format(**mapping)
    except KeyError as exc:
        raise NcmError(
            f"--name 模板包含未知占位符 {exc}（支持 {{id}}, {{title}}, {{artists}}, {{album}}, {{level}}）"
        ) from None
    return sanitize_filename(rendered)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def commit_file(temp_file: Path, dest: Path, overwrite: bool = False) -> tuple[str, bool]:
    """校验指纹并原子落盘；相同内容直接复用，不同内容默认拒绝覆盖。"""
    new_hash = sha256_file(temp_file)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if dest.is_symlink() or not dest.is_file():
            raise NcmError(f"目标路径不是普通文件：{dest}")
        old_hash = sha256_file(dest)
        if old_hash == new_hash:
            return new_hash, True
        if not overwrite:
            raise NcmError(f"目标文件已存在且内容不同（未覆盖）：{dest}")
    shutil.copyfile(temp_file, dest.with_suffix(dest.suffix + ".part"))
    dest.with_suffix(dest.suffix + ".part").replace(dest)
    return new_hash, False


def detect_image_info(path: Path) -> dict[str, object]:
    head = path.read_bytes()[:64]
    if head.startswith(b"\xff\xd8\xff"):
        ext, mime = "jpg", "image/jpeg"
    elif head.startswith(b"\x89PNG\r\n\x1a\n") and len(head) >= 24:
        ext, mime = "png", "image/png"
        width = int.from_bytes(head[16:20], "big")
        height = int.from_bytes(head[20:24], "big")
        return {"ext": ext, "mime": mime, "width": width, "height": height}
    elif head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        ext, mime = "webp", "image/webp"
    elif head.startswith((b"GIF87a", b"GIF89a")) and len(head) >= 10:
        ext, mime = "gif", "image/gif"
        width = int.from_bytes(head[6:8], "little")
        height = int.from_bytes(head[8:10], "little")
        return {"ext": ext, "mime": mime, "width": width, "height": height}
    else:
        raise NcmError("下载到的封面不是受支持的图片格式（JPG/PNG/WebP/GIF）")

    width = height = None
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            raw = subprocess.check_output(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=width,height",
                    "-of",
                    "json",
                    str(path),
                ],
                stderr=subprocess.DEVNULL,
                timeout=10,
            )
            stream = (json.loads(raw).get("streams") or [{}])[0]
            width = stream.get("width")
            height = stream.get("height")
        except Exception:
            pass
    return {"ext": ext, "mime": mime, "width": width, "height": height}


def probe_audio_file(path: Path, verify_decode: bool = False) -> dict[str, object]:
    target = Path(path).resolve(strict=True)
    if not target.is_file():
        raise NcmError("请提供存在的本地音频文件")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise NcmError("未找到 ffprobe，请先安装 FFmpeg")

    fields = (
        "format=format_name,duration,bit_rate,size:"
        "stream=codec_type,codec_name,sample_rate,channels,bit_rate,bits_per_raw_sample,bits_per_sample"
    )
    try:
        raw = subprocess.check_output(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                fields,
                "-of",
                "json",
                str(target),
            ],
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except subprocess.CalledProcessError:
        raise NcmError("ffprobe 无法解析该音频文件，文件可能已损坏") from None

    payload = json.loads(raw.decode("utf-8"))
    audio_streams = [
        s for s in (payload.get("streams") or []) if s.get("codec_type") == "audio"
    ]
    if not audio_streams:
        raise NcmError("文件中未检测到音轨")
    stream = audio_streams[0]
    fmt = payload.get("format") or {}

    codec = str(stream.get("codec_name") or "").lower()
    sample_rate = int(stream["sample_rate"]) if stream.get("sample_rate") else None
    channels = int(stream["channels"]) if stream.get("channels") else None
    bit_depth = None
    for key in ("bits_per_raw_sample", "bits_per_sample"):
        val = stream.get(key)
        if val and str(val).isdigit() and int(val) > 0:
            bit_depth = int(val)
            break

    bit_rate = None
    for src in (stream.get("bit_rate"), fmt.get("bit_rate")):
        if src and str(src).isdigit() and int(src) > 0:
            bit_rate = int(src)
            break

    duration_s = float(fmt["duration"]) if fmt.get("duration") else None
    lossless_codec = codec in ("flac", "alac", "ape", "wavpack", "tak") or codec.startswith(
        ("pcm_s", "pcm_u", "pcm_f")
    )
    bili_hires_ready = bool(
        lossless_codec
        and sample_rate is not None
        and sample_rate >= 48000
        and bit_depth is not None
        and bit_depth >= 24
    )

    if verify_decode:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise NcmError("未找到 ffmpeg，无法完成音频解码完整性校验")
        try:
            subprocess.run(
                [
                    ffmpeg,
                    "-v",
                    "error",
                    "-xerror",
                    "-i",
                    str(target),
                    "-map",
                    "0:a:0",
                    "-f",
                    "null",
                    "-",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=120,
            )
        except subprocess.CalledProcessError:
            raise NcmError("音频完整解码校验失败，下载流可能截断或损坏") from None

    return {
        "codec": codec,
        "ext": CODEC_EXT_MAP.get(codec),
        "sample_rate": sample_rate,
        "bit_depth": bit_depth,
        "channels": channels,
        "bit_rate": bit_rate,
        "duration_s": round(duration_s, 3) if duration_s is not None else None,
        "lossless_codec": lossless_codec,
        "bili_hires_ready": bili_hires_ready,
    }


def summarize_song_item(song: dict, privilege: dict | None = None) -> dict[str, object]:
    priv = privilege or song.get("privilege") or {}
    album = song.get("al") or song.get("album") or {}
    artists = song.get("ar") or song.get("artists") or []
    dt_ms = int(song.get("dt") or song.get("duration") or 0)
    fee = song.get("fee")
    publish_ms = song.get("publishTime")
    publish_date = None
    if isinstance(publish_ms, (int, float)) and publish_ms > 0:
        try:
            publish_date = time.strftime("%Y-%m-%d", time.gmtime(publish_ms / 1000))
        except Exception:
            publish_date = None

    return {
        "id": str(song.get("id")),
        "title": song.get("name") or "",
        "aliases": list(song.get("alia") or song.get("alias") or []),
        "translations": list(song.get("tns") or []),
        "artists": [a.get("name", "") for a in artists if a.get("name")],
        "artist_ids": [str(a.get("id")) for a in artists if a.get("id")],
        "album": {
            "id": str(album.get("id")) if album.get("id") else None,
            "name": album.get("name") or "",
            "cover_url": album.get("picUrl") or None,
        },
        "track_no": song.get("no"),
        "disc": song.get("cd"),
        "duration_ms": dt_ms,
        "duration_s": round(dt_ms / 1000, 3) if dt_ms else 0.0,
        "fee": fee,
        "access": FEE_LABELS.get(fee, "unknown"),
        "mv_id": str(song["mv"]) if song.get("mv") else None,
        "publish_date": publish_date,
        "max_br_level": priv.get("maxBrLevel") or None,
        "play_max_br_level": priv.get("playMaxBrLevel") or None,
        "download_max_br_level": priv.get("downloadMaxBrLevel") or None,
        "has_hires": bool(song.get("hr") or priv.get("maxBrLevel") in ("hires", "jymaster")),
        "has_lossless": bool(
            song.get("sq")
            or song.get("hr")
            or priv.get("maxBrLevel") in ("lossless", "hires", "jymaster")
        ),
    }


def extract_quality_tiers(song: dict, music_detail: dict | None = None) -> list[dict[str, object]]:
    source = music_detail or {}
    tiers: list[dict[str, object]] = []
    for level, field, label in TIER_FIELD_NAMES:
        spec = source.get(field) or song.get(field)
        if not isinstance(spec, dict) or not (spec.get("size") or spec.get("br")):
            continue
        tiers.append(
            {
                "level": level,
                "label": label,
                "bit_rate": spec.get("br"),
                "sample_rate": spec.get("sr"),
                "size_bytes": spec.get("size"),
            }
        )
    return tiers


def extract_wiki_fields(wiki_payload: dict) -> dict[str, object]:
    blocks = ((wiki_payload.get("data") or {}).get("blocks")) or []
    summary: dict[str, object] = {}
    for block in blocks:
        creatives = block.get("creatives") or []
        for creative in creatives:
            ctype = creative.get("creativeType")
            ui = creative.get("uiElement") or {}
            main_title = ((ui.get("mainTitle") or {}).get("title") or "").strip()
            texts: list[str] = []
            for sub in ui.get("subTitles") or []:
                if sub.get("title"):
                    texts.append(str(sub["title"]).strip())
            for res in creative.get("resources") or []:
                rui = res.get("uiElement") or {}
                t = ((rui.get("mainTitle") or {}).get("title") or "").strip()
                if t:
                    texts.append(t)
            if main_title and texts:
                summary[main_title] = texts if len(texts) > 1 else texts[0]
            elif ctype == "bpm" and texts:
                summary["BPM"] = texts[0]
    return summary


def cmd_status(client: NcmClient, config: dict[str, object], offline: bool = False) -> dict:
    cookie_keys: list[str] = list(config["cookie_keys"])  # type: ignore[arg-type]
    result: dict[str, object] = {
        "api_url": config["api_url"],
        "env": config["env_meta"],
        "configured": bool(config["cookie"]),
        "has_music_u": "MUSIC_U" in cookie_keys,
        "cookie_keys": cookie_keys,
        "service_reachable": None,
        "logged_in": None,
        "account": None,
    }
    if offline:
        return result

    payload = client.get_json("/login/status", with_cookie=True, bypass_cache=True)
    result["service_reachable"] = True
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    account = data.get("account") if isinstance(data, dict) else None
    profile = data.get("profile") if isinstance(data, dict) else None

    is_anonymous = bool(isinstance(account, dict) and account.get("anonimousUser"))
    logged_in = bool(
        isinstance(account, dict)
        and account.get("id")
        and not is_anonymous
        and isinstance(profile, dict)
    )
    result["logged_in"] = logged_in
    if logged_in and isinstance(account, dict) and isinstance(profile, dict):
        result["account"] = {
            "uid": str(account.get("id")),
            "nickname": profile.get("nickname"),
            "vip_type": account.get("vipType") or profile.get("vipType") or 0,
        }
    return result


def cmd_search(
    client: NcmClient,
    keywords: str,
    search_type: str = "song",
    limit: int = 15,
    offset: int = 0,
) -> dict:
    if not keywords.strip():
        raise NcmError("搜索关键词不能为空")
    if limit < 1 or limit > 100:
        raise NcmError("--limit 范围应为 1–100")
    type_code = SEARCH_TYPES[search_type]
    payload = client.get_json(
        "/cloudsearch",
        {"keywords": keywords.strip(), "type": type_code, "limit": limit, "offset": offset},
    )
    res = payload.get("result") or {}
    items: list[dict[str, object]] = []
    if search_type == "song":
        total = res.get("songCount", 0)
        for song in res.get("songs") or []:
            items.append(summarize_song_item(song))
    elif search_type == "album":
        total = res.get("albumCount", 0)
        for alb in res.get("albums") or []:
            artists = alb.get("artists") or ([alb["artist"]] if alb.get("artist") else [])
            items.append(
                {
                    "id": str(alb.get("id")),
                    "name": alb.get("name") or "",
                    "artists": [a.get("name", "") for a in artists if a.get("name")],
                    "size": alb.get("size"),
                    "cover_url": alb.get("picUrl"),
                }
            )
    elif search_type == "artist":
        total = res.get("artistCount", 0)
        for art in res.get("artists") or []:
            items.append(
                {
                    "id": str(art.get("id")),
                    "name": art.get("name") or "",
                    "aliases": list(art.get("alias") or []),
                    "album_size": art.get("albumSize"),
                    "music_size": art.get("musicSize"),
                }
            )
    elif search_type == "playlist":
        total = res.get("playlistCount", 0)
        for pl in res.get("playlists") or []:
            items.append(
                {
                    "id": str(pl.get("id")),
                    "name": pl.get("name") or "",
                    "track_count": pl.get("trackCount"),
                    "creator": (pl.get("creator") or {}).get("nickname"),
                    "play_count": pl.get("playCount"),
                }
            )
    else:
        total = res.get("songCount") or res.get("mvCount") or 0
        raw_list = res.get("songs") or res.get("mvs") or []
        for entry in raw_list:
            if search_type == "lyric":
                item = summarize_song_item(entry)
                item["lyrics_snippet"] = (entry.get("lyrics") or {}).get("txt")
                items.append(item)
            else:
                items.append(
                    {
                        "id": str(entry.get("id")),
                        "name": entry.get("name") or "",
                        "artist": entry.get("artistName"),
                        "duration_s": round(int(entry.get("duration") or 0) / 1000, 3),
                    }
                )
    return {
        "keywords": keywords.strip(),
        "type": search_type,
        "total": total,
        "offset": offset,
        "limit": limit,
        "items": items,
    }


def fetch_songs_detail(client: NcmClient, song_ids: list[str]) -> list[tuple[dict, dict]]:
    payload = client.get_json("/song/detail", {"ids": ",".join(song_ids)})
    songs = payload.get("songs") or []
    priv_map = {str(p.get("id")): p for p in (payload.get("privileges") or [])}
    by_id = {str(s.get("id")): (s, priv_map.get(str(s.get("id")), {})) for s in songs}
    missing = [sid for sid in song_ids if sid not in by_id]
    if missing:
        raise NcmError(f"未找到歌曲 ID：{', '.join(missing)}")
    return [by_id[sid] for sid in song_ids]


def cmd_metadata(
    client: NcmClient,
    identifiers: list[str],
    include_qualities: bool = True,
    include_chorus: bool = False,
    include_wiki: bool = False,
    include_dynamic_cover: bool = False,
    include_check: bool = False,
) -> dict:
    song_ids = [parse_ncm_id(raw, "歌曲 ID") for raw in identifiers]
    pairs = fetch_songs_detail(client, song_ids)
    results: list[dict[str, object]] = []
    for song, priv in pairs:
        sid = str(song["id"])
        item = summarize_song_item(song, priv)
        music_detail = None
        if include_qualities:
            try:
                md_resp = client.get_json("/song/music/detail", {"id": sid})
                if isinstance(md_resp.get("data"), dict):
                    music_detail = md_resp["data"]
            except NcmError:
                music_detail = None
        item["qualities"] = extract_quality_tiers(song, music_detail)

        if include_chorus:
            ch_resp = client.get_json("/song/chorus", {"id": sid})
            chorus_list = ch_resp.get("chorus") or []
            item["chorus"] = [
                {
                    "start_s": round(c["startTime"] / 1000, 3),
                    "end_s": round(c["endTime"] / 1000, 3),
                }
                for c in chorus_list
                if "startTime" in c and "endTime" in c
            ]
        if include_wiki:
            wiki_resp = client.get_json("/song/wiki/summary", {"id": sid})
            item["wiki"] = extract_wiki_fields(wiki_resp)
        if include_dynamic_cover:
            dc_resp = client.get_json("/song/dynamic/cover", {"id": sid})
            dc_data = dc_resp.get("data") or {}
            item["dynamic_cover_url"] = dc_data.get("videoPlayUrl") or None
        if include_check:
            chk_resp = client.get_json("/check/music", {"id": sid})
            item["playable_check"] = {
                "success": bool(chk_resp.get("success")),
                "message": chk_resp.get("message"),
            }
        results.append(item)

    return results[0] if len(results) == 1 else {"songs": results}


def cmd_album(client: NcmClient, identifier: str) -> dict:
    album_id = parse_ncm_id(identifier, "专辑 ID")
    payload = client.get_json("/album", {"id": album_id})
    alb = payload.get("album") or {}
    if not alb:
        raise NcmError(f"未找到专辑 ID：{album_id}")
    artists = alb.get("artists") or ([alb["artist"]] if alb.get("artist") else [])
    publish_ms = alb.get("publishTime")
    publish_date = (
        time.strftime("%Y-%m-%d", time.gmtime(publish_ms / 1000))
        if isinstance(publish_ms, (int, float)) and publish_ms > 0
        else None
    )
    tracks = [summarize_song_item(s) for s in (payload.get("songs") or [])]
    return {
        "id": str(alb.get("id") or album_id),
        "name": alb.get("name") or "",
        "aliases": list(alb.get("alias") or []),
        "artists": [a.get("name", "") for a in artists if a.get("name")],
        "company": alb.get("company") or None,
        "sub_type": alb.get("subType") or None,
        "publish_date": publish_date,
        "cover_url": alb.get("picUrl") or None,
        "description": alb.get("description") or "",
        "track_count": len(tracks),
        "tracks": tracks,
    }


def build_cover_url(raw_url: str, size: str = "raw") -> str:
    base_url = raw_url.split("?", 1)[0]
    if not size or size == "raw":
        return base_url
    if re.fullmatch(r"[1-9][0-9]{1,3}", size):
        return f"{base_url}?param={size}y{size}"
    match = re.fullmatch(r"([1-9][0-9]{1,3})x([1-9][0-9]{1,3})", size.lower())
    if match:
        return f"{base_url}?param={match.group(1)}y{match.group(2)}"
    raise NcmError("--size 请传 raw、正方形像素（如 1080）或 宽x高（如 1080x1080）")


def save_cover_for_url(
    client: NcmClient,
    cover_url: str,
    folder: Path,
    base_name: str,
    size: str = "raw",
    output_file: Path | None = None,
    overwrite: bool = False,
    suffix_label: str = ".cover",
) -> dict[str, object]:
    target_url = build_cover_url(cover_url, size=size)
    with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
        tmp_path = Path(tmp_dir) / "cover.bin"
        byte_size = client.download_media(target_url, tmp_path, max_bytes=50_000_000)
        img_info = detect_image_info(tmp_path)
        ext = str(img_info["ext"])
        dest = (
            output_file.expanduser().resolve()
            if output_file
            else folder / f"{base_name}{suffix_label}.{ext}"
        )
        digest, reused = commit_file(tmp_path, dest, overwrite=overwrite)
    return {
        "path": str(dest),
        "format": ext,
        "width": img_info["width"],
        "height": img_info["height"],
        "size_bytes": byte_size,
        "sha256": digest,
        "reused_existing": reused,
        "requested_size": size,
    }


def cmd_cover(
    client: NcmClient,
    identifier: str,
    target_type: str = "song",
    size: str = "raw",
    dynamic: bool = False,
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
    output: str | None = None,
    name_template: str | None = None,
    overwrite: bool = False,
) -> dict:
    item_id = parse_ncm_id(identifier, "歌曲或专辑 ID")
    if target_type == "song":
        song, priv = fetch_songs_detail(client, [item_id])[0]
        meta = summarize_song_item(song, priv)
        cover_url = (meta["album"] or {}).get("cover_url")  # type: ignore[union-attr]
        title = meta["title"]
    else:
        alb = cmd_album(client, item_id)
        meta = {"id": alb["id"], "title": alb["name"], "artists": alb["artists"], "album": {"name": alb["name"]}}
        cover_url = alb["cover_url"]
        title = alb["name"]

    if not cover_url:
        raise NcmError("该条目未提供封面图链接")

    out_path = Path(output).expanduser().resolve() if output else None
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        folder = out_path.parent
    else:
        folder = resolve_output_dir(work=work, workspace=workspace, out_dir=out_dir)

    base_name = format_basename(name_template or "{id}", meta)
    cover_res = save_cover_for_url(
        client,
        str(cover_url),
        folder=folder,
        base_name=base_name,
        size=size,
        output_file=out_path,
        overwrite=overwrite,
        suffix_label=".cover",
    )
    result: dict[str, object] = {
        "target_type": target_type,
        "id": item_id,
        "title": title,
        "cover": cover_res,
    }

    if dynamic and target_type == "song":
        dc_resp = client.get_json("/song/dynamic/cover", {"id": item_id})
        video_url = (dc_resp.get("data") or {}).get("videoPlayUrl")
        if video_url:
            with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
                tmp_vid = Path(tmp_dir) / "dynamic.mp4"
                vsize = client.download_media(str(video_url), tmp_vid, max_bytes=80_000_000)
                vid_dest = folder / f"{base_name}.dynamic-cover.mp4"
                vhash, vreused = commit_file(tmp_vid, vid_dest, overwrite=overwrite)
            result["dynamic_cover"] = {
                "path": str(vid_dest),
                "size_bytes": vsize,
                "sha256": vhash,
                "reused_existing": vreused,
            }
        else:
            result["dynamic_cover"] = None
    return result


def fetch_and_save_lyrics(
    client: NcmClient,
    song_id: str,
    folder: Path | None = None,
    base_name: str | None = None,
    overwrite: bool = False,
) -> dict[str, object]:
    payload = client.get_json("/lyric/new", {"id": song_id})
    yrc = ((payload.get("yrc") or {}).get("lyric") or "").strip()
    lrc = ((payload.get("lrc") or {}).get("lyric") or "").strip()
    tlyric = ((payload.get("tlyric") or {}).get("lyric") or "").strip()
    ytlrc = ((payload.get("ytlrc") or {}).get("lyric") or "").strip()
    romalrc = ((payload.get("romalrc") or {}).get("lyric") or "").strip()

    saved_files: dict[str, str] = {}
    if folder and base_name:
        specs = [
            ("yrc", yrc, f"{base_name}.yrc"),
            ("lrc", lrc, f"{base_name}.lrc"),
            ("tlyric", tlyric, f"{base_name}.zh.lrc"),
            ("romalrc", romalrc, f"{base_name}.roma.lrc"),
        ]
        for key, text, filename in specs:
            if not text:
                continue
            with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
                tmp_path = Path(tmp_dir) / filename
                tmp_path.write_text(text + "\n", encoding="utf-8")
                dest = folder / filename
                commit_file(tmp_path, dest, overwrite=overwrite)
                saved_files[key] = str(dest)

    return {
        "id": song_id,
        "pure_music": bool(payload.get("pureMusic")),
        "has_yrc": bool(yrc),
        "has_lrc": bool(lrc),
        "has_translation": bool(tlyric or ytlrc),
        "has_romaji": bool(romalrc),
        "saved_files": saved_files,
        "lyrics": None
        if saved_files
        else {
            "yrc": yrc or None,
            "lrc": lrc or None,
            "tlyric": tlyric or None,
            "ytlrc": ytlrc or None,
            "romalrc": romalrc or None,
        },
    }


def cmd_lyric(
    client: NcmClient,
    identifier: str,
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
    name_template: str | None = None,
    overwrite: bool = False,
) -> dict:
    song_id = parse_ncm_id(identifier, "歌曲 ID")
    folder = None
    base_name = None
    if any((work, workspace, out_dir)):
        folder = resolve_output_dir(work=work, workspace=workspace, out_dir=out_dir)
        if name_template and name_template != "{id}":
            song, priv = fetch_songs_detail(client, [song_id])[0]
            base_name = format_basename(name_template, summarize_song_item(song, priv))
        else:
            base_name = song_id
    return fetch_and_save_lyrics(
        client, song_id, folder=folder, base_name=base_name, overwrite=overwrite
    )


def resolve_stream_info(
    client: NcmClient,
    song_id: str,
    level: str,
    endpoint: str = "auto",
    immerse_type: str = "c51",
    unblock: bool = False,
    unblock_source: str | None = None,
) -> tuple[dict, str]:
    if unblock and unblock_source:
        payload = client.get_json(
            "/song/url/match",
            {"id": song_id, "source": unblock_source},
            with_cookie=True,
            bypass_cache=True,
        )
        data = payload.get("data")
        url = data.get("url") if isinstance(data, dict) else (data if isinstance(data, str) else None)
        if url:
            return {"id": int(song_id), "url": url, "level": "unblock", "freeTrialInfo": None}, "/song/url/match"

    candidates: list[tuple[str, dict[str, object]]] = []
    player_params: dict[str, object] = {"id": song_id, "level": level}
    if level == "sky":
        player_params["immerseType"] = immerse_type
    if unblock:
        player_params["unblock"] = True
    download_params: dict[str, object] = {"id": song_id, "level": level}

    if endpoint == "player":
        candidates.append(("/song/url/v1", player_params))
    elif endpoint == "download":
        candidates.append(("/song/download/url/v1", download_params))
    else:
        candidates.append(("/song/url/v1", player_params))
        candidates.append(("/song/download/url/v1", download_params))

    last_item: dict = {}
    used_route = candidates[0][0]
    for idx, (route, params) in enumerate(candidates):
        try:
            payload = client.get_json(route, params, with_cookie=True, bypass_cache=True)
        except NcmError:
            if idx > 0 and last_item:
                break
            raise
        raw_data = payload.get("data")
        item = (
            raw_data[0]
            if isinstance(raw_data, list) and raw_data
            else (raw_data if isinstance(raw_data, dict) else {})
        )
        if item.get("url") or not last_item:
            last_item = item
            used_route = route
        if item.get("url"):
            trial = item.get("freeTrialInfo")
            is_trial = bool(trial and trial != "null")
            if not is_trial or idx == len(candidates) - 1:
                return item, route

    return last_item, used_route


def embed_tags_and_cover(
    audio_file: Path,
    ext: str,
    meta: dict[str, object],
    cover_path: Path | None = None,
) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise NcmError("未找到 ffmpeg，无法写入标签或内嵌封面")
    tagged = audio_file.with_name(f"{audio_file.stem}.tagged.{ext}")
    cmd = [ffmpeg, "-v", "error", "-y", "-i", str(audio_file)]
    has_cover = bool(cover_path and cover_path.is_file() and ext in ("flac", "mp3", "m4a"))
    if has_cover:
        cmd += ["-i", str(cover_path), "-map", "0:a:0", "-map", "1:v:0", "-c:v", "copy", "-disposition:v:0", "attached_pic"]
    else:
        cmd += ["-map", "0:a:0"]
    cmd += ["-c:a", "copy"]
    if ext == "mp3":
        cmd += ["-id3v2_version", "3"]

    artists_str = " / ".join(meta.get("artists") or [])
    album_name = (meta.get("album") or {}).get("name") or ""  # type: ignore[union-attr]
    tags = {
        "title": meta.get("title") or "",
        "artist": artists_str,
        "album": album_name,
        "date": meta.get("publish_date") or "",
        "track": str(meta["track_no"]) if meta.get("track_no") else "",
    }
    for k, v in tags.items():
        if v:
            cmd += ["-metadata", f"{k}={v}"]
    cmd.append(str(tagged))
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60)
    tagged.replace(audio_file)


def download_single_song(
    client: NcmClient,
    song_id: str,
    song: dict,
    priv: dict,
    folder: Path,
    output_file: Path | None = None,
    level: str = "hires",
    strict_level: bool = False,
    endpoint: str = "auto",
    immerse_type: str = "c51",
    unblock: bool = False,
    unblock_source: str | None = None,
    allow_trial: bool = False,
    expected_title: str | None = None,
    name_template: str = "{id}",
    with_cover: bool = False,
    cover_size: str = "raw",
    with_dynamic_cover: bool = False,
    with_lyric: bool = False,
    with_meta_json: bool = False,
    embed_metadata: bool = False,
    overwrite: bool = False,
) -> dict[str, object]:
    meta = summarize_song_item(song, priv)
    if expected_title is not None and meta["title"] != expected_title:
        raise NcmError(
            f"歌曲标题校验不匹配：期望「{expected_title}」，实际为「{meta['title']}」（ID={song_id}）"
        )

    stream_info, used_route = resolve_stream_info(
        client,
        song_id=song_id,
        level=level,
        endpoint=endpoint,
        immerse_type=immerse_type,
        unblock=unblock,
        unblock_source=unblock_source,
    )
    media_url = stream_info.get("proxyUrl") or stream_info.get("url")
    if not media_url:
        raise NcmError(
            f"未能获取歌曲「{meta['title']}」（ID={song_id}）的音频直链，可能需要黑胶 VIP NCM_COOKIE、单曲购买或无版权"
        )

    trial = stream_info.get("freeTrialInfo")
    is_trial = bool(trial and trial != "null")
    if is_trial and not allow_trial:
        raise NcmError(
            f"当前仅返回试听片段（ID={song_id}，可能未配置有效 VIP NCM_COOKIE），已拒绝入库；如确需试听片段请加 --allow-trial"
        )

    actual_level = str(stream_info.get("level") or "unknown")
    if strict_level and actual_level != level:
        raise NcmError(
            f"严格音质校验未通过：请求 {level}，平台实际返回 {actual_level}（ID={song_id}）"
        )

    base_name = format_basename(name_template, meta, actual_level=actual_level)
    cover_result = None
    dynamic_cover_result = None

    with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
        tmp_audio = Path(tmp_dir) / "audio.stream"
        client.download_media(str(media_url), tmp_audio)
        audio_probe = probe_audio_file(tmp_audio, verify_decode=True)
        ext = str(audio_probe.get("ext") or "")
        if not ext:
            fallback_type = str(stream_info.get("type") or stream_info.get("encodeType") or "").lower()
            ext = fallback_type if fallback_type in ("flac", "mp3", "m4a", "wav", "ogg") else ""
        if not ext:
            raise NcmError(f"无法识别音频编码格式：{audio_probe.get('codec')}")

        expected_s = float(meta["duration_s"])  # type: ignore[arg-type]
        actual_s = audio_probe.get("duration_s")
        if (
            not allow_trial
            and expected_s > 0
            and isinstance(actual_s, (int, float))
            and abs(actual_s - expected_s) > 2.5
        ):
            raise NcmError(
                f"音频实际时长（{actual_s:.2f}s）与曲目元数据（{expected_s:.2f}s）相差超过 2.5s，疑似试听片段或截断"
            )

        cover_url = (meta["album"] or {}).get("cover_url")  # type: ignore[union-attr]
        if with_cover and cover_url:
            cover_result = save_cover_for_url(
                client,
                str(cover_url),
                folder=folder,
                base_name=base_name,
                size=cover_size,
                overwrite=overwrite,
                suffix_label=".cover",
            )

        if embed_metadata:
            cover_path = Path(str(cover_result["path"])) if cover_result else None
            embed_tags_and_cover(tmp_audio, ext=ext, meta=meta, cover_path=cover_path)
            audio_probe = probe_audio_file(tmp_audio, verify_decode=False)

        dest = output_file if output_file else (folder / f"{base_name}.{ext}")
        digest, reused = commit_file(tmp_audio, dest, overwrite=overwrite)
        final_size = dest.stat().st_size

    if with_dynamic_cover:
        dc_resp = client.get_json("/song/dynamic/cover", {"id": song_id})
        video_url = (dc_resp.get("data") or {}).get("videoPlayUrl")
        if video_url:
            with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
                tmp_vid = Path(tmp_dir) / "dynamic.mp4"
                vsize = client.download_media(str(video_url), tmp_vid, max_bytes=80_000_000)
                vid_dest = folder / f"{base_name}.dynamic-cover.mp4"
                vhash, vreused = commit_file(tmp_vid, vid_dest, overwrite=overwrite)
            dynamic_cover_result = {
                "path": str(vid_dest),
                "size_bytes": vsize,
                "sha256": vhash,
                "reused_existing": vreused,
            }

    lyric_result = None
    if with_lyric:
        lyric_result = fetch_and_save_lyrics(
            client, song_id=song_id, folder=folder, base_name=base_name, overwrite=overwrite
        )

    record: dict[str, object] = {
        "id": song_id,
        "title": meta["title"],
        "artists": meta["artists"],
        "album": meta["album"],
        "duration_meta_s": meta["duration_s"],
        "requested_level": level,
        "actual_level": actual_level,
        "endpoint": used_route,
        "is_trial": is_trial,
        "path": str(dest),
        "size_bytes": final_size,
        "sha256": digest,
        "reused_existing": reused,
        "audio": audio_probe,
        "cover": cover_result,
        "dynamic_cover": dynamic_cover_result,
        "lyric": lyric_result["saved_files"] if lyric_result else None,
    }

    if with_meta_json:
        meta_path = folder / f"{base_name}.meta.json"
        meta_bytes = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
            tmp_meta = Path(tmp_dir) / "meta.json"
            tmp_meta.write_bytes(meta_bytes)
            commit_file(tmp_meta, meta_path, overwrite=True)
        record["meta_json_path"] = str(meta_path)

    return record


def cmd_download(
    client: NcmClient,
    identifiers: list[str],
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
    output: str | None = None,
    level: str = "hires",
    strict_level: bool = False,
    endpoint: str = "auto",
    immerse_type: str = "c51",
    unblock: bool = False,
    unblock_source: str | None = None,
    allow_trial: bool = False,
    expected_title: str | None = None,
    name_template: str = "{id}",
    with_cover: bool = False,
    cover_size: str = "raw",
    with_dynamic_cover: bool = False,
    with_lyric: bool = False,
    with_meta_json: bool = False,
    embed_metadata: bool = False,
    overwrite: bool = False,
) -> dict:
    song_ids = [parse_ncm_id(raw, "歌曲 ID") for raw in identifiers]
    if output and len(song_ids) > 1:
        raise NcmError("批量下载多首歌曲时不能使用单一 -o 文件路径，请改用 --work 或 --out-dir")
    if expected_title and len(song_ids) > 1:
        raise NcmError("批量下载多首歌曲时不能共用同一个 --title 校验值")

    out_file = Path(output).expanduser().resolve() if output else None
    if out_file:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        folder = out_file.parent
    else:
        folder = resolve_output_dir(work=work, workspace=workspace, out_dir=out_dir)

    pairs = fetch_songs_detail(client, song_ids)
    downloads = [
        download_single_song(
            client,
            song_id=str(song["id"]),
            song=song,
            priv=priv,
            folder=folder,
            output_file=out_file,
            level=level,
            strict_level=strict_level,
            endpoint=endpoint,
            immerse_type=immerse_type,
            unblock=unblock,
            unblock_source=unblock_source,
            allow_trial=allow_trial,
            expected_title=expected_title,
            name_template=name_template,
            with_cover=with_cover,
            cover_size=cover_size,
            with_dynamic_cover=with_dynamic_cover,
            with_lyric=with_lyric,
            with_meta_json=with_meta_json,
            embed_metadata=embed_metadata,
            overwrite=overwrite,
        )
        for song, priv in pairs
    ]
    return downloads[0] if len(downloads) == 1 else {"downloads": downloads}


def cmd_probe(source: str, verify_decode: bool = False) -> dict:
    path = Path(source).expanduser().resolve(strict=True)
    audio = probe_audio_file(path, verify_decode=verify_decode)
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "audio": audio,
    }


class _CliParser(argparse.ArgumentParser):
    def error(self, message: str):
        raise NcmError(f"命令行参数无效：{message}")


def add_destination_args(sub: argparse.ArgumentParser, allow_single_output: bool = True) -> None:
    sub.add_argument("--work", help="REM 作品目录名（如 ripples-of-past-reverie），保存至 works/<作品>/music/local/")
    sub.add_argument("--workspace", help="REM 作品路径（如 works/ripples-of-past-reverie）")
    sub.add_argument("--out-dir", help="自定义输出目录")
    if allow_single_output:
        sub.add_argument("-o", "--output", help="单文件自定义输出完整路径")
    sub.add_argument(
        "--name",
        default="{id}",
        dest="name_template",
        help="输出文件名模板（不含扩展名，默认 {id}，支持 {id} {title} {artists} {album} {level}）",
    )
    sub.add_argument("--overwrite", action="store_true", help="目标已存在不同内容时允许覆盖")


def build_parser() -> _CliParser:
    parser = _CliParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--api-url", help=f"ncm-api-enhanced 地址（默认读 .env NCM_API_URL 或 {DEFAULT_API_URL}）")
    parser.add_argument("--env", type=Path, help="指定 .env 路径（默认仓库根目录 .env）")
    parser.add_argument("--timeout", type=float, default=15.0, help="API 请求超时秒数（默认 15）")

    commands = parser.add_subparsers(dest="command", required=True)

    p_status = commands.add_parser("status", help="检查 .env NCM_COOKIE 配置、服务连通性与登录状态", allow_abbrev=False)
    p_status.add_argument("--offline", action="store_true", help="仅检查本地 .env 配置，不请求服务端")

    p_search = commands.add_parser("search", help="搜索单曲、专辑、歌手、歌单、歌词或 MV", allow_abbrev=False)
    p_search.add_argument("keywords", help="搜索关键词")
    p_search.add_argument("--type", dest="search_type", choices=tuple(SEARCH_TYPES), default="song")
    p_search.add_argument("--limit", type=int, default=15)
    p_search.add_argument("--offset", type=int, default=0)

    p_meta = commands.add_parser("metadata", aliases=["info"], help="查询歌曲完整元数据与各音质档位规格", allow_abbrev=False)
    p_meta.add_argument("identifiers", nargs="+", help="歌曲数字 ID 或 music.163.com 链接")
    p_meta.add_argument("--no-qualities", dest="include_qualities", action="store_false", help="跳过 /song/music/detail 各档位详情查询")
    p_meta.add_argument("--chorus", dest="include_chorus", action="store_true", help="附带查询副歌起止时间")
    p_meta.add_argument("--wiki", dest="include_wiki", action="store_true", help="附带查询音乐百科（BPM/调式/曲风等）")
    p_meta.add_argument("--dynamic-cover", dest="include_dynamic_cover", action="store_true", help="附带查询动态封面视频地址")
    p_meta.add_argument("--check", dest="include_check", action="store_true", help="附带调用 /check/music 核对可用性")

    p_album = commands.add_parser("album", help="查询专辑元数据、封面与完整曲目单", allow_abbrev=False)
    p_album.add_argument("identifier", help="专辑数字 ID 或链接")

    p_dl = commands.add_parser("download", help="按指定音质下载歌曲（可选同步下载唱片封面、歌词并校验音质）", allow_abbrev=False)
    p_dl.add_argument("identifiers", nargs="+", help="一个或多个歌曲数字 ID 或链接")
    p_dl.add_argument("-l", "--level", choices=QUALITY_LEVELS, default="hires", help="请求音质档位（默认 hires）")
    p_dl.add_argument("--strict-level", action="store_true", help="平台实际返回档位低于请求档位时报错退出")
    p_dl.add_argument("--endpoint", choices=("auto", "player", "download"), default="auto", help="直链获取接口策略（默认 auto）")
    p_dl.add_argument("--immerse-type", choices=("c51", "ste", "aac"), default="c51", help="sky 沉浸声子类型")
    p_dl.add_argument("--unblock", action="store_true", help="显式启用服务端解灰匹配")
    p_dl.add_argument("--unblock-source", help="显式指定解灰音源列表（如 pyncmd,bodian,kuwo,qq）")
    p_dl.add_argument("--allow-trial", action="store_true", help="允许下载 30s 试听片段（默认拒绝）")
    p_dl.add_argument("--title", dest="expected_title", help="严格核对歌名，不一致则中止")
    p_dl.add_argument("--cover", dest="with_cover", action="store_true", help="同时下载唱片/专辑封面图片")
    p_dl.add_argument("--cover-size", default="raw", help="封面尺寸：raw 原图（默认）、正方形像素如 1080 或 1080x1080")
    p_dl.add_argument("--dynamic-cover", dest="with_dynamic_cover", action="store_true", help="同时下载动态封面视频（若有）")
    p_dl.add_argument("--lyric", dest="with_lyric", action="store_true", help="同时保存逐字/逐行/译文歌词文件")
    p_dl.add_argument("--meta-json", dest="with_meta_json", action="store_true", help="同时保存 .meta.json 元数据与音质核验台账")
    p_dl.add_argument("--embed-metadata", action="store_true", help="使用 ffmpeg 无损写入曲目标签并内嵌封面")
    add_destination_args(p_dl, allow_single_output=True)

    p_cover = commands.add_parser("cover", help="单独下载歌曲或专辑的唱片封面图（及可选动态封面）", allow_abbrev=False)
    p_cover.add_argument("identifier", help="歌曲或专辑 ID / 链接")
    p_cover.add_argument("--target-type", choices=("song", "album"), default="song", help="ID 类型（默认 song）")
    p_cover.add_argument("--size", default="raw", help="raw 原图（默认）、像素如 1080 或 1080x1080")
    p_cover.add_argument("--dynamic", action="store_true", help="同时下载动态封面视频（若有）")
    add_destination_args(p_cover, allow_single_output=True)

    p_lyric = commands.add_parser("lyric", help="获取或保存歌曲的逐字（yrc）、逐行（lrc）、译文与罗马音歌词", allow_abbrev=False)
    p_lyric.add_argument("identifier", help="歌曲数字 ID 或链接")
    p_lyric.add_argument("--work", help="保存至 works/<作品>/music/local/")
    p_lyric.add_argument("--workspace", help="保存至指定作品路径下的 music/local/")
    p_lyric.add_argument("--out-dir", help="保存至自定义目录（不指定任何目录时直接输出歌词 JSON）")
    p_lyric.add_argument("--name", default="{id}", dest="name_template", help="保存歌词文件基名模板（默认 {id}）")
    p_lyric.add_argument("--overwrite", action="store_true", help="允许覆盖已有歌词文件")

    p_probe = commands.add_parser("probe", help="使用 ffprobe 检查本地音频编码、采样率、位深与 B 站 Hi-Res 达标状态", allow_abbrev=False)
    p_probe.add_argument("source", help="本地音频文件路径")
    p_probe.add_argument("--verify-decode", action="store_true", help="额外运行 ffmpeg 全流无损解码校验")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        ns = parser.parse_args(argv)
        cmd = ns.command
        if cmd == "probe":
            output = cmd_probe(ns.source, verify_decode=ns.verify_decode)
            print(json.dumps(output, ensure_ascii=False, indent=2))
            return 0

        config = load_runtime_config(env_path=ns.env, api_url_override=ns.api_url)
        client = NcmClient(
            api_url=str(config["api_url"]),
            cookie=str(config["cookie"]),
            timeout=ns.timeout,
        )

        if cmd == "status":
            output = cmd_status(client, config, offline=ns.offline)
        elif cmd == "search":
            output = cmd_search(
                client,
                keywords=ns.keywords,
                search_type=ns.search_type,
                limit=ns.limit,
                offset=ns.offset,
            )
        elif cmd in ("metadata", "info"):
            output = cmd_metadata(
                client,
                identifiers=ns.identifiers,
                include_qualities=ns.include_qualities,
                include_chorus=ns.include_chorus,
                include_wiki=ns.include_wiki,
                include_dynamic_cover=ns.include_dynamic_cover,
                include_check=ns.include_check,
            )
        elif cmd == "album":
            output = cmd_album(client, identifier=ns.identifier)
        elif cmd == "download":
            output = cmd_download(
                client,
                identifiers=ns.identifiers,
                work=ns.work,
                workspace=ns.workspace,
                out_dir=ns.out_dir,
                output=ns.output,
                level=ns.level,
                strict_level=ns.strict_level,
                endpoint=ns.endpoint,
                immerse_type=ns.immerse_type,
                unblock=ns.unblock,
                unblock_source=ns.unblock_source,
                allow_trial=ns.allow_trial,
                expected_title=ns.expected_title,
                name_template=ns.name_template,
                with_cover=ns.with_cover,
                cover_size=ns.cover_size,
                with_dynamic_cover=ns.with_dynamic_cover,
                with_lyric=ns.with_lyric,
                with_meta_json=ns.with_meta_json,
                embed_metadata=ns.embed_metadata,
                overwrite=ns.overwrite,
            )
        elif cmd == "cover":
            output = cmd_cover(
                client,
                identifier=ns.identifier,
                target_type=ns.target_type,
                size=ns.size,
                dynamic=ns.dynamic,
                work=ns.work,
                workspace=ns.workspace,
                out_dir=ns.out_dir,
                output=ns.output,
                name_template=ns.name_template,
                overwrite=ns.overwrite,
            )
        elif cmd == "lyric":
            output = cmd_lyric(
                client,
                identifier=ns.identifier,
                work=ns.work,
                workspace=ns.workspace,
                out_dir=ns.out_dir,
                name_template=ns.name_template,
                overwrite=ns.overwrite,
            )
        else:
            raise NcmError(f"未知命令：{cmd}")

        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        if isinstance(exc, NcmError):
            message = str(exc)
        else:
            message = "操作失败，请检查 ncm-api-enhanced 服务响应、本地文件权限或 FFmpeg 环境"
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
