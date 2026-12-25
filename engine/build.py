"""按作品构建 REM 模组及演出数据。"""
import zipfile
import argparse, json, math, os, re, subprocess, sys, tempfile
from pathlib import Path
import sprites, stage, props
from workspace import root, out, project, projects, select, slug, list_projects, configured
from runtime import discover

def compile_to(target, sources, extra=''):
    jdk,cp=discover().jdk,discover().cp
    target.mkdir(parents=True,exist_ok=True)
    subprocess.run([jdk/'javac','-encoding','UTF-8','--release','25','-proc:none','-cp',cp+extra,'-d',target,*sources],check=True)

def stale(outputs, inputs):
    if not all(p.is_file() for p in outputs):
        return True
    limit=min(p.stat().st_mtime_ns for p in outputs)
    return any(p.exists() and p.stat().st_mtime_ns>limit for p in inputs)

def atomic_jar(jdk, target, classes):
    with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.jar.part',delete=False) as f:
        temp=Path(f.name)
    try:
        subprocess.run([jdk/'jar','cf',temp,'-C',classes,'.'],check=True)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)

def build(configs, force=False):
    out.mkdir(exist_ok=True,parents=True)
    jdk,version=discover().jdk,discover().version
    iris=next((version/'mods').glob('iris-fabric-*.jar'),None)
    if not iris:
        raise SystemExit(f'未找到 Iris，请检查 {version / "mods"}')
    with tempfile.TemporaryDirectory() as tmp:
        classes=Path(tmp)/'engine'
        engine=out/'rem-engine.jar'
        engine_inputs=[root/'core/src',root/'engine/src',root/'engine/loading',Path(__file__),root/'engine/runtime.py',root/'engine/sprites.py',root/'engine/stage.py',root/'engine/startup.png',
                       *(root/'engine/loading').rglob('*'),*(root/'core/src').rglob('*'),*(root/'engine/src').rglob('*')]
        if force or stale([engine],engine_inputs):
            # Fabric API 在运行时由加载器展开，编译期仅取命令及事件接口。
            api=next((version/'mods').glob('fabric-api-*.jar'),None)
            if not api:
                raise SystemExit('未找到 Fabric API，请检查客户端模组目录')
            with zipfile.ZipFile(api) as archive:
                deps=[archive.extract(name,tmp) for name in archive.namelist()
                      if name.startswith(('META-INF/jars/fabric-command-api-v2-', 'META-INF/jars/fabric-api-base-'))]
            compile_to(classes,[*(root/'core/src').rglob('*.java'),*(root/'engine/src').rglob('*.java')],
                       os.pathsep+os.pathsep.join([str(iris),*deps]))
            data=dict(schemaVersion=1,id='rem_engine',version='0.1.0',name='REM Engine',environment='client',
                      entrypoints={'client':['rem.client.ViewCommands']},
                      depends={'minecraft':'26.3','java':'>=25','fabric-command-api-v2':'*'},mixins=['rem.mixins.json'])
            (classes/'fabric.mod.json').write_text(json.dumps(data))
            (classes/'rem.mixins.json').write_text(json.dumps(dict(required=True,package='rem.client.mixin',
                client=['CameraMixin','InputMixin','LifecycleMixin','ModelMixin','ParticleGroupMixin','IrisMixin','CaptionMixin','LeavesMixin','SkyClockMixin','DirectorPlayerMixin','StartupMixin','LevelLoadingMixin'],injectors=dict(defaultRequire=1))))
            (classes/'rem-startup.png').write_bytes((root/'engine/startup.png').read_bytes())
            (classes/'rem-loading').mkdir()
            for asset in ('sky.png','piano.json'):
                (classes/'rem-loading'/asset).write_bytes((root/'engine/loading'/asset).read_bytes())
            sprites.generate(classes)
            stage.sounds(classes)
            atomic_jar(jdk,engine,classes)
        here=root/'engine'
        notices=out/'THIRD_PARTY_LICENSES.txt'
        if force or stale([notices],[here/'stage.py',here/'licenses',*(here/'licenses').glob('*.txt')]):
            notices.write_text(stage.licenses(),encoding='utf-8')
        shader=out/'REM-Stage.zip'
        if force or stale([shader],[here/'stage.py',*here.glob('*.glsl'),*(here/'shaders/rem-stage').rglob('*')]):
            stage.shader(shader)
        for config in configs:
            project=json.loads(config.read_text(encoding='utf-8'))
            jar=out/(project['id'].replace('_','-')+'.jar')
            inputs=[engine,config,Path(__file__),root/'engine/props.py',config.parent/'src',
                    *(config.parent/'src').rglob('*'),config.parent/'morph.json',config.parent,
                    config.parent.parent/'models',*(config.parent.parent/'models').rglob('*')]
            if not force and not stale([jar],inputs):
                continue
            song=Path(tmp)/project['id']
            compile_to(song,list((config.parent/'src').rglob('*.java')),os.pathsep+str(engine))
            (song/'fabric.mod.json').write_text(json.dumps(dict(schemaVersion=1,id=project['id'],
                version=project['version'],name=project['name'],environment='client',
                depends=dict(rem_engine='>=0.1.0'),entrypoints={'rem:project':[project['class']]})))
            props.bake(config.parent.parent/'models',song,project['id'])
            morph=config.parent/'morph.json'
            if morph.is_file():
                dest=song/'assets'/slug(config)/'morph.json'
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(morph.read_bytes())
            jar=out/(project['id'].replace('_','-')+'.jar')
            atomic_jar(jdk,jar,song)

def assets(config):
    work=config.parent
    project=json.loads(config.read_text(encoding='utf-8'))
    folder=out/'rem'/work.parent.name
    folder.mkdir(parents=True,exist_ok=True)
    score=json.loads(subprocess.check_output(['node',work/'export.cjs']))
    score['audioTracks']=project['tracks']
    score['trackNames']=project.get('trackNames',{})
    if post:=project.get('postAudio'):
        # 先从原始素材重建所有混音，再加旁白，避免重建时重复叠加。
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            clean=Path(tmp)/folder.name
            clean.mkdir()
            render_tracks(clean,project['tracks'],project.get('mixes',{}),project.get('losslessSources',[]))
            subprocess.run([sys.executable,root/post,clean],check=True)
            for track in project['tracks']:
                (clean/(track+'.pcm')).replace(folder/(track+'.pcm'))
    else:
        render_tracks(folder,project['tracks'],project.get('mixes',{}),project.get('losslessSources',[]))
    if score.get('lyrics'):
        import captions
        captions.bake(score)
    score=json.dumps(score,ensure_ascii=False,separators=(',',':')).encode()
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as temp:
        temp.write(score)
    Path(temp.name).replace(folder/'show.json')

def audio_sources(tracks,mixes):
    # 混音素材不必单独出现在播放器中，禁止混音递归引用。
    return (set(tracks).union(*mixes.values()))-mixes.keys()

def audio_file(folder, track, lossless):
    return folder/(track+('.flac' if track in lossless else '.mp3'))

def render_tracks(folder,tracks,mixes,lossless=()):
    sources=audio_sources(tracks,mixes)
    if not all(re.fullmatch(r'[a-zA-Z0-9_-]+',name) for name in sources.union(tracks)) or not mixes.keys()<=set(tracks):
        raise ValueError('请检查音轨标识和混音名称')
    for name,weights in mixes.items():
        if not weights or not weights.keys()<=sources or not all(
            type(v) in (int,float) and math.isfinite(v) and v>=0 for v in weights.values()
        ) or not any(weights.values()):
            raise ValueError(f'{name} 需要有效的源音轨和非负增益')
    for track in sources:
        source=audio_file(out/'assets'/folder.name,track,lossless)
        dest=folder/(track+'.pcm')
        if not dest.exists() or dest.stat().st_mtime<source.stat().st_mtime:
            subprocess.run(['ffmpeg','-v','error','-y','-i',source,'-f','s16le','-ac','2','-ar','48000',dest.with_suffix('.pcm.part')],check=True)
            dest.with_suffix('.pcm.part').replace(dest)

    # 在同一采样时间轴上混音，切轨和定位沿用单轨播放器。
    for name,weights in mixes.items():
        cmd=['ffmpeg','-v','error','-y']
        for track in weights:
            cmd+=['-f','s16le','-ar','48000','-ac','2','-i',folder/(track+'.pcm')]
        gains=' '.join(map(str,weights.values()))
        filters=(f"amix=inputs={len(weights)}:weights='{gains}':normalize=0:dropout_transition=0,"
                 "alimiter=limit=0.97:level=false:latency=true")
        dest=folder/(name+'.pcm')
        temp=dest.with_suffix('.pcm.part')
        subprocess.run(cmd+['-filter_complex',filters,'-f','s16le',temp],check=True)
        temp.replace(dest)

def sync_ide():
    env=discover()
    version,jdk,libs=env.version,env.jdk,env.libs
    scenes=[str(d.relative_to(root)) for p in projects() for d in [p.parent.parent/'scene'] if d.exists()]
    music=[str(d.relative_to(root)) for p in projects() for d in [p.parent.parent/'music'] if d.exists()]
    vscode = root / '.vscode'
    vscode.mkdir(exist_ok=True)
    settings_path = vscode / 'settings.json'
    settings = json.loads(settings_path.read_text(encoding='utf-8')) if settings_path.exists() else {}
    ide_libs = [p for p in libs if '-natives-' not in p.name]
    for pattern in ('iris-fabric-*.jar', 'fabric-api-*.jar'):
        for jar in sorted((version / 'mods').glob(pattern)):
            if jar not in ide_libs:
                ide_libs.append(jar)
    source_paths = [
        'core/src',
        'engine/src',
        'engine/render',
        'engine/test',
        *(str((p.parent / 'src').relative_to(root)) for p in projects()),
        *scenes,
        'experiments',
    ]
    settings.update({
        'python.defaultInterpreterPath': '${workspaceFolder}/.venv/'+('Scripts/python.exe' if os.name=='nt' else 'bin/python'),
        'python.analysis.extraPaths': [
            'engine',
            'studio',
            *scenes,
            *music,
        ],
        'java.configuration.runtimes': [
            {
                'name': 'JavaSE-25',
                'path': str(jdk.parent),
                'default': True,
            }
        ],
        'java.project.sourcePaths': source_paths,
        'java.project.outputPath': 'engine/out/ide-bin',
        'java.project.referencedLibraries': [str(p) for p in ide_libs],
    })
    settings_path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + '\n',encoding='utf-8')


def prepare(config, force=False, data_only=False, mod_only=False):
    info=project(config)
    name=slug(config)
    work=config.parent.parent
    folder=out/'rem'/name
    source=out/'assets'/name
    def stale(outputs, inputs):
        if force or not all(p.is_file() for p in outputs):
            return True
        limit=min(p.stat().st_mtime_ns for p in outputs)
        return any(p.exists() and p.stat().st_mtime_ns>limit for p in inputs)

    common=[config,Path(__file__),root/'.env',root/'engine/workspace.py']
    if not data_only:
        build([config],force=force)
    if mod_only:
        return
    inputs=common+list((work/'music').glob('*.py'))+list((work/'music/local').glob('*.mid'))
    inputs.extend((work/'music/lyrics').glob('*.ttml'))
    inputs.extend((work/'music/lyrics').glob('*.json'))
    inputs.extend((work/'music/local').glob('*.ttml'))
    inputs.extend((work/'music/local').glob('*.mp3'))
    inputs.extend((work/'music/local').glob('*.flac'))
    if info.get('postAudio'):
        inputs.extend((work/'music/local').rglob('*.wav'))
    inputs.append(root/'studio/ttml.py')
    inputs.extend((work/'music/local').glob('*.json'))
    inputs.extend((work/'scene').glob('*.zip'))
    command=info.get('prepare')
    if command:
        inputs.append(root/command[0])
    audio=[audio_file(source,t,info.get('losslessSources',[])) for t in audio_sources(info['tracks'],info.get('mixes',{}))]
    marker=source/'.prepared'
    for key in info.get('assetEnv',[]):
        path=configured(key)
        if path:
            inputs.append(path)
    signature=json.dumps([os.getenv(k) for k in info.get('assetEnv',[])])
    changed=not marker.exists() or marker.read_text(encoding='utf-8')!=signature
    if command and not data_only and (changed or not all(p.exists() for p in audio) or stale([marker],inputs)):
        print('准备素材',name,flush=True)
        venv=root/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        interpreter=venv if venv.is_file() and sys.prefix==sys.base_prefix else sys.executable
        subprocess.run([interpreter,root/command[0],*command[1:]],cwd=root,check=True)
        marker.write_text(signature,encoding='utf-8')
    files=[folder/'show.json',*(folder/(t+'.pcm') for t in info['tracks'])]
    deps=common+list(config.parent.glob('*.json'))+list(source.glob('*'))+list(config.parent.rglob('*.cjs'))+list(config.parent.rglob('*.js'))
    deps.extend((work/'assets').rglob('*.json'))
    deps+=list((root/'studio').glob('*.js'))+[root/'engine/captions.py']
    if data_only or not all(f.is_file() for f in files) or stale(files[:1],deps):
        print('更新演出数据',name,flush=True)
        assets(config)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('workspace',nargs='?')
    parser.add_argument('--list',action='store_true',help='列出作品')
    parser.add_argument('--all',action='store_true',help='构建全部已配置的作品')
    parser.add_argument('--data-only',action='store_true',help='使用现有素材，仅导出演出数据和更新过的音轨')
    parser.add_argument('--mod-only',action='store_true',help='仅增量构建作品模组，跳过素材和演出数据')
    parser.add_argument('--ide',action='store_true',help='更新 IDE 配置')
    args=parser.parse_args()
    if args.mod_only and args.data_only:
        parser.error('--mod-only 与 --data-only 不能并用')
    if args.list:
        list_projects()
    elif args.ide:
        sync_ide()
    else:
        if args.all and args.workspace:
            parser.error('不能同时选择单个作品和全部作品')
        for config in projects() if args.all else [select(args.workspace,interactive=True)]:
            prepare(config,data_only=args.data_only,mod_only=args.mod_only)
