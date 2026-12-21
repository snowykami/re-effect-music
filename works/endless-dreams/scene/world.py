"""将 MC 演出工程直接写成 Java 26.3 存档。"""
from collections import defaultdict
from pathlib import Path
import io, json, struct, subprocess, uuid, zlib
from zipfile import ZipFile, ZIP_DEFLATED
from reef import reefs

import numpy as np
from nbtlib import Byte, Compound, Double, File, Float, Int, IntArray, List, Long, LongArray, String, parse_nbt

here = Path(__file__).resolve().parent
studio = here.parents[2]/'studio'
out = studio.parent/'engine/out/maps/Endless-Dreams'
version = Int(5023)
layout = json.loads(subprocess.check_output(['node','-e',"""
const {layout,keys,distance}=require('../works/endless-dreams/mod/export.cjs')
const {sampleCamera}=require('./camera-track')
const camera=Array.from({length:Math.ceil(242.798*60)},(_,i)=>{
 const t=i/60,[x,y,z,u,v,w,fov,roll]=sampleCamera(keys,t)
 return [x+.5,y,z+distance(t),-Math.atan2(u-x,w-z)*180/Math.PI,
         -Math.atan2(v-y,Math.hypot(u-x,w-z))*180/Math.PI,fov,roll]
})
console.log(JSON.stringify({...layout,camera}))
"""],cwd=studio))
camera = layout['camera']


def metadata():
    folder = out/'data/minecraft'
    folder.mkdir(exist_ok=True,parents=True)
    level = parse_nbt("""{DataVersion:5023,version:19133,version_history:[5023],
      Version:{Snapshot:0b,Series:"main",Id:5023,Name:"26.3"},
      LevelName:"Endless Dreams · Midnight",GameType:3,allowCommands:1b,initialized:1b,
      Time:0L,difficulty_settings:{difficulty:"peaceful",hardcore:0b,locked:0b},
      spawn:{dimension:"minecraft:overworld",pos:[I;0,10,-25],yaw:0f,pitch:8.3659f}}""")
    File({'Data':level}).save(out/'level.dat',gzipped=True)
    ocean=parse_nbt((here/'ocean.snbt').read_text())
    layers=ocean['data']['dimensions']['minecraft:overworld']['generator']['settings']['layers']
    # 主世界底部为 -64，预制海面最上层水方块为 Y=-1。
    assert sum(layer['height'] for layer in layers)==64 and layers[-1]['block']=='minecraft:water'
    File(ocean).save(folder/'world_gen_settings.dat',gzipped=True)
    rules = {'minecraft:'+key:Byte(0) for key in ['advance_time','advance_weather','spawn_mobs','send_command_feedback']}
    rules['minecraft:respawn_radius'] = Int(0)
    for name, data in [('game_rules',rules),('world_clocks',{'minecraft:overworld':Compound(total_ticks=Long(18000))}),
                       ('weather',dict(rain_time=Int(1),thunder_time=Int(1),raining=Byte(0),thundering=Byte(0),clear_weather_time=Int(1000000)))]:
        File({'DataVersion':version,'data':Compound(data)}).save(folder/(name+'.dat'),gzipped=True)


def write_regions(kind, chunks):
    folder = out/'dimensions/minecraft/overworld'/kind
    folder.mkdir(exist_ok=True,parents=True)
    regions = defaultdict(dict)
    for x,z,tag in chunks:
        buf = io.BytesIO()
        File(tag).write(buf)
        regions[x//32,z//32][x%32+32*(z%32)] = zlib.compress(buf.getvalue())
    for (rx,rz),records in regions.items():
        raw = bytearray(8192)
        for slot,data in records.items():
            sectors = (len(data)+5+4095)//4096
            struct.pack_into('>I',raw,4*slot,(len(raw)//4096)*256+sectors)
            raw.extend(struct.pack('>IB',len(data)+1,2)+data)
            raw.extend(bytes(-len(raw)%4096))
        (folder/f'r.{rx}.{rz}.mca').write_bytes(raw)


def entities():
    groups = defaultdict(list)
    for i,(x,y,z,w,h,d,name) in enumerate(layout['displays']):
        rotation = List[Float]([0,0,0,1])
        groups[int(x//16),int(z//16)].append(Compound(
            id=String('minecraft:block_display'),UUID=IntArray(struct.unpack('>4i',uuid.uuid5(uuid.NAMESPACE_URL,f'rem/midnight/{i}').bytes)),
            Pos=List[Double]([x,y,z]),Motion=List[Double]([0,0,0]),Rotation=List[Float]([0,0]),
            block_state=String('minecraft:'+name),view_range=Float(2),
            transformation=Compound(translation=List[Float]([0,0,0]),scale=List[Float]([w,h,d]),
                                    left_rotation=rotation,right_rotation=rotation)))
    for pos,items in groups.items():
        yield *pos,Compound(DataVersion=version,Position=IntArray(pos),Entities=List[Compound](items))


def block_state(name):
    if name.startswith('pickle_'):
        return 'sea_pickle', dict(pickles=name[-1], waterlogged='true')
    if name.endswith(('_coral', '_coral_fan')):
        return name, dict(waterlogged='true')
    if name=='cherry_leaves':
        return name, dict(persistent='true', distance='7', waterlogged='false')
    return name, {}


def states(grid,names):
    palette,indices = np.unique(grid.ravel(),return_inverse=True)
    blocks = [block_state(names[i]) for i in palette]
    if any(props for _,props in blocks):
        # 26.3 的混合调色板用空键包装简写字符串。
        entries = [Compound(id=String('minecraft:'+name),
                            properties=Compound({k:String(v) for k,v in props.items()}))
                   if props else Compound({'':String('minecraft:'+name)}) for name,props in blocks]
        tag = Compound(palette=List[Compound](entries))
    else:
        tag = Compound(palette=List[String](['minecraft:'+name for name,_ in blocks]))
    if len(palette)>1:
        bits = max(4,(len(palette)-1).bit_length())
        count = 64//bits
        words = np.pad(indices,(0,-indices.size%count)).reshape(-1,count).astype(np.uint64)
        tag['data'] = LongArray(np.bitwise_or.reduce(words << (np.arange(count,dtype=np.uint64)*bits),axis=1).view(np.int64))
    return tag


def chunks():
    names = ['air','bedrock','stone','water']
    grid = np.zeros((112,1856,256),dtype=np.uint8)
    grid[0],grid[1:64] = 1,2
    reefs(grid,names,layout["end"])
    for x,y,z,w,h,d,name in layout['boxes']:
        assert -128<=x<x+w<=128 and -128<=z<z+d<=1728 and -2<=y<y+h<=48
        if name not in names:
            names.append(name)
        grid[y+64:y+64+h,z+128:z+128+d,x+128:x+128+w] = names.index(name)
    # 礁岸、灯柱和琴台向下接到海床，水面署名与睡莲保持悬浮。
    support = (grid[64]!=0) & (grid[64]!=names.index("lily_pad"))
    for y in range(63, 48, -1):
        support &= grid[y]!=2
        grid[y][support] = names.index("dark_prismarine")
    for i,(x,y,z,*_) in enumerate(camera):
        assert not grid[int(y+63.75):int(y+64.25)+1,int(z+127.75):int(z+128.25)+1,int(x+127.75):int(x+128.25)+1].any(),(i/60,x,y,z)
    print(len(camera),'frames clear,',len(layout['boxes']),'boxes,',len(layout['displays']),'displays')
    biomes = Compound(palette=List[String](['minecraft:plains']))
    def section(y,state):
        return Compound(Y=Byte(y),biomes=biomes,block_states=state)
    fixed = [section(y,states(grid[64+y*16:80+y*16,:16,:16],names)) for y in range(-4,-1)]
    air = Compound(palette=List[String](['minecraft:air']))
    sky = [section(y,air) for y in range(3,20)]
    for z in range(-8,108):
        for x in range(-8,8):
            local = grid[:,128+z*16:144+z*16,128+x*16:144+x*16]
            mid = [section(y,states(local[64+y*16:80+y*16],names)) for y in range(-1,3)]
            yield x,z,Compound(DataVersion=version,xPos=Int(x),zPos=Int(z),yPos=Int(-4),
                Status=String('minecraft:full'),LastUpdate=Long(0),InhabitedTime=Long(0),
                structures=Compound(References=Compound(),starts=Compound()),sections=List[Compound](fixed+mid+sky),
                block_entities=List[Compound]([]),block_ticks=List[Compound]([]),fluid_ticks=List[Compound]([]),
                PostProcessing=List[List]([List([]) for _ in range(24)]))


def tp(frame):
    x,y,z,yaw,pitch,*_ = camera[frame]
    return f'tp @s {x:.5f} {y-1.62:.5f} {z:.5f} {yaw:.5f} {pitch:.5f}'


def tour():
    pack = out/'datapacks/midnight'
    funcs = pack/'data/rem/function'
    tags = pack/'data/minecraft/tags/function'
    tags.mkdir(parents=True,exist_ok=True)
    (funcs/'tour').mkdir(parents=True,exist_ok=True)
    (pack/'pack.mcmeta').write_text(json.dumps(dict(pack=dict(min_format=121,max_format=121,description='Midnight camera'))))
    def write(name,commands):
        (funcs/(name+'.mcfunction')).write_text('\n'.join(commands)+'\n')
    for name in ['tick','load']:
        (tags/(name+'.json')).write_text(json.dumps(dict(values=['rem:'+name])))
    write('load',['scoreboard objectives add rem_frame dummy'])
    write('stop',['tag @s remove rem_tour'])
    write('play',['gamemode spectator @s','scoreboard players set @s rem_frame 0','tag @s add rem_tour'])
    write('tick',['execute as @a[tag=!rem_arrived] run function rem:enter','execute as @a[tag=rem_tour] run function rem:step'])
    write('enter',['tag @s add rem_arrived','function rem:piano'])
    chapters = dict(piano=19,bridge=57,river=90,rain=112,islands=139,twins=180,returning=214)
    for name,t in chapters.items():
        write(name,['function rem:stop','gamemode spectator @s',tp(t*60)])
    steps = []
    for start in range(0,len(camera),600):
        end = min(start+600,len(camera))
        steps.append(f'execute if score @s rem_frame matches {start//3}..{(end-1)//3} run function rem:tour/{start//600}')
        write(f'tour/{start//600}',[f'execute if score @s rem_frame matches {i//3} run {tp(i)}' for i in range(start,end,3)])
    write('step',steps+['scoreboard players add @s rem_frame 1',f'execute if score @s rem_frame matches {(len(camera)+2)//3}.. run function rem:stop'])


if __name__ == '__main__':
    from piano_sets import decorate
    from shore import shoreline
    from credit import credit
    shoreline(layout["boxes"], layout["end"])
    credit(layout["boxes"])
    decorate(layout['boxes'],layout['end'])
    write_regions('region',chunks())
    write_regions('entities',entities())
    metadata()
    tour()
    with ZipFile(out.with_suffix('.zip'),'w',ZIP_DEFLATED) as archive:
        for path in sorted(out.rglob('*')):
            if path.is_file():
                archive.write(path,path.relative_to(out.parent))
    print(out)
