"""南北两座水庭，一处近海断柱，一处垂花秋千。"""
from math import sin, cos, tau, hypot
from random import Random
from city import City
import halls
import meadow


def banks(c,x,z,r):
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
            h=rng.randrange(6,16)
            c.box(u-2,0,v-2,'quartz_bricks',5,4,5)
            c.box(u-1,4,v-1,'quartz_pillar',3,h,3)
            c.box(u-1,h+4,v-1,'gold_block',3,1,3)
            c.box(u-2,h+5,v-2,'smooth_quartz',5,1,5)
            c.box(u,h+6,v,'pearlescent_froglight')
            if i%2==0:
                c.tree(u+side*8,3,v,12+i)


def shore(c):
    banks(c,110,-148,36)
    c.disk(110,0,-148,3,'moss_block')
    for i in range(15):
        a=tau*i/15
        c.box(110+round(2.5*cos(a)),1,-148+round(2.5*sin(a)),'oxeye_daisy')
    c.box(109,1,-149,'chiseled_quartz_block',3,1,3)
    banks(c,110,268,38)
    c.disk(110,0,275,9,'moss_block',3)
    c.tree(114,3,275,25)
    for i in range(10):
        c.box(114-i//2,9+i//2,275-i,'cherry_log',2,2,2)
    c.box(105,13,266,'cherry_log',8,2,2)
    for i in range(10):
        c.disk(105+i,15+i%2,266,3,'cherry_leaves',2)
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
    return c.grid,list(c.ids)
