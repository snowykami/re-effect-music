"""rem-music-download 单元测试（基于本地模拟 HTTP 服务与真实音频/图片校验）。"""

from __future__ import annotations

import contextlib
import http.server
import io
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
import urllib.parse
from unittest.mock import patch
import zlib

import ncm


def make_png_bytes(width: int = 64, height: int = 64) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw_rows = b"".join(b"\x00" + b"\x20\x40\x80" * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw_rows))
        + chunk(b"IEND", b"")
    )


def make_flac_bytes(tmp_dir: Path, duration_s: float = 2.0, sample_rate: int = 48000, sample_fmt: str = "s32") -> bytes:
    out = tmp_dir / "fixture.flac"
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=440:sample_rate={sample_rate}:duration={duration_s}",
        "-ac",
        "2",
        "-sample_fmt",
        sample_fmt,
    ]
    if sample_fmt == "s32":
        cmd += ["-bits_per_raw_sample", "24"]
    cmd.append(str(out))
    subprocess.run(cmd, check=True)
    return out.read_bytes()


class _MockNcmHandler(http.server.BaseHTTPRequestHandler):
    state: dict = {}

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        params = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
        cookie = self.headers.get("Cookie", "")
        self.state["requests"].append((parsed.path, params, cookie))

        if parsed.path == "/login/status":
            if "MUSIC_U=secret_vip_token" in cookie and "; __csrf=csrf123" in cookie:
                payload = {
                    "data": {
                        "code": 200,
                        "account": {"id": 9527, "vipType": 11, "anonimousUser": False},
                        "profile": {"nickname": "Snowykami", "vipType": 11},
                    }
                }
            else:
                payload = {
                    "data": {
                        "code": 200,
                        "account": {"id": 1000, "anonimousUser": True},
                        "profile": None,
                    }
                }
            return self._send_json(payload)

        if parsed.path == "/cloudsearch":
            payload = {
                "code": 200,
                "result": {
                    "songCount": 1,
                    "songs": [
                        {
                            "id": 3316968660,
                            "name": "昔涟",
                            "alia": ["崩坏：星穹铁道动画短片单曲"],
                            "ar": [{"id": 1, "name": "张韶涵"}, {"id": 2, "name": "HOYO-MiX"}],
                            "al": {
                                "id": 9988,
                                "name": "昔涟",
                                "picUrl": f"{self.state['base_url']}/cdn/cover.png",
                            },
                            "dt": 2000,
                            "fee": 1,
                            "hr": {"br": 1650000, "size": 400000, "sr": 48000},
                            "sq": {"br": 920000, "size": 220000, "sr": 48000},
                            "privilege": {
                                "id": 3316968660,
                                "maxBrLevel": "hires",
                                "playMaxBrLevel": "hires",
                                "downloadMaxBrLevel": "hires",
                            },
                        }
                    ],
                },
            }
            return self._send_json(payload)

        if parsed.path == "/song/detail":
            payload = {
                "code": 200,
                "songs": [
                    {
                        "id": 3316968660,
                        "name": "昔涟",
                        "alia": ["Cyrene"],
                        "tns": ["Ripples of Past Reverie"],
                        "no": 1,
                        "cd": "01",
                        "ar": [{"id": 1, "name": "张韶涵"}, {"id": 2, "name": "HOYO-MiX"}],
                        "al": {
                            "id": 9988,
                            "name": "昔涟 OST",
                            "picUrl": f"{self.state['base_url']}/cdn/cover.png",
                        },
                        "dt": 2000,
                        "fee": 1,
                        "mv": 0,
                        "publishTime": 1735689600000,
                        "hr": {"br": 1650000, "size": 412345, "sr": 48000},
                        "sq": {"br": 920000, "size": 220000, "sr": 48000},
                        "h": {"br": 320000, "size": 80000, "sr": 44100},
                    }
                ],
                "privileges": [
                    {
                        "id": 3316968660,
                        "maxBrLevel": "hires",
                        "playMaxBrLevel": "hires",
                        "downloadMaxBrLevel": "hires",
                    }
                ],
            }
            return self._send_json(payload)

        if parsed.path == "/song/music/detail":
            payload = {
                "code": 200,
                "data": {
                    "songId": 3316968660,
                    "hr": {"br": 1650000, "size": 412345, "sr": 48000},
                    "sq": {"br": 920000, "size": 220000, "sr": 48000},
                    "h": {"br": 320000, "size": 80000, "sr": 44100},
                },
            }
            return self._send_json(payload)

        if parsed.path == "/song/chorus":
            return self._send_json(
                {"code": 200, "chorus": [{"startTime": 50667, "endTime": 88000}]}
            )

        if parsed.path == "/song/url/v1":
            is_trial = self.state.get("force_trial", False)
            actual_level = self.state.get("actual_level", params.get("level", "hires"))
            return self._send_json(
                {
                    "code": 200,
                    "data": [
                        {
                            "id": 3316968660,
                            "url": f"{self.state['base_url']}/cdn/audio.flac",
                            "type": "flac",
                            "encodeType": "flac",
                            "level": actual_level,
                            "sr": 48000,
                            "br": 1650000,
                            "freeTrialInfo": {"start": 0, "end": 30} if is_trial else None,
                        }
                    ],
                }
            )

        if parsed.path == "/song/download/url/v1":
            return self._send_json({"code": 200, "data": {"id": 3316968660, "url": None, "code": -110}})

        if parsed.path == "/lyric/new":
            return self._send_json(
                {
                    "code": 200,
                    "lrc": {"lyric": "[00:00.00]光\n"},
                    "yrc": {"lyric": "[0,1000](0,500,0)光\n"},
                    "tlyric": {"lyric": "[00:00.00]Light\n"},
                }
            )

        if parsed.path == "/song/dynamic/cover":
            return self._send_json({"code": 200, "data": {"videoPlayUrl": None}})

        if parsed.path == "/album":
            return self._send_json(
                {
                    "code": 200,
                    "album": {
                        "id": 9988,
                        "name": "昔涟 OST",
                        "artists": [{"name": "HOYO-MiX"}],
                        "company": "米哈游",
                        "publishTime": 1735689600000,
                        "picUrl": f"{self.state['base_url']}/cdn/cover.png",
                        "description": "测试专辑",
                    },
                    "songs": [
                        {
                            "id": 3316968660,
                            "name": "昔涟",
                            "ar": [{"name": "张韶涵"}],
                            "al": {"id": 9988, "name": "昔涟 OST"},
                            "dt": 2000,
                            "fee": 1,
                        }
                    ],
                }
            )

        if parsed.path == "/cdn/audio.flac":
            # 媒体 CDN 请求绝不能携带 Cookie
            if cookie:
                self.send_response(403)
                self.end_headers()
                return
            return self._send_bytes(self.state["flac_bytes"], "audio/flac")

        if parsed.path == "/cdn/cover.png":
            if cookie:
                self.send_response(403)
                self.end_headers()
                return
            return self._send_bytes(self.state["png_bytes"], "image/png")

        self.send_response(404)
        self.end_headers()

    def _send_json(self, data: dict):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, data: bytes, content_type: str):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class NcmDownloadSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._fixture_dir = TemporaryDirectory()
        fix_path = Path(cls._fixture_dir.name)
        cls.flac_bytes = make_flac_bytes(fix_path, duration_s=2.0, sample_rate=48000, sample_fmt="s32")
        cls.png_bytes = make_png_bytes(120, 120)

    @classmethod
    def tearDownClass(cls):
        cls._fixture_dir.cleanup()

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.works = self.root / "works"
        (self.works / "demo").mkdir(parents=True)
        self.env_file = self.root / ".env"
        self.env_file.touch(mode=0o600)
        # 故意测试紧凑无空格分号，验证 normalize_cookie 会规范为 '; ' 兼容 server.js
        self.env_file.write_text(
            "NCM_COOKIE='MUSIC_U=secret_vip_token;__csrf=csrf123'\n",
            encoding="utf-8",
        )

        _MockNcmHandler.state = {
            "requests": [],
            "flac_bytes": self.flac_bytes,
            "png_bytes": self.png_bytes,
            "force_trial": False,
            "actual_level": "hires",
        }
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockNcmHandler)
        port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}"
        _MockNcmHandler.state["base_url"] = self.base_url
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

        patcher = patch.multiple(ncm, ROOT=self.root, WORKS=self.works, ENV_PATH=self.env_file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def make_client(self) -> tuple[ncm.NcmClient, dict]:
        cfg = ncm.load_runtime_config(env_path=self.env_file, api_url_override=self.base_url)
        client = ncm.NcmClient(
            api_url=str(cfg["api_url"]),
            cookie=str(cfg["cookie"]),
            allow_loopback_media=True,
        )
        return client, cfg

    def test_status_and_anonymous_detection(self):
        client, cfg = self.make_client()
        st = ncm.cmd_status(client, cfg)
        self.assertTrue(st["configured"])
        self.assertTrue(st["has_music_u"])
        self.assertTrue(st["logged_in"])
        self.assertEqual(st["account"]["nickname"], "Snowykami")

        # 清空 Cookie 时服务端返回 anonimousUser=True，客户端必须识别为未登录
        self.env_file.write_text("NCM_COOKIE=\n", encoding="utf-8")
        client2, cfg2 = self.make_client()
        st2 = ncm.cmd_status(client2, cfg2)
        self.assertFalse(st2["configured"])
        self.assertFalse(st2["logged_in"])

    def test_search_metadata_and_album(self):
        client, _ = self.make_client()
        sr = ncm.cmd_search(client, "昔涟", search_type="song", limit=5)
        self.assertEqual(sr["total"], 1)
        self.assertEqual(sr["items"][0]["id"], "3316968660")
        self.assertTrue(sr["items"][0]["has_hires"])

        meta = ncm.cmd_metadata(
            client,
            ["https://music.163.com/#/song?id=3316968660"],
            include_chorus=True,
        )
        self.assertEqual(meta["title"], "昔涟")
        self.assertEqual(meta["qualities"][0]["level"], "hires")
        self.assertEqual(meta["chorus"][0]["start_s"], 50.667)

        alb = ncm.cmd_album(client, "9988")
        self.assertEqual(alb["name"], "昔涟 OST")
        self.assertEqual(alb["track_count"], 1)

    def test_download_hires_with_cover_lyric_and_cookie_isolation(self):
        client, _ = self.make_client()
        res = ncm.cmd_download(
            client,
            ["https://music.163.com/#/song?id=3316968660"],
            work="demo",
            level="hires",
            strict_level=True,
            expected_title="昔涟",
            with_cover=True,
            with_lyric=True,
            with_meta_json=True,
        )
        self.assertEqual(res["actual_level"], "hires")
        self.assertTrue(res["audio"]["lossless_codec"])
        self.assertTrue(res["audio"]["bili_hires_ready"])
        self.assertEqual(res["audio"]["sample_rate"], 48000)
        self.assertEqual(res["audio"]["bit_depth"], 24)
        self.assertTrue(Path(res["path"]).is_file())
        self.assertEqual(res["cover"]["width"], 120)
        self.assertIn("yrc", res["lyric"])
        self.assertTrue(Path(res["meta_json_path"]).is_file())

        # 确认 CDN 请求未携带任何 Cookie（否则 Mock CDN 返回 403）
        cdn_reqs = [r for r in _MockNcmHandler.state["requests"] if r[0].startswith("/cdn/")]
        self.assertEqual(len(cdn_reqs), 2)
        for _, _, sent_cookie in cdn_reqs:
            self.assertEqual(sent_cookie, "")

        # 重复下载相同内容应直接复用
        res_again = ncm.cmd_download(client, ["3316968660"], work="demo")
        self.assertTrue(res_again["reused_existing"])

    def test_reject_trial_and_strict_level_mismatch(self):
        client, _ = self.make_client()
        _MockNcmHandler.state["force_trial"] = True
        with self.assertRaisesRegex(ncm.NcmError, "试听片段"):
            ncm.cmd_download(client, ["3316968660"], work="demo")

        _MockNcmHandler.state["force_trial"] = False
        _MockNcmHandler.state["actual_level"] = "exhigh"
        with self.assertRaisesRegex(ncm.NcmError, "严格音质校验"):
            ncm.cmd_download(client, ["3316968660"], work="demo", level="hires", strict_level=True)

    def test_no_secret_echo_on_unexpected_error(self):
        err = io.StringIO()
        with (
            patch("ncm.cmd_status", side_effect=RuntimeError("secret_vip_token")),
            contextlib.redirect_stderr(err),
        ):
            code = ncm.main(["--api-url", self.base_url, "status"])
        self.assertEqual(code, 1)
        self.assertNotIn("secret_vip_token", err.getvalue())


if __name__ == "__main__":
    unittest.main()
