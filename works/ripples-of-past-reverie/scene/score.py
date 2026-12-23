"""生成水庭独用的琴谱。四小节一跨页，按原谱音高绘制简化的双谱表。"""
import json
import sys
from math import sin, pi
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import props

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'engine'))
from workspace import music_file


def print_music():
    atlas=props.atlas.resize((512,512))
    pen=ImageDraw.Draw(atlas)
    font=ImageFont.truetype(str(music_file('REM_BRAVURA')),42)
    signs=[]
    for symbol in ('\ue050','\ue062'):
        mask=font.getmask(symbol,mode='L')
        img=Image.frombytes('L',mask.size,bytes(mask))
        sign=img.crop(img.getbbox())
        sign.thumbnail((15,31))
        signs.append(sign)
    # 每行按实际起音分列，双手同拍共列。紧邻的装饰音也独占一列。
    marks=[]
    notes=json.loads((Path(__file__).resolve().parents[3]/'engine/out/assets/ripples-of-past-reverie/score.json').read_text())['notes']
    ink='#543036'
    for page in range(12):
        x,y=128*(page%4),160*(page//4)
        pen.rectangle((x+6,y+6,x+121,y+153),outline='#cd9554',width=2)
        pen.polygon([(x+59,y+7),(x+64,y+3),(x+69,y+7),(x+64,y+11)],fill='#994453')
        start=page*32/9 if page<9 else 172+(page-9)*4
        duration=32/9 if page<9 else 4
        for row in range(2):
            begin=start+row*duration/2
            group=[(i,n) for i,n in enumerate(notes) if (n[0]<31.111 or n[0]>=172)
                   and begin-.0001<=n[0]<begin+duration/2-.0001]
            times=sorted({n[0] for _,n in group})
            columns={t:round(35+j*73/max(1,len(times)-1)) for j,t in enumerate(times)}
            top=y+22+row*68
            pen.line((x+13,top,x+13,top+46),fill=ink,width=2)
            pen.line((x+114,top,x+114,top+46),fill=ink)
            for hand in range(2):
                h=top+hand*30
                for k in range(5):
                    pen.line((x+13,h+4*k,x+114,h+4*k),fill='#995750')
                sign=signs[hand]
                atlas.paste(ink,(x+15,h-6 if not hand else h),sign)
                for index,(t,pitch,_,channel,length) in group:
                    if channel!=hand: continue
                    # 按自然音级排列，降号与加线单独落笔。高八度段以 8va 标出。
                    degree=(0,1,1,2,2,3,4,4,5,5,6,6)[pitch%12]+7*(pitch//12)
                    octave=not hand and page in (0,1,10,11)
                    if octave:
                        degree-=7
                        pen.text((x+31,h-13),'8va',fill=ink,font_size=9)
                    px=x+columns[t]
                    py=h+8-2*(degree-(29 if hand else 41))
                    for line in range(h-4,py-1,-4):
                        pen.line((px-4,line,px+4,line),fill=ink)
                    for line in range(h+20,py+1,4):
                        pen.line((px-4,line,px+4,line),fill=ink)
                    if pitch%12 in (1,3,6,8,10):
                        pen.line((px-6,py-5,px-6,py+1,px-4,py-1,px-6,py-1),fill=ink)
                    pen.ellipse((px-3,py-2,px+3,py+2),fill=ink)
                    d=1 if py>=h+8 else -1
                    pen.line((px+2*d,py,px+2*d,py-11*d),fill=ink,width=2)
                    marks.append(dict(index=index,time=t,pitch=pitch,hand=hand,page=page,
                                      x=px-x,y=py-y,top=top-y,stem=d))
    marks.sort(key=lambda m:m['index'])
    (props.folder.parent/'mod/notation.json').write_text(json.dumps(marks,separators=(',',':'))+'\n')
    props.atlas=atlas


def build():
    props.start()
    props.box(-1.05,0,-.74,2.1,.05,1.48,0)
    props.box(-.042,.04,-.745,.084,.068,1.49,1)
    for x in (-1.03,.015):
        props.box(x,.05,-.72,1.015,.015,1.44,2)
        props.box(x+.01,.065,-.71,.995,.038,1.42,10)
    print_music()

    def strip(part,page,i,x1,x2,h):
        u=32*(page%4)+2*i
        v=40*(page//4)
        props.quad(part,[(x1,h,-.7),(x1,h,.7),(x2,h,.7),(x2,h,-.7)],(u,v,u+2,v+40))
    for i in range(16):
        strip(props.root,0,i,i/16-1,(i+1)/16-1,.105)
        strip(props.root,11,i,i/16,(i+1)/16,.105)
    for leaf in range(5):
        parent=-1
        for i in range(16):
            keys=[]
            for k in range(13):
                u=k/12
                angle=180*u*u*(3-2*u)+30*sin(pi*u) if i==0 else -4*sin(pi*u)
                keys.append([leaf+u,0,0,angle])
            bone=props.bone(parent,(1/16,0,0) if i else (0,.133,0),keys)
            parent=len(props.bones)-1
            strip(bone,2*leaf+1,i,0,1/16,.012-.005*leaf)
            strip(bone,2*leaf+2,15-i,1/16,0,.009-.005*leaf)
    props.save('score')


if __name__=='__main__':
    build()
