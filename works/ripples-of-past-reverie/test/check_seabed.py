"""重建地图后，直接核对每个区块的海床与含水方块状态。"""
from collections import Counter
from pathlib import Path
import io
import sys
import zlib

from nbtlib import File
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scene'))
from world import OUT
from reverie import landscape
from seabed import seabed


def check():
    grid, names = landscape()
    expected = seabed(grid[0],names)
    counts = Counter()
    region = OUT/'dimensions/minecraft/overworld/region'
    seen = set()
    for path in region.glob('*.mca'):
        raw = path.read_bytes()
        for slot in range(1024):
            offset = int.from_bytes(raw[slot*4:slot*4+3])*4096
            if not offset:
                continue
            length = int.from_bytes(raw[offset:offset+4])
            assert raw[offset+4]==2
            chunk = File.parse(io.BytesIO(zlib.decompress(raw[offset+5:offset+4+length])))
            x, z = int(chunk['xPos']), int(chunk['zPos'])
            seen.add((x,z))
            states = next(s['block_states'] for s in chunk['sections'] if s['Y']==-1)
            palette = []
            for value in states['palette']:
                props = value.get('properties',{}) if isinstance(value,dict) else {}
                key = value.get('id',value.get('')) if isinstance(value,dict) else value
                name = str(key).removeprefix('minecraft:')
                if name=='sea_pickle' or name.endswith(('_coral','_coral_fan')):
                    assert props['waterlogged']=='true'
                if name=='sea_pickle':
                    name = 'pickle_'+props['pickles']
                palette.append(names.index(name))
            bits = max(4,(len(palette)-1).bit_length())
            pos = np.arange(4096)
            if len(palette)==1:
                data = np.full(4096,palette[0])
            else:
                words = np.asarray(states['data'],dtype=np.int64)
                idx = (words[pos//(64//bits)] >> (pos%(64//bits)*bits)) & ((1<<bits)-1)
                data = np.take(palette,idx)
            assert np.array_equal(data.reshape(16,16,16),expected[:,224+16*z:240+16*z,224+16*x:240+16*x]), (x,z)
            counts.update(data.tolist())
    assert len(seen)==1008
    assert np.all(expected[15,grid[0]==0]==names.index('water'))
    for item in ('pickle_4','seagrass','tube_coral_fan','brain_coral_block'):
        assert counts[names.index(item)]>0
    print(len(seen),'区块核对通过，四株海泡菜',counts[names.index('pickle_4')],'簇')


if __name__=='__main__':
    check()
