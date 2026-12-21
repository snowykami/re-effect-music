"""月下花庭和星夜管风琴。以琴键前缘的 Z 坐标作为各自原点。"""
import math
import random


def decorate(boxes, end, opening='garden', finale='organ'):
    rng=random.Random(1911225302)

    def put(x,y,z,block,w=1,h=1,d=1):
        boxes.append([x,y,base+z,w,h,d,block])

    def isle(x,z,r):
        for i in range(-r,r+1):
            for j in range(-r,r+1):
                dist=math.hypot(i,j)+rng.random()*.65
                if dist>r+.3: continue
                h=1+int(dist<r-.9)
                put(x+i,0,z+j,'mossy_stone_bricks' if h==1 else 'moss_block',1,h)
                if rng.random()<.26:
                    put(x+i,h,z+j,rng.choice(['flowering_azalea','azalea','fern','allium','pink_tulip']))

    def bloom(x,y,z,r):
        for i in range(-r,r+1):
            for j in range(-r,r+1):
                q=math.hypot(i,j)/r
                if q>rng.uniform(.83,1.13): continue
                top=y+round(1.7*(1-q)+rng.random())
                low=y-rng.randrange(2)
                put(x+i,low,z+j,'cherry_leaves',1,top-low+1)
                if q>.65 and rng.random()<.15:
                    length=rng.randint(1,4)
                    put(x+i,low-length,z+j,'cherry_leaves',1,length)
                elif q>.61 and rng.random()<.032:
                    length=rng.randint(1,3)
                    put(x+i,low-length,z+j,'dark_oak_fence',1,length)
                    put(x+i,low-length-1,z+j,'ochre_froglight')

    def garden(side):
        for j,(x,z,r,h) in enumerate([(23,9,5,11),(25,26,6,16),(15,42,4,10),(32,57,5,14)]):
            x=side*x
            h+=rng.randint(-2,2)
            isle(x,z,r)
            for k in range(h):
                u=x-side*round(1.9*math.sin(k*.36))
                put(u-1,k,z-1,'cherry_log',2 if k>h*.55 else 3,1,3)
            for direction,delta,depth in [(-1,-3,1),(1,-1,-2),(-1,1,4),(0,3,0)]:
                y=h+delta
                for k in range(7):
                    u=x+side*direction*k
                    v=z+round(k*depth/6)
                    put(u,y-5+k,v,'cherry_log',2,2,2)
                bloom(u,y+1,v,r)
            put(x,2,z-2,'lantern')
        for x,z in [(13,-5),(21,-3),(15,5),(12,18),(9,32),(8,-10),(24,-13)]:
            x*=side
            isle(x,z,2 if z<0 else 3)
            put(x,1,z,'dark_prismarine',1,2)
            put(x,3,z,'lantern')
        for k in range(42):
            x=side*rng.randint(3,19)
            z=rng.randint(-12,-3)
            put(x,0,z,'lily_pad')

    def organ(side):
        def place(x,y,z,block,w=1,h=1,d=1):
            put(x if side>0 else 1-x-w,y,z,block,w,h,d)
        for z in [10,27,44,61]:
            for x in [14,26]:
                for y,w,h,mat in [(0,7,2,'deepslate_tiles'),(2,5,2,'dark_prismarine'),(4,3,10,'quartz_pillar'),(14,5,1,'weathered_copper'),(15,3,3,'smooth_quartz'),(18,1,4,'oxidized_copper')]:
                    place(x-w//2,y,z-w//2,mat,w,h,w)
                place(x,4,z-2,'oxidized_copper',1,10)
                place(x,5,z-3,'sea_lantern')
                place(x,22,z,'end_rod')
            for i in range(1,14):
                y=round(12+12*math.sqrt(1-(i/14)**2))
                place(i,y,z,'smooth_quartz',1,2,2)
                place(i,y+2,z,'oxidized_copper',1,1,2)
                if i in (5,11):
                    place(i,y-3,z,'dark_oak_fence',1,3)
                    place(i,y-4,z,'ochre_froglight')
            place(0,24,z,'sea_lantern')
        for i in range(13):
            x=10+i
            h=round(6+10*math.sin(i/12*math.pi)**2)
            z=19+abs(i-6)
            place(x,0,z,'polished_deepslate',1,4,3)
            place(x,4,z,'quartz_pillar' if i%2 else 'cut_copper',1,h)
            place(x,h+4,z,'gold_block')
            place(x,h+5,z,'end_rod')
        for x in range(4,20):
            z=round(-3-(x-4)**2*.027)
            place(x,0,z,'dark_prismarine',1,1,2)
            if x%4==0:
                place(x,1,z,'polished_blackstone_wall')
                place(x,2,z,'lantern')
        for x in (19,22):
            place(x,0,-3,'deepslate_tiles',2,4,3)
            place(x,4,-3,'cut_copper',2,1,3)
            place(x,5,-2,'sea_lantern')

    for base,style in [(0,opening),(end,finale)]:
        build={'garden':garden,'organ':organ}[style]
        for side in (-1,1):
            build(side)
