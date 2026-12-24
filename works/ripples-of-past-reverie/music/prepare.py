"""准备双语试听。两版录音共用时间零点，各自保留 TTML 换行。"""
from collections import defaultdict, deque
import json
import mido
import shutil
import subprocess
import sys
from pathlib import Path

from audition import LOCAL, render
import narration
from workspace import out, root

sys.path.insert(0, str(root))
from studio.ttml import read_ttml

LYRICS = LOCAL.parent / "lyrics"
# 源文件只标整词的部分，按演唱节拍估算内部分界。副歌参考后段同词的拆分。
CUTS = {
    "upon": [(1, .45)], "morning": [(4, .5)], "fading": [(3, .5)],
    "poems": [(2, .5)], "matter": [(3, .5)], "renews": [(2, .22)],
    "tomorrow's": [(2, .33), (5, .67)], "beside": [(2, .33)],
    "melody": [(3, .5), (4, .75)], "rivers": [(3, .5)],
    "gardens": [(3, .5)], "memory": [(3, .33), (4, .58)],
}


def syllables(token):
    text, start, end = token["text"], token["start"], token["end"]
    cuts = CUTS.get(text.rstrip(" ,").lower(), [])
    i, t = 0, start
    for j, fraction in cuts + [(len(text), 1)]:
        stop = start + round((end - start) * fraction)
        yield dict(text=text[i:j], start=t, end=stop)
        i, t = j, stop


def english_translation(zh):
    # 按原文和出现次数匹配，防止歌词增删后整段译文错位。
    data = json.loads((LYRICS / "3316968660.en.json").read_text(encoding="utf-8"))
    lookup = {(row["text"], row["occurrence"]): row["translation"] for row in data["lines"]}
    seen = defaultdict(int)
    translated = {}
    for line in zh:
        text = "".join(token["text"] for token in line)
        value = lookup.get((text, seen[text]))
        if not value or not value.strip():
            raise ValueError(f"博客英译缺失，请核对中文原唱 {line[0]['start']} ms")
        translated[line[0]["start"]] = value
        seen[text] += 1
    return translated


def prepare():
    folder = out / "assets" / Path(__file__).resolve().parents[1].name
    folder.mkdir(parents=True, exist_ok=True)
    zh = read_ttml(LYRICS / "3316968660.ttml")[0]
    en, cn_translation = read_ttml(LYRICS / "3316971855.ttml")
    if any(not cn_translation.get(line[0]["start"]) for line in en):
        raise ValueError("英文原唱 TTML 中译不完整，请核对博客歌词")
    english = [[s for token in line for s in syllables(token)] for line in en]
    ja = json.loads((LYRICS / "3316971855.ja.json").read_text(encoding="utf-8"))
    if set(ja) != {str(line[0]["start"]) for line in en} or not all(v.strip() for v in ja.values()):
        raise ValueError("日译与英文原唱时间轴不匹配")
    render()
    for name, src in (("zh", "3316968660"), ("en", "3316971855")):
        shutil.copyfile(LOCAL / (src + ".mp3"), folder / (name + ".mp3"))
    shutil.copyfile(LOCAL / "cyrene-piano.flac", folder / "piano.flac")
    duration = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", folder / "zh.mp3"]))
    midi = mido.MidiFile(LOCAL / "cyrene.mid", charset="utf8")
    for hand,track in enumerate(midi.tracks):
        for event in track:
            if event.type in ("note_on", "note_off"):
                event.channel=hand
    active = defaultdict(deque)
    notes=[]
    time=0
    for event in midi:
        time+=event.time
        if event.type=="note_on" and event.velocity:
            note = [round(time,6), event.note, event.velocity, event.channel, 0.]
            active[event.channel, event.note].append(note)
            notes.append(note)
        elif event.type in ("note_off", "note_on"):
            queue = active[event.channel, event.note]
            if queue:
                note = queue.popleft()
                note[4] = round(time - note[0], 6)
    if any(active.values()):
        raise ValueError("钢琴谱中有未结束的按键")
    score = dict(duration=duration,notes=notes,words=narration.cues(),languages=narration.TRACKS,
                 captionStyle="book", lyrics=zh, lyricLanguage="zh", translations=english_translation(zh),
                 secondaryLyrics=english, secondaryTranslations=cn_translation, japaneseTranslations=ja)
    (folder / "score.json").write_text(json.dumps(score, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    prepare()
