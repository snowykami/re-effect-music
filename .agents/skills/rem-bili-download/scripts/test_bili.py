"""rem-bili-download 单元测试（WBI 签名向量、DASH Hi-Res FLAC/视频混流、多 P、字幕章节与凭据隔离）。"""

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

import bili

TEST_IMG_KEY = "7cd084941338484aae1ad9425b84077c"
TEST_SUB_KEY = "4932caff0ff746eab6f01bf08b70ac45"


def make_png_bytes(width: int = 160, height: int = 90) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    rows = b"".join(b"\x00" + b"\x10\x50\x90" * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def make_video_m4s(tmp_dir: Path, duration_s: float = 2.0) -> bytes:
    out = tmp_dir / "video.m4s"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=navy:s=640x360:r=30:d={duration_s}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "frag_keyframe+empty_moov+default_base_moof",
            "-f",
            "mp4",
            str(out),
        ],
        check=True,
    )
    return out.read_bytes()


def make_hires_flac_bytes(tmp_dir: Path, duration_s: float = 2.0) -> bytes:
    out = tmp_dir / "audio.flac"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=523.25:sample_rate=48000:duration={duration_s}",
            "-ac",
            "2",
            "-sample_fmt",
            "s32",
            "-bits_per_raw_sample",
            "24",
            "-c:a",
            "flac",
            str(out),
        ],
        check=True,
    )
    return out.read_bytes()


def make_aac_m4s(tmp_dir: Path, duration_s: float = 2.0) -> bytes:
    out = tmp_dir / "audio_aac.m4s"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:sample_rate=48000:duration={duration_s}",
            "-ac",
            "2",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "frag_keyframe+empty_moov+default_base_moof",
            "-f",
            "mp4",
            str(out),
        ],
        check=True,
    )
    return out.read_bytes()


class _MockBiliHandler(http.server.BaseHTTPRequestHandler):
    state: dict = {}

    def log_message(self, fmt, *args):
        return

    def _verify_wbi(self, params: dict[str, str]) -> bool:
        if "w_rid" not in params or "wts" not in params:
            return False
        got_rid = params["w_rid"]
        ts = int(params["wts"])
        raw = {k: v for k, v in params.items() if k not in ("w_rid", "wts")}
        expected = bili.sign_wbi_params(raw, TEST_IMG_KEY, TEST_SUB_KEY, now_ts=ts)
        return expected["w_rid"] == got_rid

    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        params = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
        cookie = self.headers.get("Cookie", "")
        referer = self.headers.get("Referer", "")
        self.state["requests"].append((parsed.path, params, cookie, referer))
        base = self.state["base_url"]

        if parsed.path == "/x/web-interface/nav":
            logged = "SESSDATA=vip_sess_token" in cookie
            return self._send_json(
                {
                    "code": 0 if logged else -101,
                    "data": {
                        "isLogin": logged,
                        "mid": 88888 if logged else 0,
                        "uname": "Snowykami" if logged else "",
                        "vipStatus": 1 if logged else 0,
                        "vipType": 2 if logged else 0,
                        "vip_label": {"text": "年度大会员"} if logged else {},
                        "wbi_img": {
                            "img_url": f"https://i0.hdslb.com/bfs/wbi/{TEST_IMG_KEY}.png",
                            "sub_url": f"https://i0.hdslb.com/bfs/wbi/{TEST_SUB_KEY}.png",
                        },
                    },
                }
            )

        if parsed.path == "/x/frontend/finger/spi":
            return self._send_json({"code": 0, "data": {"b_3": "auto_buvid3", "b_4": "auto_buvid4"}})

        if parsed.path == "/x/web-interface/wbi/search/type":
            if not self._verify_wbi(params) or "buvid3=" not in cookie:
                return self._send_json({"code": -352, "message": "风控校验失败"})
            return self._send_json(
                {
                    "code": 0,
                    "data": {
                        "numResults": 1,
                        "result": [
                            {
                                "bvid": "BV1B1421t7i3",
                                "aid": 110022,
                                "title": "<em>昔涟</em> 官方动画短片",
                                "author": "崩坏星穹铁道",
                                "mid": 12345,
                                "duration": "00:02",
                                "play": 500000,
                                "favorites": 30000,
                                "video_review": 2000,
                                "pubdate": 1735689600,
                                "description": "MIDI 配布见简介",
                            }
                        ],
                    },
                }
            )

        if parsed.path == "/x/web-interface/view":
            return self._send_json(
                {
                    "code": 0,
                    "data": {
                        "bvid": "BV1B1421t7i3",
                        "aid": 110022,
                        "title": "昔涟 双语官方 MV",
                        "desc": "P1 中文 / P3 英文，含无损音轨",
                        "copyright": 1,
                        "pubdate": 1735689600,
                        "duration": 6,
                        "pic": f"{base}/cdn/cover.png",
                        "owner": {"mid": 12345, "name": "HOYO-MiX"},
                        "stat": {"view": 500000, "like": 60000, "coin": 40000, "favorite": 30000},
                        "pages": [
                            {"page": 1, "cid": 1001, "part": "中文版", "duration": 2, "dimension": {"width": 3840, "height": 2160}},
                            {"page": 2, "cid": 1002, "part": "日文版", "duration": 2, "dimension": {"width": 3840, "height": 2160}},
                            {"page": 3, "cid": 1003, "part": "英文版", "duration": 2, "dimension": {"width": 3840, "height": 2160}},
                        ],
                    },
                }
            )

        if parsed.path == "/x/player/wbi/v2":
            if not self._verify_wbi(params):
                return self._send_json({"code": -352, "message": "wbi fail"})
            return self._send_json(
                {
                    "code": 0,
                    "data": {
                        "view_points": [
                            {"from": 0, "to": 1, "content": "片头"},
                            {"from": 1, "to": 2, "content": "主歌"},
                        ],
                        "subtitle": {
                            "subtitles": [
                                {
                                    "id": 99,
                                    "lan": "zh-CN",
                                    "lan_doc": "中文（中国）",
                                    "subtitle_url": f"{base}/cdn/sub_zh.json",
                                }
                            ]
                        },
                    },
                }
            )

        if parsed.path == "/x/player/wbi/playurl":
            if not self._verify_wbi(params):
                return self._send_json({"code": -352, "message": "wbi fail"})
            has_vip = "SESSDATA=vip_sess_token" in cookie
            dash: dict[str, object] = {
                "video": [
                    {
                        "id": 120 if has_vip else 64,
                        "codecid": 12,
                        "codecs": "hev1.1.6.L150.90",
                        "width": 3840 if has_vip else 1280,
                        "height": 2160 if has_vip else 720,
                        "frameRate": "60.0",
                        "bandwidth": 20000000,
                        # 故意让主节点返回 503，测试 backupUrl 自动容灾回退！
                        "baseUrl": f"{base}/cdn/broken_node.m4s",
                        "backupUrl": [f"{base}/cdn/video.m4s"],
                    }
                ],
                "audio": [
                    {
                        "id": 30280,
                        "codecs": "mp4a.40.2",
                        "bandwidth": 192000,
                        "baseUrl": f"{base}/cdn/audio_aac.m4s",
                    }
                ],
                "flac": (
                    {
                        "display": True,
                        "audio": {
                            "id": 30251,
                            "codecs": "fLaC",
                            "bandwidth": 1600000,
                            "baseUrl": f"{base}/cdn/audio_hires.flac",
                        },
                    }
                    if has_vip
                    else None
                ),
                "dolby": {"type": 0, "audio": None},
            }
            return self._send_json({"code": 0, "data": {"timelength": 2000, "dash": dash}})

        # CDN 端点：一旦收到任何 Cookie 立即拒绝（验证零凭据泄露），且校验 Referer
        if parsed.path.startswith("/cdn/"):
            if cookie or not referer.startswith("https://www.bilibili.com"):
                self.send_response(403)
                self.end_headers()
                return
            if parsed.path == "/cdn/broken_node.m4s":
                self.send_response(503)
                self.end_headers()
                return
            if parsed.path == "/cdn/video.m4s":
                return self._send_bytes(self.state["video_bytes"], "video/iso.segment")
            if parsed.path == "/cdn/audio_hires.flac":
                return self._send_bytes(self.state["flac_bytes"], "audio/flac")
            if parsed.path == "/cdn/audio_aac.m4s":
                return self._send_bytes(self.state["aac_bytes"], "audio/mp4")
            if parsed.path == "/cdn/cover.png":
                return self._send_bytes(self.state["png_bytes"], "image/png")
            if parsed.path == "/cdn/sub_zh.json":
                return self._send_json(
                    {
                        "body": [
                            {"from": 0.1, "to": 0.9, "content": "光"},
                            {"from": 1.0, "to": 1.9, "content": "天空与大海"},
                        ]
                    }
                )

        self.send_response(404)
        self.end_headers()

    def _send_json(self, payload: dict):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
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


class BiliDownloadSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._fix = TemporaryDirectory()
        p = Path(cls._fix.name)
        cls.png_bytes = make_png_bytes()
        cls.video_bytes = make_video_m4s(p, duration_s=2.0)
        cls.flac_bytes = make_hires_flac_bytes(p, duration_s=2.0)
        cls.aac_bytes = make_aac_m4s(p, duration_s=2.0)

    @classmethod
    def tearDownClass(cls):
        cls._fix.cleanup()

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.works = self.root / "works"
        (self.works / "demo").mkdir(parents=True)
        self.env_file = self.root / ".env"
        self.env_file.touch(mode=0o600)
        self.env_file.write_text(
            "BILIBILI_COOKIE='SESSDATA=vip_sess_token; bili_jct=csrf_ok'\n",
            encoding="utf-8",
        )

        _MockBiliHandler.state = {
            "requests": [],
            "png_bytes": self.png_bytes,
            "video_bytes": self.video_bytes,
            "flac_bytes": self.flac_bytes,
            "aac_bytes": self.aac_bytes,
        }
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockBiliHandler)
        port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}"
        _MockBiliHandler.state["base_url"] = self.base_url
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

        patcher = patch.multiple(bili, ROOT=self.root, WORKS=self.works, ENV_PATH=self.env_file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def make_client(self) -> tuple[bili.BiliClient, dict]:
        cfg = bili.load_runtime_config(env_path=self.env_file, api_base_override=self.base_url)
        client = bili.BiliClient(
            api_base=str(cfg["api_base"]),
            cookie_jar=dict(cfg["cookie_jar"]),
            allow_loopback_media=True,
        )
        return client, cfg

    def test_wbi_known_vector(self):
        # 对照 bilibili-API-collect 官方文档固定向量
        mixin = bili.compute_mixin_key(TEST_IMG_KEY, TEST_SUB_KEY)
        self.assertEqual(mixin, "ea1db124af3c7062474693fa704f4ff8")
        signed = bili.sign_wbi_params(
            {"foo": "114", "bar": "514", "zab": 1919810},
            TEST_IMG_KEY,
            TEST_SUB_KEY,
            now_ts=1702204169,
        )
        self.assertEqual(signed["w_rid"], "8f6f2b5b3d485fe1886cec6a0be8c5d4")

    def test_status_search_and_info(self):
        client, cfg = self.make_client()
        st = bili.cmd_status(client, cfg)
        self.assertTrue(st["logged_in"])
        self.assertTrue(st["hires_4k_unlocked"])
        self.assertEqual(st["account"]["vip_label"], "年度大会员")

        sr = bili.cmd_search(client, "昔涟")
        self.assertEqual(sr["items"][0]["bvid"], "BV1B1421t7i3")
        self.assertEqual(sr["items"][0]["title"], "昔涟 官方动画短片")

        info = bili.cmd_info(client, "https://www.bilibili.com/video/BV1B1421t7i3/?p=3")
        self.assertEqual(info["page_count"], 3)
        self.assertEqual(info["inspected_page"], 3)
        self.assertTrue(info["streams"]["has_hires_audio"])
        self.assertEqual(len(info["chapters"]), 2)
        self.assertEqual(info["subtitles"][0]["lan"], "zh-CN")

    def test_multipage_audio_only_hires_download(self):
        client, _ = self.make_client()
        res = bili.cmd_download(
            client,
            "BV1B1421t7i3",
            pages_spec="1,3",
            audio_only=True,
            audio_quality="hires",
            strict_quality=True,
            work="demo",
            with_meta_json=True,
        )
        items = res["downloads"]
        self.assertEqual([x["page"] for x in items], [1, 3])
        for item in items:
            self.assertTrue(Path(item["path"]).name.endswith(".flac"))
            self.assertTrue(item["probe"]["audio"]["bili_hires_ready"])
            self.assertEqual(item["probe"]["audio"]["bit_depth"], 24)

    def test_full_av_mux_backup_failover_cover_subtitle_and_chapters(self):
        client, _ = self.make_client()
        res = bili.cmd_download(
            client,
            "BV1B1421t7i3",
            page=1,
            video_quality="4k",
            codec="hevc",
            audio_quality="hires",
            work="demo",
            with_cover=True,
            with_subtitle=True,
            with_chapters=True,
        )
        self.assertTrue(Path(res["path"]).name.endswith(".mp4"))
        self.assertIsNotNone(res["probe"]["video"])
        self.assertTrue(res["probe"]["audio"]["bili_hires_ready"])
        self.assertEqual(res["cover"]["width"], 160)
        self.assertEqual(res["subtitles"][0]["line_count"], 2)
        self.assertTrue(Path(res["subtitles"][0]["srt_path"]).is_file())
        self.assertTrue(Path(res["chapters_json_path"]).is_file())

        # 验证 CDN 请求未携带任何 Cookie（否则 Mock CDN 直接 403）
        cdn_calls = [r for r in _MockBiliHandler.state["requests"] if r[0].startswith("/cdn/")]
        self.assertGreaterEqual(len(cdn_calls), 4)
        for _, _, sent_cookie, _ in cdn_calls:
            self.assertEqual(sent_cookie, "")

    def test_non_vip_strict_quality_error_and_secret_redaction(self):
        self.env_file.write_text("BILIBILI_COOKIE=\n", encoding="utf-8")
        client, _ = self.make_client()
        with self.assertRaisesRegex(bili.BiliError, "严格音质校验未通过"):
            bili.cmd_download(
                client,
                "BV1B1421t7i3",
                page=1,
                audio_only=True,
                audio_quality="hires",
                strict_quality=True,
                work="demo",
            )

        err = io.StringIO()
        with (
            patch("bili.cmd_status", side_effect=RuntimeError("vip_sess_token")),
            contextlib.redirect_stderr(err),
        ):
            code = bili.main(["--api-base", self.base_url, "status"])
        self.assertEqual(code, 1)
        self.assertNotIn("vip_sess_token", err.getvalue())


if __name__ == "__main__":
    unittest.main()
