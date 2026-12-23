"""四重奏的海岸剧场。舞台中心 (44.5, 9, -62)，观众朝北。"""
from math import hypot, sin, cos
from random import Random
from city import W, F, Q, G, L, D
from trees import tree

TILE = 'dark_prismarine'
EDGE = 'waxed_oxidized_cut_copper'


def build(c):
    rng = Random(8074)

    def put(x, y, z, block, w=1, h=1, d=1):
        c.box(44+x, 9+y, -62+z, block, w, h, d)

    # 两翼高，中间低。石岸连续落入海面，留出舞台背后的下沉花园。
    flowers = []
    for z in range(-45, 11):
        for x in range(-35, 36):
            edge = 1 - hypot(x/34, (z+18)/27) + .03*sin(x*.61+z*.42)
            if edge <= 0:
                continue
            rise = max(0, -z-15)*.35 + abs(x)*.18
            height = round(min(32*edge, 6+rise+sin(.48*x)+cos(.67*z)+sin(.2*x+.3*z)))
            if height < 1:
                continue
            put(x,-9,z,'stone',1,height)
            put(x,height-10,z,'moss_block' if height>2 else 'andesite')
            if height>2 and rng.random()<.19:
                flowers.append((x,height-9,z,rng.choice(['fern','short_grass','azure_bluet','pink_tulip'])))

    def plant(x,z,h,species):
        column=c.grid[:,224-62+z,224+44+x]
        y=column.nonzero()[0][-1].item()
        tree(c,44+x,y+1,z-62,h,species)

    for x in range(-20,21,4):
        plant(x,-34+round(2*sin(x)),rng.randint(5,10),'spruce')
    for side in (-1,1):
        for x,z,h in [(23,-24,10),(19,-14,8),(11,-11,7),(15,-7,8),(7,-8,5)]:
            plant(x*side,z,h,'cherry' if x in (11,15) else 'spruce')

    # 青瓦民居。木梁分隔窗格，灯嵌进深窗，屋檐逐层收进。
    for x,z,y in [(-16,-21,1),(-12,-15,-1),(6,-19,0),(13,-25,2),(16,-16,0)]:
        put(x-3,-9,z-3,F,7,9+y,7)
        put(x-2,y,z-2,'light_gray_terracotta',5,6,5)
        for side in (-1,1):
            put(x+2*side,y,z+2,'stripped_spruce_log',1,6)
            for floor in (1,4):
                put(x+side,y+floor,z+2,'orange_stained_glass',1,2)
                put(x+side,y+floor,z+1,L if rng.random()<.7 else 'blue_terracotta')
                put(x+side,y+floor-1,z+3,'spruce_slab')
        for j in range(4):
            put(x-3+j,y+6+j,z-3,EDGE if j==0 else TILE,7-2*j,1,7)

    # 山顶神殿与贯通花园的阶梯。
    put(-10,-9,-28,D,13,11,9)
    put(-10,2,-28,F,13,1,9)
    put(-9,3,-27,W,11,4,5)
    for x in range(-9,2):
        if x%2:
            put(x,3,-21,Q,1,4)
            put(x,6,-21,'chiseled_quartz_block')
        else:
            put(x,3,-23,'blue_terracotta',1,4)
            put(x,4,-23,'orange_stained_glass',1,2)
            put(x,4,-24,L if x%4 else 'blue_terracotta')
    put(-10,7,-28,W,13,1,9)
    for x in range(-6,7):
        h=1+(6-abs(x))//2
        put(x-4,8,-28,TILE,1,h,9)
        put(x-4,8+h,-28,EDGE,1,1,9)
    put(-4,9,-20,'chiseled_quartz_block')
    for dx,dy in [(0,1),(0,-1),(-1,0),(1,0)]:
        put(dx-4,9+dy,-20,G)
    for i in range(12):
        y=2-i//2
        put(-6,y+1,-19+i,'air',5,5)
        put(-6,-9,-19+i,F,5,10+y)
        for x in (-6,-2):
            put(x,y+1,-19+i,'polished_andesite')
            if i%4==0:
                put(x,y+2,-19+i,'lantern')

    # 石台与柱廊均为存档方块，台口两级下沉，保留中间视线。
    for i in (2,1,0):
        put(-6-i,-9,-6-i,F,13+2*i,9-i,9+2*i)
        put(-6-i,-1-i,-6-i,W,13+2*i,1,9+2*i)
    for side in (-1,1):
        for z in (-5,-2,1):
            x=side*(6 if z==-2 else 5)
            h=5 if z==1 else 4
            put(x,0,z,Q,1,h)
            put(x,0,z,'chiseled_quartz_block')
            put(x,h,z,G)
            put(x,h+1,z,'smooth_quartz_slab')
            put(x-side,-1,z,L)
        for z in (-4,-3,-2,-1,0):
            put(side*5,0,z,'flowering_azalea_leaves' if z%2 else 'cherry_leaves')
            if z%2==0:
                put(side*5,1,z,'lantern')
        put(side*4,0,1,'pink_petals')
    # 导播间地板下的栈台，前沿低于穿窗镜头。
    put(-4,-2,8,'dark_oak_planks',9,2,7)
    for x in (-4,0,4):
        for z in (8,14):
            put(x,-9,z,'stripped_spruce_log',1,7)

    for x,y,z,flower in flowers:
        column = c.grid[:,224+z-62,224+x+44]
        if column[8+y] == c.ids['moss_block'] and not column[9+y]:
            put(x,y,z,flower)
