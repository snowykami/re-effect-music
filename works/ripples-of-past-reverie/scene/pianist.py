"""在原版纤细皮肤上分出肘、膝，按水庭 MIDI 预烘焙演奏动作。"""
from math import atan2, acos, sin, cos, degrees, hypot, radians, pi
from bisect import bisect_right
import json
import props
from skins import rects, skin

UNIT=.078
LENGTH=5.5*UNIT
PALM=1.8*UNIT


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
            elif part.startswith('boot') and start:
                bottom=-8.25-pad
            vertices=[(-a,top,b),(-a,bottom,b),(a,bottom,b),(a,top,b),
                      (a,top,-b),(a,bottom,-b),(-a,bottom,-b),(-a,top,-b)]
            # 每面从左上起绕外法线，侧面沿皮肤展开图依次衔接。
            ids=('0123','4567','7610','3254','7034','1652')[i]
            bone['faces'].append([[round(k*UNIT,6) for k in vertices[int(j)]]+[x/64,y/64]
                                  for j,(x,y) in zip(ids,[(u,v),(u,v+h),(u+w,v+h),(u+w,v)])])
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


def arm(events,side,t):
    i=bisect_right(events,(t,float('inf')))-1
    at,x,y,z,power=events[max(0,i)]
    age=t-at
    if i<0:
        x,y,z=.24*side,2.23,.57
    # 松键先抬腕，短倚音只留一小段抬幅，长跳预留横移时间。
    lift=.065*min(1,max(0,age)*8)
    if i+1<len(events):
        nxt,nx,ny,nz,_=events[i+1]
        span=min(nxt-at if i>=0 else 1,.12+.27*abs(nx-x))
        u=max(0,1-(nxt-t)/span)
        lift=lift*(1-u)+min(.068,span*.32)*sin(pi*u)
        f=u*u*(3-2*u)
        x,y,z=x+(nx-x)*f,y+(ny-y)*f,z+(nz-z)*f
    # 肩部朝向目标，肘关节在竖直平面内弯曲。键面留出掌底厚度。
    dx=x-side*5.5*UNIT
    wrist=radians(-76-9*lift/.13)
    dy=2.48-(y+1.05*UNIT*abs(sin(wrist))+PALM*cos(wrist)+lift-.012*power/90*max(0,1-age/.35))
    reach=hypot(dx,z)+PALM*sin(wrist)
    bend=acos(min(1,hypot(reach,dy)/(2*LENGTH)))
    upper=bend-atan2(reach,dy)
    return tuple(round(degrees(v),3) for v in (upper,atan2(dx,z),-2*bend,wrist-upper+2*bend))


def build():
    props.start()
    props.atlas=skin('snowykami')
    notes=json.loads((props.folder.parents[2]/'engine/out/assets/ripples-of-past-reverie/score.json').read_text())['notes']
    # 关键帧网格额外插入原始音头，保留非整帧的起音以及回退一致性。
    times=sorted({round(i/24,6) for i in (*range(751),*range(172*24,187*24+1))} |
                 {n[0] for n in notes if n[0]<31.111 or n[0]>=172})
    limb(0,(0,0,0),None,'body',center=12)
    head=[[t,round(12+3*sin(3.53*t)+1.3*sin(1.62*t),2),round(9*sin(.94*t)+6,2),
           round(2*sin(1.46*t),2)] for t in times[::3]]
    skull=limb(0,(0,12*UNIT,0),head,'head',center=8)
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
        props.box(0,-.46-j*.16,0,.045,.47+j*.16,.048,(104.2,22.2,105.7,23.7),bow)

    for side in (-1,1):
        part='bootR' if side<0 else 'bootL'
        knee=limb(0,(side*2*UNIT,0,0),[[0,-87,0,0]],part,0,6)
        limb(knee,(0,-6*UNIT,0),[[0,80,0,0]],part,6,12)
        upper,lower,palm=[],[],[]
        events=targets(notes,int(side>0))
        for t in times:
            a,b,c,d=arm(events,side,t)
            upper.append([t,a,b,0])
            lower.append([t,c,0,0])
            palm.append([t,d,0,0])
        part='right' if side<0 else 'left'
        elbow=limb(0,(side*5.5*UNIT,.78,0),upper,part,0,6,1.7)
        wrist=limb(elbow,(0,-LENGTH,0),lower,part,6,10)
        limb(wrist,(0,-LENGTH,0),palm,part,10,12)
    props.save('snowykami')


if __name__=='__main__':
    build()
