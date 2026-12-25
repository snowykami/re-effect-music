"""生成完整、独立（无卫星岛）、平整去小土包的 1:1 香港岛主岛（水平 1:1，垂直 1:2）。
同时输出彩色地形预览图、WorldPainter 16-bit 高度图，以及原生 Java 26.3 完整存档。"""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
import io
import json
import os
from pathlib import Path
import struct
import time
import zlib

import numpy as np
from PIL import Image
from nbtlib import Byte, Compound, File, Int, List, Long, LongArray, String, parse_nbt

SCRATCH_DTM = Path('/Users/sfkm/.gemini/antigravity/brain/bbaa5df1-221a-4345-a672-a1bdd860c2b8/scratch/hk-dtm/Whole_HK_DTM_5m.asc')
CACHE_ISLAND = SCRATCH_DTM.parent / 'hk_island_5m_clean.npz'
WORK_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = WORK_DIR.parents[1]
EXPORT_DIR = WORK_DIR / 'exports'
OUT_DIR = REPO_ROOT / 'engine/out/maps/HK-Island-1to1'
DATA_VERSION = Int(5023)

# 精确对齐 512m Region 网格，完整包住香港岛主岛 (E: 830008~844988, N: 806168~817372) 并留海域边距
ORIGIN_E = 829696   # 512 的整数倍附近对齐
ORIGIN_N = 805888
REGIONS_X = 31      # 31 * 512 = 15,872 m (E: 829,696 ~ 845,568)
REGIONS_Z = 23      # 23 * 512 = 11,776 m (N: 805,888 ~ 817,664)
WORLD_W = REGIONS_X * 512
WORLD_H = REGIONS_Z * 512

MC_MIN_Y = -64.0
MC_MAX_Y = 319.0
VERTICAL_SCALE = 0.5
SEA_FLOOR_Y = -12.0

NAMES = [
    'air',              # 0
    'bedrock',          # 1
    'stone',            # 2
    'water',            # 3
    'sand',             # 4
    'dirt',             # 5
    'grass_block',      # 6
    'andesite',         # 7
    'moss_block',       # 8
    'polished_andesite',# 9
    'oak_log',          # 10
    'oak_leaves',       # 11
]

BIOMES = Compound(palette=List[String](['minecraft:plains']))
AIR_STATE = Compound(palette=List[String](['minecraft:air']))
STONE_STATE = Compound(palette=List[String](['minecraft:stone']))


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


def masked_gaussian_smooth(elev: np.ndarray, mask: np.ndarray, sigma: float = 3.0) -> np.ndarray:
    """仅在陆地掩码内做归一化高斯平滑，消除小土包与 DTM 杂波，同时不拉低海岸线。"""
    m = mask.astype(np.float32)
    num = _gaussian_1d(_gaussian_1d(elev * m, sigma, axis=0), sigma, axis=1)
    den = _gaussian_1d(_gaussian_1d(m, sigma, axis=0), sigma, axis=1)
    res = np.zeros_like(elev, dtype=np.float32)
    valid = mask & (den > 1e-4)
    res[valid] = num[valid] / den[valid]
    return res


def extract_and_clean_island_5m() -> tuple[np.ndarray, np.ndarray]:
    """从官方 5m DTM 提取纯香港岛主岛，去除所有卫星岛与小土包，并整平低海拔滨海建城平地。"""
    if CACHE_ISLAND.is_file():
        d = np.load(CACHE_ISLAND)
        return d['elev'], d['mask']

    with SCRATCH_DTM.open('r', encoding='ascii') as f:
        hdr = {}
        for _ in range(6):
            k, v = f.readline().split()
            hdr[k.lower()] = float(v)
        ncols, nrows = int(hdr['ncols']), int(hdr['nrows'])
        xll, yll, cell, nodata = hdr['xllcorner'], hdr['yllcorner'], hdr['cellsize'], hdr['nodata_value']
        y_top = yll + nrows * cell

        # 读取覆盖 [ORIGIN_E, ORIGIN_E + WORLD_W] x [ORIGIN_N, ORIGIN_N + WORLD_H] 的 5m 网格
        w5 = WORLD_W // 5 + 4
        h5 = WORLD_H // 5 + 4
        c0 = int(round((ORIGIN_E - xll) / cell))
        r0 = int(round((y_top - (ORIGIN_N + WORLD_H)) / cell))
        c1 = min(ncols, c0 + w5)
        r1 = min(nrows, r0 + h5)

        rows = []
        for r in range(nrows):
            line = f.readline()
            if r < r0:
                continue
            if r >= r1:
                break
            vals = np.fromstring(line, sep=' ', dtype=np.float32)
            rows.append(vals[c0:c1])

    raw = np.stack(rows, axis=0)
    raw[raw <= nodata + 1] = 0.0
    land = raw > 0.15

    # 从太平山顶种子点 (E=833200, N=815200) 洪泛填充，只保留香港岛主岛（彻底剔除九龙和所有卫星岛）
    seed_c = int(round((833200 - (xll + c0 * cell)) / cell))
    seed_r = int(round(((y_top - r0 * cell) - 815200) / cell))
    H, W = land.shape
    mask = np.zeros((H, W), dtype=bool)
    q = deque([(seed_r, seed_c)])
    mask[seed_r, seed_c] = True
    while q:
        r, c = q.popleft()
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < H and 0 <= nc < W and land[nr, nc] and not mask[nr, nc]:
                mask[nr, nc] = True
                q.append((nr, nc))

    # 1. 强力去小土包：在陆地掩码内做 2 轮归一化高斯平滑（半径 ~15m），保留太平山雄伟主脊同时清掉零碎小土包
    smooth = masked_gaussian_smooth(raw, mask, sigma=3.2)
    smooth = masked_gaussian_smooth(smooth, mask, sigma=2.0)

    # 2. 低海拔滨海建城平地整平：
    #    - <= 10m 的滨海平地/谷地（中环、湾仔、铜锣湾、北角、太古、柴湾、跑马地）压平到柔和的 2.0m (MC Y=1)
    #    - 10m ~ 24m 使用平滑 S 曲线自然衔接半山坡地，无硬台阶
    #    - >= 24m 保留平滑后的宏大山体轮廓
    elev = smooth.copy()
    flat_h = 2.0  # MC Y = 1
    low = mask & (elev <= 10.0)
    elev[low] = flat_h
    trans = mask & (elev > 10.0) & (elev < 24.0)
    t = (elev[trans] - 10.0) / 14.0
    s = t * t * (3.0 - 2.0 * t)  # smoothstep
    elev[trans] = flat_h * (1.0 - s) + elev[trans] * s
    elev[~mask] = 0.0

    # 精确裁剪到 [WORLD_H // 5, WORLD_W // 5]
    tw, th = WORLD_W // 5, WORLD_H // 5
    elev = elev[:th, :tw]
    mask = mask[:th, :tw]

    np.savez_compressed(CACHE_ISLAND, elev=elev, mask=mask)
    return elev, mask


def render_preview(elev: np.ndarray, mask: np.ndarray, out_path: Path):
    step = 2
    e = elev[::step, ::step]
    m = mask[::step, ::step]
    dy, dx = np.gradient(e, 5.0 * step)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    shade = np.clip(
        np.sin(np.radians(42.0)) * np.cos(slope)
        + np.cos(np.radians(42.0)) * np.sin(slope) * np.cos(np.radians(315.0) - aspect),
        0.28,
        1.0,
    )
    rgb = np.zeros((*e.shape, 3), dtype=np.float32)
    rgb[~m] = [26, 68, 114]
    el = e[m]
    c = np.zeros((el.size, 3), dtype=np.float32)
    # 浅灰米色标出已整平的滨海建城平地，绿色为半山，褐灰为高崖
    is_flat = el <= 3.5
    t1 = np.clip((el - 3.5) / 25.0, 0, 1)
    t2 = np.clip((el - 28.5) / 180.0, 0, 1)
    t3 = np.clip((el - 210.0) / 340.0, 0, 1)
    c[:, 0] = 216 * (1 - t1) + 106 * t1 * (1 - t2) + 148 * t2 * (1 - t3) + 218 * t3
    c[:, 1] = 212 * (1 - t1) + 160 * t1 * (1 - t2) + 132 * t2 * (1 - t3) + 214 * t3
    c[:, 2] = 198 * (1 - t1) + 94 * t1 * (1 - t2) + 92 * t2 * (1 - t3) + 208 * t3
    c[is_flat] = [224, 222, 212]
    rgb[m] = c * shade[m, None]

    # 50m 等高线
    contour = m & (e > 15.0) & (
        (np.floor(e / 50.0) != np.floor(np.roll(e, 1, axis=0) / 50.0))
        | (np.floor(e / 50.0) != np.floor(np.roll(e, 1, axis=1) / 50.0))
    )
    rgb[contour] *= 0.55
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode='RGB').save(out_path)


def encode_section_states(sec_grid: np.ndarray) -> Compound:
    palette_idx, indices = np.unique(sec_grid.ravel(), return_inverse=True)
    if len(palette_idx) == 1:
        idx = int(palette_idx[0])
        if idx == 11:
            return Compound(palette=List[Compound]([Compound(
                id=String('minecraft:oak_leaves'),
                properties=Compound(persistent=String('true'), distance=String('7'), waterlogged=String('false')),
            )]))
        return Compound(palette=List[String](['minecraft:' + NAMES[idx]]))
    has_leaves = 11 in palette_idx
    if has_leaves:
        entries = [
            Compound(
                id=String('minecraft:oak_leaves'),
                properties=Compound(persistent=String('true'), distance=String('7'), waterlogged=String('false')),
            ) if int(i) == 11 else Compound({'': String('minecraft:' + NAMES[int(i)])})
            for i in palette_idx
        ]
        tag = Compound(palette=List[Compound](entries))
    else:
        tag = Compound(palette=List[String](['minecraft:' + NAMES[int(i)] for i in palette_idx]))
    bits = max(4, (len(palette_idx) - 1).bit_length())
    count = 64 // bits
    words = np.pad(indices, (0, -indices.size % count)).reshape(-1, count).astype(np.uint64)
    tag['data'] = LongArray(
        np.bitwise_or.reduce(words << (np.arange(count, dtype=np.uint64) * bits), axis=1).view(np.int64)
    )
    return tag


def build_region_from_5m(args):
    """由 5m 高程分片双三次插值到 1m (512x512) 并编码单个 .mca Region。"""
    rx, rz, patch_elev, patch_mask, region_dir = args
    # patch 含 2 格 5m 边缘 padding（10 格 1m），避免 Region 拼接处出现任何接缝
    pad5 = 2
    ph, pw = patch_elev.shape
    up_w, up_h = pw * 5, ph * 5
    e1 = np.array(Image.fromarray(patch_elev, mode='F').resize((up_w, up_h), resample=Image.Resampling.BICUBIC), dtype=np.float32)
    m1 = np.array(Image.fromarray(patch_mask.astype(np.uint8) * 255, mode='L').resize((up_w, up_h), resample=Image.Resampling.BILINEAR), dtype=np.uint8) >= 128

    p1 = pad5 * 5
    e1 = np.maximum(e1[p1 : p1 + 512, p1 : p1 + 512], 0.0)
    m1 = m1[p1 : p1 + 512, p1 : p1 + 512]

    hy_full = np.where(m1, np.clip(np.round(e1 * VERTICAL_SCALE), 1, 315), int(SEA_FLOOR_Y)).astype(np.int16)
    gy, gx = np.gradient(hy_full.astype(np.float32))
    slope_full = np.hypot(gx, gy)
    sea = hy_full < 0
    near_sea = (
        np.roll(sea, 1, axis=0) | np.roll(sea, -1, axis=0)
        | np.roll(sea, 1, axis=1) | np.roll(sea, -1, axis=1)
        | np.roll(sea, 2, axis=0) | np.roll(sea, -2, axis=0)
        | np.roll(sea, 2, axis=1) | np.roll(sea, -2, axis=1)
    )
    coast_full = (~sea) & near_sea & (hy_full <= 6)

    # 确定性伪随机掩码：用于山体苔藓斑块与亚热带林木点缀（消除纯草地塑料感）
    rng = np.random.default_rng(rx * 10007 + rz * 7919 + 2026)
    moss_noise = rng.random((512, 512)) < 0.28
    # 山坡林木分布（仅海拔 >= 12 格且坡度适中处，保持滨海平地 100% 干净方便建城）
    can_tree = (~sea) & (hy_full >= 12) & (slope_full < 0.65)
    tree_seed = can_tree & (rng.random((512, 512)) < 0.014)
    # 预计算树冠与树干高度层（相对地表偏移 +1..+5）
    tree_trunk = np.zeros((512, 512), dtype=bool)
    tree_leaf_low = np.zeros((512, 512), dtype=bool)
    tree_leaf_top = np.zeros((512, 512), dtype=bool)
    tys, txs = np.nonzero(tree_seed)
    for ty, tx in zip(tys.tolist(), txs.tolist()):
        if 2 <= ty < 510 and 2 <= tx < 510:
            tree_trunk[ty, tx] = True
            tree_leaf_low[ty - 2 : ty + 3, tx - 2 : tx + 3] = True
            tree_leaf_top[ty - 1 : ty + 2, tx - 1 : tx + 2] = True

    records = {}
    for lcz in range(32):
        z0 = lcz * 16
        for lcx in range(32):
            x0 = lcx * 16
            cx = rx * 32 + lcx
            cz = rz * 32 + lcz

            hy = hy_full[z0 : z0 + 16, x0 : x0 + 16]
            sl = slope_full[z0 : z0 + 16, x0 : x0 + 16]
            co = coast_full[z0 : z0 + 16, x0 : x0 + 16]
            mn = moss_noise[z0 : z0 + 16, x0 : x0 + 16]
            tr = tree_trunk[z0 : z0 + 16, x0 : x0 + 16]
            ll = tree_leaf_low[z0 : z0 + 16, x0 : x0 + 16]
            lt = tree_leaf_top[z0 : z0 + 16, x0 : x0 + 16]
            min_h = int(hy.min())
            eff_max = max(int(hy.max()) + 6, -1)

            sections = []
            for sy in range(-4, 32):
                y_bot = sy * 16
                y_top = y_bot + 15
                if sy == -4:
                    sec = np.full((16, 16, 16), 2, dtype=np.uint8)
                    sec[0, :, :] = 1
                    st = encode_section_states(sec)
                elif y_top < min_h - 4 and y_top < -12:
                    st = STONE_STATE
                elif y_bot > eff_max:
                    st = AIR_STATE
                else:
                    sec = np.zeros((16, 16, 16), dtype=np.uint8)
                    ys = np.arange(y_bot, y_bot + 16, dtype=np.int16)[:, None, None]
                    h3 = hy[None, :, :]
                    is_sea = h3 < 0

                    sec[ys <= h3 - 4] = 2
                    sec[is_sea & (ys <= h3) & (ys > h3 - 4)] = 4
                    sec[is_sea & (ys > h3) & (ys <= -1)] = 3

                    land = ~is_sea
                    steep = sl[None, :, :] >= 0.65
                    coastal = co[None, :, :]
                    mountain_moss = (h3 >= 8) & mn[None, :, :] & (~steep)

                    sub_mask = land & (ys < h3) & (ys > h3 - 4)
                    sec[sub_mask & steep] = 7
                    sec[sub_mask & (~steep)] = 5

                    top_mask = land & (ys == h3)
                    sec[top_mask] = 6                   # 统一自然草地（告别惨白平地）
                    sec[top_mask & mountain_moss] = 8   # 山坡混入苔藓块打破塑料感
                    sec[top_mask & coastal] = 9         # 仅海边 2 格保留石堤护岸
                    sec[top_mask & steep] = 7           # 陡崖裸露安山岩

                    # 山林乔木（仅树干+冠层，地表上方 1..5 格）
                    if tr.any() or ll.any():
                        sec[tr[None, :, :] & (ys > h3) & (ys <= h3 + 3)] = 10
                        sec[ll[None, :, :] & (ys >= h3 + 3) & (ys <= h3 + 4)] = 11
                        sec[lt[None, :, :] & (ys == h3 + 5)] = 11

                    st = encode_section_states(sec)
                sections.append(Compound(Y=Byte(sy), biomes=BIOMES, block_states=st))

            tag = Compound(
                DataVersion=DATA_VERSION,
                xPos=Int(cx),
                zPos=Int(cz),
                yPos=Int(-4),
                Status=String('minecraft:full'),
                LastUpdate=Long(0),
                InhabitedTime=Long(0),
                structures=Compound(References=Compound(), starts=Compound()),
                sections=List[Compound](sections),
                block_entities=List[Compound]([]),
                block_ticks=List[Compound]([]),
                fluid_ticks=List[Compound]([]),
                PostProcessing=List[List]([List([]) for _ in range(36)]),
            )
            buf = io.BytesIO()
            File(tag).write(buf)
            records[lcx + 32 * lcz] = zlib.compress(buf.getvalue())

    raw = bytearray(8192)
    for slot, data in records.items():
        sectors = (len(data) + 5 + 4095) // 4096
        struct.pack_into('>I', raw, 4 * slot, (len(raw) // 4096) * 256 + sectors)
        raw.extend(struct.pack('>IB', len(data) + 1, 2) + data)
        raw.extend(bytes(-len(raw) % 4096))
    out_file = Path(region_dir) / f'r.{rx}.{rz}.mca'
    out_file.write_bytes(raw)
    return out_file.name, len(raw)


def write_metadata_and_datapack():
    folder = OUT_DIR / 'data/minecraft'
    folder.mkdir(parents=True, exist_ok=True)
    # 坐标系: x = E - ORIGIN_E (829696), z = (ORIGIN_N + WORLD_H) - N = 817664 - N
    # 出生在中环海滨上空
    def to_mc(e, n):
        return int(round(e - ORIGIN_E)), int(round((ORIGIN_N + WORLD_H) - n))

    cx, cz = to_mc(834400, 816300)
    level = parse_nbt(f"""{{DataVersion:5023,version:19133,version_history:[5023],
      Version:{{Snapshot:0b,Series:"main",Id:5023,Name:"26.3"}},
      LevelName:"Hong Kong Island · 1:1",GameType:1,allowCommands:1b,initialized:1b,
      Time:0L,difficulty_settings:{{difficulty:"peaceful",hardcore:0b,locked:0b}},
      spawn:{{dimension:"minecraft:overworld",pos:[I;{cx},65,{cz}],yaw:15f,pitch:12f}}}}""")
    File({'Data': level}).save(OUT_DIR / 'level.dat', gzipped=True)

    ocean_snbt = (REPO_ROOT / 'works/metro-city/scene/ocean.snbt').read_text(encoding='utf-8')
    File(parse_nbt(ocean_snbt)).save(folder / 'world_gen_settings.dat', gzipped=True)

    rules = {
        'minecraft:advance_time': Byte(0),
        'minecraft:advance_weather': Byte(0),
        'minecraft:spawn_mobs': Byte(0),
        'minecraft:respawn_radius': Int(0),
    }
    for name, data in [
        ('game_rules', rules),
        ('world_clocks', {'minecraft:overworld': Compound(total_ticks=Long(6000))}),
        ('weather', dict(rain_time=Int(1), thunder_time=Int(1), raining=Byte(0), thundering=Byte(0), clear_weather_time=Int(1000000))),
    ]:
        File({'DataVersion': DATA_VERSION, 'data': Compound(data)}).save(folder / f'{name}.dat', gzipped=True)

    pack = OUT_DIR / 'datapacks/hk_island_spots'
    funcs = pack / 'data/hk/function'
    funcs.mkdir(parents=True, exist_ok=True)
    dim_dir = pack / 'data/minecraft/dimension_type'
    dim_dir.mkdir(parents=True, exist_ok=True)
    (dim_dir / 'overworld.json').write_text(json.dumps({
        'ambient_light': 0.0,
        'attributes': {
            'minecraft:audio/ambient_sounds': {
                'mood': {
                    'block_search_extent': 8,
                    'offset': 2.0,
                    'sound': 'minecraft:ambient.cave',
                    'tick_delay': 6000,
                }
            },
            'minecraft:audio/background_music': {
                'creative': {'max_delay': 24000, 'min_delay': 12000, 'sound': 'minecraft:music.creative'},
                'default': {'max_delay': 24000, 'min_delay': 12000, 'sound': 'minecraft:music.game'},
            },
            'minecraft:gameplay/bed_rule': {
                'can_set_spawn': 'always',
                'can_sleep': 'when_dark',
                'error_message': {'translate': 'block.minecraft.bed.no_sleep'},
            },
            'minecraft:gameplay/nether_portal_spawns_piglin': True,
            'minecraft:gameplay/respawn_anchor_works': False,
            'minecraft:gameplay/straw_bed_rule': {
                'can_set_spawn': 'never',
                'can_sleep': 'when_dark',
                'destroy_on_leave': True,
                'error_message': {'translate': 'block.minecraft.bed.no_sleep'},
            },
            'minecraft:visual/ambient_light_color': '#0a0a0a',
            'minecraft:visual/cloud_color': '#ccffffff',
            'minecraft:visual/cloud_height': 384.33,
            'minecraft:visual/fog_color': '#c0d8ff',
            'minecraft:visual/sky_color': '#78a7ff',
        },
        'coordinate_scale': 1.0,
        'default_clock': 'minecraft:overworld',
        'has_ceiling': False,
        'has_ender_dragon_fight': False,
        'has_skylight': True,
        'height': 576,
        'infiniburn': '#minecraft:infiniburn_overworld',
        'logical_height': 576,
        'min_y': -64,
        'monster_spawn_block_light_limit': 0,
        'monster_spawn_light_level': {'type': 'minecraft:uniform', 'max_inclusive': 7, 'min_inclusive': 0},
        'timelines': '#minecraft:in_overworld',
    }, indent=2) + '\n', encoding='utf-8')
    (pack / 'pack.mcmeta').write_text(
        json.dumps({'pack': {'min_format': 121, 'max_format': 121, 'description': 'Hong Kong Island 1:1 viewpoints & Y=-64..511'}}),
        encoding='utf-8',
    )
    coords = {
        'kennedy': (831200, 816100, 45, -75, 10),     # 坚尼地城
        'central': (834400, 816300, 55, 15, 12),      # 中环海滨
        'peak': (833200, 815200, 290, -120, 20),      # 太平山顶
        'wanchai': (835800, 816000, 55, 45, 12),      # 湾仔
        'causeway': (837200, 816200, 55, 65, 12),     # 铜锣湾
        'northpoint': (838800, 817100, 55, 90, 12),   # 北角/太古
        'chaiwan': (842800, 814500, 65, 120, 14),     # 柴湾
        'aberdeen': (833800, 812100, 65, -160, 14),   # 香港仔
        'repulse': (838200, 811200, 65, -160, 14),    # 浅水湾
        'stanley': (839900, 809100, 65, 180, 14),     # 赤柱
        'sheko': (844000, 810600, 75, 90, 16),        # 石澳
    }
    for name, (e, n, y, yaw, pitch) in coords.items():
        x, z = to_mc(e, n)
        (funcs / f'{name}.mcfunction').write_text(f'tp @s {x} {y} {z} {yaw} {pitch}\n', encoding='utf-8')
    for name, t in [('day', 6000), ('sunset', 12500), ('night', 18000)]:
        (funcs / f'{name}.mcfunction').write_text(f'time set {t}\n', encoding='utf-8')


def main():
    t0 = time.time()
    elev5, mask5 = extract_and_clean_island_5m()
    print(f'香港岛主岛提取与去噪整平完成: 5m shape={elev5.shape}, 陆地面积={mask5.sum()*25/1e6:.2f} km^2, max={elev5.max():.1f}m', flush=True)

    # 1. 保存彩色地形预览图与 WorldPainter 5m 16-bit 高度图
    render_preview(elev5, mask5, WORK_DIR / 'preview_hk_island_clean.png')
    mc_y5 = np.where(mask5, np.clip(elev5 * VERTICAL_SCALE, 1.0, 315.0), SEA_FLOOR_Y)
    u16 = np.round(np.clip((mc_y5 - MC_MIN_Y) / (MC_MAX_Y - MC_MIN_Y), 0.0, 1.0) * 65535.0).astype(np.uint16)
    wp_png = EXPORT_DIR / f'hk_island_clean_5m_{elev5.shape[1]}x{elev5.shape[0]}_16bit.png'
    wp_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(u16).save(wp_png)

    # 2. 筛选包含陆地（及向外 1 圈海岸缓冲）的 Region，跳过纯外海 Region
    has_land = np.zeros((REGIONS_Z, REGIONS_X), dtype=bool)
    for rz in range(REGIONS_Z):
        for rx in range(REGIONS_X):
            r0 = int(round(rz * 512 / 5))
            r1 = min(mask5.shape[0], int(round((rz + 1) * 512 / 5)))
            c0 = int(round(rx * 512 / 5))
            c1 = min(mask5.shape[1], int(round((rx + 1) * 512 / 5)))
            if mask5[r0:r1, c0:c1].any():
                has_land[rz, rx] = True

    # 向外扩 1 圈海域缓冲，确保海岸过渡自然（再往外由超平坦海面自动接管）
    keep = has_land.copy()
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            keep |= np.roll(np.roll(has_land, dr, axis=0), dc, axis=1)
    # 修正 roll 边界回绕
    keep[0, :] = has_land[0, :] | has_land[1, :]
    keep[-1, :] = has_land[-1, :] | has_land[-2, :]
    keep[:, 0] = has_land[:, 0] | has_land[:, 1]
    keep[:, -1] = has_land[:, -1] | has_land[:, -2]

    # 对 5m 网格加 2 格边界 padding 供双三次无接缝插值
    pad5 = 2
    ep = np.pad(elev5, pad5, mode='constant', constant_values=0.0)
    mp = np.pad(mask5, pad5, mode='constant', constant_values=False)

    region_dir = OUT_DIR / 'dimensions/minecraft/overworld/region'
    if region_dir.exists():
        for old in region_dir.glob('r.*.*.mca'):
            old.unlink()
    region_dir.mkdir(parents=True, exist_ok=True)

    tasks = []
    for rz in range(REGIONS_Z):
        for rx in range(REGIONS_X):
            if not keep[rz, rx]:
                continue
            r0 = int(round(rz * 512 / 5))
            c0 = int(round(rx * 512 / 5))
            # 512m / 5m = 102.4，取 103 格 + 左右各 pad5，再精确 resize
            ph = 103 + 2 * pad5
            pw = 103 + 2 * pad5
            sub_e = ep[r0 : r0 + ph, c0 : c0 + pw]
            sub_m = mp[r0 : r0 + ph, c0 : c0 + pw]
            if sub_e.shape != (ph, pw):
                sub_e = np.pad(sub_e, ((0, ph - sub_e.shape[0]), (0, pw - sub_e.shape[1])), mode='constant')
                sub_m = np.pad(sub_m, ((0, ph - sub_m.shape[0]), (0, pw - sub_m.shape[1])), mode='constant')
            tasks.append((rx, rz, sub_e, sub_m, str(region_dir)))

    workers = min(os.cpu_count() or 4, 10)
    print(f'开始并行导出完整香港岛 1:1: {len(tasks)}/{REGIONS_X*REGIONS_Z} 个有效 Region ({workers} 进程)...', flush=True)
    total_bytes = 0
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for name, sz in ex.map(build_region_from_5m, tasks):
            total_bytes += sz

    write_metadata_and_datapack()
    dt = time.time() - t0
    print(f'完整香港岛 1:1 导出完成: {OUT_DIR} ({len(tasks)} 个 mca, {total_bytes/1024/1024:.1f} MB, 耗时 {dt:.1f}s)')


if __name__ == '__main__':
    main()
