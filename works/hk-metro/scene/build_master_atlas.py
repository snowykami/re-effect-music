"""生成全港单一事实来源（Master Atlas）资产：
1. hk_master_5m_raw_16bit.png   (12751x9601, 原始 5m DTM, 线性编码 -20m..1000m -> 0..65535)
2. hk_master_5m_clean_16bit.png (12751x9601, 去小土包 + 滨海建城平地整平版, 同编码)
3. hk_master_grid_reference.png (带全局唯一 Region r.X.Z 网格、EPSG:2326 坐标与地标标注的高清规划图)
4. master_manifest.json         (全港唯一坐标系与无损换算公式)
"""
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image, ImageDraw

SCRATCH_DTM = Path('/Users/sfkm/.gemini/antigravity/brain/bbaa5df1-221a-4345-a672-a1bdd860c2b8/scratch/hk-dtm/Whole_HK_DTM_5m.asc')
WORK_DIR = Path(__file__).resolve().parents[1]
MASTER_DIR = WORK_DIR / 'master'

# 16-bit 无损高程编码范围（现实米）：精度 = 1020 / 65535 ≈ 0.0156 米（1.5 厘米）
ELEV_MIN_M = -20.0
ELEV_MAX_M = 1000.0

# 全局唯一 MC 坐标原点（锁定 EPSG:2326 整数坐标，确保全香港任意 Region 编号 r.rx.rz 永久唯一）
# Global MC X = round(E - GLOBAL_ORIGIN_E)
# Global MC Z = round(GLOBAL_ORIGIN_N - N)
# 这样东向为 +X，南向为 +Z，与 Minecraft 指南针 100% 一致！
GLOBAL_ORIGIN_E = 800000
GLOBAL_ORIGIN_N = 848000


def _gaussian_1d(arr: np.ndarray, sigma: float, axis: int) -> np.ndarray:
    radius = int(np.ceil(3.0 * sigma))
    x = np.arange(-radius, radius + 1, dtype=np.float32)
    kernel = np.exp(-0.5 * (x / sigma) ** 2)
    kernel /= kernel.sum()
    pad_width = [(0, 0)] * arr.ndim
    pad_width[axis] = (radius, radius)
    padded = np.pad(arr, pad_width, mode='edge')
    out = np.zeros_like(arr, dtype=np.float32)
    for i, w in enumerate(kernel):
        sl = [slice(None)] * arr.ndim
        sl[axis] = slice(i, i + arr.shape[axis])
        out += w * padded[tuple(sl)]
    return out


def masked_gaussian_smooth(elev: np.ndarray, mask: np.ndarray, sigma: float) -> np.ndarray:
    m = mask.astype(np.float32)
    num = _gaussian_1d(_gaussian_1d(elev * m, sigma, axis=0), sigma, axis=1)
    den = _gaussian_1d(_gaussian_1d(m, sigma, axis=0), sigma, axis=1)
    res = np.zeros_like(elev, dtype=np.float32)
    valid = mask & (den > 1e-4)
    res[valid] = num[valid] / den[valid]
    return res


def encode_elev_u16(elev_m: np.ndarray, land_mask: np.ndarray) -> np.ndarray:
    """将海拔（米）编码为 uint16：海域统一设为 -12.0m，陆地保留真实米数。"""
    val = np.where(land_mask, elev_m, -12.0)
    norm = np.clip((val - ELEV_MIN_M) / (ELEV_MAX_M - ELEV_MIN_M), 0.0, 1.0)
    return np.round(norm * 65535.0).astype(np.uint16)


def load_whole_hk_5m() -> tuple[np.ndarray, dict]:
    print('正在解析全港 5m DTM (12751 x 9601)...', flush=True)
    with SCRATCH_DTM.open('r', encoding='ascii') as f:
        hdr = {}
        for _ in range(6):
            k, v = f.readline().split()
            hdr[k.lower()] = float(v)
        ncols, nrows = int(hdr['ncols']), int(hdr['nrows'])
        nodata = hdr['nodata_value']
        arr = np.empty((nrows, ncols), dtype=np.float32)
        for r in range(nrows):
            arr[r] = np.fromstring(f.readline(), sep=' ', dtype=np.float32)
    arr[arr <= nodata + 1] = 0.0
    return arr, hdr


def render_grid_reference(elev: np.ndarray, mask: np.ndarray, hdr: dict, out_path: Path):
    """生成 4x 降采样（3188x2400）的全港彩色晕渲 + Region (rx, rz) 网格 + 地标规划参考图。"""
    step = 4
    e = elev[::step, ::step]
    m = mask[::step, ::step]
    dy, dx = np.gradient(e, hdr['cellsize'] * step)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    shade = np.clip(
        np.sin(np.radians(42.0)) * np.cos(slope)
        + np.cos(np.radians(42.0)) * np.sin(slope) * np.cos(np.radians(315.0) - aspect),
        0.28,
        1.0,
    )
    rgb = np.zeros((*e.shape, 3), dtype=np.float32)
    rgb[~m] = [24, 62, 106]
    el = e[m]
    c = np.zeros((el.size, 3), dtype=np.float32)
    is_flat = el <= 3.5
    t1 = np.clip((el - 3.5) / 30.0, 0, 1)
    t2 = np.clip((el - 33.5) / 220.0, 0, 1)
    t3 = np.clip((el - 250.0) / 650.0, 0, 1)
    c[:, 0] = 216 * (1 - t1) + 104 * t1 * (1 - t2) + 148 * t2 * (1 - t3) + 230 * t3
    c[:, 1] = 212 * (1 - t1) + 158 * t1 * (1 - t2) + 132 * t2 * (1 - t3) + 226 * t3
    c[:, 2] = 198 * (1 - t1) + 92 * t1 * (1 - t2) + 92 * t2 * (1 - t3) + 222 * t3
    c[is_flat] = [224, 222, 210]
    rgb[m] = c * shade[m, None]

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode='RGB')
    draw = ImageDraw.Draw(img)

    xll = hdr['xllcorner']
    y_top = hdr['yllcorner'] + hdr['nrows'] * hdr['cellsize']
    px_per_m = 1.0 / (hdr['cellsize'] * step)

    def en_to_px(e_val, n_val):
        return int(round((e_val - xll) * px_per_m)), int(round((y_top - n_val) * px_per_m))

    # 画每 4 个 Region (2048m) 的主网格线与每 1 个 Region (512m) 的次网格线
    max_rx = int(hdr['ncols'] * hdr['cellsize'] // 512)
    max_rz = int(hdr['nrows'] * hdr['cellsize'] // 512)
    for rx in range(0, max_rx + 1, 2):
        e_val = GLOBAL_ORIGIN_E + rx * 512
        px, _ = en_to_px(e_val, GLOBAL_ORIGIN_N)
        is_major = (rx % 8 == 0)
        col = (255, 255, 255) if is_major else (120, 145, 170)
        draw.line([(px, 0), (px, img.height)], fill=col, width=2 if is_major else 1)
        if is_major:
            draw.text((px + 4, 6), f'rx={rx}\nE{e_val//1000}k', fill=(255, 240, 160))

    for rz in range(0, max_rz + 1, 2):
        n_val = GLOBAL_ORIGIN_N - rz * 512
        _, py = en_to_px(GLOBAL_ORIGIN_E, n_val)
        is_major = (rz % 8 == 0)
        col = (255, 255, 255) if is_major else (120, 145, 170)
        draw.line([(0, py), (img.width, py)], fill=col, width=2 if is_major else 1)
        if is_major:
            draw.text((6, py + 4), f'rz={rz} N{n_val//1000}k', fill=(255, 240, 160))

    # 标出用户截图的 21km x 16km 核心都市区（黄框）与已建香港岛主岛范围（红框）
    bx0, by0 = en_to_px(828000, 825000)
    bx1, by1 = en_to_px(849000, 809000)
    draw.rectangle([bx0, by0, bx1, by1], outline=(255, 215, 64), width=3)
    draw.text((bx0 + 8, by0 + 8), 'Target Metro Zone (21x16km)', fill=(255, 230, 100))

    hx0, hy0 = en_to_px(829696, 817664)
    hx1, hy1 = en_to_px(845568, 805888)
    draw.rectangle([hx0, hy0, hx1, hy1], outline=(255, 76, 60), width=3)
    draw.text((hx0 + 8, hy1 - 18), 'HK Island 1:1', fill=(255, 110, 96))

    # 主要地标点
    landmarks = [
        ('Central', 834400, 816300),
        ('Peak 552m', 833200, 815200),
        ('TST', 835400, 817400),
        ('Lion Rock', 837400, 823500),
        ('TKO', 844500, 819500),
        ('Tsing Yi', 828800, 823500),
        ('Tai Mo Shan 957m', 830600, 830100),
        ('Airport', 810500, 818800),
        ('Stanley', 839900, 809100),
    ]
    for label, le, ln in landmarks:
        lx, ly = en_to_px(le, ln)
        draw.ellipse([lx - 4, ly - 4, lx + 4, ly + 4], fill=(255, 64, 64), outline=(255, 255, 255))
        draw.text((lx + 7, ly - 6), label, fill=(255, 255, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def main():
    t0 = time.time()
    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    raw, hdr = load_whole_hk_5m()
    mask = raw > 0.15
    print(f'读取完成: shape={raw.shape}, max={raw.max():.1f}m (耗时 {time.time()-t0:.1f}s)', flush=True)

    # 1. 保存全港原始 16-bit 无损母图
    raw_png = MASTER_DIR / f'hk_master_5m_raw_{raw.shape[1]}x{raw.shape[0]}_16bit.png'
    Image.fromarray(encode_elev_u16(raw, mask)).save(raw_png)
    print(f'已保存原始母图: {raw_png}', flush=True)

    # 2. 生成全港去小土包 + 滨海建城平地整平版 16-bit 母图
    smooth = masked_gaussian_smooth(raw, mask, sigma=3.0)
    smooth = masked_gaussian_smooth(smooth, mask, sigma=1.8)
    clean = smooth.copy()
    flat_h = 2.0
    low = mask & (clean <= 10.0)
    clean[low] = flat_h
    trans = mask & (clean > 10.0) & (clean < 24.0)
    t = (clean[trans] - 10.0) / 14.0
    s = t * t * (3.0 - 2.0 * t)
    clean[trans] = flat_h * (1.0 - s) + clean[trans] * s
    clean[~mask] = 0.0

    clean_png = MASTER_DIR / f'hk_master_5m_clean_{raw.shape[1]}x{raw.shape[0]}_16bit.png'
    Image.fromarray(encode_elev_u16(clean, mask)).save(clean_png)
    print(f'已保存整平母图: {clean_png}', flush=True)

    # 3. 生成全港带全局 Region 网格和地标的规划参考图
    ref_png = MASTER_DIR / 'hk_master_grid_reference.png'
    render_grid_reference(clean, mask, hdr, ref_png)
    print(f'已保存规划参考图: {ref_png}', flush=True)

    # 4. 固化全局坐标系 manifest
    y_top = hdr['yllcorner'] + hdr['nrows'] * hdr['cellsize']
    manifest = {
        'description': 'Whole Hong Kong 5m Master Heightmap Atlas (Single Source of Truth)',
        'source': 'Hong Kong Lands Department Whole_HK_DTM_5m (EPSG:2326)',
        'image_size_px': [int(hdr['ncols']), int(hdr['nrows'])],
        'cellsize_m': hdr['cellsize'],
        'bounds_epsg2326': {
            'e_min': hdr['xllcorner'],
            'e_max': hdr['xllcorner'] + hdr['ncols'] * hdr['cellsize'],
            'n_min': hdr['yllcorner'],
            'n_max': y_top,
        },
        'elevation_encoding_16bit': {
            'format': 'uint16 grayscale PNG (0..65535)',
            'min_meters': ELEV_MIN_M,
            'max_meters': ELEV_MAX_M,
            'sea_encoded_meters': -12.0,
            'decode_formula': 'meters = pixel / 65535.0 * 1020.0 - 20.0',
        },
        'global_mc_grid_1to1': {
            'origin_epsg2326': [GLOBAL_ORIGIN_E, GLOBAL_ORIGIN_N],
            'formula': {
                'mc_x': 'round(E - 800000)',
                'mc_z': 'round(848000 - N)',
                'region_rx': 'floor(mc_x / 512)',
                'region_rz': 'floor(mc_z / 512)',
            },
            'note': '任何后续裁切/扩张均按此全局 r.rx.rz 编号生成，可直接丢入同一 saves/region/ 无缝拼接',
        },
        'files': {
            'raw_heightmap': raw_png.name,
            'clean_heightmap': clean_png.name,
            'grid_reference': ref_png.name,
        },
    }
    (MASTER_DIR / 'master_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'全部完成，总耗时 {time.time()-t0:.1f}s')


if __name__ == '__main__':
    main()
