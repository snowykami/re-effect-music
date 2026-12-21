// 浏览器与 26.3 粒子测试包共用的双轨运动曲线。
function createMotion(notes){
 const {sin,cos,abs,PI}=Math
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
const speeds=[[0,0],[38,0],[46,5],[72,6],[81.91,14],[100,14],[109,0],[119,0],[125.08,9],[155,9],[165.13,16],[194,16],[205,0],[243,0]]
function distance(s){
 let z=0
 for(let j=1;j<speeds.length;j++){
  const [a,v]=speeds[j-1],[b,w]=speeds[j],dt=clamp(s-a,0,b-a)
  z+=dt*(v+(w-v)*dt/(2*(b-a)))
 }
 return z
}
const tracks=[0,1].map(i=>{
 const chords=new Map()
 for(const [s,n,tr] of notes)if(i===tr)chords.set(s,Math.max(n,chords.get(s)||0))
 return Array.from(chords,([s,n])=>({s,n,z:distance(s)}))
})
function ribbon(a,b,u,Z,i,twist,overhead=false){
 const side=i?1:-1
 const z=a.z+(b.z-a.z)*u-Z,angle=(z+Z)*.137
 const pitch=(a.n+(b.n-a.n)*u-(i?48:66))*.16
 const x=overhead?side*(5.6+sin(u*PI)*Math.min(1.6,(b.z-a.z)*.19))+clamp(pitch*2.25,-4,4):side*(4+2*sin(angle*.45)+twist*(6*cos(angle)-4))
 const y=6+pitch+sin(u*PI)*(1.5+abs(b.n-a.n)*.12)+twist*(4+side*4*sin(angle))
 return [x,y,z,angle]
}
return {distance,tracks,ribbon,speeds}
}
if(typeof module!=='undefined')module.exports=createMotion
