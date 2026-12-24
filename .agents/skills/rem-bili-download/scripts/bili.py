"""对接 B 站官方 Web/WBI 与 DASH 接口的 REM 音视频、Hi-Res 无损音轨、封面与字幕下载工具。"""

from __future__ import annotations

import argparse
import hashlib
import html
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
DEFAULT_API_BASE = "https://api.bilibili.com"
BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
BILI_REFERER = "https://www.bilibili.com/"

# WBI 64 位重排映射表（参照 bilibili-API-collect）
MIXIN_KEY_ENC_TAB = (
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
)

# fnval: 16(DASH) | 64(HDR) | 128(4K) | 256(Dolby Audio) | 512(Dolby Vision) | 1024(8K) | 2048(AV1) = 4048
DASH_FNVAL_FULL = 4048

VIDEO_QUALITY_MAP: dict[str, int] = {
    "8k": 127,
    "dolby_vision": 126,
    "hdr": 125,
    "4k": 120,
    "1080p60": 116,
    "1080p+": 112,
    "1080p": 80,
    "720p60": 74,
    "720p": 64,
    "480p": 32,
    "360p": 16,
}

QN_LABELS: dict[int, str] = {
    127: "8K 超高清",
    126: "杜比视界",
    125: "HDR 真彩色",
    120: "4K 超清",
    116: "1080P 60帧",
    112: "1080P+ 高码率",
    80: "1080P 高清",
    74: "720P 60帧",
    64: "720P 高清",
    32: "480P 清晰",
    16: "360P 流畅",
}

VIDEO_CODEC_MAP: dict[int, str] = {
    7: "avc",
    12: "hevc",
    13: "av1",
}

AUDIO_QUALITY_MAP: dict[str, int] = {
    "hires": 30251,
    "dolby": 30250,
    "192k": 30280,
    "132k": 30232,
    "64k": 30216,
}

AUDIO_ID_LABELS: dict[int, tuple[str, str]] = {
    30251: ("hires", "Hi-Res 无损 (FLAC)"),
    30250: ("dolby", "杜比全景声"),
    30280: ("192k", "192K 高码率"),
    30232: ("132k", "132K 标准"),
    30216: ("64k", "64K 省流"),
}

AUDIO_PRIORITY: dict[int, int] = {
    30251: 500,
    30250: 400,
    30280: 300,
    30232: 200,
    30216: 100,
}

AUDIO_CODEC_EXT: dict[str, str] = {
    "flac": "flac",
    "aac": "m4a",
    "alac": "m4a",
    "eac3": "eac3",
    "ac3": "ac3",
    "mp3": "mp3",
    "opus": "opus",
    "vorbis": "ogg",
    "pcm_s16le": "wav",
    "pcm_s24le": "wav",
    "pcm_s32le": "wav",
}

SEARCH_ORDERS = ("totalrank", "click", "pubdate", "dm", "stow")


class BiliError(Exception):
    """可安全输出给用户的受控异常。"""


def parse_env_file(env_path: Path) -> tuple[dict[str, str], dict[str, object]]:
    """安全读取根目录 .env，不通过 shell 执行，不打印敏感内容。"""
    meta: dict[str, object] = {"exists": False, "mode_octal": None, "mode_secure": None}
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(env_path, flags)
    except FileNotFoundError:
        return {}, meta
    except OSError as exc:
        raise BiliError("无法安全读取 .env，请确认其为普通文件而非符号链接") from exc

    with os.fdopen(fd, encoding="utf-8") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise BiliError(".env 必须是普通文件")
        if hasattr(os, "getuid") and info.st_uid != os.getuid():
            raise BiliError(".env 文件所有者与当前用户不一致")
        if info.st_size > 262_144:
            raise BiliError(".env 文件体积异常，已拒绝读取")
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


def parse_bili_cookie(raw_cookie: str) -> dict[str, str]:
    """解析并校验 BILIBILI_COOKIE，拒绝控制字符注入。"""
    text = raw_cookie.strip()
    if not text:
        return {}
    if text.lower().startswith("cookie:"):
        text = text[7:].strip()
    if any(ch in text for ch in ("\r", "\n", "\x00")):
        raise BiliError("BILIBILI_COOKIE 含有非法控制字符，请检查 .env 单行格式")

    jar: dict[str, str] = {}
    if "=" not in text:
        if not re.fullmatch(r"[!-~]+", text) or '"' in text or ";" in text:
            raise BiliError("BILIBILI_COOKIE 格式无效，请填写完整 Cookie 或 SESSDATA=...")
        jar["SESSDATA"] = text
        return jar

    for segment in text.split(";"):
        part = segment.strip()
        if not part:
            continue
        if "=" not in part:
            raise BiliError("BILIBILI_COOKIE 中存在缺少 '=' 的片段，请检查 .env")
        name, _, value = part.partition("=")
        name = name.strip()
        value = value.strip()
        if not name or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise BiliError("BILIBILI_COOKIE 含有无效字段名，请检查 .env")
        if not value:
            continue
        if any(ord(c) < 0x21 or ord(c) > 0x7E or c in ('"', ";", "\\") for c in value):
            raise BiliError(f"BILIBILI_COOKIE 字段 {name} 含有非法字符，请检查 .env")
        jar[name] = value
    return jar


def load_runtime_config(
    env_path: Path | None = None,
    api_base_override: str | None = None,
) -> dict[str, object]:
    target_env = env_path or ENV_PATH
    env_values, env_meta = parse_env_file(target_env)
    cookie_jar = parse_bili_cookie(env_values.get("BILIBILI_COOKIE", ""))
    api_base = (api_base_override or DEFAULT_API_BASE).strip().rstrip("/")
    parsed = urllib.parse.urlsplit(api_base)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise BiliError("API 地址无效")
    return {
        "api_base": api_base,
        "cookie_jar": cookie_jar,
        "env_meta": env_meta,
    }


def compute_mixin_key(img_key: str, sub_key: str) -> str:
    merged = img_key + sub_key
    if len(merged) < 64:
        raise BiliError("获取到的 WBI 密钥长度无效")
    return "".join(merged[i] for i in MIXIN_KEY_ENC_TAB)[:32]


def sign_wbi_params(
    params: dict[str, object],
    img_key: str,
    sub_key: str,
    now_ts: int | None = None,
) -> dict[str, str]:
    """对参数执行标准 WBI 排序、特殊字符过滤与 w_rid MD5 签名。"""
    mixin_key = compute_mixin_key(img_key, sub_key)
    working: dict[str, str] = {}
    for k, v in params.items():
        if v is None:
            continue
        working[str(k)] = str(v)
    working["wts"] = str(int(time.time()) if now_ts is None else now_ts)

    sorted_clean: dict[str, str] = {}
    for k in sorted(working.keys()):
        cleaned = "".join(ch for ch in working[k] if ch not in "!*'()")
        sorted_clean[k] = cleaned

    query = urllib.parse.urlencode(sorted_clean, quote_via=urllib.parse.quote)
    w_rid = hashlib.md5((query + mixin_key).encode("utf-8")).hexdigest()
    sorted_clean["w_rid"] = w_rid
    return sorted_clean


def validate_external_url(url: str, allow_loopback: bool = False) -> str:
    if url.startswith("//"):
        url = "https:" + url
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise BiliError("媒体或字幕链接协议无效")
    host = parsed.hostname
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        if host.lower() == "localhost" and not allow_loopback:
            raise BiliError("拒绝连接非预期本机媒体地址")
    else:
        if not allow_loopback and (
            addr.is_loopback or addr.is_private or addr.is_link_local
        ):
            raise BiliError("拒绝连接内网或回环媒体地址")
    return url


class _SafeMediaRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allow_loopback: bool = False):
        super().__init__()
        self.allow_loopback = allow_loopback

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_external_url(newurl, allow_loopback=self.allow_loopback)
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            redirected.headers.pop("Cookie", None)
            redirected.unredirected_hdrs.pop("Cookie", None)
        return redirected


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def http_error_302(self, req, fp, code, msg, headers):
        return fp

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


class BiliClient:
    """封装对 api.bilibili.com 的鉴权请求与对 CDN 的无凭据流下载。"""

    def __init__(
        self,
        api_base: str = DEFAULT_API_BASE,
        cookie_jar: dict[str, str] | None = None,
        timeout: float = 15.0,
        allow_loopback_media: bool = False,
    ):
        self.api_base = api_base.rstrip("/")
        self.cookies: dict[str, str] = dict(cookie_jar or {})
        self.timeout = timeout
        self.allow_loopback_media = allow_loopback_media
        self._wbi_keys: tuple[str, str] | None = None
        self._buvid_checked = False

    def _cookie_header(self) -> str:
        # 仅挑选必要且合法的 Cookie 键发往 api.bilibili.com
        return "; ".join(f"{k}={v}" for k, v in self.cookies.items() if v)

    def get_api_json(
        self,
        path: str,
        params: dict[str, object] | None = None,
        wbi: bool = False,
        need_buvid: bool = False,
    ) -> dict:
        if need_buvid:
            self.ensure_buvid()
        query_params: dict[str, object] = dict(params or {})
        if wbi:
            img_key, sub_key = self.get_wbi_keys()
            final_query = urllib.parse.urlencode(
                sign_wbi_params(query_params, img_key, sub_key),
                quote_via=urllib.parse.quote,
            )
        else:
            clean = {k: str(v) for k, v in query_params.items() if v is not None}
            final_query = urllib.parse.urlencode(clean)

        url = f"{self.api_base}/{path.lstrip('/')}"
        if final_query:
            url = f"{url}?{final_query}"

        headers = {
            "Accept": "application/json, text/plain, */*",
            "User-Agent": BROWSER_UA,
            "Referer": BILI_REFERER,
        }
        cookie_str = self._cookie_header()
        if cookie_str:
            headers["Cookie"] = cookie_str

        req = urllib.request.Request(url, headers=headers, method="GET")
        # 禁止 API 请求跨域重定向泄露 Cookie
        opener = urllib.request.build_opener(_NoRedirectHandler())
        try:
            with opener.open(req, timeout=self.timeout) as resp:
                if resp.status != 200:
                    raise BiliError(f"B 站接口 {path} 返回 HTTP {resp.status}（可能触发风控或重定向）")
                raw = resp.read(10_000_000)
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise BiliError(f"B 站接口 {path} 返回 HTTP {code}") from None
        except urllib.error.URLError:
            raise BiliError("无法连接 B 站接口，请检查网络环境") from None

        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception:
            raise BiliError(f"B 站接口 {path} 返回了非 JSON 响应") from None

        code = payload.get("code")
        # /x/web-interface/nav 未登录时返回 code=-101，仍含 data.wbi_img 与 isLogin=False
        if code == -101 and path.rstrip("/") == "/x/web-interface/nav":
            return payload
        if code != 0:
            msg = payload.get("message") or payload.get("msg") or f"code={code}"
            raise BiliError(f"B 站接口返回错误（{code}）：{msg}")
        return payload

    def get_wbi_keys(self) -> tuple[str, str]:
        if self._wbi_keys is not None:
            return self._wbi_keys
        nav = self.get_api_json("/x/web-interface/nav", wbi=False)
        wbi_img = (nav.get("data") or {}).get("wbi_img") or {}
        img_url = str(wbi_img.get("img_url") or "")
        sub_url = str(wbi_img.get("sub_url") or "")
        img_key = img_url.rsplit("/", 1)[-1].split(".")[0]
        sub_key = sub_url.rsplit("/", 1)[-1].split(".")[0]
        if not img_key or not sub_key:
            raise BiliError("未能从 /x/web-interface/nav 提取 WBI 签名密钥")
        self._wbi_keys = (img_key, sub_key)
        return self._wbi_keys

    def ensure_buvid(self) -> None:
        if self._buvid_checked or ("buvid3" in self.cookies and self.cookies["buvid3"]):
            self._buvid_checked = True
            return
        self._buvid_checked = True
        try:
            spi = self.get_api_json("/x/frontend/finger/spi", wbi=False)
            data = spi.get("data") or {}
            if data.get("b_3"):
                self.cookies.setdefault("buvid3", str(data["b_3"]))
            if data.get("b_4"):
                self.cookies.setdefault("buvid4", str(data["b_4"]))
        except BiliError:
            pass

    def resolve_short_url(self, short_url: str) -> str:
        """解析 b23.tv 短链（不携带任何 Cookie，仅允许跳转至 bilibili.com）。"""
        req = urllib.request.Request(
            short_url,
            headers={"User-Agent": BROWSER_UA},
            method="GET",
        )
        opener = urllib.request.build_opener(_NoRedirectHandler())
        try:
            with opener.open(req, timeout=self.timeout) as resp:
                loc = resp.headers.get("Location") or ""
        except urllib.error.HTTPError as exc:
            loc = exc.headers.get("Location") or "" if exc.headers else ""
            exc.close()
        except urllib.error.URLError:
            raise BiliError("无法解析 b23.tv 短链") from None

        parsed = urllib.parse.urlsplit(loc)
        if not loc or not parsed.hostname or not parsed.hostname.endswith("bilibili.com"):
            raise BiliError("短链未跳转到有效的 bilibili.com 视频地址")
        return loc

    def fetch_public_bytes(self, url: str, max_bytes: int = 20_000_000) -> bytes:
        checked_url = validate_external_url(url, allow_loopback=self.allow_loopback_media)
        req = urllib.request.Request(
            checked_url,
            headers={"User-Agent": BROWSER_UA, "Referer": BILI_REFERER},
            method="GET",
        )
        opener = urllib.request.build_opener(
            _SafeMediaRedirectHandler(allow_loopback=self.allow_loopback_media)
        )
        try:
            with opener.open(req, timeout=max(self.timeout, 30.0)) as resp:
                if resp.status != 200:
                    raise BiliError(f"资源下载失败（HTTP {resp.status}）")
                data = resp.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise BiliError("资源大小超出限制")
                return data
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise BiliError(f"资源下载失败（HTTP {code}）") from None
        except urllib.error.URLError:
            raise BiliError("资源连接失败") from None

    def download_stream_candidates(
        self,
        urls: list[str],
        dest: Path,
        max_bytes: int = 4_000_000_000,
    ) -> int:
        """依次尝试主直链与 backup_url 备用节点下载流，绝不发送 Cookie。"""
        valid_urls = [u for u in urls if u]
        if not valid_urls:
            raise BiliError("未找到可用的媒体流下载地址")

        last_err: Exception | None = None
        for candidate in valid_urls:
            try:
                checked_url = validate_external_url(
                    candidate, allow_loopback=self.allow_loopback_media
                )
                req = urllib.request.Request(
                    checked_url,
                    headers={
                        "User-Agent": BROWSER_UA,
                        "Referer": BILI_REFERER,
                        "Origin": "https://www.bilibili.com",
                    },
                    method="GET",
                )
                opener = urllib.request.build_opener(
                    _SafeMediaRedirectHandler(allow_loopback=self.allow_loopback_media)
                )
                total = 0
                with opener.open(req, timeout=max(self.timeout, 120.0)) as resp:
                    if resp.status not in (200, 206):
                        raise BiliError(f"CDN 返回 HTTP {resp.status}")
                    with dest.open("wb") as out_f:
                        while True:
                            chunk = resp.read(131072)
                            if not chunk:
                                break
                            total += len(chunk)
                            if total > max_bytes:
                                raise BiliError("媒体流体积超过安全上限，已中止")
                            out_f.write(chunk)
                if total == 0:
                    raise BiliError("下载到的媒体流为空")
                return total
            except urllib.error.HTTPError as exc:
                exc.close()
                last_err = BiliError(f"CDN 返回 HTTP {exc.code}")
                continue
            except Exception as exc:
                last_err = exc
                continue

        if isinstance(last_err, BiliError):
            raise last_err
        raise BiliError("所有主备 CDN 节点均下载失败")


def parse_video_target(raw: str, client: BiliClient | None = None) -> dict[str, object]:
    """解析 BV 号、av 号、bilibili.com 视频链接（含 ?p=N）或 b23.tv 短链。"""
    text = str(raw).strip()
    url_page: int | None = None

    if re.match(r"^https?://b23\.tv/", text, flags=re.IGNORECASE):
        if client is None:
            raise BiliError("暂无法解析 b23.tv 短链，请传入完整 BV 号")
        text = client.resolve_short_url(text)

    if text.startswith(("http://", "https://")):
        parsed = urllib.parse.urlsplit(text)
        q = urllib.parse.parse_qs(parsed.query)
        if "p" in q and q["p"] and q["p"][0].isdigit():
            p_num = int(q["p"][0])
            if p_num >= 1:
                url_page = p_num

    bv_match = re.search(r"(BV[0-9A-Za-z]{10})", text)
    if bv_match:
        return {"bvid": bv_match.group(1), "aid": None, "url_page": url_page}

    av_match = re.search(r"(?:^|/)(?:av|AV)([1-9][0-9]{0,15})(?:$|[^0-9])", text)
    if av_match:
        return {"bvid": None, "aid": int(av_match.group(1)), "url_page": url_page}

    raise BiliError("请提供有效的 BV 号（如 BV1B1421t7i3）、av 号或 bilibili.com 视频链接")


def parse_pages_spec(spec: str | None, total_pages: int, default_page: int = 1) -> list[int]:
    if not spec:
        if default_page < 1 or default_page > total_pages:
            raise BiliError(f"请求的默认分 P（P{default_page}）超出总分 P 数（共 {total_pages} P）")
        return [default_page]

    text = spec.strip().lower()
    if text == "all":
        return list(range(1, total_pages + 1))

    selected: list[int] = []
    for part in text.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            a_str, _, b_str = token.partition("-")
            if not (a_str.isdigit() and b_str.isdigit()):
                raise BiliError(f"无效的分 P 范围：{token}")
            start, end = int(a_str), int(b_str)
            if start < 1 or end < start or end > total_pages:
                raise BiliError(f"分 P 范围 {token} 超出有效范围 1–{total_pages}")
            for p in range(start, end + 1):
                if p not in selected:
                    selected.append(p)
        else:
            if not token.isdigit():
                raise BiliError(f"无效的分 P 编号：{token}")
            p = int(token)
            if p < 1 or p > total_pages:
                raise BiliError(f"分 P P{p} 超出稿件总分 P 数（共 {total_pages} P）")
            if p not in selected:
                selected.append(p)
    if not selected:
        raise BiliError("未指定有效分 P")
    return selected


def parse_clip_range(clip_spec: str | None) -> tuple[float, float] | None:
    if not clip_spec:
        return None
    text = clip_spec.strip()
    if "-" not in text:
        raise BiliError("--clip 格式应为 起始-结束（如 12-35 或 01:10-01:45）")
    start_raw, _, end_raw = text.partition("-")

    def to_seconds(val: str) -> float:
        parts = val.strip().split(":")
        try:
            if len(parts) == 1:
                return float(parts[0])
            if len(parts) == 2:
                return int(parts[0]) * 60 + float(parts[1])
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        except ValueError:
            pass
        raise BiliError(f"无法解析时间点：{val}")

    start_s = to_seconds(start_raw)
    end_s = to_seconds(end_raw)
    if start_s < 0 or end_s <= start_s:
        raise BiliError("--clip 结束时间必须大于起始时间且不能为负数")
    return start_s, end_s


def resolve_output_dir(
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
) -> Path:
    chosen = sum(bool(x) for x in (work, workspace, out_dir))
    if chosen > 1:
        raise BiliError("--work、--workspace 与 --out-dir 请只指定其中一个")
    if work:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", work):
            raise BiliError("作品目录名格式无效")
        work_root = WORKS / work
        if not work_root.is_dir() or work_root.is_symlink():
            raise BiliError(f"未找到作品目录 works/{work}")
        folder = work_root / "music" / "local"
        if folder.exists() and folder.is_symlink():
            raise BiliError("目标 music/local 目录不能为符号链接")
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    if workspace:
        ws_path = Path(workspace)
        if not ws_path.is_absolute():
            ws_path = ROOT / ws_path
        ws_resolved = ws_path.resolve()
        if ws_resolved.parent != WORKS.resolve() or not ws_resolved.is_dir():
            raise BiliError("--workspace 必须指向已存在的 works/<作品目录>")
        folder = ws_resolved / "music" / "local"
        if folder.exists() and folder.is_symlink():
            raise BiliError("目标 music/local 目录不能为符号链接")
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    if out_dir:
        folder = Path(out_dir).expanduser().resolve()
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    raise BiliError("请通过 --work <作品名>、--workspace <作品路径>、--out-dir <目录> 或 -o <文件> 指定保存位置")


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", name).strip().strip(".")
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        raise BiliError("生成的文件名为空，请检查 --name 模板")
    return cleaned[:180]


def format_basename(template: str, context: dict[str, object]) -> str:
    try:
        rendered = template.format(**context)
    except KeyError as exc:
        raise BiliError(
            f"--name 模板包含未知占位符 {exc}（支持 {{bvid}} {{aid}} {{cid}} {{page}} {{part}} {{title}} {{up}} {{quality}}）"
        ) from None
    return sanitize_filename(rendered)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def commit_file(temp_file: Path, dest: Path, overwrite: bool = False) -> tuple[str, bool]:
    new_hash = sha256_file(temp_file)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if dest.is_symlink() or not dest.is_file():
            raise BiliError(f"目标路径不是普通文件：{dest}")
        old_hash = sha256_file(dest)
        if old_hash == new_hash:
            return new_hash, True
        if not overwrite:
            raise BiliError(f"目标文件已存在且内容不同（未覆盖）：{dest}")
    part = dest.with_suffix(dest.suffix + ".part")
    shutil.copyfile(temp_file, part)
    part.replace(dest)
    return new_hash, False


def detect_image_info(path: Path) -> dict[str, object]:
    head = path.read_bytes()[:64]
    if head.startswith(b"\xff\xd8\xff"):
        ext = "jpg"
    elif head.startswith(b"\x89PNG\r\n\x1a\n") and len(head) >= 24:
        width = int.from_bytes(head[16:20], "big")
        height = int.from_bytes(head[20:24], "big")
        return {"ext": "png", "width": width, "height": height}
    elif head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        ext = "webp"
    elif head.startswith((b"GIF87a", b"GIF89a")) and len(head) >= 10:
        width = int.from_bytes(head[6:8], "little")
        height = int.from_bytes(head[8:10], "little")
        return {"ext": "gif", "width": width, "height": height}
    else:
        raise BiliError("下载到的封面不是受支持的图片格式（JPG/PNG/WebP/GIF）")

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
            st = (json.loads(raw).get("streams") or [{}])[0]
            width, height = st.get("width"), st.get("height")
        except Exception:
            pass
    return {"ext": ext, "width": width, "height": height}


def probe_media_file(path: Path, verify_decode: bool = False) -> dict[str, object]:
    target = Path(path).resolve(strict=True)
    if not target.is_file():
        raise BiliError("请提供存在的本地音视频文件")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise BiliError("未找到 ffprobe，请先安装 FFmpeg")

    fields = (
        "format=format_name,duration,bit_rate,size:"
        "stream=codec_type,codec_name,sample_rate,channels,bit_rate,"
        "bits_per_raw_sample,bits_per_sample,width,height,avg_frame_rate,pix_fmt"
    )
    try:
        raw = subprocess.check_output(
            [ffprobe, "-v", "error", "-show_entries", fields, "-of", "json", str(target)],
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except subprocess.CalledProcessError:
        raise BiliError("ffprobe 无法解析该媒体文件，文件可能已损坏") from None

    payload = json.loads(raw.decode("utf-8"))
    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}
    duration_s = float(fmt["duration"]) if fmt.get("duration") else None

    video_info = None
    v_streams = [
        s for s in streams
        if s.get("codec_type") == "video" and s.get("codec_name") not in ("mjpeg", "png", "webp")
    ]
    if v_streams:
        vs = v_streams[0]
        fps_str = str(vs.get("avg_frame_rate") or "")
        fps = None
        if "/" in fps_str:
            n, _, d = fps_str.partition("/")
            if n.isdigit() and d.isdigit() and int(d) > 0:
                fps = round(int(n) / int(d), 3)
        video_info = {
            "codec": vs.get("codec_name"),
            "width": vs.get("width"),
            "height": vs.get("height"),
            "fps": fps,
            "pix_fmt": vs.get("pix_fmt"),
            "bit_rate": int(vs["bit_rate"]) if str(vs.get("bit_rate") or "").isdigit() else None,
        }

    audio_info = None
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if a_streams:
        aus = a_streams[0]
        acodec = str(aus.get("codec_name") or "").lower()
        sr = int(aus["sample_rate"]) if aus.get("sample_rate") else None
        ch = int(aus["channels"]) if aus.get("channels") else None
        bdepth = None
        for key in ("bits_per_raw_sample", "bits_per_sample"):
            val = aus.get(key)
            if val and str(val).isdigit() and int(val) > 0:
                bdepth = int(val)
                break
        abr = None
        for bsrc in (aus.get("bit_rate"), fmt.get("bit_rate") if not video_info else None):
            if bsrc and str(bsrc).isdigit() and int(bsrc) > 0:
                abr = int(bsrc)
                break
        lossless = acodec in ("flac", "alac", "ape", "wavpack", "tak") or acodec.startswith(
            ("pcm_s", "pcm_u", "pcm_f")
        )
        bili_hires = bool(lossless and sr is not None and sr >= 48000 and bdepth is not None and bdepth >= 24)
        audio_info = {
            "codec": acodec,
            "ext": AUDIO_CODEC_EXT.get(acodec),
            "sample_rate": sr,
            "bit_depth": bdepth,
            "channels": ch,
            "bit_rate": abr,
            "lossless_codec": lossless,
            "bili_hires_ready": bili_hires,
        }

    if not video_info and not audio_info:
        raise BiliError("未在文件中检测到有效的音频或视频轨道")

    if verify_decode:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise BiliError("未找到 ffmpeg，无法完成解码完整性校验")
        # 优先校验音轨全量无错解码；纯视频时校验前 5 秒视频流
        cmd = [ffmpeg, "-v", "error", "-xerror"]
        if not audio_info and video_info:
            cmd += ["-t", "5"]
        cmd += ["-i", str(target)]
        if audio_info:
            cmd += ["-map", "0:a:0"]
        else:
            cmd += ["-map", "0:v:0"]
        cmd += ["-f", "null", "-"]
        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=120,
            )
        except subprocess.CalledProcessError:
            raise BiliError("媒体解码完整性校验未通过，下载流可能截断或损坏") from None

    return {
        "duration_s": round(duration_s, 3) if duration_s is not None else None,
        "video": video_info,
        "audio": audio_info,
    }


def extract_stream_urls(node: dict) -> list[str]:
    urls: list[str] = []
    for key in ("baseUrl", "base_url"):
        val = node.get(key)
        if isinstance(val, str) and val and val not in urls:
            urls.append(val)
    for key in ("backupUrl", "backup_url"):
        bks = node.get(key)
        if isinstance(bks, list):
            for u in bks:
                if isinstance(u, str) and u and u not in urls:
                    urls.append(u)
    return urls


def collect_dash_streams(play_data: dict) -> tuple[list[dict], list[dict], list[dict]]:
    """统一整理 playurl 返回的 DASH 视频流、音频流（含 flac / dolby 节点）与旧版 durl。"""
    dash = play_data.get("dash") or {}
    videos: list[dict] = []
    for v in dash.get("video") or []:
        if not isinstance(v, dict):
            continue
        urls = extract_stream_urls(v)
        if not urls:
            continue
        qn = int(v.get("id") or 0)
        codecid = int(v.get("codecid") or 0)
        codec_short = VIDEO_CODEC_MAP.get(codecid)
        if not codec_short:
            codecs_str = str(v.get("codecs") or "").lower()
            if codecs_str.startswith(("hev", "hvc")):
                codec_short = "hevc"
            elif codecs_str.startswith("av01"):
                codec_short = "av1"
            else:
                codec_short = "avc"
        fps_raw = v.get("frameRate") or v.get("frame_rate")
        try:
            fps = round(float(fps_raw), 3) if fps_raw else None
        except ValueError:
            fps = None
        videos.append(
            {
                "qn": qn,
                "label": QN_LABELS.get(qn, f"qn={qn}"),
                "codec": codec_short,
                "codecs": v.get("codecs"),
                "width": v.get("width"),
                "height": v.get("height"),
                "fps": fps,
                "bandwidth": int(v.get("bandwidth") or 0),
                "urls": urls,
            }
        )

    raw_audios: list[dict] = []
    # 1. Hi-Res FLAC 专属节点 dash.flac.audio（可能为 dict 或 list）
    flac_box = dash.get("flac")
    if isinstance(flac_box, dict) and flac_box.get("audio"):
        fa = flac_box["audio"]
        raw_audios.extend(fa if isinstance(fa, list) else [fa])
    # 2. 杜比全景声专属节点 dash.dolby.audio（通常为 list 或 dict）
    dolby_box = dash.get("dolby")
    if isinstance(dolby_box, dict) and dolby_box.get("audio"):
        da = dolby_box["audio"]
        raw_audios.extend(da if isinstance(da, list) else [da])
    # 3. 常规音轨列表 dash.audio
    if isinstance(dash.get("audio"), list):
        raw_audios.extend(dash["audio"])

    seen_audio_ids: set[int] = set()
    audios: list[dict] = []
    for a in raw_audios:
        if not isinstance(a, dict):
            continue
        urls = extract_stream_urls(a)
        if not urls:
            continue
        aid_code = int(a.get("id") or 0)
        if aid_code in seen_audio_ids:
            continue
        seen_audio_ids.add(aid_code)
        tier_key, label = AUDIO_ID_LABELS.get(aid_code, (f"id_{aid_code}", f"音轨 {aid_code}"))
        audios.append(
            {
                "id": aid_code,
                "quality": tier_key,
                "label": label,
                "codecs": a.get("codecs"),
                "bandwidth": int(a.get("bandwidth") or 0),
                "urls": urls,
            }
        )

    videos.sort(
        key=lambda x: (
            x["qn"],
            {"hevc": 3, "av1": 2, "avc": 1}.get(x["codec"], 0),
            x["bandwidth"],
        ),
        reverse=True,
    )
    audios.sort(
        key=lambda x: (AUDIO_PRIORITY.get(x["id"], 0), x["bandwidth"]),
        reverse=True,
    )

    durls: list[dict] = []
    for d in play_data.get("durl") or []:
        if not isinstance(d, dict):
            continue
        u_list = [d["url"]] if d.get("url") else []
        if isinstance(d.get("backup_url"), list):
            u_list.extend(x for x in d["backup_url"] if isinstance(x, str) and x not in u_list)
        if u_list:
            durls.append({"order": d.get("order"), "size": d.get("size"), "urls": u_list})

    return videos, audios, durls


def select_video_stream(
    videos: list[dict],
    requested_quality: str = "best",
    requested_codec: str = "auto",
    strict: bool = False,
) -> dict:
    if not videos:
        raise BiliError("当前稿件未返回 DASH 视频流")

    codec_order = {"hevc": 3, "av1": 2, "avc": 1}

    if requested_quality == "best":
        pool = videos
    else:
        target_qn = VIDEO_QUALITY_MAP[requested_quality]
        exact = [v for v in videos if v["qn"] == target_qn]
        if exact:
            pool = exact
        elif strict:
            avail = ", ".join(sorted({v["label"] for v in videos}))
            raise BiliError(
                f"严格画质校验未通过：未获取到 {requested_quality}（可用画质：{avail}；请检查是否需要大会员 Cookie）"
            )
        else:
            lower = [v for v in videos if v["qn"] <= target_qn]
            pool = lower if lower else videos

    max_qn = max(v["qn"] for v in pool)
    top_tier = [v for v in pool if v["qn"] == max_qn]

    if requested_codec != "auto":
        codec_matches = [v for v in top_tier if v["codec"] == requested_codec]
        if codec_matches:
            return max(codec_matches, key=lambda x: x["bandwidth"])
        if strict:
            raise BiliError(
                f"严格编码校验未通过：画质 {QN_LABELS.get(max_qn, max_qn)} 下无 {requested_codec} 编码流"
            )
    return max(top_tier, key=lambda x: (codec_order.get(x["codec"], 0), x["bandwidth"]))


def select_audio_stream(
    audios: list[dict],
    requested_quality: str = "hires",
    strict: bool = False,
) -> dict:
    if not audios:
        raise BiliError("当前分 P 未返回可用音轨（可能为无声视频）")
    target_id = AUDIO_QUALITY_MAP[requested_quality]
    exact = [a for a in audios if a["id"] == target_id]
    if exact:
        return exact[0]
    if strict:
        avail = ", ".join(a["quality"] for a in audios)
        raise BiliError(
            f"严格音质校验未通过：未获取到 {requested_quality}（可用音质：{avail}；Hi-Res/杜比需大会员 BILIBILI_COOKIE 且原视频已提供无损轨）"
        )
    # 若请求 hires 但无 30251，优先回退 192k (30280) 标准立体声，避免默认落入多声道杜比导致部分播放器不兼容
    if requested_quality == "hires":
        non_dolby = [a for a in audios if a["id"] != 30250]
        if non_dolby:
            return non_dolby[0]
    return audios[0]


def fetch_view_detail(client: BiliClient, raw_target: str) -> tuple[dict, int | None]:
    parsed = parse_video_target(raw_target, client=client)
    params: dict[str, object] = {}
    if parsed["bvid"]:
        params["bvid"] = parsed["bvid"]
    else:
        params["aid"] = parsed["aid"]
    payload = client.get_api_json("/x/web-interface/view", params=params, wbi=False)
    data = payload.get("data")
    if not isinstance(data, dict):
        raise BiliError("未找到对应稿件信息")
    return data, parsed["url_page"]  # type: ignore[return-value]


def fetch_player_extra(client: BiliClient, bvid: str, cid: int) -> dict[str, object]:
    """查询 /x/player/wbi/v2 获取章节看点 view_points 与 CC/AI 字幕列表。"""
    try:
        payload = client.get_api_json(
            "/x/player/wbi/v2",
            {"bvid": bvid, "cid": cid},
            wbi=True,
            need_buvid=True,
        )
    except BiliError:
        return {"chapters": [], "subtitles": []}

    data = payload.get("data") or {}
    chapters = []
    for vp in data.get("view_points") or []:
        if isinstance(vp, dict) and "from" in vp and "to" in vp:
            chapters.append(
                {
                    "start_s": float(vp["from"]),
                    "end_s": float(vp["to"]),
                    "title": str(vp.get("content") or "").strip(),
                }
            )
    subtitles = []
    sub_box = data.get("subtitle") or {}
    for sub in sub_box.get("subtitles") or []:
        if not isinstance(sub, dict):
            continue
        s_url = str(sub.get("subtitle_url") or "").strip()
        if s_url.startswith("//"):
            s_url = "https:" + s_url
        subtitles.append(
            {
                "id": str(sub.get("id_str") or sub.get("id") or ""),
                "lan": str(sub.get("lan") or ""),
                "lan_doc": str(sub.get("lan_doc") or ""),
                "is_ai": bool(sub.get("ai_type") or str(sub.get("lan") or "").startswith("ai-")),
                "url": s_url or None,
            }
        )
    return {"chapters": chapters, "subtitles": subtitles}


def fetch_playurl(client: BiliClient, bvid: str, cid: int, qn: int = 127) -> dict:
    payload = client.get_api_json(
        "/x/player/wbi/playurl",
        {
            "bvid": bvid,
            "cid": cid,
            "qn": qn,
            "fnval": DASH_FNVAL_FULL,
            "fnver": 0,
            "fourk": 1,
        },
        wbi=True,
        need_buvid=True,
    )
    return payload.get("data") or {}


def bcc_to_srt(body: list[dict]) -> str:
    def fmt_ts(sec: float) -> str:
        ms_total = max(0, round(sec * 1000))
        h, rem = divmod(ms_total, 3_600_000)
        m, rem = divmod(rem, 60_000)
        s, ms = divmod(rem, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    blocks: list[str] = []
    for idx, row in enumerate(body, start=1):
        start = fmt_ts(float(row.get("from") or 0))
        end = fmt_ts(float(row.get("to") or 0))
        content = str(row.get("content") or "").strip()
        if content:
            blocks.append(f"{idx}\n{start} --> {end}\n{content}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def bcc_to_lrc(body: list[dict]) -> str:
    lines: list[str] = []
    for row in body:
        sec = max(0.0, float(row.get("from") or 0))
        cs_total = round(sec * 100)
        m, rem = divmod(cs_total, 6000)
        s, cs = divmod(rem, 100)
        content = str(row.get("content") or "").replace("\n", " ").strip()
        if content:
            lines.append(f"[{m:02d}:{s:02d}.{cs:02d}]{content}")
    return "\n".join(lines) + ("\n" if lines else "")


def save_subtitles_for_page(
    client: BiliClient,
    subtitles: list[dict],
    folder: Path,
    base_name: str,
    lang_filter: str = "all",
    overwrite: bool = False,
) -> list[dict[str, object]]:
    saved: list[dict[str, object]] = []
    for sub in subtitles:
        lan = str(sub.get("lan") or "unknown")
        if lang_filter != "all" and lan != lang_filter:
            continue
        url = sub.get("url")
        if not url:
            continue
        raw = client.fetch_public_bytes(str(url), max_bytes=10_000_000)
        bcc = json.loads(raw.decode("utf-8"))
        body = bcc.get("body") or []
        srt_text = bcc_to_srt(body)
        lrc_text = bcc_to_lrc(body)
        safe_lan = sanitize_filename(lan)
        srt_dest = folder / f"{base_name}.{safe_lan}.srt"
        lrc_dest = folder / f"{base_name}.{safe_lan}.lrc"
        with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
            t_srt = Path(tmp_dir) / "sub.srt"
            t_lrc = Path(tmp_dir) / "sub.lrc"
            t_srt.write_text(srt_text, encoding="utf-8")
            t_lrc.write_text(lrc_text, encoding="utf-8")
            commit_file(t_srt, srt_dest, overwrite=overwrite)
            commit_file(t_lrc, lrc_dest, overwrite=overwrite)
        saved.append(
            {
                "lan": lan,
                "lan_doc": sub.get("lan_doc"),
                "is_ai": sub.get("is_ai"),
                "line_count": len(body),
                "srt_path": str(srt_dest),
                "lrc_path": str(lrc_dest),
            }
        )
    return saved


def build_cover_url(raw_url: str, size: str = "raw") -> str:
    url = raw_url.strip()
    if url.startswith("//"):
        url = "https:" + url
    url = re.sub(r"@\d+w_.*$", "", url)
    if not size or size == "raw":
        return url
    if re.fullmatch(r"[1-9][0-9]{1,3}", size):
        return f"{url}@{size}w_{size}h_1c.jpg"
    match = re.fullmatch(r"([1-9][0-9]{1,3})x([1-9][0-9]{1,3})", size.lower())
    if match:
        return f"{url}@{match.group(1)}w_{match.group(2)}h_1c.jpg"
    raise BiliError("--size 请传 raw、正方形像素（如 1080）或 宽x高（如 1920x1080）")


def save_cover(
    client: BiliClient,
    cover_url: str,
    folder: Path,
    base_name: str,
    size: str = "raw",
    output_file: Path | None = None,
    overwrite: bool = False,
) -> dict[str, object]:
    target_url = build_cover_url(cover_url, size=size)
    raw = client.fetch_public_bytes(target_url, max_bytes=50_000_000)
    with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
        tmp_img = Path(tmp_dir) / "cover.bin"
        tmp_img.write_bytes(raw)
        info = detect_image_info(tmp_img)
        ext = str(info["ext"])
        dest = output_file if output_file else (folder / f"{base_name}.cover.{ext}")
        digest, reused = commit_file(tmp_img, dest, overwrite=overwrite)
    return {
        "path": str(dest),
        "format": ext,
        "width": info["width"],
        "height": info["height"],
        "size_bytes": len(raw),
        "sha256": digest,
        "reused_existing": reused,
        "requested_size": size,
    }


def parse_duration_text(text: str | int | float | None) -> float:
    if isinstance(text, (int, float)):
        return float(text)
    if not text:
        return 0.0
    parts = [p for p in str(text).strip().split(":") if p.isdigit()]
    if len(parts) == 2:
        return float(int(parts[0]) * 60 + int(parts[1]))
    if len(parts) == 3:
        return float(int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2]))
    return 0.0


def strip_em_tags(text: str) -> str:
    return html.unescape(re.sub(r"</?em[^>]*>", "", text or "")).strip()


def cmd_status(client: BiliClient, config: dict[str, object], offline: bool = False) -> dict:
    jar: dict[str, str] = dict(config["cookie_jar"])  # type: ignore[arg-type]
    keys = list(jar.keys())
    result: dict[str, object] = {
        "api_base": config["api_base"],
        "env": config["env_meta"],
        "configured": bool(jar),
        "has_sessdata": "SESSDATA" in jar,
        "has_bili_jct": "bili_jct" in jar,
        "has_buvid3": "buvid3" in jar,
        "cookie_keys": keys,
        "logged_in": None,
        "hires_4k_unlocked": None,
        "account": None,
    }
    if offline:
        return result

    nav = client.get_api_json("/x/web-interface/nav", wbi=False)
    data = nav.get("data") or {}
    logged = bool(data.get("isLogin"))
    vip_active = bool(data.get("vipStatus") == 1)
    result["logged_in"] = logged
    result["hires_4k_unlocked"] = bool(logged and vip_active)
    if logged:
        result["account"] = {
            "uid": str(data.get("mid") or ""),
            "uname": data.get("uname"),
            "vip_active": vip_active,
            "vip_type": data.get("vipType") or 0,
            "vip_label": ((data.get("vip_label") or {}).get("text")) or None,
        }
    return result


def cmd_search(
    client: BiliClient,
    keyword: str,
    order: str = "totalrank",
    page: int = 1,
    limit: int = 15,
    duration_filter: int = 0,
) -> dict:
    if not keyword.strip():
        raise BiliError("搜索关键词不能为空")
    if page < 1 or limit < 1 or limit > 50:
        raise BiliError("--page 须 >= 1，--limit 范围应为 1–50")
    payload = client.get_api_json(
        "/x/web-interface/wbi/search/type",
        {
            "search_type": "video",
            "keyword": keyword.strip(),
            "order": order,
            "page": page,
            "page_size": limit,
            "duration": duration_filter,
        },
        wbi=True,
        need_buvid=True,
    )
    data = payload.get("data") or {}
    items = []
    for row in (data.get("result") or [])[:limit]:
        if not isinstance(row, dict):
            continue
        bvid = str(row.get("bvid") or "")
        pub_ts = row.get("pubdate")
        pub_date = (
            time.strftime("%Y-%m-%d", time.gmtime(pub_ts))
            if isinstance(pub_ts, (int, float)) and pub_ts > 0
            else None
        )
        dur_str = str(row.get("duration") or "")
        items.append(
            {
                "bvid": bvid,
                "aid": row.get("aid"),
                "title": strip_em_tags(str(row.get("title") or "")),
                "author": row.get("author"),
                "mid": str(row.get("mid") or ""),
                "duration": dur_str,
                "duration_s": parse_duration_text(dur_str),
                "play": row.get("play"),
                "favorites": row.get("favorites"),
                "danmaku": row.get("video_review"),
                "pubdate": pub_date,
                "description": strip_em_tags(str(row.get("description") or "")),
                "url": f"https://www.bilibili.com/video/{bvid}" if bvid else row.get("arcurl"),
            }
        )
    return {
        "keyword": keyword.strip(),
        "order": order,
        "page": page,
        "total": data.get("numResults", len(items)),
        "items": items,
    }


def cmd_info(
    client: BiliClient,
    target: str,
    page: int | None = None,
    include_streams: bool = True,
    include_player_meta: bool = True,
) -> dict:
    view, url_page = fetch_view_detail(client, target)
    bvid = str(view.get("bvid") or "")
    aid = view.get("aid")
    pages_raw = view.get("pages") or []
    pages = []
    for p in pages_raw:
        dim = p.get("dimension") or {}
        pages.append(
            {
                "page": int(p.get("page") or 1),
                "cid": int(p.get("cid") or 0),
                "part": str(p.get("part") or ""),
                "duration_s": float(p.get("duration") or 0),
                "width": dim.get("width"),
                "height": dim.get("height"),
            }
        )
    if not pages and view.get("cid"):
        pages.append(
            {
                "page": 1,
                "cid": int(view["cid"]),
                "part": str(view.get("title") or ""),
                "duration_s": float(view.get("duration") or 0),
                "width": None,
                "height": None,
            }
        )

    probe_page = page or url_page or 1
    page_map = {p["page"]: p for p in pages}
    if probe_page not in page_map:
        raise BiliError(f"分 P P{probe_page} 不存在（共 {len(pages)} P）")
    selected_p = page_map[probe_page]

    pub_ts = view.get("pubdate")
    pub_date = (
        time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(pub_ts))
        if isinstance(pub_ts, (int, float)) and pub_ts > 0
        else None
    )
    owner = view.get("owner") or {}
    stat_box = view.get("stat") or {}
    cover_url = str(view.get("pic") or "")
    if cover_url.startswith("//"):
        cover_url = "https:" + cover_url

    result: dict[str, object] = {
        "bvid": bvid,
        "aid": aid,
        "title": view.get("title") or "",
        "description": view.get("desc") or "",
        "copyright": "original" if view.get("copyright") == 1 else "repost",
        "pubdate_utc": pub_date,
        "duration_total_s": float(view.get("duration") or 0),
        "cover_url": cover_url or None,
        "owner": {
            "mid": str(owner.get("mid") or ""),
            "name": owner.get("name") or "",
        },
        "stats": {
            "view": stat_box.get("view"),
            "like": stat_box.get("like"),
            "coin": stat_box.get("coin"),
            "favorite": stat_box.get("favorite"),
            "danmaku": stat_box.get("danmaku"),
            "reply": stat_box.get("reply"),
        },
        "page_count": len(pages),
        "pages": pages,
        "inspected_page": probe_page,
    }

    if include_streams:
        play_data = fetch_playurl(client, bvid=bvid, cid=int(selected_p["cid"]))
        videos, audios, durls = collect_dash_streams(play_data)
        result["streams"] = {
            "has_dash": bool(videos or audios),
            "has_hires_audio": any(a["id"] == 30251 for a in audios),
            "has_dolby_audio": any(a["id"] == 30250 for a in audios),
            "video": [{k: v for k, v in vs.items() if k != "urls"} for vs in videos],
            "audio": [{k: v for k, v in aus.items() if k != "urls"} for aus in audios],
            "legacy_durl_segments": len(durls),
        }

    if include_player_meta:
        extra = fetch_player_extra(client, bvid=bvid, cid=int(selected_p["cid"]))
        result["chapters"] = extra["chapters"]
        result["subtitles"] = [
            {k: v for k, v in s.items() if k != "url"} for s in extra["subtitles"]  # type: ignore[union-attr]
        ]

    return result


def write_ffmetadata(
    meta_path: Path,
    title: str,
    author: str,
    bvid: str,
    chapters: list[dict] | None = None,
) -> None:
    def esc(text: str) -> str:
        return (
            text.replace("\\", "\\\\")
            .replace("=", "\\=")
            .replace(";", "\\;")
            .replace("#", "\\#")
            .replace("\n", " ")
        )

    lines = [
        ";FFMETADATA1",
        f"title={esc(title)}",
        f"artist={esc(author)}",
        f"comment={esc(bvid)}",
    ]
    for ch in chapters or []:
        s_ms = round(float(ch["start_s"]) * 1000)
        e_ms = round(float(ch["end_s"]) * 1000)
        if e_ms > s_ms:
            lines.extend(
                [
                    "[CHAPTER]",
                    "TIMEBASE=1/1000",
                    f"START={s_ms}",
                    f"END={e_ms}",
                    f"title={esc(str(ch.get('title') or ''))}",
                ]
            )
    meta_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def remux_or_mux_streams(
    video_in: Path | None,
    audio_in: Path | None,
    dest_out: Path,
    ffmeta_in: Path | None = None,
    clip_range: tuple[float, float] | None = None,
) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise BiliError("未找到 ffmpeg，请先安装 FFmpeg")

    clip_args: list[str] = []
    if clip_range is not None:
        start_s, end_s = clip_range
        clip_args = ["-ss", f"{start_s:.3f}", "-to", f"{end_s:.3f}"]

    cmd = [ffmpeg, "-v", "error", "-y"]
    input_idx = 0
    v_idx = a_idx = m_idx = None
    if video_in is not None:
        cmd += [*clip_args, "-i", str(video_in)]
        v_idx = input_idx
        input_idx += 1
    if audio_in is not None:
        cmd += [*clip_args, "-i", str(audio_in)]
        a_idx = input_idx
        input_idx += 1
    if ffmeta_in is not None:
        cmd += ["-i", str(ffmeta_in)]
        m_idx = input_idx
        input_idx += 1

    if v_idx is not None:
        cmd += ["-map", f"{v_idx}:v:0"]
    else:
        cmd += ["-vn"]
    if a_idx is not None:
        cmd += ["-map", f"{a_idx}:a:0"]
    else:
        cmd += ["-an"]

    if m_idx is not None:
        cmd += ["-map_metadata", str(m_idx), "-map_chapters", str(m_idx)]

    # 纯音频截取 FLAC 时重编码为无损 FLAC 以确保帧边界精确，其余全部无损流复制
    if v_idx is None and dest_out.suffix.lower() == ".flac" and clip_range is not None:
        cmd += ["-c:a", "flac"]
    else:
        cmd += ["-c", "copy", "-strict", "-2"]

    if dest_out.suffix.lower() in (".mp4", ".m4a"):
        cmd += ["-movflags", "+faststart"]

    cmd.append(str(dest_out))
    try:
        subprocess.run(
            cmd,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=300,
        )
    except subprocess.CalledProcessError as exc:
        err_msg = (exc.stderr or b"").decode("utf-8", "replace").strip().splitlines()
        hint = f"（{err_msg[-1]}）" if err_msg else ""
        raise BiliError(f"FFmpeg 封装失败{hint}") from None


def download_one_page(
    client: BiliClient,
    view: dict,
    page_info: dict,
    total_pages: int,
    multi_selected: bool,
    folder: Path,
    output_file: Path | None = None,
    audio_only: bool = False,
    video_only: bool = False,
    video_quality: str = "best",
    codec: str = "auto",
    audio_quality: str = "hires",
    strict_quality: bool = False,
    container: str = "mp4",
    clip_range: tuple[float, float] | None = None,
    name_template: str | None = None,
    with_cover: bool = False,
    cover_size: str = "raw",
    with_subtitle: bool = False,
    subtitle_lang: str = "all",
    with_chapters: bool = False,
    with_meta_json: bool = False,
    overwrite: bool = False,
) -> dict[str, object]:
    bvid = str(view.get("bvid") or "")
    aid = view.get("aid")
    cid = int(page_info["cid"])
    p_num = int(page_info["page"])
    part_title = str(page_info.get("part") or "")
    main_title = str(view.get("title") or bvid)
    owner_name = str((view.get("owner") or {}).get("name") or "")
    expected_dur = float(page_info.get("duration_s") or view.get("duration") or 0)

    play_data = fetch_playurl(client, bvid=bvid, cid=cid)
    timelength_ms = play_data.get("timelength")
    if isinstance(timelength_ms, (int, float)) and timelength_ms > 0:
        play_dur = timelength_ms / 1000.0
        # 拦截充电专属 / 付费试看残片（如 3 分钟视频仅返回 6 秒或 30 秒试看流）
        if clip_range is None and expected_dur > 15 and abs(play_dur - expected_dur) > 5.0:
            raise BiliError(
                f"返回流时长（{play_dur:.1f}s）与稿件分 P 时长（{expected_dur:.1f}s）不符，可能为充电/付费试看片段"
            )

    videos, audios, durls = collect_dash_streams(play_data)
    chosen_video = None
    chosen_audio = None
    quality_tag = ""

    if videos or audios:
        if not audio_only:
            chosen_video = select_video_stream(
                videos,
                requested_quality=video_quality,
                requested_codec=codec,
                strict=strict_quality,
            )
            quality_tag = f"{chosen_video['qn']}-{chosen_video['codec']}"
        if not video_only:
            chosen_audio = select_audio_stream(
                audios,
                requested_quality=audio_quality,
                strict=strict_quality,
            )
            if audio_only:
                quality_tag = str(chosen_audio["quality"])
    elif durls:
        if strict_quality and (audio_quality == "hires" or video_quality not in ("best", "720p", "480p", "360p")):
            raise BiliError("该旧版稿件仅返回合并 durl 流，无独立 DASH 高规格流")
        if len(durls) > 1:
            raise BiliError("该旧版稿件为多段 FLV 分片，暂不支持自动拼接")
        quality_tag = "legacy"
    else:
        raise BiliError("未能获取到任何可下载的音视频流（可能需要登录或地区受限）")

    default_tpl = "{bvid}-p{page}" if (total_pages > 1 or multi_selected) else "{bvid}"
    base_name = format_basename(
        name_template or default_tpl,
        {
            "bvid": bvid,
            "aid": str(aid or ""),
            "cid": str(cid),
            "page": str(p_num),
            "part": part_title or f"P{p_num}",
            "title": main_title,
            "up": owner_name,
            "quality": quality_tag,
        },
    )

    chapters_list: list[dict] = []
    subtitles_meta: list[dict] = []
    if with_chapters or with_subtitle:
        extra = fetch_player_extra(client, bvid=bvid, cid=cid)
        chapters_list = list(extra["chapters"])  # type: ignore[arg-type]
        subtitles_meta = list(extra["subtitles"])  # type: ignore[arg-type]

    with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
        tmp_root = Path(tmp_dir)
        v_raw_path = None
        a_raw_path = None

        if chosen_video is not None:
            v_raw_path = tmp_root / "video.m4s"
            client.download_stream_candidates(chosen_video["urls"], v_raw_path)

        if chosen_audio is not None:
            a_raw_path = tmp_root / "audio.m4s"
            client.download_stream_candidates(chosen_audio["urls"], a_raw_path)

        if chosen_video is None and chosen_audio is None and durls:
            legacy_raw = tmp_root / "legacy.media"
            client.download_stream_candidates(durls[0]["urls"], legacy_raw)
            if audio_only:
                a_raw_path = legacy_raw
            else:
                v_raw_path = legacy_raw
                a_raw_path = legacy_raw if not video_only else None

        if audio_only:
            assert a_raw_path is not None
            raw_probe = probe_media_file(a_raw_path, verify_decode=False)
            a_ext = str((raw_probe.get("audio") or {}).get("ext") or "")
            if not a_ext:
                a_ext = "flac" if (chosen_audio and chosen_audio["id"] == 30251) else "m4a"
            final_ext = a_ext
        else:
            final_ext = container

        ffmeta_path = tmp_root / "meta.ffmeta"
        display_title = f"{main_title} - {part_title}" if (total_pages > 1 and part_title) else main_title
        write_ffmetadata(
            ffmeta_path,
            title=display_title,
            author=owner_name,
            bvid=bvid,
            chapters=chapters_list if with_chapters else None,
        )

        staged_out = tmp_root / f"staged.{final_ext}"
        if v_raw_path is not None and a_raw_path == v_raw_path:
            remux_or_mux_streams(v_raw_path, v_raw_path, staged_out, ffmeta_in=ffmeta_path, clip_range=clip_range)
        else:
            remux_or_mux_streams(v_raw_path, a_raw_path, staged_out, ffmeta_in=ffmeta_path, clip_range=clip_range)

        media_probe = probe_media_file(staged_out, verify_decode=True)
        actual_dur = media_probe.get("duration_s")
        target_dur = (clip_range[1] - clip_range[0]) if clip_range else expected_dur
        if (
            target_dur > 0
            and isinstance(actual_dur, (int, float))
            and abs(actual_dur - target_dur) > (3.5 if clip_range else 3.0)
        ):
            raise BiliError(
                f"封装后媒体实际时长（{actual_dur:.2f}s）与预期时长（{target_dur:.2f}s）偏差过大，已中止入库"
            )

        dest = output_file if output_file else (folder / f"{base_name}.{final_ext}")
        digest, reused = commit_file(staged_out, dest, overwrite=overwrite)
        final_size = dest.stat().st_size

    cover_res = None
    if with_cover and view.get("pic"):
        cover_res = save_cover(
            client,
            str(view["pic"]),
            folder=folder,
            base_name=base_name,
            size=cover_size,
            overwrite=overwrite,
        )

    sub_res = None
    if with_subtitle:
        sub_res = save_subtitles_for_page(
            client,
            subtitles=subtitles_meta,
            folder=folder,
            base_name=base_name,
            lang_filter=subtitle_lang,
            overwrite=overwrite,
        )

    chapters_json_path = None
    if with_chapters and chapters_list:
        ch_dest = folder / f"{base_name}.chapters.json"
        with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
            t_ch = Path(tmp_dir) / "chapters.json"
            t_ch.write_text(json.dumps(chapters_list, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            commit_file(t_ch, ch_dest, overwrite=True)
        chapters_json_path = str(ch_dest)

    record: dict[str, object] = {
        "bvid": bvid,
        "aid": aid,
        "cid": cid,
        "page": p_num,
        "part": part_title,
        "title": main_title,
        "owner": {"mid": str((view.get("owner") or {}).get("mid") or ""), "name": owner_name},
        "mode": "audio_only" if audio_only else ("video_only" if video_only else "av_mux"),
        "clip": {"start_s": clip_range[0], "end_s": clip_range[1]} if clip_range else None,
        "selected_video": (
            {k: v for k, v in chosen_video.items() if k != "urls"} if chosen_video else None
        ),
        "selected_audio": (
            {k: v for k, v in chosen_audio.items() if k != "urls"} if chosen_audio else None
        ),
        "path": str(dest),
        "size_bytes": final_size,
        "sha256": digest,
        "reused_existing": reused,
        "probe": media_probe,
        "cover": cover_res,
        "subtitles": sub_res,
        "chapters_json_path": chapters_json_path,
    }

    if with_meta_json:
        meta_dest = folder / f"{base_name}.meta.json"
        full_record = dict(record, description=view.get("desc") or "")
        with tempfile.TemporaryDirectory(dir=folder) as tmp_dir:
            t_meta = Path(tmp_dir) / "meta.json"
            t_meta.write_text(json.dumps(full_record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            commit_file(t_meta, meta_dest, overwrite=True)
        record["meta_json_path"] = str(meta_dest)

    return record


def cmd_download(
    client: BiliClient,
    target: str,
    page: int | None = None,
    pages_spec: str | None = None,
    audio_only: bool = False,
    video_only: bool = False,
    video_quality: str = "best",
    codec: str = "auto",
    audio_quality: str = "hires",
    strict_quality: bool = False,
    container: str = "mp4",
    clip: str | None = None,
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
    output: str | None = None,
    name_template: str | None = None,
    with_cover: bool = False,
    cover_size: str = "raw",
    with_subtitle: bool = False,
    subtitle_lang: str = "all",
    with_chapters: bool = False,
    with_meta_json: bool = False,
    overwrite: bool = False,
) -> dict:
    if audio_only and video_only:
        raise BiliError("--audio-only 与 --video-only 不能同时指定")
    if page is not None and pages_spec is not None:
        raise BiliError("--page 与 --pages 请只指定其中一个")

    clip_range = parse_clip_range(clip)
    view, url_page = fetch_view_detail(client, target)
    pages_raw = view.get("pages") or []
    pages = [
        {
            "page": int(p.get("page") or 1),
            "cid": int(p.get("cid") or 0),
            "part": str(p.get("part") or ""),
            "duration_s": float(p.get("duration") or 0),
        }
        for p in pages_raw
    ]
    if not pages and view.get("cid"):
        pages = [
            {
                "page": 1,
                "cid": int(view["cid"]),
                "part": str(view.get("title") or ""),
                "duration_s": float(view.get("duration") or 0),
            }
        ]

    spec = str(page) if page is not None else pages_spec
    selected_nums = parse_pages_spec(spec, total_pages=len(pages), default_page=url_page or 1)
    if output and len(selected_nums) > 1:
        raise BiliError("下载多个分 P 时不能共用单一 -o 文件路径，请改用 --work 或 --out-dir")

    out_file = Path(output).expanduser().resolve() if output else None
    if out_file:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        folder = out_file.parent
    else:
        folder = resolve_output_dir(work=work, workspace=workspace, out_dir=out_dir)

    page_map = {p["page"]: p for p in pages}
    results = [
        download_one_page(
            client,
            view=view,
            page_info=page_map[num],
            total_pages=len(pages),
            multi_selected=len(selected_nums) > 1,
            folder=folder,
            output_file=out_file,
            audio_only=audio_only,
            video_only=video_only,
            video_quality=video_quality,
            codec=codec,
            audio_quality=audio_quality,
            strict_quality=strict_quality,
            container=container,
            clip_range=clip_range,
            name_template=name_template,
            with_cover=with_cover and (idx == 0),
            cover_size=cover_size,
            with_subtitle=with_subtitle,
            subtitle_lang=subtitle_lang,
            with_chapters=with_chapters,
            with_meta_json=with_meta_json,
            overwrite=overwrite,
        )
        for idx, num in enumerate(selected_nums)
    ]
    return results[0] if len(results) == 1 else {"downloads": results}


def cmd_cover(
    client: BiliClient,
    target: str,
    size: str = "raw",
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
    output: str | None = None,
    name_template: str | None = None,
    overwrite: bool = False,
) -> dict:
    view, _ = fetch_view_detail(client, target)
    bvid = str(view.get("bvid") or "")
    cover_url = view.get("pic")
    if not cover_url:
        raise BiliError("该稿件未提供封面图片链接")
    out_file = Path(output).expanduser().resolve() if output else None
    if out_file:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        folder = out_file.parent
    else:
        folder = resolve_output_dir(work=work, workspace=workspace, out_dir=out_dir)
    base_name = format_basename(
        name_template or "{bvid}",
        {
            "bvid": bvid,
            "aid": str(view.get("aid") or ""),
            "cid": str(view.get("cid") or ""),
            "page": "1",
            "part": "P1",
            "title": str(view.get("title") or bvid),
            "up": str((view.get("owner") or {}).get("name") or ""),
            "quality": size,
        },
    )
    saved = save_cover(
        client,
        str(cover_url),
        folder=folder,
        base_name=base_name,
        size=size,
        output_file=out_file,
        overwrite=overwrite,
    )
    return {"bvid": bvid, "title": view.get("title"), "cover": saved}


def cmd_subtitle(
    client: BiliClient,
    target: str,
    page: int | None = None,
    lang: str = "all",
    work: str | None = None,
    workspace: str | None = None,
    out_dir: str | None = None,
    name_template: str | None = None,
    overwrite: bool = False,
) -> dict:
    view, url_page = fetch_view_detail(client, target)
    bvid = str(view.get("bvid") or "")
    pages = view.get("pages") or [{"page": 1, "cid": view.get("cid"), "part": ""}]
    p_num = page or url_page or 1
    page_map = {int(p.get("page") or 1): p for p in pages}
    if p_num not in page_map:
        raise BiliError(f"分 P P{p_num} 不存在")
    p_info = page_map[p_num]
    cid = int(p_info["cid"])

    extra = fetch_player_extra(client, bvid=bvid, cid=cid)
    subs: list[dict] = list(extra["subtitles"])  # type: ignore[arg-type]
    if not any((work, workspace, out_dir)):
        return {
            "bvid": bvid,
            "page": p_num,
            "cid": cid,
            "available": [{k: v for k, v in s.items() if k != "url"} for s in subs],
        }

    folder = resolve_output_dir(work=work, workspace=workspace, out_dir=out_dir)
    default_tpl = "{bvid}-p{page}" if len(pages) > 1 else "{bvid}"
    base_name = format_basename(
        name_template or default_tpl,
        {
            "bvid": bvid,
            "aid": str(view.get("aid") or ""),
            "cid": str(cid),
            "page": str(p_num),
            "part": str(p_info.get("part") or f"P{p_num}"),
            "title": str(view.get("title") or bvid),
            "up": str((view.get("owner") or {}).get("name") or ""),
            "quality": "sub",
        },
    )
    saved = save_subtitles_for_page(
        client, subtitles=subs, folder=folder, base_name=base_name, lang_filter=lang, overwrite=overwrite
    )
    return {"bvid": bvid, "page": p_num, "cid": cid, "saved": saved}


def cmd_probe(source: str, verify_decode: bool = False) -> dict:
    path = Path(source).expanduser().resolve(strict=True)
    info = probe_media_file(path, verify_decode=verify_decode)
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        **info,
    }


class _CliParser(argparse.ArgumentParser):
    def error(self, message: str):
        raise BiliError(f"命令行参数无效：{message}")


def add_destination_args(sub: argparse.ArgumentParser, allow_single_output: bool = True) -> None:
    sub.add_argument("--work", help="REM 作品目录名（如 ripples-of-past-reverie），写入 works/<作品>/music/local/")
    sub.add_argument("--workspace", help="REM 作品路径（如 works/ripples-of-past-reverie）")
    sub.add_argument("--out-dir", help="自定义输出目录")
    if allow_single_output:
        sub.add_argument("-o", "--output", help="单文件输出完整路径")
    sub.add_argument(
        "--name",
        dest="name_template",
        help="文件名模板（不含扩展名，支持 {bvid} {aid} {cid} {page} {part} {title} {up} {quality}）",
    )
    sub.add_argument("--overwrite", action="store_true", help="目标已存在不同内容时允许覆盖")


def build_parser() -> _CliParser:
    parser = _CliParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--env", type=Path, help="指定 .env 文件路径（默认仓库根目录 .env）")
    parser.add_argument("--api-base", help=argparse.SUPPRESS)
    parser.add_argument("--timeout", type=float, default=15.0, help="API 请求超时秒数（默认 15）")

    commands = parser.add_subparsers(dest="command", required=True)

    p_status = commands.add_parser("status", help="检查 .env BILIBILI_COOKIE 配置、登录与大会员状态", allow_abbrev=False)
    p_status.add_argument("--offline", action="store_true", help="仅检查本地 .env，不访问 B 站接口")

    p_search = commands.add_parser("search", help="搜索 B 站视频", allow_abbrev=False)
    p_search.add_argument("keyword", help="搜索关键词")
    p_search.add_argument("--order", choices=SEARCH_ORDERS, default="totalrank", help="排序方式（默认 totalrank）")
    p_search.add_argument("--page", type=int, default=1)
    p_search.add_argument("--limit", type=int, default=15)
    p_search.add_argument("--duration", dest="duration_filter", type=int, choices=(0, 1, 2, 3, 4), default=0)

    p_info = commands.add_parser("info", aliases=["metadata"], help="查看稿件简介、全部分 P、章节、字幕与可用音视频流", allow_abbrev=False)
    p_info.add_argument("target", help="BV 号、av 号或视频链接")
    p_info.add_argument("--page", type=int, help="探测流规格的分 P 编号（默认 P1 或链接中的 ?p=）")
    p_info.add_argument("--no-streams", dest="include_streams", action="store_false", help="跳过 DASH 流规格探测")
    p_info.add_argument("--no-player-meta", dest="include_player_meta", action="store_false", help="跳过章节看点与字幕列表查询")

    p_dl = commands.add_parser("download", help="下载 B 站纯音频（含 Hi-Res FLAC）或音视频无损混流", allow_abbrev=False)
    p_dl.add_argument("target", help="BV 号、av 号或视频链接")
    p_dl.add_argument("--page", type=int, help="指定单个分 P 编号（如 1）")
    p_dl.add_argument("--pages", dest="pages_spec", help="批量分 P（如 1,3 或 1-4 或 all）")
    p_dl.add_argument("-A", "--audio-only", action="store_true", help="仅下载音轨（默认优先 Hi-Res FLAC -> 192K M4A）")
    p_dl.add_argument("--video-only", action="store_true", help="仅下载无声视频流")
    p_dl.add_argument(
        "-q",
        "--video-quality",
        choices=("best", *VIDEO_QUALITY_MAP.keys()),
        default="best",
        help="目标视频画质（默认 best）",
    )
    p_dl.add_argument("--codec", choices=("auto", "hevc", "avc", "av1"), default="auto", help="视频编码偏好（默认 auto）")
    p_dl.add_argument(
        "--audio-quality",
        choices=tuple(AUDIO_QUALITY_MAP.keys()),
        default="hires",
        help="目标音质档位（默认 hires）",
    )
    p_dl.add_argument("--strict-quality", action="store_true", help="未获取到所请求的画质/音质/编码时立即报错退出")
    p_dl.add_argument("--container", choices=("mp4", "mkv"), default="mp4", help="视频封装容器（默认 mp4）")
    p_dl.add_argument("--clip", help="截取时间范围（如 12-35 或 01:10-01:45）")
    p_dl.add_argument("--cover", dest="with_cover", action="store_true", help="同步下载高清视频封面")
    p_dl.add_argument("--cover-size", default="raw", help="封面尺寸（默认 raw 原图，或如 1920x1080）")
    p_dl.add_argument("--subtitle", dest="with_subtitle", action="store_true", help="同步下载 CC/AI 字幕并导出 .srt 与 .lrc")
    p_dl.add_argument("--subtitle-lang", default="all", help="字幕语言过滤（默认 all，或如 zh-CN）")
    p_dl.add_argument("--chapters", dest="with_chapters", action="store_true", help="将 B 站章节看点写入媒体并导出 .chapters.json")
    p_dl.add_argument("--meta-json", dest="with_meta_json", action="store_true", help="同步保存含完整简介与流核验的 .meta.json")
    add_destination_args(p_dl, allow_single_output=True)

    p_cover = commands.add_parser("cover", help="单独下载稿件高清封面原图", allow_abbrev=False)
    p_cover.add_argument("target", help="BV 号、av 号或视频链接")
    p_cover.add_argument("--size", default="raw", help="raw 原图（默认）或如 1920x1080")
    add_destination_args(p_cover, allow_single_output=True)

    p_sub = commands.add_parser("subtitle", help="查询或下载稿件 CC/AI 字幕（导出 .srt 与 .lrc）", allow_abbrev=False)
    p_sub.add_argument("target", help="BV 号、av 号或视频链接")
    p_sub.add_argument("--page", type=int, help="分 P 编号（默认 P1 或链接 ?p=）")
    p_sub.add_argument("--lang", default="all", help="语言过滤（默认 all）")
    p_sub.add_argument("--work", help="保存至 works/<作品>/music/local/")
    p_sub.add_argument("--workspace", help="保存至指定作品路径下的 music/local/")
    p_sub.add_argument("--out-dir", help="保存至自定义目录（未指定目录时仅列出可用字幕）")
    p_sub.add_argument("--name", dest="name_template", help="字幕文件基名模板")
    p_sub.add_argument("--overwrite", action="store_true", help="允许覆盖已有字幕文件")

    p_probe = commands.add_parser("probe", help="使用 ffprobe 检查本地音视频分辨率、帧率、音频位深与 Hi-Res 达标状态", allow_abbrev=False)
    p_probe.add_argument("source", help="本地音视频文件路径")
    p_probe.add_argument("--verify-decode", action="store_true", help="额外运行 ffmpeg 解码完整性校验")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        ns = parser.parse_args(argv)
        cmd = ns.command
        if cmd == "probe":
            out = cmd_probe(ns.source, verify_decode=ns.verify_decode)
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return 0

        cfg = load_runtime_config(env_path=ns.env, api_base_override=ns.api_base)
        client = BiliClient(
            api_base=str(cfg["api_base"]),
            cookie_jar=dict(cfg["cookie_jar"]),  # type: ignore[arg-type]
            timeout=ns.timeout,
        )

        if cmd == "status":
            out = cmd_status(client, cfg, offline=ns.offline)
        elif cmd == "search":
            out = cmd_search(
                client,
                keyword=ns.keyword,
                order=ns.order,
                page=ns.page,
                limit=ns.limit,
                duration_filter=ns.duration_filter,
            )
        elif cmd in ("info", "metadata"):
            out = cmd_info(
                client,
                target=ns.target,
                page=ns.page,
                include_streams=ns.include_streams,
                include_player_meta=ns.include_player_meta,
            )
        elif cmd == "download":
            out = cmd_download(
                client,
                target=ns.target,
                page=ns.page,
                pages_spec=ns.pages_spec,
                audio_only=ns.audio_only,
                video_only=ns.video_only,
                video_quality=ns.video_quality,
                codec=ns.codec,
                audio_quality=ns.audio_quality,
                strict_quality=ns.strict_quality,
                container=ns.container,
                clip=ns.clip,
                work=ns.work,
                workspace=ns.workspace,
                out_dir=ns.out_dir,
                output=ns.output,
                name_template=ns.name_template,
                with_cover=ns.with_cover,
                cover_size=ns.cover_size,
                with_subtitle=ns.with_subtitle,
                subtitle_lang=ns.subtitle_lang,
                with_chapters=ns.with_chapters,
                with_meta_json=ns.with_meta_json,
                overwrite=ns.overwrite,
            )
        elif cmd == "cover":
            out = cmd_cover(
                client,
                target=ns.target,
                size=ns.size,
                work=ns.work,
                workspace=ns.workspace,
                out_dir=ns.out_dir,
                output=ns.output,
                name_template=ns.name_template,
                overwrite=ns.overwrite,
            )
        elif cmd == "subtitle":
            out = cmd_subtitle(
                client,
                target=ns.target,
                page=ns.page,
                lang=ns.lang,
                work=ns.work,
                workspace=ns.workspace,
                out_dir=ns.out_dir,
                name_template=ns.name_template,
                overwrite=ns.overwrite,
            )
        else:
            raise BiliError(f"未知命令：{cmd}")

        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        if isinstance(exc, BiliError):
            message = str(exc)
        else:
            message = "操作失败，请检查 B 站接口响应、本地文件权限或 FFmpeg 环境"
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
