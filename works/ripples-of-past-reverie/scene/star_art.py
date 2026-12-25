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


# 镜头朝 +Z，绘图时使用屏幕坐标，导出时翻转横轴。
blade=path(0,-.93,-.105,-.64,-.105,.41,-.3,.41,-.3,.52,-.07,.52,
           -.07,.81,.07,.81,.07,.52,.3,.52,.3,.41,.105,.41,.105,-.64,0,-.93)
impact=[rotate(blade,a) for a in (.785,-.785)]+[
    [path(-.86,0,0,.89,.86,0),path(-.86,0,0,-.89,.86,0)]]
fire=[curve(-.88,.04,-.44,.15,-.58,.84,.32,1,.06,.84,.3,.54,.06,.38,
            -.38,.64,-.32,.02,-.88,.04),
      curve(-.06,.27,.65,.55,.93,.04,.63,-.25,.41,-.61,-.05,-.46,-.12,-1,
            .05,-.55,.91,-.76,.86,-.05,.58,-.38,.56,.05,-.06,.27),
      curve(-.08,-.79,-.67,-.58,-.36,-.17,.02,-.12,-.42,.11,-.58,-.25,-.82,-.25,
            -.69,-.63,-.43,-.7,-.08,-.79)]
crystal=path(0,1,-.24,.56,-.095,.62,-.095,.3,0,.12,.095,.3,.095,.62,.24,.56,0,1)
ice=[[rotate(crystal,a),rotate(crystal,a+np.pi)] for a in np.arange(3)*np.pi/3]
bolt=[path(-.31,.75,-.85,.13,-.63,-.35,-.56,.05,-.33,.22,-.38,-.06,-.06,-.33,-.22,-.78,0,-1),
      path(.22,.77,.79,.17,.64,-.34,.47,-.08,.27,-.53,.41,-.52,0,-1),
      path(.03,1,-.23,.02,-.02,.12,-.09,-.14,.18,-.38,.36,.15,.04,-.02,.25,.36,.01,.26,.03,1)]
gust=curve(-.87,-.28,-.92,.37,-.44,.82,.06,.53,.5,.63,.52,.12,.12,.04,
           .26,.31,-.46,.53,-.87,-.28)
wind=[rotate(gust,-i*2*np.pi/3) for i in range(3)]
leaf=curve(0,1,-.01,.48,-.92,.69,-.7,-.03,-.65,-.29,-.4,-.46,-.11,-.51,
           -.49,-.29,-.67,.15,-.11,.39,0,.47,-.07,.74,0,1)
quantum=[leaf,-leaf,[arc(.31,.31),path(0,-.93,0,.93)]]
trunk=path(-.4,-1,-.12,-.81,-.06,-.18,-.21,.01,0,-.09,.21,.01,.06,-.18,.12,-.81,.4,-1,-.4,-1)
fan=path(-.09,.06,-.81,.04,-.44,.13,-.98,.2,-.39,.22,-.71,.45,-.25,.29,
         -.48,.61,-.14,.36,-.22,.83,-.06,.49,0,1)
# 树冠两侧分笔绘制，短枝与树干共用最后一笔。
imaginary=[fan,fan*[-1,1],[trunk,
           path(-.24,-.12,-.57,-.48,-.33,-.38,-.24,-.12),
           path(.24,-.12,.57,-.48,.33,-.38,.24,-.12)]]


def stroke_points(line):
    if isinstance(line, np.ndarray):
        return sample(line)
    # 每笔固定 70 点，分段采样避免在不相连的笔画间生成连线。
    counts = {2: (35, 35), 3: (46, 12, 12)}[len(line)]
    return np.vstack([sample(part, n) for part, n in zip(line, counts)])


icons = [impact, fire, ice, bolt, wind, quantum, imaginary]
symbols = np.vstack([stroke_points(line) for icon in icons for line in icon]) * [-1, 1]
data = dict(flock=flock(target), strokes=strokes(target), symbols=symbols.round(6).tolist())
(work / "mod/stars.json").write_text(json.dumps(data, separators=(",", ":")))
