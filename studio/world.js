// 方块与展示实体均用 MC 最小角坐标。舞台 X 原点在第 0 格中心。
function createWorld(data,createMotion){
 const {distance,tracks}=createMotion(data.vocalNotes??data.notes)
 const {round,sin,cos,abs}=Math
 const noise=n=>{const x=sin(n*127.11+42.83)*43758.54;return x-Math.floor(x)}
 const end=round(distance(243)),boxes=[],displays=[],keyboard={},corners=[{z:distance(116),x:0}]
 const materials=['smooth_quartz','black_concrete','deepslate_tiles','sea_lantern','prismarine_bricks','ochre_froglight','blue_ice','amethyst_block']
 const put=(...box)=>boxes.push(box)
 for(const base of [0,end]){
  for(const [u,y,z,i] of data.blocks)if(z>=6)put(u-23,y,z+base,1,1,1,materials[i])
  put(-21,0,base,42,1,6,'deepslate_tiles')
  put(-21,1,base,42,1,6,'smooth_quartz')
  for(const x of [-22,21]){
   put(x,0,base,1,2,6,'polished_blackstone')
   put(x,2,base,1,1,6,'polished_blackstone_slab')
  }
  for(let i=-20;i<=20;i++)displays.push([i-.01,2,base,.02,.006,6,'gray_concrete'])
  for(let n=24;n<96;n++){
   const x=20-Math.floor((n-24)/12)*7-[0,.5,1,1.5,2,3,3.5,4,4.5,5,5.5,6][n%12]
   const black=!Number.isInteger(x)
   keyboard[n]=black?[x,2.45,4.1,.58,3.8]:[x,2,1.1,1,2.2]
   if(black)displays.push([x+.21,2,base+2.2,.58,.45,3.8,'black_concrete'])
  }
 }
 for(const side of [-1,1]){
  for(let j=-20;j<=end/6+26;j++){
   const z=j*6,x=side*round(52+13*sin(j*.34)+8*noise(j)),h=round(10+7*cos(.52*j)+noise(j+side)*12)
   put(x-5,-2,z-3,12,h,6,'blue_terracotta')
   put(x-5,h-2,z-3,12,1,6,'packed_ice')
   put(x+side*33-15,0,z-3,31,round(h*1.55),6,'light_blue_terracotta')
   const u=x-side*10
   if(j%3===0){
    put(u-3,-1,z-3,7,6,6,'deepslate_tiles')
    for(let k=0;k<4;k++)put(u-3+k,5+k*2,z-3+k,7-2*k,2,7-2*k,'prismarine_bricks')
    put(u,13,z,1,1,1,'sea_lantern')
   }
  }
  for(let j=-9;j*12<end;j++){
   if(j>=0&&j<=4)continue
   const x=side*round(17+11*noise(j+32*side)),h=2+12*noise(j*15+side)
   for(let d=0;d<3;d++){
    const y=round(h*(1-d*.28)),u=x+d*side,z=j*12+d
    put(u,0,z,1,y,1,'blue_ice')
    put(u,y,z,1,1,1,side>0?'sea_lantern':'ochre_froglight')
   }
  }
 }
 for(const n of tracks[0]){
  const a=corners.at(-1)
  if(n.s<120||n.s>163||n.z+6-a.z<5)continue
  const dir=abs(a.x)>6?-Math.sign(a.x):corners.length%2?1:-1
  const b={z:n.z+6,x:Math.max(-11,Math.min(11,a.x+dir*(n.z+6-a.z)*.85))}
  corners.push(b)
  const x=round(b.x),z=round(b.z)
  // 只留转折处的浮岛，连续路径由演出时钟绘制。
  put(x-2,1,z-2,5,2,5,'deepslate_tiles')
  put(x-1,0,z-1,3,1,3,'dark_prismarine')
  put(x-1,3,z-1,3,1,3,'amethyst_block')
 }
 return {boxes,displays,keyboard,corners,end}
}
if(typeof module!=='undefined')module.exports=createWorld
