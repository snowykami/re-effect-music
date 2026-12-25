"""只比较生成器输出的主世界方块，不打开正在运行的世界。"""
import io, json, struct, zlib
from pathlib import Path
import numpy as np
from nbtlib import File

def snapshot(template):
    folder=template/'dimensions/minecraft/overworld/region'
    chunks={}
    for path in folder.glob('r.*.*.mca'):
        _,rx,rz,_=path.name.split('.')
        raw=path.read_bytes()
        for i,(slot,) in enumerate(struct.iter_unpack('>I',raw[:4096])):
            if not slot:
                continue
            offset=(slot>>8)*4096
            size,kind=struct.unpack_from('>IB',raw,offset)
            if kind!=2 or size<2 or offset+4+size>len(raw):
                raise ValueError(f'区块格式不支持 {path}')
            chunks[int(rx)*32+i%32,int(rz)*32+i//32]=raw[offset+5:offset+4+size]
    if not chunks:
        raise ValueError('找不到主世界区块')
    return chunks

def state(item):
    if isinstance(item,str):
        return str(item)
    if '' in item:
        return str(item[''])
    props=','.join(f'{k}={v}' for k,v in sorted(item.get('properties',{}).items()))
    return str(item['id'])+('['+props+']' if props else '')

def blocks(section):
    palette=[state(p) for p in section['palette']]
    if len(palette)==1:
        return np.full(4096,palette[0],dtype=object)
    bits=max(4,(len(palette)-1).bit_length())
    count=64//bits
    data=np.asarray(section['data'],dtype=np.int64).view(np.uint64)
    indices=((data[:,None]>>np.arange(count,dtype=np.uint64)*bits)&((1<<bits)-1)).ravel()[:4096]
    return np.asarray(palette,dtype=object)[indices]

def sections(raw):
    return {int(s['Y']):s['block_states'] for s in File.parse(io.BytesIO(zlib.decompress(raw)))['sections']
            if 'block_states' in s}

def changes(before,after):
    if before.keys()!=after.keys():
        raise ValueError('区块范围改变，请重新启动隔离预览')
    result=[]
    for (cx,cz),raw in before.items():
        new=after[cx,cz]
        if raw==new:
            continue
        a,b=sections(raw),sections(new)
        if a.keys()!=b.keys():
            raise ValueError('区块高度范围改变，请重新启动隔离预览')
        for y in a:
            old,next_blocks=blocks(a[y]),blocks(b[y])
            for i in np.flatnonzero(old!=next_blocks).tolist():
                result.append(dict(x=cx*16+i%16,y=y*16+i//256,z=cz*16+i//16%16,
                                   before=old[i],after=next_blocks[i]))
                if len(result)>32768:
                    raise ValueError('单次超过 32768 个方块，请重新启动隔离预览')
    return result

def publish(folder,previous,current):
    rows=changes(previous,current)
    if rows:
        tmp=folder/'blocks.part'
        tmp.write_text(json.dumps(rows,separators=(',',':')))
        tmp.replace(folder/'blocks.json')
    print('地图差异',len(rows),'个方块',flush=True)
