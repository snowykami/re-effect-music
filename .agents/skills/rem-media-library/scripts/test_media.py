import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

import media


class LibraryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        change = patch.multiple(media, ENV=self.root / ".env", WORKS=self.root)
        change.start()
        self.addCleanup(change.stop)
        media.ENV.touch(mode=0o600)
        media.ENV.write_text(
            "NCM_COOKIE=MUSIC_U=mock_ncm==; other=x\nBILIBILI_COOKIE='id=3; SESSDATA=mock%2Fbili'\n"
        )

    @patch("media.http.client.HTTPSConnection")
    @patch("media.http.client.HTTPConnection")
    def test_login(self, local, remote):
        self.assertIsNone(media.status("bili")["logged_in"])
        local.assert_not_called()
        remote.assert_not_called()
        for client, platform, path, cookie, data in [
            (
                remote,
                "bili",
                "/x/web-interface/nav",
                "SESSDATA=mock%2Fbili",
                {"code": 0, "data": {"isLogin": True}},
            ),
            (
                local,
                "ncm",
                "/login/status",
                "MUSIC_U=mock_ncm==",
                {"data": {"code": 200, "account": {"id": 123}}},
            ),
        ]:
            response = client.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(data)
            self.assertEqual(
                media.status(platform, True),
                dict(platform=platform, configured=True, logged_in=True),
            )
            call = client.return_value.request.call_args
            self.assertEqual(call.args, ("GET", path))
            self.assertEqual(call.kwargs["headers"]["Cookie"], cookie)
        local.assert_called_once_with("127.0.0.1", 3000, timeout=10)
        remote.assert_called_once_with("api.bilibili.com", timeout=10)

    @patch("media.http.client.HTTPSConnection")
    @patch("media.http.client.HTTPConnection")
    def test_stop_redirect(self, client, remote):
        client.return_value.getresponse.return_value.status = 302
        with self.assertRaises(media.MediaError):
            media.status("ncm", True)
        client.assert_called_once()
        remote.assert_not_called()

    @patch("media.request", side_effect=ValueError("mock_ncm=="))
    def test_no_echo(self, request):
        err = io.StringIO()
        with (
            patch("sys.argv", ["media", "status", "ncm", "--online"]),
            contextlib.redirect_stderr(err),
        ):
            self.assertEqual(media.main(), 1)
        self.assertNotIn("mock", err.getvalue())
        request.assert_called_once()

    @patch("media.request")
    def test_bad_configuration(self, request):
        media.ENV.write_text("NCM_COOKIE=MUSIC_U=mock bad; other=x")
        with self.assertRaises(media.MediaError):
            media.status("ncm", True)
        request.assert_not_called()

    @patch("media.credential", side_effect=AssertionError)
    @patch("media.request")
    def test_public(self, request, credential):
        request.return_value = {
            "songs": [
                {"name": "a", "ar": [{"name": "b"}], "dt": 1500, "al": {"name": "c"}}
            ]
        }
        self.assertEqual(media.metadata("ncm", "123")["duration_s"], 1.5)
        request.assert_called_once_with("ncm", "/song/detail?ids=123")
        request.return_value = {
            "data": {"title": "a", "owner": {"name": "b"}, "duration": 2}
        }
        self.assertEqual(media.metadata("bili", "BV1xx411c7mD")["creator"], "b")
        with self.assertRaises(media.MediaError):
            media.metadata("bili", "https://other.invalid")

    def test_local(self):
        source = self.root / "静音.wav"
        with wave.open(str(source), "wb") as audio:
            audio.setparams((1, 2, 44100, 0, "NONE", ""))
            audio.writeframes(bytes(88200))
        (self.root / "demo").mkdir()
        result = media.import_media(source, "demo")
        self.assertTrue(result["streams"][0]["lossless_codec"])
        self.assertEqual(Path(result["path"]).read_bytes(), source.read_bytes())
        with self.assertRaises(media.MediaError):
            media.import_media(source, "demo")
        with self.assertRaises(media.MediaError):
            media.import_media(source, "../demo")
