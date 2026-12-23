"""从仓库根目录运行，保留抱书持羽原始点序，将星翼反向匹配到画像。"""
import json
import runpy
from argparse import Namespace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree


def flock(points):
    """按跨度最大的坐标轴递归对半切分，保留原始点序。"""
    groups = np.empty(len(points), dtype=int)

    def split(ids, depth, group):
        if depth == 5:
            groups[ids] = group
            return
        axis = np.ptp(points[ids], axis=0).argmax()
        ids = ids[np.argsort(points[ids, axis], kind="stable")]
        mid = len(ids) // 2
        split(ids[:mid], depth+1, group*2)
        split(ids[mid:], depth+1, group*2+1)

    split(np.arange(len(points)), 0, 0)
    return groups.tolist()


def strokes(points, pens=24):
    """优先从最近的两个端点接笔。仅在不同笔划之间连接，避免形成闭环。"""
    paths = {i: [i] for i in range(len(points))}
    while len(paths) > 2:
        ends = np.array(sorted(paths))
        distances, neighbors = cKDTree(points[ends]).query(points[ends], min(12, len(ends)))
        for index in distances.argsort(axis=None, kind="stable"):
            row, col = divmod(index, distances.shape[1])
            a, b = ends[row], ends[neighbors[row, col]]
            if a not in paths or b not in paths or paths[a] is paths[b]:
                continue
            left, right = paths[a], paths[b]
            if left[-1] != a:
                left.reverse()
            if right[0] != b:
                right.reverse()
            del paths[a], paths[b]
            left.extend(right)
            paths[left[0]] = paths[left[-1]] = left

    order = np.array(next(iter(paths.values())))
    lengths = np.linalg.norm(np.diff(points[order], axis=0), axis=1)
    # 在等长分段的附近选择最大空隙换笔，控制各支笔的速度差。
    distance = np.r_[0, np.cumsum(np.minimum(lengths, .008))]
    step = distance[-1] / pens
    cuts = []
    for i in range(1, pens):
        lo, hi = np.searchsorted(distance, [(i-.25)*step, (i+.25)*step])
        cuts.append(lo + 1 + np.argmax(lengths[lo:hi]))
    progress = np.empty(len(points))
    for ids in np.split(np.arange(len(points)), cuts):
        arc = distance[ids] - distance[ids[0]]
        progress[order[ids]] = arc / arc[-1]
    return progress.round(7).tolist()


work = Path(__file__).resolve().parents[1]
root = work.parents[1]
out = root / "engine/out/sky-art"
out.mkdir(exist_ok=True, parents=True)
art = runpy.run_path(str(root / ".agents/skills/rem-line-art/scripts/extract.py"))
portrait = json.loads((work / "assets/cyrene-portrait/points/morph.json").read_text())
target = np.array(portrait["frames"][0]["points"])
image = Image.new("L", (1000, 240), 255)
draw = ImageDraw.Draw(image)
for side in (-1, 1):
    def line(*points):
        draw.line([(500 + side*x, y) for x,y in points], fill=0, width=3)

    line((0,18),(16,94),(55,120),(16,146),(0,222))
    line((55,120),(112,72),(304,62),(462,22),(395,82),(200,114),(115,151),(55,120))
    line((395,82),(336,132),(213,149),(146,172),(115,151))
    line((336,132),(276,178),(177,195),(146,172))
image.save(out / "wings.png")
params = Namespace(invert=False, mode="ink", blur=.7, threshold=48, min_area=0, count=1260)
mask, wing = art["extract"](out / "wings.png", params)
mask.save(out / "wing-ink.png")
# 每颗星在星翼展开后分裂为 11 或 12 颗，动画阶段只读对应关系。
points = art["align"](target, wing[np.arange(len(target)) % len(wing)])
indices = {tuple(point): i for i, point in enumerate(wing)}
data = dict(flock=flock(target), strokes=strokes(target), points=wing.round(6).tolist(), parents=[indices[tuple(p)] for p in points])
(work / "mod/stars.json").write_text(json.dumps(data, separators=(",", ":")))
