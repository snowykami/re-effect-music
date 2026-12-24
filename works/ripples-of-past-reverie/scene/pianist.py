"""在原版纤细皮肤上分出肘、膝，按水庭 MIDI 预烘焙演奏动作。"""
from math import atan2, acos, sin, cos, degrees, hypot, radians, exp
from bisect import bisect_right
import json
import props
from skins import rects, skin

UNIT=.078
LENGTH=5.5*UNIT
PALM=1.8*UNIT


def eye_details(bone):
    # 模型图集头部未用的 8×8 区域分给双眼，原版皮肤仍按标准 UV 显示。
    for x,u,left,right in ((10,24,-2.25,-1),(13,28,1,2.25)):
        pupil=props.atlas.getpixel((x,13))
        iris=props.atlas.getpixel((x,14))
        for j,weight in enumerate((0,0,0,.12,.46,.82,1,1)):
            color=tuple(round(a+(b-a)*weight) for a,b in zip(pupil,iris))
            for i in range(4):
                props.atlas.putpixel((u+i,j),color)
        for i,j in ((1,1),(2,1),(1,2)):
            props.atlas.putpixel((u+i,j),(239,249,255,255))
        # 保持高光方向一致，虹膜略宽于基础像素，近景中不露出底色。
        bone['faces'].append([[a*UNIT,b*UNIT,4.025*UNIT,c/64,d/64] for a,b,c,d in
                              ((left,3,u,0),(left,1,u,8),(right,1,u+4,8),(right,3,u+4,0))])


def limb(parent,offset,keys,part,start=0,end=None,center=0):
    bone=props.bone(parent,offset,keys)
    for layer in (0,1):
        for i,(u,v,w,h) in enumerate(rects(part,layer)):
            height=end or rects(part,layer)[0][3]
            if i<4:
                v+=start
                h=height-start
            pad=(.44 if part=='head' else .19)*layer
            a=rects(part,layer)[0][2]/2+pad
            b=rects(part,layer)[2][2]/2+pad
            top=center+pad
            bottom=center-(height-start)-pad
            if part in ('left','right'):
                b=(1.05 if start==10 else 1.45)+pad
                bottom=-(PALM if start==10 else LENGTH)/UNIT-pad
            elif part.startswith('boot') and start==6:
                bottom=-6.7-pad
            vertices=[(-a,top,b),(-a,bottom,b),(a,bottom,b),(a,top,b),
                      (a,top,-b),(a,bottom,-b),(-a,bottom,-b),(-a,top,-b)]
            # 每面从左上起绕外法线，侧面沿皮肤展开图依次衔接。
            ids=('0123','4567','7610','3254','7034','1652')[i]
            bone['faces'].append([[round(k*UNIT,6) for k in vertices[int(j)]]+[x/64,y/64]
                                  for j,(x,y) in zip(ids,[(u,v),(u,v+h),(u+w,v+h),(u+w,v)])])
    if part=='head':
        eye_details(bone)
    return len(props.bones)-1


def targets(notes,hand):
    groups={}
    for t,pitch,velocity,channel,_ in notes:
        if channel==hand and (t<31.111 or t>=172):
            black=pitch%12 in (1,3,6,8,10)
            white=sum(k%12 not in (1,3,6,8,10) for k in range(21,pitch))
            groups.setdefault(t,[]).append(((26-white-(0 if black else .5))*.052,black,velocity))
    events=[]
    for t,chord in sorted(groups.items()):
        x=sum(k[0] for k in chord)/len(chord)
        black=any(k[1] for k in chord)
        events.append((t,x,2.16+(.029 if black else 0),.72 if black else .59,max(k[2] for k in chord)))
    return events


def stroke(events,t):
    # 手指可代劳相邻几键。先按乐句平滑掌心，再让手腕随重音轻压。
    i=bisect_right(events,(t,float('inf')))-1
    x=events[max(0,i)][1]
    if i<0:
        x=.24*(-1 if x<0 else 1)
    reach=pressure=weight=total=depth=0
    for j in range(max(0,i-8),min(len(events),i+10)):
        when,key,_,z,power=events[j]
        age=t-when
        if abs(age)>1.6:
            continue
        w=exp(-((age+.045)/.46)**2)
        total+=w*key
        depth+=w*(z-.59)
        weight+=w
        pressure=max(pressure,min(1,power/84)*exp(-(age/(.077 if age<0 else .14))**2))
        if j:
            jump=abs(key-events[j-1][1])
            reach=max(reach,min(1,jump/.52)*exp(-((age+.18)/.13)**2))
    # 长休止保持上次落点，末尾随余音缓缓抬手。
    hold=max(0,1-weight)
    center=(total+hold*x)/(weight+hold)
    z=.764+.38*depth/(weight+hold)
    return center,z,pressure,reach


def arm(pose,side,t,lean,roll):
    x,z,pressure,reach=pose
    # 躯干先移重心，腕部抵消部分肩部位移，避免每个音都甩整条胳膊。
    dx=x-side*5.5*UNIT+.64*radians(roll)
    z-=.70*radians(lean)
    lift=.024+.045*reach-.023*pressure+.005*sin(3*t+side)
    wrist=radians(-81+6*pressure-4*reach+2*sin(2.2*t+side))
    dy=2.48-(2.17+1.05*UNIT*abs(sin(wrist))+PALM*cos(wrist)+lift)
    reach=hypot(dx,z)+PALM*sin(wrist)
    bend=acos(min(1,hypot(reach,dy)/(2*LENGTH)))
    upper=bend-atan2(reach,dy)
    return tuple(round(degrees(v),3) for v in (upper,atan2(dx,z),-2*bend,wrist-upper+2*bend))


def pedal_keys():
    # CC64 的松、踩仅隔一 tick。保留换踏中心，给踝关节留出回弹时间。
    midi=props.mido.MidiFile(props.folder.parent/'music/local/cyrene.mid',charset='utf8')
    t=0
    changes=[]
    for event in midi:
        t+=event.time
        if event.type=='control_change' and event.control==64:
            changes.append((t,event.value>=64))
    keys=[(0,0)]
    for i,(t,down) in enumerate(changes):
        if down and i:
            continue
        if down:
            keys.append((t+.12,1))
        else:
            keys.append((t-.085,1))
            keys.append((t if i+1<len(changes) else t+.32,0))
            if i+1<len(changes):
                keys.append((changes[i+1][0]+.105,1))
    return [(round(t,6),v) for t,v in keys if t<32 or t>171]


def legs():
    keys=pedal_keys()
    for side in (-1,1):
        part='bootR' if side<0 else 'bootL'
        x=side*2*UNIT
        knee=limb(0,(x,0,0),[[t,-89+1.6*v,0,0] for t,v in keys] if side<0 else [[0,-87,0,0]],part,0,6)
        limb(knee,(0,-6*UNIT,0),[[0,88,0,0]],part,6,10)
        # 鞋跟固定，鞋尖与铜踏板反向绕各自的支点转动。
        props.bone(0,(x,-.68,.314 if side<0 else .25),[[t,-16+11*v,0,0] for t,v in keys] if side<0 else None)
        limb(len(props.bones)-1,(0,2*UNIT,2*UNIT),None,part,10,12)
        pedal=props.bone(0,(x,-.626,.93),[[t,5.6-9.6*v,0,0] for t,v in keys] if side<0 else None)
        props.box(-.06,-.034,-.33,.12,.034,.34,(98.3,22.3,99.7,23.7),pedal)


def build():
    props.start()
    props.atlas=skin('snowykami')
    notes=json.loads((props.folder.parents[2]/'engine/out/assets/ripples-of-past-reverie/score.json').read_text())['notes']
    # 关键帧网格额外插入原始音头，保留非整帧的起音以及回退一致性。
    times=sorted({round(i/24,6) for i in (*range(751),*range(172*24,187*24+1))} |
                 {n[0] for n in notes if n[0]<31.111 or n[0]>=172})
    hands=[[stroke(targets_for_hand,t) for t in times] for targets_for_hand in (targets(notes,0),targets(notes,1))]
    sway=[]
    for t,right,left in zip(times,*hands):
        lean=3+1.4*sin(1.77*t-.3)+.9*sin(2.61*t)
        roll=-5*(right[0]+left[0])+.9*sin(1.34*t)
        sway.append([t,round(lean,3),0,round(roll,3)])
    torso=limb(0,(0,0,0),sway,'body',center=12)
    head=[[t,round(9+2*sin(3.53*t)+1.3*sin(1.62*t),2),round(9*sin(.94*t)+6,2),
           round(2*sin(1.46*t),2)] for t in times[::3]]
    skull=limb(torso,(0,12*UNIT,0),head,'head',center=8)
    # 发梢离开背面，根部随头转，末梢稍晚摆动，避开袖口和琴凳。
    hair=props.bone(skull,(0,.115,-.293),[[t,round(-12+2*sin(3.53*t-.5),2),0,round(3*sin(t),2)]
                                           for t in times[::6]])
    for j in range(8):
        x=(j-4)*UNIT
        depth=-.035-.04*sin(j*1.6)
        length=.77+.075*cos(j*2.4)
        u=(24+j+.25)*2
        props.box(x,-length,depth,UNIT,length,.084,(u,24,u+.5,30),hair)
    # 两条紫色发带。
    for j in range(2):
        bow=props.bone(skull,(.337,.26,-.10),[[0,10+j*9,0,6+j*5]])
        props.box(0,-.46-j*.16,0,.045,.47+j*.16,.048,(100.2,22.2,101.7,23.7),bow)

    legs()
    for side,poses in zip((-1,1),hands):
        upper,lower,palm=[],[],[]
        for (t,lean,_,roll),pose in zip(sway,poses):
            a,b,c,d=arm(pose,side,t,lean,roll)
            upper.append([t,a,b,0])
            lower.append([t,c,0,0])
            palm.append([t,d,0,0])
        part='right' if side<0 else 'left'
        elbow=limb(torso,(side*5.5*UNIT,.78,0),upper,part,0,6,1.7)
        wrist=limb(elbow,(0,-LENGTH,0),lower,part,6,10)
        limb(wrist,(0,-LENGTH,0),palm,part,10,12)
    props.save('snowykami')


if __name__=='__main__':
    build()
