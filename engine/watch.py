"""保存后合并变动，串行生成素材、构建和发布。"""
import argparse, subprocess, sys, time
from pathlib import Path
from workspace import root, select, slug, project, out

MODEL=['skins','score','pianist','ensemble','booth','loose','props','star_art']
WORLD={'world','reverie','seabed','city','trees','halls','meadow','terraces','reef','shore','credit','piano_sets'}

def scan(work):
    paths=[root/'engine'/name for name in ('shaderpack.py','stage.py','sprites.py','props.py')]
    paths.extend((root/'engine').glob('*.glsl'))
    paths.extend((root/'engine/shaders').rglob('*'))
    paths.extend((root/'studio').glob('*.js'))
    for folder in ('mod','models','scene','music','assets'):
        paths.extend((work/folder).rglob('*'))
    files={}
    for p in paths:
        if p.suffix.lower() not in {'.java','.py','.js','.cjs','.json','.obj','.png','.mid','.ttml','.mp3','.flac','.wav','.glsl','.fsh','.vsh','.gsh'}:
            continue
        try:
            s=p.stat()
            files[p]=(s.st_mtime_ns,s.st_size,s.st_ino)
        except FileNotFoundError:
            pass
    return files

def rebuild(config,changed,world=None):
    work=config.parent.parent
    scene=work/'scene'
    def run(path,*args):
        subprocess.run([sys.executable,path,*args],cwd=root,check=True)
    def build(*flags):
        run(root/'engine/build.py',slug(config),*flags)
    scripts={p.stem for p in changed if p.parent==scene and p.suffix=='.py'}
    if 'props' in scripts:
        scripts.update(['score','pianist','ensemble','booth','loose'])
    if 'skins' in scripts:
        scripts.update(['pianist','ensemble','booth'])
    if 'pianist' in scripts:
        scripts.add('booth')
    music=any(work/'music' in p.parents for p in changed)
    if music:
        build()
        if any(p.suffix=='.mid' for p in changed):
            scripts.update(['score','pianist','ensemble','booth'])
    for name in MODEL:
        path=scene/(name+'.py')
        if name in scripts and path.exists():
            run(path)
    shader=any(p.suffix in ('.glsl','.fsh','.vsh','.gsh') or p.name in ('shaderpack.py','stage.py') or p==config for p in changed)
    info=project(config)
    if shader or work/info.get('moonMask','') in changed:
        build('--shader-only')
    if scripts.intersection(MODEL) or any(p==config or p.suffix in ('.js','.cjs','.json') and work/'models' not in p.parents for p in changed):
        build()
    elif any(p.suffix=='.java' or work/'models' in p.parents or p.parent==root/'engine' and p.name in ('sprites.py','props.py') for p in changed):
        build('--mod-only')
    if scripts.intersection(WORLD):
        if world is None:
            print('地图变化需使用 --isolated --watch 预览',flush=True)
        else:
            import world_delta
            folder,template,baseline=world
            run(scene/'world.py')
            current=world_delta.snapshot(template)
            while (folder/'blocks.json').exists():
                time.sleep(.2)
            world_delta.publish(folder,baseline,current)
            world[2]=current

def watch(config,folder=None):
    work=config.parent.parent
    world=None
    last=scan(work)
    hot=out/'rem'/slug(config)/'hot'
    hot.mkdir(parents=True,exist_ok=True)
    status=hot/'watch.status'
    status.write_text('ready')
    retry=set()
    if folder:
        import world_delta
        template=out/'maps'/project(config).get('map',slug(config))
        world=[folder,template,world_delta.snapshot(template)]
    print('正在监控',slug(config),flush=True)
    while True:
        time.sleep(.25)
        current=scan(work)
        if last==current:
            continue
        time.sleep(.2)
        if scan(work)!=current:
            continue
        changed={p for p in last.keys()|current.keys() if last.get(p)!=current.get(p)}
        last=current
        retry.update(changed)
        status.write_text('building')
        start=time.monotonic()
        try:
            rebuild(config,retry,world)
            retry.clear()
            status.write_text('ready')
            print(f'自动构建完成，用时 {time.monotonic()-start:.2f} 秒',flush=True)
        except (Exception,SystemExit) as error:
            status.write_text('failed')
            print('自动构建失败，修正并保存后重试',error,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('workspace')
    parser.add_argument('--world-dir',type=Path,help=argparse.SUPPRESS)
    args=parser.parse_args()
    try:
        watch(select(args.workspace),args.world_dir)
    except KeyboardInterrupt:
        pass
