"""用本机 HMCL 的 26.3 库在独立临时世界拍摄全程地图。"""
import json
import sys
import shutil
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
returning = '--returning' in sys.argv
video = '--video' in sys.argv or returning
sys.path.insert(0,str(here.parents[1]/'engine'))
from runtime import discover
import shaderpack
env=discover()
base,version,jdk,meta,classpath=env.base,env.version,env.jdk,env.meta,env.cp
game = Path(tempfile.mkdtemp(prefix='rem-stage-'))
print('独立测试目录', game, flush=True)
classes = game/'classes'
for folder in ['mods','shaderpacks','config','classes']:
    (game/folder).mkdir(parents=True)
for path in (version/'mods').glob('*.jar'):
    if path.name.startswith(('iris-', 'sodium-', 'fabric-api-')):
        shutil.copy2(path,game/'mods'/path.name)
shaderpack.prepare(game,source=version/'shaderpacks'/shaderpack.BASE)
(game/'options.txt').write_text('version:5023\nonboardAccessibility:false\nfov:-0.525\npauseOnLostFocus:false\nrenderDistance:10\nsoundCategory_master:0.0\n')
(classes/'fabric.mod.json').write_text(json.dumps(dict(schemaVersion=1,id='remtest',version='1.0',
    environment='client',entrypoints={'client':['rem.Shot']})))
shutil.copytree(here.parents[1]/'engine/out/maps/Endless-Dreams', game/'saves/Midnight')
subprocess.run([jdk/'javac','-proc:none','-cp',classpath,'-d',classes,here/'Shot.java',here/'Aurora.java'], check=True)
subprocess.run([jdk/'jar','cf',game/'mods/shot.jar','-C',classes,'.'], check=True)
with (game/'capture.log').open('w') as log:
    subprocess.run([jdk/'java','-Drem.isolatedCapture=true',f'-Drem.video={str(video).lower()}',f'-Drem.returning={str(returning).lower()}',*(['-XstartOnFirstThread'] if sys.platform=='darwin' else []),'-Xmx3G','-cp',classpath,
        meta['mainClass'],'--username','REMPreview','--version','26.3','--gameDir',game,'--assetsDir',base/'assets',
        '--assetIndex',meta['assets'],'--accessToken','0','--width','960' if video else '1280','--height','540' if video else '720'],
        cwd=game,stdout=log,stderr=subprocess.STDOUT,timeout=360 if video else 180,check=True)
log = (game/'capture.log').read_text()
images = sorted((game/'screenshots').glob('*.png'))
complete = 'REM capture complete' in log if video else len(images)==8
if not complete or f'Using shaderpack: {shaderpack.PACK}' not in log or 'disabling shaders' in log:
    raise RuntimeError(f'实拍未完成，检查 {game}/capture.log')
public = here.parent/'remotion/public'
public.mkdir(exist_ok=True)
if video:
    shutil.copyfile(game/'lake.mp4', public/('returning-bsl.mp4' if returning else 'midnight-bsl.mp4'))
else:
    for name, shot in zip(['front','side','bridge','river','rain','islands','twins','returning'], images):
        shutil.copyfile(shot, public/f'midnight-{name}.png')
shutil.rmtree(game, ignore_errors=True)
