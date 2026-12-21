"""Midnight 录音首尾的毫秒映射。中间保留原时间。"""
from io import BytesIO
import mido
import numpy as np

ANCHORS = [(0,0),(6340,9720),(6830,10170),(10260,12260),(13200,14710),(17120,17120)]
# 尾奏按原曲下行旋律、低音换和弦和末音分别校准，保留最后一个和弦的门长。
ENDING = [(223463,223463),(228363,227800),(228689,228100),(229016,228455),
          (229343,228770),(229669,229020),(230159,229450),(230649,229845),
          (230976,230260),(231956,232230),(232283,233035)]
FIRST = {(6469,66):9720, (6340,58):9790, (6401,61):9840, (6340,80):9800}

def aligned_ms(ms, pitch=None):
    if ms >= ENDING[-1][0]:
        return ms + ENDING[-1][1] - ENDING[-1][0]
    if ms > ENDING[0][0]:
        return round(float(np.interp(ms,*zip(*ENDING))))
    if ms >= 17120:
        return ms
    if (ms,pitch) in FIRST:
        return FIRST[ms,pitch]
    return round(float(np.interp(ms,*zip(*ANCHORS))))

def align(source, dest):
    score=mido.MidiFile(source)
    if score.ticks_per_beat!=1000 or [e.tempo for e in score.tracks[0] if e.type=='set_tempo']!=[1000000]:
        raise ValueError('前奏校准需要毫秒谱')
    for track in score.tracks[1:]:
        events=[]
        ms=0
        for e in track:
            ms+=e.time
            pitch=e.note if e.type=='note_on' and e.velocity else None
            events.append((aligned_ms(ms,pitch),e))
        prev=0
        for i,(t,e) in enumerate(sorted(events,key=lambda pair:pair[0])):
            track[i]=e.copy(time=t-prev)
            prev=t
    buf=BytesIO()
    score.save(file=buf)
    if not dest.exists() or dest.read_bytes()!=buf.getvalue():
        dest.write_bytes(buf.getvalue())
    return dest
