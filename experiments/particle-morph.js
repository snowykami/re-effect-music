// 输入为白底灰度图。透明背景由调用方先合成到白底。
const ParticleMorph = (() => {
  function weights(gray, size, mode, threshold) {
    const result = new Float32Array(gray.length)
    if (mode !== 'edge') {
      for (let i = 0; i < gray.length; i++) {
        const ink = 255 - gray[i]
        if (ink > threshold) result[i] = mode === 'tone' ? ink : 1
      }
      return result
    }
    // Sobel 梯度幅值，忽略边框。
    // 两轴合成参考 https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.sobel.html
    for (let y = 1; y < size - 1; y++) {
      for (let x = 1; x < size - 1; x++) {
        const i = y * size + x, a = i - size, b = i + size
        const dx = gray[a+1] + 2*gray[i+1] + gray[b+1] - gray[a-1] - 2*gray[i-1] - gray[b-1]
        const dy = gray[b-1] + 2*gray[b] + gray[b+1] - gray[a-1] - 2*gray[a] - gray[a+1]
        if (Math.hypot(dx, dy) > threshold * 4) result[i] = 1
      }
    }
    return result
  }

  // 按累计权重等距取样。重复命中同一像素时在像素内错开。
  function sample(field, size, count) {
    const total = field.reduce((sum, w) => sum + w, 0)
    if (!total) return []
    let i = 0, sum = field[0]
    return Array.from({length: count}, (_, k) => {
      const target = (k + .5) * total / count
      while (sum < target) sum += field[++i]
      return [(i % size + k * .618034 % 1) / size, (Math.floor(i / size) + k * .414214 % 1) / size]
    })
  }

  // 中位切分参考 https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.html
  // REM 同步切分两个副本，等大子集递归到单点配对，不保证全局最优。
  function pair(source, target) {
    if (source.length !== target.length) throw new Error('两端点数必须相同')
    const pairs = []
    function split(a, b, axis) {
      if (!a.length) return
      if (a.length === 1) {
        pairs.push([...a[0], ...b[0]])
        return
      }
      const compare = (p, q) => p[axis] - q[axis]
      a.sort(compare)
      b.sort(compare)
      const mid = a.length >> 1
      split(a.slice(0, mid), b.slice(0, mid), 1-axis)
      split(a.slice(mid), b.slice(mid), 1-axis)
    }
    split(source.slice(), target.slice(), 0)
    return pairs
  }

  function position([x,y,u,v], t, swirl) {
    if (t <= 0) return [x,y]
    if (t >= 1) return [u,v]
    // 与 Morph.java 共用 SmoothStep 公式，弧线偏移由 REM 另行计算。
    // https://registry.khronos.org/SPIR-V/specs/unified1/GLSL.std.450.pdf#page=19
    const s = t*t*(3-2*t), bend = swirl * 4*s*(1-s)
    return [x+(u-x)*s-(v-y)*bend, y+(v-y)*s+(u-x)*bend]
  }
  return {weights, sample, pair, position}
})()
if (typeof module !== 'undefined') module.exports = ParticleMorph
