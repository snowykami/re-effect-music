"""露天乐台。皮肤按纤细版展开，乐器色板借用头部左上角空白区。"""
from math import sin, cos, pi, atan2, hypot, degrees, exp, acos, radians
import json
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image
import pianist as player
import props
from skins import PALETTES, skin

U=player.UNIT
colors='63324b ad5264 e89171 fbc47a fff0b4 fff7ed 574069 68dfe3 4685ae 9464bf f5acde'.split()


def box(x,y,z,w,h,d,c,parent=None):
    u,v=2*(c%8),2*(c//8)
    props.box(x-w/2,y-h/2,z-d/2,w,h,d,(u+.3,v+.3,u+1.7,v+1.7),parent)


def rod(a,b,width,c,parent=0):
    x,y,z=(j-i for i,j in zip(a,b))
    length=hypot(x,y,z)
    bone=props.bone(parent,a,[[0,-degrees(atan2(y,hypot(x,z))),degrees(atan2(x,z)),0]])
    box(0,0,length/2,width,width,length+width*.35,c,bone)


def disc(x,y,z,r,d,c,parent=0,flat=False):
    for i in range(11):
        t=(i-5)/5.5
        w=2*r*(1-t*t)**.5
        if flat:
            box(x,y,z+r*t,w,d,r/5.5,c,props.bones[parent])
        else:
            box(x,y+r*t,z,w,r/5.5,d,c,props.bones[parent])


def harp_frame():
    props.start()
    props.atlas=Image.new('RGBA',(64,64))
    palette()
    # 保持靠近演奏者的一端不动，向低音侧延伸琴柱。
    left,right=-1.36,.34
    for y,width,height,depth,c in [(.044,1.14,.088,.49,0),(.096,1.07,.022,.45,3),(.132,.98,.052,.40,1)]:
        box(-1.06,y,.57,width,height,depth,c)
    rod((left-.10,.12,.57),(left,2.76,.57),.13,2)
    for y in (.23,.34,2.5,2.62):
        box(left-.10+.038*y,y,.57,.22,.065,.22,4)
    rod((left,.16,.57),(right,2.04,.57),.19,1)
    rod((left+.08,.15,.68),(right+.08,2,.68),.047,3)
    rod((left-.07,.24,.67),(right-.06,2.10,.67),.025,4)
    for z,r,d,c in [(.57,.21,.19,3),(.68,.13,.045,1),(.71,.065,.04,4)]:
        disc(left,2.74,z,r,d,c)
    def neck(u):
        return left+(right-left)*u,2.7-.66*u+.125*sin(2*pi*u),.57
    for i in range(24):
        rod(neck(i/24),neck((i+1)/24),.105,3)
    # 弦绕过琴颈正面的弦钉，落在共鸣板扣眼上。两处演奏共用同一组端点。
    pins=[]
    for i in range(15):
        u=.16+.66*i/14
        x,top,_=neck(u)
        base=.16+1.88*u+.134
        box(x,top,.634,.044,.044,.052,0)
        box(x,top,.666,.028,.028,.016,4)
        box(x,base,.691,.047,.047,.048,0)
        box(x,base,.72,.021,.021,.015,4)
        pins.append([round(v,7) for v in (x,base,top,.66,.714)])
    (props.folder.parent/'mod/harp-pins.json').write_text(json.dumps(pins)+'\n')
    props.save('concert_harp')


def lyre_frame():
    disc(.05,1.23,.48,.29,.15,1)
    disc(.05,1.23,.56,.25,.035,3)
    disc(.05,1.23,.59,.11,.025,0)
    for side in (-1,1):
        rod((.05+side*.21,1.23,.49),(.17+side*.31,1.83,.49),.077,2)
        disc(.17+side*.31,1.83,.49,.068,.09,4)
    rod((-.14,1.77,.5),(.48,1.77,.5),.054,3)


def percussion(times,hit):
    disc(0,.45,.79,.45,.44,1)
    disc(0,.45,1.02,.43,.04,3)
    disc(0,.45,1.05,.38,.03,5)
    disc(0,.45,1.07,.10,.015,3)
    for side in (-1,1):
        x=side*.54
        rod((x,0,.63),(x,1.12,.63),.034,6)
        for k in (-1,1):
            rod((x,.25,.63),(x+k*.19,.02,.65),.029,3)
        props.bone(0,(x,1.12,.63),[[t,5,0,side*(5+12*hit(t)*sin(9*pi*t))] for t in times])
        disc(0,0,0,.305,.032,3,len(props.bones)-1,True)
        disc(0,.03,0,.085,.048,4,len(props.bones)-1,True)
    props.bone(0,(.797,1.55,.55),[[t,8,14,15-25*hit(t)] for t in times])
    frame=len(props.bones)-1
    disc(0,0,0,.22,.076,1,frame)
    disc(0,0,.044,.18,.022,5,frame)
    for i in range(8):
        box(.21*cos(i*pi/4),.21*sin(i*pi/4),.055,.056,.056,.05,3,props.bones[frame])


def pipe_point(side,u):
    # 头部局部坐标，双簧片在脸部最下排中央并拢，向外分开。
    return side*(.014+.405*u),.064-.94*u,4*U+.55*u


def pipe_arm(side,nod,turn):
    # 与 StageProp 同序旋转握点，用掌心到肘部的距离反解肘角。
    x,y,z=pipe_point(side,.42-.05*side)
    a,b=radians(nod),radians(turn)
    y,z=y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)
    x,z=x*cos(b)+z*sin(b),z*cos(b)-x*sin(b)
    x-=side*5.5*U
    y+=12*U-.78
    reach=hypot(x,z)
    upper=player.LENGTH
    lower=upper-player.PALM/2
    d=hypot(reach,y)
    bend=acos((d*d-upper*upper-lower*lower)/(2*upper*lower))
    shoulder=atan2(reach,-y)-atan2(lower*sin(bend),upper+lower*cos(bend))
    return degrees(shoulder),degrees(atan2(x,z)),degrees(bend)


def reach_arm(side,point,body,hip,plucking):
    # 将乐器上的握点逆变换到肩关节空间，肘部向下、向外弯曲。
    shoulder=np.array([side*5.5*U,.78,0])
    delta=body.inv().apply(np.array(point)-[0,hip,0])-shoulder
    length=player.LENGTH
    palm=length-player.PALM/2
    distance=min(np.linalg.norm(delta),length+palm-.001)
    axis=delta/np.linalg.norm(delta)
    pole=np.array([-1.,.06,.85] if plucking else [.62*side,-1.,-.18])
    normal=pole-axis*(pole@axis)
    normal/=np.linalg.norm(normal)
    along=(length**2+distance**2-palm**2)/(2*distance)
    y=-(axis*along+normal*(length**2-along**2)**.5)/length
    x=np.cross(y,axis)
    x/=np.linalg.norm(x)
    upper=Rotation.from_matrix(np.column_stack((x,y,np.cross(x,y))))
    bend=acos((distance**2-length**2-palm**2)/(2*length*palm))
    wrist=body*upper*Rotation.from_euler('x',-bend)
    return upper.as_euler('xyz',degrees=True),-degrees(bend),wrist


def palette():
    for i,c in enumerate(colors):
        props.atlas.putpixel((i%8,i//8),tuple(bytes.fromhex(c))+(255,))


def build(role,base,scheme):
    props.start()
    # 复用既有衣装，另配舞台发色与虹膜。
    props.atlas=skin(base,scheme)
    palette()
    harp,drum,pipe=role=='harpist',role=='drummer',role=='pipes'
    notes=json.loads((props.folder.parents[2]/'engine/out/assets/ripples-of-past-reverie/score.json').read_text())['notes']
    attacks=sorted({t for t,p,v,h,_ in notes if 79.5<t<91 and h==int(harp or drum)
                    and (not drum or abs(t*2.25-round(t*2.25))<.04)})
    times=sorted(set([round(i/24,6) for i in range(1919,2178)]+attacks))
    def hit(t):
        return max(exp(-((t-a)/(.086 if t<a else .145))**2) for a in attacks)
    phase=(harp+2*drum+3*pipe)*1.3
    hip=.63 if harp else 12*U
    seat=0
    if harp:
        props.bone(0,keys=[[0,0,-90,0]])
        seat=len(props.bones)-1
    sway=[[t,(-5 if harp else 3)+2*hit(t),3*sin(2*t+phase),2*sin(3.53*t+phase)] for t in times]
    torso=player.limb(seat,(0,hip,0),sway,'body',center=12)
    head_keys=[[t,3+1.6*hit(t),3*sin(t+phase),0] if pipe else
               [t,6+4*hit(t),(10 if harp else 0)+6*sin(t+phase),2*cos(3*t)] for t in times]
    head=player.limb(torso,(0,12*U,0),head_keys,'head',center=8)
    if harp:
        pins=json.loads((props.folder.parent/'mod/harp-pins.json').read_text())
        for sx in (-.24,.24):
            for sz in (-.22,.22):
                box(sx,.255,sz,.071,.51,.071,0)
                box(sx,.039,sz,.083,.078,.083,3)
            box(sx,.19,0,.045,.046,.46,1)
        box(0,.503,0,.67,.072,.62,0)
        box(0,.581,0,.64,.087,.59,1)
        box(0,-.31,-.24,.62,1.22,.18,6,props.bones[head])
    elif drum:
        percussion(times,hit)
    elif pipe:
        box(0,.064,4*U,.108,.034,.012,0,props.bones[head])
        for side in (-1,1):
            for start,end,width,color in ((0,.065,.023,0),(.065,.11,.041,3),
                                          (.11,.94,.052,6),(.94,1,.083,3)):
                rod(pipe_point(side,start),pipe_point(side,end),width,color,head)
            for u in (.25,.65,.9):
                rod(pipe_point(side,u),pipe_point(side,u+.012),.059,3,head)
        rod((.21,.56,0),(.36,.82,0),.08,7,head)
    else:
        lyre_frame()
        for side in (-1,1):
            for k in range(3):
                box(side*(.42+.04*sin(k)),.33-.19*k,-.15,.19,.21,.27,10 if k<2 else 7,props.bones[head])
            for j in range(3):
                box(side*(.06+.12*j),.656-.037*j,.26,.095,.079,.12,4 if j%2 else 5,props.bones[head])
    for side in (-1,1):
        leg='bootR' if side<0 else 'bootL'
        if harp:
            knee=player.limb(seat,(side*2*U,hip,0),[[0,-78,0,0]],leg,0,6)
            player.limb(knee,(0,-6*U,0),[[0,78,0,0]],leg,6,12)
        else:
            player.limb(0,(side*2*U,hip,0),None,leg)
        upper,lower,stick=[],[],[]
        for (t,nod,turn,_),(_,lean,twist,roll) in zip(head_keys,sway):
            pulse=hit(t)
            if pipe:
                shoulder,yaw,bend=pipe_arm(side,nod,turn)
                upper.append([t,-shoulder,yaw,0])
                lower.append([t,-bend,0,0])
                continue
            if harp:
                # 琴手面向 -X，双手从弦面两侧交替靠近。以相邻弦作为指尖可达范围。
                attack=hit(t-.12) if side>0 else pulse
                x,base,top,z1,z0=pins[10 if side<0 else 11]
                v=.43+.08*sin(t*3+side)
                target=(z0+(z1-z0)*v-.67+side*(.092+.095*(1-attack)),
                        base+(top-base)*v,.57-x-.095+.04*sin(4*t+side))
            elif drum and side<0:
                # 以镲帽为支点反推固定长度鼓槌的握点，起音时槌尖触镲。
                angle=radians(4+42*pulse)
                direction=np.array([0,-sin(angle),cos(angle)])
                target=np.array([-.54,1.19+.30*(1-pulse),.63])-.42*direction
            elif drum:
                target=(.47,1.49,.50)
            elif side>0:
                target=(.405,1.53,.51)
            else:
                target=(-.115+.066*pulse,1.60+.016*sin(4*t),.795-.042*pulse)
            body=Rotation.from_euler('xyz',[lean,twist,roll],degrees=True)
            angles,elbow,wrist=reach_arm(side,target,body,hip,role=="lyre" and side<0)
            upper.append([t,*angles])
            lower.append([t,elbow,0,0])
            if drum and side<0:
                x,y,z=wrist.inv().apply(direction)
                stick.append([t,-degrees(atan2(y,hypot(x,z))),degrees(atan2(x,z)),0])
        part='right' if side<0 else 'left'
        elbow=player.limb(torso,(side*5.5*U,.78,0),upper,part,0,6,1.7)
        hand=player.limb(elbow,(0,-player.LENGTH,0),lower,part,6,12)
        if stick:
            shaft=props.bone(hand,(0,-player.LENGTH+player.PALM/2,0),stick)
            box(0,0,.15,.029,.029,.52,3,shaft)
            box(0,0,.42,.052,.052,.052,4,shaft)
    props.save(role)


if __name__=='__main__':
    harp_frame()
    build('harpist','rose','392d59 63548a a59bc4 977ae6 eaba68 796b99 fff7fa')
    build('lyre','rose',PALETTES['rose'])
    build('drummer','honey',PALETTES['honey'])
    build('pipes','mint','4563a4 74bcea bbebfe 546cee fdc879 697dc2 f5ffff')
