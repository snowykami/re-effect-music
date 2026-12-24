"""离线分离官方短片开头，使用带有 Demucs 的独立 Python 环境。"""
import argparse
from pathlib import Path
import subprocess

import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model


def separate(languages):
    folder = Path(__file__).parent / "local" / "official-mv"
    model = get_model("htdemucs").cpu().eval()
    torch.set_num_threads(4)
    for lang in languages:
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-ss", "12", "-i", folder / f"{lang}.flac",
            "-t", "23", "-ar", str(model.samplerate), "-ac", "2", "-f", "f32le", "-"])
        wave = torch.frombuffer(bytearray(raw), dtype=torch.float32).reshape(-1, 2).T.contiguous()
        ref = wave.mean(0)
        with torch.inference_mode():
            stems = apply_model(model, ((wave-ref.mean())/ref.std())[None], shifts=0, overlap=.4)
        voice = stems[0, model.sources.index("vocals")] * ref.std()
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(model.samplerate),
            "-ac", "2", "-i", "-", "-af", "highpass=f=95", "-ar", "48000",
            "-c:a", "pcm_f32le", folder / f"{lang}-voice.wav"],
            input=voice.T.contiguous().numpy().tobytes(), check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="从本地短片分离念白，默认处理中英文")
    parser.add_argument("--langs", nargs="+", choices=("zh", "en", "ja"), default=["zh","en"])
    separate(parser.parse_args().langs)
