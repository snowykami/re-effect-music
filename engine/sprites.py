"""构建 REM 粒子图集中的软光、星芒与切角琴键。"""

import math
import struct
import zlib


def generate(classes):
    folder = classes / "assets/rem_engine/textures/particle"
    folder.mkdir(parents=True)

    def chunk(name, payload):
        return (
            struct.pack(">I", len(payload))
            + name
            + payload
            + struct.pack(">I", zlib.crc32(name + payload))
        )

    size = 64
    for name in ("halo", "star", "key", "core"):
        pixels = bytearray()
        for row in range(size):
            pixels.append(0)
            for col in range(size):
                x, y = (abs((p + 0.5) * 2 / size - 1) for p in (col, row))
                r = math.hypot(x, y)
                value = 255
                if name == "key":
                    a = min(1, max(0, min(0.96 - max(x, y), 1.72 - x - y) * 32))
                    value = 255 if max(x, y) < 0.78 else 215
                elif name == "core":
                    a = min(1, 1.55 * math.exp(-5 * r * r))
                elif name == "star":
                    a = math.exp(-14 * r * r) + max(0, 1 - r) ** 1.5 * math.exp(
                        -32 * min(x, y)
                    )
                else:
                    a = math.exp(-5 * r * r)
                pixels.extend((value, value, value, round(255 * min(1, a))))
        header = struct.pack(">2I5B", size, size, 8, 6, 0, 0, 0)
        (folder / (name + ".png")).write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(pixels))
            + chunk(b"IEND", b"")
        )
    notation(folder)


def notation(folder):
    """以 480 PPQ 命名。复合时值用弧线连接，附点置于符头右侧。"""
    from PIL import Image, ImageDraw, ImageFont

    from workspace import music_file
    font = ImageFont.truetype(str(music_file('REM_BRAVURA')), 256)
    glyphs = {1920: 0xE1D2, 960: 0xE1D3, 480: 0xE1D5, 240: 0xE1D7, 120: 0xE1D9}
    dotted = {360: (240, 1), 720: (480, 1), 1440: (960, 1), 1680: (960, 2)}
    ties = {
        1200: (960, 240),
        2640: (1680, 960),
        3120: (240, 1920, 960),
        5760: (1920,) * 3,
    }
    for ticks in [48, *glyphs, *dotted, *ties]:
        parts = ties.get(ticks, (ticks,))
        mask = Image.new("L", (512, 512))
        draw = ImageDraw.Draw(mask)
        last = None
        for i, part in enumerate(parts):
            base, dots = dotted.get(part, (part, 0))
            x = 256 + int((i - (len(parts) - 1) / 2) * 158) - 35
            glyph = chr(glyphs[240 if part == 48 else base])
            # Bravura Text 的字形基线高于符头，按符头底边统一定位。
            bottom = (
                font.getbbox(glyph, anchor="ls")[1] + font.getmask(glyph).getbbox()[3]
            )
            draw.text(
                (x, 348 - bottom),
                glyph,
                font=font,
                fill=255,
                anchor="ls",
                stroke_width=3,
            )
            if part == 48:
                draw.line((x + 23, 257, x + 112, 200), 255, 9)
            for j in range(dots):
                cx = x + 98 + 33 * j
                draw.ellipse((cx - 12, 308, cx + 12, 332), 255)
            if last is not None:
                draw.arc((last + 53, 325, x + 17, 382), 5, 175, 255, 8)
            last = x
        mask = mask.crop(mask.getbbox())
        size = max(300, mask.width + 20)
        image = Image.new("RGBA", (size, size), (255, 255, 255, 0))
        image.paste(
            (255, 255, 255, 255),
            ((size - mask.width) // 2, (size - mask.height) // 2),
            mask,
        )
        image.resize((128, 128), Image.Resampling.LANCZOS).save(
            folder / f"note_{ticks}.png"
        )
