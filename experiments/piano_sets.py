"""两套实景试装，仅生成到 engine/out/sets，不修改原地图。"""
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'works/endless-dreams/scene'))
import world

from piano_sets import decorate

original=world.layout['boxes'].copy()
for style in sys.argv[1:] or ['garden','organ']:
    world.out=root/'engine/out/sets'/style
    world.layout['boxes']=original.copy()
    decorate(world.layout['boxes'],world.layout['end'],style,style)
    world.write_regions('region',world.chunks())
    world.write_regions('entities',world.entities())
    world.metadata()
    world.tour()
    print(world.out,flush=True)
