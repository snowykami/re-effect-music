"""树形由种植点确定；枝条从根到梢逐段收细，枝端托起相互错开的叶簇。"""
from math import cos, sin, ceil, dist, tau
from random import Random


def limb(c, wood, a, b, radius, tip=.4):
    steps = max(1, ceil(dist(a,b)*2.5))
    for j in range(steps+1):
        t = j/steps
        x,y,z = (round(u+(v-u)*t) for u,v in zip(a,b))
        r = radius+(tip-radius)*t
        for dx in range(-int(r),int(r)+1):
            for dz in range(-int(r),int(r)+1):
                if dx*dx+dz*dz<=r*r:
                    c.box(x+dx,y,z+dz,wood)


def cluster(c, rng, at, r, leaves, flat):
    # 椭球外缘留孔。只填空气，保留穿出花冠的枝头。
    x,y,z = map(round,at)
    ry,rz = max(1.25,r*flat),r*rng.uniform(.72,1.13)
    for i in range(-ceil(r),ceil(r)+1):
        for k in range(-ceil(rz),ceil(rz)+1):
            d = (i/r)**2+(k/rz)**2
            if d>1.1: continue
            h = round(ry*max(0,1-d)**.5)
            drift = round(.18*i+.14*k)
            for j in range(-h,h+1):
                if d+(j/ry)**2>rng.uniform(.78,1.22): continue
                u,v,w = x+i,y+j+drift,z+k
                if not (-224<=u<224 and -224<=w<352 and 0<=v<128): continue
                if not c.grid[v,w+224,u+224]:
                    c.box(u,v,w,leaves)


def tree(c,x,y,z,h,species='cherry'):
    rng=Random((x*100003+z)*79+y)
    cherry=species=='cherry'
    tall=species=='birch'
    wood=species+'_wood'
    leaves=species+'_leaves'
    if species=='spruce':
        # 高山针叶树，枝轮逐层收尖，雪线下保留一截裸干。
        c.box(x,y,z,wood,1,h)
        for j in range(2,h,2):
            cluster(c,rng,(x,y+j,z),1.1+.21*(h-j),leaves,.45)
        c.box(x,y+h,z,leaves,1,2)
        return
    # 交错的根须和向光弯曲的主轴。
    base=max(.58,h*(.115 if cherry else .10))
    angle=rng.random()*tau
    lean=h*(.17 if cherry else .06)
    def stem(t):
        d=lean*sin(t*5)
        return x+d*cos(angle),y+h*t,z+d*sin(angle)
    for i in range(5):
        a=angle+i*tau/5
        r=base*rng.uniform(1.4,2.45)
        limb(c,wood,stem(.15),(x+r*cos(a),y-1,z+r*sin(a)),base*.65)
    for i in range(8):
        limb(c,wood,stem(i/8),stem((i+1)/8),max(.45,base*(1-i/9)),max(.4,base*(1-(i+1)/9)))
    # 低枝横伸，高枝收向树顶。次枝与主枝不共面。
    count=8 if h<13 else 12
    for i in range(count):
        t=i/count
        a=angle+2.4*i+rng.uniform(-.26,.26)
        reach=h*(.66 if cherry else .34 if tall else .52)*(1-.52*t)*rng.uniform(.84,1.16)
        ax,ay,az=stem(.31+.54*t)
        mid=(ax+reach*.52*cos(a),ay+h*.14,az+reach*.52*sin(a))
        limb(c,wood,(ax,ay,az),mid,base*.61,base*.36)
        for side in (-1,1):
            b=a+side*rng.uniform(.32,.98)
            length=reach*rng.uniform(.42,.79)
            tip=(mid[0]+length*cos(b),mid[1]+h*rng.uniform(.045,.21),mid[2]+length*sin(b))
            limb(c,wood,mid,tip,base*.36)
            r=max(1.6,h*rng.uniform(.16,.26)*(.76 if tall else 1))
            cluster(c,rng,tip,r,leaves,.56 if cherry else .86)
            if cherry:
                # 小朵沿梢头下垂，留出灯下的暗面。
                tx,ty,tz=map(round,tip)
                cluster(c,rng,(tx+r*.68*cos(b),ty-r*.46,tz+r*.68*sin(b)),r*.59,leaves,.73)
                if side==1 and i in (1,4,7) and x>0:
                    bottom=ty-round(r*.6)-rng.randint(2,3)
                    if bottom>y+1:
                        c.box(tx,bottom+1,tz,'dark_oak_fence',1,ty-bottom-1)
                        c.box(tx,bottom,tz,'hanging_lantern')
    cluster(c,rng,stem(1),max(1.9,h*.22),leaves,.72)
    # 根边的苔石、嫩叶和花瓣成小片分布，不覆盖水路或已有建筑。
    for i in range(7):
        a=angle+2.4*i
        r=rng.uniform(1.5,3)*base+1
        for _ in range(6):
            u=x+round(cos(a)*r+rng.uniform(-1.6,1.6))
            w=z+round(sin(a)*r+rng.uniform(-1.6,1.6))
            for v in range(y+2,max(0,y-4),-1):
                if c.grid[v,w+224,u+224]: continue
                if c.grid[v-1,w+224,u+224] in (c.ids.get('moss_block'),c.ids.get('grass_block')):
                    c.box(u,v,w,rng.choice(('pink_petals' if cherry else 'fern',
                          'flowering_azalea' if cherry else 'azalea','moss_carpet','mossy_cobblestone_slab')))
                    break
