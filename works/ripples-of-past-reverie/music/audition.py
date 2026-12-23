"""生成试配钢琴、原唱混听和分声道核对文件。"""
from pathlib import Path
import subprocess
import sys
import tempfile

from arrange import LOCAL, arrange

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "engine"))
from workspace import music_file


def render():
    arrange()
    original = LOCAL / "3316968660.mp3"
    length = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", original]))
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "piano.wav"
        subprocess.run(["fluidsynth", "-ni", "-F", wav, music_file("REM_SOUNDFONT"),
                        LOCAL / "cyrene.mid"], check=True)
        # 原唱约 -8.6 LUFS，钢琴约 -15.1 LUFS。先补偿差异，混听时原唱再乘 0.6。
        filters = (
            f"[0:a]volume=25dB,alimiter=limit=0.88:level=false:latency=true,apad,"
            f"atrim=end={length},afade=t=out:st={length-1.37}:d=1.35,"
            "asplit=3[solo][keys][right];"
            "[1:a]aresample=44100,volume=-6.5dB,asplit[voice][left];"
            "[keys][voice]amix=inputs=2:weights='1 0.6':normalize=0:duration=first,"
            "alimiter=limit=0.88:level=false:latency=true[mix];"
            "[left]pan=mono|c0=0.5*c0+0.5*c1[l];"
            "[right]pan=mono|c0=0.5*c0+0.5*c1[r];"
            "[l][r]join=inputs=2:channel_layout=stereo:map=0.0-FL|1.0-FR[compare]"
        )
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", wav, "-i", original,
               "-filter_complex", filters]
        for key, name in (("solo", "piano"), ("mix", "mix"), ("compare", "compare")):
            cmd += ["-map", f"[{key}]", "-ar", "44100", "-b:a", "192k",
                    LOCAL / f"cyrene-{name}.mp3"]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    render()
