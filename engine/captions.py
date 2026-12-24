"""用制作机上的字体生成透明双行字幕，运行时只更新裁切位置。"""
import base64
import io
from functools import cache
from itertools import groupby
from pathlib import Path

from workspace import out
EN=out/'fonts/EBGaramond-Italic.ttf'
ZH=out/'fonts/NotoSansCJKsc-Regular.otf'

JA=out/'fonts/NotoSansCJKjp-Regular.otf'

def open_fonts(japanese=False):
    sources=[
        (EN,'google/fonts/main/ofl/ebgaramond/EBGaramond-Italic%5Bwght%5D.ttf',
         'bba2c4499c93c9612b90b9825d32b07da52fce2fe57562a1eb6b833553f93c4e'),
        (ZH,'notofonts/noto-cjk/main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf',
         '2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b')]
    if japanese:
        sources.append((JA,'notofonts/noto-cjk/main/Sans/OTF/Japanese/NotoSansCJKjp-Regular.otf',
            '68a3fc98800b2a27b371f2fb79991daf3633bd89309d4ffaa6946fd587f375b5'))
    ensure_fonts(sources)


def ensure_fonts(sources):
    import hashlib, urllib.request
    for path,url,digest in sources:
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            data=path.read_bytes()
        else:
            with urllib.request.urlopen('https://raw.githubusercontent.com/'+url,timeout=60) as response:
                data=response.read()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(f'请核对开源字体版本 {path}')
        if not path.exists():
            path.write_bytes(data)

@cache
def ui_font_path(mono):
    if mono:
        name='SourceCodePro-Semibold.otf'
        url='adobe-fonts/source-code-pro/release/OTF/'
        digest='1be15ad5855dab0017af32153342989b91fec313efcdbeda69bdeec92794da0d'
    else:
        name='SourceHanSansSC-Medium.otf'
        url='adobe-fonts/source-han-sans/release/OTF/SimplifiedChinese/'
        digest='1df61d31687d04fd2f928a3bb6ca6cd61f0e988cc267cf317f32406edbb49f70'
    path=out/'fonts'/name
    ensure_fonts([(path,url+name,digest)])
    return path


@cache
def ui_face(size,mono=False):
    from PIL import ImageFont
    return ImageFont.truetype(str(ui_font_path(mono)),size)


def book_face(english, size):
    """书卷风字幕与粒子共用字形，制作机无对应字体时使用已有正体。"""
    from PIL import ImageFont
    folder=Path('/System/Library/Fonts/Supplemental')
    path=folder/('Georgia.ttf' if english else 'Songti.ttc')
    if path.is_file():
        return ImageFont.truetype(str(path),size,index=0 if english else 1)
    open_fonts()
    return ImageFont.truetype(str(ZH),size)


def title_card(title, role, author, credit, performer, source=None, studio=None, visual_role=None, artist=None, *, book=False, japanese=False):
    """透明片头署名。分隔线末端留给落星，两列随语种分别排版。"""
    from PIL import Image, ImageDraw, ImageFilter
    if japanese:
        from PIL import ImageFont
        open_fonts(True)
    english=title.isascii()
    rows=[(role,author),(credit,performer)]
    if source and studio:
        rows.append((source,studio))
    w,h=(1280 if english else 952),194+78*len(rows)
    if visual_role and artist:
        h+=94
    # 同一张图集，左侧为竖线，右侧依次为标题、各行署名和星光、水纹、扫光蒙版。
    centers=[204+78*i for i in range(len(rows))]
    if visual_role and artist:
        centers.append(h-68)
        rows.append((visual_role,artist))
    strip=160+96*len(rows)
    image=Image.new('RGBA',(w,strip+192))
    draw=ImageDraw.Draw(image)
    gold='#ffdda1'
    cyan='#a6efea'

    def star(x,y,r,color):
        a=max(2,r//4)
        draw.polygon([(x,y-r),(x+a,y-a),(x+r*.78,y),(x+a,y+a),
                      (x,y+r),(x-a,y+a),(x-r*.78,y),(x-a,y-a)],fill=color)

    # 竖线穿过星芒与空心菱形，在署名下沿收尖。
    draw.line((34,28,34,h-42),fill=(130,217,220,162),width=2)
    draw.line([(34,42),(49,74),(34,106),(19,74),(34,42)],fill=(153,235,236,205),width=2)
    star(34,74,21,gold)
    star(34,140,8,cyan)
    draw.polygon([(34,h-48),(39,h-40),(34,h-29),(29,h-40)],fill=gold)

    # 星点落在水纹中心，两条短弧接上横向的细分隔线。
    cx=w-109
    draw.line((49,strip+84,cx-68,strip+84),fill=(150,218,222,128),width=2)
    draw.line((61,strip+84,126,strip+84),fill=gold,width=3)
    # 星和涟漪各自居中，运行时只缩放、平移，不逐帧烘焙。
    star(40,strip+40,22,gold)
    star(120,strip+40,12,cyan)
    draw.arc((174,strip+24,306,strip+56),-25,203,fill=(145,230,229,225),width=3)
    draw.ellipse((336,strip+36,344,strip+44),fill=gold)

    def line(x,y,text,pt,limit,color):
        # 混排署名中的拉丁字母也沿用英文歌词字形，整行等比缩放。
        runs=[(latin,''.join(chars)) for latin,chars in groupby(text,str.isascii)] if book else [(False,text)]
        while True:
            parts=[(part,ImageFont.truetype(str(JA),pt) if japanese and not latin else
                    book_face(latin,pt) if book else ui_face(pt)) for latin,part in runs]
            width=sum(font.getlength(part) for part,font in parts)
            if width<=limit or pt==1:
                break
            pt=max(1,int(pt*limit/width))
        for part,font in parts:
            draw.text((x,y),part,font=font,anchor='lm',fill=color)
            x+=font.getlength(part)

        return round(width)

    title_width=line(75,73,title,94 if english else 100,w-226,'#fff4de')
    column=738 if english else 410
    studio_width=0
    for index,(key,value) in enumerate(rows):
        y=208+96*index
        is_studio=index==2 and source and studio
        color=gold if is_studio else '#b5e4ff' if key==visual_role else '#ffffff'
        line(76,y,key,58,column-110,cyan)
        line(column,y,value,62,w-column-42,color)
        if is_studio:
            studio_width=line(12,strip+136,value,62,w-column-42,'#ffffff')

    # 只在字形与线饰附近压暗亮景，保留背景细节。
    mask=image.getchannel('A')
    shadow=Image.new('RGBA',image.size,(4,14,26,0))
    shadow.putalpha(mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)))
    image=Image.alpha_composite(shadow,image)
    png=io.BytesIO()
    image.save(png,format='PNG')
    return dict(start=.6,end=6.5,width=w,height=h,png=base64.b64encode(png.getvalue()).decode(),
                motion=dict(titleWidth=title_width,column=column,studioWidth=studio_width,rows=centers))


def bake(score, public=False):
    book=score.pop('captionStyle','')=='book'
    if 'titleCards' in score:
        score['titleCards']={key:title_card(*row,book=book,japanese=score.get("languages",{}).get(key)=="ja") for key,row in score['titleCards'].items()}
    lines=score.pop('lyrics',[])
    translations=score.pop('translations',{})
    if lines:
        score['captions']=render(lines,translations,public,japanese=score.pop('japanese',{}),
                                 language=score.pop('lyricLanguage','en'),book=book)
    art=score.pop('lyricArt',{})
    if art:
        for line,caption in zip(lines,score['captions'],strict=True):
            if scene:=art.pop(str(line[0]['start']),None):
                caption['art']=letter_art(line,caption,scene,scene.get('track','zh_piano'))
        if art:
            raise ValueError(f"艺术歌词首字时间与原唱不符 {list(art)}")
    secondary=score.pop('secondaryLyrics',[])
    if secondary:
        if ja:=score.pop('japaneseTranslations',{}):
            score['japaneseCaptions']=render(secondary,{},public,japanese=ja,secondary=True,book=book)
        score['secondaryCaptions']=render(secondary,score.pop('secondaryTranslations',{}),public,
                                          secondary=True,book=book)

        if scenes:=score.pop('secondaryArt',{}):
            for key,track in [('secondaryCaptions','en_piano'),('japaneseCaptions','ja_piano')]:
                if key in score:
                    for line,caption in zip(secondary,score[key],strict=True):
                        scene=scenes[str(line[0]['start'])]
                        caption['art']=letter_art(line,caption,scene,track)


def render(lines, translations, public=False, japanese=None, *, language='en', secondary=False, book=False):
    import os
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    from workspace import resource
    open_fonts(bool(japanese))

    def font(key, default, size):
        path=default if public or not os.getenv(key) else resource(key,[default])
        return ImageFont.truetype(str(path),size)

    if book:
        main=book_face(language=='en',74 if language=='en' else 72)
    else:
        main=(font('REM_FONT_ZH',ZH,72) if language=='zh' else font('REM_FONT_EN',EN,60 if secondary else 82))
    translation_face=book_face(language=='zh',56) if book else font('REM_FONT_ZH',ZH,53)
    ja=font('REM_FONT_JA',JA,53) if japanese else None
    result=[]
    for line in lines:
        text=''.join(s['text'] for s in line)
        key=str(line[0]['start'])
        # 分别使用地区字形，按整行实际宽度居中，单语时不留空位。
        parts=[(translation_face,translations.get(key,'')),(ja,(japanese or {}).get(key,''))]
        parts=[(face,value) for face,value in parts if value]
        gap=84
        width=sum(face.getlength(value) for face,value in parts)+gap*max(0,len(parts)-1)
        w=round(max(main.getlength(text),width))+80
        mask=Image.new('L',(w,216))
        draw=ImageDraw.Draw(mask)
        draw.text((w/2,81),text,font=main,anchor='ms',fill=255)
        x=(w-width)/2
        for face,value in parts:
            draw.text((x,190),value,font=face,anchor='ls',fill=255)
            x+=face.getlength(value)+gap
        shadow=Image.new('L',mask.size)
        shadow.paste(mask,(0,4))
        shadow=shadow.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5))
        img=Image.new('RGBA',mask.size,(4,12,27,0))
        img.putalpha(shadow.point(lambda a: a*.86))
        ink=Image.new('RGBA',mask.size,'white')
        ink.putalpha(mask)
        img.alpha_composite(ink)
        png=io.BytesIO()
        img.save(png,format='PNG')
        spans=[]
        prefix=''
        x=(w-main.getlength(text))/2
        for s in line:
            start=x+main.getlength(prefix)
            prefix+=s['text']
            spans.append([s['start']/1000,s['end']/1000,start,x+main.getlength(prefix)])
        result.append(dict(width=w,spans=spans,png=base64.b64encode(png.getvalue()).decode()))
    return result

def letter_art(line, caption, scene, track):
    """按原始音节分格。每格保留横纵比例，英文连词共用基线。"""
    from PIL import Image, ImageDraw, ImageFilter
    style=scene['style']
    latin=track!='zh_piano'
    font=book_face(latin,120)
    width=max(160*len(line),caption['width'])
    atlas=Image.new('RGBA',(width,336))
    dust=[]
    bounds=[]
    layout=[]
    # 一个音节可跨多个拉丁字母，保留词间距，避免在词内插入空格。
    tokens=[s['text'] if latin else s['text'].strip() for s in line]
    faces=[font if latin or len(t)==1 else book_face(True,120) for t in tokens]
    advances=[face.getlength(t)/120 for face,t in zip(faces,tokens)]
    gap=0 if latin else .18
    length=sum(advances)+gap*(len(line)-1)
    unit=min(70 if latin else 64,1520/length)
    if style=='WORLD':
        x,y,z,limit=scene['plane']
        unit=min(limit/length,2.05 if latin else limit*.104)
    cursor=-length/2
    for i,(text,face,advance) in enumerate(zip(tokens,faces,advances)):
        offset=(cursor+advance/2)*unit
        cursor+=advance+gap
        ratio=max(1,advance+.12) if latin or len(text)>1 else 1
        if style=='WORLD':
            layout.append([x-offset,y,z,unit,ratio])
        elif 'layout' in scene:
            layout.append(scene['layout'][i])
        else:
            layout.append([960+offset,scene['y'],unit,ratio])
        mask=Image.new('L',(round(160*ratio),160))
        if latin or len(text)>1:
            ImageDraw.Draw(mask).text(((mask.width-120*advance)/2,116),text,font=face,anchor='ls',fill=255)
        else:
            a,b,c,d=face.getbbox(text)
            ImageDraw.Draw(mask).text(((mask.width-a-c)/2,80-(b+d)/2),text,font=face,fill=255)
        mask=mask.resize((160,160),Image.Resampling.LANCZOS)
        # 只测笔画，忽略字格内的留白、词尾空格与阴影。
        left,top,right,bottom=mask.point(lambda v: 255 if v>=64 else 0).getbbox() or (0,0,160,160)
        bounds.append([top,bottom] if style=='INK' else [left,right])
        points=[y*160+x for y in range(2,160,3) for x in range(2,160,3) if mask.getpixel((x,y))>120]
        if scene['style'] in ('WORLD','WATER'):
            # 与现有念白相近的字粒密度。使用原字形的 160 格坐标，便于从平面过渡到水面。
            cols=round(44*ratio)
            small=mask.resize((cols,44),Image.Resampling.LANCZOS)
            points=[round((y+.5)*160/44)*160+round((x+.5)*160/cols)
                    for y in range(44) for x in range(cols) if small.getpixel((x,y))>=77]
            dust.append(points)
        else:
            dust.append([points[j*len(points)//24] for j in range(24)])
        shadow=Image.new('RGBA',mask.size,(5,16,31,0))
        shadow.putalpha(mask.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(6)))
        atlas.paste(shadow,(160*i,0))
        atlas.paste('white',(160*i,0,160*i+160,160),mask)
    original=Image.open(io.BytesIO(base64.b64decode(caption['png'])))
    atlas.paste(original.crop((0,120,caption['width'],216)),(0,160))
    png=io.BytesIO()
    atlas.save(png,format='PNG')
    return dict(track=track,style=style,layout=layout,width=width,inkBounds=bounds,dust=dust,png=base64.b64encode(png.getvalue()).decode())
