"""四重奏的山城露台。以舞台中心为原点，远景只保留面向观众的可见面。"""
from math import sin, cos, pi
from random import Random
import props


def build():
    props.start()
    rng=Random(8074)
    colors={
        'ridge':'384965','hill':'29425a','rock':'29354c','moss':'2b5555','hedge':'23434a',
        'pine':'1a3842','tip':'3e6868','branch':'392f44','bud':'985a82','petal':'d491a8',
        'wall':'67668a','shade':'424867','roof':'345671','tile':'59829a','marble':'b0b4d2',
        'gold':'daa568','lamp':'ffdc92','ink':'282e50','trim':'68c3c9','stone':'8389a8','amber':'bd8b69','dusk':'575675','blush':'c97996'}
    uv={}
    for i,(name,rgb) in enumerate(colors.items()):
        u,v=i%6*20,i//6*20
        base=bytes.fromhex(rgb)
        for y in range(16):
            for x in range(16):
                delta=rng.randrange(-7,8)
                props.atlas.putpixel((u+x,v+y),tuple(min(255,c+delta) for c in base))
        uv[name]=(u+.5,v+.5,u+15.5,v+15.5)

    def block(x,y,z,w,h,d,c):
        faces=props.root['faces']
        props.box(x-w/2,y,z-d/2,w,h,d,uv[c])
        # 镜头始终朝北，背面不可见。
        faces.pop(-6)

    def fir(x,y,z,h):
        block(x,y,z,.12*h,h*.8,.12*h,'branch')
        for i in range(5):
            w=h*(.31-.053*i)
            block(x,y+h*(.18+.158*i),z,w,h*.19,w,'tip' if i==4 else 'pine' if i%2 else 'hedge')

    def cherry(x,y,z,h):
        block(x,y,z,.38,h*.71,.4,'branch')
        for i in range(7):
            dx=sin(i*2.4)*h*.43
            top=y+h-.45*abs(dx)+rng.uniform(-.34,.28)
            dz=z+cos(i*2.4)*1.1
            for n in range(3):
                u=(n+.5)/3
                block(x+u*dx,y+.55*h+u*(top-.85-y-.55*h),z+u*(dz-z),
                      abs(dx)/3+.26,.39,abs(dz-z)/3+.24,'branch')
            for j in range(3):
                size=rng.uniform(.71,1.22)
                block(x+dx+rng.uniform(-.45,.45),top-.94+j*.31,dz,size,.44,size,('bud','blush','petal')[j])
            for k in range(5):
                a=k*2.4
                block(x+dx+.64*sin(a),top-.94+.18*k,dz+.6*cos(a),.45,.43,.48,
                      'bud' if k<2 else 'blush' if k<4 else 'petal')
            if i%2:
                block(x+dx,top-1.52,dz+.28,.37,.73,.48,'bud')

    # 山脊在两侧逐渐升高，中部压低，留出极光与烟花。
    for layer,z in enumerate((-36,-25,-14,-8)):
        step=(2.4,1.7,1.3,.94)[layer]
        for i in range(-20,21):
            x=step*i
            top=(5.3,2.6,.5,-.66)[layer]+abs(x)*.14+sin(x*.49+layer)*.63+rng.uniform(-.42,.42)
            block(x,-5,z,step,5+top,step*2,('ridge','hill','rock','rock')[layer])
            block(x,top,z,step,.33,step*2,'hill' if layer==0 else 'moss')
            if layer in (1,2) and abs(x)>3.6 and not 3<x<8 and rng.random()<.82:
                fir(x,top+.3,z+.25,rng.uniform(2.3,5.7))
            if layer==3 and abs(x)>6.2 and i%3==0:
                cherry(x,top+.18,z,rng.uniform(2.6,4.1))

    # 山腰的窗与斜屋顶。
    for x,y,z,w in [(-14,3,-20,4),(-10,2,-16,3.6),(5.2,2.15,-18,3.7),(9.7,3.32,-21,4.8),(13,2,-15,3.8)]:
        block(x,-2,z,w,y+5,3,'wall')
        for j in range(4):
            block(x,y+3+j*.37,z,w+.6-j*.88,.41,3.5,'tile' if not j else 'roof')
        for side in (-1,1):
            for j in range(2):
                block(x+side*w*.24,y+.18+j*1.4,z+1.53,.57,.91,.14,'ink')
                block(x+side*w*.24,y+.24+j*1.4,z+1.62,.29,.62,.07,'amber' if rng.random()<.74 else 'dusk')

    # 青瓦山花、三重台基、暖光内殿和前排柱廊。
    x,z=-3.7,-24
    block(x,-3,z,11,4.8,5,'shade')
    block(x,1.8,z,10,4.4,3,'wall')
    for j in range(3):
        block(x,1.7+j*.22,z+1,12-j*.62,.24,6-j*.54,'marble')
    for i in range(-3,4):
        u=x+1.53*i
        block(u,2.35,z+2.65,.54,3.64,.59,'stone')
        block(u,5.77,z+2.65,.86,.34,.82,'gold')
        if i<3:
            block(u+.765,2.37,z+1.58,.87,3.22,.16,'dusk')
            block(u+.765,2.4,z+1.69,.24,1.9,.11,'amber')
    block(x,6,z,11.7,.4,6.6,'marble')
    for i in range(-9,10):
        h=2.18-.225*abs(i)
        block(x+i*.63,6.4,z,.63,h,6.35,'roof')
        block(x+i*.63,6.4+h,z,.63,.18,6.79,'tile')
        block(x+i*.63,6.33+h,z+3.22,.63,.12,.22,'gold')
    for i in range(8):
        a=i*pi/4
        block(x+.55*cos(a),7.16+.55*sin(a),z+3.22,.21,.2,.14,'gold')
    block(x,7,z+3.23,.42,.5,.16,'lamp')

    # 白石阶从林间逐级登上殿前，左右错落种植矮松。
    for i in range(12):
        block(x,-.82+i*.235,-13-i*.68,3.1,.24,.69,'stone')
        for side in (-1,1):
            block(x+1.69*side,-.76+i*.235,-13-i*.68,.29,.31,.69,'shade')
            if i%4==1:
                block(x+1.69*side,-.43+i*.235,-13-i*.68,.18,.21,.21,'lamp')
    for u in (-8,-6.8,-.65,.64,2):
        fir(u,.5,-12,rng.uniform(1.7,3.5))

    # 近景花池及小灯，压低至膝盖以下。
    for side in (-1,1):
        for j in range(3):
            u=side*(4.33-j*.43)
            v=.92-1.86*j
            block(u,0,v,.43,.34,.43,'ink')
            block(u,.34,v,.48,.064,.48,'gold')
            block(u,.404,v,.28,.36,.28,'lamp')
            block(u,.764,v,.41,.069,.41,'ink')
            block(u,.833,v,.15,.09,.15,'gold')
        for j in range(13):
            u=side*(4.21+.24*cos(j*2.4))
            v=.38-.43*j
            block(u,.01,v,.43,.24,.48,'hedge')
            block(u,.24,v,.19,.14,.19,'petal' if j%2 else 'lamp')
    props.save('terraces')


if __name__=='__main__':
    build()
