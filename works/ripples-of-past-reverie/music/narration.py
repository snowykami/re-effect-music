"""片源计时独立，字头和场景共用下表的钢琴起音。"""
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

LOCAL = Path(__file__).parent / "local" / "official-mv"
RATE = 48000
TRACKS = {"zh_piano": "zh", "en_piano": "en"}
# 目标秒，中文词与原片起止，英文词与原片起止。两版剪辑相差约两秒。
WORDS = [
    (91.111, ("光", 16.86, 17.56), ("Light", 14.89, 15.76)),
    (93.111, ("天空", 19.12, 20.06), ("Sky", 17.14, 18.20)),
    (95.333, ("大海", 20.97, 21.89), ("Sea", 18.96, 20.04)),
    (97.111, ("星辰", 22.49, 23.54), ("Stars", 20.60, 21.69)),
    (98.889, ("种子", 24.43, 25.34), ("Seeds", 22.46, 23.64)),
    (100.667, ("花", 26.14, 26.99), ("Flowers", 24.13, 25.56)),
    (102.222, ("飞鸟", 27.87, 28.90), ("Birds", 25.97, 26.95)),
    (104.889, ("希望", 29.91, 30.98), ("Hope", 27.92, 28.80)),
    (106.667, ("爱", 31.78, 32.39), ("and Love", 29.53, 30.59)),
]


def available():
    if not any(LOCAL.glob("*-voice.wav")):
        print("没有分离旁白，保留原曲与无字意象。")
        return False
    return True


def cues():
    from word_art import glyphs
    if not available():
        return {}
    return {lang: [dict(start=t-.24, end=min(WORDS[i+1][0]-.24, t+1.65)
                         if i+1<len(WORDS) else 109.33, points=glyphs(row[col][0]))
                   for i, (t, *row) in enumerate(WORDS)]
            for col, lang in enumerate(("zh", "en"))}


def overlay(lang):
    rate, source = wavfile.read(LOCAL / f"{lang}-voice.wav")
    if rate != RATE or source.shape[1] != 2:
        raise ValueError("请重新分离为 48 kHz 双声道旁白")
    voice = np.zeros(20*RATE)
    duck = np.zeros_like(voice)
    seconds = 90 + np.arange(len(voice))/RATE
    for t, zh, en in WORDS:
        _, start, end = en if lang == "en" else zh
        x = source[round((start-12)*RATE):round((end-12)*RATE)].mean(axis=1)
        # 保留字头前 80 ms 与辅音尾，按最响的 50 ms 归一，避免短词声音忽大忽小。
        peak = np.sqrt(np.max(np.mean(x[:len(x)//2400*2400].reshape(-1,2400)**2,axis=1)))
        edge = np.sin(np.linspace(0, np.pi/2, 1920))**2
        x[:1920] *= edge
        x[-1920:] *= edge[::-1]
        pos = round((t-90-.08)*RATE)
        voice[pos:pos+len(x)] = x * min(.23/peak, .71/np.max(np.abs(x)))
        u = np.clip(np.minimum((seconds-t+.41)/.38, (t+end-start+.46-seconds)/.62), 0, 1)
        duck = np.maximum(duck, u*u*(3-2*u))
    # 持续吟唱时保持底乐略低，避免每个词之间忽然回弹。
    bed = np.clip(np.minimum((seconds-90)/1.2, (109.8-seconds)/2.4), 0, 1)
    duck = .65*bed*bed*(3-2*bed) + .35*duck
    return voice[:,None], duck[:,None]


def mix(folder):
    spoken = available()
    for track, lang in TRACKS.items():
        path = folder / (track+".pcm")
        if spoken:
            voice, duck = overlay(lang)
            pcm = np.memmap(path, dtype="<i2", mode="r+").reshape(-1,2)
            part = pcm[90*RATE:110*RATE]
            audio = part/32768 * (1-.52*duck) + voice*.86
            peak = uniform_filter1d(maximum_filter1d(np.abs(audio).max(axis=1), 1921), 961)
            part[:] = np.rint(32768*audio/np.maximum(1, peak/.97)[:,None])
            pcm.flush()
            del part, pcm
        # 混音及念白一起补偿，四倍采样率限制瞬态，补回前瞻延时。
        target = path.with_suffix('.part')
        raw = ['-f','s16le','-ar',str(RATE),'-ac','2']
        filters = ('aresample=192000,volume=2.6dB,'
                   'alimiter=limit=0.83:attack=5:release=90:level=false:latency=true,aresample=48000')
        subprocess.run(['ffmpeg','-v','error','-y',*raw,'-i',path,'-af',filters,*raw,target],check=True)
        if target.stat().st_size != path.stat().st_size:
            raise ValueError(f'{track} 限幅后时长变化')
        target.replace(path)


if __name__ == "__main__":
    mix(Path(sys.argv[1]))
