"""轨道交通土建走廊生成器：地下 1 号线盾构隧道/车站 + 高架 2 号线箱梁/高架站 + 中央换乘枢纽。"""
import numpy as np
from buildings import fill
from palette import Palette


def build_subway_line1(grid: np.ndarray, pal: Palette, plan: dict):
    """南北向地下 1 号线（Y=-10 轨面，双线隧道 + 3 座地下标准站 + 地面采光出入口）。"""
    cfg = plan['transit']['line1_subway']
    cx = cfg['center_x']
    ty = cfg['track_y']
    hw = cfg['tunnel_half_width']
    th = cfg['tunnel_height']
    z0, z1 = cfg['z_range']

    # 1. 双线盾构隧道衬砌与净空
    fill(grid, pal, cx - hw - 1, ty - 1, z0, cx + hw + 2, ty + th + 1, z1, 'polished_deepslate')
    fill(grid, pal, cx - hw, ty, z0, cx + hw + 1, ty + th, z1, 'air')
    # 中央隔离立柱与隧道照明
    for z in range(z0 + 2, z1 - 2, 6):
        fill(grid, pal, cx, ty, z, cx + 1, ty + th, z + 1, 'gray_concrete')
        fill(grid, pal, cx, ty + th - 1, z + 2, cx + 1, ty + th, z + 4, 'sea_lantern')
    # 预铺双线道床（供后续直接落 MTR 轨道）
    for dx in (-cfg['track_offset'], cfg['track_offset']):
        fill(grid, pal, cx + dx - 1, ty - 1, z0, cx + dx + 2, ty, z1, 'deepslate_tiles')

    # 2. 地下车站（岛式站台 + 屏蔽门安全黄线 + 站厅层 + 地面玻璃出入口）
    for st in cfg['stations']:
        sz = st['z']
        half = st['platform_len'] // 2
        st_hw = 10  # 站台+轨行区总半宽
        # 车站主体结构
        fill(grid, pal, cx - st_hw - 1, ty - 1, sz - half - 2, cx + st_hw + 2, ty + 7, sz + half + 3, 'smooth_stone')
        fill(grid, pal, cx - st_hw, ty, sz - half - 1, cx + st_hw + 1, ty + 6, sz + half + 2, 'air')
        # 两侧侧式站台（宽 5 格，高出轨面 1 格，方便 MTR 站台方块直接落位）
        for side in (-1, 1):
            px0 = cx + side * 5 if side > 0 else cx - st_hw
            px1 = cx + st_hw + 1 if side > 0 else cx - 4
            fill(grid, pal, px0, ty, sz - half, px1, ty + 1, sz + half + 1, 'smooth_quartz')
            # 站台边缘警示黄线
            edge_x = cx + 5 if side > 0 else cx - 5
            fill(grid, pal, edge_x, ty, sz - half, edge_x + 1, ty + 1, sz + half + 1, 'yellow_concrete')
        # 站台吊顶灯带
        for z in range(sz - half + 2, sz + half, 6):
            fill(grid, pal, cx - 7, ty + 5, z, cx - 6, ty + 6, z + 2, 'sea_lantern')
            fill(grid, pal, cx + 7, ty + 5, z, cx + 8, ty + 6, z + 2, 'sea_lantern')
            # 蓝色 1 号线主题色带
            fill(grid, pal, cx - st_hw, ty + 3, z - 2, cx - st_hw + 1, ty + 4, z + 4, 'blue_concrete')
            fill(grid, pal, cx + st_hw, ty + 3, z - 2, cx + st_hw + 1, ty + 4, z + 4, 'blue_concrete')

        # 地面玻璃采光出入口亭（位于主干道东侧人行道，不挡车行道）
        ex = cx + 7
        ez = sz - 6
        fill(grid, pal, ex, ty + 1, ez, ex + 4, 1, ez + 10, 'air')
        fill(grid, pal, ex - 1, 0, ez - 1, ex + 5, 4, ez + 11, 'light_blue_stained_glass')
        fill(grid, pal, ex, 0, ez, ex + 4, 3, ez + 10, 'air')
        fill(grid, pal, ex - 1, 4, ez - 1, ex + 5, 5, ez + 11, 'white_concrete')
        fill(grid, pal, ex, 3, ez - 1, ex + 4, 4, ez, 'blue_concrete')  # 1 号线标识牌
        # 简易下沉台阶连通站台与地面
        for step in range(10):
            sy = -step
            fill(grid, pal, ex + 1, sy - 1, ez + step, ex + 3, sy, ez + step + 1, 'smooth_quartz')


def build_elevated_line2(grid: np.ndarray, pal: Palette, plan: dict):
    """东西向高架 2 号线（Y=10 箱梁桥面，中央绿化带立柱 + 3 座玻璃拱顶高架站）。"""
    cfg = plan['transit']['line2_elevated']
    cz = cfg['center_z']
    dy = cfg['deck_y']
    hw = cfg['deck_half_width']
    x0, x1 = cfg['x_range']

    # 1. 高架箱梁与声屏障
    fill(grid, pal, x0, dy - 1, cz - hw, x1, dy + 1, cz + hw + 1, 'smooth_stone')
    fill(grid, pal, x0, dy + 1, cz - hw, x1, dy + 2, cz - hw + 1, 'light_gray_concrete')
    fill(grid, pal, x0, dy + 1, cz + hw, x1, dy + 2, cz + hw + 1, 'light_gray_concrete')
    fill(grid, pal, x0, dy + 2, cz - hw, x1, dy + 3, cz - hw + 1, 'glass_pane_ew')
    fill(grid, pal, x0, dy + 2, cz + hw, x1, dy + 3, cz + hw + 1, 'glass_pane_ew')
    # 预铺双线道床
    for dz in (-cfg['track_offset'], cfg['track_offset']):
        fill(grid, pal, x0, dy, cz + dz - 1, x1, dy + 1, cz + dz + 2, 'deepslate_tiles')

    # 2. 桥墩（落于东西主干道中央绿化带，避开主十字路口）
    for x in range(x0 + 4, x1 - 2, cfg['pillar_spacing']):
        if abs(x - plan['roads']['arterial_x'][0]) < 10:
            continue
        fill(grid, pal, x - 1, 0, cz - 1, x + 2, dy - 1, cz + 2, 'polished_andesite')
        # 顶部盖梁
        fill(grid, pal, x - 1, dy - 2, cz - hw + 1, x + 2, dy - 1, cz + hw, 'smooth_stone')

    # 3. 高架车站（含玻璃拱顶雨棚、站台安全黄线、红色 2 号线色带与落地立柱）
    for st in cfg['stations']:
        sx = st['x']
        half = st['platform_len'] // 2
        st_hw = 9
        # 扩宽车站承台
        fill(grid, pal, sx - half, dy - 1, cz - st_hw, sx + half + 1, dy + 1, cz + st_hw + 1, 'smooth_stone')
        # 清理轨行区净空
        fill(grid, pal, sx - half, dy + 1, cz - 4, sx + half + 1, dy + 7, cz + 5, 'air')
        # 两侧站台（高出轨面 1 格）
        for side in (-1, 1):
            pz0 = cz + 5 if side > 0 else cz - st_hw
            pz1 = cz + st_hw + 1 if side > 0 else cz - 4
            fill(grid, pal, sx - half, dy + 1, pz0, sx + half + 1, dy + 2, pz1, 'smooth_quartz')
            edge_z = cz + 5 if side > 0 else cz - 5
            fill(grid, pal, sx - half, dy + 1, edge_z, sx + half + 1, dy + 2, edge_z + 1, 'yellow_concrete')
            # 外侧通透玻璃幕墙 + 2 号线红色主题腰线
            wall_z = cz + st_hw if side > 0 else cz - st_hw
            fill(grid, pal, sx - half, dy + 2, wall_z, sx + half + 1, dy + 7, wall_z + 1, 'light_blue_stained_glass')
            fill(grid, pal, sx - half, dy + 5, wall_z, sx + half + 1, dy + 6, wall_z + 1, 'red_concrete')

        # 现代拱形钢结构屋顶
        for x in range(sx - half, sx + half + 1):
            is_rib = (x - (sx - half)) % 6 == 0
            roof_mat = 'white_concrete' if is_rib else 'light_blue_stained_glass'
            fill(grid, pal, x, dy + 7, cz - st_hw, x + 1, dy + 8, cz - 5, roof_mat)
            fill(grid, pal, x, dy + 7, cz + 6, x + 1, dy + 8, cz + st_hw + 1, roof_mat)
            fill(grid, pal, x, dy + 8, cz - 5, x + 1, dy + 9, cz + 6, 'white_concrete' if is_rib else 'cyan_stained_glass')
            if is_rib:
                fill(grid, pal, x, dy + 7, cz - 2, x + 1, dy + 8, cz + 3, 'sea_lantern')

        # 车站落地支撑柱（位于两侧人行道外缘，不挡马路）
        for px in (sx - half + 3, sx, sx + half - 3):
            if abs(px - plan['roads']['arterial_x'][0]) < 8:
                continue
            for pz in (cz - st_hw + 1, cz + st_hw - 1):
                fill(grid, pal, px, 0, pz, px + 2, dy - 1, pz + 2, 'polished_andesite')
