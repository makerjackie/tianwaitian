// A scrub-able version of the same physical flight path as the Blender shot.
const rad=Math.PI/180
export function makeRide(route,redraw){
 const slider=document.querySelector('#clock')
 const play=document.querySelector('#glide')
 const readout=document.querySelector('#elapsed')
 let seconds=0,playing=false,active=false
 function update(){
  const s=Math.floor(seconds)
  slider.value=seconds
  readout.textContent='00:'+String(s).padStart(2,'0')
  play.setAttribute('aria-label',playing?'暂停飞行':'开始飞行')
  play.querySelector('use').setAttribute('href',playing?'#pause':'#play')
  slider.setAttribute('aria-valuetext',s+' 秒')
 }
 function toggle(){
  playing=!playing
  if(playing&&seconds>=30)seconds=0
  update()
  redraw()
 }
 play.addEventListener('click',toggle)
 slider.addEventListener('input',()=>{
  seconds=Number(slider.value)
  playing=false
  update()
  redraw()
 })
 return {
  get active(){return active},
  launch(start){
   active=start
   playing=start
   seconds=0
   document.querySelector('#ride').hidden=!start
   document.querySelector('#visit .hint').hidden=start
   update()
  },
  toggle,
  advance(dt){
   if(!active||!playing)return false
   seconds=Math.min(30,seconds+dt)
   if(seconds>=30)playing=false
   update()
   return true
  },
  camera(aspect,scale,az,el){
   const frame=Math.min(719,seconds*24)
   const i=Math.floor(frame),a=route[i],b=route[Math.min(719,i+1)]
   const [x,y,z,u,p,r,mm]=a.map((k,n)=>k+(b[n]-k)*(frame-i))
   const yaw=u*rad-az,pitch=Math.max(-1.48,Math.min(1.48,p*rad-el)),bank=r*rad
   const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch)
   const cb=Math.cos(bank),sb=Math.sin(bank)
   const forward=[sy*cp,cy*cp,sp]
   const rt=[cy,-sy,0],up=[-sy*sp,-cy*sp,cp]
   const aperture=Math.min(1.32,18/(mm*Math.max(1.04,aspect)))*scale
   return {eye:[x,y,z],basis:[
     ...rt.map((k,i)=>k*cb+up[i]*sb),
     ...up.map((k,i)=>k*cb-rt[i]*sb),
     ...forward
    ],lens:[aperture*aspect,aperture]}
  }
 }
}
