"""水庭、花岸和栈桥下方共用连续的海床，最上层始终留给水面。"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'engine'))
from terrain import noise_fields

SEED = 3316968660


def seabed(surface, names):
    def block(name):
        if name not in names:
            names.append(name)
        return names.index(name)

    shape = surface.shape
    z, x = np.ogrid[-224:352, -224:224]
    shelf, ridge, grit, growth, tint = noise_fields(
        shape, (47, 16, 4, 6, 23), origin=(-224, -224), seed=SEED)
    # 从海岬和岛屿向外铺坡脚，跳过漂灯与睡莲。木桩下方也要落到实地。
    floating = [block(name) for name in ('air', 'lily_pad', 'dark_oak_planks')]
    land = ~np.isin(surface, floating)
    coast = land.copy()
    distance = np.zeros(shape, dtype=int)
    for _ in range(16):
        distance += ~coast
        grow = coast.copy()
        grow[:, 1:] |= coast[:, :-1]
        grow[:, :-1] |= coast[:, 1:]
        grow[1:] |= coast[:-1]
        grow[:-1] |= coast[1:]
        coast = grow

    # 主轴让出倒影和蝶落的水纹，近景两翼抬浅。远海与原有十格深的平坦世界接平。
    def bay(cx, cz, width, length):
        return np.clip(1.6-((x-cx)/width)**2-((z-cz)/length)**2, 0, 1)

    garden = bay(110,-154,14,14)
    inlet = bay(115,87,20,44)
    swing = bay(111,260,17,22)
    close = garden+inlet+swing
    channel = np.abs(x-115-1.6*np.sin(z*.19))
    ripple = np.hypot(x-110,z+154)
    clear = (ripple<2.85) | ((inlet>0) & (channel<2.7))
    open_depth = 9+6*shelf+3.3*ridge+1.2*grit
    trough = np.maximum(garden*np.exp(-(ripple/3.8)**2), inlet*np.exp(-(channel/3.6)**2))
    shallow = 3.65+1.55*ridge+.84*grit+1.2*trough
    depth = np.minimum(open_depth*(1-close)+shallow*close, 1.8+.66*distance+grit)
    # 涟漪正下方是一块细砂洼地，起伏放到两侧，避免正对镜头的方形深坑。
    pool = np.clip((5.5-ripple)/2.8, 0, 1)
    depth = depth*(1-pool)+(4+.45*ridge)*pool
    edge = np.minimum(np.minimum(x+224,223-x), np.minimum(z+224,351-z))
    blend = np.clip((edge-2)/16, 0, 1)
    depth = np.rint(10+(np.clip(depth,2,14)-10)*blend).astype(int)
    depth[land] = 0
    bed = 15-depth
    rows, cols = np.indices(shape)
    water = block('water')
    grid = np.full((16,*shape), block('stone'), dtype=np.uint8)
    for y in range(16):
        grid[y, bed<y] = water
    sand = np.where(grit+.7*ridge>.29,block('gravel'),block('sand'))
    floor = np.where((blend==0) | (tint+.3*grit>.31),block('calcite'),sand)
    floor[pool>.52] = block('sand')
    grid[bed,rows,cols] = floor
    # 岛下岩壁用斑驳的安山岩和苔石衔接浅滩。
    for y in range(10,16):
        grid[y,land] = np.where((grit+.15*(y-13))[land]>.34, block('mossy_cobblestone'), block('andesite'))

    rng = np.random.default_rng(SEED)
    zone = ~land & ~clear & (depth<=7) & (blend>.6)
    patch = growth+.38*grit
    # 点景礁依附在镜头两侧。珊瑚顶与水面之间至少留一格完整水体。
    accents = [(106,-155),(114,-153),(109,83),(121,91),(111,98),(121,99),(107,264),(115,267)]
    hot = np.zeros(shape, dtype=bool)
    for cx,cz in accents:
        hot[cz+224,cx+224] = True
        patch = np.maximum(patch,.73-.25*np.hypot(x-cx,z-cz)+.16*grit)
    families = ('tube','bubble','brain','fire','horn')
    # 用碎石、海草打断大片同色礁，保留星光落点两侧的发光簇。
    reef = zone & (depth>=3) & (patch>.48-.19*close) & (hot | (rng.random(shape)>.21))
    grass = zone & ~reef & ((patch<-.04) | (patch>.2)) & (rng.random(shape)<.19+.30*close)
    grid[bed[grass]+1,rows[grass],cols[grass]] = block('seagrass')
    for r,c in zip(*np.where(reef)):
        family = families[int(np.clip(2.5+4*tint[r,c]+2*grit[r,c],0,4))]
        if garden[r,c]>.7 and c-224<110:
            family = 'tube' if grit[r,c]<.1 else 'bubble'
        height = min(depth[r,c]-2,1+int(patch[r,c]>.48 and rng.random()<.65)+int(patch[r,c]>.74))
        y = bed[r,c]+height
        grid[y-height+1:y+1,r,c] = block(family+'_coral_block')
        roll = rng.random()
        if hot[r,c]:
            grid[y+1,r,c] = block('pickle_4')
        elif roll<.065:
            grid[y+1,r,c] = block('pickle_3' if roll<.036 else 'pickle_2')
        elif roll<.66:
            grid[y+1,r,c] = block(family+('_coral' if roll<.29 else '_coral_fan'))
    return grid
