"""乐台后方的导播间。观察窗外直接使用演出中的四重奏。"""
from math import sin, cos, tau, pi, acos, atan2, hypot, degrees
from PIL import Image, ImageDraw, ImageOps
import props
from pianist import UNIT, LENGTH, limb
from skins import skin, OUT
from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'engine'))
from captions import ui_face, JA, open_fonts
from PIL import ImageFont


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
            lean=(3+4*move(t))*pi/180
            if side>0:
                # 指向拨盘外圈握柄。先把腕点逆变换到肩坐标，再解肘关节。
                a=(move(t)-.5)*tau*6.2/24
                dx=.321-(.065+.272*cos(a))
                dy=.65+.78*cos(lean)-1.267
                dz=11.2-.78*sin(lean)-(10.47+.272*sin(a))
                y=dy*cos(lean)-dz*sin(lean)
                z=dz*cos(lean)+dy*sin(lean)
            else:
                dx=0
                y=.232+.018*sin(t*28)
                z=.57+.019*sin(t*14)
            tilt=degrees(atan2(hypot(z,dx),y))
            bend=degrees(acos(min(1,hypot(y,z,dx)/(2*LENGTH))))
            upper.append([t,bend-tilt-(0 if side>0 else degrees(lean)),degrees(atan2(dx,z)),0])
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


def panel_origin(index):
    return (812,4+index*140) if index<7 else (552,474+(index-7)*140)


JAPANESE = {
    '天气  /  晴朗':'天気  /  晴れ','夜空  →  晨曦':'夜空  →  夜明け','粒子生成日志':'粒子生成ログ',
    '音符拖尾':'軌跡','鼓点光环':'光輪','烟花':'花火','演出时间轴  /  四重奏':'進行表  /  四重奏',
    '舞台控制  ·  REM':'舞台制御  ·  REM','粒子负载':'粒子負荷','樱湾':'桜の入り江',
    '星夜':'星空','回放':'再生','声场':'音場','区块':'チャンク','时钟':'クロック',
    '音符卷帘':'ピアノロール','烟花时序':'花火の進行','晨曦时盘':'夜明け調整',
}


def panel_text(image, colors, row):
    draw=ImageDraw.Draw(image)

    def label(x,y,width,height,zh,en,size,ink):
        # 同一栏按实际字形边界对齐，留出右侧状态灯与下方波形的空间。
        text=zh if row==0 or zh==en else en if row==1 else JAPANESE[zh]
        for pt in range(size,round(size*.72)-1,-1):
            mono=all(ord(c)<128 or c in '·→' for c in text)
            font=ImageFont.truetype(str(JA),pt) if row==2 and not mono else ui_face(pt,mono=mono)
            left,top,right,bottom=draw.textbbox((0,0),text,font=font)
            if right-left<=width and bottom-top<=height:
                draw.text((x-left,y-top+(height-bottom+top)//2),text,font=font,fill=ink)
                return
        raise ValueError(f'导播间文字超出显示区：{text}')

    label(20,12,356,39,'天气  /  晴朗','Weather  /  Clear',31,colors[3])
    label(20,57,356,59,'夜空  →  晨曦','Night → Dawn',49,'#ffdf91')
    label(425,12,336,39,'粒子生成日志','Particle log',32,'#95b1c8')
    draw.line((425,59,761,59),colors[1],5)
    # 每类保留最近一次发射，时间戳由演出时钟单独选帧。
    for i,(zh,en,count) in enumerate([('音符拖尾','Trail','+16'),('鼓点光环','Ring','+32'),('烟花','Burst','+245')]):
        y=70+i*58
        label(554,y,116,46,zh,en,32,colors[7])
        font=ui_face(31,mono=True)
        draw.text((761,y+23),count,font=font,fill=colors[4],anchor='rm')
    label(21,277,482,47,'演出时间轴  /  四重奏','Timeline  /  Quartet',32,colors[7])
    label(526,277,255,47,'01:26 → 01:31','01:26 → 01:31',32,colors[7])
    label(24,482,483,72,'LUNA / DevOps','LUNA / DevOps',55,colors[4])
    label(24,562,483,50,'舞台控制  ·  REM','Stage Control  ·  REM',31,colors[7])
    label(20,680,220,56,'粒子负载','Load',36,colors[4])
    panels=[('樱湾','Cherry Bay'),('星夜','Starry Night'),('回放','Replay'),
            ('声场','Sound field'),('区块','Chunks'),('时钟','Clock'),('音符卷帘','Piano roll'),
            ('烟花时序','Fireworks'),('晨曦时盘','Dawn dial')]
    for i,(zh,en) in enumerate(panels):
        x,y=panel_origin(i)
        label(x+9,y+3,144,23,zh,en,21,colors[7])


def dim_monitors(image, bounds):
    image.paste(image.crop(bounds).point(lambda value: round(value*.8)), bounds)


def station():
    props.start()
    props.atlas=Image.new('RGB',(1024,1024),'#0d1931')
    draw=ImageDraw.Draw(props.atlas)
    colors=['#121931','#233450','#425777','#6685a1','#6ef6ea','#efb770','#df88b2','#e9f3fc','#3652a3']
    for i,c in enumerate(colors):
        draw.rectangle((i*16,992,i*16+15,1007),c)
    def box(x,y,z,w,h,d,c):
        props.box(x-w/2,y,z-d/2,w,h,d,(2*c+.4,124.4,2*c+1.6,125.5))
    def screen(x,y,z,w,h,u,v,r,b):
        box(x,y,z,w+.06,h+.06,.08,0)
        props.quad(props.root,[(x-w/2,y+h+.03,z+.042),(x-w/2,y+.03,z+.042),
            (x+w/2,y+.03,z+.042),(x+w/2,y+h+.03,z+.042)],(u/8,v/8,r/8,b/8))
    for i in range(3):
        for j in range(16):
            x=21+j*47
            draw.rectangle((x,344+i*30,x+39,360+i*30),colors[4+(j//4+i)%3])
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
    screen(.68,1.16,.39,1.15,.62,0,663,532,966)
    box(-1.37,3.31,.137,1.35,.066,.058,2)
    # 复用相册小样做预监画面，动态曲线另由 meters 叠加。
    panels=[]
    for i in range(9):
        u,v=panel_origin(i)
        panels.append((u,v,u+208,v+128))
        draw.rectangle(panels[-1],'#08142c',outline=colors[3],width=2)
        if i<3:
            with Image.open(props.photos_dir/(['river','moon','piano'][i]+'.jpg')) as image:
                props.atlas.paste(ImageOps.fit(image,(200,95)),(816,v+29))
            for x in (820,1000):
                draw.line((x,v+44,x,v+35,x+(10 if x==820 else -10),v+35),colors[7],2)
        draw.rectangle((u+161,v+10,u+197,v+17),colors[4 if i==5 else 4+i%3])
    # 两侧监看墙、中间留出观察窗，顶排为下一场预监。
    for side in (-1,1):
        for row,index in enumerate((3,4,5) if side<0 else (6,7,8)):
            screen(side*2.86,1.53+row*.78,.19,1.33,.69,*panels[index])
        # 侧墙散热栅与分段光带。
        for j in range(6):
            z=.52+j*.67
            box(side*3.94,0,z,.09,4.34,.13,2)
            box(side*3.88,1.16,z,.04,1.86,.035,4 if j%3==0 else 3)
            for k in range(5):
                box(side*3.89,3.12+k*.09,z,.04,.04,.42,1)
        box(side*2.86,1.08,.24,1.42,.036,.07,4)
    for j in range(3):
        screen(-.13+j*.87,3.25,.15,.79,.43,*panels[j])
    # 反打镜头里的服务器监看屏，显示面朝向 -Z。
    for j in range(2):
        x=1.16+1.73*j
        for row in range(2):
            y=1.61+row*1.04
            box(x,y,4.22,1.71,1.02,.1,0)
            props.quad(props.root,[(x+.81,y+.97,4.16),(x+.81,y+.05,4.16),
                (x-.81,y+.05,4.16),(x-.81,y+.97,4.16)],tuple(k/8 for k in panels[(3,6,7,8)[j+row*2]]))
        box(x,1.56,4.17,1.67,.022,.06,4)
    # 命令方块的导轨和红石信号槽。
    for x,z in [(-2.54,.72),(2.68,3.91)]:
        if z>3:
            for dx in (-.61,.61):
                box(x+dx,.91,4.09,.07,.18,.58,2)
        box(x,1.09,z,1.31,.09,.51,2)
        box(x,1.18,z,1.29,.028,.49,0)
        box(x,1.12,z,1.23,.025,.53,6)
    # 控制台的电平指示和旋钮。
    for i in range(3):
        for j in range(7):
            box(-2.46+i*.12,1.09,1.01+.022*j,.081,.019,.016,4 if j<4 else 5 if j<6 else 6)
        box(-2.46+i*.12,1.09,1.19,.082,.061,.082,0)
    for i in range(15):
        for j in range(4):
            box(.83+i*.071,1.09,.884+j*.073,.062,.025,.061,3 if j else 0)
    for i in range(7):
        box(-1.85+i*.21,1.09,.97,.033,.013,.53,0)
        box(-1.85+i*.21,1.103,.96+.19*sin(i*3.6),.123,.057,.079,4+i%3)
    # 转椅。
    box(.75,0,1.7,.61,.08,.62,1)
    box(.75,.07,1.7,.12,.43,.12,3)
    box(.75,.45,1.74,.93,.13,.8,1)
    box(.75,.57,2.12,.92,.88,.12,0)
    box(.75,1.32,2.19,.85,.036,.012,4)
    # 复用同一套几何。每行一张完整贴图，第 0 帧中文，第 1 帧英文，第 2 帧日文。
    open_fonts(True)
    base=props.atlas
    props.atlas=Image.new('RGB',(1024,3072))
    for row in range(3):
        image=base.copy()
        panel_text(image,colors,row)
        for bounds in panels[3:]:
            dim_monitors(image,bounds)
        props.atlas.paste(image,(0,row*1024))
    props.root['sheet']=dict(columns=1,rows=3,fps=1)
    for face in props.root['faces']:
        for vertex in face:
            vertex[4]/=3
    props.save('booth')


def log_time():
    # 80.0–90.9 秒，按十分之一秒索引。留出边距，避免相邻时间戳串色。
    props.start()
    props.root['sheet']=dict(columns=10,rows=11,fps=1)
    props.atlas=Image.new('RGB',(1280,528),'#0d1931')
    draw=ImageDraw.Draw(props.atlas)
    font=ui_face(30,mono=True)
    for i in range(110):
        draw.text((i%10*128+6,i//10*48+24),f'1:{20+i//10}.{i%10}',font=font,fill='#92b5cd',anchor='lm')
    w,h=124*1.02/376,46*.44/258
    props.quad(props.root,[(0,0,0),(0,-h,0),(w,-h,0),(w,0,0)],(0,0,12.4,46*128/528))
    props.save('log_time')


def strip(name,columns,rows,height,paint):
    # 一次提交一整行，区块格和时钟不需要逐像素创建模型。
    props.start()
    props.root['sheet']=dict(columns=columns,rows=rows,fps=1)
    props.atlas=Image.new('RGB',(192*columns,height*rows),'#08142c')
    for index in range(columns*rows):
        tile=Image.new('RGB',(192,height),'#08142c')
        paint(ImageDraw.Draw(tile),index)
        dim_monitors(tile,(0,0,192,height))
        props.atlas.paste(tile,(index%columns*192,index//columns*height))
    h=height/384
    props.quad(props.root,[(-.615,h,0),(-.615,-h,0),(.615,-h,0),(.615,h,0)],
               (0,0,128/columns,128/rows))
    props.save(name)


def clock_values():
    # 只烘焙一次数值，四行共用。读数占整行纹理横向的 102..150 区间。
    props.start()
    props.root['sheet']=dict(columns=32,rows=32,fps=1)
    props.atlas=Image.new('RGB',(48*32,24*32),'#08142c')
    d=ImageDraw.Draw(props.atlas)
    for index in range(1002):
        text={1000:'--',1001:'999+'}.get(index,str(index))
        d.text((index%32*48+46,index//32*24+11),text,anchor='rm',
               font=ui_face(19,True),fill='#efefff')
    dim_monitors(props.atlas,(0,0,*props.atlas.size))
    left,right=(x*1.23/192 for x in (6,54))
    props.quad(props.root,[(left,.0625,0),(left,-.0625,0),(right,-.0625,0),(right,.0625,0)],
               (0,0,4,4))
    props.save('clock_value')


def tick_line(d,index):
    channel,slot=divmod(index//8,33)
    color=('#6ef6ea','#efb770','#e099d5','#a6dcff')[channel]
    rate=20 if slot==32 else 0 if slot==31 else slot
    phase=index%8/8
    d.text((2,11),'SCRA'[channel],font=ui_face(20,True),fill=color,anchor='lm')
    d.text((190,11),('TPS','TPS','FPS','kHz')[channel],font=ui_face(18,True),fill=color,anchor='rm')
    end=77 if slot==32 else 94
    if slot==32:
        d.text((81,11),'REF',font=ui_face(13,True),fill='#abbfdd',anchor='lm')
    for x in range(18,end,12):
        d.line((x,1,x,22),'#233450')
    d.line((18,12,end,12),'#233450')
    if not rate:
        return
    if channel==2:
        # 每个竖条代表一帧，密度按帧率分档。
        for i in range(rate+1):
            x=18+round((i+phase)*(end-18)/rate)
            if x<end:
                d.line((x,4,x,19),color,2)
    else:
        def level(x):
            if channel==3:
                return 12+7*sin(tau*((x-18)*rate/164-phase))
            return 18-13*(((x-18)*rate/320+phase)%1<.42)
        d.line([(x,level(x)) for x in range(18,end)],color,2)


def chunk_line(d,index):
    for i in range(7):
        loaded=index&(1<<i)
        x=i*27+2
        d.rectangle((x,1,x+23,16),'#348a93' if loaded else '#402f53',
                    outline='#ffe4a3' if i==3 and index>=128 else None,width=2)


def meters():
    # 只烘焙镜头内的 4.223 秒，反打复用同一时刻的演出数据。
    props.start()
    props.root['sheet']=dict(columns=10,rows=8,fps=18)
    props.atlas=Image.new('RGB',(384*10,240*8),'#08142c')
    score=props.folder.parents[2]/'engine/out/assets/ripples-of-past-reverie/score.json'
    notes=[n for n in json.loads(score.read_text())['notes'] if n[0]<92.5 and n[0]+n[4]>85.8]
    low=min(n[1] for n in notes)
    span=max(1,max(n[1] for n in notes)-low)
    ink=['#6ef6ea','#efb770','#df88b2']
    for frame in range(80):
        tile=Image.new('RGB',(384,240),'#08142c')
        d=ImageDraw.Draw(tile)
        t=86.444+frame/18
        beat=(t-80)*1.125
        phase=beat*tau
        pulse=(.5+.5*cos(phase))**4
        for x in range(0,384,16):
            d.line((x,0,x,191),'#233450')
        for y in range(0,192,14):
            d.line((0,y,383,y),'#233450')
        # 声场保留节拍示意。右下卷帘与谱面共用起音、时值和左右手。
        for j,color in enumerate(ink):
            d.line([(k,46+(22+15*pulse)*sin(pi*k/191)*sin(k*.108+j-phase))
                    for k in range(192)],color,3)
        for onset,pitch,velocity,hand,duration in notes:
            left=max(193,round(238+(onset-t)*92))
            right=min(382,round(238+(onset+max(.065,duration)-t)*92))
            if left<=right:
                y=84-round((pitch-low)*76/span)
                d.rectangle((left,y,right,y+5),ink[0 if hand else 2])
        d.line((238,0,238,95),'#ffe4a3',2)
        # 六次烟花依次起爆，竖线左边是已经过的时段。
        for j in range(6):
            start=79.88+j*1.777778
            x=8+round((start-79.88)*15)
            y=103+14*j
            d.rectangle((x,y,x+36,y+7),'#375075')
            if t>=start:
                d.rectangle((x,y,x+min(36,round((t-start)*15)),y+7),ink[j%3])
        x=8+round((t-79.88)*15)
        d.line((x,98,x,190),'#fff1cb',2)
        # 拨盘开始前倒计时，动作期间切换为晨曦时盘百分比。
        u=max(0,min(1,(t-89.333)/1.111))
        push=u*u*(3-2*u)
        d.arc((202,113,263,174),135,405,'#36507a',6)
        progress=push if t>=89.333 else (t-86.444)/(89.333-86.444)
        d.arc((202,113,263,174),135,135+270*progress,ink[1] if t>=89.333 else ink[0],6)
        d.line((217,149,248,149),ink[1],2)
        d.arc((222,138,243,160),180,360,ink[1],3)
        value=f'{push:.0%}' if t>=89.333 else f'-{89.333-t:.1f}s'
        d.text((323,145),value,font=ui_face(28,True),fill='#ffe4a3',anchor='mm')
        for j in range(48):
            h=5+26*(.5+.5*sin(j*.095-2+.38*sin(phase/2)))+7*pulse
            d.rectangle((j*4,237-h,j*4+2,237),ink[1 if j>=28 else 0])
        for j in range(32):
            h=6+(.5+.5*sin(j*.84-phase))*(19+12*pulse)+5*pulse
            d.rectangle((192+j*6,237-h,196+j*6,237),ink[j%3])
        dim_monitors(tile,(0,0,384,192))
        props.atlas.paste(tile,(frame%10*384,frame//10*240))

    def plot(x,y,z,w,h,index,reverse=False):
        # 中心点和底边均按原屏幕的局部贴图换算，反打时横向翻转。
        u,v=index%2*192,index//2*96
        if reverse:
            w=-w
        # props.quad 使用 128 单位的 UV，采样首帧，播放时由引擎偏移。
        sx,sy=128/props.atlas.width,128/props.atlas.height
        uv=(u*sx,v*sy,(u+192)*sx,(v+(96 if index<4 else 48))*sy)
        props.quad(props.root,[(x-w/2,y+h,z),(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y+h,z)],uv)

    plot(-2.86,1.59,.236,1.23,.51,0)
    for row in range(3):
        plot(2.86,1.59+row*.78,.236,1.23,.51,row+1)
    for j in range(2):
        for row in range(2):
            plot(1.16+1.73*j,1.70+row*1.04,4.156,1.50,.68,j+row*2,True)
    plot(-1.57,1.71,.436,.93,.205,4)
    plot(.68,1.22,.436,1.07,.39,5)
    props.save('meters')


def dial():
    """从摄影机一侧读盘。24 小时环从深夜顺时针转到日出。"""
    props.start()
    props.atlas=props.atlas.resize((512,512),Image.Resampling.NEAREST)
    d=ImageDraw.Draw(props.atlas)
    def polar(a,r):
        return (240+r*sin(a),240-r*cos(a))
    def disc(r,c):
        d.ellipse((240-r,240-r,240+r,240+r),fill=c)
    for r,c in [(240,'#bc7636'),(231,'#ffe2a1'),(226,'#182d46'),(183,'#dcad64'),
                (180,'#0e2039')]:
        disc(r,c)
    for i,c in enumerate(['#294c75','#b87549','#457f90','#614066']):
        d.pieslice((65,65,415,415),i*90-123,i*90-33,fill=c)
    disc(134,'#10283b')
    for i in range(96):
        a=(i/4-2.2)*tau/24
        d.line([polar(a,187 if i%4==0 else 209),polar(a,221)],
               '#ffe8a9' if i%4==0 else '#84bfc5',5 if i%4==0 else 2)
        if i%12==0:
            d.text(polar(a,155),f'{i//4:02}',font=ui_face(24,True),anchor='mm',fill='#fff1c4')
    for i in range(16):
        a=i*pi/8
        d.polygon([polar(a,117 if i%2==0 else 79),polar(a+.22,42),polar(a,30),
                   polar(a-.22,42)],fill='#b98c51' if i%2==0 else '#437989')
    for x in (144,336):
        d.ellipse((x-19,221,x+19,259),fill='#fff2bb')
        if x<240:
            d.ellipse((x-10,215,x+26,251),fill='#10283b')
        else:
            for i in range(8):
                a=i*pi/4
                d.line([(x+r*cos(a),240+r*sin(a)) for r in (23,31)],'#ffd66a',4)
    def rim(i,y,r):
        a=i*tau/64
        return (r*cos(a),y,r*sin(a))
    for i in range(64):
        for bottom,top,r0,r1,c in [(0,.053,.356,.356,6),(.053,.074,.356,.345,2)]:
            props.quad(props.root,[rim(i,bottom,r0),rim(i,top,r1),rim(i+1,top,r1),rim(i+1,bottom,r0)],c)
        face=[]
        for k in (i+1,i,None,None):
            x,y,z=rim(k or 0,.074,.345 if k is not None else 0)
            face.append([x,y,z,(240+238*z/.345)/512,(240-238*x/.345)/512])
        props.root['faces'].append(face)
    needle=props.bone(0,keys=[[0,0,46.5,0],[1,0,-46.5,0]])
    # 让握柄对面的配重露在手外，俯拍也能看清转角。
    props.box(-.226,.079,-.012,.507,.017,.024,2,needle)
    props.box(-.233,.096,-.033,.064,.018,.066,10,needle)
    props.box(-.227,.114,-.024,.048,.011,.048,5,needle)
    props.box(.234,.096,-.039,.078,.068,.078,15,needle)
    props.box(.229,.164,-.044,.088,.014,.088,10,needle)
    props.box(-.055,.097,-.055,.11,.026,.11,2)
    props.box(-.036,.123,-.036,.072,.032,.072,1)
    props.save('dawn_dial')


if __name__=='__main__':
    dial()
    operator()
    station()
    log_time()
    meters()
    strip("tps",16,66,24,tick_line)
    clock_values()
    strip("chunks",16,16,19,chunk_line)
