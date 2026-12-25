"""使用 Snell Roundhand Bold 烘焙 "Merry Christmas" 英文艺术字粒子点阵，生成 ChristmasText.java。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

ROOT = Path(__file__).resolve().parents[1]
JAVA_OUT = ROOT / "mod/src/rem/cyrene/ChristmasText.java"

FONT_CANDIDATES = [
    ("/System/Library/Fonts/Supplemental/SnellRoundhand.ttc", 1),  # Bold
    ("/System/Library/Fonts/Supplemental/Apple Chancery.ttf", 0),
    ("/System/Library/Fonts/Supplemental/Brush Script.ttf", 0),
]


def load_font(size: int):
    for path, idx in FONT_CANDIDATES:
        if Path(path).is_file():
            return ImageFont.truetype(path, size, index=idx)
    raise FileNotFoundError("未找到可用的英文艺术字体")


def sample_text(text: str = "Merry Christmas"):
    # 高分辨率渲染，确保细笔划完整不断裂
    font = load_font(120)
    pad = 40
    bbox = font.getbbox(text)
    w = bbox[2] - bbox[0] + pad * 2
    h = bbox[3] - bbox[1] + pad * 2
    img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(img).text((pad - bbox[0], pad - bbox[1]), text, fill=255, font=font)
    crop = img.getbbox()
    img = img.crop(crop)
    W, H = img.size
    px = img.load()

    # 网格均匀采样 + 边缘/细笔划保护：保证每 3x3 像素块内只要有笔划就保留最亮中心点，
    # 这样细连笔不会断开，粗笔划也不会过度拥挤导致泛光糊成一片。
    step = 4
    pts = []
    cx = (W - 1) / 2.0
    cy = (H - 1) / 2.0
    scale = 1.0 / H  # 归一化高度为 1.0（y 约在 [-0.5, 0.5]，x 约在 [-3.0, 3.0]）

    for gy in range(0, H, step):
        for gx in range(0, W, step):
            best = 0
            bx = gx
            by = gy
            sum_w = 0.0
            sum_x = 0.0
            sum_y = 0.0
            for dy in range(min(step, H - gy)):
                for dx in range(min(step, W - gx)):
                    v = px[gx + dx, gy + dy]
                    if v >= 90:
                        sum_w += v
                        sum_x += (gx + dx) * v
                        sum_y += (gy + dy) * v
                        if v > best:
                            best = v
                            bx, by = gx + dx, gy + dy
            if sum_w > 0:
                fx = sum_x / sum_w
                fy = sum_y / sum_w
                # 归一化到 [-1, 1] 附近的整数千分位（便于紧凑存储）
                nx = (fx - cx) * scale
                ny = (cy - fy) * scale
                # 标记是否为笔划边缘或高亮重心
                pts.append((round(nx * 1000), round(ny * 1000)))

    return pts, W / H


def write_java(pts, aspect):
    lines = [
        "package rem.cyrene;",
        "",
        "/** 由 scene/christmas_text.py 烘焙的 Merry Christmas 艺术字粒子点阵（千分归一化坐标，高为 1000）。 */",
        "final class ChristmasText {",
        f"    static final int COUNT = {len(pts)};",
        f"    static final double ASPECT = {aspect:.4f};",
        "    static final short[] XY = {",
    ]
    row = []
    for x, y in pts:
        row.append(f"{x},{y}")
        if len(row) == 12:
            lines.append("        " + ", ".join(row) + ",")
            row = []
    if row:
        lines.append("        " + ", ".join(row))
    lines.append("    };")
    lines.append("}")
    lines.append("")
    JAVA_OUT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    pts, aspect = sample_text("Merry Christmas")
    write_java(pts, aspect)
    print(f"Generated {JAVA_OUT} with {len(pts)} points (aspect={aspect:.3f})")
