"""打包本地试听页，音频仅写入作品的忽略目录。"""
import shutil, re, sqlite3
import base64, gzip, io, json, subprocess, sys, tempfile, zipfile
from pathlib import Path
import mido, nbtlib, numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'engine'))
from workspace import configured, music_file
song = here.parent / 'works/endless-dreams'
local = song / 'music/local'
mc = "--mc" in sys.argv
studio = "--studio" in sys.argv
args = [arg for arg in sys.argv[1:] if arg not in ("--studio","--mc")]
audio = Path(args[0]) if args else configured('REM_ENDLESS_DREAMS_AUDIO') or Path.home()/'Music/DecryptedMusic/守夜人 - Endless Dreams (Midnight Ver.).mp3'
if not audio.is_file():
    raise SystemExit('请在 .env 中设置 REM_ENDLESS_DREAMS_AUDIO 指向本地原曲 MP3')
midi = local/'midnight-rough.mid'
piano = local/'midnight-piano.mp3'
font = Path(args[1]) if len(args)>1 else music_file('REM_SOUNDFONT')
# 保留谱头静音，使钢琴首音和画面共享原唱时间轴。
def render_piano(midi, piano):
    if piano.exists() and piano.stat().st_mtime >= max(midi.stat().st_mtime, font.stat().st_mtime):
        return
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp)/'piano.wav'
        subprocess.run(['fluidsynth','-ni','-F',wav,font,midi],check=True)
        subprocess.run(['ffmpeg','-v','error','-y','-i',wav,'-af',
                        'volume=25dB,alimiter=limit=0.88:level=false:latency=true,apad,atrim=end=242.798',
                        '-ar','44100','-b:a','192k',piano],check=True)
if mc:
    sys.path.insert(0,str(song/'music'))
    from alignment import align, aligned_ms
    piano=local/'midnight-aligned.mp3'
    render_piano(align(midi,local/'midnight-aligned.mid'),piano)
else:
    render_piano(midi,piano)
with zipfile.ZipFile(song/'scene/midnight-stage.zip') as z:
    stage = nbtlib.File.parse(io.BytesIO(gzip.decompress(z.read('data/rem/structure/midnight.nbt'))))
blocks = [[*map(int,b['pos']),int(b['state'])] for b in stage['blocks']]
notes, marks = [], []
for i, tr in enumerate(mido.MidiFile(midi).tracks):
    ms = 0
    for event in tr:
        ms += event.time
        if event.type == 'marker':
            marks.append(ms/1000)
        if event.type == 'note_on' and event.velocity:
            notes.append([ms/1000,event.note,i-1])
if studio or mc:
    ttml = song/'music/lyrics/1911225302.ttml'
    if not ttml.exists():
        ttml = local/ttml.name
    if ttml.exists():
        from ttml import read_ttml
        lyrics, translations = read_ttml(ttml)
        marks = [line[0]['start']/1000 for line in lyrics]
    else:
        # 只读本曲缓存，首次提取后可脱离博客工作区重建。
        yrc = local/'midnight.yrc'
        db = here.parent.parent/'neo-blog/data/data.db'
        if not yrc.exists() and db.exists():
            with sqlite3.connect(db.as_uri()+'?mode=ro', uri=True) as con:
                row = con.execute("SELECT data FROM lyric_caches WHERE song_id=?", (1911225302,)).fetchone()
                if row:
                    yrc.write_text(json.loads(row[0])['ncm']['yrc']['lyric'])
        lyrics = []
        if yrc.exists():
            for line in yrc.read_text(encoding='utf-8').splitlines():
                if not re.match(r'^\[\d+,\d+\]', line):
                    continue
                words = []
                for t, length, text in re.findall(r'\((\d+),(\d+),\d+\)(.*?)(?=\(\d+,\d+,\d+\)|$)', line):
                    end = int(t)+int(length)
                    # 本曲英文缩写和标点可能单独计时，按空格还原完整单词。
                    if words and not words[-1]['text'].endswith(' '):
                        words[-1].update(text=words[-1]['text']+text, end=end)
                    else:
                        words.append(dict(text=text, start=int(t), end=end))
                if words:
                    lyrics.append(words)
        if not lyrics:
            print('缺少逐词歌词，预览将隐藏歌词。可提供 music/local/midnight.yrc')
        zh = local/'midnight.zh-CN.json'
        translations = json.loads(zh.read_text(encoding='utf-8')) if zh.exists() else {}
    voices = song/'music/voices.py'
    if any(not path.exists() or path.stat().st_mtime < max(voices.stat().st_mtime, midi.stat().st_mtime)
           for path in (local/f'{stem}.mid' for stem in ('voices','lead','backing'))):
        subprocess.run([sys.executable, voices], check=True)
    def stem_midi(stem):
        raw=local/f'{stem}.mid'
        return align(raw,local/f'{stem}-aligned.mid') if mc else raw
    roles = []
    for role, track in zip((0, 2, 1), mido.MidiFile(stem_midi('voices')).tracks[1:], strict=True):
        ms = 0
        held = {}
        for e in track:
            ms += e.time
            if e.type == 'note_on' and e.velocity:
                held[e.note] = [ms/1000,e.note,role]
                roles.append(held[e.note])
            elif e.type == 'note_off':
                held.pop(e.note).append(ms/1000)
        assert not held
    # 仅提供渲染所需文件，避免把整个本地曲库暴露为静态资源。
    root = here/'remotion'
    assets = here.parent/'engine/out/assets'/song.name if mc else root/'public'
    assets.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(audio,assets/'original.mp3')
    shutil.copyfile(piano,assets/'piano.mp3')
    for stem in ('lead','backing'):
        render_piano(stem_midi(stem), assets/f'{stem}.mp3')
    if mc:
        # 保留原谱的相对节拍。TTML 独立计时，不能用音节拉伸钢琴和伴奏。
        sys.path.insert(0, str(song/'music'))
        from notation import piano_values
        # 首组和弦改变了发音次序，先按原谱匹配时值，再转换索引。
        values = {(aligned_ms(round(t*1000),n)/1000,n):v
                  for (t,n),v in piano_values(local, notes).items()}
        for row in roles:
            if row[0] < 77 or row[0] >= 196:
                row.append(values[row[0], row[1]])
        (assets/'scene.json').write_text(json.dumps(dict(blocks=blocks,notes=roles,lyrics=lyrics,translations=translations)))
        sys.exit(0)
    # 原唱、歌词 和镜头使用原时间。录音版的乐句锚点只变换钢琴和音符事件。
    sync = 'ttml-sync.json' if ttml.exists() else 'vocal-sync.json'
    anchors = np.array(json.loads((song/'music'/sync).read_text()))
    assert (np.diff(anchors,axis=0)>0).all()
    def vocal_ms(ms):
        return round(float(np.interp(ms,*anchors.T))) if ms<=anchors[-1,0] else ms
    vocal_notes = [[vocal_ms(round(a*1000))/1000,n,r,vocal_ms(round(b*1000))/1000]
                   for a,n,r,b in roles]
    assert all(b>a for a,_,_,b in vocal_notes)
    for stem, source in [('piano',midi),('lead',local/'lead.mid'),('backing',local/'backing.mid')]:
        score = mido.MidiFile(source)
        assert score.ticks_per_beat==1000
        for track in score.tracks[1:]:
            before = after = 0
            for event in track:
                before += event.time
                target = vocal_ms(before)
                event.time = target-after
                after = target
        output = local/f'vocal-{stem}.mid'
        buf = io.BytesIO()
        score.save(file=buf)
        if not output.exists() or output.read_bytes()!=buf.getvalue():
            output.write_bytes(buf.getvalue())
        render_piano(output, assets/f'vocal-{stem}.mp3')
    (root/'src/scene.json').write_text(json.dumps(dict(sections=json.loads((song/"mod/project.json").read_text())["sections"],blocks=blocks,notes=roles,vocalNotes=vocal_notes,marks=marks,lyrics=lyrics,translations=translations)))
    sys.exit(0)

pcm = subprocess.check_output(['ffmpeg','-v','error','-i',str(audio),'-ac','1','-ar','4000','-f','f32le','-'])
samples = np.frombuffer(pcm, dtype='<f4')
wave = [round(float(np.abs(a).mean())**.55, 3) for a in np.array_split(samples, 2400)]
data = dict(wave=wave,blocks=blocks,notes=notes,marks=marks)
def build(name, score, scene, space):
    html = (here/'index.html').read_text()
    script = (here/'editor.js').read_text()
    score_code = (here/score).read_text()
    if name == 'show':
        score_code += 'const initial=flightKeys(frame)\n'
    script = script.replace('/*keyboard*/', score_code)
    script = script.replace('/*keyboard-scene*/', (here/scene).read_text())
    script = (here/'camera-track.js').read_text()+script
    script = 'const cameraSpace='+json.dumps(space)+';'+script
    if name=='show':
        script=(here/'motion.js').read_text()+(here/'world.js').read_text()+(here/'stage.js').read_text()+script
        html=html.replace('琴台预演','随行机位').replace('运镜台','全曲演出').replace('前进 Z','相对 Z')
    for key, value in [('THREE_LIB',(here/'node_modules/three/build/three.min.js').read_text()),
                       ('SCENE_DATA',json.dumps(data)),('APP_CODE',script),
                       ('SOUND_DATA',base64.b64encode(audio.read_bytes()).decode()),
                       ('PIANO_DATA',base64.b64encode(piano.read_bytes()).decode())]:
        html = html.replace('/*'+key+'*/',value)
    (local/(name+'.html')).write_text(html)

build('camera','keyboard.js','keyboard-scene.js','琴键 Z=0..5，环心 [0,13,38]，X=0 是中线。')
build('show','score.js','performance.js','机位和目标均是相对随行原点的坐标，+Z 为前进方向。0–38 秒及 205 秒以后琴键 Z=0..6，副歌沿 Z 轴飞行，110 秒落雨中心 [0,4,13]，125–151 秒折线头部 Z=6。')
