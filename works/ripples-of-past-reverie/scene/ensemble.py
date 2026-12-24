"""露天乐台。皮肤按纤细版展开，乐器色板借用头部左上角空白区。"""
from math import sin, cos, pi, atan2, hypot, degrees, exp, acos, radians
import json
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


def strings(harp):
    if harp:
        box(-.37,.065,.57,1.62,.13,.46,0)
        rod((-1.02,.12,.57),(-.92,2.76,.57),.13,2)
        for y in (.23,.34,2.5,2.62):
            box(-1.02+.038*y,y,.57,.22,.065,.22,4)
        rod((-.92,.16,.57),(.51,2.04,.57),.19,1)
        rod((-.84,.15,.68),(.59,2,.68),.047,3)
        disc(-.92,2.74,.57,.21,.19,3)
        disc(-.92,2.74,.68,.13,.045,1)
        disc(-.92,2.74,.71,.065,.04,4)
        def top(u):
            return 2.7-.68*u+.14*sin(2*pi*u)
        for i in range(20):
            u=i/20
            rod((-.92+1.22*u,top(u),.57),(-.92+1.22*(u+.05),top(u+.05),.57),.095,3)
        rod((.30,2.02,.57),(.51,2.04,.57),.10,3)
        for i in range(15):
            u=(i+1)/16
            x=-.92+1.22*u
            rod((x,.16+1.61*u,.57),(x,top(u),.57),.012,4 if i%4 else 7)
    else:
        disc(.05,1.23,.48,.29,.15,1)
        disc(.05,1.23,.56,.25,.035,3)
        disc(.05,1.23,.59,.11,.025,0)
        for side in (-1,1):
            rod((.05+side*.21,1.23,.49),(.17+side*.31,1.83,.49),.077,2)
            disc(.17+side*.31,1.83,.49,.068,.09,4)
        rod((-.14,1.77,.5),(.48,1.77,.5),.054,3)
        for i in range(7):
            rod((-.08+i*.043,1.12,.61),(-.02+i*.063,1.77,.55),.013,4 if i%2 else 7)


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
        props.bone(0,(x,1.12,.63),[[t,5,0,side*(7+hit(t)*18)] for t in times])
        disc(0,0,0,.305,.032,3,len(props.bones)-1,True)
        disc(0,.03,0,.085,.048,4,len(props.bones)-1,True)
    props.bone(0,(.54,1.54,.46),[[t,8,14,15-25*hit(t)] for t in times])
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


def build(role,base,scheme):
    props.start()
    # 复用既有衣装，另配舞台发色与虹膜。
    props.atlas=skin(base,scheme)
    for i,c in enumerate(colors):
        props.atlas.putpixel((i%8,i//8),tuple(bytes.fromhex(c))+(255,))
    harp,drum,pipe=role=='harpist',role=='drummer',role=='pipes'
    notes=json.loads((props.folder.parents[2]/'engine/out/assets/ripples-of-past-reverie/score.json').read_text())['notes']
    attacks=sorted({t for t,p,v,h,_ in notes if 79.5<t<91 and h==int(harp or drum)
                    and (not drum or abs(t*2.25-round(t*2.25))<.04)})
    times=sorted(set([round(i/24,6) for i in range(1919,2178)]+attacks))
    def hit(t):
        return max(exp(-((t-a)/(.086 if t<a else .145))**2) for a in attacks)
    phase=(harp+2*drum+3*pipe)*1.3
    hip=.58 if harp else 12*U
    seat=0
    if harp:
        props.bone(0,keys=[[0,0,-52,0]])
        seat=len(props.bones)-1
    torso=player.limb(seat,(0,hip,0),[[t,3+2*hit(t),3*sin(2*t+phase),2*sin(3.53*t+phase)] for t in times],'body',center=12)
    head_keys=[[t,3+1.6*hit(t),3*sin(t+phase),0] if pipe else
               [t,6+4*hit(t),(22 if harp else 0)+6*sin(t+phase),2*cos(3*t)] for t in times]
    head=player.limb(torso,(0,12*U,0),head_keys,'head',center=8)
    if harp:
        box(0,.34,0,.19,.65,.19,0)
        box(0,.48,0,.72,.12,.57,1)
        box(0,-.31,-.24,.62,1.22,.18,6,props.bones[head])
        start=len(props.bones)
        root=props.bones[0]
        first=len(root['faces'])
        strings(True)
        for face in root['faces'][first:]:
            for point in face:
                point[0]-=.76
                point[2]-=.31
        for bone in props.bones[start:]:
            x,y,z=bone['offset']
            bone['offset']=(x-.76,y,z-.31)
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
        strings(False)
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
        upper,lower=[],[]
        for t,nod,turn,_ in head_keys:
            pulse=hit(t-(.16 if harp and side>0 else 0))
            if harp:
                a=111+10*side+6*sin(t*3+side)+5*pulse
                yaw=-8 if side<0 else -27
            elif drum:
                a=70+13*pulse if side>0 else 73-39*pulse
                yaw=10 if side>0 else -10
            elif pipe:
                shoulder,yaw,bend=pipe_arm(side,nod,turn)
                upper.append([t,-shoulder,yaw,0])
                lower.append([t,-bend,0,0])
                continue
            else:
                a=56+side*6+(-4 if side>0 else 12)*pulse
                yaw=-8 if side>0 else 35
            upper.append([t,-round(a-32,2),yaw,0])
            lower.append([t,-64-5*pulse,0,0])
        part='right' if side<0 else 'left'
        elbow=player.limb(torso,(side*5.5*U,.78,0),upper,part,0,6,1.7)
        player.limb(elbow,(0,-player.LENGTH,0),lower,part,6,12)
    props.save(role)


if __name__=='__main__':
    build('harpist','rose','392d59 63548a a59bc4 977ae6 eaba68 796b99 fff7fa')
    build('lyre','rose',PALETTES['rose'])
    build('drummer','honey',PALETTES['honey'])
    build('pipes','mint','4563a4 74bcea bbebfe 546cee fdc879 697dc2 f5ffff')
