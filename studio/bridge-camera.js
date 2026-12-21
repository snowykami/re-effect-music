// 灯桥慢推。只调整相机相对位置，保留原来音符、灯桥和光环的世界坐标。
function bridgeCamera(keys,frame) {
 return [
  // 定机位看清拉杆动作，拨到底后直接切到正对琴台的机位。
  frame(0,[.34,2.65,-35.55,0,2.28,-33.1,42,0],'cut'),
  frame(.8,[0,11.5,-29,0,6,8,48,0]),
  ...keys.filter(k=>k.t>0 && k.t<=35),
  frame(46.75,[0,10,-16,0,4.8,12,53,0]),
  frame(52.5,[0,12.5,-24,0,4.5,11,52,0]),
  frame(61.39,[1,12,-21,0,4.5,15,55,0]),
  ...keys.filter(k=>k.t>=75).map(k=>{
   if(!(k.t<=96.7 || k.t>=160 && k.t<=194)) return k
   const p=k.p.slice()
   p[2]-=5
   p[5]+=7
   return {...k,p}
  })
 ]
}
module.exports=bridgeCamera
