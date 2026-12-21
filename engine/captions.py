"""用制作机上的字体生成透明双行字幕，运行时只更新裁切位置。"""
import base64
import io
from pathlib import Path

from workspace import out
EN=out/'fonts/EBGaramond-Italic.ttf'
ZH=out/'fonts/NotoSansCJKsc-Regular.otf'

JA=out/'fonts/NotoSansCJKjp-Regular.otf'

def open_fonts(japanese=False):
    import hashlib, urllib.request
    EN.parent.mkdir(parents=True,exist_ok=True)
    sources=[
        (EN,'google/fonts/main/ofl/ebgaramond/EBGaramond-Italic%5Bwght%5D.ttf',
         'bba2c4499c93c9612b90b9825d32b07da52fce2fe57562a1eb6b833553f93c4e'),
        (ZH,'notofonts/noto-cjk/main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf',
         '2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b')]
    if japanese:
        sources.append((JA,'notofonts/noto-cjk/main/Sans/OTF/Japanese/NotoSansCJKjp-Regular.otf',
            '68a3fc98800b2a27b371f2fb79991daf3633bd89309d4ffaa6946fd587f375b5'))
    for path,url,digest in sources:
        if path.exists():
            data=path.read_bytes()
        else:
            with urllib.request.urlopen('https://raw.githubusercontent.com/'+url,timeout=60) as response:
                data=response.read()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(f'请核对开源字体版本 {path}')
        if not path.exists():
            path.write_bytes(data)

def render(lines, translations, public=False, japanese=None):
    import os
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    from workspace import resource
    open_fonts(bool(japanese))

    def font(key, default, size):
        path=default if public or not os.getenv(key) else resource(key,[default])
        return ImageFont.truetype(str(path),size)

    en=font('REM_FONT_EN',EN,82)
    zh=font('REM_FONT_ZH',ZH,53)
    ja=font('REM_FONT_JA',JA,53) if japanese else None
    result=[]
    for line in lines:
        text=''.join(s['text'] for s in line)
        key=str(line[0]['start'])
        # 分别使用地区字形，按整行实际宽度居中，单语时不留空位。
        parts=[(zh,translations.get(key,'')),(ja,(japanese or {}).get(key,''))]
        parts=[(face,value) for face,value in parts if value]
        gap=84
        width=sum(face.getlength(value) for face,value in parts)+gap*max(0,len(parts)-1)
        w=round(max(en.getlength(text),width))+80
        mask=Image.new('L',(w,216))
        draw=ImageDraw.Draw(mask)
        draw.text((w/2,81),text,font=en,anchor='ms',fill=255)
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
        x=(w-en.getlength(text))/2
        for s in line:
            start=x+en.getlength(prefix)
            prefix+=s['text']
            spans.append([s['start']/1000,s['end']/1000,start,x+en.getlength(prefix)])
        result.append(dict(width=w,spans=spans,png=base64.b64encode(png.getvalue()).decode()))
    return result
