"""从同一条 MIDI 曲线输出两段 26.3 单人粒子预演。"""
import json
import subprocess
import zipfile
from pathlib import Path
import mido

here = Path(__file__).resolve().parent
local = here.parent / 'works/endless-dreams/music/local'
notes = []
for i, track in enumerate(mido.MidiFile(local/'midnight-rough.mid').tracks[1:]):
    ms = 0
    for e in track:
        ms += e.time
        if e.type == 'note_on' and e.velocity:
            notes.append([ms / 1000, e.note, i])

# 每 0.05 秒采样随行机位附近的可见点，降低原版粒子的密度。
sampler = """
const {distance,tracks,ribbon}=require('./motion.js')(JSON.parse(require('fs').readFileSync(0,'utf8')))
const result={}
for(const [name,begin,twist] of [['arc',82,0],['helix',168,1]]){
 result[name]=Array.from({length:240},(_,frame)=>{
  const z=distance(begin+frame/20),dots=[]
  for(const [i,seq] of tracks.entries()){
   for(let j=1;j<seq.length;j++){
    const a=seq[j-1],b=seq[j]
    if(a.z>z+36||b.z<z-5||a.z===b.z)continue
    const steps=Math.ceil((b.z-a.z)*2)
    for(let k=0;k<steps;k++){
     const [x,y,d]=ribbon(a,b,k/steps,z,i,twist)
     if(d>=-5&&d<36)dots.push([i,x,y-3*twist,d+11])
    }
   }
  }
  return dots
 })
}
console.log(JSON.stringify(result))
"""
frames = json.loads(subprocess.check_output(['node','-e',sampler],cwd=here,input=json.dumps(notes).encode()))
colors = ['[0.12,0.96,1.0]', '[1.0,0.55,0.13]']
with zipfile.ZipFile(local/'rem-flight-26.3.zip','w',zipfile.ZIP_DEFLATED) as pack:
    def function(name, lines):
        pack.writestr(f'data/rem/function/{name}.mcfunction','\n'.join(lines)+'\n')

    pack.writestr('pack.mcmeta',json.dumps({'pack':dict(min_format=121,max_format=121,description='REM / Midnight flight')}))
    # 单人测试世界。分数只记录主动调用者的帧号，结束时清掉。
    pack.writestr('data/minecraft/tags/function/tick.json',json.dumps({'values':['rem:tick']}))
    function('stop',['scoreboard players reset @s rem_flight'])
    for offset,name in enumerate(frames):
        function(name,['scoreboard objectives add rem_flight dummy',
                       f'scoreboard players set @s rem_flight {offset*1000}'])
    tick=[]
    for offset,(name,clip) in enumerate(frames.items()):
        begin=offset*1000
        tick.append(f'execute as @a[scores={{rem_flight={begin}..{begin+239}}}] at @s run function rem:step/{name}')
        dispatch=[]
        for i,dots in enumerate(clip):
            assert 0 < len(dots) < 400
            dispatch.append(f'execute if score @s rem_flight matches {begin+i} run function rem:frames/{name}/{i}')
            function(f'frames/{name}/{i}',[
                f'particle minecraft:dust{{color:{colors[c]},scale:0.8}} ~{x:.2f} ~{y:.2f} ~{z:.2f} 0 0 0 0 1 force @s'
                for c,x,y,z in dots])
        dispatch.extend(['scoreboard players add @s rem_flight 1',
                         f'execute if score @s rem_flight matches {begin+240} run function rem:stop'])
        function('step/'+name,dispatch)
    function('tick',tick)
print({name:sum(map(len,clip)) for name,clip in frames.items()})
