"""风筝草坡、树下空地与许愿原野。镜头望向 +Z，表演地面顶高 10。"""
from math import cos, hypot, sin, tau
from random import Random


def _fade(distance):
    t = min(1., max(0., distance))
    return t*t*(3-2*t)


def _height(u, z):
    # 中心走廊保持平缓，两侧缓坡遮住其他场景，远山分成两层。
    bank = _fade((abs(u)-24)/65)
    folds = 3*sin(z*.087+sin(u*.11)) + 2*cos(u*.15+z*.057) + sin(.33*u-.19*z)
    hills = 10 + folds + bank*(18 + 6*cos(.072*z+u*.04))
    hills += 9*_fade(1-abs(z+59+6*sin(u*.085))/21)
    hills += 10*_fade(1-abs(z-55+9*cos(u*.067))/28)
    if z > 84:
        # 椭圆谷地中央是排水平整的农田，边缘渐变为林坡。
        valley = hypot((u+3*sin(z*.07))/52, (z-163)/65)
        rise = _fade((valley-.92)/.57)
        hills = 10 + rise*(.74*folds + bank*(12+6*cos(z*.09-u*.04)))
        for ridge, height, width in ((254, 15, 32), (304, 32, 40)):
            outline = .75 + .22*sin(u*.1+ridge)+.15*cos(u*.25+ridge)+.08*sin(u*.56)
            hills += height*outline*_fade(1-abs(z-ridge+10*sin(u*.09+ridge))/width)
    gap = min(max(abs(u)-12, abs(z+117)-37),
              max(abs(u)-12, abs(z)-19),
              max(abs(u)-13, abs(z-162)-31))
    shore = min(u+109,100-u,z+210,338-z)
    return round((10+(hills-10)*_fade(gap/17))*_fade(shore/14))


def _tree(c, rng, x, y, z, h, leaves):
    """不对称树冠，枝杈逐级分叉，树下留出镜头通道。"""
    wood = leaves.replace('leaves','log')
    r = h//10
    c.box(x-r,y,z-r,wood,2*r+1,h//2+1,2*r+1)
    for i in range(9):
        a = i*2.4+rng.uniform(-.24,.24)
        dx,dz = cos(a),sin(a)
        length = rng.uniform(.26,.54)*h
        if i == 0:
            length = 0
        rise = round(.52*h-.45*length)
        for j in range(h):
            t = (j+1)/h
            b = int(r*(1-t))
            px,pz = x+round(dx*length*t),z+round(dz*length*t)
            py = y+h//2+round(rise*t**.7)
            c.box(px-b,py,pz-b,wood,2*b+1,2,2*b+1)
            if j < r*2:
                c.box(x+round(dx*(r+j)),y,z+round(dz*(r+j)),wood,1,2*r-j)
        crown = rng.uniform(.2,.31)*h
        for dy in range(-int(.52*crown),int(.63*crown)+1):
            c.disk(px+round(dx*dy*.4),py+dy,pz,crown-.98*abs(dy),leaves)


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
                    _tree(c,rng,u-110,y,z,rng.randrange(6,13),
                          rng.choice(('oak_leaves','oak_leaves','birch_leaves')))
    for u,z in [(-46,140),(42,190),(-21,217),(29,211),(-43,198)]:
        _tree(c,rng,u-110,_height(u,z),z,10,'oak_leaves')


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
            if z>229 and y>24+3*cos(u*.13+z*.07):
                c.box(x,y-1,z,'calcite' if y>33 else 'andesite')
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
                    leaves = rng.choice(['oak_leaves','birch_leaves','oak_leaves','cherry_leaves'])
                    _tree(c,rng,-110+u,_height(u,dz),dz,rng.randint(6,14),leaves)
    for u,z,h in ((-16,-123,12),(18,-104,13),(-14,24,15),(15,23,16),
                  (-8,37,10),(6,40,14)):
        _tree(c,rng,-110+u,_height(u,z),z,h,'oak_leaves')
    _tree(c,rng,-111,10,14,23,'oak_leaves')

    # 绕主树西侧的林窗，保留顶上树冠与山脊，只修剪航线附近的枝叶。
    for z in range(4,52):
        x = round(-117+6*_fade((z-14)/20))
        y = round(16+9*_fade((z-17)/20))
        for dx in range(-6,7):
            for dy in range(-4,8):
                if dx*dx+(dy-1)**2<=37 and c.grid[y+dy,z+224,x+dx+224] in (c.ids['oak_leaves'],c.ids['oak_log']):
                    c.box(x+dx,y+dy,z,'air')
