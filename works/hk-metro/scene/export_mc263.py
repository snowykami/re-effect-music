"""将 1:1 维港核心高程（4096x3072）按 512x512 Region 多核流式导出为原生 Java 26.3 存档。
严格对齐 EPSG:2326 坐标系，后续扩建相邻 Region 直接无缝拼接。"""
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

WORK_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = WORK_DIR.parents[1]
HEIGHTMAP_PNG = WORK_DIR / 'exports/hk_victoria_1to1_4096x3072_16bit.png'
OUT_DIR = REPO_ROOT / 'engine/out/maps/HK-Victoria-1to1'
DATA_VERSION = Int(5023)

# 方块调色板（固定索引）
NAMES = [
    'air',              # 0
    'bedrock',          # 1
    'stone',            # 2
    'water',            # 3
    'sand',             # 4
    'dirt',             # 5
    'grass_block',      # 6
    'andesite',         # 7
    'smooth_stone',     # 8
    'polished_andesite',# 9
]

BIOMES = Compound(palette=List[String](['minecraft:plains']))
AIR_STATE = Compound(palette=List[String](['minecraft:air']))
STONE_STATE = Compound(palette=List[String](['minecraft:stone']))
WATER_STATE = Compound(palette=List[String](['minecraft:water']))


def encode_section_states(sec_grid: np.ndarray) -> Compound:
    palette_idx, indices = np.unique(sec_grid.ravel(), return_inverse=True)
    if len(palette_idx) == 1:
        return Compound(palette=List[String](['minecraft:' + NAMES[int(palette_idx[0])]]))
    tag = Compound(palette=List[String](['minecraft:' + NAMES[int(i)] for i in palette_idx]))
    bits = max(4, (len(palette_idx) - 1).bit_length())
    count = 64 // bits
    words = np.pad(indices, (0, -indices.size % count)).reshape(-1, count).astype(np.uint64)
    tag['data'] = LongArray(
        np.bitwise_or.reduce(words << (np.arange(count, dtype=np.uint64) * bits), axis=1).view(np.int64)
    )
    return tag


def build_region(args):
    """生成单个 512x512 (32x32 区块) Region 的 .mca 文件。"""
    rx, rz, sub_y, sub_slope, sub_coast, region_dir = args
    records = {}

    for lcz in range(32):
        z0 = lcz * 16
        for lcx in range(32):
            x0 = lcx * 16
            cx = rx * 32 + lcx
            cz = rz * 32 + lcz

            hy = sub_y[z0 : z0 + 16, x0 : x0 + 16]
            sl = sub_slope[z0 : z0 + 16, x0 : x0 + 16]
            co = sub_coast[z0 : z0 + 16, x0 : x0 + 16]

            min_h = int(hy.min())
            max_h = int(hy.max())
            # 水面最高到 Y=-1
            eff_max = max(max_h, -1)

            sections = []
            for sy in range(-4, 20):
                y_bot = sy * 16
                y_top = y_bot + 15

                if sy == -4:
                    # 含 Y=-64 基岩，其余全石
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

                    # 地下石层
                    sec[ys <= h3 - 4] = 2
                    # 海床：Y=-12 铺沙，Y=-11..-1 铺水
                    sec[is_sea & (ys <= h3) & (ys > h3 - 4)] = 4
                    sec[is_sea & (ys > h3) & (ys <= -1)] = 3

                    # 陆地：表层按高度和坡度分层
                    land = ~is_sea
                    steep = sl[None, :, :] >= 0.72
                    coastal = co[None, :, :]
                    flat_urban = (h3 <= 5) & (sl[None, :, :] < 0.25)

                    # 亚表层 (h-3 .. h-1)
                    sub_mask = land & (ys < h3) & (ys > h3 - 4)
                    sec[sub_mask & steep] = 7          # 陡崖安山岩
                    sec[sub_mask & (~steep)] = 5       # 泥土
                    sec[sub_mask & flat_urban] = 2     # 填海平地岩基

                    # 表层 (ys == h3)
                    top_mask = land & (ys == h3)
                    sec[top_mask] = 6                  # 默认草地
                    sec[top_mask & flat_urban] = 8     # 填海滨海平地（平滑石底，方便后续建城）
                    sec[top_mask & coastal] = 9        # 滨海海堤护岸
                    sec[top_mask & steep] = 7          # 陡崖裸岩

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
                PostProcessing=List[List]([List([]) for _ in range(24)]),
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
    # 出生在中环海滨上空，朝向太平山与维港
    level = parse_nbt("""{DataVersion:5023,version:19133,version_history:[5023],
      Version:{Snapshot:0b,Series:"main",Id:5023,Name:"26.3"},
      LevelName:"HK Victoria Harbour · 1:1",GameType:1,allowCommands:1b,initialized:1b,
      Time:0L,difficulty_settings:{difficulty:"peaceful",hardcore:0b,locked:0b},
      spawn:{dimension:"minecraft:overworld",pos:[I;1850,80,1450],yaw:15f,pitch:10f}}""")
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

    # 快速传送视角数据包
    pack = OUT_DIR / 'datapacks/hk_viewpoints'
    funcs = pack / 'data/hk/function'
    funcs.mkdir(parents=True, exist_ok=True)
    (pack / 'pack.mcmeta').write_text(
        json.dumps({'pack': {'min_format': 121, 'max_format': 121, 'description': 'HK Victoria Harbour viewpoints'}}),
        encoding='utf-8',
    )
    # 坐标系映射: x = E - 832800, z = (814500 + 3072) - N = 817572 - N
    spots = {
        'central': ['tp @s 1600 45 1370 15 10'],      # 中环海滨码头，望向太平山
        'peak': ['tp @s 420 292 2380 -125 22'],        # 太平山顶俯瞰整个维多利亚港
        'tst': ['tp @s 2650 55 240 165 12'],           # 尖沙咀海滨望向中环与太平山
        'wanchai': ['tp @s 3100 50 1550 70 12'],       # 湾仔会展半岛望向维港
        'harbour': ['tp @s 2150 120 820 20 18'],       # 维多利亚港上空全景
        'day': ['time set 6000'],
        'sunset': ['time set 12500'],
        'night': ['time set 18000'],
    }
    for name, cmds in spots.items():
        (funcs / f'{name}.mcfunction').write_text('\n'.join(cmds) + '\n', encoding='utf-8')


def main():
    t0 = time.time()
    u16 = np.array(Image.open(HEIGHTMAP_PNG), dtype=np.float32)
    # 还原线性映射: [0, 65535] -> [-64, 319]
    mc_y = np.round(u16 / 65535.0 * (319.0 - (-64.0)) + (-64.0)).astype(np.int16)
    h, w = mc_y.shape
    assert w % 512 == 0 and h % 512 == 0

    # 计算坡度与海堤边界
    gy, gx = np.gradient(mc_y.astype(np.float32))
    slope = np.hypot(gx, gy)
    sea = mc_y < 0
    near_sea = (
        np.roll(sea, 1, axis=0) | np.roll(sea, -1, axis=0) |
        np.roll(sea, 1, axis=1) | np.roll(sea, -1, axis=1) |
        np.roll(sea, 2, axis=0) | np.roll(sea, -2, axis=0) |
        np.roll(sea, 2, axis=1) | np.roll(sea, -2, axis=1)
    )
    coast = (~sea) & near_sea & (mc_y <= 8)

    region_dir = OUT_DIR / 'dimensions/minecraft/overworld/region'
    region_dir.mkdir(parents=True, exist_ok=True)

    tasks = []
    for rz in range(h // 512):
        for rx in range(w // 512):
            y0, y1 = rz * 512, (rz + 1) * 512
            x0, x1 = rx * 512, (rx + 1) * 512
            tasks.append((rx, rz, mc_y[y0:y1, x0:x1], slope[y0:y1, x0:x1], coast[y0:y1, x0:x1], str(region_dir)))

    workers = min(os.cpu_count() or 4, 10)
    print(f'开始并行导出 {len(tasks)} 个 Region ({w}x{h} 方块, {workers} 进程)...', flush=True)
    total_bytes = 0
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for name, size in ex.map(build_region, tasks):
            total_bytes += size

    write_metadata_and_datapack()
    dt = time.time() - t0
    print(f'导出完成: {OUT_DIR} ({len(tasks)} 个 mca, 总计 {total_bytes / 1024 / 1024:.1f} MB, 耗时 {dt:.1f}s)')


if __name__ == '__main__':
    main()
