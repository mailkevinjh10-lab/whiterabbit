import {createDocumentScroll,clamp} from './scroll.js?v=bansko-stops-2';
import {createVideoClock,interpolate} from './video-clock.js?v=bansko-stops-2';
import {createDebug} from './debug.js?v=bansko-video-2';
import {createPageMotion} from './page-motion.js?v=bansko-films-2';
const root=document.getElementById('experience'),data=JSON.parse(document.getElementById('experience-data').textContent),config=data.journey;
const video=document.getElementById('journey-video'),poster=document.getElementById('journey-poster');
const stops=config.stops||[],stopEls=[...document.querySelectorAll('[data-stop]')];
const mapEl=document.getElementById('journey-map'),markers=[...document.querySelectorAll('[data-go-stop]')];
const sections=[...document.querySelectorAll('[data-chapter]')],rail=[...document.querySelectorAll('[data-go-chapter]')];
const asset=path=>{if(/^(https?:|blob:|data:)/.test(path))return path;const p=path.startsWith('/')?path:root.dataset.assetBase+path;return `${p}${p.includes('?')?'&':'?'}v=${root.dataset.version}`;};
const motion=matchMedia('(prefers-reduced-motion: reduce)'),mobile=matchMedia('(max-width:767px)').matches;
let filmBegun=false,clock=null,scroll=null,gallery=null,loadingGallery=false,raf=0,frames=0,last=0,enabled=false,closed=false,loadTimer=0,generation=0;
let state={mode:'static',tier:0,fps:0,progress:0,chapter:0,frames:0,drawCalls:0,slots:{}};
const debug=createDebug(()=>state);
const smooth=x=>{x=clamp(x);return x*x*(3-2*x);};
const styleValues=new Map();
const style=(key,value)=>{if(styleValues.get(key)!==value){root.style.setProperty(key,value);styleValues.set(key,value);}};
const pageMotion=createPageMotion(root,()=>enabled&&!motion.matches);
// Each stop's poster: shown in Still View and whenever the film is unavailable.
function loadPosters(){stopEls.forEach(el=>{const img=el.querySelector('.stop-poster');if(img&&!img.getAttribute('src'))img.src=img.dataset.src;});}
const clipOf=i=>stops[i]?.clip||{};
const sourceOf=i=>{const c=clipOf(i);return asset(mobile&&c.mobile_src?c.mobile_src:(c.src||config.src));};
const setStatus=status=>{root.dataset.mediaStatus=status;if(status==='error'||status==='poster')loadPosters();};
function start(){
 if(enabled)return;const token=++generation;enabled=true;root.dataset.mediaStatus='loading';document.body.classList.remove('flow-still');
 scroll?.destroy();scroll=createDocumentScroll(document.getElementById('exp-track'),sections,true,stopEls);
 clock=createVideoClock(video,config,status=>{setStatus(status);if(status==='error')console.warn('[Momentum] Film unavailable; the posters and booking remain available.');});
 filmBegun=false;const begin=()=>{if(!enabled||token!==generation||filmBegun)return;filmBegun=true;clock.source(sourceOf(scroll.stop<0?0:scroll.stop));
  // Only a film that never showed a frame is slow: readyState also dips below 2 while seeking.
  loadTimer=setTimeout(()=>{if(root.dataset.frame!=='true'&&video.readyState<2){setStatus('poster');console.warn('[Momentum] Slow film; showing the poster.');}},6000);};
 // Prioritize the single sharp opening image over motion and portfolio downloads.
 if(poster.complete)requestAnimationFrame(()=>requestAnimationFrame(begin));else {poster.addEventListener('load',begin,{once:true});poster.addEventListener('error',begin,{once:true});}
 document.getElementById('static-toggle').hidden=false;document.getElementById('play-descent').hidden=true;
}
function still(){generation++;enabled=false;filmBegun=false;clearTimeout(loadTimer);clock?.dispose();clock=null;root.dataset.frame='false';root.dataset.mediaStatus='poster';document.body.classList.add('flow-still');
 scroll?.destroy();scroll=createDocumentScroll(document.getElementById('exp-track'),sections,false,stopEls);
 document.getElementById('static-toggle').hidden=true;document.getElementById('play-descent').hidden=false;loadPosters();}
video.addEventListener('loadeddata',()=>{if(enabled){root.dataset.frame='true';root.dataset.mediaStatus='ready';}});
document.getElementById('static-toggle').addEventListener('click',()=>{still();scrollTo({top:0,behavior:'instant'});});
document.getElementById('play-descent').addEventListener('click',()=>{scrollTo({top:0,behavior:'instant'});start();});
motion.addEventListener('change',e=>{if(e.matches)still();});
async function bootGallery(){if(loadingGallery||gallery)return;loadingGallery=true;
 try{const {createFloatingGallery}=await import('./floating-gallery.js?v=bansko-films-2');if(!closed)gallery=createFloatingGallery(data.films.cards,asset);}catch(e){console.warn('[Momentum] Open the collection to watch films.',e.message);}}
const galleryObserver=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){bootGallery();galleryObserver.disconnect();}},{rootMargin:'450px'});
galleryObserver.observe(document.getElementById('ring'));
markers.forEach(b=>b.addEventListener('click',()=>scroll?.goCard(Number(b.dataset.goStop))));
if(motion.matches)still();else start();
function tick(time){if(closed)return;raf=requestAnimationFrame(tick);scroll.update(time);if(document.hidden)return;
 const chapter=scroll.chapter,stop=Math.max(0,scroll.stop),clip=clipOf(stop),galleryTop=scroll.tops[2];
 // Measure animated content before changing inherited stage styles. Avoid a
 // forced style/layout flush and repeated DOM mutations while the frame holds.
 pageMotion.update();gallery?.update(time,enabled&&!motion.matches);
 if(root.dataset.flowChapter!==String(chapter)){
  root.dataset.flowChapter=String(chapter);rail.forEach((b,i)=>b.setAttribute('aria-current',String(i===chapter)));
 }
 if(root.dataset.activeStop!==stops[stop]?.id){
  root.dataset.activeStop=stops[stop]?.id||'';stopEls.forEach((el,i)=>{el.classList.toggle('is-active',i===stop);el.toggleAttribute('data-active',i===stop);});
  markers.forEach((b,i)=>{if(i===stop)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');});
 }
 // The map belongs to the journey: shown over the hero and the seven stops only.
 const onJourney=String(chapter<=1);if(mapEl&&mapEl.dataset.visible!==onJourney)mapEl.dataset.visible=onJourney;
 const label=(chapter<=1&&stops[stop]?stops[stop].map_label:data.chapters[chapter]||'').toUpperCase(),status=document.getElementById('chapter-status');
 if(status.textContent!==label)status.textContent=label;
 const start=clip.start??0,end=clip.end??start,local=scroll.stopProgress,target=start+(end-start)*local;
 const duration=video.duration||9;style('--journey-x',`${interpolate(config.framing,clamp(target/duration)).toFixed(3)}%`);
 style('--stage-alpha',(1-smooth((scrollY-galleryTop)/(innerHeight*.6))).toFixed(4));
 if(clock&&filmBegun){clock.source(sourceOf(stop));clock.seek(target,start,end,time);}
 document.getElementById('mainNav').classList.toggle('is-scrolled',scrollY>30);
 const dt=last?time-last:16.67;last=time;frames++;
 state={mode:enabled?'video':'static',flow:true,progress:scroll.progress,filmProgress:scroll.filmProgress,journeyRange:scroll.journeyRange,chapter,
  stop,stopId:stops[stop]?.id,stopProgress:local,clip:{start,end,src:clip.src},tier:0,fps:1000/dt,frames,drawCalls:0,
  video:clock?.state??{ready:false,paused:true},galleryReady:!!gallery,galleryIndex:gallery?.active??0,slots:{},firstFrameMs:state.firstFrameMs??time};debug.update();
}
raf=requestAnimationFrame(tick);
document.addEventListener('visibilitychange',()=>{if(document.hidden){video.pause();gallery?.pause();gallery?.update(0,false);pageMotion.update();}});
addEventListener('pagehide',event=>{video.pause();gallery?.pause();if(!event.persisted){closed=true;cancelAnimationFrame(raf);clearTimeout(loadTimer);scroll?.destroy();clock?.dispose();gallery?.dispose();galleryObserver.disconnect();pageMotion.dispose();}});
addEventListener('pageshow',()=>{last=0;});
