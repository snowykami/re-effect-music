"""按 Midnight 毫秒谱生成独听候选，不覆盖演出谱。"""
from collections import defaultdict
from pathlib import Path
import mido

local = Path(__file__).parent / 'local'
source = mido.MidiFile(local / 'midnight-rough.mid')
assert source.ticks_per_beat == 1000
assert [e.tempo for e in source.tracks[0] if e.type == 'set_tempo'] == [1000000]
parts = defaultdict(list)
controls = []
for hand, track in enumerate(source.tracks[1:]):
    now = 0
    held = {}
    for e in track:
        now += e.time
        if e.type == 'note_on' and e.velocity:
            assert e.note not in held
            held[e.note] = (now, e.velocity)
        elif e.type in ('note_off', 'note_on'):
            start, velocity = held.pop(e.note)
            parts[hand].append((start, now, e.note, velocity))
        elif e.type in ('control_change', 'program_change'):
            controls.append((now, e))
    assert not held

# 同键同刻只发声一次。第一轨的零时长占位借用第二轨的实际音长。
shared = {(a, p) for a, b, p, _ in parts[0] if a == b}
held_notes = {(a,p): (a,b,p,v) for a,b,p,v in parts[1] if (a,p) in shared}
assert held_notes.keys() == shared
right = [held_notes[a,p] if a == b else (a,b,p,v) for a,b,p,v in parts[0]]
bass = [n for n in parts[1] if (n[0],n[2]) not in shared]

# 第一轨含分解和弦、八度加倍和内声。短距离滚奏取末音，连奏保留前音的起音。
# 100.395 秒的低音填充在长音下方，105.600 至 113.867 是连续琶音。
lead = []
for note in sorted(right, key=lambda x: (x[0], -x[2])):
    start = note[0]
    if start == 100395 or 105600 <= start < 113867:
        continue
    if lead and start == lead[-1][0]:
        continue
    while lead and start < lead[-1][1] and start-lead[-1][0] < 100:
        lead.pop()
    lead.append(note)
chosen = set(lead)
inner = [n for n in right if n not in chosen]
assert len(inner) + len(lead) + len(bass) + len(shared) == sum(map(len,parts.values()))
lead = [(a,min(b,lead[i+1][0]) if i+1<len(lead) else b,p,v)
        for i,(a,b,p,v) in enumerate(lead)]
assert all(b>a for a,b,_,_ in lead+inner+bass)
assert all(a[1] <= b[0] for a, b in zip(lead, lead[1:]))

def save(name, voices):
    out = mido.MidiFile(ticks_per_beat=1000)
    out.tracks.append(source.tracks[0])
    for channel, (label, notes) in enumerate(voices):
        track = out.add_track(label)
        # 原谱两手共用通道 0，踏板只写在第二轨。拆开后各声部沿用同一踏板。
        # 独听旋律时释放踏板，避免之前的音叠成和弦。
        events = [e for e in controls if name!='lead' or getattr(e[1],'control',None)!=64]
        for start, end, pitch, velocity in notes:
            events.append((start, mido.Message('note_on', note=pitch, velocity=velocity)))
            events.append((end, mido.Message('note_off', note=pitch, velocity=0)))
        prev = 0
        for t, e in sorted(events, key=lambda pair: pair[0]):
            track.append(e.copy(channel=channel, time=t-prev))
            prev = t
    out.save(local / (name + '.mid'))

voices = [('Lead candidate', lead), ('Inner and runs', inner), ('Piano II', bass)]
save('voices', voices)
save('lead', voices[:1])
save('backing', voices[1:])
save('piano-I', [('Piano I', parts[0])])
print([(label, len(notes)) for label, notes in voices])
