"""乐台后方的导播间。观察窗外直接使用演出中的四重奏。"""
from math import sin, acos, atan2, hypot, degrees
from PIL import Image, ImageDraw
import props
from pianist import UNIT, LENGTH, limb
from skins import skin, OUT
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'engine'))
from captions import book_face


def operator():
    props.start()
    im=skin('snowykami','99afce d8e2f5 ffffff 4692e0 397cd0 364468 f9fbff')
    props.atlas=im
    draw=ImageDraw.Draw(im)
    # 银发蓝眸与夹克工牌。
    for x in (48,32):
        draw.rectangle((x,8,x+7,15),fill=(0,0,0,0))
    for x in (48,32):
        draw.rectangle((x+2,10,x+4,12),fill='#316ed5')
        draw.line([(x+3,10),(x+3,11),(x+4,11)],fill='white')
    for y,row in enumerate(['bbppppbb','WbWnnWbW','WbnWWnbW','WbWnnWbW','WbWnnWbW','WbWWWWbW',
                            'WbWccWbW','WbWWWWbW','bbnnnnbb','nnknnknn','nnknnknn','nknknknk']):
        for x,c in enumerate(row):
            im.putpixel((20+x,20+y),dict(b=(57,108,191,255),p=(255,225,209,255),
                W=(249,251,255,255),n=(51,61,92,255),k=(34,39,59,255),c=(67,174,224,255))[c])
    im.save(OUT/'luna.png')
    times=[87+i/30 for i in range(112)]
    def move(t):
        u=max(0,min(1,(t-89.333)/1.111))
        return u*u*(3-2*u)
    torso=limb(0,(0,.65,0),[[t,3+4*move(t),0,0] for t in times],'body',center=12)
    head=limb(torso,(0,12*UNIT,0),[[87,3,14,0],[88.5,2,22,-3],[88.96,4,45,-3],
        [89.44,14,47,2],[89.86,15,43,2],[90.25,2,42,-4],[90.7,-2,32,-2]],'head',center=8)
    hair=(24.4,16.4,25.6,17.6)
    white=(22.4,16.4,23.6,17.6)
    blue=(100.4,20.4,101.6,21.6)
    for i in range(8):
        props.box((i-4)*UNIT,-.68+.06*sin(i*4),-.34,.081,.84,.115,hair,props.bones[head])
    for side in (-1,1):
        for i in range(3):
            props.box(side*(.31+.033*sin(i*3))-.045,-.19*i,-.18+.089*i,.105,.25,.24,hair,props.bones[head])
        leg='bootR' if side<0 else 'bootL'
        knee=limb(0,(side*.156,.65,0),[[0,-82,0,0]],leg,0,6)
        limb(knee,(0,-.468,0),[[0,82,0,0]],leg,6,12)
        upper,lower=[],[]
        for t in times:
            z=.445+.34*move(t) if side>0 else .57+.019*sin(t*14)
            y=.205 if side>0 else .232+.018*sin(t*28)
            tilt=degrees(atan2(z,y))
            bend=degrees(acos(hypot(y,z)/(2*LENGTH)))
            upper.append([t,bend-tilt-3-4*move(t),0,0])
            lower.append([t,-2*bend,0,0])
        arm='right' if side<0 else 'left'
        elbow=limb(torso,(side*5.5*UNIT,.78,0),upper,arm,0,6,1.7)
        limb(elbow,(0,-LENGTH,0),lower,arm,6,12)
    for i in range(5):
        props.box(-.02+i*.032,.64+.037*min(i,4-i),0,.045,.055,.04,white,props.bones[head])
    # 立体发卡。
    props.box(.28,.31,.26,.133,.147,.105,blue,props.bones[head])
    props.box(.31,.34,.37,.025,.09,.008,white,props.bones[head])
    props.box(.31,.34,.37,.075,.025,.009,white,props.bones[head])
    props.save('luna')


def station():
    props.start()
    props.atlas=Image.new('RGB',(1024,1024),'#0d1931')
    draw=ImageDraw.Draw(props.atlas)
    colors=['#121931','#233450','#425777','#6685a1','#6ef6ea','#efb770','#df88b2','#e9f3fc','#3652a3']
    for i,c in enumerate(colors):
        draw.rectangle((i*16,992,i*16+15,1007),c)
    def box(x,y,z,w,h,d,c):
        props.box(x-w/2,y,z-d/2,w,h,d,(2*c+.4,124.4,2*c+1.6,125.5))
    def label(x,y,txt,size=27,c=4):
        draw.text((x,y),txt,font=book_face(False,size),fill=colors[c],anchor='lt')
    def screen(x,y,z,w,h,u,v,r,b):
        box(x,y,z,w+.06,h+.06,.08,0)
        props.quad(props.root,[(x-w/2,y+h+.03,z+.042),(x-w/2,y+.03,z+.042),
            (x+w/2,y+.03,z+.042),(x+w/2,y+h+.03,z+.042)],(u/8,v/8,r/8,b/8))
    label(22,20,'天气  /  晴朗',36,7)
    label(22,84,'夜空     →     晨曦',31,5)
    for i in range(52):
        draw.line((18+i*7,233,18+i*7,217-39*(1+sin(i*.097-2))),fill=colors[4 if i<30 else 5],width=4)
    label(427,20,'粒子编排',35,7)
    for i,line in enumerate(['onBeat {','   stars.emit()','   sky.dawn()','}']):
        draw.text((428,70+i*39),line,font=book_face(True,29),fill=colors[4 if i%2 else 6])
    label(21,286,'演出时间轴   /   四重奏         01:27  →  01:31',30,7)
    for i in range(3):
        for j in range(16):
            x=21+j*47
            draw.rectangle((x,344+i*30,x+39,360+i*30),colors[4+(j//4+i)%3])
    label(24,492,'LUNA   /   DevOps',56,4)
    label(24,572,'舞台控制   ·   REM',28,7)
    box(0,-.16,1.8,9,.16,6.4,0)
    box(0,0,4.88,9,4.6,.14,1)
    box(0,4.35,1.8,9,.14,6.4,0)
    for side in (-1,1):
        box(side*4.1,0,1.8,.25,4.4,6.4,0)
        box(side*3.11,0,0,2.04,4.4,.18,1)
        box(side*2.1,0,.10,.04,3.4,.035,4)
    box(0,0,0,4.2,1.16,.14,1)
    box(0,3.22,0,4.2,1.19,.14,1)
    for y in (1.16,3.2):
        box(0,y,.085,4.24,.035,.04,3)
    for i in range(7):
        x=-3.6+i*1.19
        box(x,0,4.68,1.14,3.7,.32,0)
        for j in range(11):
            y=.24+j*.29
            box(x,y,4.48,1,.244,.14,1)
            box(x-.19,y+.047,4.4,.52,.14,.032,0)
            for k in range(3):
                box(x+.22+k*.073,y+.101,4.39,.04,.042,.045,4 if (i+j+k)%4 else 5)
        box(x,3.52,4.4,.83,.03,.06,4)
    # 桌面和观察窗下的三块监看屏。
    box(0,.94,.71,6.2,.11,1.21,1)
    box(0,1.05,.71,6.23,.04,1.21,2)
    box(0,.96,1.32,6.19,.022,.014,4)
    screen(-1.57,1.665,.39,.99,.44,0,0,396,258)
    screen(-.5,1.665,.39,1.02,.44,405,0,781,258)
    screen(-1.02,1.115,.39,2.08,.48,0,266,800,453)
    screen(-1.37,2.89,.14,1.33,.36,0,474,531,634)
    label(24,692,'实时负载    /    粒子',35,4)
    for i in range(36):
        draw.rectangle((22+18*i,846-34*sin(i*.8),35+18*i,948),colors[4+i%3])
    screen(1.24,1.11,.39,1.91,.62,0,663,690,966)
    box(-1.37,3.29,.14,1.35,.08,.08,2)
    # 控制台的电平指示和旋钮。
    for i in range(3):
        for j in range(7):
            box(-2.36+i*.12,1.09,.72+.058*j,.081,.019,.034,4 if j<4 else 5 if j<6 else 6)
        box(-2.36+i*.12,1.09,1.19,.082,.061,.082,0)
    for i in range(15):
        for j in range(4):
            box(.83+i*.071,1.09,.884+j*.073,.062,.025,.061,3 if j else 0)
    for i in range(9):
        box(-1.85+i*.21,1.09,.97,.033,.013,.53,0)
        box(-1.85+i*.21,1.103,.96+.19*sin(i*3.6),.123,.057,.079,4+i%3)
    box(.32,1.09,.97,.068,.02,.61,0)
    for i in range(8):
        box(.201,1.09,.73+.067*i,.071,.02,.012,5)
    # 转椅。
    box(.75,0,1.7,.61,.08,.62,1)
    box(.75,.07,1.7,.12,.43,.12,3)
    box(.75,.45,1.74,.93,.13,.8,1)
    box(.75,.57,2.12,.92,.88,.12,0)
    box(.75,1.32,2.19,.85,.036,.012,4)
    props.save('booth')


if __name__=='__main__':
    operator()
    station()
