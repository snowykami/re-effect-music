"""以纸面中心为原点，左右各六段组成可弯曲的散页。"""
from pathlib import Path
from math import sin, pi
import props
import json

def build():
    dest=Path(__file__).resolve().parents[1]/"models"
    # 封皮固定，书芯可下沉。散页沿用右页纹理，不在脱离时换纸。
    props.album(False, swing=True)
    bones=[]
    for side in (-1,1):
        for i in range(6):
            w=side*.08
            a=.5+i*w/.96
            b=.5+(i+1)*w/.96
            a,b=1-a/2,1-b/2
            keys=[[0,0,0,0]]+[[1+k/12,0,0,side*(3+5*sin(k*pi/4-i*.48))] for k in range(9)]
            bones.append(dict(parent=len(bones)-1 if i else -1,
                offset=[w if i else 0,0,0],keys=keys,
                faces=[[[0,0,-.7,a,110/128],[0,0,.7,a,0],[w,0,.7,b,0],[w,0,-.7,b,110/128]][::side]]))
    props.atlas.save(dest/'loose.png')
    (dest/'loose.json').write_text(json.dumps(dict(bones=bones),separators=(',',':'))+'\n')

if __name__=='__main__':
    build()
