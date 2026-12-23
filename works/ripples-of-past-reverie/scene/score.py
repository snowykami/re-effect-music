"""生成水庭独用的琴谱。每页三组大谱表，按原谱音高绘制简化的双谱表。"""
import json
import sys
from math import sin, pi
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import props

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'engine'))
from workspace import music_file


def print_music():
    # 纸面为 512 × 640 像素，保留 props 的归一化材质坐标和底部色板。
    atlas=props.atlas.resize((2048,2048),Image.Resampling.NEAREST)
    pen=ImageDraw.Draw(atlas)
    font=ImageFont.truetype(str(music_file('REM_BRAVURA')),64)
    ink='#462432'

    # 字体基线与谱线不重合。裁去字形留白后，以 G 线、F 线和变音记号的音位为锚。
    signs={}
    for symbol,width,height,anchor in (('',32,82,51),('',35,43,13),
                                       ('',13,32,24),('',10,34,17)):
        mask=font.getmask(symbol,mode='L')
        image=Image.frombytes('L',mask.size,bytes(mask))
        signs[symbol]=(image.crop(image.getbbox()).resize((width,height),Image.Resampling.LANCZOS),anchor)

    def glyph(symbol,x,y):
        image,anchor=signs[symbol]
        atlas.paste(ink,(x,y-anchor),image)

    marks=[]
    notes=json.loads((Path(__file__).resolve().parents[3]/'engine/out/assets/ripples-of-past-reverie/score.json').read_text())['notes']
    # 前奏每组两拍，尾奏按渐慢后的分句换行。最后一次翻页发生在水庭离镜期间。
    edges=[i*16/9 for i in range(18)]+[31.111]
    rows=list(zip(edges,edges[1:]))
    tail=[172,173.778,176,177.89,180.03,181.78,184]
    rows.extend(zip(tail,tail[1:]))
    for line,(begin,end) in enumerate(rows):
        page,row=divmod(line,3)
        x,y=512*(page%4),640*(page//4)
        if row==0:
            pen.rectangle((x+20,y+22,x+491,y+617),outline='#c99250',width=5)
            pen.polygon([(x+239,y+22),(x+256,y+10),(x+273,y+22),(x+256,y+34)],fill='#994453')
        group=[(i,n) for i,n in enumerate(notes) if begin-.0001<=n[0]<end-.0001]
        times=sorted({n[0] for _,n in group})
        columns={t:round(153+j*294/max(1,len(times)-1)) for j,t in enumerate(times)}
        top=y+65+row*188
        pen.line((x+39,top,x+39,top+134),fill=ink,width=5)
        pen.line((x+472,top,x+472,top+134),fill=ink,width=3)
        for hand in range(2):
            h=top+hand*86
            for k in range(5):
                pen.line((x+39,h+12*k,x+472,h+12*k),fill='#905047',width=4)
            glyph('\ue062' if hand else '\ue050',x+45,h+(12 if hand else 36))
            # 降 B 大调。高音谱表降 B4、E5，低音谱表降 B2、E3。
            glyph('\ue260',x+90,h+(36 if hand else 24))
            glyph('\ue260',x+108,h+(18 if hand else 6))
            octave=False
            for index,(t,pitch,_,channel,length) in group:
                if channel!=hand: continue
                degree=(0,1,1,2,2,3,4,4,5,5,6,6)[pitch%12]+7*(pitch//12)
                px=x+columns[t]
                if not hand and (line<4 or t>176):
                    degree-=7
                    if not octave:
                        pen.text((px-25,h-33),'8va',fill=ink,font_size=21)
                        octave=True
                py=h+24-6*(degree-(29 if hand else 41))
                for level in (*range(h-12,py-1,-12),*range(h+60,py+1,12)):
                    pen.line((px-15,level,px+15,level),fill=ink,width=3)
                if pitch%12 in (4,11):
                    glyph('\ue261',px-28,py)
                elif pitch%12 in (1,6,8):
                    glyph('\ue260',px-28,py)
                d=1 if py>=h+24 else -1
                pen.line((px+8*d,py,px+8*d,py-34*d),fill=ink,width=4)
                pen.ellipse((px-10,py-7,px+10,py+7),fill=ink)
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
        strip(props.root,7,i,i/16,(i+1)/16,.105)
    for leaf in range(3):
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
