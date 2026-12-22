"""比较两份 --master 无损导出的重叠帧。偏移按第一份文件的帧号填写。"""
import argparse
import json
import subprocess
import numpy as np


def frames(path, start, count):
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", path,
    ])
    video = json.loads(info)["streams"][0]
    if (video["width"], video["height"], video["avg_frame_rate"]) != (2560, 1440, "120/1"):
        raise ValueError(f"请提供 1440p120 无损画面 {path}")
    if int(video["nb_frames"]) < start + count:
        raise ValueError(f"重叠帧不足 {path}")
    command = [
        "ffmpeg", "-v", "error", "-ss", str(start / 120), "-i", path,
        "-frames:v", str(count), "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        for _ in range(count):
            data = proc.stdout.read(2560 * 1440 * 3)
            if len(data) != 2560 * 1440 * 3:
                raise ValueError(f"画面不足，请检查帧号和无损导出文件 {path}")
            yield np.frombuffer(data, dtype=np.uint8).reshape(-1, 3)
        if proc.wait():
            raise RuntimeError(f"解码失败 {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="较早起渲的 1440p120 RGB 文件")
    parser.add_argument("segment", help="从切点起渲的同规格文件")
    parser.add_argument("offset", type=int, help="切点在第一份文件中的帧号，从零开始")
    parser.add_argument("--count", type=int, default=12, help="比较帧数")
    args = parser.parse_args()
    if args.offset < 0 or args.count < 1:
        parser.error("帧号不能为负，比较帧数须为正")
    samples = zip(frames(args.reference, args.offset, args.count),
                  frames(args.segment, 0, args.count), strict=True)
    for index, (a, b) in enumerate(samples):
        diff = np.abs(a.astype(np.int16) - b)
        print(f"第 {index} 帧  通道平均差 {diff.mean():.6f}  最大差 {diff.max()}  "
              f"任一通道差值超过 8 的像素 {np.any(diff > 8, axis=1).mean():.5%}")


if __name__ == "__main__":
    main()
