// 用原始音符核对各声部的并发线头总数，并核对单音段的世界坐标。
const {notes,captions}=require('../out/rem/endless-dreams/show.json')
const {tracks,distance,ribbon}=require('../../studio/motion')(notes)
const assert=require('node:assert/strict')
assert.equal(captions.length,31)
for(const line of captions) {
 assert(line.png.startsWith('iVBOR') && line.width>0)
 for(const [a,b,x,y] of line.spans)assert(a<b && x<=y && y<=line.width)
}
const melody=new Set(tracks[0].map(n=>n.s))
const counts=[new Map(),new Map()]
for(const [t,,role] of notes){
 const map=counts[role===0 || role===2 && melody.has(t)?0:1]
 map.set(t,(map.get(t)||0)+1)
}
const times=new Set()
for(const [lane,seq] of tracks.entries()) {
 for(let j=1;j<seq.length;j++) {
  const a=seq[j-1],b=seq[j]
  if(!(a.s>82&&b.s<103 || a.s>167&&b.s<193)) continue
  const single=counts[lane].get(a.s)===1 && counts[lane].get(b.s)===1
  for(const u of [0,.5]){
   const t=a.s+(b.s-a.s)*u
   times.add(t)
   if(!single)continue
   const [x0]=ribbon(a,a,0,0,lane,0,true)
   const [x1]=ribbon(b,b,0,0,lane,0,true)
   const q=Math.min(1,(b.s-a.s)*98/60)
   const arc=u===0?0:q*q*(3-2*q)
   const dx=arc*(lane?1:-1)*Math.min(.85,(b.z-a.z)*.12)
   const dy=arc*.36
   const height=x=>6+42-Math.sqrt(42**2-x**2)
   console.log(t,x0+(x1-x0)*u+dx+.5,height(x0)*(1-u)+height(x1)*u+dy+(t>167?2.55:0),distance(t)+5,u===0?1:0)
  }
 }
}
for(const t of times){
 let total=0
 for(const map of counts){
  const seq=[...map.keys()].sort((a,b)=>a-b)
  const i=seq.findIndex(s=>s>t)
  if(i>0)total+=map.get(seq[i])
 }
 console.log(t,total)
}
