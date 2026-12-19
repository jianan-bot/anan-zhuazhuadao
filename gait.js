/* Finite world-space rendered puppy route. No CSS translation of character pixels. */
(() => {
 'use strict';
 const data=window.PAW_GAIT, actors=window.PawActors;
 if(!data||!actors)return;
 const img=document.getElementById('actorDog'),button=document.getElementById('touchDog'),screen=document.getElementById('fishScreen');
 const reduced=matchMedia('(prefers-reduced-motion:reduce)');
 const home=img.src,originalBox=button.getAttribute('style')||'';
 let epoch=0,timer=null,phase='idle',index=0,pending=null,loading=false,paused=false;
 const images=new Map(),sources=new Map();
 function preload(src){
  if(!images.has(src))images.set(src,(async()=>{
   let local=src;
   try{
    if(location.protocol==='http:'||location.protocol==='https:'){
     const response=await fetch(src);if(!response.ok)return false;
     const blob=await response.blob();if(!blob.type.startsWith('image/'))return false;
     local=URL.createObjectURL(blob);
    }
    const i=new Image();
    const loaded=await new Promise(resolve=>{i.onload=()=>resolve(true);i.onerror=()=>resolve(false);i.src=local;});
    if(!loaded){if(local!==src)URL.revokeObjectURL(local);return false;}
    sources.set(src,local);return true;
   }catch(_){if(local!==src)URL.revokeObjectURL(local);return false;}
  })());
  return images.get(src);
 }
 function visible(){return !document.hidden&&screen.classList.contains('show');}
 function reset(){
  ++epoch;clearTimeout(timer);timer=null;phase='idle';index=0;pending=null;loading=false;paused=false;
  img.src=home;img.dataset.action='idle';img.dataset.frame='0';img.dataset.playing='false';delete img.dataset.gaitRoot;
  button.setAttribute('style',originalBox);
 }
 function draw(){
  const f=data.frames[index];img.src=sources.get(f.src)||f.src;img.dataset.action='trip';img.dataset.frame=String(index);img.dataset.playing='true';img.dataset.gaitRoot=f.root.join(',');
  const [x,y,w,h]=f.hitbox;Object.assign(button.style,{left:x+'%',top:y+'%',width:w+'%',height:h+'%'});
 }
 function tick(token){
  timer=null;if(token!==epoch)return;
  if(!visible()){reset();return;}
  if(reduced.matches){paused=true;img.dataset.playing='false';return;}
  if(index>=data.frames.length){const action=pending;reset();if(action)actors.play('dog',action);return;}
  phase=data.frames[index].phase;draw();index++;timer=setTimeout(()=>tick(token),1000/data.fps);
 }
 async function start(){
  if(phase!=='idle'||loading||reduced.matches||!visible())return;
  // Preserve the existing immediate wag response before the short measured route.
  actors.play('dog','wag');phase='prelude';loading=true;const token=++epoch;
  const loaded=await Promise.all([Promise.all(data.frames.map(f=>preload(f.src))),new Promise(resolve=>setTimeout(resolve,1100))]);
  if(token!==epoch||!visible())return;
  loading=false;if(loaded[0].some(v=>!v)){reset();return;}
  index=0;tick(token);
 }
 window.PawGait={
  busy:()=>phase!=='idle'||loading,
  queue(action){pending=action;},
  cancel:reset,
  status:()=>({phase,index,loading,paused,timer:timer!==null,pending,epoch,root:img.dataset.gaitRoot||null})
 };
 // Capture prevents duplicate listeners from starting a second route or replacing the frames.
 button.addEventListener('click',e=>{if(reduced.matches&&phase==='idle')return;e.stopImmediatePropagation();start();},true);
 const originalClear=actors.clear;
 actors.clear=()=>{reset();originalClear();};
 document.addEventListener('visibilitychange',()=>{if(document.hidden)reset();});
 new MutationObserver(()=>{if(!screen.classList.contains('show'))reset();}).observe(screen,{attributes:true,attributeFilter:['class']});
 reduced.addEventListener('change',()=>{
  if(reduced.matches){clearTimeout(timer);timer=null;if(phase!=='idle'){paused=true;img.dataset.playing='false';}}
  else if(paused&&visible()){paused=false;tick(epoch);}
 });
 // Static image survives a mid-route reduce-motion change; no on-screen snap to home.
 // Existing actor reduced-motion handler runs first, so restore the current posed frame last.
 reduced.addEventListener('change',()=>{if(reduced.matches&&phase!=='idle'&&index>0){const saved=index;index--;draw();index=saved;img.dataset.playing='false';}});
})();
