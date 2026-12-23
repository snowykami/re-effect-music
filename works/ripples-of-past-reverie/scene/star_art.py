"""从仓库根目录运行，保留抱书持羽原始点序，按弧长采样七种属性的三笔轮廓。"""
import json
from pathlib import Path

import numpy as np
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
portrait = json.loads((work / "assets/cyrene-portrait/points/morph.json").read_text())
target = np.array(portrait["frames"][0]["points"])


def path(*coords):
    return np.array(coords, dtype=float).reshape(-1, 2)


def rotate(points, angle):
    c, s = np.cos(angle), np.sin(angle)
    return points @ np.array([[c, s], [-s, c]])


def arc(rx, ry, start=0, end=360):
    t = np.deg2rad(np.linspace(start, end, 240))
    return np.column_stack([rx*np.cos(t), ry*np.sin(t)])


def curve(*coords):
    # 相邻三次贝塞尔共用端点。
    points = path(*coords)
    t = np.linspace(0, 1, 64)[:, None]
    basis = np.hstack([(1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3])
    return np.vstack([basis @ points[i:i+4] for i in range(0, len(points)-1, 3)])


def sample(points, count=70):
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    return np.column_stack([np.interp(np.linspace(0, length[-1], count), length, axis)
                            for axis in points.T])


# 物理的冲击切口、火舌、冰晶、雷矢、风旋、量子轨道、虚数星核。
impact = [np.vstack([arc(.77,.77,75,192), path(-.48,-.1,-.76,-.42,-.31,-.25)]),
          np.vstack([arc(.77,.77,255,372), path(.48,.1,.76,.42,.31,.25)]),
          path(-.97,-.96,-.29,.04,-.42,.19,.02,.26,.97,.96,.29,-.04,.42,-.19,-.02,-.26,-.97,-.96)]
fire = [curve(-.04,-.94,-1.12,-.69,-.69,.07,-.62,.35,-.57,.1,-.39,.07,-.38,.11,-.36,.42,.08,.66,-.12,1.06),
        curve(-.12,1.06,.29,.84,.52,.47,.34,.08,.53,.12,.61,.3,.62,.46,.98,-.25,.72,-.78,-.04,-.94),
        curve(-.04,-.94,-.7,-.51,.07,-.24,.03,.13,.2,-.16,.65,-.65,-.04,-.94)]
branch = path(0,1,0,.7,-.24,.53,0,.7,.24,.53,0,.7,0,.29,-.25,.15,-.25,-.15,
              0,-.29,0,-.7,-.24,-.53,0,-.7,.24,-.53,0,-.7,0,-1)
ice = [rotate(branch, i*np.pi/3) for i in range(3)]
bolt = [path(.48,1,-.56,-.13,-.09,-.13,-.4,-1),path(-.4,-1,.62,.17,.11,.17,.48,1),
        [arc(.78,.78,89,177),arc(.78,.78,269,357)]]
gust = curve(-.1,-.12,-.64,-.21,-.98,.16,-.79,.57,-.75,.31,-.48,.23,-.18,.38,
             .23,.58,.45,.09,.15,-.13,.05,-.22,-.03,-.21,-.1,-.12)
wind = [rotate(gust,i*2*np.pi/3) for i in range(3)]
quantum = [rotate(arc(1.04,.34),a) for a in (.72,-.72)] + [path(0,.36,.31,0,0,-.36,-.31,0,0,.36)]
imaginary = [path(0,1.07,.18,.24,.83,0,.18,-.24,0,-1.07,-.18,-.24,-.83,0,-.18,.24,0,1.07),
             arc(.72,.72,18,162),arc(.72,.72,198,342)]
symbols = np.array([[sample(line) if isinstance(line,np.ndarray) else np.vstack([sample(a,35) for a in line]) for line in icon] for icon in
                    [impact,fire,ice,bolt,wind,quantum,imaginary]]).reshape(-1,2)
data = dict(flock=flock(target), strokes=strokes(target), symbols=symbols.round(6).tolist())
(work / "mod/stars.json").write_text(json.dumps(data, separators=(",", ":")))
