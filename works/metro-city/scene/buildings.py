"""统一现代滨海都市建筑与市政设施生成器。"""
import random
import numpy as np
from palette import CBD_THEMES, MIXED_THEMES, RESIDENTIAL_THEMES, Palette

Y_OFFSET = 64


def fill(grid: np.ndarray, pal: Palette, x0: int, y0: int, z0: int, x1: int, y1: int, z1: int, name: str):
    """半开区间填充 [x0, x1) x [y0, y1) x [z0, z1)。"""
    gy0, gy1 = max(0, y0 + Y_OFFSET), min(grid.shape[0], y1 + Y_OFFSET)
    gz0, gz1 = max(0, z0), min(grid.shape[1], z1)
    gx0, gx1 = max(0, x0), min(grid.shape[2], x1)
    if gy0 < gy1 and gz0 < gz1 and gx0 < gx1:
        grid[gy0:gy1, gz0:gz1, gx0:gx1] = pal.id(name)


def build_base_and_coast(grid: np.ndarray, pal: Palette, plan: dict):
    """铺设基岩、地下岩层、海湾水体、陆地地基与滨海亲水步道。"""
    size = plan['size']
    east = plan['coast']['east_shore_x']
    south = plan['coast']['south_shore_z']
    pw = plan['coast']['promenade_width']

    # 全图地下岩层与海床
    fill(grid, pal, 0, -64, 0, size, -63, size, 'bedrock')
    fill(grid, pal, 0, -63, 0, size, -9, size, 'stone')
    fill(grid, pal, 0, -9, 0, size, -8, size, 'sand')
    fill(grid, pal, 0, -8, 0, size, 0, size, 'water')

    # 陆地区域填实至 Y=0（含地下稳固基座）
    fill(grid, pal, 0, -8, 0, east, -1, south, 'stone')
    fill(grid, pal, 0, -1, 0, east, 0, south, 'smooth_stone')

    # 滨海护岸墙与亲水步道
    fill(grid, pal, east - 1, -8, 0, east, 1, south, 'polished_andesite')
    fill(grid, pal, 0, -8, south - 1, east, 1, south, 'polished_andesite')
    fill(grid, pal, east - pw, -1, 0, east - 1, 0, south - 1, 'smooth_quartz')
    fill(grid, pal, 0, -1, south - pw, east - 1, 0, south - 1, 'smooth_quartz')

    # 滨海护栏与景观灯
    for z in range(4, south - 2, 1):
        fill(grid, pal, east - 1, 1, z, east, 2, z + 1, 'iron_bars_ns')
        if z % 12 == 0:
            fill(grid, pal, east - 2, 0, z, east - 1, 4, z + 1, 'polished_andesite')
            fill(grid, pal, east - 2, 4, z, east - 1, 5, z + 1, 'sea_lantern')
    for x in range(4, east - 2, 1):
        fill(grid, pal, x, 1, south - 1, x + 1, 2, south, 'iron_bars_ew')
        if x % 12 == 0:
            fill(grid, pal, x, 0, south - 2, x + 1, 4, south - 1, 'polished_andesite')
            fill(grid, pal, x, 4, south - 2, x + 1, 5, south - 1, 'sea_lantern')

    # 东南角观海栈桥
    fill(grid, pal, east, -1, 198, east + 16, 0, 212, 'smooth_quartz')
    fill(grid, pal, east + 14, -8, 199, east + 16, 0, 201, 'polished_andesite')
    fill(grid, pal, east + 14, -8, 209, east + 16, 0, 211, 'polished_andesite')
    fill(grid, pal, east + 14, 0, 204, east + 16, 1, 206, 'sea_lantern')


def build_roads(grid: np.ndarray, pal: Palette, plan: dict):
    """铺设主干道、次干道、车道标线、中央绿化带与统一路灯。"""
    east = plan['coast']['east_shore_x'] - plan['coast']['promenade_width']
    south = plan['coast']['south_shore_z'] - plan['coast']['promenade_width']
    roads = plan['roads']

    # 次干道（宽 11 格：2 格人行道 + 7 格双车道 + 2 格人行道）
    hw_s = roads['secondary_half_width']
    for rx in roads['secondary_x']:
        fill(grid, pal, rx - hw_s, -1, 0, rx + hw_s + 1, 0, south, 'smooth_stone')
        fill(grid, pal, rx - 3, -1, 0, rx + 4, 0, south, 'gray_concrete')
        for z in range(2, south, 6):
            fill(grid, pal, rx, -1, z, rx + 1, 0, min(z + 3, south), 'white_concrete')
    for rz in roads['secondary_z']:
        fill(grid, pal, 0, -1, rz - hw_s, east, 0, rz + hw_s + 1, 'smooth_stone')
        fill(grid, pal, 0, -1, rz - 3, east, 0, rz + 4, 'gray_concrete')
        for x in range(2, east, 6):
            fill(grid, pal, x, -1, rz, min(x + 3, east), 0, rz + 1, 'white_concrete')

    # 主干道（宽 19 格：3 格人行道 + 5 格车道 + 3 格中央绿化带 + 5 格车道 + 3 格人行道）
    hw_a = roads['arterial_half_width']
    for rx in roads['arterial_x']:
        fill(grid, pal, rx - hw_a, -1, 0, rx + hw_a + 1, 0, south, 'smooth_stone')
        fill(grid, pal, rx - 6, -1, 0, rx + 7, 0, south, 'gray_concrete')
        fill(grid, pal, rx - 1, -1, 0, rx + 2, 0, south, 'grass_block')
        for z in range(2, south, 6):
            fill(grid, pal, rx - 4, -1, z, rx - 3, 0, min(z + 3, south), 'white_concrete')
            fill(grid, pal, rx + 4, -1, z, rx + 5, 0, min(z + 3, south), 'white_concrete')
    for rz in roads['arterial_z']:
        fill(grid, pal, 0, -1, rz - hw_a, east, 0, rz + hw_a + 1, 'smooth_stone')
        fill(grid, pal, 0, -1, rz - 6, east, 0, rz + 7, 'gray_concrete')
        fill(grid, pal, 0, -1, rz - 1, east, 0, rz + 2, 'grass_block')
        for x in range(2, east, 6):
            fill(grid, pal, x, -1, rz - 4, min(x + 3, east), 0, rz - 3, 'white_concrete')
            fill(grid, pal, x, -1, rz + 4, min(x + 3, east), 0, rz + 5, 'white_concrete')

    # 主干道十字路口清空绿化带铺沥青与斑马线
    for rx in roads['arterial_x']:
        for rz in roads['arterial_z']:
            fill(grid, pal, rx - 6, -1, rz - 6, rx + 7, 0, rz + 7, 'gray_concrete')
            for d in range(-5, 6, 2):
                fill(grid, pal, rx + d, -1, rz - 8, rx + d + 1, 0, rz - 6, 'white_concrete')
                fill(grid, pal, rx + d, -1, rz + 7, rx + d + 1, 0, rz + 9, 'white_concrete')
                fill(grid, pal, rx - 8, -1, rz + d, rx - 6, 0, rz + d + 1, 'white_concrete')
                fill(grid, pal, rx + 7, -1, rz + d, rx + 9, 0, rz + d + 1, 'white_concrete')

    # 沿主干道两侧统一间距路灯（避开交叉口）
    for rx in roads['arterial_x']:
        for z in range(10, south - 6, 16):
            if any(abs(z - rz) < 12 for rz in roads['arterial_z'] + roads['secondary_z']):
                continue
            for side in (-8, 8):
                lx = rx + side
                fill(grid, pal, lx, 0, z, lx + 1, 5, z + 1, 'gray_concrete')
                fill(grid, pal, lx + (-1 if side > 0 else 1), 5, z, lx + (-1 if side > 0 else 1) + 1, 6, z + 1, 'sea_lantern')


def _place_tree(grid: np.ndarray, pal: Palette, x: int, y: int, z: int, leaves: str = 'oak_leaves_p', h: int = 4):
    fill(grid, pal, x, y, z, x + 1, y + h, z + 1, 'oak_log')
    fill(grid, pal, x - 2, y + h - 1, z - 2, x + 3, y + h + 1, z + 3, leaves)
    fill(grid, pal, x - 1, y + h + 1, z - 1, x + 2, y + h + 2, z + 2, leaves)


def _build_cbd_tower(grid: np.ndarray, pal: Palette, x0: int, z0: int, x1: int, z1: int, height: int, theme: dict, rng: random.Random):
    """现代玻璃幕墙写字楼：商业裙楼 + 标准幕墙层 + 退台塔冠 + 室内亮灯楼板。"""
    w, d = x1 - x0, z1 - z0
    if w < 10 or d < 10:
        return
    podium_h = 8
    # 1. 商业裙楼
    fill(grid, pal, x0, 0, z0, x1, podium_h, z1, theme['podium'])
    fill(grid, pal, x0 + 1, 1, z0 + 1, x1 - 1, podium_h - 1, z1 - 1, 'air')
    # 裙楼落地橱窗
    for x in range(x0 + 2, x1 - 2):
        if (x - x0) % 4 != 0:
            fill(grid, pal, x, 1, z0, x + 1, 5, z0 + 1, theme['glass'])
            fill(grid, pal, x, 1, z1 - 1, x + 1, 5, z1, theme['glass'])
    for z in range(z0 + 2, z1 - 2):
        if (z - z0) % 4 != 0:
            fill(grid, pal, x0, 1, z, x0 + 1, 5, z + 1, theme['glass'])
            fill(grid, pal, x1 - 1, 1, z, x1, 5, z + 1, theme['glass'])
    fill(grid, pal, x0 + 2, 0, z0 + 2, x1 - 2, 1, z1 - 2, 'smooth_quartz')
    fill(grid, pal, x0 + 3, 5, z0 + 3, x1 - 3, 6, z1 - 3, 'ochre_froglight')

    # 2. 主塔身（从裙楼退台 1~2 格）
    tx0, tz0, tx1, tz1 = x0 + 1, z0 + 1, x1 - 1, z1 - 1
    top_main = max(podium_h + 12, int(height * 0.82))
    floor_h = 4
    # 外框幕墙
    fill(grid, pal, tx0, podium_h, tz0, tx1, top_main, tz1, theme['glass'])
    fill(grid, pal, tx0 + 1, podium_h, tz0 + 1, tx1 - 1, top_main, tz1 - 1, 'air')
    # 四角承重立柱与立面竖向肋条
    for cx in (tx0, tx1 - 1):
        for cz in (tz0, tz1 - 1):
            fill(grid, pal, cx, podium_h, cz, cx + 1, top_main, cz + 1, theme['frame'])
    for x in range(tx0, tx1, 4):
        fill(grid, pal, x, podium_h, tz0, x + 1, top_main, tz0 + 1, theme['frame'])
        fill(grid, pal, x, podium_h, tz1 - 1, x + 1, top_main, tz1, theme['frame'])
    for z in range(tz0, tz1, 4):
        fill(grid, pal, tx0, podium_h, z, tx0 + 1, top_main, z + 1, theme['frame'])
        fill(grid, pal, tx1 - 1, podium_h, z, tx1, top_main, z + 1, theme['frame'])

    # 楼层层间腰线 + 内部楼板 + 夜间错落暖光
    for y in range(podium_h, top_main, floor_h):
        fill(grid, pal, tx0, y, tz0, tx1, y + 1, tz1, theme['accent'])
        fill(grid, pal, tx0 + 1, y, tz0 + 1, tx1 - 1, y + 1, tz1 - 1, 'light_gray_concrete')
        if rng.random() < 0.58 and y + 3 < top_main:
            # 点亮半层或整层办公区吸顶灯，夜景层次丰富
            lx0 = tx0 + 2
            lx1 = tx1 - 2 if rng.random() < 0.6 else (tx0 + tx1) // 2
            lz0 = tz0 + 2
            lz1 = tz1 - 2
            for lx in range(lx0, lx1, 3):
                for lz in range(lz0, lz1, 3):
                    fill(grid, pal, lx, y + 3, lz, lx + 1, y + 4, lz + 1, 'ochre_froglight')

    # 3. 退台顶冠 + 屋顶机房 + 航空灯
    cx0, cz0, cx1, cz1 = tx0 + 2, tz0 + 2, tx1 - 2, tz1 - 2
    if cx1 - cx0 >= 6 and cz1 - cz0 >= 6:
        fill(grid, pal, cx0, top_main, cz0, cx1, height, cz1, theme['glass'])
        fill(grid, pal, cx0 + 1, top_main, cz0 + 1, cx1 - 1, height - 1, cz1 - 1, 'air')
        for cx in (cx0, cx1 - 1):
            for cz in (cz0, cz1 - 1):
                fill(grid, pal, cx, top_main, cz, cx + 1, height + 1, cz + 1, theme['frame'])
        fill(grid, pal, cx0, height - 1, cz0, cx1, height, cz1, theme['roof'])
        # 顶冠光带与天线
        fill(grid, pal, cx0 + 1, height - 2, cz0 + 1, cx1 - 1, height - 1, cz1 - 1, 'sea_lantern')
        mx, mz = (cx0 + cx1) // 2, (cz0 + cz1) // 2
        if height >= 68:
            fill(grid, pal, mx, height, mz, mx + 1, height + 8, mz + 1, 'iron_bars_ns')
            fill(grid, pal, mx, height + 8, mz, mx + 1, height + 9, mz + 1, 'red_stained_glass')
    else:
        fill(grid, pal, tx0, top_main, tz0, tx1, top_main + 1, tz1, theme['roof'])


def _build_residential_block(grid: np.ndarray, pal: Palette, x0: int, z0: int, x1: int, z1: int, height: int, theme: dict, rng: random.Random):
    """现代板式/点式住宅：底层架空/入户 + 规律窗口 + 阳台 + 屋顶女儿墙。"""
    w, d = x1 - x0, z1 - z0
    if w < 8 or d < 8:
        return
    fill(grid, pal, x0, 0, z0, x1, 4, z1, theme['base'])
    fill(grid, pal, x0, 4, z0, x1, height, z1, theme['wall'])
    fill(grid, pal, x0 + 1, 1, z0 + 1, x1 - 1, height - 1, z1 - 1, 'air')

    floor_h = 4
    for y in range(4, height - 2, floor_h):
        fill(grid, pal, x0 + 1, y, z0 + 1, x1 - 1, y + 1, z1 - 1, 'smooth_stone')
        # 规则横窗
        for x in range(x0 + 2, x1 - 2):
            if (x - x0) % 3 != 0:
                fill(grid, pal, x, y + 1, z0, x + 1, y + 3, z0 + 1, theme['glass'])
                fill(grid, pal, x, y + 1, z1 - 1, x + 1, y + 3, z1, theme['glass'])
        for z in range(z0 + 2, z1 - 2):
            if (z - z0) % 3 != 0:
                fill(grid, pal, x0, y + 1, z, x0 + 1, y + 3, z + 1, theme['glass'])
                fill(grid, pal, x1 - 1, y + 1, z, x1, y + 3, z + 1, theme['glass'])
        # 层间装饰线
        fill(grid, pal, x0, y, z0, x1, y + 1, z0 + 1, theme['trim'])
        fill(grid, pal, x0, y, z1 - 1, x1, y + 1, z1, theme['trim'])
        if rng.random() < 0.45:
            fill(grid, pal, x0 + 2, y + 3, z0 + 2, x1 - 2, y + 4, z1 - 2, 'ochre_froglight')

    # 屋顶与女儿墙
    fill(grid, pal, x0, height - 1, z0, x1, height, z1, theme['trim'])
    fill(grid, pal, x0, height, z0, x1, height + 1, z0 + 1, theme['trim'])
    fill(grid, pal, x0, height, z1 - 1, x1, height + 1, z1, theme['trim'])
    fill(grid, pal, x0, height, z0, x0 + 1, height + 1, z1, theme['trim'])
    fill(grid, pal, x1 - 1, height, z0, x1, height + 1, z1, theme['trim'])


def _build_park(grid: np.ndarray, pal: Palette, x0: int, z0: int, x1: int, z1: int, rng: random.Random):
    """生态公园：草坪、十字散步道、中心景观池、乔木与樱花点缀。"""
    fill(grid, pal, x0, -1, z0, x1, 0, z1, 'grass_block')
    mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
    # 步道
    fill(grid, pal, mx - 1, -1, z0, mx + 2, 0, z1, 'smooth_quartz')
    fill(grid, pal, x0, -1, mz - 1, x1, 0, mz + 2, 'smooth_quartz')
    # 中心水景
    fill(grid, pal, mx - 5, -2, mz - 5, mx + 6, -1, mz + 6, 'smooth_stone')
    fill(grid, pal, mx - 4, -1, mz - 4, mx + 5, 0, mz + 5, 'water')
    fill(grid, pal, mx - 1, -1, mz - 1, mx + 2, 1, mz + 2, 'smooth_quartz')
    fill(grid, pal, mx, 1, mz, mx + 1, 2, mz + 1, 'sea_lantern')
    # 乔木群
    for tx in range(x0 + 4, x1 - 3, 9):
        for tz in range(z0 + 4, z1 - 3, 9):
            if abs(tx - mx) <= 7 and abs(tz - mz) <= 7:
                continue
            if abs(tx - mx) <= 2 or abs(tz - mz) <= 2:
                continue
            leaves = 'cherry_leaves_p' if rng.random() < 0.3 else 'oak_leaves_p'
            _place_tree(grid, pal, tx, 0, tz, leaves=leaves, h=rng.randint(4, 6))


def _build_plaza(grid: np.ndarray, pal: Palette, x0: int, z0: int, x1: int, z1: int):
    """滨海市民广场：几何铺装、地标雕塑与景观树池。"""
    fill(grid, pal, x0, -1, z0, x1, 0, z1, 'smooth_quartz')
    for x in range(x0, x1, 6):
        fill(grid, pal, x, -1, z0, x + 1, 0, z1, 'light_gray_concrete')
    for z in range(z0, z1, 6):
        fill(grid, pal, x0, -1, z, x1, 0, z + 1, 'light_gray_concrete')
    mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
    # 现代纪念碑/观海灯塔雕塑
    fill(grid, pal, mx - 3, 0, mz - 3, mx + 4, 1, mz + 4, 'polished_andesite')
    fill(grid, pal, mx - 1, 1, mz - 1, mx + 2, 14, mz + 2, 'white_concrete')
    fill(grid, pal, mx, 2, mz - 1, mx + 1, 13, mz + 2, 'light_blue_stained_glass')
    fill(grid, pal, mx - 1, 2, mz, mx + 2, 13, mz + 1, 'light_blue_stained_glass')
    fill(grid, pal, mx, 14, mz, mx + 1, 16, mz + 1, 'sea_lantern')
    for sx in (x0 + 4, x1 - 5):
        for sz in (z0 + 4, z1 - 5):
            fill(grid, pal, sx - 1, -1, sz - 1, sx + 2, 0, sz + 2, 'grass_block')
            _place_tree(grid, pal, sx, 0, sz, leaves='azalea_leaves_p', h=4)


def build_zones(grid: np.ndarray, pal: Palette, plan: dict):
    """按总规分区填充所有街区建筑与公园。"""
    rng = random.Random(plan['seed'])
    for zone in plan['zones']:
        x0, z0, x1, z1 = zone['x0'], zone['z0'], zone['x1'], zone['z1']
        ztype = zone['type']
        if ztype == 'park':
            _build_park(grid, pal, x0, z0, x1, z1, rng)
            continue
        if ztype == 'plaza':
            _build_plaza(grid, pal, x0, z0, x1, z1)
            continue

        # 街区绿化底衬
        fill(grid, pal, x0, -1, z0, x1, 0, z1, 'polished_andesite')
        pad = 2
        w, d = (x1 - x0) - 2 * pad, (z1 - z0) - 2 * pad
        hmin, hmax = zone['height_range']

        # 将大地块拆分为 2x2 或 2x1 规整建筑基底（留出消防与采光间距）
        cols = 2 if w >= 34 else 1
        rows = 2 if d >= 34 else 1
        gap = 4
        bw = (w - (cols - 1) * gap) // cols
        bd = (d - (rows - 1) * gap) // rows

        for ci in range(cols):
            for ri in range(rows):
                bx0 = x0 + pad + ci * (bw + gap)
                bz0 = z0 + pad + ri * (bd + gap)
                bx1 = bx0 + bw
                bz1 = bz0 + bd
                # 越靠近中央十字枢纽 (121, 121) 越挺拔，形成自然天际线峰值
                dist = abs((bx0 + bx1) / 2 - 121) + abs((bz0 + bz1) / 2 - 121)
                bias = max(0.0, 1.0 - dist / 140.0)
                h = int(hmin + (hmax - hmin) * (0.35 * rng.random() + 0.65 * bias))
                h = (h // 4) * 4

                if ztype == 'cbd':
                    theme = CBD_THEMES[(ci + ri + hash(zone['id'])) % len(CBD_THEMES)]
                    _build_cbd_tower(grid, pal, bx0, bz0, bx1, bz1, h, theme, rng)
                elif ztype == 'mixed':
                    theme = MIXED_THEMES[(ci + ri + hash(zone['id'])) % len(MIXED_THEMES)]
                    _build_cbd_tower(grid, pal, bx0, bz0, bx1, bz1, h, {
                        'frame': theme['wall'],
                        'accent': theme['trim'],
                        'glass': theme['glass'],
                        'podium': theme['podium'],
                        'roof': theme['base'],
                    }, rng)
                else:
                    theme = RESIDENTIAL_THEMES[(ci + ri + hash(zone['id'])) % len(RESIDENTIAL_THEMES)]
                    _build_residential_block(grid, pal, bx0, bz0, bx1, bz1, h, theme, rng)
