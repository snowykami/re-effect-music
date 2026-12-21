"""按 Kivo 原谱的 480 PPQ 还原琴台音符，不使用重定时或分声部后的松键。"""
import mido


def piano_values(local, aligned):
    source = mido.MidiFile(local/'kivo.mid')
    if source.ticks_per_beat != 480:
        raise ValueError('原谱分辨率已变，请重新核对时值')
    events = []
    for track in source.tracks:
        tick, held = 0, {}
        for e in track:
            tick += e.time
            if e.type == 'note_on' and e.velocity:
                held[e.note] = tick
            elif e.type in ('note_on', 'note_off'):
                start = held.pop(e.note)
                events.append((start, e.note, tick-start))
        assert not held

    # 常规音的演奏门长为 95% 减一 tick。其余为本曲连奏、滚奏与装饰音的校订。
    values = {n*95//100-1: n for n in (120,240,360,480,720,960,1440,1680,1920,2640,3120,5760)}
    values.update({n: n for n in (240,720,960,1200)})
    values.update({239:240,1919:1920,1888:1920,1855:1920,959:960,958:960,909:960,857:960,
                   1101:1200,718:720,863:960,623:720,383:480,359:360,309:360,48:48})
    result = {}
    for (tick, pitch, gate), (seconds, key, _) in zip(sorted(events), sorted(aligned), strict=True):
        if key != pitch:
            raise ValueError(f'原谱与演出谱不匹配，位置 {tick}')
        if gate and (seconds < 77 or seconds >= 196):
            result[seconds, pitch] = values[gate]
    return result
