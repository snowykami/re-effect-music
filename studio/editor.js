'use strict'
const $=s=>document.querySelector(s), click=(id,f)=>$('#'+id).onclick=f
const original=$('#original'),pianoTrack=$('#piano')
let audio=original, playbackFrame
const view=$('#view'), tl=$('#timeline'), T=THREE
const duration=242.798, clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
const fmt=t=>new Date(Math.round(t*1000)).toISOString().slice(14,23)
const limits=[['横移 X',-80,80],['高度 Y',1,70],['前进 Z',-90,90],['目标 X',-80,80],['目标 Y',0,70],['目标 Z',-80,100],['视角 °',18,105],['横滚 °',-90,90]]
/*keyboard*/
let keys=initial, historyStack=[], t=18.25, draft=null, start=0, span=duration
let lo=17.8,hi=41.8,loop=false,trial=null
const at=()=>keys.find(k=>Math.abs(k.t-t)<.0005)
const sample=s=>sampleCamera(keys,s)
function validate(list){
 if(!Array.isArray(list)||!list.length||list.length>5000)throw Error('需要 1–5000 个关键帧')
 return list.map((k,i)=>{
  if(!Number.isFinite(k.t)||k.t<0||k.t>duration||(i&&k.t-list[i-1].t<.00099)||
     !Array.isArray(k.p)||k.p.length!==8||k.p.some((v,j)=>!Number.isFinite(v)||v<limits[j][1]||v>limits[j][2])||
     !['smooth','linear','cut'].includes(k.ease))throw Error('请检查第 '+(i+1)+' 帧的时间、顺序、参数范围或插值')
  return {...frame(k.t,k.p,k.ease),locked:k.locked===true}
 })
}
try{keys=validate(JSON.parse(localStorage.getItem(storage)))}catch{}
function saveLocal(){try{localStorage.setItem(storage,JSON.stringify(keys))}catch{message('浏览器无法保存，请导出镜头')}}
function message(s){$('#msg').textContent=s}
function commit(list){
 historyStack.push(keys); if(historyStack.length>60)historyStack.shift()
 keys=list;draft=null;saveLocal();refresh();message('已更新镜头轨，可撤销或导出。')
}
/*keyboard-scene*/
const inputs=limits.map(([name,min,max],i)=>{
 const row=document.createElement('label')
 row.innerHTML=name+'<input type="range"><input type="number">'
 $('#params').append(row)
 const pair=[...row.children]
 for(const input of pair){
  Object.assign(input,{min,max,step:.1})
  input.oninput=()=>{if(input.value!=='')adjust(i,clamp(+input.value,min,max),input)}
  input.onchange=()=>refresh()
 }
 return pair
})
$('#stamp').onchange=()=>{
 const k=at(),s=+Number($('#stamp').value).toFixed(3)
 if(!k||k.locked||trial)return
 if(!$('#stamp').value||s<0||s>duration||keys.some(v=>v!==k&&Math.abs(v.t-s)<.00099)){
  message('时间超出范围或与已有关键帧重叠');refresh();return
 }
 audio.pause()
 commit(keys.map(v=>v===k?{...k,t:s}:v).sort((a,b)=>a.t-b.t))
 seek(s)
}
function adjust(i,v,editing){
 if(at()?.locked||trial)return
 audio.pause();draft??=sample(t);draft[i]=v
 refresh(editing);message('临时取景 · 写入后保留，跳转或播放会放弃临时改动。')
}
function refresh(editing){
 const p=draft||sample(t),k=at(),blocked=!!trial||k?.locked
 render(p);draw()
 $('output').textContent=fmt(t)
 $('#mode').textContent=draft?'临时取景':k?'关键帧 '+(keys.indexOf(k)+1):'插值机位'
 for(const [i,pair] of inputs.entries())for(const input of pair){
  if(input!==editing)input.value=+p[i].toFixed(2)
  input.disabled=!!blocked
 }
 $('#stamp').disabled=!k||!!blocked||!!draft
 if(document.activeElement!==$('#stamp')||!audio.paused)$('#stamp').value=t.toFixed(3)
 $('#lock').textContent=k?.locked?'解锁':'锁定'
 $('#lock').disabled=!k||!!trial
 $('#add').disabled=!!blocked;$('#del').disabled=!!blocked||!k||keys.length===1
 $('#undo').disabled=!historyStack.length||!!trial
 $('#ease').disabled=!!blocked
 if(!draft)$('#ease').value=k?.ease||'smooth'
}
$('#ease').onchange=()=>{audio.pause();draft??=sample(t);refresh()}
function seek(s){
 draft=null;t=clamp(s,0,duration);audio.currentTime=t
 if(t<start||t>start+span)start=clamp(t-span/2,0,duration-span)
 refresh()
}
function pauseSeek(s){audio.pause();seek(s)}
function playing(){
 if(audio.paused)return
 t=audio.currentTime
 if(loop&&t>=hi)seek(lo)
 if(t>start+span)start=Math.min(t,duration-span)
 refresh();playbackFrame=requestAnimationFrame(playing)
}
function play(){
 draft=null
 if(loop&&(t<lo||t>=hi))seek(lo)
 else if(t>=duration-.001)seek(0)
 audio.play().catch(e=>message(e.message))
}
for(const track of [original,pianoTrack]){
 track.onplay=()=>{
  if(track!==audio)return
  cancelAnimationFrame(playbackFrame)
  $('#play').textContent='Ⅱ 暂停';playing()
 }
 track.onpause=()=>{
  if(track!==audio)return
  $('#play').textContent='▶ 播放'
  if(!draft&&Math.abs(t-audio.currentTime)>.002){t=audio.currentTime;refresh()}
 }
 track.onended=()=>{
  if(track!==audio)return
  if(loop){seek(lo);play()}else seek(duration)
 }
}
click('play',()=>audio.paused?play():audio.pause())
// 切换监听音源，沿用当前播放位置、速度和循环区间。
click('vocal',()=>{
 const previous=audio,resume=!previous.paused
 previous.pause()
 cancelAnimationFrame(playbackFrame)
 audio=previous===original?pianoTrack:original
 audio.playbackRate=previous.playbackRate
 audio.currentTime=previous.currentTime
 const button=$('#vocal')
 button.textContent=audio===original?'♫ 原唱':'♫ 钢琴'
 button.setAttribute('aria-pressed',String(audio===original))
 if(resume)audio.play().catch(e=>message(e.message))
})
click('prev',()=>pauseSeek(keys.filter(k=>k.t<t-.001).at(-1)?.t??0))
click('next',()=>pauseSeek(keys.find(k=>k.t>t+.001)?.t??duration))
click('loop',()=>{loop=!loop;$('#loop').classList.toggle('on',loop);draw()})
click('a',()=>{if(t<hi-.05)lo=t;else message('入点必须早于出点');draw()})
click('b',()=>{if(t>lo+.05)hi=t;else message('出点必须晚于入点');draw()})
$('#rate').onchange=e=>audio.playbackRate=parseFloat(e.target.value)
click('add',()=>{
 audio.pause()
 const k=frame(+t.toFixed(3),draft||sample(t),$('#ease').value)
 commit([...keys.filter(x=>x!==at()),k].sort((a,b)=>a.t-b.t))
})
click('del',()=>commit(keys.filter(x=>x!==at())))
click('lock',()=>commit(keys.map(x=>x===at()?{...x,locked:!x.locked}:x)))
click('reset',()=>{draft=null;refresh();message('已回到镜头轨')})
click('undo',()=>{audio.pause();keys=historyStack.pop();draft=null;saveLocal();refresh()})
function zoom(f){span=clamp(span*f,3,duration);start=clamp(t-span/2,0,duration-span);draw()}
click('plus',()=>zoom(.5));click('minus',()=>zoom(2));click('all',()=>zoom(100))
view.onpointerdown=e=>{audio.pause();view.setPointerCapture(e.pointerId)}
view.onpointermove=e=>{
 if(!view.hasPointerCapture(e.pointerId))return
 for(const [j,delta] of [[3,e.movementX],[4,e.movementY]]){
  adjust(j,clamp((draft||sample(t))[j]+delta*.06,limits[j][1],limits[j][2]))
 }
}
view.onwheel=e=>{e.preventDefault();adjust(6,clamp((draft||sample(t))[6]+e.deltaY*.03,18,105))}
const left=84,x=s=>left+(s-start)/span*(tl.clientWidth-left-12)
function draw(){
 const c=tl.getContext('2d'),w=tl.clientWidth,h=tl.clientHeight
 c.setTransform(devicePixelRatio,0,0,devicePixelRatio,0,0)
 function rect(a,b,d,e,color){c.fillStyle=color;c.fillRect(a,b,d,e)}
 function label(s,a,b,color='#abbad0'){c.fillStyle=color;c.fillText(s,a,b)}
 c.font='12px system-ui'
 rect(0,0,w,h,'#131a26')
 const dy=(h-32)/5
 ;['镜头','歌词行首','钢琴 Ⅰ','钢琴 Ⅱ','原唱'].forEach((s,i)=>{
  label(s,14,37+dy*(i+.5));rect(left,32+i*dy,w-left,dy-2,i%2?'#192536':'#202a3b')
 })
 c.save();c.beginPath();c.rect(left-5,0,w-left+5,h);c.clip()
 const step=[.5,1,2,5,10,15,30,60].find(v=>v/span*(w-left)>65)||60
 for(let s=Math.ceil(start/step)*step;s<=start+span;s+=step){
  rect(x(s),23,1,h,'#334057');label(fmt(s).slice(0,step<1?7:5),x(s)+2,17)
 }
 rect(x(lo),25,x(hi)-x(lo),4,loop?'#80ebd6':'#546e78')
 if(loop)rect(x(lo),30,x(hi)-x(lo),h,'#5ce6c710')
 for(const [i,k] of keys.entries()){
  c.save();c.translate(x(k.t),32+dy/2);c.rotate(Math.PI/4)
  rect(-5,-5,10,10,k.locked?'#ffce86':at()===k?'#fff':'#beabff');c.restore()
 }
 for(const s of data.marks)rect(x(s),36+dy,3,dy-10,'#d69cde')
 for(const [s,n,i] of data.notes)rect(x(s),32+dy*(2+i)+clamp((85-n)/57,.03,.8)*dy,Math.max(2,x(.13)-x(0)),3,i?'#f2bd77':'#6bdacc')
 data.wave.forEach((a,i)=>rect(x(i*duration/data.wave.length),32+dy*(4.5-a*.75),Math.max(1,duration/data.wave.length/span*w),dy*a*1.5,'#8096bb'))
 rect(x(t),0,1.5,h,'#ff9666');rect(x(t)-4,0,9,7,'#ff9666');c.restore()
}
function scrub(e,snap){
 const px=e.clientX-tl.getBoundingClientRect().left
 const lane=Math.floor((e.offsetY-32)/((tl.clientHeight-32)/5))
 const src=lane===0?keys.map(k=>k.t):lane===1?data.marks:[]
 const k=snap&&src.filter(v=>Math.abs(x(v)-px)<7).sort((a,b)=>Math.abs(x(a)-px)-Math.abs(x(b)-px))[0]
 pauseSeek(typeof k==='number'?k:start+clamp((px-left)/(tl.clientWidth-left-12),0,1)*span)
}
tl.onpointerdown=e=>{tl.setPointerCapture(e.pointerId);scrub(e,true)}
tl.onpointermove=e=>{if(tl.hasPointerCapture(e.pointerId))scrub(e,false)}
tl.onwheel=e=>{e.preventDefault();start=clamp(start+(e.deltaX+e.deltaY)*span/1400,0,duration-span);draw()}
new ResizeObserver(()=>{
 const w=Math.min(view.clientWidth,view.clientHeight*16/9)
 renderer.setSize(w,w*9/16)
 tl.width=tl.clientWidth*devicePixelRatio;tl.height=tl.clientHeight*devicePixelRatio
 refresh()
}).observe(view)
document.onkeydown=e=>{
 if($('dialog').open||['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return
 if(e.code==='KeyM'&&!e.repeat&&!e.metaKey&&!e.ctrlKey&&!e.altKey)$('#vocal').click()
 if(e.code==='Space'){e.preventDefault();$('#play').click()}
 if(['ArrowLeft','ArrowRight'].includes(e.code)){e.preventDefault();pauseSeek(t+(e.code==='ArrowLeft'?-1:1)/60)}
}
const dialog=$('dialog'), area=$('textarea')
click('save',()=>{
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(keys,null,2)],{type:'application/json'}))
 a.download='midnight-camera.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
})
function endTrial(accept){
 audio.pause()
 const proposed=keys
 keys=trial.original;loop=trial.loop;trial=null
 $('#loop').classList.toggle('on',loop)
 $('#ai').textContent='✧ AI 提案';$('#load').textContent='导入'
 if(accept)commit(proposed)
 else{refresh();message('提案已放弃，原镜头不变。')}
}
function edit(ai){
 audio.pause();draft=null;refresh()
 $('#title').textContent=ai?'AI 运镜提案 · '+fmt(lo)+' – '+fmt(hi):'导入整条镜头轨'
 $('#explain').textContent=ai?'复制选段给对话中的 AI，附上运镜要求。将返回的关键帧数组粘在这里试听。预填内容为本地推近示例，不调用在线模型。锁定帧自动保留。':'粘贴导出的 JSON 数组。整轨替换也支持撤销。'
 $('#error').textContent='';$('#context').hidden=!ai
 $('#audition').textContent=ai?'试听提案':'导入'
 const mid=(lo+hi)/2,p=sample(mid);p[6]=Math.max(18,p[6]-9)
 const segment=keys.filter(k=>lo<=k.t&&k.t<=hi)
 const anchors=[lo,hi].filter(s=>!segment.some(k=>Math.abs(k.t-s)<.001)).map(s=>frame(s,sample(s)))
 area.value=ai?JSON.stringify([...segment,...anchors,...(segment.some(k=>Math.abs(k.t-mid)<.001)?[]:[frame(mid,p)])].sort((a,b)=>a.t-b.t),null,2):''
 click('context',async()=>{
  const prompt='为 Endless Dreams 水上琴台改写选段镜头，只返回按秒升序排列的 JSON 数组。每项 {t,p,ease,locked}。p 依次为相机 XYZ、目标 XYZ、垂直视角度数、横滚角度。范围 '+JSON.stringify(limits)+'。ease 取 smooth、linear 或 cut，表示出段方式。锁帧不可改。'+cameraSpace+'保留边界机位。'+JSON.stringify({lo,hi,keys:[...segment,...anchors].sort((a,b)=>a.t-b.t),lyrics:data.marks.filter(s=>s>=lo&&s<=hi),notes:data.notes.filter(([s])=>s>=lo&&s<=hi)})
  try{await navigator.clipboard.writeText(prompt);$('#error').textContent='选段已复制，只含时间、音高和机位数据。'}
  catch{area.value=prompt;area.select();$('#error').textContent='请用 ⌘C 复制选区，再粘贴 AI 返回的数组。'}
 })
 click('audition',()=>{
  try{
   const parsed=validate(JSON.parse(area.value))
   if(!ai){commit(parsed);dialog.close();pauseSeek(parsed[0].t);return}
   if(parsed.some(k=>k.t<lo||k.t>hi))throw Error('提案超出选段')
   const fixed=keys.filter(k=>k.locked||k.t<lo||k.t>hi)
   const replacement=parsed.filter(k=>!fixed.some(s=>Math.abs(s.t-k.t)<.001))
   const proposed=validate([...fixed,...replacement,...anchors.filter(k=>!replacement.some(s=>Math.abs(s.t-k.t)<.001))].sort((a,b)=>a.t-b.t))
   trial={original:keys,loop};keys=proposed;loop=true;dialog.close()
   $('#loop').classList.add('on');$('#ai').textContent='采用提案';$('#load').textContent='放弃提案'
   message('正在试听提案，尚未写入。');seek(lo);play()
  }catch(e){$('#error').textContent=e.message}
 })
 dialog.showModal()
}
click('ai',()=>trial?endTrial(true):edit(true))
click('load',()=>trial?endTrial(false):edit(false))
click('cancel',()=>dialog.close())
original.onloadedmetadata=()=>{if(audio===original)seek(t)}
if(audio.readyState)seek(t)
