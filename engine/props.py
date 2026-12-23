"""把作品的 REM 道具和带 UV 的 OBJ 编译到作品模组。"""
import json
import math
import re
import shutil
from pathlib import Path

def vector(row, size):
    if not isinstance(row,list) or len(row)!=size or not all(
            type(x) in (int,float) and math.isfinite(x) and abs(x)<1e7 for x in row):
        raise ValueError(f'需要 {size} 个有限数值，得到 {row}')

def obj_faces(path):
    positions,uv=[],[]
    def lookup(items,index):
        i=int(index)
        if not i or not -len(items)<=i<=len(items):
            raise ValueError('OBJ 索引越界')
        return items[i-1 if i>0 else i]
    for line in path.read_text(encoding='utf-8').splitlines():
        data=line.split('#')[0].split()
        if not data:
            continue
        kind,*args=data
        if kind=='v':
            positions.append(list(map(float,args[:3])))
        elif kind=='vt':
            uv.append([float(args[0]),1-float(args[1])])
        elif kind=='f':
            if len(args) not in (3,4):
                raise ValueError('OBJ 仅支持三角形和四边形，请先三角化')
            face=[]
            for token in args:
                fields=token.split('/')
                if len(fields)<2 or not fields[1]:
                    raise ValueError('OBJ 缺少 UV')
                face.append(lookup(positions,fields[0])+lookup(uv,fields[1]))
            yield face

def compile_model(path):
    model=json.loads(path.read_text(encoding='utf-8'))
    bones=model['bones']
    if not bones:
        raise ValueError('至少需要一根骨骼')
    for i,bone in enumerate(bones):
        parent=bone.setdefault('parent',-1)
        if type(parent)!=int or not -1<=parent<i:
            raise ValueError('父骨骼必须先定义')
        vector(bone.setdefault('offset',[0,0,0]),3)
        keys=bone.setdefault('keys',[[0,0,0,0]])
        if not keys:
            raise ValueError('缺少旋转关键帧')
        last=-1
        for key in keys:
            vector(key,4)
            if key[0]<0 or key[0]<=last:
                raise ValueError('关键帧时间须非负且递增')
            last=key[0]
        if 'sheet' in bone:
            sheet=bone['sheet']
            if not isinstance(sheet,dict) or any(type(sheet.get(k))!=int or not 1<=sheet[k]<=4096
                                                 for k in ('columns','rows')):
                raise ValueError('图集行列数须为 1–4096 的整数')
            fps=sheet.get('fps')
            if type(fps) not in (int,float) or not 0<fps<=1000:
                raise ValueError('图集帧率须大于 0 且不超过 1000')
        faces=bone.setdefault('faces',[])
        if 'obj' in bone:
            name=bone.pop('obj')
            if not re.fullmatch(r'[a-z0-9_-]+\.obj',name):
                raise ValueError('OBJ 须位于模型同目录')
            faces.extend(obj_faces(path.with_name(name)))
        for face in faces:
            if len(face)==3:
                face.append(face[-1])
            if len(face)!=4:
                raise ValueError('面须有三个或四个顶点')
            for v in face:
                vector(v,5)
    if not any(b['faces'] for b in bones):
        raise ValueError('没有可绘制的面')
    return json.dumps(bones,separators=(',',':'))

def bake(folder,jar,namespace):
    base=jar/'assets'/namespace
    for path in sorted(folder.glob('*.json')):
        if not re.fullmatch('[a-z0-9_-]+',path.stem):
            raise ValueError(f'模型名须为小写标识符 {path}')
        target=base/'rem_models'/path.name
        atlas=base/'textures/rem_models'/path.with_suffix('.png').name
        target.parent.mkdir(parents=True,exist_ok=True)
        atlas.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(compile_model(path),encoding='utf-8')
        shutil.copyfile(path.with_suffix('.png'),atlas)
