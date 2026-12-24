"""用现有歌词字体烘焙旁白字形，输出以字面中心为原点、向右向上为正的粒子坐标。"""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

import captions


@lru_cache(maxsize=2)
def _face(english):
    return captions.book_face(english, 40 if english else 36)


def glyphs(text):
    font = _face(text.isascii())
    x0, y0, x1, y1 = font.getbbox(text)
    image = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(image).text((-x0, -y0), text, fill=255, font=font)
    image = image.crop(image.getbbox())
    return points(image)


def ruby_glyphs(text, reading):
    captions.open_fonts(True)
    layers = []
    for label, size in ((reading, 17), (text, 33)):
        font = ImageFont.truetype(str(captions.JA), size)
        left, top, right, bottom = font.getbbox(label)
        layer = Image.new("L", (right-left, bottom-top))
        ImageDraw.Draw(layer).text((-left, -top), label, fill=255, font=font)
        layers.append(layer.crop(layer.getbbox()))
    ruby, body = layers
    image = Image.new("L", (max(body.width, ruby.width), ruby.height+5+body.height))
    image.paste(ruby, ((image.width-ruby.width)//2, 0))
    image.paste(body, ((image.width-body.width)//2, ruby.height+5))
    return points(image)


def points(image):
    cx, cy = (image.width - 1) / 2, (image.height - 1) / 2
    return [[x - cx, cy - y] for y in range(image.height) for x in range(image.width)
            if image.getpixel((x, y)) >= 88]
