"""中段两岸的礁石、晶簇和残柱。固定种子让预览与成片一致。"""
from random import Random


def shoreline(boxes, end):
    for side in (-1, 1):
        rng = Random(1911225302 + side)
        z = rng.choice((103, 115))
        while z < end - 85:
            # 避开原有灯柱；给舞线、五线谱和两侧节奏提示留出中央水域。
            x = rng.randint(22, 30)
            radius = rng.randint(3, 6)
            style = rng.choice(('garden', 'crystal', 'ruins'))

            def put(u, y, v, material, height=1):
                boxes.append([side * (x+u), y, z+v, 1, height, 1, material])

            for u in range(-radius, radius+1):
                for v in range(-4, 5):
                    d = (u/radius)**2 + (v/4)**2 + rng.uniform(-.2, .2)
                    if d > 1 or abs(x+u) < 19:
                        continue
                    height = 1 + (d < .57) + (d < .21)
                    put(u, 0, v, 'deepslate_tiles' if d > .6 else 'dark_prismarine', height)
                    if style == 'garden':
                        put(u, height, v, 'moss_block')
                        if rng.random() < .28:
                            put(u, height+1, v, rng.choice(('flowering_azalea','fern','allium')))
                    elif style == 'crystal' and d < .62 and rng.random() < .4:
                        h = round((1-d)*rng.uniform(2, 8))
                        put(u, height, v, 'amethyst_block', h)
                        put(u, height+h, v, 'calcite')
            if style == 'ruins':
                for u in (-2, 1, 3):
                    height = rng.randint(4, 11)
                    put(u, 0, 0, 'prismarine_bricks', height)
                    put(u, height, 0, 'chiseled_quartz_block')
            elif style == 'garden':
                put(0, 4, 0, 'dark_oak_fence', 2)
                put(0, 6, 0, 'lantern')
            z += rng.choice((24, 36, 48))
