"""《昔涟》一页涟漪，Java 26.3。"""
from collections import defaultdict
from itertools import product
from pathlib import Path
import io
from reverie import landscape
from seabed import seabed
import struct
import zlib

from nbtlib import Byte, Compound, File, Int, List, Long, LongArray, String, parse_nbt

OUT = Path(__file__).resolve().parents[3] / "engine/out/maps/Ripples-Reverie-Fields"
VERSION = Int(5023)
AIR = "air"


def metadata():
    folder = OUT / "data/minecraft"
    folder.mkdir(parents=True, exist_ok=True)
    level = parse_nbt("""{DataVersion:5023,version:19133,version_history:[5023],
        Version:{Snapshot:0b,Series:"main",Id:5023,Name:"26.3"},
        LevelName:"昔涟 · 一页涟漪",GameType:3,allowCommands:1b,initialized:1b,
        Time:0L,difficulty_settings:{difficulty:"peaceful",hardcore:0b,locked:0b},
        spawn:{dimension:"minecraft:overworld",pos:[I;0,9,-12],yaw:0f,pitch:10f}}""")
    File({"Data": level}).save(OUT / "level.dat", gzipped=True)
    world = parse_nbt("""{seed:3316968660L,generate_structures:0b,bonus_chest:0b,dimensions:{
        "minecraft:overworld":{type:"minecraft:overworld",generator:{type:"minecraft:flat",
        settings:{biome:"minecraft:plains",features:0b,lakes:0b,structure_overrides:[],
        layers:[{block:"minecraft:bedrock",height:1},{block:"minecraft:stone",height:52},
        {block:"minecraft:calcite",height:1},{block:"minecraft:water",height:10}]}}},
        "minecraft:the_nether":{type:"minecraft:the_nether",generator:{type:"minecraft:noise",
        settings:"minecraft:nether",biome_source:{type:"minecraft:multi_noise",preset:"minecraft:nether"}}},
        "minecraft:the_end":{type:"minecraft:the_end",generator:{type:"minecraft:noise",
        settings:"minecraft:end",biome_source:{type:"minecraft:the_end"}}}}}""")
    rules = Compound({"minecraft:" + key: Byte(0) for key in
                      ("advance_time", "advance_weather", "spawn_mobs", "send_command_feedback")})
    rules["minecraft:random_tick_speed"] = Int(0)
    rules["minecraft:respawn_radius"] = Int(0)
    for name, data in (("world_gen_settings", world), ("game_rules", rules),
                       ("world_clocks", Compound({"minecraft:overworld": Compound(total_ticks=Long(18000))}))):
        File({"DataVersion": VERSION, "data": data}).save(folder / (name + ".dat"), gzipped=True)


def states(values):
    palette = list(dict.fromkeys(values))
    def properties(name):
        if name in ('oak_wood_x','oak_wood_z'):
            return dict(axis=name[-1])
        if name.startswith('pickle_'):
            return dict(pickles=name[-1],waterlogged='true')
        if name.endswith(('_coral','_coral_fan')):
            return dict(waterlogged='true')
        if name=='light':
            return dict(level='11',waterlogged='false')
        if name=='hanging_lantern':
            return dict(hanging='true',waterlogged='false')
        if name.endswith('_leaves'):
            return dict(persistent='true',distance='7',waterlogged='false')
        return {'wheat':{'age':'7'},'farmland':{'moisture':'7'}}.get(name)
    if any(map(properties,palette)):
        entries=[]
        for block in palette:
            props=properties(block)
            actual='sea_pickle' if block.startswith('pickle_') else 'lantern' if block=='hanging_lantern' else block
            if block in ('oak_wood_x','oak_wood_z'):
                actual='oak_wood'
            name=String('minecraft:'+actual)
            entries.append(Compound(id=name,properties=Compound({k:String(v) for k,v in props.items()}))
                           if props else Compound({'':name}))
        result=Compound(palette=List[Compound](entries))
    else:
        result=Compound(palette=List[String](["minecraft:" + b for b in palette]))
    if len(palette) > 1:
        index = {b: i for i, b in enumerate(palette)}
        bits = max(4, (len(index)-1).bit_length())
        count = 64 // bits
        words = [0] * ((4096 + count-1) // count)
        for i, block in enumerate(values):
            words[i // count] |= index[block] << (bits * (i % count))
        result["data"] = LongArray([n if n < 2**63 else n-2**64 for n in words])
    return result


def build():
    metadata()
    grid, names = landscape()
    ocean = seabed(grid[0], names)
    count = 0
    regions = defaultdict(dict)
    biome = Compound(palette=List[String](["minecraft:plains"]))
    base = ["bedrock"] + ["stone"]*47
    ground = {y: states([b for b in base[64+y*16:80+y*16] for _ in range(256)]) for y in range(-4, -1)}
    sky = states([AIR])
    for cx,cz in product(range(-14,14),range(-14,22)):
        column=grid[:,224+cz*16:240+cz*16,224+cx*16:240+cx*16]
        bottom=ocean[:,224+cz*16:240+cz*16,224+cx*16:240+cx*16]
        count+=1
        sections={-1:[names[i] for i in bottom.ravel().tolist()]}
        for y in range(len(grid)//16):
            part=column[y*16:y*16+16]
            if part.any():
                sections[y]=[names[i] for i in part.ravel().tolist()]
        layers = [Compound(Y=Byte(y), biomes=biome, block_states=states(sections[y])
                           if y in sections else ground.get(y, sky)) for y in range(-4, 20)]
        chunk = Compound(DataVersion=VERSION, xPos=Int(cx), zPos=Int(cz), yPos=Int(-4),
                         Status=String("minecraft:full"), LastUpdate=Long(0), InhabitedTime=Long(0),
                         structures=Compound(References=Compound(), starts=Compound()),
                         sections=List[Compound](layers), block_entities=List[Compound]([]),
                         block_ticks=List[Compound]([]), fluid_ticks=List[Compound]([]),
                         PostProcessing=List[List]([List([]) for _ in range(24)]))
        buf = io.BytesIO()
        File(chunk).write(buf)
        regions[cx//32, cz//32][cx%32 + 32*(cz%32)] = zlib.compress(buf.getvalue())
    folder = OUT / "dimensions/minecraft/overworld/region"
    folder.mkdir(parents=True, exist_ok=True)
    for (rx, rz), records in regions.items():
        raw = bytearray(8192)
        for slot, data in records.items():
            struct.pack_into(">I", raw, 4*slot, len(raw)//4096*256 + (len(data)+4100)//4096)
            raw.extend(struct.pack(">IB", len(data)+1, 2)+data)
            raw.extend(bytes(-len(raw)%4096))
        (folder / f"r.{rx}.{rz}.mca").write_bytes(raw)
    print(OUT, count, "区块")


if __name__ == "__main__":
    build()
