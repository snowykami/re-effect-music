const {sampleCamera,frame}=require('../../studio/camera-track')
const keys=require('../../studio/bridge-camera')(require('../../studio/score')(frame),frame)
const {distance}=require('../../studio/motion')([])
const rows=require('fs').readFileSync(0,'utf8').trim().split('\n')
const assert=require('node:assert/strict')
assert.equal(rows.length,Math.ceil(keys.at(-1).t*60))
rows.forEach((row,i)=>{
  const t=i/60, [x,y,z,u,v,w,fov,roll]=sampleCamera(keys,t)
  const expected=[x+.5,y,z+distance(t),-Math.atan2(u-x,w-z)*180/Math.PI,
    -Math.atan2(v-y,Math.hypot(u-x,w-z))*180/Math.PI,roll,fov]
  row.split(' ').forEach((value,k)=>assert(Math.abs(+value-expected[k])<.00001,'camera frame '+i))
})
console.log(rows.length,'frames match MC camera score')
