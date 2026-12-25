"""从香港地政总署官方 5m DTM (EPSG:2326) 提取 1:1 维港核心区与整图区域，
输出 WorldPainter 标准 16-bit 高度图 PNG 与彩色晕渲等高线预览图。"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw

SCRATCH_DTM = Path('/Users/sfkm/.gemini/antigravity/brain/bbaa5df1-221a-4345-a672-a1bdd860c2b8/scratch/hk-dtm/Whole_HK_DTM_5m.asc')
CACHE_NPY = SCRATCH_DTM.parent / 'hk_bbox_5m.npy'
WORK_DIR = Path(__file__).resolve().parents[1]
EXPORT_DIR = WORK_DIR / 'exports'

# 整张截图范围在 EPSG:2326 (HK1980 Grid, 米) 中的边界：
# 东西 21.0 km (828,000 ~ 849,000)，南北 16.0 km (809,000 ~ 825,000)
FULL_E0, FULL_E1 = 828000, 849000
FULL_N0, FULL_N1 = 809000, 825000

# 第一期 1:1 维港核心区（4096m x 3072m = 256 x 192 区块）：
# 完整覆盖：上环/港大 -> 中环 -> 金钟 -> 湾仔 -> 铜锣湾 + 太平山全貌 + 维港 + 尖沙咀 -> 佐敦 -> 红磡
CORE_E0, CORE_N0 = 832800, 814500
CORE_W, CORE_H = 4096, 3072  # 1 像素 = 1 米 = 1 MC 方块

# MC 26.3 主世界垂直映射（水平 1:1，垂直 1:2，海平面 Y=0）
MC_MIN_Y = -64.0
MC_MAX_Y = 319.0
VERTICAL_SCALE = 0.5  # 现实 1m -> 0.5 格（太平山 552m -> Y=276）
SEA_FLOOR_Y = -12.0   # 海域统一基床（方便海底隧道施工）


def load_bbox_5m() -> tuple[np.ndarray, dict]:
    """流式读取 Whole_HK_DTM_5m.asc 中 FULL_E/N 范围内的 5m 高程数组（北上南下）。"""
    meta_path = CACHE_NPY.with_suffix('.json')
    if CACHE_NPY.is_file() and meta_path.is_file():
        return np.load(CACHE_NPY), json.loads(meta_path.read_text(encoding='utf-8'))

    with SCRATCH_DTM.open('r', encoding='ascii') as f:
        header = {}
        for _ in range(6):
            k, v = f.readline().split()
            header[k.lower()] = float(v)
        ncols = int(header['ncols'])
        nrows = int(header['nrows'])
        xll = header['xllcorner']
        yll = header['yllcorner']
        cell = header['cellsize']
        nodata = header['nodata_value']
        y_top = yll + nrows * cell

        col0 = max(0, int((FULL_E0 - xll) / cell))
        col1 = min(ncols, int((FULL_E1 - xll) / cell))
        row0 = max(0, int((y_top - FULL_N1) / cell))
        row1 = min(nrows, int((y_top - FULL_N0) / cell))

        rows = []
        for r in range(nrows):
            line = f.readline()
            if r < row0:
                continue
            if r >= row1:
                break
            vals = np.fromstring(line, sep=' ', dtype=np.float32)
            rows.append(vals[col0:col1])

    arr = np.stack(rows, axis=0)
    arr[arr <= nodata + 1] = 0.0
    meta = {
        'e0': xll + col0 * cell,
        'e1': xll + col1 * cell,
        'n0': y_top - row1 * cell,
        'n1': y_top - row0 * cell,
        'cell': cell,
        'shape': list(arr.shape),
    }
    np.save(CACHE_NPY, arr)
    meta_path.write_text(json.dumps(meta, indent=2), encoding='utf-8')
    return arr, meta


def elevation_to_mc_y(elev_m: np.ndarray) -> np.ndarray:
    """将现实海拔（米）映射为 MC Y 坐标：海面(<=0.2m)压成浅海床，陆地按 1:2 缩放。"""
    y = elev_m * VERTICAL_SCALE
    # 官方 5m DTM 海面编码为 0；为方便 WorldPainter 自动识别海洋并铺水，将 <=0.15m 设为海床 Y=-12
    sea = elev_m <= 0.15
    y = np.where(sea, SEA_FLOOR_Y, np.clip(y + 1.0, 1.0, MC_MAX_Y))
    return y


def save_16bit_heightmap(mc_y: np.ndarray, out_path: Path):
    """按线性映射 Y in [-64, 319] -> uint16 [0, 65535] 保存 WorldPainter 16-bit PNG。"""
    norm = np.clip((mc_y - MC_MIN_Y) / (MC_MAX_Y - MC_MIN_Y), 0.0, 1.0)
    u16 = np.round(norm * 65535.0).astype(np.uint16)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(u16).save(out_path)


def render_shaded_relief(elev_m: np.ndarray, out_path: Path, cell_m: float, highlight_box=None, max_dim: int = 1600):
    """生成带山体阴影、等高线与海陆分层的彩色预览图。"""
    h, w = elev_m.shape
    step = max(1, int(max(h, w) / max_dim))
    e = elev_m[::step, ::step]
    eff_cell = cell_m * step

    # 计算光照山体阴影（西北光）
    dy, dx = np.gradient(e, eff_cell)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    az = np.radians(315.0)
    alt = np.radians(42.0)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    shade = np.clip(shade, 0.25, 1.0)

    # 海陆高程着色
    rgb = np.zeros((*e.shape, 3), dtype=np.float32)
    sea = e <= 0.15
    # 浅海蓝
    rgb[sea] = [28, 72, 118]
    land = ~sea
    el = e[land]
    # 0~25m 滨海平地(浅沙绿) -> 25~180m 半山(翠绿) -> 180~400m 山腰(橄榄/岩褐) -> 400m+ 峰顶(灰岩)
    c = np.zeros((el.size, 3), dtype=np.float32)
    t1 = np.clip(el / 30.0, 0, 1)
    t2 = np.clip((el - 30.0) / 170.0, 0, 1)
    t3 = np.clip((el - 200.0) / 350.0, 0, 1)
    c[:, 0] = 212 * (1 - t1) + 110 * t1 * (1 - t2) + 148 * t2 * (1 - t3) + 215 * t3
    c[:, 1] = 204 * (1 - t1) + 162 * t1 * (1 - t2) + 132 * t2 * (1 - t3) + 210 * t3
    c[:, 2] = 172 * (1 - t1) + 96 * t1 * (1 - t2) + 92 * t2 * (1 - t3) + 204 * t3
    rgb[land] = c * shade[land, None]

    # 叠加 50m 主等高线
    contour = (e > 5.0) & ((np.floor(e / 50.0) != np.floor(np.roll(e, 1, axis=0) / 50.0)) |
                           (np.floor(e / 50.0) != np.floor(np.roll(e, 1, axis=1) / 50.0)))
    rgb[contour] = rgb[contour] * 0.55

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode='RGB')
    if highlight_box is not None:
        draw = ImageDraw.Draw(img)
        x0, y0, x1, y1 = [int(v / step) for v in highlight_box]
        draw.rectangle([x0, y0, x1, y1], outline=(255, 72, 56), width=3)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def main():
    arr_5m, meta = load_bbox_5m()
    print(f"已加载官方 5m DTM 区域: shape={arr_5m.shape}, E=[{meta['e0']:.0f},{meta['e1']:.0f}], N=[{meta['n0']:.0f},{meta['n1']:.0f}], max={arr_5m.max():.1f}m")

    # 1. 导出整张截图 5m 原生网格 16-bit 高度图（4200 x 3200）
    full_mc_y = elevation_to_mc_y(arr_5m)
    full_png = EXPORT_DIR / f"hk_full_bbox_5m_{arr_5m.shape[1]}x{arr_5m.shape[0]}_16bit.png"
    save_16bit_heightmap(full_mc_y, full_png)

    # 2. 精确裁出 1:1 维港核心区（4096m x 3072m），双三次插值升采样 5m -> 1m
    c0 = int(round((CORE_E0 - meta['e0']) / meta['cell']))
    c1 = int(round((CORE_E0 + CORE_W - meta['e0']) / meta['cell']))
    r0 = int(round((meta['n1'] - (CORE_N0 + CORE_H)) / meta['cell']))
    r1 = int(round((meta['n1'] - CORE_N0) / meta['cell']))
    core_5m = arr_5m[r0:r1, c0:c1]

    # 先按原始高程双三次升采样到 1m（4096 x 3072），保持陆地平滑无 5m 锯齿，同时保留清晰海岸线
    core_1m = np.array(
        Image.fromarray(core_5m, mode='F').resize((CORE_W, CORE_H), resample=Image.Resampling.BICUBIC),
        dtype=np.float32,
    )
    # 抑制插值过冲
    core_1m = np.maximum(core_1m, 0.0)
    core_mc_y = elevation_to_mc_y(core_1m)
    core_png = EXPORT_DIR / f"hk_victoria_1to1_{CORE_W}x{CORE_H}_16bit.png"
    save_16bit_heightmap(core_mc_y, core_png)

    # 3. 输出彩色晕渲 + 等高线预览图
    render_shaded_relief(arr_5m, WORK_DIR / 'preview_full_bbox.png', cell_m=5.0, highlight_box=(c0, r0, c1, r1))
    render_shaded_relief(core_1m, WORK_DIR / 'preview_victoria_1to1.png', cell_m=1.0)

    # 4. 写入 WorldPainter 导入说明与坐标系元数据
    info = {
        'crs': 'EPSG:2326 (Hong Kong 1980 Grid)',
        'source': 'Hong Kong Lands Department 5m DTM (Whole_HK_DTM_5m)',
        'vertical_scale': '1:2 (1m real = 0.5 MC block, sea level Y=0, sea floor Y=-12)',
        'worldpainter_import': {
            'heightmap_bit_depth': '16-bit grayscale PNG',
            'mc_world_min_y': int(MC_MIN_Y),
            'mc_world_max_y': int(MC_MAX_Y),
            'image_low_value': 0,
            'world_low_level': int(MC_MIN_Y),
            'image_high_value': 65535,
            'world_high_level': int(MC_MAX_Y),
            'water_level': 0,
        },
        'core_1to1': {
            'file': core_png.name,
            'blocks': [CORE_W, CORE_H],
            'chunks': [CORE_W // 16, CORE_H // 16],
            'easting_range': [CORE_E0, CORE_E0 + CORE_W],
            'northing_range': [CORE_N0, CORE_N0 + CORE_H],
            'max_elevation_m': float(core_1m.max()),
            'max_mc_y': float(core_mc_y.max()),
        },
        'full_bbox_5m': {
            'file': full_png.name,
            'pixels': [int(arr_5m.shape[1]), int(arr_5m.shape[0])],
            'note': 'WorldPainter 导入 Scale=100% 为 1:5 鸟瞰预览；Scale=250% 为 1:2；Scale=500% 为全图 1:1',
            'max_elevation_m': float(arr_5m.max()),
            'max_mc_y': float(full_mc_y.max()),
        },
    }
    (WORK_DIR / 'terrain_meta.json').write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"核心 1:1 高度图: {core_png} (max elev={core_1m.max():.1f}m -> MC Y={core_mc_y.max():.1f})")
    print(f"全区 5m 高度图: {full_png} (max elev={arr_5m.max():.1f}m -> MC Y={full_mc_y.max():.1f})")


if __name__ == '__main__':
    main()
