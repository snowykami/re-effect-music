// 只按给定时间和机位绘图，播放时钟由调用方提供。
function createStage(T,renderer,data,createMotion,createWorld){
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
// 演出距离从速度曲线积分，镜头参数相对于运动原点。所有特效按绝对时间采样。
const {sin,cos,PI,abs,floor,exp,pow}=Math, tau=2*PI
const sat=u=>clamp(u,0,1)
function smooth(a,b,v){const u=sat((v-a)/(b-a));return u*u*(3-2*u)}
const envelope=(a,b,c,d,s)=>smooth(a,b,s)*(1-smooth(c,d,s))
const {distance,tracks,ribbon}=createMotion(data.notes)
const scene=new T.Scene(), cam=new T.PerspectiveCamera(48,16/9,.12,700)
scene.fog=new T.FogExp2(0x304363,.009)
const keyLight=new T.DirectionalLight(0xffe7d5,2.1)
keyLight.position.set(-25,40,-35)
scene.add(keyLight,new T.HemisphereLight(0xd6e5ff,0x8372a0,1.6))
const uniforms={clock:{value:0},rose:{value:0},dawn:{value:0},travel:{value:0}}
const vertex=`varying vec3 pos; void main(){vec4 p=modelMatrix*vec4(position,1.);pos=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`
const common=`varying vec3 pos; uniform float clock,rose,dawn,travel;
vec3 horizon(){return mix(mix(vec3(.13,.36,.55),vec3(.75,.29,.43),rose),vec3(.98,.57,.39),dawn);}
vec3 moon=normalize(vec3(-.38,.225,1.));
`
const sky=new T.Mesh(new T.SphereGeometry(550,48,28),new T.ShaderMaterial({
 side:T.BackSide,uniforms,vertexShader:vertex,fragmentShader:common+`
 void main(){
 vec3 d=normalize(pos-cameraPosition);
 float h=max(.0,d.y),m=length(d-moon);
 vec3 c=mix(vec3(.018,.032,.105)+dawn*vec3(.09,.14,.21),horizon(),exp(-h*4.8));
 for(int layer=0;layer<2;layer++){
  float k=float(layer),x=d.x*(84.+k*24.-cameraPosition.z)/max(.15,d.z);
  float z=84.+k*24.+13.*sin(x*.075+clock*.16)-cameraPosition.z;
  float y=32.+k*9.+7.*sin(x*.061+clock*.24)+3.*cos(x*.16+clock*.1);
  float f=(d.y*z/max(.15,d.z)+cameraPosition.y-y)/(10.+4.*cos(x*.17+k)+2.*sin(x*.8));
  vec3 tint=mix(vec3(.035,.55,.43),vec3(.32,.18,.63),k);
  c+=tint*exp(-abs(f)*2.4)*smoothstep(-.13,.03,f)*(.67+.18*sin(x*1.9)+.15*sin(x*.38));
 }
 c+=vec3(.9,.84,.68)*(.35*exp(-m*11.)+.85*(1.-smoothstep(.049,.051,m)));
 gl_FragColor=vec4(c,1.);}`
}))
scene.add(sky)
const lake=new T.Mesh(new T.PlaneGeometry(900,900),new T.ShaderMaterial({
 uniforms,vertexShader:vertex,fragmentShader:common+`
 void main(){
 vec3 d=normalize(pos-cameraPosition);
 float z=pos.z+travel;
 float rip=sin(z*8.+sin(pos.x*1.7+clock)+clock*1.4)+.45*cos(z*27.-clock-pos.x*2.);
 float m=abs(d.x-moon.x+.044*rip);
 vec3 c=mix(vec3(.018,.055,.11),horizon()*.78,exp(d.y*5.));
 c+=vec3(.55,.66,.72)*exp(-m*23.)*max(rip,.0)*.56;
 c+=vec3(.04,.15,.2)*smoothstep(1.17,1.43,rip);
 gl_FragColor=vec4(c,1.);}`
}))
lake.rotation.x=-PI/2;lake.position.y=-1/9;scene.add(lake)
// 实例化方块与带光晕的粒子。预分配后按帧复用。
const cube=new T.BoxGeometry(),mat=new T.Matrix4(),color=new T.Color()
function batch(n,lit){
 const m=new T.InstancedMesh(cube,lit?new T.MeshLambertMaterial():new T.MeshBasicMaterial(),n)
 scene.add(m);m.frustumCulled=false;m.count=0
 return m
}
const stone=batch(6000,true),neon=batch(3000,false)
// 保留场景深度，在固定镜头中逐渐擦除底色，露出画布下方的实机视频。
const reveal=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
 transparent:true,depthWrite:false,depthTest:false,uniforms:{mixAmount:{value:0}},
 blending:T.CustomBlending,blendSrc:T.ZeroFactor,blendDst:T.OneMinusSrcAlphaFactor,
 vertexShader:'void main(){gl_Position=vec4(position.xy,0.,1.);}',
 fragmentShader:'uniform float mixAmount;void main(){gl_FragColor=vec4(0.,0.,0.,mixAmount);}'
}))
reveal.frustumCulled=false
reveal.renderOrder=-2
scene.add(reveal)
const keys=batch(512,false)
keys.material.transparent=true
keys.renderOrder=-1
// 建筑表面按一格 16 像素重复程序纹理，实机材质由客户端负责。
const grain=new Uint8Array(16*16*4)
for(let j=0;j<256;j++){
 const v=220+Math.round(22*Math.sin(j*397.56))-(j%16===0||j<16?25:0)
 grain.set([v,v,v,255],j*4)
}
const tile=new T.DataTexture(grain,16,16)
tile.magFilter=tile.minFilter=T.NearestFilter
tile.wrapS=tile.wrapT=T.RepeatWrapping
tile.needsUpdate=true
stone.material.map=tile
stone.material.onBeforeCompile=shader=>{
 shader.vertexShader=shader.vertexShader.replace('#include <uv_vertex>',`
 #include <uv_vertex>
 vec3 span=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));
 vMapUv*=abs(normal.y)>.5?span.xz:(abs(normal.x)>.5?span.zy:span.xy);
 `)
}
function block(m,x,y,z,w,h,d,c,turn=0){
 if(w<=.001||h<=.001||d<=.001)return
 mat.makeRotationY(turn).scale(vec.set(w,h,d)).setPosition(x,y,z)
 m.setMatrixAt(m.count,mat);m.setColorAt(m.count++,color.setHex(c))
}
const vec=new T.Vector3()
const cyan=0x68faff,gold=0xffbd74,pink=0xff89be,ice=0xe3faff,ink=0x1e3155
const particles=new T.BufferGeometry()
const xyz=new Float32Array(26000*3),rgb=new Float32Array(xyz.length),sizes=new Float32Array(26000)
for(const [k,v,n] of [['position',xyz,3],['tint',rgb,3],['radius',sizes,1]])particles.setAttribute(k,new T.BufferAttribute(v,n))
const dust=new T.Points(particles,new T.ShaderMaterial({
 transparent:true,depthWrite:false,blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneFactor,
 blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor,uniforms:{height:{value:720}},
 vertexShader:`attribute vec3 tint;attribute float radius;varying vec3 c;uniform float height;
 void main(){vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;
 gl_PointSize=clamp(height*radius*projectionMatrix[1][1]/max(.12,-p.z),1.,220.);c=tint;}`,
 fragmentShader:`varying vec3 c;void main(){float r=length(gl_PointCoord-.5)*2.;
 gl_FragColor=vec4(c*(.13*exp(-4.*r*r)+.56*exp(-36.*r*r)+.82*exp(-185.*r*r)),1.);}`
}))
dust.frustumCulled=false;scene.add(dust)
let count=0,brightness=1
function point(x,y,z,r,c,a=1){
 a*=brightness
 if(a<=.001||r<=0)return
 const j=count*3;xyz[j]=x;xyz[j+1]=y;xyz[j+2]=z
 rgb[j]=(c>>16)/255*a;rgb[j+1]=((c>>8)&255)/255*a;rgb[j+2]=(c&255)/255*a
 sizes[count++]=r
}
const noise=n=>{const x=sin(n*127.11+42.83)*43758.54;return x-floor(x)}
function environment(s,Z,rose,dawn){
 uniforms.clock.value=s;uniforms.travel.value=Z;uniforms.rose.value=rose;uniforms.dawn.value=dawn
 scene.fog.color.setHex(0x295882).lerp(color.setHex(0x985275),rose).lerp(color.setHex(0xdd9873),dawn)
 for(let j=0;j<1500;j++){
  const a=noise(j)*tau,y=12+noise(j+330)*260
  point(260*cos(a),y,260*sin(a),.85+noise(4*j)*1.65,ice,.46+.29*sin(j+s))
 }
 for(let j=0;j<630;j++){
  const z=(noise(j*7)*170-Z%170+170)%170-35
  point((noise(j*8)-.5)*105,1+noise(j+61)*41+.9*sin(s*.6+j),z,.11+noise(j)*.27,j%5?ice:gold,.34+.32*sin(j+s*.75))
 }
 for(const [u,v,w,dx,dy,dz,name] of scenery){
  if(w-Z>210||w+dz-Z< -85)continue
  const x=u+(dx-1)/2,z=w+dz/2-Z,h=name.endsWith('_slab') ? .5 : dy
  const light=lights[name],c=light??palette[name]
  block(light?neon:stone,x,v+h/2,z,dx,h+(light ? .012 : 0),dz,c)
  if(light)point(x,v+h,z-dz/2,1.65,c,.48)
 }
}
const {boxes,displays,keyboard,corners,end}=createWorld(data,createMotion)
const scenery=boxes.concat(displays)
const lights={sea_lantern:0xbafff2,ochre_froglight:0xffdf94,pearlescent_froglight:0xffa5de}
const palette={smooth_quartz:0xeae8e1,black_concrete:0x141524,gray_concrete:0x505460,
 deepslate_tiles:0x26314a,prismarine_bricks:0x468781,blue_ice:0x76a6da,amethyst_block:0x9279b0,
 blue_terracotta:0x334365,packed_ice:0x8eb3ce,light_blue_terracotta:0x485678,purpur_block:0x996dba,
 polished_blackstone:0x202035,polished_blackstone_slab:0x29293f}
let showLead=true,showBacking=true
const audible=tr=>tr===0?showLead:showBacking
// 从这次起音开始，镜头已掠过琴键，后续音符只交给灯桥。
// 取相邻起音之间的空隙，兼容校时前后的落点。
const bridgeStart=43.2
function piano(s,Z){
 brightness=1
 for(const [a,n,tr,release] of data.notes){
  const q=s-a
  if(!audible(tr)||(a>=bridgeStart&&a<86)||q< -1.5||s>=(release??a+.45))continue
  const key=keyboard[n]
  if(!key)continue
  const [x,top,center,width,depth]=key
  const c=tr?gold:cyan, y=top+Math.max(0,-q)*6,z=center-Z
  if(q<0){
   block(keys,x,y+.45,z,.38,.9,.38,c,2*q)
   for(let j=0;j<12;j++){
    const r=.23+.45*noise(j+a),angle=j*2.4+q
    point(x+r*cos(angle),y+.5+noise(j+n)*1.6,z+r*sin(angle),.18+.14*noise(j),c,.7)
   }
  }else{
   block(keys,x,y+.02,z,width-.02,.06,depth-.02,c,0)
   for(let j=0;j<32&&q<.4;j++){
    const angle=j*2.4,r=q*(1+noise(j)*2)
    point(x+r*cos(angle),y+q*(6*noise(j)-q*2),z+r*sin(angle),.32,c,1-q/.4)
   }
  }
  point(x,y+.48,z,.84,c,.72*exp(-Math.max(q,0)*4))
 }
}
// 每个音符是轨迹上的落点。只在抵达后产生涟漪，避免提前闪亮。
function impact(x,y,z,age,c,gain){
 if(age<0||age>.55)return
 const f=gain*exp(-age*6)
 point(x,y,z,2.1,c,f)
 for(let j=0;j<32;j++){
  const angle=j*tau/32,r=.16+age*3.8
  point(x+r*cos(angle),y+age*(2*noise(j)-age*4),z+r*sin(angle),.22,c,f)
 }
}
function rivers(s,Z,alpha,twist){
 for(let i=0;i<2;i++){
  if(!audible(i))continue
  const seq=tracks[i],col=i?gold:cyan
  for(let j=1;j<seq.length;j++){
   const a=seq[j-1],b=seq[j],dt=b.s-a.s
   if(a.s>s+2.5||b.s<s-.62||b.z-a.z<.02)continue
   // 前方只预告少数落点。亮线跟随音符时间生长，尾部在半秒内消散。
   const steps=Math.max(24,Math.ceil((b.z-a.z)*10))
   for(let k=0;k<steps;k++){
    const u=k/steps,age=s-(a.s+dt*u)
    if(age< -2.5||age>.62)continue
    const [x,y,z]=ribbon(a,b,u,Z,i,twist)
    const hint=.17*sat(1+age/2.5)
    if(age<0){
     if(k%4===0)point(x,y,z+5,.24,col,alpha*hint)
    }else{
     const fade=alpha*exp(-5*age)
     point(x+.12*sin(j+k*3),y+.13*cos(j+k*2),z+5,.24,col,fade*.83)
     if(k%3===0)point(x+age*sin(k+j),y+age*2*noise(k),z+5,.21,ice,fade)
    }
    if(k===0){
     const size=alpha*(age<0?.23*sat(1+age/2.5):.44*exp(-4*age))
     block(neon,x,y,z+5,size,size,size,col)
     impact(x,y,z+5,age,col,alpha)
    }
   }
   if(a.s<=s&&s<b.s){
    const [x,y,z]=ribbon(a,b,(s-a.s)/dt,Z,i,twist)
    block(neon,x,y,z+5,.26,.26,.26,col,s*2)
    point(x,y,z+5,.75,ice,alpha*.65)
   }
  }
 }
}
function gate(z,r,c,alpha,spin){
 for(let i=0;i<144;i++){
  const a=i*tau/144+spin,x=r*cos(a),y=r+1+r*sin(a)
  point(x,y,z,.68,c,alpha)
  if(i%4===0)block(neon,x,y,z,.57*alpha,.57*alpha,.57*alpha,c,spin)
 }
}
// 琶音段按时间而非路程排布。即使相机停止前进，水滴仍沿独立轨迹落下。
function rain(s,alpha){
 for(const [at,n,i] of data.notes){
  if(!audible(i))continue
  const age=s-at
  if(at<104.5||at>125||age< -1.25||age>2.6)continue
  const x=(n-69)*.67,z=13+6*sin(at*1.43)+i*4,c=i?gold:cyan
  if(age<0){
   for(let j=0;j<25;j++){
    const u=sat(1+(age-j*.013)/1.25)
    point(x+3*(1-u)+.23*sin(j*2.4),.18+16*(1-u*u),z+6*(1-u)+.23*cos(j*2.4),.26+.2*noise(j),c,alpha*u*(1-j/28))
   }
   continue
  }
  impact(x,.19,z,age,c,alpha)
  const f=alpha*exp(-1.55*age)
  for(let j=0;j<86;j++){
   const a=tau*j/86,r=.25+age*3.7
   point(x+r*cos(a),.12,z+r*sin(a),.33,c,f)
  }
  for(let j=0;j<12;j++){
   const y=age*(5+noise(j)*4)-6*age*age
   if(y>0)point(x+age*cos(j*2.4),y,z+age*sin(j*2.4),.36,ice,f)
  }
 }
}
// 按实际音符挑选转折点，生成原创的悬空折线路径。
function trail(s,Z,alpha){
 for(let j=1;j<corners.length;j++){
  const a=corners[j-1],b=corners[j],dz=b.z-a.z,dx=b.x-a.x
  if(b.z-Z< -42||a.z-Z>125)continue
  const h=4+sin(j*.91)*.8,c=j%3?0xd8a2ff:gold
  const m=clamp((Z+6-a.z)/dz,0,1),rot=Math.atan2(dx,dz)
  if(m>0)block(neon,a.x+dx*m/2,5.22,a.z-Z+dz*m/2,.56*alpha,.35,Math.hypot(dx,dz)*m,ice,rot)
  if(m>0&&m<1){
   const x=a.x+dx*m
   block(neon,x,5.8,6,1.2*alpha,1.2*alpha,1.2*alpha,gold,s)
   point(x,6,6,4,gold,alpha)
  }
  for(let k=0;k<36;k++)point(b.x+2*cos(k),h+1+(k*.31+s*2)%6,b.z-Z+2*sin(k),.32,c,alpha*.6)
 }
}
function render(s,p,lead=true,backing=true,plate=0){
 showLead=lead
 showBacking=backing
 const Z=distance(s),rose=envelope(86,110,151,171,s),dawn=smooth(177,220,s)
 const twist=envelope(154,167,193,206,s),drops=envelope(102,104.6,122.5,126,s)
 const bridge=envelope(30,46,98,105,s),zig=envelope(116,125,151,164,s)
 const lines=envelope(70.6,81.91,103,105.6,s)+envelope(151,164,194,206,s)
 stone.count=neon.count=keys.count=count=0
 reveal.visible=plate>0
 reveal.material.uniforms.mixAmount.value=plate
 brightness=1-plate
 cam.position.set(...p.slice(0,3));cam.lookAt(...p.slice(3,6));cam.rotateZ(p[7]*PI/180)
 cam.fov=p[6];cam.updateProjectionMatrix()
 environment(s,Z,rose,dawn)
 if(Z<90)piano(s,Z)
 if(end-Z<130)piano(s,Z-end)
 if(bridge>0||twist>0){
  for(let j=floor(Z/2)-18;j<floor(Z/2)+62;j++){
   if(j*2<48||j*2>=1466||(j*2>=560&&j*2<940))continue
   const z=j*2-Z,fade=Math.max(bridge,twist)*sat((125-z)/66)*sat((j*2-4)/12)
   for(const side of [-1,1]){
    const x=side*Math.round(8+2*cos(j*.12)),y=1
    if(audible(side>0?1:0))block(neon,x,y,z,1.05*fade,.12,.65*fade,side>0?gold:cyan)
    if(j%4===0)point(x,y+.1,z,1.1,ice,fade)
   }
   if(j>=102&&j%34===0&&z> -22)gate(z,12,twist>.2?pink:cyan,fade*.36*sat((z+22)/12)*smooth(71,82,s),j)
  }
 }
 const lantern=envelope(35,43,72,82,s)
 if(lantern>0){
  for(const [at,n,tr] of data.notes){
   if(!audible(tr)||at<bridgeStart||at>86||at<s-5||at>s+14)continue
   const dt=s-at,z=distance(at)-Z,h=abs(n-57),pulse=data.bridgePulse
   const x=(tr?1:-1)*(pulse?2.8+h*.21:4+h*.31)
   const y=(pulse?5+h*.18:2.5+h*.21)+Math.max(0,dt)*1.5
   const f=lantern*sat(1-dt/4)*sat((dt+14)/7),c=tr?gold:cyan
   if(pulse && dt>=0 && dt<.55){
    const radius=.32+dt*2.7
    point(x,y,z,3.5,c,exp(-5*dt))
    for(let j=0;j<36;j++)point(x+radius*cos(j*tau/36),y+radius*sin(j*tau/36),z,.28,c,1-dt/.55)
   }
   block(neon,x,y,z,.69*f,1.15*f,.69*f,c,at)
   block(stone,x,y+.67*f,z,.86*f,.2*f,.86*f,ink,at)
   for(let r=0;r<8;r++)point(x+.52*cos(r*2.4+dt),y-.8-noise(r)*1.2,z+.52*sin(r*2.4+dt),.21,c,f*.6)
   point(x,y,z,2.4,c,f*.65)
   if(dt>=0&&dt<2)for(let j=0;j<90;j++){
    const a=tau*j/90
    point(x+dt*3*cos(a),.06,z+dt*3*sin(a),.28,c,f*(1-dt*.5))
   }
  }
 }
 if(lines>0)rivers(s,Z,lines,twist)
 if(drops>0)rain(s,drops)
 if(zig>0&&showLead)trail(s,Z,zig)
 for(const m of [stone,neon,keys]){
  m.instanceMatrix.needsUpdate=true
  if(m.instanceColor)m.instanceColor.needsUpdate=true
 }
 particles.setDrawRange(0,count)
 for(const a of Object.values(particles.attributes))a.needsUpdate=true
 dust.material.uniforms.height.value=renderer.domElement.height
 renderer.render(scene,cam)
}
function dispose(){
 const resources=new Set()
 scene.traverse(o=>{
  if(o.geometry)resources.add(o.geometry)
  if(o.material)resources.add(o.material)
  if(o.isInstancedMesh)resources.add(o)
 })
 resources.forEach(resource=>resource.dispose())
 tile.dispose()
 renderer.dispose()
}
return {render,dispose,scene,camera:cam}
}
if(typeof module!=='undefined')module.exports=createStage
