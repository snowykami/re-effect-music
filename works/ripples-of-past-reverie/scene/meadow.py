"""风筝草坡、树下空地与许愿原野。镜头望向 +Z，表演地面顶高 10。"""
from math import cos, hypot, sin, tau
from random import Random
from trees import tree


def _fade(distance):
    t = min(1., max(0., distance))
    return t*t*(3-2*t)


def _range_height(u, z):
    # 两条山脊错开山口，斜向支脊沿坡脚消失。尖顶与沟槽共用连续的折线噪声。
    if z<210:
        return 0
    x = u+3*sin(z*.13)+1.5*sin(.21*u+.16*z)
    near = z-250+8*sin(.055*u)+.13*u
    far = z-293-9*cos(.072*u)+.08*u
    relief = 0
    for d,scale,offset in ((near,29,0),(far,48,24)):
        a = x+offset+.24*d+1.7*sin(.18*d+.06*u)
        crest = 1-.39*abs(sin(a*.061+1.4))-.22*abs(sin(a*.143-.7))
        crest -= .12*abs(cos(.32*a+.07*d))+.06*abs(sin(.63*a))
        crest *= .62+.38*_fade(abs(u-offset*.35)/25)
        slope = abs(d+2*sin(.21*a)+sin(.39*a))/(scale*1.05)
        shoulder = .16*abs(sin(.15*x-.09*d)+.53*cos(.26*x+.18*d))
        relief += scale*(crest+shoulder*min(1,slope*4))*max(0,1-slope)**1.35
    return relief*_fade((z-210)/23)*_fade((338-z)/35)*_fade((100-abs(u))/32)


def _height(u, z):
    # 中心走廊保持平缓，两侧缓坡遮住其他场景，远山分成两层。
    bank = _fade((abs(u)-24)/65)
    folds = 3*sin(z*.087+sin(u*.11)) + 2*cos(u*.15+z*.057) + sin(.33*u-.19*z)
    hills = 10 + folds + bank*(18 + 6*cos(.072*z+u*.04))
    hills += 9*_fade(1-abs(z+59+6*sin(u*.085))/21)
    hills += 10*_fade(1-abs(z-55+9*cos(u*.067))/28)
    if z > 68:
        # 椭圆谷地中央是排水平整的农田，边缘渐变为林坡。
        valley = hypot((u+3*sin(z*.07))/52, (z-163)/65)
        rise = _fade((valley-.92)/.57)
        basin = 10 + rise*(.74*folds + bank*(12+6*cos(z*.09-u*.04)) + _range_height(u,z))
        hills += (basin-hills)*_fade((z-68)/36)
    gap = min(max(abs(u)-12, abs(z+117)-37),
              max(abs(u)-12, abs(z)-19),
              max(abs(u)-13, abs(z-162)-31))
    shore = min(u+109,100-u,z+210,338-z)
    return round((10+(hills-10)*_fade(gap/17))*_fade(shore/(14+14*_fade((z-70)/65))))


def _court(c):
    # 用草坪镶边标记球场，保留中心跑道。石阶向柱廊升起。
    for i in range(100):
        a = tau*i/100
        c.box(-110+round(7*cos(a)),9,-92+round(7*sin(a)),'smooth_sandstone')
    for side in (-1,1):
        x = -110+side*7
        c.box(x,10,-92,'dark_oak_fence',1,4)
        c.box(x,14,-93,'white_concrete',1,2,3)
        c.box(x-side,14,-92,'cut_copper')
        for dz, height in ((-78,10),(-72,14),(-66,17)):
            c.box(x-1,10,dz-1,'quartz_bricks',3,height-7,3)
            c.box(x,10,dz,'quartz_pillar',1,height)
            c.box(x-1,10+height,dz-1,'smooth_quartz',3,1,3)
            c.box(x,11+height,dz,'gold_block')
            c.box(x,12+height,dz,'ochre_froglight')
    for i in range(12):
        c.box(-115,10,-80+i,'quartz_bricks',11,i//2+1)
        c.box(-115,10+i//2,-80+i,'smooth_quartz',11)


def _field(c, u, z, y):
    # 耕地严格限于平坦谷底，沿等高线留一条草带。
    if y != 10 or hypot((u+3*sin(z*.07))/52, (z-163)/65) > .86+.04*sin(.25*u+.12*z):
        return False
    x = u-110
    # 两格主渠随田埂弯曲，支渠补足两侧灌溉。横向木桥下留一层水。
    side = 1 if u>=0 else -1
    cross = z-round(2*sin(u*.12)+cos(u*.24)) in (156,157,184,185,206)
    channel = False
    for lane, width in enumerate((8,23,38)):
        centre = width+round(2*sin(z*.09+side+lane)+1.5*cos(.045*z+lane))
        channel |= abs(u) in (centre,centre+1)
        if abs(u)==centre+2 and (z+side*3+lane*4)%12==0:
            c.box(x,9,z,'stripped_spruce_log')
            c.box(x,10,z,'spruce_fence',1,1+lane%2)
            c.box(x,11+lane%2,z,'lantern')
            return True
    if channel or abs(u) in (0,16,31,44):
        c.box(x,8,z,'water')
        c.box(x,9,z,'spruce_planks' if cross else 'water')
    elif cross:
        c.box(x,9,z,'dirt_path')
        if abs(u)>4 and (u+z)%13==0:
            c.box(x,9,z,'ochre_froglight')
            c.box(x,10,z,'yellow_carpet')
    else:
        c.box(x,9,z,'farmland')
        c.box(x,10,z,'wheat')
    return True


def _groves(c):
    rng = Random(158)
    # 近坡由疏树过渡到后排密林，山口一侧保留流星所需的低天际线。
    for north in range(111,308,12):
        for side in (-1,1):
            edge = 51 if north<216 else 15
            for radius in range(edge,85,15):
                if rng.random()<.35:
                    continue
                u = side*(radius+rng.randrange(8))
                z = north+rng.randrange(11)
                y = _height(u,z)
                if 8<y<23:
                    tree(c,u-110,y,z,rng.randrange(6,13),
                          rng.choice(('oak','oak','birch')))
    # 山脚疏密相间的林带向山腰收细，沟谷和峭壁露出岩层。
    forest = Random(5741)
    for row in range(224,309,6):
        for col in range(-83,84,7):
            u,z = col+forest.randrange(5),row+forest.randrange(5)
            y = _height(u,z)
            if not 10<=y<=31 or forest.random()>.53+.3*sin(.14*u+.08*z)-.025*(y-16):
                continue
            if max(abs(_height(u+i,z+j)-y) for i,j in ((2,0),(-2,0),(0,2),(0,-2)))>3:
                continue
            tree(c,u-110,y,z,forest.randint(5,9),'spruce')
    for u,z in [(-46,140),(42,190),(-21,217),(29,211),(-43,198)]:
        tree(c,u-110,_height(u,z),z,10,'oak')


def build(c):
    rng = Random(3316968660)
    flora = Random(2401)
    flowers = ('oxeye_daisy','azure_bluet','cornflower','dandelion','poppy')
    for u in range(-109,101):
        x = -110+u
        for z in range(-210,339):
            y = _height(u,z)
            if not y:
                continue
            c.box(x,0,z,'stone',1,y)
            if z>218:
                seam = 2*sin(.31*u+.22*z)+cos(.54*u-.19*z)+sin(.88*u+.57*z)
                if y>26+seam:
                    rock = 'calcite' if y>39+seam*1.5 else 'andesite' if seam>0 else 'stone'
                    c.box(x,y-3,z,rock,1,3)
                    continue
            c.box(x,max(0,y-4),z,'dirt',1,min(3,y-1))
            c.box(x,y-1,z,'grass_block')
            if z>=105:
                if not _field(c,u,z,y) and y>4:
                    # 坡上的野草和野花使用独立随机流，保留其他分镜的植被分布。
                    tuft = sin(u*.38)+sin(z*.26+cos(u*.16))
                    if flora.random()<.24+.10*tuft:
                        c.box(x,y,z,flora.choice(flowers) if tuft>1.3 else 'short_grass')
                continue
            if hypot(u,z)<9.5 or (abs(u)<=6 and -151<=z<=-81):
                continue
            p = rng.random()
            if p<.17:
                patch = sin(.23*u+.3*cos(.39*z))+cos(.34*z-.17*u)
                c.box(x,y,z,flowers[int((u*.03+sin(z*.12))*4)%5]
                      if patch>.66 or p<.015 else 'short_grass')
    # 弯道、桥头和田缘可能超出水源的四格范围。按固定顺序补浅水塘。
    for z in range(105,224):
        for x in range(-161,-58):
            if c.grid[10,z+224,x+224]!=c.ids['wheat']:
                continue
            if c.ids['water'] not in c.grid[9,z+220:z+229,x+220:x+229]:
                for dz in range(3):
                    if c.grid[10,z+224+dz,x+224]!=c.ids['wheat']:
                        break
                    c.box(x,10,z+dz,'air')
                    c.box(x,9,z+dz,'water')
    _court(c)
    _groves(c)
    rng = Random(3316968660)
    for z0,z1 in ((-177,-41),(-39,86)):
        for z in range(z0,z1,9):
            for side in (-1,1):
                for k in range(2):
                    u = side*rng.randint(21+k*30,45+k*30)
                    dz = z+rng.randint(-4,4)
                    leaves = rng.choice(['oak','birch','oak','cherry'])
                    tree(c,-110+u,_height(u,dz),dz,rng.randint(6,14),leaves)
    for u,z,h in ((-16,-123,12),(18,-104,13),(-16,26,14),(17,27,15),
                  (-8,37,10),(6,40,14)):
        tree(c,-110+u,_height(u,z),z,h,'oak')
    tree(c,-111,_height(-1,25),25,17,'oak')

    # 绕主树西侧的林窗，保留顶上树冠与山脊，只修剪航线附近的枝叶。
    for z in range(4,52):
        x = round(-117+6*_fade((z-14)/20))
        y = round(16+9*_fade((z-17)/20))
        for dx in range(-6,7):
            for dy in range(-4,8):
                if dx*dx+(dy-1)**2<=37 and c.grid[y+dy,z+224,x+dx+224] in (c.ids['oak_leaves'],c.ids['oak_wood']):
                    c.box(x+dx,y+dy,z,'air')

    # 林窗下沿按制作存档逐排还原倒木。只剪掉挡住蝶群的橡树叶。
    for y,z,left,right in (
        (18,35,-112,-112),(18,36,-111,-111),
        (19,33,-114,-114),(19,33,-111,-111),(19,34,-115,-110),
        (19,35,-115,-110),(19,36,-113,-110),(19,37,-113,-111),
        (20,35,-114,-109),(20,36,-114,-110),(20,37,-114,-111),
    ):
        for x in range(left,right+1):
            if c.grid[y,z+224,x+224]==c.ids['oak_leaves']:
                c.box(x,y,z,'air')
    for x,y,z,length in (
        (-113,16,34,3),(-115,17,34,4),(-114,17,35,5),
        (-117,18,34,6),(-115,18,35,3),(-118,19,34,1),
    ):
        c.box(x,y,z,'oak_wood_x',length)
    c.box(-113,17,34,'oak_wood_z',1,1,2)
    c.box(-110,16,35,'oak_wood')
