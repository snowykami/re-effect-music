"""从本地图片生成 REM 点集关键帧及可检查的黑白稿。"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as nd


def extract(path, args):
    with Image.open(path) as src:
        image = ImageOps.contain(ImageOps.exif_transpose(src).convert("RGBA"), (1000, 1000))
    background = Image.new("RGBA", (1024, 1024), "black" if args.invert else "white")
    background.alpha_composite(image, ((1024-image.width)//2, (1024-image.height)//2))
    gray = np.asarray(background.convert("L"), dtype=float)
    ink = nd.gaussian_filter(gray if args.invert else 255-gray, args.blur)
    if args.mode == "edge":
        # 两轴 Sobel 梯度合成幅值，除以 4 用于本工具的阈值标度。
        # https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.sobel.html
        ink = np.hypot(nd.sobel(ink, 0), nd.sobel(ink, 1))/4
    mask = ink > args.threshold
    if args.min_area:
        labels, _ = nd.label(mask, np.ones((3, 3)))
        mask &= np.bincount(labels.ravel())[labels] >= args.min_area
    if not mask.any():
        raise SystemExit(f"{path} 没有可用笔画，请降低阈值或检查反色。")
    field = np.where(mask, np.minimum(ink, 255) if args.mode == "tone" else 255, 0)
    mass = field.ravel().cumsum(dtype=float)
    rng = np.random.default_rng(0)
    idx = mass.searchsorted((np.arange(args.count)+rng.random(args.count))*mass[-1]/args.count, side="right")
    points = (np.column_stack((idx % 1024, idx // 1024))+rng.random((args.count, 2)))/1024
    return Image.fromarray((255-field).astype("uint8")), points


def align(a, b):
    # REM 同步切分两组点并保留上一帧行号，仅在各叶分区内最小化平方位移总和。
    # SciPy 的改进 Jonker–Volgenant 求解器参见 D. F. Crouse (2016),
    # On implementing 2D rectangular assignment algorithms. https://doi.org/10.1109/TAES.2016.140952
    # https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html
    from scipy.optimize import linear_sum_assignment
    out = np.empty_like(b)

    def split(i, j, axis):
        if len(i) <= 32:
            cost = ((a[i, None]-b[j])**2).sum(axis=2)
            _, order = linear_sum_assignment(cost)
            out[i] = b[j[order]]
            return
        mid = len(i)//2
        i = i[np.argsort(a[i, axis], kind="stable")]
        j = j[np.argsort(b[j, axis], kind="stable")]
        split(i[:mid], j[:mid], 1-axis)
        split(i[mid:], j[mid:], 1-axis)

    ids = np.arange(len(a))
    split(ids, ids, 0)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("images", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--times", type=float, nargs="+")
    p.add_argument("--mode", choices=["ink", "edge", "tone"], default="ink")
    p.add_argument("--threshold", type=int, default=48)
    p.add_argument("--min-area", type=int, default=0)
    p.add_argument("--blur", type=float, default=.7)
    p.add_argument("--invert", action="store_true")
    p.add_argument("--count", type=int, default=2400)
    args = p.parse_args()
    times = args.times or [i*4 for i in range(len(args.images))]
    if len(times)!=len(args.images) or not np.isfinite(times).all() or times[0]<0 or not np.all(np.diff(times)>0):
        p.error("每张图片需要一个递增的非负秒数")
    if not (1<=args.count<=65536 and 0<=args.threshold<=254 and 0<=args.blur<=30 and args.min_area>=0):
        p.error("检查粒子数、阈值、模糊半径和最小面积")
    frames = []
    previous = None
    args.out.mkdir(parents=True, exist_ok=False)
    for index, (path, t) in enumerate(zip(args.images, times)):
        mask, points = extract(path, args)
        mask.save(args.out/f"{index:02}-ink.png")
        if previous is not None:
            points = align(previous, points)
        previous = points
        frames.append(dict(time=t, points=points.round(6).tolist()))
    if len(frames)==1:
        frames.append(dict(time=times[0]+4, points=frames[0]["points"]))
    data = dict(version=2, bend=.26, depth=.08, distance=6, width=4, radius=.014, frames=frames)
    (args.out/"morph.json").write_text(json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    main()
