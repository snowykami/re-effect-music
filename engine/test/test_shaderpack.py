"""开发预览的光影开关。"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import shaderpack


class PreviewEffects(unittest.TestCase):
    settings = (b"  #define SHADOW\r\n#define SHADOW_DISTANCE 2\n"
                b"#define REFLECTION 2 // [0 1 2]\n#define CLOUDS 2\n")

    def test_defaults(self):
        self.assertEqual(shaderpack.preview_disabled(None), set(shaderpack.FEATURES))
        self.assertFalse(shaderpack.preview_disabled("full"))
        self.assertFalse(shaderpack.preview_disabled("shadows, reflections,clouds"))
        with self.assertRaises(ValueError):
            shaderpack.preview_disabled("cloud")

    def test_selective(self):
        disabled = shaderpack.preview_disabled("reflections")
        result = shaderpack.preview_settings(self.settings, disabled)
        self.assertEqual(result, self.settings.replace(b"  #", b"  //#")
                         .replace(b"CLOUDS 2", b"CLOUDS 0"))
        self.assertIn(b"REFLECTION 0 //", shaderpack.preview_settings(
            self.settings, shaderpack.preview_disabled("fast")))
        self.assertEqual(shaderpack.preview_settings(self.settings, ()), self.settings)

    def test_cloud_clock(self):
        source = b"time * CLOUD_SPEED * 0.0005; sin(time * CLOUD_SPEED); sin(time);"
        result = shaderpack.cloud_clock(source)
        self.assertEqual(result.count(b"? time : remCloudSeconds"), 2)
        self.assertTrue(result.endswith(b"sin(time);"))
        with self.assertRaises(ValueError):
            shaderpack.cloud_clock(b"sin(time);")

    def test_unexpected_version(self):
        for settings in (b"", self.settings * 2):
            with self.assertRaises(ValueError):
                shaderpack.preview_settings(settings, {"clouds"})
