"""《昔涟》中文录音试配。保留 480 PPQ 音符网格与原始踏板。"""
from hashlib import sha256
from pathlib import Path

import mido

LOCAL = Path(__file__).parent / "local"
PPQ = 480
# 原录音间奏的低音脉冲约 888.89 ms，尾奏的第二次分解和弦在 180.03 秒。
TEMPO = [(0, 888889), (198, 945000), (202, 1000000), (204, 1100000)]


def bridge(events):
    # F 属和声上先延续左手分解，右手八度回声逐渐收束，留一拍给原谱琶音。
    for hand, line in enumerate((
        [(0, 77, 65, 1.75), (0, 89, 56, 1.75), (2, 84, 47, .5),
         (2.5, 82, 44, .5), (3, 81, 40, .75)],
        [(i/4, pitch, strength, .23) for i, (pitch, strength) in enumerate(
            zip((41, 48, 53, 55, 57, 53, 48, 53), (76, 57, 62, 54, 67, 54, 50, 48)))]
        + [(2, 41, 54, 1.8), (2.5, 48, 45, 1.35), (3, 53, 43, .9)]
    )):
        for beat, pitch, velocity, length in line:
            tick = round((120+beat)*PPQ)
            events[hand].append((tick, mido.Message("note_on", note=pitch, velocity=velocity)))
            events[hand].append((tick+round(length*PPQ), mido.Message("note_off", note=pitch, velocity=0)))
    for beat in (120, 122, 124):
        for offset, value in ((-1, 0), (2, 127)):
            events[1].append((beat*PPQ+offset, mido.Message("control_change", control=64, value=value)))


def arrange():
    src = LOCAL / "source.mid"
    if sha256(src.read_bytes()).hexdigest() != "f0416f814d9da3002722019de6c4c7873bb916f2c986897606873522973dbca3":
        raise ValueError("输入谱版本不符，请重新核对小节位置")
    score = mido.MidiFile(src, charset="utf8")
    events = [[], []]
    for hand, track in enumerate(score.tracks):
        tick = 0
        for i, msg in enumerate(track):
            tick += msg.time
            if msg.type == "set_tempo":
                continue
            dest = tick + (4*PPQ if tick >= 120*PPQ else 0)
            if msg.type in ("note_on", "note_off"):
                # 三次副歌各有五组同音同刻 on/off/on，只保留有实际门长的音。
                other = track[i+1] if msg.velocity else track[i-1]
                if (other.type == "note_on" and other.note == msg.note and
                        (other.time if msg.velocity else msg.time) == 0 and
                        bool(other.velocity) != bool(msg.velocity)):
                    continue
                if hand == 0 and tick < 8*PPQ:
                    dest += PPQ//4
                if msg.velocity and hand == 1:
                    # 重拍保留低音支撑，弱拍退到主旋律之后。
                    gain = 0.91 if tick % PPQ == 0 else 0.79
                    msg = msg.copy(velocity=max(1, round(msg.velocity*gain)))
            events[hand].append((dest, msg))
    bridge(events)
    for beat, tempo in TEMPO:
        events[0].append((beat*PPQ, mido.MetaMessage("set_tempo", tempo=tempo)))
    for track, rows in zip(score.tracks, events):
        track.clear()
        previous = 0
        for tick, msg in sorted(rows, key=lambda row: row[0]):
            track.append(msg.copy(time=tick-previous))
            previous = tick
    score.save(LOCAL / "cyrene.mid")


if __name__ == "__main__":
    arrange()
