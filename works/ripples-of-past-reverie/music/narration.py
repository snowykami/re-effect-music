"""片源计时独立，字头和场景共用下表的钢琴起音。"""
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

LOCAL = Path(__file__).parent / "local" / "official-mv"
RATE = 48000
TRACKS = {"zh_piano": "zh", "en_piano": "en", "ja_piano": "ja"}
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


READINGS = [
    ("光","ひかり"), ("空","そら"), ("海","うみ"), ("星","ほし"), ("種","たね"),
    ("花","はな"), ("鳥","とり"), ("希望","きぼう"), ("愛","あい"),
]


def cues():
    from word_art import glyphs, ruby_glyphs
    result = {lang: [] for lang in TRACKS.values()}
    for i, ((t, zh, en), reading) in enumerate(zip(WORDS, READINGS, strict=True)):
        end = min(WORDS[i+1][0]-.24, t+1.65) if i+1<len(WORDS) else 109.33
        for lang, points in (("zh",glyphs(zh[0])), ("en",glyphs(en[0])), ("ja",ruby_glyphs(*reading))):
            result[lang].append(dict(start=t-.24, end=end, points=points))
    return result


# 日版 P2 分离后实测字头，字幕有提前量。每个片段在字头前保留 80 ms。
JA_CUTS = [
    (14.91, 15.78), (17.15, 17.91), (19.08, 19.79),
    (20.67, 21.45), (22.53, 23.25), (24.28, 25.11),
    (26.15, 26.80), (27.89, 28.73), (29.73, 30.39),
]


def clips(lang):
    paths = [LOCAL / "ja" / f"{i:02}.wav" for i in range(1,len(WORDS)+1)]
    if lang == "ja" and any(p.exists() for p in paths):
        for i, path in enumerate(paths):
            if not path.is_file():
                raise ValueError(f"日语旁白缺少 {path.name}")
            rate, x = wavfile.read(path)
            limit = WORDS[i+1][0] if i+1<len(WORDS) else 109.33
            if rate != RATE or x.ndim>2 or not .08 <= len(x)/RATE <= limit-WORDS[i][0]:
                raise ValueError(f"{path.name} 须为 48 kHz 且长度适合对应念白区间")
            yield x.astype(float) if x.ndim==1 else x.mean(axis=1,dtype=float)
        return
    path = LOCAL / f"{lang}-voice.wav"
    if not path.exists():
        return
    rate, source = wavfile.read(path)
    if rate != RATE or source.ndim != 2 or source.shape[1] != 2:
        raise ValueError("请重新分离为 48 kHz 双声道旁白")
    cuts = JA_CUTS if lang == "ja" else [row[2 if lang == "en" else 1][1:] for row in WORDS]
    for start, end in cuts:
        if len(source) < round((end-12)*RATE):
            raise ValueError(f"{lang} 旁白不足，缺少原片 {end} 秒处的声音")
        yield source[round((start-12)*RATE):round((end-12)*RATE)].mean(axis=1)


def overlay(samples):
    voice = np.zeros(20*RATE)
    duck = np.zeros_like(voice)
    seconds = 90 + np.arange(len(voice))/RATE
    for (t, *_), x in zip(WORDS, samples, strict=True):
        if len(x)<3840 or not np.isfinite(x).all() or not x.any():
            raise ValueError(f"{t} 秒旁白为空或损坏")
        # 保留字头前 80 ms 与辅音尾，按最响的 50 ms 归一，避免短词声音忽大忽小。
        peak = np.sqrt(np.max(np.mean(x[:len(x)//2400*2400].reshape(-1,2400)**2,axis=1)))
        edge = np.sin(np.linspace(0, np.pi/2, 1920))**2
        x[:1920] *= edge
        x[-1920:] *= edge[::-1]
        pos = round((t-90-.08)*RATE)
        voice[pos:pos+len(x)] = x * min(.23/peak, .71/np.max(np.abs(x)))
        u = np.clip(np.minimum((seconds-t+.41)/.38, (t+len(x)/RATE+.46-seconds)/.62), 0, 1)
        duck = np.maximum(duck, u*u*(3-2*u))
    # 持续吟唱时保持底乐略低，避免每个词之间忽然回弹。
    bed = np.clip(np.minimum((seconds-90)/1.2, (109.8-seconds)/2.4), 0, 1)
    duck = .65*bed*bed*(3-2*bed) + .35*duck
    return voice[:,None], duck[:,None]


def mix(folder):
    for track, lang in TRACKS.items():
        path = folder / (track+".pcm")
        samples = list(clips(lang))
        if not samples:
            print(f"{lang} 缺少念白，保留原唱、钢琴与文字")
        else:
            voice, duck = overlay(samples)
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
