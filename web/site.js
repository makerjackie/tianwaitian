const $ = sel => document.querySelector(sel)
const $$ = sel => [...document.querySelectorAll(sel)]
const art = (f,small=false) => 'art/'+f+(small?'-sm.webp':'.jpg')
const frames = [
 [1,'迎曦台',57,'朝阳照亮白衣人与石栏'],
 [118,'玉带桥',50,'石桥下翻卷的云海'],
 [250,'穿月门',73,'金龙环绕朱柱，白衣人仰望月门'],
 [344,'鹤入云',40,'四只白鹤掠过远山'],
 [535,'凌空阁',44,'朱柱之上横跨两阁的悬廊'],
 [681,'回望台',60,'松下的游人回望云中宫殿']
]
const pics = [['cover-16x9','横版封面 · 16∶9'],['cover-4x3','封面 · 4∶3'],...frames.slice(0,4),[405,'逐日'],...frames.slice(4),[720,'松间听风']]
let background=2, current=0, pending=0, world, worldPromise
let activeBg=$('#bg'), hiddenBg=$('#bgAlt')
const m=$('video')
const wash=$('#lightbox')
function buttonTray(id,list,select){
 const target=$(id)
 for (const [ix,[n,name]] of list.entries()){
  const b=document.createElement('button')
  b.className='thumb'
  b.setAttribute('aria-label',name)
  b.title=name
  const img=document.createElement('img')
  img.src=art(n,Number.isInteger(n))
  img.alt=''
  if(id==='#prints') img.loading='lazy'
  b.append(img)
  b.addEventListener('click',()=>select(ix))
  target.append(b)
 }
}
function indicate(selector,idx){
 $$(selector+' button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===idx)))
}
function showError(s){
 const t=$('#loading')
 t.textContent=s
 t.hidden=false
}
function changeBg(idx){
 if(idx===background)return
 background=idx
 const [f,name,focus,label]=frames[idx]
 $('#num').textContent=String(idx+1).padStart(2,'0')
 $('#caption').textContent=name
 indicate('#reel',idx)
 const k=++pending
 const next=new Image()
 next.onload=async()=>{
  try{await next.decode()}catch{}
  if(k!==pending)return
  hiddenBg.src=next.src
  hiddenBg.style.setProperty('--focus',focus+'%')
  hiddenBg.style.setProperty('--mobile-focus',focus+'%')
  hiddenBg.alt=label
  hiddenBg.classList.add('showing')
  activeBg.classList.remove('showing')
  activeBg.alt=''
  const tmp=activeBg
  activeBg=hiddenBg
  hiddenBg=tmp
 }
 next.onerror=()=>{if(k===pending)$('#caption').textContent='图片未载入'}
 next.src=f===250?'art/hero.webp':art(f)
}
function changePic(idx){
 current=idx
 const [f,name,,desc]=pics[idx]
 wash.classList.remove('zoomed')
 wash.scrollTo(0,0)
 $('#large').src=art(f)
 $('#large').alt=desc||name
 $('#titlePic').textContent=String(idx+1).padStart(2,'0')+'　/　'+pics.length+'　　'+name
 $('#download').href=art(f)
 $('#download').download='天外天-'+f+'.jpg'
 indicate('#prints',idx)
 $('#prints button[aria-pressed=true]').scrollIntoView({block:'nearest',inline:'center'})
}
$('#large').onclick=e=>{
 const b=e.target.getBoundingClientRect(),x=(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height
 if(wash.classList.toggle('zoomed'))wash.scrollTo(wash.scrollWidth*x-wash.clientWidth/2,wash.scrollHeight*y-wash.clientHeight/2)
}
buttonTray('#reel',frames,changeBg)
buttonTray('#prints',pics,changePic)
indicate('#reel',2)
function step(diff){
 if($('#stills').open)changePic((current+diff+pics.length)%pics.length)
 else if(!$('dialog[open]'))changeBg((background+diff+frames.length)%frames.length)
}
$$('[data-step]').forEach(b=>b.onclick=()=>step(Number(b.dataset.step)))
document.addEventListener('keydown',e=>{
 if(wash.classList.contains('zoomed')&&$('#stills').open)return
 if(e.key==='ArrowRight')step(1)
 if(e.key==='ArrowLeft')step(-1)
})
for(const el of [$('#home'),wash]){
 let start
 el.addEventListener('touchstart',e=>start=e.touches.length===1?e.touches[0]:null,{passive:true})
 el.addEventListener('touchend',e=>{
  if(!start||(el===wash&&el.classList.contains('zoomed')))return
  const t=e.changedTouches[0],dx=t.clientX-start.clientX,dy=t.clientY-start.clientY
  if(Math.abs(dx)>48&&Math.abs(dx)>Math.abs(dy)*1.7)step(dx>0?-1:1)
  start=null
 },{passive:true})
}
async function enter(){
 try{
  if(!worldPromise)worldPromise=import('./world.js').then(mod=>mod.createWorld($('#view')))
  world=await worldPromise
  if(!$('#walk').open)return
  world.start()
  $('#loading').hidden=true
  $('#tools').hidden=false
  $('#view').focus()
 }catch(err){
  console.error(err)
  worldPromise=null
  showError('未能打开三维场景。请检查网络，或使用支持 WebGL 2 的浏览器。')
 }
}
for(const [id,fn] of [['#poses','preset'],['#lights','light']]){
 $$(id+' button').forEach((b,i)=>b.onclick=()=>{
   world[fn](i)
   indicate(id,i)
   $('#view').focus()
 })
}
$$('[data-zoom]').forEach(b=>b.onclick=()=>world.zoom(Number(b.dataset.zoom)))
$('#resetView').onclick=()=>world.reset()
document.addEventListener('visibilitychange',()=>{
 if(!world||!$('#walk').open)return
 document.hidden?world.stop():world.start()
})
let timer
function awake(){
 $('#cinema').classList.remove('quiet')
 clearTimeout(timer)
 timer=setTimeout(()=>{if(!m.paused)$('#cinema').classList.add('quiet')},2800)
}
for(const evt of ['pointermove','pointerdown','focusin'])$('#cinema').addEventListener(evt,awake)
m.addEventListener('play',awake)
m.addEventListener('pause',awake)
m.addEventListener('error',()=>$('#movieLink').hidden=false)
// Some static hosts return the whole movie for a byte-range request.
// Use a seekable in-memory URL so moving the scrubber never resets playback.
let filmPromise,filmURL
async function loadFilm(){
 const bar=$('#buffer progress')
 const response=await fetch('./film.mp4')
 if(!response.ok)throw new Error('影片暂时无法载入')
 const bytes=Number(response.headers.get('content-length'))
 const chunks=[]
 let total=0
 if(response.body?.getReader){
  const input=response.body.getReader()
  while(true){
   const {done,value}=await input.read()
   if(done)break
   chunks.push(value)
   total+=value.byteLength
   if(bytes>0){
    const percentage=Math.min(100,Math.floor(100*total/bytes))
    bar.value=percentage
    $('#bufferText').textContent='载入影片　'+percentage+'%'
   }else bar.removeAttribute('value')
  }
 }else chunks.push(await response.blob())
 const file=new Blob(chunks,{type:'video/mp4'})
 if(!file.size||bytes>0&&file.size!==bytes)throw new Error('影片下载不完整')
 filmURL=URL.createObjectURL(file)
 return filmURL
}
async function playFilm(){
 $('#pressPlay').hidden=true
 if(!filmURL){
  $('#buffer').hidden=false
  try{
   if(!filmPromise)filmPromise=loadFilm()
   const url=await filmPromise
   if(!m.src)m.src=url
  }catch{
   filmPromise=null
   m.src='./film.mp4'
  }finally{$('#buffer').hidden=true}
 }
 if(!$('#cinema').open)return
 if(m.ended)m.currentTime=0
 m.focus()
 try{await m.play()}catch{if(m.paused)$('#pressPlay').hidden=false}
}
$('#pressPlay').onclick=playFilm
m.addEventListener('play',()=>$('#pressPlay').hidden=true)
window.addEventListener('pagehide',e=>{if(filmURL&&!e.persisted)URL.revokeObjectURL(filmURL)})
function openScreen(id){
 const dialog=$('#'+id)
 if(!dialog||dialog.open)return
 dialog.showModal()
 if(id==='cinema'){
  playFilm()
 }else if(id==='stills')changePic(0)
 else if(id==='walk')enter()
}
const valid=['cinema','walk','about','stills']
function locationChange(){
 const id=location.hash.slice(1)
 $$('dialog[open]').forEach(d=>{if(d.id!==id)d.close()})
 if(valid.includes(id))openScreen(id)
}
function quit(){
 if(history.state?.layer)history.back()
 else{
  history.replaceState(null,'',location.pathname+location.search)
  locationChange()
 }
}
for(const d of $$('dialog')){
 d.addEventListener('cancel',e=>{e.preventDefault();quit()})
 d.addEventListener('close',()=>{
  if(d.id==='walk')world?.stop()
  if(d.id==='cinema')m.pause()
 })
 if(d.id==='about')d.addEventListener('click',e=>{
   if(e.target!==d)return
   const r=d.getBoundingClientRect()
   if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)quit()
 })
}
$$('[data-open]').forEach(b=>b.onclick=()=>{
 history.pushState({layer:true},'','#'+b.dataset.open)
 openScreen(b.dataset.open)
})
$$('[data-close]').forEach(b=>b.onclick=quit)
window.addEventListener('popstate',locationChange)
window.addEventListener('hashchange',locationChange)
locationChange()
if(!document.fullscreenEnabled)$('#fs').hidden=true
$('#fs').onclick=async()=>{
 try{document.fullscreenElement?await document.exitFullscreen():await document.documentElement.requestFullscreen()}catch{$('#fs').hidden=true}
}
document.addEventListener('fullscreenchange',()=>{
 const full=!!document.fullscreenElement
 $('#fs use').setAttribute('href',full?'#shrink':'#full')
 $('#fs').title=full?'退出全屏':'全屏'
 $('#fs').setAttribute('aria-label',$('#fs').title)
})
for(let i=0;i<48;i++){
 const spark=document.createElement('i'),p=Math.random
 spark.style.left=(p()*96)+'%'
 spark.style.top=(12+90*p())+'%'
 spark.style.height=spark.style.width=(p()*1.9+.7)+'px'
 spark.style.animationDuration=(9+p()*14)+'s'
 spark.style.animationDelay=(-p()*24)+'s'
 $('#embers').append(spark)
}
