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
        media.ENV.write_text("NCM_MUSIC_U=mock_ncm==\nBILI_SESSDATA=mock%2Fbili\n")

    @patch("media.http.client.HTTPSConnection")
    def test_login(self, client):
        response = client.return_value.getresponse.return_value
        response.status = 200
        self.assertIsNone(media.status("bili")["logged_in"])
        client.assert_not_called()
        for platform, host, cookie, data in [
            ("bili", "api.bilibili.com", "SESSDATA=mock%2Fbili", {"code": 0, "data": {"isLogin": True}}),
            ("ncm", "music.163.com", "MUSIC_U=mock_ncm==", {"code": 200, "account": {"id": 123}}),
        ]:
            response.read.return_value = json.dumps(data)
            self.assertEqual(media.status(platform, True),
                             dict(platform=platform, configured=True, logged_in=True))
            client.assert_called_with(host, timeout=10)
            headers = client.return_value.request.call_args.kwargs["headers"]
            self.assertEqual(headers["Cookie"], cookie)

    @patch("media.http.client.HTTPSConnection")
    def test_stop_redirect(self, client):
        client.return_value.getresponse.return_value.status = 302
        with self.assertRaises(media.MediaError):
            media.status("ncm", True)
        client.assert_called_once()

    @patch("media.request", side_effect=ValueError("mock_ncm=="))
    def test_no_echo(self, request):
        err = io.StringIO()
        with patch("sys.argv", ["media", "status", "ncm", "--online"]), contextlib.redirect_stderr(err):
            self.assertEqual(media.main(), 1)
        self.assertNotIn("mock", err.getvalue())
        request.assert_called_once()

    @patch("media.request")
    def test_bad_configuration(self, request):
        media.ENV.write_text("NCM_MUSIC_U=mock; other=x")
        with self.assertRaises(media.MediaError):
            media.status("ncm", True)
        request.assert_not_called()

    @patch("media.credential", side_effect=AssertionError)
    @patch("media.request")
    def test_public(self, request, credential):
        request.return_value = {"songs": [{"name": "a", "artists": [{"name": "b"}],
                                          "duration": 1500, "album": {"name": "c"}}]}
        self.assertEqual(media.metadata("ncm", "123")["duration_s"], 1.5)
        request.return_value = {"data": {"title": "a", "owner": {"name": "b"}, "duration": 2}}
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
