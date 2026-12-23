"""以琴岛为圆心的海上城市。坐标为方块中心，水面在 Y=0。"""
from math import sin, cos, pi, hypot, sqrt, tau
from random import Random
import numpy as np

W, M, D = "smooth_quartz", "calcite", "polished_deepslate"
G, L, P = "gold_block", "ochre_froglight", "pearlescent_froglight"
T, R = "oxidized_copper", "pink_terracotta"
Q, F = "quartz_pillar", "quartz_bricks"


class City:
    def __init__(self):
        self.grid = np.zeros((128,576,448),np.uint8)
        self.ids = {"air":0}
        self.rng = Random(3316968660)

    def box(self,x,y,z,b,w=1,h=1,d=1):
        self.grid[y:y+h,z+224:z+224+d,x+224:x+224+w]=self.ids.setdefault(b,len(self.ids))

    def disk(self,x,y,z,r,b,h=1):
        for i in range(-int(r),int(r)+1):
            a=int(sqrt(r*r-i*i))
            self.box(x-a,y,z+i,b,2*a+1,h)

    def spire(self,x,y,z,size,roof):
        put=self.box
        for j in range(size+2):
            r=round(size*sqrt(max(0,1-(j/(size+1))**2)))
            self.disk(x,y+j,z,r,roof)
            for dx,dz in ((r,0),(-r,0),(0,r),(0,-r)):
                put(x+dx,y+j,z+dz,G)
        j=y+size+2
        put(x,j,z,G,1,4)
        put(x,j+1,z,L)
        put(x,j+4,z,"end_rod")

    def hall(self,x,z,y,r,floors,roof):
        put=self.box
        self.disk(x,0,z,r+1.5,D,y)
        self.disk(x,y,z,r+1.5,W)
        for k in range(floors):
            b=y+1+k*8
            self.disk(x,b,z,r,F,7)
            for side in (-1,1):
                for j in range(-r+2,r-1,3):
                    a=int(sqrt(r*r-j*j))
                    for u,v in ((j,side*a),(side*a,j)):
                        put(x+u,b+2,z+v,L if self.rng.random()<.65 else "cyan_stained_glass",1,3)
                        put(x+u,b+5,z+v,G)
            for i in range(8):
                u,v=round((r+.5)*cos(i*pi/4)),round((r+.5)*sin(i*pi/4))
                put(x+u,b,z+v,Q,1,6)
                put(x+u,b+6,z+v,G)
            self.disk(x,b+7,z,r+1.5,W)
        self.spire(x,y+1+8*floors,z,r,roof)

    def tree(self,x,y,z,h):
        put=self.box
        put(x,y,z,"cherry_log",2,h,2)
        for i in range(7):
            dx,dz=round(h*.54*cos(i*2.4)),round(h*.54*sin(i*2.4))
            for j in range(1,h//2+1):
                put(x+round(2*j*dx/h),y+h//2+j,z+round(2*j*dz/h),"cherry_log",2,2,2)
            b=y+h+self.rng.randint(-2,2)
            for dy in range(-2,3):
                self.disk(x+dx,b+dy,z+dz,h*.46-abs(dy)*.85,"cherry_leaves")
            if i%2==0:
                put(x+dx,b-4,z+dz,"lantern")
                put(x+dx,b-3,z+dz,"dark_oak_fence")
        self.disk(x,y+h+3,z,h*.48,"cherry_leaves",2)

    def rings(self):
        put=self.box
        for ring,(radius,y,n) in enumerate([(55,7,20),(102,13,32),(158,21,44),(194,9,52)]):
            for i in range(1200):
                a=tau*i/1200
                x,z=round(radius*sin(a)),round(radius*cos(a))
                if abs(x)<10 and z>0:
                    continue
                # 每段拱券的内缘沿半圆退台。
                u=2*abs((i*n/1200)%1-.5)
                bottom=int((y-2)*sqrt(1-u*u))
                put(x-2,bottom,z-2,F,5,y-bottom,5)
                put(x-3,y,z-3,W,7,1,7)
                put(x,y+1,z,G if i%8 else L)
                if i%5==0:
                    put(x,y-1,z,L)
            for i in range(1,n):
                a=tau*i/n
                x,z=round(radius*sin(a)),round(radius*cos(a))
                if abs(x)<16 and z>0:
                    continue
                self.hall(x,z,y,5 if i%4 else 7,self.rng.randint(1,3) if i%4 else 4,
                          (T,R,"waxed_exposed_copper",T)[(i+ring)%4])
                if i%2:
                    r=radius-9
                    x,z=round(r*sin(a)),round(r*cos(a))
                    self.disk(x,0,z,4,"mossy_stone_bricks",y-1)
                    self.disk(x,y-1,z,5,"moss_block")
                    for j in range(6):
                        u,v=round(4*cos(j)),round(4*sin(j))
                        put(x+u,y,z+v,"pink_tulip")
                        if j%2:
                            put(x+u,y-2,z+v,L)
                    self.tree(x,y,z,6)
        # 水道从左右高台跨过航线。高处是水，桥底留出通行空间。
        for z,y in ((48,27),(90,42),(145,59)):
            for x in range(-96,97):
                u=abs((x+16)%32-16)
                foot=int((y-5)*sqrt(max(0,1-(u/16)**2)))
                put(x,foot,z-2,F,1,y-foot,5)
                put(x,y-2,z-3,G,1,1,7)
                put(x,y-1,z-4,W,1,1,9)
                put(x,y,z-2,"water",1,1,5)
                for side in (-3,3):
                    put(x,y,z+side,W)
                    if x%4==0:
                        put(x,y+1,z+side,L)
            for x in range(-80,81,32):
                put(x-2,0,z-3,Q,5,y-1,7)
                for b in (2,y//2,y-6):
                    put(x-3,b,z-4,W,7,2,9)
                    put(x,b,z-5,L)
                self.hall(x,z,y+1,4,2,T)
            for x in (-12,12):
                for j in range(5):
                    put(x,y-7+j,z-4,G if j<4 else L)
                    put(x,y-7+j,z+4,G if j<4 else L)
            for x in (-27,27):
                put(x-2,0,z-5,"water",5,y+1,2)
                put(x-2,y,z-3,"water",5)
                put(x-2,0,z-6,"sea_lantern",5)
        for x,z in ((-44,122),(44,122),(-73,-56),(68,-68)):
            self.hall(x,z,31,10,7,R)
            for dx,dz in ((11,0),(-11,0),(0,11),(0,-11)):
                self.hall(x+dx,z+dz,19,4,5,T)

    def cliffs(self):
        # 环城之外的礁石、浮岛与断柱，中央留出通向日出的水路。
        put=self.box
        for x,z,r,b in ((-54,254,17,0),(49,273,13,0),(-33,301,8,12),
                        (70,332,21,26),(-95,314,22,20),(24,324,7,0),
                        (94,170,15,44),(-91,172,13,53),(-127,79,17,61),(135,60,14,48)):
            top=b+int(r*1.4)
            for i in range(-r,r+1):
                for j in range(-r,r+1):
                    f=hypot(i,j)/r+.07*sin(.5*i)+.06*cos(.7*j)
                    if f>1: continue
                    y=top+round(1.4*sin(i*.3)+cos(j*.5)-5*f*f)
                    low=b+int((top-b)*f*.57) if b else 0
                    put(x+i,low,z+j,self.rng.choice([F,M,"diorite","stone"]),1,y-low)
                    put(x+i,y,z+j,"moss_block")
                    if self.rng.random()<.32:
                        put(x+i,y+1,z+j,self.rng.choice(["white_tulip","allium","pink_tulip"]))
            self.tree(x,top,z,min(14,r))
            for i in (-1,1):
                u=x+i*int(.6*r)
                h=self.rng.randint(7,18)
                put(u,top-4,z+3,Q,2,h,2)
                put(u-1,top-4+h,z+2,W,4,1,4)
                put(u,top-3+h,z+3,L,2,1,2)
            put(x-1,0,z-r-1,"water",3,top-3,2)
            put(x-1,top-4,z-r+1,"water",3,1,4)

    def shore(self):
        put=self.box
        for x in range(-32,33):
            for z in range(-30,30):
                r=hypot(x,z)
                y=round(4.2+(sin(x*.38)+cos(z*.29))*.7-max(0,r-16)*.51)
                if abs(x)<13 and -10<=z<=12:
                    y=4
                if y<0: continue
                put(x,0,z,M,1,y+1)
                put(x,y,z,"sand" if y<2 else "moss_block")
                if y>1 and self.rng.random()<.47 and (abs(x)>10 or z<-6):
                    put(x,y+1,z,self.rng.choice(["azure_bluet","pink_tulip","allium","short_grass"]))
        for x,z,h in ((-15,-4,13),(16,3,14),(-16,12,10),(13,-13,11),(-10,-15,10)):
            self.tree(x,4,z,h)
        # 秋千、飘带和夹有书签的书。
        for x in (-10,0):
            put(x,5,-3,"stripped_spruce_log",1,10)
            put(x,5,-3,G)
            put(x,13,-3,"stripped_spruce_log")
        put(-11,14,-3,"dark_oak_log",13)
        for x in (-8,-2):
            put(x,7,-3,"birch_fence",1,7)
            put(x,13,-3,G)
        put(-8,6,-3,"spruce_planks",7,1,2)
        put(-5,10,0,"light")
        for x in (-10,0):
            put(x,12,-2,"lantern")
            put(x,13,-2,"dark_oak_fence")
            put(x,14,-3,"cherry_leaves",1,2)
        for x in (-9,-1):
            put(x,12,-3,"flowering_azalea_leaves")
        for i in range(36):
            x,z=self.rng.randrange(-12,13),self.rng.randrange(-8,6)
            if abs(x+5)>4 or z<-4:
                put(x,5,z,self.rng.choice(["white_tulip","azure_bluet","pink_tulip","allium"]))
        for x in (-7,-3):
            put(x,11,-5,"light")
        # 琴键朝 +Z 镜头，低音落在世界坐标 +X。
        put(-12,5,6,D,25,2,6)
        put(-11,7,6,D,23,1,5)
        for x in (-12,12):
            put(x,7,6,G,1,1,6)
            put(x,8,7,"lantern")
            put(x//2,11,6,"light")
        for z in range(13,186):
            if z in range(34,39) or z in range(43,46): continue
            y=5 if z<48 else 5+(z-48)//8
            put(-5,y-2,z,F,11,2)
            put(-5,y,z,W,11)
            for x in (-5,5):
                put(x,y,z,G)
                if z%6==0:
                    put(x-1,0,z-1,Q,3,y,3)
                    put(x,y+1,z,L)
                    put(x,y+2,z,"end_rod")
            if z%7 not in (2,6):
                put(-1,y,z,"black_concrete",3)
        for x in (-8,8):
            for z in (31,42,53,178,190):
                h=self.rng.randint(7,17)
                put(x-1,0,z-1,Q,3,h,3)
                put(x-2,h,z-2,W,5,1,5)
                put(x,h+1,z,L)


def landscape():
    city=City()
    city.rings()
    city.shore()
    city.cliffs()
    return city.grid,list(city.ids)
