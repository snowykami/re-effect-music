"""生成道具展示台素材。尺寸使用方块，动画时间使用改编谱拍位。"""
from pathlib import Path
from math import sin,cos,pi
import json
import mido
from PIL import Image,ImageDraw,ImageFont

folder=Path(__file__).resolve().parents[1]/'models'
folder.mkdir(exist_ok=True)
beat=0.888889
palette=['#431d32','#913c54','#f3c672','#fff0cb','#583a42','#53b9bc','#19324b','#e67d99',
         '#65855f','#c98955','#fbe5ac','#8e5977','#bbd9d2','#32243d','#f5fcfc','#b88145']

def start():
    global atlas,draw,bones,root
    atlas=Image.new('RGB',(128,128),palette[3])
    draw=ImageDraw.Draw(atlas)
    for i,col in enumerate(palette):
        draw.rectangle((i*8,120,i*8+7,127),fill=col)
    bones=[]
    root=bone()

def bone(parent=-1,offset=(0,0,0),keys=None):
    part=dict(parent=parent,offset=offset,faces=[])
    if keys:
        part['keys']=keys
    bones.append(part)
    return part

def save(name):
    atlas.save(folder/(name+'.png'))
    (folder/(name+'.json')).write_text(json.dumps(dict(bones=bones),separators=(',',':'))+'\n')

def quad(part,points,c):
    u,v,r,s=(8*c+3,123,8*c+5,125) if isinstance(c,int) else c
    part['faces'].append([[round(k,6) for k in xyz]+[a/128,b/128]
                          for xyz,(a,b) in zip(points,[(u,v),(u,s),(r,s),(r,v)])])

def box(x,y,z,w,h,d,c,part=None):
    part=part or root
    a,b,e=x+w,y+h,z+d
    verts=[(x,y,z),(a,y,z),(a,b,z),(x,b,z),(x,y,e),(a,y,e),(a,b,e),(x,b,e)]
    for face in ('3210','7456','3762','0154','3047','2651'):
        quad(part,[verts[int(i)] for i in face],c)

# 实机截图提前裁去字幕并缩小，游戏只加载烘焙好的道具贴图。
photos_dir=Path(__file__).with_name('photos')

def prints():
    global atlas
    # 上半张为固定底页，下半张为翻动纸页的正反面。
    base=atlas.resize((512,512),Image.Resampling.NEAREST)
    atlas=Image.new('RGB',(512,1024))
    atlas.paste(base)
    atlas.paste(base,(0,512))
    paper=ImageDraw.Draw(atlas)
    for name,x,y in [('moon',40,48),('river',40,228),('harp',296,48),('portrait',296,228),
                     ('butterfly',40,560),('reflection',40,740),('piano',296,560),('water',296,740)]:
        paper.rectangle((x,y,x+183,y+147),fill='#fffaf0',outline='#deb880',width=2)
        with Image.open(photos_dir/(name+'.jpg')) as shot:
            atlas.paste(shot,(x+8,y+8))
        for a,b,d in [(x,y,1),(x+183,y+147,-1)]:
            paper.polygon([(a,b),(a+22*d,b),(a,b+22*d)],fill='#eab874')

    for part in bones:
        for face in part['faces']:
            for vertex in face:
                vertex[4]=(vertex[4]+(part is not root))*.5

def signatures():
    global atlas
    font=folder.parents[2]/'engine/out/fonts/EBGaramond-Italic.ttf'
    start()
    atlas=Image.new('RGB',(384,256),'#fff8e6')
    with Image.open(photos_dir/'chairs.jpg') as shot:
        atlas.paste(shot,(16,14))
    paper=ImageDraw.Draw(atlas)
    paper.text((192,225),'Snowykami',font=ImageFont.truetype(font,43),fill='#73384b',anchor='mm')
    quad(root,[(-.3,0,-.2),(-.3,0,.2),(.3,0,.2),(.3,0,-.2)],(0,0,128,128))
    save('snapshot')

    start()
    atlas=Image.new('RGB',(384,48),'#40212a')
    brass=ImageDraw.Draw(atlas)
    brass.rounded_rectangle((2,2,381,45),radius=10,fill='#18343a',outline='#dfab59',width=3)
    for x in (35,349):
        brass.polygon([(x,9),(x+4,20),(x+19,24),(x+4,28),(x,39),
                       (x-4,28),(x-19,24),(x-4,20)],fill='#ffda8b')
    brass.text((192,23),'Snowykami',font=ImageFont.truetype(font,44),fill='#ffe1a1',anchor='mm')
    quad(root,[(-.44,.055,0),(-.44,-.055,0),(.44,-.055,0),(.44,.055,0)],(0,0,128,128))
    save('maker')

def album(photos, swing=False):
    start()
    box(-1.05,0,-.74,2.1,.07,1.48,0)
    if swing:
        save('binding')
        root['faces'].clear()
    box(-.055,.06,-.75,.11,.105,1.5,1)
    for x in (-1.03,.015):
        box(x,.068,-.72,1.015,.022,1.44,2)
        box(x+.01,.088,-.71,.995,.072,1.42,10)
    for x in (0,64):
        draw.rectangle((x+4,5,x+59,105),outline=palette[9])
        draw.rectangle((x+6,7,x+57,103),outline=palette[2])
        if not photos:
            for row in range(9):
                for col in range(7):
                    a=x+10+col*6
                    b=13+row*10
                    n=(row*7+col*3+x)%11
                    draw.line((a,b,a,b+5,a+3,b+n%6),fill=palette[4])
                    draw.line((a,b+n%4,a+3,b+1),fill=palette[1])
            draw.polygon([(x+32,2),(x+36,6),(x+32,10),(x+28,6)],fill=palette[1])
        l=-1 if x==0 else 0
        quad(root,[(l,.168,-.7),(l,.168,.7),(l+1,.168,.7),(l+1,.168,-.7)],(x,0,x+64,110))
    if swing:
        save('leaves')
        return
    # 书页分成十六段，角度沿书脊向外累积，页尖滞后。
    for i in range(16):
        keys=[[t*beat,0,0,z] for t,z in [(0,0),(.25,0),(.5,65 if not i else -3),
              (1.25,120 if not i else -4),(2.25,180 if not i else 0)]]
        part=bone(i,(1/16,0,0) if i else (0,.184,0),keys)
        # 单面翻过 180° 后法线会朝下。用反向绕序和独立 UV 画背面，
        # 保留薄纸厚度，翻完后与静态页保持一致的光照与阅读方向。
        w=1/16
        quad(part,[(0,.004,-.7),(0,.004,.7),(w,.004,.7),(w,.004,-.7)],
             (64+4*i,0,68+4*i,110))
        quad(part,[(w,-.004,-.7),(w,-.004,.7),(0,-.004,.7),(0,-.004,-.7)],
             (60-4*i,0,64-4*i,110))
    if photos:
        prints()
    save('album' if photos else 'book')

def chair():
    start()
    for x in (-.4,.35):
        for z in (-.37,.32):
            box(x,.073,z,.05,.764,.05,6)
            box(x-.005,0,z-.005,.06,.075,.06,2)
        box(x,.925,-.37,.05,.77,.05,6)
        box(x-.005,1.69,-.375,.06,.05,.06,2)
    box(-.46,.83,-.41,.92,.08,.82,9)
    box(-.455,.907,-.405,.91,.023,.81,2)
    box(-.43,1.28,-.39,.86,.35,.08,2)
    box(-.425,1.31,-.312,.85,.027,.015,15)
    save('chair')

def record():
    start()
    draw.rectangle((0,0,95,95),fill=palette[5])
    draw.polygon([(0,0),(95,0),(95,95)],fill=palette[7])
    for r,c in [(42,6),(38,13),(34,6),(32,13),(29,6),(24,13),(17,7),(8,3),(4,4)]:
        draw.ellipse((48-r,48-r,48+r,48+r),fill=palette[c])
    # OBJ 使用左下原点 UV。
    root['obj']='record.obj'
    (folder/'record.obj').write_text('''v -0.32 0 0
v 0.32 0 0
v 0.32 0.64 0
v -0.32 0.64 0
vt 0 0.25
vt 0.75 0.25
vt 0.75 1
vt 0 1
f 1/1 2/2 3/3 4/4
''')
    # 唱片在封套前独立转动，标签和沟槽高光跟随盘面。
    disc=bone(0,(0,.32,.006),[[i/4,0,0,-90*i] for i in range(5)])
    for i in range(48):
        pts=[]
        for j,r in [(i,0),(i,42),(i+1,42),(i+1,0)]:
            a=j*pi/24
            dx,dy=r*cos(a),r*sin(a)
            pts.append([dx/150,dy/150,0,(48+dx)/128,(48-dy)/128])
        disc['faces'].append(pts)
    for r in (23,27,36):
        draw.arc((48-r,48-r,48+r,48+r),205,249,fill='#85b5c8',width=1)
    draw.ellipse((55,45,59,49),fill=palette[3])
    save('record')

def bouquet():
    start()
    for i in range(9):
        a=i*pi*.75
        x=.19*cos(a); z=.17*sin(a); h=.55+.13*cos(i*2)
        branch=bone(0,(0,0,0),[[0,z*90,0,-x*90]])
        box(-.012,0,-.012,.024,h,.024,8,branch)
        for j in range(5):
            box(.085*cos(j*2*pi/5)-.033,h,.085*sin(j*2*pi/5)-.033,.066,.07,.066,[2,3,2][i%3],branch)
        box(-.056,h+.04,-.056,.112,.07,.112,9,branch)
    for i,r in enumerate((.145,.11,.09,.125,.165,.21)):
        box(-r,i*.07,-r,2*r,.072,2*r,11 if i==2 else 7 if i%2 else 3)
    for s in (-1,1):
        bow=bone(0,(0,.16,.17),[[0,0,0,25*s]])
        box(min(0,s*.16),-.034,0,.16,.068,.042,11,bow)
        box(-.019,-.16,.006,.038,.145,.024,7,bow)
    save('bouquet')

def keepsakes():
    global atlas,draw
    # 所有道具以椅面中心为原点，前缘留给击键粒子。
    start()
    box(-.224,0,-.29,.448,.018,.56,11)
    box(-.224,.018,-.29,.03,.08,.56,11)
    cover=bone(0,(-.224,.108,0),[[0,0,0,0],[.5,0,0,85],[1,0,0,170]])
    box(0,0,-.29,.448,.022,.56,11,cover)
    box(-.232,.018,-.297,.42,.078,.574,3)
    draw.rectangle((0,0,79,99),fill='#9266bc',outline=palette[2],width=4)
    draw.polygon([(40,14),(46,38),(67,45),(46,52),(40,76),(34,52),(13,45),(34,38)],fill=palette[14])
    draw.rectangle((24,82,56,85),fill=palette[2])
    quad(cover,[(.004,.024,-.29),(.004,.024,.27),(.444,.024,.27),(.444,.024,-.29)],(0,0,80,100))
    # 第一拍打开封面，其余十次命中依次翻过带有金边和墨迹的内页。
    # 提高纸面纹理密度，保留原模型的 128 单位 UV。
    atlas=atlas.resize((512,512),Image.Resampling.NEAREST)
    draw=ImageDraw.Draw(atlas)
    for i in range(2):
        u=320+i*96
        draw.rectangle((u,0,u+95,159),fill='#fff2da',outline='#b78048',width=3)
        draw.line((u+10,10,u+10,150),fill='#d99996')
        for row in range(10):
            y=20+13*row
            draw.line((u+11,y,u+88,y),fill='#d5c7ab')
            if i and row<5: continue
            for x in range(15,81-(row*11+i*7)%22,3):
                dy=round(2*sin(x*.3+row))
                draw.line((u+x,y-3+dy,u+x+2,y-5-(x*row)%5,u+x+3,y-3+dy),
                          fill='#69445b',width=2)
        if i:
            with Image.open(photos_dir/'chairs.jpg') as photo:
                atlas.paste(photo.resize((68,40),Image.Resampling.LANCZOS),(u+15,15))
            for x,y in ((12,12),(71,50)):
                draw.rectangle((u+x,y,u+x+15,y+6),fill='#e1ac65')
        draw.polygon([(u+76,0),(u+85,0),(u+85,23),(u+81,18),(u+76,23)],fill='#ab4456')
    for leaf in range(10):
        parent=-1
        for j in range(6):
            keys=[]
            for k in range(9):
                f=k/8
                angle=166*f+24*sin(pi*f) if not j else -8*sin(pi*f)
                keys.append([1+leaf+f,0,0,angle])
            w=.068
            part=bone(parent,(w,0,0) if j else (-.216,.102,0),keys)
            parent=len(bones)-1
            h=.004-.00075*leaf
            u=80+(leaf%2)*24+j*4
            quad(part,[(0,h,-.28),(0,h,.26),(w,h,.26),(w,h,-.28)],(u,0,u+4,40))
            quad(part,[(w,h-.0004,-.28),(w,h-.0004,.26),(0,h-.0004,.26),(0,h-.0004,-.28)],(u,0,u+4,40))
    save('diary')

    start()
    # 黄铜伸缩镜筒，镜片朝画面左侧。
    for x,w,r,c in [(-.33,.045,.092,5),(-.301,.05,.115,2),(-.251,.21,.104,6),
                    (-.041,.038,.108,2),(-.003,.19,.076,5),(.187,.041,.085,2),
                    (.228,.09,.055,4),(.318,.033,.062,2)]:
        box(x,.115-r,-r,w,2*r,2*r,c)
    save('telescope')

    start()
    box(-.145,0,-.12,.29,.058,.24,6)
    box(-.115,.058,-.095,.23,.036,.19,2)
    box(-.042,.094,-.045,.084,.29,.09,12)
    for s in (-1,1):
        wing=bone(0,(0,.23,0),[[0,0,0,s*27]])
        box(-.036,0,-.043,.072,.29,.086,14,wing)
        box(-.07,.27,-.055,.14,.055,.11,12,wing)
    box(-.06,.425,-.06,.12,.12,.12,5)
    box(-.026,.545,-.026,.052,.075,.052,2)
    save('trophy')

    start()
    box(-.23,0,-.139,.46,.084,.278,6)
    box(-.194,.084,-.125,.388,.03,.25,13)
    for s in (-1,1):
        for i in range(3):
            r=.066-i*.018
            box(s*.157-r,.084+i*.044,.049,2*r,.044,.072,6)
        box(s*.157-.026,.106,.121,.052,.048,.008,7)
        box(s*.083-.026,.033,.139,.052,.018,.008,3)
    box(-.013,.024,.14,.026,.02,.01,7)
    save('cat')

    start()
    sword=bone(0,keys=[[0,0,-28,0]])
    box(-.222,.009,-.052,.343,.041,.104,2,sword)
    box(-.22,.05,-.027,.341,.012,.054,7,sword)
    for i in range(4):
        r=.052-i*.012
        box(-.222-(i+1)*.036,.009,-r,.036,.041,2*r,2,sword)
    box(.121,0,-.133,.058,.068,.266,2,sword)
    box(.116,.068,-.046,.068,.035,.092,5,sword)
    box(.179,.01,-.033,.14,.046,.066,6,sword)
    box(.319,0,-.047,.055,.067,.094,2,sword)
    save('blade')

    start()
    for part,face in [(root,5),(bone(0,(0,.056,-.158),[[0,-106,0,0]]),12)]:
        for i in range(-4,5):
            r=.039*(.5+round((20-i*i)**.5))
            z=.16+i*.039-(.16 if part is root else 0)
            box(-r,0,z-.0195,2*r,.055,.039,2,part)
            if abs(i)<4:
                box(.028-r,.055,z-.0195,2*r-.056,.008,.039,face,part)
    box(-.012,.063,-.012,.11,.011,.025,6)
    hand=bone(0,keys=[[i/4,0,-90*i,0] for i in range(5)])
    box(-.016,.075,-.11,.031,.012,.116,6,hand)
    box(-.043,.005,.174,.086,.05,.066,2)
    save('watch')

    start()
    box(-.237,0,-.287,.474,.034,.574,11)
    box(-.205,.034,-.26,.41,.014,.52,14)
    box(-.085,.048,-.283,.17,.024,.07,2)
    draw.rectangle((0,0,99,104),fill=palette[14])
    draw.line([(61,35),(70,35),(70,57),(57,70),(35,70),(20,57),(20,35),(29,35)],fill=palette[6],width=4)
    draw.line([(45,70),(45,87),(68,96),(86,78),(85,24),(56,14),(28,17)],fill=palette[7],width=6)
    for r,c in [(12,2),(9,5),(5,12)]:
        draw.ellipse((25-r,17-r,25+r,17+r),fill=palette[c])
    quad(root,[(-.196,.05,-.201),(-.196,.05,.253),(.196,.05,.253),(.196,.05,-.201)],(0,0,100,105))
    save('chart')

    start()
    for x,z,r,c in [(-.089,-.06,.126,7),(.145,.094,.083,11)]:
        box(x-r,0,z-r,2*r,r*1.22,2*r,c)
        box(x-r-.009,r*1.22,z-r-.009,2*r+.018,.04,2*r+.018,3)
        box(x-.021,0,z-r-.012,.042,r*1.22+.044,2*r+.024,2)
        box(x-r-.012,r*1.22+.041,z-.022,2*r+.024,.009,.044,2)
    save('gifts')

def harp():
    start()
    score=mido.MidiFile(folder.parent/'music/local/cyrene.mid',charset='utf8')
    now=0
    triggers={}
    for event in score:
        now+=event.time
        if now>=6:
            break
        if event.type=='note_on' and event.velocity:
            triggers.setdefault(event.note,[]).append(now)
    slots={round(i*16/max(1,len(triggers)-1))+2:ts
           for i,(_,ts) in enumerate(sorted(triggers.items()))}
    box(-.72,0,-.22,1.44,.15,.44,4)
    box(-.64,.15,-.18,1.28,.055,.36,2)
    box(-.6,.2,-.085,.13,2.05,.17,9)
    for i in range(4):
        box(-.63,.22+i*.6,-.11,.19,.06,.22,2)
    for i in range(20):
        x=-.55+i*.06
        top=2.18-.53*(i/19)-.16*sin(i*pi/12)
        base=.2+i*.075
        box(x,top,-.1,.08,.14,.2,9)
        box(x,top+.13,-.105,.08,.04,.21,2)
        box(x,base,-.1,.13,.15,.2,4)
        if 2<=i<19:
            # 两半琴弦分别以琴桥、弦轴为固定端，中点相向摆动。
            for sign,y in [(1,base+.07),(-1,top+.07)]:
                keys=[[0,0,0,0]]
                for t in slots.get(i,[]):
                    keys.extend([[t,0,0,0],[t+.04,0,0,3*sign],[t+.09,0,0,-sign],[t+.16,0,0,0]])
                string=bone(0,(x,y,0),keys)
                half=(top-base)/2+.003
                box(-.0065,0 if sign>0 else -half,0,.013,half,.013,3 if i%4 else 5,string)
    save('harp')

def banner():
    start()
    box(-.03,0,-.03,.06,2.25,.06,9)
    box(-.06,2.25,-.06,.12,.12,.12,2)
    draw.rectangle((0,0,119,71),fill=palette[11],outline=palette[2],width=4)
    draw.polygon([(60,8),(66,30),(88,36),(66,42),(60,64),(54,42),(32,36),(54,30)],fill=palette[2])
    for i in range(12):
        keys=[[beat*j/4,0,12*sin(j*pi/4-i*pi/5),0] for j in range(9)]
        part=bone(i,(.1,0,0) if i else (0,2.18,0),keys)
        quad(part,[(0,0,0),(0,-.72,0),(.1,-.72,0),(.1,0,0)],(i*10,0,i*10+10,72))
    save('banner')

if __name__=='__main__':
    banner()
    chair()
    record()
    bouquet()
    keepsakes()
    harp()
    album(False)
    album(True)
    signatures()
