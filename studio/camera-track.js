const frame=(t,p,ease='smooth')=>({t,p,ease,locked:false})
function sampleCamera(keys,s){
 const i=keys.findIndex(k=>k.t>s)
 if(i<1)return [...(i===0?keys[0]:keys.at(-1)).p]
 const a=keys[i-1],b=keys[i],u=(s-a.t)/(b.t-a.t)
 const f=a.ease==='cut'?0:a.ease==='linear'?u:u*u*(3-2*u)
 return a.p.map((v,j)=>v+(b.p[j]-v)*f)
}
if(typeof module!=='undefined')module.exports={frame,sampleCamera}
