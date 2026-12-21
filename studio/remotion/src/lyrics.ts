import * as THREE from 'three'

type Word = {text:string, start:number, end:number}
const clamp = (v:number) => Math.min(1, Math.max(0, v))

// 琴台使用世界坐标，飞行段固定在镜头前。每帧从绝对时间重建，支持倒拖。
export function createLyrics(scene:THREE.Scene, camera:THREE.PerspectiveCamera,
  lines:Word[][], notes:number[][], translations:Record<string,string>) {
  const canvas = document.createElement('canvas')
  const w = canvas.width = 2048, h = canvas.height = 288
  const ctx = canvas.getContext('2d')!
  const texture = new THREE.CanvasTexture(canvas)
  texture.colorSpace = THREE.SRGBColorSpace
  texture.generateMipmaps = false
  texture.minFilter = THREE.LinearFilter
  const material = new THREE.MeshBasicMaterial({map:texture, transparent:true, depthWrite:false, depthTest:false, fog:false})
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(1,h/w), material)
  plane.renderOrder = 100
  scene.add(camera, plane)
  const lead = notes.filter(n=>n[2]===0).map(n=>n[0]*1000)

  function draw(time:number, enabled:boolean, subtitles:boolean, fov:number, chinese:boolean) {
    const ms = time*1000
    plane.visible = false
    if (!enabled) return
    // 先选正在唱的句子，避免上一句的淡出遮住紧接着的首音。
    const line = lines.find(words=>ms>=words[0].start && ms<words.at(-1)!.end)
      ?? lines.find(words=>ms>=words[0].start-170 && ms<words.at(-1)!.end+130)
    if (!line) return
    const start = line[0].start, end = line.at(-1)!.end
    const world = !subtitles && start>=18250 && start<41800
    const flight = !subtitles && start>=81910 && start<105000
    const translation = chinese && translations[start]
    const parent = world ? scene : camera
    if (plane.parent!==parent) parent.add(plane)
    plane.visible = true
    material.opacity = clamp((ms-start+170)/170)*clamp((end+130-ms)/130)
    if (world) {
      plane.position.set(0,10.8,8)
      plane.rotation.y = Math.PI
      plane.scale.setScalar(36)
    } else {
      const height = 2*Math.tan(fov*Math.PI/360)
      plane.position.set(0,-height*(flight ? .29 : .36),-1)
      plane.rotation.y = 0
      plane.scale.setScalar(height*16/9*.72)
    }

    ctx.clearRect(0,0,w,h)
    ctx.save()
    ctx.font = 'italic 86px Georgia, "Times New Roman", serif'
    // 对整行排版一次，用前缀宽度确定音节边界，保留斜体字距和缩写。
    let text = ''
    const edges = [0]
    for (const part of line) {
      text += part.text
      edges.push(ctx.measureText(text).width)
    }
    const length = edges.at(-1)!
    const fit = Math.min(1,(w-100)/length)
    ctx.translate(w/2,translation ? 110 : 159)
    ctx.scale(fit,fit)
    const left = -length/2
    const fill = ctx.createLinearGradient(left,0,-left,0)
    for (const [i,part] of line.entries()) {
      const color = ms<part.start ? '#eef4ff' : ms<part.end ? '#fff0bc' : '#a0fafa'
      fill.addColorStop(edges[i]/length,color)
      fill.addColorStop(edges[i+1]/length,color)
    }
    ctx.shadowColor = '#030b20'
    ctx.shadowBlur = 10
    ctx.lineWidth = 5
    ctx.strokeStyle = 'rgba(7,15,39,.62)'
    ctx.strokeText(text,left,0)
    ctx.fillStyle = fill
    ctx.fillText(text,left,0)
    const active = line.findIndex(part=>ms>=part.start && ms<part.end)
    if (active>=0) {
      ctx.save()
      ctx.beginPath()
      ctx.rect(left+edges[active],-110,edges[active+1]-edges[active],145)
      ctx.clip()
      ctx.shadowBlur = 18
      ctx.shadowColor = '#ffb561'
      ctx.fillText(text,left,0)
      ctx.restore()
    }
    if ((world || flight) && ms>=start) {
      // 唱词控制位置，琴音只改变星点亮度，长音不会被多次触发切碎。
      const hit = lead.reduce((p,t)=>t<=ms ? t : p,-Infinity)
      const pulse = Math.exp((hit-ms)/155)
      ctx.shadowColor = '#ffcc79'
      ctx.shadowBlur = 13
      // 从过去 360 ms 的实际音节进度重采样，倒拖时无需缓存上一帧。
      const count = flight ? 11 : 7
      const span = flight ? 360 : 215
      for (let i=count-1;i>=0;i--) {
        const age = i/count, f = 1-age
        const t = ms-age*span
        if (t<start) continue
        const x = line.reduce((pos,w,j)=>pos+(edges[j+1]-edges[j])*clamp((t-w.start)/(w.end-w.start)), -length/2) + (i?Math.sin(i*7.6)*10:0)
        const wave = Math.sin(t*.014+age*3.5)*13 + Math.sin(t*.023-age*4)*6
        const y = 36 + Math.sin(t*.009)*3 + age*wave + (i?Math.cos(i*2.4)*9:0)
        ctx.fillStyle = i ? '#99faff' : '#fff2c9'
        ctx.globalAlpha = f**1.4
        const radius = i ? 3.5+1.6*Math.sin(i*4.7+t*.006) : 9+pulse*4
        ctx.save()
        ctx.translate(x,y)
        ctx.rotate(Math.PI/4)
        ctx.fillRect(-radius/2,-radius/2,radius,radius)
        ctx.restore()
      }
    }
    ctx.restore()
    if (translation) {
      ctx.save()
      ctx.font = '500 57px "PingFang SC", "Noto Sans CJK SC", sans-serif'
      ctx.textAlign = 'center'
      ctx.shadowColor = '#030b20'
      ctx.shadowBlur = 12
      ctx.lineWidth = 5
      ctx.strokeStyle = 'rgba(5,15,36,.72)'
      ctx.fillStyle = '#e0edff'
      ctx.strokeText(translation,w/2,230,w-120)
      ctx.fillText(translation,w/2,230,w-120)
      ctx.restore()
    }
    texture.needsUpdate = true
  }
  return {draw, dispose:()=>texture.dispose()}
}
