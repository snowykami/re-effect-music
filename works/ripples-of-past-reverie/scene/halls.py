"""《一页涟漪》东岸。樱花水道通往念白的海湾。"""
from random import Random
from math import atan2, cos, hypot, pi, sin, tau

from city import D, F, G, L, P, Q, R, T, W

X = 115
NIGHT = "blue_terracotta"
BRASS = "waxed_cut_copper"
BLUE = "dark_prismarine"
WOOD = "dark_oak_planks"


def circle(c, y, z, radius, block, height=1):
    for i in range(radius * 9):
        a = tau * i / (radius * 9)
        c.box(X + round(radius*cos(a)), y, z + round(radius*sin(a)), block, 1, height)


def concert(c):
    put = c.box
    # 近景嵌金石台与八瓣花纹。中间给乐器留出平面。
    c.disk(X, 0, 0, 16, D, 3)
    c.disk(X, 3, 0, 16, G)
    c.disk(X, 4, 0, 16, W)
    for r, block in ((15, T), (13, G), (11, F), (4, G), (3, R)):
        circle(c, 4, 0, r, block)
    for i in range(360):
        a = i*pi/180
        r = 5 + 5*abs(sin(4*a))
        put(X+round(r*cos(a)), 4, round(r*sin(a)), BRASS)
    # 半圆看台，放射状通道穿过连续的色带。
    for dx in range(-31, 32):
        for z in range(-6, 32):
            r = hypot(dx,z)
            if not 17 <= r < 32:
                continue
            row = int(r-17)
            h = 2 + row//2
            aisle = abs(sin(8*atan2(dx,z))) < .25
            put(X+dx,0,z,F,1,h)
            put(X+dx,h,z,W if aisle else (T if row%2 else BLUE))
            if aisle and row%4==0:
                put(X+dx,h,z,L)
    # 两翼柱廊，正中留出低矮的天际线给烟花。
    for side in (-1, 1):
        for n in range(7):
            a = .2 + n*.24
            x, z = X+side*round(33*cos(a)), round(33*sin(a))
            top = 28-n*2
            for y, width, block, h in ((0,5,D,9),(9,5,W,2),(11,3,G,1),
                                       (12,3,Q,top-12),(top,5,W,1),(top+1,3,G,1),
                                       (top+2,3,L,1),(top+3,3,T,1)):
                put(x-width//2,y,z-width//2,block,width,h,width)
            put(x,top+4,z,"end_rod")
            if n<6:
                for k in range(41):
                    b=a+.24*k/40
                    xx,zz=X+side*round(33*cos(b)),round(33*sin(b))
                    y=top-5+round(4*sin(pi*k/40))-round(2*k/40)
                    put(xx-1,y,zz-1,W,3,2,3)
                    put(xx-1,y+2,zz-1,T,3,1,3)
        for n in range(3):
            x=X+side*(42+18*n)
            c.hall(x,8+7*n,4,8,2+n,T if n%2 else R)
            c.tree(X+side*(24+7*n),2,-12,9+n)
            c.disk(X+side*(24+7*n),0,-12,5,"moss_block",2)
        for z in (-6,0,6):
            x=X+side*14
            put(x,5,z,Q,1,2)
            put(x,7,z,L)
            put(x,8,z,G)
            put(x,9,z,"end_rod")


def blossom_inlet(c):
    # 两岸错开，树梢在向海的一端渐低。中间留出宽二十格的天空给谱线。
    put=c.box
    rng=Random(76091)
    state=c.rng.getstate()
    for side,z,offset,radius,top,tree in (
            (-1,56,21,10,5,12), (1,61,20,9,4,11),
            (-1,70,18,9,4,9), (1,77,19,10,4,10),
            (-1,85,20,10,3,8), (1,91,24,8,2,7)):
        x=X+side*offset
        for dz in range(-radius,radius+1):
            for dx in range(-radius,radius+1):
                r=hypot(dx,dz*1.15)+.55*sin(dx+dz*.63)+.37*cos(dz*2)
                if r>radius: continue
                h=1+int((top-1)*min(1,(radius-r)*1.45/radius))
                put(x+dx,0,z+dz,'andesite',1,h)
                put(x+dx,h-1,z+dz,'moss_block')
                if rng.random()<.55:
                    put(x+dx,h,z+dz,rng.choice(('short_grass','flowering_azalea',
                                                 'pink_tulip','azure_bluet','oxeye_daisy')))
        c.tree(x,top,z,tree)
        # 向水面伸出短埠，木桩上的暖灯只照亮花岸和近水。
        for j in range(5):
            edge=x-side*(radius-2+j)
            put(edge,1,z-1,'spruce_planks',1,1,3)
        for dz in (-1,1):
            put(edge,0,z+dz,'stripped_spruce_log',1,3)
            put(edge,3,z+dz,'lantern')
    c.rng.setstate(state)

    # 两道漂灯沿缓弯的水流疏落分布，船道尽头的留白接住日轮倒影。
    for side in (-1,1):
        for i in range(11):
            z=57+3*i+rng.randrange(2)
            x=X+side*rng.randint(4,6)+round(1.5*sin(z*.23))
            put(x,0,z,'dark_oak_planks')
            put(x,1,z,'lantern')
            for j in range(rng.randrange(2,5)):
                px=x+side*rng.randint(1,3)
                if abs(px-X)<8:
                    put(px,0,z+rng.randint(-1,1),'lily_pad')


def tide_gate(c):
    put = c.box
    blossom_inlet(c)
    # 远岬给水天留出空隙。用局部种子，不消耗后面秋千的树形随机序列。
    rng=Random(95111)
    for side in (-1,1):
        for i in range(7):
            x=X+side*(20+i*10)
            z=139+rng.randrange(39)
            for dx in range(-12,13):
                for dz in range(-9,10):
                    h=round((5+i*1.6)*(1-hypot(dx/13,dz/10))+sin(dx*.7+dz*.5))
                    if h>0:
                        put(x+dx,0,z+dz,'stone',1,h)
                        put(x+dx,h-1,z+dz,'moss_block')
    # 镜头从两座花岸之间滑入，种子落在单独的苔岛上。
    for side in (-1,1):
        for j in range(3):
            x=X+side*(15+j*6)
            z=103+j*8+side*2
            for dx in range(-6,7):
                for dz in range(-7,8):
                    r=hypot(dx,dz*.83)+.65*sin(dx+dz*.5)
                    if r>6: continue
                    h=1+int((6-r)*.6)
                    put(x+dx,0,z+dz,'stone',1,h)
                    put(x+dx,h-1,z+dz,'moss_block')
                    if rng.random()<.52:
                        put(x+dx,h,z+dz,rng.choice(('oxeye_daisy','pink_tulip','azure_bluet','short_grass')))
            if j!=1:
                c.tree(x,3,z,7+j)
            put(x-side*4,2,z,'lantern')
    # 低矮海岬挡住另一场秋千的灯光，主视线留在海天线上。
    for dx in range(-25,26):
        for dz in range(-6,7):
            h=round(10.5+.085*dx+1.5*cos(.36*dx)-.009*dx*dx-.22*dz*dz)
            if h>0:
                put(X+dx,0,165+dz,'stone',1,h)
                put(X+dx,h-1,165+dz,'moss_block')
    # 让前缘露出水面，发芽点周围留白。
    for z,left,right in ((99,118,119),(100,116,120),(101,117,119),(102,119,119)):
        put(left,0,z,'moss_block',right-left+1)
    for x,z,plant in ((116,100,'moss_carpet'),(117,101,'azure_bluet'),
                      (119,101,'pink_petals'),(120,100,'fern'),(119,102,'mossy_cobblestone_slab')):
        put(x,1,z,plant)
    for x,z in ((115,99),(116,98),(117,99),(120,102),(121,101)):
        put(x,0,z,'lily_pad')


def carriage(c):
    put=c.box
    # 胡桃木窗框、铜饰拱顶、连续镜面地毯与分组座位。
    put(X-8,5,136,D,17,1,46)
    put(X-8,6,136,WOOD,17,1,46)
    put(X-2,6,136,"red_wool",5,1,46)
    put(X-8,17,136,NIGHT,17,1,46)
    put(X-1,17,136,"light_blue_stained_glass",3,1,46)
    for z in (136,181):
        put(X-8,7,z,WOOD,17,10)
        put(X-2,7,z,BLUE,5,7)
        put(X-1,9,z,L,3,3)
        put(X,7,z,G,1,7)
    for s in (-1,1):
        wall=X+s*8
        put(wall,7,137,WOOD,1,2,44)
        put(wall,9,137,"glass",1,6,44)
        put(wall,15,137,WOOD,1,2,44)
        for x,y,b in ((8,9,G),(7,15,BRASS),(6,16,WOOD),(5,16,G),(3,6,G),(2,17,G)):
            put(X+s*x,y,137,b,1,1,44)
        for z in range(137,181,8):
            put(wall,7,z,WOOD,1,10)
            put(X+s*7,7,z,BLUE,1,9)
            put(X+s*6,12,z,L,1,2)
            put(X+s*6,14,z,G)
            for dx in range(7):
                put(X+s*dx,16-max(0,dx-4),z,BRASS)
            put(X+min(s*7,s*5),7,z+2,"red_wool",3,1,5)
            put(X+s*7,8,z+2,"red_terracotta",1,2,5)
            for dz in (2,6):
                put(X+min(s*6,s*5),8,z+dz,WOOD,2)
            put(X+s*4,7,z+4,"dark_oak_fence")
            put(X+s*4,8,z+4,W)
            put(X+s*4,9,z+4,"lantern")
            put(X,15,z,G)
            put(X,14,z,L)
        # 车窗外的原野和远处杉林。
        for dx in range(15,92):
            for z in range(133,186):
                h=round(3+1.5*sin(dx*.12+z*.08)+sin(z*.33))
                put(X+s*dx,0,z,"yellow_terracotta",1,h+1)
                put(X+s*dx,h+1,z,"yellow_wool" if (dx+z)%5 else "orange_wool")
                if dx>45 and (dx*73+z*39)%223==0 and 137<=z<=181:
                    put(X+s*dx,h+2,z,"spruce_log",1,8)
                    for j in range(7):
                        c.disk(X+s*dx,h+5+j,z,3-j*.45,"spruce_leaves")


def build(c):
    concert(c)
    state=c.rng.getstate()
    tide_gate(c)
    c.rng.setstate(state)
