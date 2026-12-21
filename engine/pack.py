"""只从作品模板和已构建的演出资源组装观众包，绝不复制开发实例。"""
import argparse
import hashlib
import io
import json
import re
import subprocess
import tempfile
import sys
import urllib.request
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile

import build
import captions
import stage
from runtime import discover
from workspace import out, project, root, select, slug

def encode(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()

def parse_tracks(info, value):
    if value is None:
        tracks=[t for t in info.get('packTracks',[]) if t not in ('original','mix')
                and 'original' not in info.get('mixes',{}).get(t,{})]
    else:
        tracks=[] if value=='none' else [t.strip() for t in value.split(',')]
    for t in tracks:
        if not re.fullmatch('[a-zA-Z0-9_-]+',t) or t in ('note','midi') or t not in info['tracks']:
            raise ValueError(f'无效音轨 {t}，可选 {", ".join(info["tracks"])} 或 none')
    return list(dict.fromkeys(tracks))

def modrinth(jar):
    raw=jar.read_bytes()
    hashes={alg:hashlib.new(alg,raw).hexdigest() for alg in ('sha1','sha512')}
    request=urllib.request.Request('https://api.modrinth.com/v2/version_file/'+hashes['sha1']+'?algorithm=sha1',
                                   headers={'User-Agent':'Snowykami/re-effect-music/0.1'})
    with urllib.request.urlopen(request,timeout=20) as response:
        version=json.load(response)
    for f in version['files']:
        if all(f['hashes'].get(k)==v for k,v in hashes.items()) and f['url'].startswith('https://cdn.modrinth.com/'):
            return dict(path='mods/'+jar.name,hashes=hashes,fileSize=len(raw),downloads=[f['url']],
                        env=dict(client='required',server='unsupported'))
    raise ValueError(f'无法确认官方文件 {jar.name}，请检查版本或使用 --offline')

def performance(score,midi=None):
    velocities={}
    pedal=[]
    if midi:
        import mido
        seconds=0.
        for msg in mido.MidiFile(midi):
            seconds+=msg.time
            if msg.type=='note_on' and msg.velocity:
                velocities[round(seconds,3),msg.note]=msg.velocity
            if msg.type=='control_change' and msg.control==64:
                pedal.append((round(seconds,4),msg.value))

    events=[]
    for row in score.get('notes',[]):
        start,pitch,_,end=row[:4]
        if not (0<=pitch<=127 and 0<=start<end):
            raise ValueError('演出音符的音高或时长无效')
        velocity=velocities.get((round(start,3),pitch),int(row[5]) if len(row)>5 else 86)
        if not 1<=velocity<=127:
            raise ValueError('音符力度应在 1 到 127 之间')
        events.extend([[start,int(pitch),velocity],[end,int(pitch),0]])
    for time,value in score.get('pedal',pedal):
        events.append([time,-1,int(value)])
    if not score.get('notes'):
        raise ValueError('单音模式需要 show.json 的 notes 事件')
    return sorted(events)

def audience_rules(path):
    # 仅调整包内副本，保留作品的其他规则和已放置的展示实体。
    import gzip
    import nbtlib
    rules=nbtlib.load(path) if path.exists() else nbtlib.File({'DataVersion':nbtlib.Int(5023)})
    data=rules.setdefault('data',nbtlib.Compound())
    for name in ('spawn_mobs','spawn_monsters','spawn_patrols','spawn_phantoms',
                 'spawn_wandering_traders','spawn_wardens','spawner_blocks_work','raids',
                 'advance_weather','send_command_feedback'):
        data['minecraft:'+name]=nbtlib.Byte(0)
    data['minecraft:random_tick_speed']=nbtlib.Int(0)
    buf=io.BytesIO()
    rules.write(buf)
    return gzip.compress(buf.getvalue(),mtime=0)

def add_world(z,template,save):
    if not (template/'level.dat').is_file():
        raise ValueError(f'请先生成作品地图 {template}')
    rules=Path('data/minecraft/game_rules.dat')
    for path in sorted(template.rglob('*')):
        rel=path.relative_to(template)
        if not path.is_file() or any(part.startswith('.') for part in rel.parts):
            continue
        if rel.parts[0] not in ('level.dat','dimensions','data','datapacks','region','entities','poi','icon.png'):
            continue
        if path.is_symlink() or not path.resolve().is_relative_to(template.resolve()):
            raise ValueError(f'存档模板含外部链接 {rel}')
        if path.name in ('session.lock','level.dat_old') or path.suffix in ('.log','.pcm','.mp3','.ogg','.wav'):
            continue
        if rel!=rules:
            z.write(path,f'overrides/saves/{save}/{rel.as_posix()}')
    z.writestr(f'overrides/saves/{save}/{rules.as_posix()}',audience_rules(template/rules))

def pack(args):
    config=select(args.work,interactive=True)
    info=project(config)
    work=slug(config)
    tracks=parse_tracks(info,args.tracks)
    mode=info.get('defaultAudioMode','note')
    if mode not in ('note','midi'):
        raise ValueError('defaultAudioMode 只能为 note 或 midi')
    shader=args.shader or ('none' if args.mods=='minimal' else 'rem-stage')
    if shader!='none' and args.mods=='minimal':
        raise ValueError('启用光影请选择 --mods visual')
    visual=args.mods=='visual'
    offline=args.offline or args.format=='mcbbs'
    version=info['version']
    if not re.fullmatch(r'[\w.+-]+',version):
        raise ValueError('作品版本号无效')
    extra='-'+'-'.join(tracks) if tracks else ''
    if visual and shader!='rem-stage':
        extra+='-no-shader' if shader=='none' else '-custom'
    dest=args.out/f"{work}-{version}-{args.mods}-{'offline' if offline else 'online'}{extra}.{'mrpack' if args.format=='mrpack' else 'zip'}"
    args.out.mkdir(parents=True,exist_ok=True)
    data=out/'rem'/work
    template=out/'maps'/info.get('map',work)
    save=info.get('save',work)
    jars=[out/'rem-engine.jar',out/(info['id'].replace('_','-')+'.jar')]
    if not (data/'show.json').exists() or any(not (data/(t+'.pcm')).exists() for t in tracks):
        build.prepare(config)
    sources=[config,root/'engine/stage.py',root/'engine/sprites.py',root/'engine/build.py']
    for src in (root/'engine/src',root/'core/src',config.parent/'src'):
        sources.extend(src.rglob('*.java'))
    if max(f.stat().st_mtime_ns for f in sources)>min(j.stat().st_mtime_ns if j.exists() else 0 for j in jars):
        build.build([config])
    generator=config.parent.parent/'scene/world.py'
    if not (template/'level.dat').exists() and generator.is_file():
        subprocess.run([sys.executable,generator],cwd=root,check=True)
    score=json.loads(subprocess.check_output(['node',config.parent/'export.cjs']))
    score['trackNames']=info.get('trackNames',{})
    lyrics=score.pop('lyrics',[])
    translations=score.pop('translations',{})
    notices=['REM · '+info['name'],stage.licenses()]
    if lyrics:
        score['captions']=captions.render(lyrics,translations,public=True,japanese=score.pop("japanese",{}))
    modes=[mode,'midi' if mode=='note' else 'note']
    score['audioTracks']=list(dict.fromkeys(tracks+modes+['original']))
    score.setdefault('trackNames',{}).update(note='音符盒',midi='MIDI 合成',original='原唱')
    events=performance(score,config.parent.parent/info['performanceMidi'] if info.get('performanceMidi') else None)
    files=[]
    loader='0.20.1'
    if visual:
        env=discover()
        loader=next((p.stem.removeprefix('fabric-loader-') for p in env.libs if p.name.startswith('fabric-loader-')),None)
        if not loader:
            raise ValueError('找不到 Fabric Loader 版本')
        for pattern in ('fabric-api-*','sodium-fabric-*','iris-fabric-*'):
            found=list((env.version/'mods').glob(pattern+'.jar'))
            if len(found)!=1:
                raise ValueError(f'实例中需要一个匹配 {pattern} 的运行模组')
            jar=found[0]
            with ZipFile(jar) as mod:
                meta=json.loads(mod.read('fabric.mod.json'))
                notices.append(f"{jar.name} — {meta.get('license','见模组说明')}\n{meta.get('contact',{}).get('sources','')}")
            if offline:
                jars.append(jar)
            else:
                files.append(modrinth(jar))
    manifest=dict(formatVersion=1,game='minecraft',versionId=version,name=info['name'],
                  summary='进存档后按 I 打开导演面板，空格播放',files=files,
                  dependencies={'minecraft':'26.3','fabric-loader':loader})
    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        folder=Path(tmp)
        archive=folder/'pack.zip'
        with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
            def put(name,value):
                z.writestr('overrides/'+name,value)
            for jar in jars:
                z.write(jar,'overrides/mods/'+jar.name)
            add_world(z,template,save)
            resources=''
            if not visual:
                # 纯 Loader 缺少 Fabric 的模组资源发现，显式启用原版资源包。
                buffer=io.BytesIO()
                with ZipFile(jars[0]) as engine, ZipFile(buffer,'w',ZIP_DEFLATED) as assets:
                    assets.writestr('pack.mcmeta',encode(dict(pack=dict(description='REM 演出资源',
                        min_format=[97,1],max_format=[97,1]))))
                    for name in engine.namelist():
                        if name.startswith('assets/') and not name.endswith('/'):
                            assets.writestr(name,engine.read(name))
                put('resourcepacks/REM.zip',buffer.getvalue())
                resources='resourcePacks:["file/REM.zip"]\n'
            put('options.txt',f'version:5023\nlang:zh_cn\ngraphicsPreset:"custom"\ntutorialStep:none\nonboardAccessibility:false\npauseOnLostFocus:false\n'
                'soundCategory_music:0.0\nsoundCategory_ambient:0.0\nsoundCategory_weather:0.0\n'
                f'musicToast:"never"\nrenderDistance:{args.view_distance}\n{resources}')
            put('THIRD_PARTY_LICENSES.txt','\n\n'.join(notices))
            if shader!='none':
                if shader=='rem-stage':
                    path=folder/stage.PACK
                    stage.shader(path)
                else:
                    path=Path(shader)
                    with ZipFile(path) as custom:
                        if not any(n.startswith('shaders/') for n in custom.namelist()):
                            raise ValueError('自选光影压缩包缺少 shaders 目录')
                z.write(path,'overrides/shaderpacks/'+path.name)
                put('config/iris.properties',stage.iris_config(path.name))
            prefix='rem/'+work+'/'
            put(prefix+'show.json',encode(score))
            put(prefix+'performance.json',encode(events))
            put(prefix+'README.txt','进入单人存档，按 I 打开导演面板，空格播放，M 切换音轨，H 查看帮助。\n'
                '可将自备的 original.ogg（Vorbis）或 original.wav 放在此目录，按 X 后再按 I 刷新。\n'
                '音符盒需要开启游戏主音量。MIDI 可在此目录放置 instrument.sf2。\n')
            for track in tracks:
                ogg=folder/(track+'.ogg')
                subprocess.run(['ffmpeg','-v','error','-f','s16le','-ar','48000','-ac','2',
                    '-i',data/(track+'.pcm'),'-c:a','libvorbis','-b:a','176k',ogg],check=True)
                z.write(ogg,'overrides/'+prefix+ogg.name)
            if args.format=='mrpack':
                z.writestr('modrinth.index.json',encode(manifest))
            else:
                entries=[dict(type='addon',path=n[10:],hash=hashlib.sha1(z.read(n)).hexdigest(),force=True)
                         for n in z.namelist()]
                z.writestr('mcbbs.packmeta',encode(dict(manifestType='minecraftModpack',manifestVersion=2,
                    name=info['name'],version=version,author=info.get('author','REM'),files=entries,
                    addons=[dict(id='game',version='26.3'),dict(id='fabric',version=loader)])))
        with ZipFile(archive) as z:
            if z.testzip():
                raise ValueError('整合包校验失败')
        archive.replace(dest)
    print(f'整合包已生成 {dest}（{dest.stat().st_size/1048576:.2f} MiB）')
    return dest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',help='作品目录名')
    parser.add_argument('--offline',action='store_true',help='内置第三方运行模组')
    parser.add_argument('--format',choices=['mrpack','mcbbs'],default='mrpack')
    parser.add_argument('--mods',choices=['visual','minimal'],default='visual')
    parser.add_argument('--shader',help='rem-stage、none 或自选光影 ZIP 路径')
    parser.add_argument('--tracks',help='none 或逗号分隔的音轨名')
    parser.add_argument('--view-distance',type=int,default=18,choices=range(2,33),metavar='2-32')
    parser.add_argument('--out',type=Path,default=out/'packs')
    try:
        pack(parser.parse_args())
    except (OSError,ValueError,BadZipFile,subprocess.CalledProcessError) as error:
        parser.error(str(error))

if __name__=='__main__':
    main()
