"""作品 JAR 同时保存依赖时间戳和编译结果，原子发布。"""
from pathlib import Path
import json, os, re, subprocess, tempfile, zipfile
import props
from workspace import root, out, project, slug
from runtime import discover

INDEX='META-INF/rem-inputs.json'

def stamps(paths):
    return {str(p.relative_to(root)): [s.st_mtime_ns,s.st_size]
            for p in paths if p.is_file() for s in [p.stat()]}

def work_jar(config,engine,force=False):
    info=project(config)
    mod=config.parent
    models=mod.parent/'models'
    ns=info['id']
    jar=out/(ns.replace('_','-')+'.jar')
    java=sorted((mod/'src').rglob('*.java'))
    files=sorted(models.glob('*.json'))
    deps=dict(code=stamps([engine,*java]),metadata=[ns,info['version'],info['name'],info['class']],
              models=stamps([Path(props.__file__),*models.glob('*.obj'),*files]),
              textures=stamps([p.with_suffix('.png') for p in files]),
              morph=stamps([mod/'morph.json']),builder=stamps([Path(__file__)]))
    old={}
    entries={}
    if not force and jar.exists():
        try:
            with zipfile.ZipFile(jar) as z:
                old=json.loads(z.read(INDEX))
                if old==deps:
                    return
                if old['builder']==deps['builder']:
                    entries={p:z.read(p) for p in z.namelist() if p.endswith(('.class','.png','.json'))}
                else:
                    old={}
        except (OSError,KeyError,ValueError,zipfile.BadZipFile):
            old={}
    with tempfile.TemporaryDirectory(dir=out) as temp:
        folder=Path(temp)
        result={}
        if old.get('code')==deps['code']:
            result.update((k,v) for k,v in entries.items() if k.endswith('.class'))
        else:
            env=discover()
            cp=os.pathsep.join([str(engine),*(str(p) for p in env.libs if p.name.startswith(('gson-','joml-')))])
            subprocess.run([env.jdk/'javac','-J-XX:TieredStopAtLevel=1','-encoding','UTF-8','--release','25',
                            '-proc:none','-cp',cp,'-d',folder,*java],check=True)
            result.update((p.relative_to(folder).as_posix(),p.read_bytes()) for p in folder.rglob('*.class'))
        result['fabric.mod.json']=json.dumps(dict(schemaVersion=1,id=ns,version=info['version'],name=info['name'],
            environment='client',depends=dict(rem_engine='>=0.1.0'),entrypoints={'rem:project':[info['class']]}))
        previous=old.get('models',{})
        common=lambda group:{k:v for k,v in group.items() if not k.endswith('.json')}
        for path in files:
            if not re.fullmatch('[a-z0-9_-]+',path.stem):
                raise ValueError(f'模型名须为小写标识符 {path}')
            key=str(path.relative_to(root))
            name=f'assets/{ns}/rem_models/{path.name}'
            unchanged=previous.get(key)==deps['models'][key] and common(previous)==common(deps['models'])
            result[name]=entries[name] if unchanged and name in entries else props.compile_model(path)
            image=path.with_suffix('.png')
            png=f'assets/{ns}/textures/rem_models/{image.name}'
            key=str(image.relative_to(root))
            unchanged=key in deps['textures'] and old.get('textures',{}).get(key)==deps['textures'][key]
            result[png]=entries[png] if unchanged and png in entries else image.read_bytes()
        if deps['morph']:
            result[f'assets/{slug(config)}/morph.json']=(mod/'morph.json').read_bytes()
        result[INDEX]=json.dumps(deps)
        temp_jar=folder/jar.name
        with zipfile.ZipFile(temp_jar,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for name,data in result.items():
                z.writestr(name,data)
        temp_jar.replace(jar)
        print('更新作品模组',slug(config),flush=True)

def shader(config,effects=None):
    import shaderpack,stage
    info=project(config)
    folder=out/'rem'/slug(config)/'hot'
    folder.mkdir(exist_ok=True,parents=True)
    options=folder/'options.json'
    profile=json.loads(options.read_text()) if options.exists() else {}
    disabled=shaderpack.preview_disabled(effects) if effects else profile.get('disabled',shaderpack.preview_disabled(None))
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        game=Path(temp)
        (game/'shaderpacks').mkdir()
        (game/'config').mkdir()
        moon=stage.moon_config(config,info)
        if profile.get('stage'):
            if effects:
                raise ValueError('REM-Stage 不支持 BSL 光影选项')
            stage.shader(game/stage.PACK,moon)
            (game/stage.PACK).replace(folder/stage.PACK)
        else:
            shaderpack.prepare(game,dream=profile.get('dream',False),disabled=disabled,
                moon=moon,source=discover().version/'shaderpacks'/shaderpack.BASE,
                hdr=profile.get('hdr'))
            (game/'shaderpacks'/shaderpack.PACK).replace(folder/shaderpack.PACK)
    if effects:
        options.write_text(json.dumps(dict(profile,disabled=sorted(disabled))))
    print('更新开发光影',slug(config),flush=True)
