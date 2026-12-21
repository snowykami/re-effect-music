"""以 MC 原版 PerlinNoise 生成海床，再沿浅滩分布珊瑚与海草。"""
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


def noise_fields(shape, scales):
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here.parents[2]/'engine'))
    from runtime import discover
    cp,jdk=discover().cp,discover().jdk
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'noise.bin'
        subprocess.run([jdk/'java', '-cp', cp, here/'Seabed.java', path,
                        str(shape[1]), str(shape[0]), *map(str, scales)], cwd=tmp, check=True)
        return np.fromfile(path, '>f4').reshape(len(scales), *shape)


def reefs(grid, names, end):
    def block(name):
        if name not in names:
            names.append(name)
        return names.index(name)

    # Y=-16..-1 单独逐区块序列化，限制最大水深以免侵入下方共享岩层。
    shape = grid.shape[1:]
    z, x = np.ogrid[-128:shape[0]-128, -128:shape[1]-128]
    shelf, ridge, detail, growth, tint = noise_fields(shape, (52, 19, 6, 10, 31))
    channel = np.exp(-((x-5*shelf)/10)**2)
    depth = 5.5 + 4.8*channel + 6*shelf + 3.5*ridge + 1.6*detail
    # 预制地图外仍由平坦世界续接，在边缘渐变到八格深的砂底。
    edge = np.minimum(128-np.abs(x), np.minimum(z+128, shape[0]-128-z))
    blend = np.clip((edge-1)/18, 0, 1)
    depth = np.clip(np.rint(8+(depth-8)*blend), 2, 14).astype(int)
    bed = 63-depth
    water = block('water')
    zz, xx = np.indices(shape)
    for y in range(50, 64):
        grid[y][y>bed] = water
    grid[bed,zz,xx] = np.where((ridge+detail*.6>.18) & (blend>0), block('gravel'), block('sand'))
    print('海床水深分位数', np.percentile(depth[:,108:149], [0,25,50,75,100]))

    # 深水航道、署名和地图边界留白；群落在浅坡连成片。
    rng = np.random.default_rng(1911225302)
    zone = (np.abs(x)>=10) & (np.abs(x)<=35) & (np.abs(z-429)>48) & (z>-42) & (z<end+42)
    patch = growth + .48*detail
    grass = zone & (depth<=8) & (patch<-.04) & (rng.random(shape)<.34)
    grid[bed[grass]+1,zz[grass],xx[grass]] = block('seagrass')
    families = ('tube','bubble','brain','fire','horn')
    for row, col in zip(*np.where(zone & (depth<=6) & (patch>.18))):
        family = families[int(np.clip(2.5+4*tint[row,col]+detail[row,col],0,4))]
        h = min(depth[row,col]-1, 1+int(patch[row,col]>.42)+int(patch[row,col]>.64))
        y = bed[row,col]+h
        grid[y-h+1:y+1,row,col] = block(family+'_coral_block')
        roll = rng.random()
        if roll < .07:
            grid[y+1,row,col] = block('pickle_4' if roll<.023 else 'pickle_2')
        elif roll < .56:
            grid[y+1,row,col] = block(family+('_coral' if roll<.26 else '_coral_fan'))
