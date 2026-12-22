"""星河疾行的双行方块署名。每个数字是一个像素行的位图。"""

CREDIT_LINES = ("Produced by", "Snowykami")

GLYPHS = {
    'P': (6, 5, 5, 6, 4, 4, 4), 'r': (0, 0, 5, 6, 4, 4, 4),
    'o': (0, 0, 7, 5, 5, 5, 7), 'd': (1, 1, 7, 5, 5, 5, 7),
    'u': (0, 0, 5, 5, 5, 5, 7), 'c': (0, 0, 7, 4, 4, 4, 7),
    't': (0, 2, 7, 2, 2, 2, 3), 'e': (0, 0, 7, 5, 7, 4, 7),
    'b': (4, 4, 7, 5, 5, 5, 7), 'y': (0, 0, 5, 5, 5, 5, 7, 1, 6),
    'S': (7, 4, 4, 7, 1, 1, 7), 'n': (0, 0, 6, 5, 5, 5, 5),
    'w': (0, 0, 17, 17, 21, 21, 10), 'k': (4, 4, 5, 5, 6, 5, 5),
    'a': (0, 0, 6, 1, 7, 5, 7), 'm': (0, 0, 26, 21, 21, 21, 21),
    'i': (1, 0, 1, 1, 1, 1, 1),
}


def credit(boxes, center=429, y=-1):
    # 给署名留出水面。近岸灯柱和岛屿退场，远山与舞台保留。
    boxes[:] = [b for b in boxes if not (abs(b[0]) <= 36 and abs(b[2]-center) <= 48)]
    # 隐形光源从上方照亮白色字面，避免发光方块泛光吞掉字腔。
    for x in range(-30, 31, 5):
        for z in range(center-15, center+20, 5):
            boxes.append([x, 4, z, 1, 1, 1, 'light'])
    # 相机朝 +Z，屏幕右侧指向 -X。纵向像素加长以补偿俯视透视。
    for text, top in zip(CREDIT_LINES, (center+19, center-1), strict=True):
        pixels = []
        col = 0
        for ch in text:
            if ch == ' ':
                col += 4
                continue
            rows = GLYPHS[ch]
            width = max(rows).bit_length()
            advance = 4 if width == 3 else width
            for row, mask in enumerate(rows):
                for dx in range(advance):
                    bit = width - 1 - round(dx * (width - 1) / max(1, advance - 1))
                    if mask & (1 << bit):
                        pixels.append((col + dx, row))
            col += advance + 2
        for x, row in pixels:
            boxes.append([(col-2)//2-x, y, top-2*row, 1, 1, 2, 'white_concrete'])
