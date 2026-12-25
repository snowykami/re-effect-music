"""在独立客户端测试本机构建的离线包，失败时保留日志与截图，通过后回收临时目录。"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from zipfile import ZipFile
from build import compile_to, root
from runtime import discover

def smoke(pack):
    env=discover()
    game=Path(tempfile.mkdtemp(prefix='rem-pack-')).resolve()
    print(game,flush=True)
    with ZipFile(pack) as z:
        for name in z.namelist():
            if name.startswith('overrides/') and not name.endswith('/'):
                path=(game/name[10:]).resolve()
                if not path.is_relative_to(game):
                    raise ValueError(name)
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(z.read(name))
    save,=(game/'saves').iterdir()
    classes=game/'probe-classes'
    compile_to(classes,[root/'engine/test/rem/client/PackProbe.java'],os.pathsep+str(game/'mods/rem-engine.jar'))
    (classes/'fabric.mod.json').write_text(json.dumps(dict(schemaVersion=1,id='rem_pack_test',
        version='1.0',environment='client',entrypoints={'client':['rem.client.PackProbe']})))
    subprocess.run([env.jdk/'jar','cf',game/'mods/probe.jar','-C',classes,'.'],check=True)
    log=game/'pack.log'
    with log.open('w') as f:
        subprocess.run([env.jdk/'java',*(['-XstartOnFirstThread'] if sys.platform=='darwin' else []),
            '-Xmx3G',f'-Drem.save={save.name}','-cp',env.cp,env.meta['mainClass'],'--username','REMPreview',
            '--version','26.3','--gameDir',game,'--assetsDir',env.base/'assets','--assetIndex',env.meta['assets'],
            '--accessToken','0','--width','960','--height','540'],cwd=game,stdout=f,stderr=subprocess.STDOUT,timeout=180,check=True)
    import nbtlib
    options=dict(row.split(':',1) for row in (game/'options.txt').read_text(encoding='utf-8').splitlines() if ':' in row)
    for category in ('music','weather','ambient','master'):
        if float(options['soundCategory_'+category])!=(1 if category=='master' else 0):
            raise AssertionError(category)
    rules=nbtlib.load(save/'data/minecraft/game_rules.dat')['data']
    for name in ('spawn_mobs','spawn_monsters','spawn_patrols','spawn_phantoms','spawn_wandering_traders',
                 'spawn_wardens','spawner_blocks_work','raids','advance_weather','random_tick_speed'):
        if rules['minecraft:'+name]!=0:
            raise AssertionError(name)
    report=log.read_text(encoding='utf-8',errors='replace')
    if (game/'shaderpacks/REM-Stage.zip').exists() and 'Using shaderpack: REM-Stage.zip' not in report:
        raise RuntimeError(log)
    if 'REM pack passed' not in report or 'disabling shaders' in report or 'unknown soundEvent: rem_engine' in report:
        raise RuntimeError(log)
    shutil.rmtree(game, ignore_errors=True)

if __name__=='__main__':
    smoke(sys.argv[1])
