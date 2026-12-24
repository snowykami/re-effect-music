"""生成钢琴素材和分声道核对文件，试听使用导演模式最终混音。"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from arrange import LOCAL, arrange

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "engine"))
from workspace import music_file, out


def render():
    if os.getenv("REM_REUSE_MIDI") != "1":
        arrange()
    original = LOCAL / "3316968660.flac"
    length = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", original]))
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "piano.wav"
        subprocess.run(["fluidsynth", "-ni", "-r", "48000", "-O", "float", "-F", wav, music_file("REM_SOUNDFONT"),
                        LOCAL / "cyrene.mid"], check=True)
        # 原唱约 -8.6 LUFS，钢琴约 -15.1 LUFS。仅供左右声道对照。
        filters = (
            f"[0:a]volume=25dB,alimiter=limit=0.88:level=false:latency=true,apad,"
            f"atrim=end={length},afade=t=out:st={length-1.37}:d=1.35,"
            "asplit=3[solo][right][master];"
            "[1:a]aresample=48000,volume=-6.5dB[left];"
            "[left]pan=mono|c0=0.5*c0+0.5*c1[l];"
            "[right]pan=mono|c0=0.5*c0+0.5*c1[r];"
            "[l][r]join=inputs=2:channel_layout=stereo:map=0.0-FL|1.0-FR[compare]"
        )
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", wav, "-i", original,
               "-filter_complex", filters]
        for key, name in (("solo", "piano"), ("compare", "compare")):
            cmd += ["-map", f"[{key}]", "-ar", "44100", "-b:a", "192k",
                    LOCAL / f"cyrene-{name}.mp3"]
        cmd += ["-map", "[master]", "-c:a", "flac", "-sample_fmt", "s32",
                "-bits_per_raw_sample", "24", LOCAL / "cyrene-piano.flac"]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    from build import prepare
    work = Path(__file__).resolve().parents[1]
    prepare(work / "mod/project.json")
    for track, name in (("zh_piano","mix"),("en_piano","mix-en")):
        subprocess.run(["ffmpeg","-v","error","-y","-f","s16le","-ar","48000","-ac","2",
                        "-i",out/"rem"/work.name/(track+".pcm"),"-b:a","192k",
                        LOCAL/f"cyrene-{name}.mp3"],check=True)
