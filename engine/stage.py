"""将 REM 原创着色器和单音采样写入分发资源。"""
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

here=Path(__file__).resolve().parent

def licenses():
    return '\n\n'.join(['BravuraText / EB Garamond Italic / Noto Sans CJK SC / JP — SIL OFL 1.1',
        *(file.stem+'\n'+file.read_text(encoding='utf-8') for file in sorted((here/'licenses').glob('*.txt')))])

def sounds(classes):
    import numpy as np
    assets=classes/'assets/rem_engine'
    (assets/'sounds').mkdir(exist_ok=True,parents=True)
    events={}
    for key in (36,60,84):
        name=f'pluck{key}'
        events[name]={'sounds':['rem_engine:'+name]}
        # 原创木质拨弦，三档采样分别覆盖上下各一个八度。
        t=np.arange(48000*3)/48000
        phase=2*np.pi*440*2**((key-69)/12)*t
        signal=sum(a*np.sin(phase*h)*np.exp(-t*(2.45+h*.98)) for h,a in
                   [(1,.62),(2,.22),(3,.105),(4.01,.061),(6.03,.034)])
        signal*=1-np.exp(-1300*t)
        subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','1',
                        '-i','-','-c:a','libvorbis','-q:a','4',assets/'sounds'/(name+'.ogg')],
                       input=signal.astype('<f4').tobytes(),check=True)
    (assets/'sounds.json').write_text(json.dumps(events))

PACK='REM-Stage.zip'
WATER_LIGHTS=''.join(f'uniform vec4 remLight{i};\nuniform vec4 remLightColor{i};\n' for i in range(16))
def water_glints(glow,pos,ray):
    terms=''
    for i in reversed(range(16)):
        call=f'{glow} += remGlint({pos},{ray},remLight{i},remLightColor{i});\n'
        terms=f'if (remLight{i}.w != 0.0) {{\n{call}{terms}}}\n'
    return terms

def water_waves(pos):
    terms=''
    for i in reversed(range(16)):
        call=f'remSlope += remWave({pos},remLight{i},remLightColor{i}.w);\n'
        terms=f'if (remLight{i}.w != 0.0) {{\n{call}{terms}}}\n'
    return 'vec2 remSlope = vec2(0.0);\n'+terms+'remSlope *= inversesqrt(1.0 + 120.0 * dot(remSlope,remSlope));\n'

def iris_config(name=PACK):
    return f'shaderPack={name}\nenableShaders=true\n'

def select_shader(game,name):
    profile=game/'config/iris.properties'
    lines=profile.read_text(encoding='utf-8').splitlines() if profile.exists() else []
    other=''.join(line+'\n' for line in lines if line.partition('=')[0].strip() not in ('shaderPack','enableShaders'))
    profile.write_text(other+iris_config(name),encoding='utf-8')

def moon_config(config, info):
    if 'moonMask' in info:
        return config.parent.parent/info['moonMask'], info['moonFade']

def sky_assets(z, moon):
    effect = (here/'aurora.glsl').read_bytes()
    if not moon:
        return effect, b''
    mask, (start, end) = moon
    z.write(mask, 'shaders/tex/remMoon.png')
    fade = f"#define REM_MOON_FADE {float(start)}, {float(end)}\n".encode()
    effect = fade + (here/'moon.glsl').read_bytes() + effect
    return effect, b'\nmoon=false\ncustomTexture.remMoonInk=tex/remMoon.png\n'

def scene_lights():
    lights = range(16)
    uniforms = "".join(f"uniform vec4 remLamp{i}, remTint{i}, remCone{i};\n" for i in lights)
    terms = ""
    for i in reversed(range(1, 16)):
        call = f"remSum += remDiffuse(remPos, remN, remLamp{i}, remTint{i}, remCone{i});\n"
        terms = f"if (remLamp{i}.w > 0.0) {{\n{call}{terms}}}\n"
    terms = "remSum += remDiffuse(remPos, remN, remLamp0, remTint0, remCone0);\n" + terms
    return uniforms + (here/'lighting.glsl').read_text(encoding='utf-8').replace('// LAMPS',terms)

def shader(dest, moon=None):
    src=here/'shaders/rem-stage'
    def read(file):
        return (src/file).read_text(encoding='utf-8')
    with ZipFile(dest,'w',ZIP_DEFLATED) as z:
        def put(name,text):
            z.writestr('shaders/'+name,text)
        effect, props = sky_assets(z, moon)
        put('shaders.properties','clouds=off\nparticles.ordering=after\nalphaTest.gbuffers_particles=off\nalphaTest.gbuffers_particles_translucent=off\n'+props.decode())
        put('block.properties','block.10001=minecraft:water\nblock.10002=minecraft:sea_lantern minecraft:ochre_froglight minecraft:lantern minecraft:end_rod minecraft:shroomlight\n')
        put('aurora.glsl',effect)
        put('lighting.glsl',scene_lights())
        put('water.glsl',(here/'water.glsl').read_text(encoding='utf-8'))
        put('sky.glsl',read('sky.glsl'))
        put('reflection.glsl',read('reflection.glsl'))
        for program in ('particles','particles_translucent'):
            for ext in ('vsh','gsh','fsh'):
                put('gbuffers_'+program+'.'+ext,read('particle.'+ext))
        for program,flag in [('textured',''),('textured_lit',''),('terrain','TERRAIN'),
                             ('entities','ENTITY'),('water','WATER')]:
            for ext in ('vsh','fsh'):
                text=read('scene.'+ext)
                if flag=='WATER':
                    text=text.replace('DRAWBUFFERS:0 ','DRAWBUFFERS:02 ')
                if flag:
                    text=text.replace('// PASS','#define '+flag)
                text=text.replace('// LIGHTS',WATER_LIGHTS)
                text=text.replace('// WAVES',water_waves('pos'))
                text=text.replace('// GLINTS',water_glints('glow','pos','ray'))
                put('gbuffers_'+program+'.'+ext,text)
        for program in ('deferred','composite','final'):
            put(program+'.vsh',read('screen.vsh'))
            put(program+'.fsh',read(program+'.fsh'))
