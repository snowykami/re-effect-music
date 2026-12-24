"""在地图库中共用本机 MC 的原版 Perlin 噪声。坐标原点顺序为 X、Z。"""
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from runtime import discover


def noise_fields(shape, scales, *, origin, seed):
    here = Path(__file__).resolve().parent
    runtime=discover()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'noise.bin'
        subprocess.run([runtime.jdk/'java', '-cp', runtime.cp, here/'Seabed.java', path,
                        str(shape[1]), str(shape[0]), *map(str, origin), str(seed), *map(str, scales)], cwd=tmp, check=True)
        return np.fromfile(path, '>f4').reshape(len(scales), *shape)
