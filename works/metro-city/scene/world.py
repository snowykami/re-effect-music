"""生成 works/metro-city 的 Java 26.3 完整存档、2D 总规图与 MTR 线网 JSON。"""
from collections import defaultdict
import io
import json
from pathlib import Path
import struct
import zlib

import numpy as np
from nbtlib import Byte, Compound, File, Int, List, Long, LongArray, String, parse_nbt

from buildings import build_base_and_coast, build_roads, build_zones
from masterplan import export_mtr_network, load_plan, render_plan_preview
from palette import Palette, block_state
from transit_corridor import build_elevated_line2, build_subway_line1

here = Path(__file__).resolve().parent
work_dir = here.parent
repo_root = work_dir.parents[1]
out = repo_root / 'engine/out/maps/Metro-City'
DATA_VERSION = Int(5023)


def states(grid_sec: np.ndarray, names: list[str]) -> Compound:
    palette_idx, indices = np.unique(grid_sec.ravel(), return_inverse=True)
    blocks = [block_state(names[i]) for i in palette_idx]
    if any(props for _, props in blocks):
        entries = [
            Compound(id=String('minecraft:' + name), properties=Compound({k: String(v) for k, v in props.items()}))
            if props
            else Compound({'': String('minecraft:' + name)})
            for name, props in blocks
        ]
        tag = Compound(palette=List[Compound](entries))
    else:
        tag = Compound(palette=List[String](['minecraft:' + name for name, _ in blocks]))
    if len(palette_idx) > 1:
        bits = max(4, (len(palette_idx) - 1).bit_length())
        count = 64 // bits
        words = np.pad(indices, (0, -indices.size % count)).reshape(-1, count).astype(np.uint64)
        tag['data'] = LongArray(
            np.bitwise_or.reduce(words << (np.arange(count, dtype=np.uint64) * bits), axis=1).view(np.int64)
        )
    return tag


def write_regions(folder: Path, chunks):
    folder.mkdir(exist_ok=True, parents=True)
    regions = defaultdict(dict)
    for cx, cz, tag in chunks:
        buf = io.BytesIO()
        File(tag).write(buf)
        regions[cx // 32, cz // 32][cx % 32 + 32 * (cz % 32)] = zlib.compress(buf.getvalue())
    for (rx, rz), records in regions.items():
        raw = bytearray(8192)
        for slot, data in records.items():
            sectors = (len(data) + 5 + 4095) // 4096
            struct.pack_into('>I', raw, 4 * slot, (len(raw) // 4096) * 256 + sectors)
            raw.extend(struct.pack('>IB', len(data) + 1, 2) + data)
            raw.extend(bytes(-len(raw) % 4096))
        (folder / f'r.{rx}.{rz}.mca').write_bytes(raw)


def write_metadata(plan: dict):
    folder = out / 'data/minecraft'
    folder.mkdir(exist_ok=True, parents=True)
    level = parse_nbt(f"""{{DataVersion:5023,version:19133,version_history:[5023],
      Version:{{Snapshot:0b,Series:"main",Id:5023,Name:"26.3"}},
      LevelName:"{plan['display_name']}",GameType:1,allowCommands:1b,initialized:1b,
      Time:0L,difficulty_settings:{{difficulty:"peaceful",hardcore:0b,locked:0b}},
      spawn:{{dimension:"minecraft:overworld",pos:[I;198,28,198],yaw:135f,pitch:12f}}}}""")
    File({'Data': level}).save(out / 'level.dat', gzipped=True)

    ocean = parse_nbt((here / 'ocean.snbt').read_text(encoding='utf-8'))
    File(ocean).save(folder / 'world_gen_settings.dat', gzipped=True)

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


def write_tour_datapack():
    """附带便捷视角传送函数：/function city:hub | cbd | elevated | subway | park | night | day。"""
    pack = out / 'datapacks/metro_city_tour'
    funcs = pack / 'data/city/function'
    funcs.mkdir(parents=True, exist_ok=True)
    (pack / 'pack.mcmeta').write_text(
        json.dumps({'pack': {'min_format': 121, 'max_format': 121, 'description': 'Metro City viewpoints'}}),
        encoding='utf-8',
    )
    spots = {
        'overview': ['tp @s 225 68 225 135 22'],
        'hub': ['tp @s 146 24 146 135 16'],
        'cbd': ['tp @s 92 48 168 -155 12'],
        'elevated': ['tp @s 64 13 121 -90 2'],
        'subway': ['tp @s 121 -9 102 0 4'],
        'park': ['tp @s 208 6 168 125 -8'],
        'day': ['time set 6000'],
        'sunset': ['time set 12500'],
        'night': ['time set 18000'],
    }
    for name, cmds in spots.items():
        (funcs / f'{name}.mcfunction').write_text('\n'.join(cmds) + '\n', encoding='utf-8')


def generate():
    plan = load_plan(work_dir / 'plan.json')
    size = plan['size']
    assert size == 256, '当前脚本针对 16x16 区块（256x256）优化'

    # 1. 输出 2D 总规图与 MTR 线网 JSON
    preview_path = work_dir / 'plan-preview.png'
    render_plan_preview(plan, preview_path)
    network_path = work_dir / 'mtr_network.json'
    export_mtr_network(plan, network_path)

    # 2. 构建体素网格：Y in [-64, 127] (192 格高), Z in [0, 255], X in [0, 255]
    pal = Palette()
    grid = np.zeros((192, size, size), dtype=np.uint8)
    build_base_and_coast(grid, pal, plan)
    build_roads(grid, pal, plan)
    build_zones(grid, pal, plan)
    build_subway_line1(grid, pal, plan)
    build_elevated_line2(grid, pal, plan)

    print(f'网格构建完成: {size}x{size}, 材质数={len(pal.names)}, 最高非空Y={int(np.nonzero(grid.any(axis=(1,2)))[0].max()) - 64}')

    # 3. 编码 16x16 区块（Y sections -4 .. 19）
    biomes = Compound(palette=List[String](['minecraft:plains']))
    air_sec = Compound(palette=List[String](['minecraft:air']))

    def make_sec(sy: int, st: Compound) -> Compound:
        return Compound(Y=Byte(sy), biomes=biomes, block_states=st)

    sky_secs = [make_sec(sy, air_sec) for sy in range(8, 20)]

    def iter_chunks():
        for cz in range(16):
            for cx in range(16):
                local = grid[:, cz * 16 : (cz + 1) * 16, cx * 16 : (cx + 1) * 16]
                secs = [make_sec(sy, states(local[(sy + 4) * 16 : (sy + 5) * 16], pal.names)) for sy in range(-4, 8)]
                yield cx, cz, Compound(
                    DataVersion=DATA_VERSION,
                    xPos=Int(cx),
                    zPos=Int(cz),
                    yPos=Int(-4),
                    Status=String('minecraft:full'),
                    LastUpdate=Long(0),
                    InhabitedTime=Long(0),
                    structures=Compound(References=Compound(), starts=Compound()),
                    sections=List[Compound](secs + sky_secs),
                    block_entities=List[Compound]([]),
                    block_ticks=List[Compound]([]),
                    fluid_ticks=List[Compound]([]),
                    PostProcessing=List[List]([List([]) for _ in range(24)]),
                )

    write_regions(out / 'dimensions/minecraft/overworld/region', iter_chunks())
    write_metadata(plan)
    write_tour_datapack()
    print(f'存档已生成: {out}')
    print(f'总规图: {preview_path}')
    print(f'线网配置: {network_path}')


if __name__ == '__main__':
    generate()
