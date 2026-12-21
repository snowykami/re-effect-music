// 使用琴台中心线作局部 X 原点，Z 朝向远端双环。
const renderer=new T.WebGLRenderer({antialias:true}), scene=new T.Scene(), cam=new T.PerspectiveCamera(48,16/9,.08,500)
view.append(renderer.domElement)
renderer.setPixelRatio(Math.min(devicePixelRatio,1.6))
scene.fog=new T.FogExp2(0x374776,.008)
scene.add(new T.HemisphereLight(0xe3eeff,0x7275aa,1.7))
const sun=new T.DirectionalLight(0xffeddb,2.2);sun.position.set(-20,35,-10);scene.add(sun)
const box=new T.BoxGeometry(),matrix=new T.Matrix4()
function cubes(items,color,bright=false){
 const mat=bright?new T.MeshBasicMaterial({color}):new T.MeshStandardMaterial({color})
 const mesh=new T.InstancedMesh(box,mat,items.length)
 items.forEach(([x,y,z,w,h,d],i)=>mesh.setMatrixAt(i,matrix.makeScale(w,h,d).setPosition(x,y,z)))
 scene.add(mesh)
}
;[0xe4e8fa,0x161730,0x27354c,0x8bffff,0x47aab5,0xffcc78,0x64bdef,0xad89eb].forEach((c,i)=>{
 cubes(data.blocks.filter(b=>b[3]===i).map(([x,y,z])=>[x-23,y+.5,z+.5,.99,.99,.99]),c,i===3||i===5)
})
const sky=new T.Mesh(new T.SphereGeometry(380,48,24),new T.ShaderMaterial({
 side:T.BackSide,vertexShader:'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec3 v;void main(){float h=normalize(v).y;gl_FragColor=vec4(mix(vec3(.035,.055,.15),vec3(.38,.48,.75),exp(-abs(h)*5.)),1.);}'
}));scene.add(sky)
const sea=new T.Mesh(new T.PlaneGeometry(600,600),new T.MeshBasicMaterial({color:0x142944}))
sea.rotation.x=-Math.PI/2;sea.position.y=-.03;scene.add(sea)
let seed=89
function rand(){seed=seed*16807%2147483647;return seed/2147483647}
let hills=[],stars=[],ripples=[]
for(let i=0;i<280;i++){
 const a=i*.1,r=108+rand()*45,h=4+12*rand()+9*Math.sin(a*5)
 hills.push([r*Math.sin(a),0,r*Math.cos(a),10,h*2,9])
}
for(let i=0;i<2100;i++)stars.push([rand()*440-220,rand()*140+6,rand()*440-220,.24,.24,.24])
for(let i=0;i<1700;i++)ripples.push([rand()*170-85,0,rand()*180-80,rand()*2,.012,.04])
cubes(hills,0x253059);cubes(stars,0xbcd5ff,true);cubes(ripples,0x396084,true)
const lights=[0x88ffff,0xffcc80].map(color=>{
 const m=new T.InstancedMesh(box,new T.MeshBasicMaterial({color}),data.notes.length)
 m.frustumCulled=false;scene.add(m);return m
})
function render(p){
 cam.position.set(...p.slice(0,3));cam.lookAt(...p.slice(3,6));cam.rotateZ(p[7]*Math.PI/180)
 cam.fov=p[6];cam.updateProjectionMatrix()
 lights.forEach(m=>m.count=0)
 for(const [when,n,i] of data.notes){
  const dt=when-t
  if(dt<-.7||dt>3)continue
  const m=lights[i],x=clamp((n-60)*.57,-20,20),q=.32*(dt<0?1+dt/.7:1)
  const road=t>=61.39&&t<205
  const z=road?10+((when*3)%26):3
  m.setMatrixAt(m.count++,matrix.makeScale(q,q*(1+Math.max(dt,0)*2),q).setPosition(road?x*.48:x,3+Math.max(dt,0)*6,z))
 }
 lights.forEach(m=>m.instanceMatrix.needsUpdate=true)
 renderer.render(scene,cam)
}
