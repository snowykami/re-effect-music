"""64 像素纤细版皮肤与纸娃娃。六面顺序固定，水庭演奏者复用同一套 UV。"""
from pathlib import Path
from PIL import Image

OUT=Path(__file__).resolve().parents[1]/'assets'/'skins'
# 深发、发色、亮发、虹膜、发饰、领口、衣料
PALETTES={
    'snowykami':'587999 8fc5d6 d0f5f3 8680cf 9965bc 43405c fff9ff',
    'rose':'a94978 f089b1 ffd0da 779ae3 64ccda 512f60 fff0ed',
    'mint':'488675 85dbac d6ffd1 50ad85 ffa976 295356 e5fff2',
    'honey':'b87841 efbf65 fff2ad 47bfb6 e56872 754054 fff7da',
}
# 每个部件的底层与外层左上角，及宽高深。左右均以穿戴者为准。
PARTS={
    'head':((0,0),(32,0),8,8,8),
    'body':((16,16),(16,32),8,12,4),
    'right':((40,16),(40,32),3,12,4),
    'left':((32,48),(48,48),3,12,4),
    'bootR':((0,16),(0,32),4,12,4),
    'bootL':((16,48),(0,48),4,12,4)
}


def rects(part,layer):
    base,outer,w,h,d=PARTS[part]
    x,y=(base,outer)[layer]
    return [(x+d,y+d,w,h),(x+2*d+w,y+d,w,h),(x,y+d,d,h),
            (x+d+w,y+d,d,h),(x+d,y,w,d),(x+d+w,y,w,d)]


def skin(name, palette=None):
    hair,mid,shine,eye,ribbon,navy,shirt=(palette or PALETTES[name]).split()
    colors=dict(zip('hmseanW', [hair,mid,shine,eye,ribbon,navy,shirt]))
    colors.update(k='322d4c',p='ffe1d1',c='f2a69e',b='fffaff',g='ffc875',d='cecde5',l='827794')
    # 内侧深瞳，外侧眼白带上睑阴影，避免远景看成两块白斑。
    def tint(target,weight):
        return bytes(round(a*(1-weight)+b*weight) for a,b in
                     zip(bytes.fromhex(eye),bytes.fromhex(target))).hex()
    colors.update(i=tint('19142f',.73),v=tint('fff3ed',.67),r=tint('fffaff',.85))
    img=Image.new('RGBA',(64,64))
    def face(part,side,rows,layer=0):
        x,y,w,h=rects(part,layer)[side]
        assert len(rows)==h and all(len(r)==w for r in rows)
        for j,row in enumerate(rows):
            for i,k in enumerate(row):
                if k!='.': img.putpixel((x+i,y+j),tuple(bytes.fromhex(colors[k]))+(255,))
    for part in PARTS:
        for side,(x,y,w,h) in enumerate(rects(part,0)):
            if part=='head':
                rows=['mmmmmmmm','smmsmsmm','mmsmmmms','mmhmmhmm','hmmhmhmm','hmhmmhmh','hhmmhmhh','hhhmhhhh']
                if side==0:
                    rows=['mmmsmmmm','msmmmsmm','mmmmhmmm','mhmpmppm','mkkppkkm','mvippivm','crepperc','hpppppph']
                elif side==5: rows=['hpppppph']*4+['hhmmmmhh']*4
                elif side==4: rows=['mmmmmmmm','mmmsmmms','smmsmsmm','mmmmmmmm']*2
                face(part,side,rows)
            elif part=='body':
                front=['nnppppnn','WnnppnnW','WWnannWW','WaagaaaW','WnaaaanW','WWaWWaWW',
                       'dWaWWaWd','dWWWWWWd','nddddddn','nnnnnnnn','nlnnnnln','knknnknk']
                if name=='rose': front=['nappppan','WnappanW','WWnggnWW','dWannaWd','WamWWmaW','aWWddWWa','dWWggWWd','nnaggann']+front[8:]
                face(part,side,front if side==0 else [v*w for v in 'nnnndWWWdnnk'] if side<4 else [('n' if side==4 else 'k')*w]*h)
            elif part in ('left','right'):
                face(part,side,[v*(w-1)+('d' if v=='W' else v) for v in 'WdWWWWdndnpp'] if side<4 else [('W' if side==4 else 'p')*w]*h)
                if side<4:
                    face(part,side,['W'*w,'W'*(w-1)+'d']+['.'*w]*5+['n'*w,'d'*w,'n'*w]+['.'*w]*2,1)
            else:
                face(part,side,[v*w for v in 'nnldppdWWnkn'] if side<4 else ['k'*w]*h)
                if side<4:
                    rows=['nknn','nlnk','dddd','knnn']+['....']*8
                    if side==0:
                        rows[6]='.dd.'
                        rows[9]='ngnn'
                        rows[10]='knnk'
                    face(part,side,rows,1)
    # 三种回忆分别保留长裙花边、实验服斜襟、金边披肩。
    if name=='mint':
        face('body',0,['Wnppppnn','WWnppnnn','WmWnnnnn','WWmWnnnn','WWsmWnnn',
                       'dWWsmWnn','WdWWsmWn','WWdWWsmW','nnnggnnn','kkkgkkkk','nlnnlnnn','nnknnknn'])
        face('body',1,['mhmhmhmm','hhmhhmhh','nnnnnnnn','nnnnnnnW','nnnnnnWW','nnnnnWWd',
                       'nnnnWWdW','nnnWWdWW','nnggggnn','kkkkkkkk','nnnnnnnn','nnnnnnnn'])
    if name=='honey':
        face('body',0,['nnppppnn','gWgppgWg','WggWWggW','WWgeegWW','WWWggWWW','WWgWWgWW',
                       'WgWWWWgW','dWWggWWd','gggnnggg','aWaggaWa','WaWWWWaW','WdWWWWdW'])
    for part in ('bootR','bootL'):
        for f,(_,_,w,_) in enumerate(rects(part,1)[:4]):
            if name=='rose':
                face(part,f,['WaWW','WdWW','aaWa','dWWd','mWam','dWWd','WddW','agga','....','a..a','naaa','kkkk'],1)
            if name=='honey':
                face(part,f,['WWdW','WdWW','WggW','gaag','aWaa','gnng','....','....','....','gggg','nnnn','kkkk'],1)
            if name=='mint':
                face(part,f,['nknn','nnkn','mnnm','kkkk','knnk','knnk','knnk','nnnn','mmmm','knnk','kkkk','kkkk'],1)
    # 刘海、花冠和侧花，发束分前后两层。
    fringe={
        'snowykami':['.dWWWWd.','dmsmmssd','mmm.mmmm','mm..m..a','m.....ag','.......a','h......m','m......h'],
        'rose':['mms..smm','m..mm..m','m..mm..m','m.m..m.m','h......h','m......m','m.......','h......m'],
        'mint':['.smms...','m..sm..m','.m.mmm.m','mm..mm.m','m......h','.......m','m......h','.......m'],
        'honey':['..nnnn..','.nmmmmn.','nm...mmn','m.m..mmm','h.....mm','m......h','m......m','h......h']
    }
    face('head',0,fringe[name],1)
    flower=['...d....','..Wd..a.','.Wd..asa','Wd..aaga','d....aa.','....a.a.','...a..a.','..a...a.']
    if name=='mint':
        flower=['........','........','........','........','...h....','..mh....','.msh....','..hm....']
    face('head',3,[r[::-1] for r in flower],1)
    if name=='snowykami': face('head',4,['........','........','dddddddd','WWWWWWWW','dWWddWWd','........','........','........'],1)
    face('head',1,['........','...mm...','........','mm....mm','hm...m.h','.mm.mhm.','h.mmm..m','mhm.mhmh'],1)
    back=['mmhmmmhm','hmmhmmmh','mmhmhmhm','mhmmhmhm','hmhmhmmh','mmhmhmhm','mhmhmhmh','msmhmmsm','smmhmmsm','mm.mh.mm','m..m..m.','...s....']
    if name=='mint': back[3:]=['........']*9
    if name=='honey': back[5:]=['mgmmmmgm','g.gaag.g','...aa...']+['........']*4
    face('body',1,back,1)
    if name!='mint': face('body',0,['m......m','h......h','m......m','m......m','s......s','m......m','.......s']+['........']*5,1)
    return img


def build():
    OUT.mkdir(exist_ok=True)
    sheet=Image.new('RGB',(104,38),'#182339')
    for i,name in enumerate(PALETTES):
        im=skin(name)
        im.save(OUT/(name+'.png'))
        for part,dx,dy in (('head',-4,0),('body',-4,8),('right',-7,8),('left',4,8),('bootR',-4,20),('bootL',0,20)):
            for layer in (0,1):
                u,v,w,h=rects(part,layer)[0]
                piece=im.crop((u,v,u+w,v+h))
                sheet.paste(piece,(13+i*26+dx,dy+3),piece)
    sheet.resize((1040,380),Image.Resampling.NEAREST).save(OUT/'lineup.png')


if __name__=='__main__':
    build()
