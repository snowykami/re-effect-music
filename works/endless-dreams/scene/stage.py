"""生成 Midnight 琴台的 Java 26.3 数据包和方块预览图。"""
import gzip
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

from nbtlib import Compound, File, Int, List, String
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
blocks = {}
colors = {
    'smooth_quartz': (220, 232, 246), 'black_concrete': (27, 32, 52),
    'deepslate_tiles': (50, 60, 85), 'sea_lantern': (176, 255, 255),
    'prismarine_bricks': (54, 144, 156), 'ochre_froglight': (255, 207, 126),
    'blue_ice': (97, 168, 232), 'amethyst_block': (149, 117, 207),
}


def put(x, y, z, material):
    blocks[x + 23, y, z] = material


def stage():
    # 三个八度，白键宽两格，黑键位于两键之间。
    for i in range(21):
        x = 2 * i - 21
        for dx in (0, 1):
            for z in range(6):
                put(x + dx, 0, z, 'deepslate_tiles')
                put(x + dx, 1, z, 'smooth_quartz')
        if i % 7 in (0, 1, 3, 4, 5):
            for z in range(3, 6):
                put(x + 1, 2, z, 'black_concrete')
    for side, glow in [(-1, 'sea_lantern'), (1, 'ochre_froglight')]:
        for z in range(6, 47):
            radius = round(5 + 7 * math.cos((z - 6) * math.pi / 40) ** 4)
            for dx in (-1, 0, 1):
                put(side * (radius + dx), 0, z, 'deepslate_tiles')
            put(side * radius, 1, z, glow if z % 4 == 2 else 'prismarine_bricks')
        for x, z, height in [(19, 11, 4), (14, 21, 7), (21, 26, 5), (17, 38, 10)]:
            for dx, dz, h in [(0, 0, height), (1, 1, height // 2), (-1, 0, 2)]:
                for y in range(h):
                    put(side * (x + dx), y, z + dz, glow if y == h-1 else 'blue_ice')


def export():
    size = [47, 28, 47]
    palette = list(colors)
    assert all(0 <= n < limit for p in blocks for n, limit in zip(p, size))
    assert all(abs(x-23) >= 3 for x, y, z in blocks if 6 <= z <= 36)
    tag = File({
        'DataVersion': Int(5023), 'size': List[Int](size),
        'entities': List[Compound](),
        'palette': List[Compound]([Compound(id=String('minecraft:'+name)) for name in palette]),
        'blocks': List[Compound]([Compound(pos=List[Int](p), state=Int(palette.index(name)))
                                 for p, name in blocks.items()]),
    })
    buf = io.BytesIO()
    tag.write(buf)
    meta = {'pack': {'min_format': 121, 'max_format': 121, 'description': 'Endless Dreams / Midnight stage'}}
    with ZipFile(OUT/'midnight-stage.zip', 'w') as pack:
        pack.writestr('pack.mcmeta', json.dumps(meta))
        pack.writestr('data/rem/structure/midnight.nbt', gzip.compress(buf.getvalue(), mtime=0))


def preview():
    # 从琴前看向 +Z。水面只用作构图参考，不写入模板。
    im = Image.new('RGB', (2400, 1440))
    d = ImageDraw.Draw(im)
    for row in range(im.height):
        light = math.exp(-abs(485-row)/370)
        d.line((0,row,2400,row), (int(7+27*light), int(15+48*light), int(35+68*light)))
    def project(x, y, z):
        scale = 1410 / (z+32)
        return (1200 + (x-23.5)*scale, 475 + (20-y)*scale)
    for z in range(0, 140, 3):
        d.line([project(x, 0, z) for x in (-120, 170)], (35, 67, 106))
    for x, y, z in sorted(blocks, key=lambda p: (-p[2], p[1], -abs(p[0]-23))):
        color = colors[blocks[x,y,z]]
        side = int(x < 23)
        for f, face in [
            (.67, [(side,0,0),(side,1,0),(side,1,1),(side,0,1)]),
            (.84, [(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),
            (1, [(0,1,0),(0,1,1),(1,1,1),(1,1,0)])]:
            d.polygon([project(x+i,y+j,z+k) for i,j,k in face],
                      tuple(int(c*f) for c in color), tuple(int(c*f*.84) for c in color))
    im.resize((1200,720),Image.Resampling.LANCZOS).save(OUT/'midnight-stage.png')


if __name__ == '__main__':
    stage()
    export()
    preview()
    print(len(blocks), 'blocks')
