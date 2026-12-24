"""南北两座水庭，一处樱林琴岛，一处垂花秋千。"""
from math import sin, cos, tau, hypot
from random import Random
from city import City
from trees import limb, cluster
import halls
import meadow
import terraces


def banks(c,x,z,r,*,grove=False):
    rng=Random(z)
    for i in range(-r,r+1):
        for j in range(-r,r+1):
            d=hypot(i,j)+2*sin(.39*i)+1.4*cos(.41*j)
            if d>r or d<11 or (abs(i)<9 and j<0):
                continue
            h=1+int((d-11)*.15*(1+.6*sin(j*.34+i*.16)))
            c.box(x+i,0,z+j,'stone',1,h)
            c.box(x+i,h-1,z+j,'moss_block')
            if rng.random()<.35:
                c.box(x+i,h,z+j,rng.choice(['azure_bluet','oxeye_daisy','short_grass','pink_tulip']))
    for side in (-1,1):
        for i in range(6):
            a=i*.47
            u,v=x+round(side*17*cos(a-.58)),z+round(17*sin(a-.58))
            if grove:
                # 琴岛岸边内外两层樱树交错，根部沿苔岸扎入土层，正中留出水面。
                if i%2==0:
                    u+=side*8
                elif i==5:
                    u+=side*2
                ground=c.grid[:,v+224,u+224]
                y=max((j+1 for j,b in enumerate(ground) if b==c.ids['moss_block']),default=1)
                c.tree(u,y,v,12+i if i%2==0 else 9+i)
                continue
            h=rng.randrange(6,16)
            c.box(u-2,0,v-2,'quartz_bricks',5,4,5)
            c.box(u-1,4,v-1,'quartz_pillar',3,h,3)
            c.box(u-1,h+4,v-1,'gold_block',3,1,3)
            c.box(u-2,h+5,v-2,'smooth_quartz',5,1,5)
            c.box(u,h+6,v,'pearlescent_froglight')
            if i%2==0:
                c.tree(u+side*8,3,v,12+i)


def shore(c):
    banks(c,110,-148,36,grove=True)
    c.disk(110,0,-148,3,'moss_block')
    fringe=('oxeye_daisy','pink_petals','moss_carpet','azure_bluet','fern','pink_tulip','moss_carpet')
    for i in range(15):
        a=tau*i/15
        c.box(110+round(2.5*cos(a)),1,-148+round(2.5*sin(a)),fringe[i%len(fringe)])
    c.box(109,1,-150,'air',3,1,1)  # 给琴凳和踏板留出落脚处
    c.box(109,1,-149,'chiseled_quartz_block',3,1,3)
    c.box(110,1,-149,"air")  # 键盘下凹入一格，留出膝部与踏板空间
    # 谱架两侧的灯是渲染模型，用隐形光源照亮琴面与近岸。
    for x in (109,111):
        c.box(x,2,-149,"light")
    banks(c,110,268,38)
    c.disk(110,0,275,9,'moss_block',3)
    c.tree(114,3,275,25)
    # 秋千横枝从主干分叉，绳端落在两枚枝节上。
    limb(c,'cherry_wood',(114,9,275),(112,13,266),1.7,1)
    limb(c,'cherry_wood',(112,13,266),(105,13,266),1,.5)
    rng=Random(275)
    for u,v,w in [(104,15,265),(108,16,267),(113,15,266),(116,17,268)]:
        limb(c,'cherry_wood',(min(112,max(105,u)),13,266),(u,v,w),.7)
        cluster(c,rng,(u,v,w),3.4,'cherry_leaves',.62)
    for i in range(34):
        c.box(108,1,238+i,'spruce_planks',5,1)
        if i%5==0:
            for u in (108,112):
                c.box(u,0,238+i,'stripped_spruce_log',1,3)
                c.box(u,3,238+i,'lantern')


def landscape():
    c=City()
    meadow.build(c)
    halls.build(c)
    shore(c)
    terraces.build(c)
    return c.grid,list(c.ids)
