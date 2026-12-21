const chapters=[
 [18.25,'月下琴台',12],[46.75,'灯桥引路',37],[81.91,'星河疾行',76],
 [111,'星雨落湖',101],[130.06,'折线浮岛',119],[165.13,'双星穿梭',157],[209.17,'归潮',197]
]
const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'})
renderer.setPixelRatio(Math.min(1.35,devicePixelRatio))
view.append(renderer.domElement)
renderer.domElement.addEventListener('webglcontextrestored',()=>requestAnimationFrame(()=>refresh()))
view.ondblclick=()=>document.body.classList.toggle('wide')
const stage=createStage(T,renderer,data,createMotion,createWorld)
function render(p){
 const s=t
 stage.render(s,p)
 const active=chapters.findLastIndex(c=>s>=c[0])
 chapterButtons.forEach((btn,i)=>btn.classList.toggle('on',i===Math.max(0,active)))
}
const chaptersBar=document.createElement('div')
chaptersBar.id='chapters'
$('main').before(chaptersBar)
const chapterButtons=chapters.map(([s,name,pre],i)=>{
 const button=document.createElement('button')
 button.textContent=fmt(s).slice(0,5)+'  '+name
 button.title='点击定位，按住 Shift 点击从过渡前开始'
 button.onclick=e=>{loop=false;$('#loop').classList.remove('on');seek(e.shiftKey?pre:s);play()}
 chaptersBar.append(button);return button
})
const wide=document.createElement('button')
wide.textContent='纯画面  F';wide.onclick=()=>document.body.classList.toggle('wide')
chaptersBar.append(wide)
document.addEventListener('keydown',e=>{
 if(e.code==='KeyF'&&!$('dialog').open&&!e.target.matches('textarea,input'))wide.click()
})
