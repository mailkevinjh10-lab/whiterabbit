/** Browser proof for the seven-stop journey (GAPS.md G-03, G-05).
 * Starts its own empty-database server on a free port, drives installed Chrome
 * through Playwright (found as scripts/check_video_journey.mjs finds it),
 * checks 1440x900 and 375x812, stops the server, exits non-zero on any failure.
 * Usage: node scripts/check_seven_stops.mjs --group scroll|reverse|fallback|cards|map|keyboard|book|thumb|showcase|all
 */
import fs from 'node:fs/promises';
import {existsSync,readdirSync} from 'node:fs';
import net from 'node:net';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const out=path.join(root,'.runs/2026-11-28-run/evidence/seven-stops');
const python=process.env.MOMENTUM_PYTHON||'C:/Users/Dan/dan_file/white-rabbit/.venv/Scripts/python.exe';
const arg=process.argv.indexOf('--group');
const group=arg>0?process.argv[arg+1]:'scroll';
const GROUPS=['scroll','reverse','fallback','cards','map','keyboard','book','thumb','showcase'];
const views=group==='thumb'?[{width:375,height:812}]:[{width:1440,height:900},{width:375,height:812}];
const EPS=.0015;
await fs.mkdir(out,{recursive:true});

let pw;try{pw=await import('playwright');}catch{
 const cache=path.join(process.env.LOCALAPPDATA,'npm-cache/_npx');
 const found=readdirSync(cache).map(x=>path.join(cache,x,'node_modules/playwright/index.mjs')).find(existsSync);
 if(!found)throw Error('Playwright not found in the npx cache');
 pw=await import(pathToFileURL(found));
}

const freePort=()=>new Promise((resolve,reject)=>{const s=net.createServer();s.unref();s.on('error',reject);s.listen(0,'127.0.0.1',()=>{const {port}=s.address();s.close(()=>resolve(port));});});
async function startServer(extra=[]){
 const port=await freePort(),base=`http://127.0.0.1:${port}`;
 const child=spawn(python,[path.join(root,'scripts/serve_experience_check.py'),String(port),...extra],{cwd:root,stdio:['ignore','pipe','pipe'],windowsHide:true});
 let log='';child.stdout.on('data',d=>log+=d);child.stderr.on('data',d=>log+=d);
 for(let i=0;i<300;i++){
  if(child.exitCode!==null)throw Error('Server exited early:\n'+log);
  try{const r=await fetch(base+'/');if(r.status===200)return {child,base};}catch{}
  await new Promise(r=>setTimeout(r,200));
 }
 child.kill();throw Error('Server did not start:\n'+log);
}

const report={group,date:new Date().toISOString(),browser:'Installed Google Chrome, headless',views:[],errors:[],failed:[],expectedFailures:[],lines:[],pass:false};
let server=null,browser=null;

async function open(viewport,options={}){
 const context=await browser.newContext({viewport,...options});const page=await context.newPage();
 const errors=[],failed=[];page.blockedMedia=false;
 page.on('pageerror',e=>{errors.push(e.message);console.error('page error: '+e.message);});
 page.on('console',m=>{if(m.type()!=='error')return;
  if(page.blockedMedia&&m.text()==='Failed to load resource: net::ERR_FAILED')report.expectedFailures.push({console:m.text(),reason:'film deliberately blocked'});
  else {errors.push(m.text());console.error('console error: '+m.text());}});
 page.on('requestfailed',r=>{const detail={url:r.url(),error:r.failure()?.errorText};
  // Chrome aborts superseded media range requests while seeking; that is not a failure.
  if(r.url().includes('.mp4')&&(detail.error==='net::ERR_ABORTED'||page.blockedMedia))report.expectedFailures.push(detail);else failed.push(detail);});
 page.on('response',r=>{if(r.status()>=400)failed.push({url:r.url(),status:r.status()});});
 return {context,page,errors,failed};
}
// Polling through evaluate keeps the page's policy free of unsafe-eval.
async function until(page,fn,arg,tries=400){for(let i=0;i<tries;i++){try{if(await page.evaluate(fn,arg))return;}catch(e){if(!e.message.includes('Execution context was destroyed'))throw e;}await page.waitForTimeout(60);}throw Error('Browser condition timed out: '+fn.toString());}
const frames=page=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
async function load(page,route='/'){await page.goto(server.base+route,{waitUntil:'domcontentloaded'});await until(page,()=>!!window.__experience&&window.__experience.frames>1);}
const manifest=page=>page.evaluate(()=>JSON.parse(document.getElementById('experience-data').textContent).journey.stops);
// Scroll positions inside each stop's span, measured from the rendered layout.
const samplePoints=page=>page.evaluate(()=>{
 const half=innerHeight*.5,stops=[...document.querySelectorAll('[data-stop]')].map(el=>el.getBoundingClientRect());
 const anchors=stops.map((r,i)=>i?r.top+scrollY-half:0);anchors.push(stops.at(-1).bottom+scrollY-half);
 const points=[];for(let i=0;i<stops.length;i++)for(const f of [.08,.3,.55,.8,.96])points.push(Math.round(anchors[i]+(anchors[i+1]-anchors[i])*f));
 return points;
});
async function at(page,y){
 await page.evaluate(y=>scrollTo({top:y,behavior:'instant'}),y);await frames(page);
 await until(page,y=>{const s=window.__experience,v=s.video;return Math.abs(scrollY-Math.min(y,document.documentElement.scrollHeight-innerHeight))<2&&v?.ready&&!v.seeking&&Math.abs(v.current-v.desired)<.019;},y);
 await frames(page);
 return page.evaluate(()=>{const s=window.__experience;return {y:scrollY,stop:s.stop,stopId:s.stopId,clip:s.clip,current:s.video.current,desired:s.video.desired,mediaStatus:document.getElementById('experience').dataset.mediaStatus};});
}
const collapse=list=>list.filter((x,i)=>i===0||x!==list[i-1]);
const tag=v=>`${v.width}x${v.height}`;
async function noSideways(page){assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,'page scrolls sideways');}
function finish(view,errors,failed){
 report.errors.push(...errors);report.failed.push(...failed);
 assert.deepEqual(errors,[],'console errors');assert.deepEqual(failed,[],'failed requests');
}

async function walk(viewport,direction){
 const {context,page,errors,failed}=await open(viewport);
 await load(page);
 await until(page,()=>window.__experience.mode==='video'&&window.__experience.video?.ready);
 const stops=await manifest(page),ids=stops.map(s=>s.id);
 assert.equal(stops.length,7,'seven stops in the manifest');
 assert.equal(await page.locator('[data-stop]').count(),7,'seven stop sections on the page');
 let points=await samplePoints(page);
 if(direction==='reverse'){
  // Start below the journey (films, packages, finale), then climb back up.
  await page.evaluate(()=>scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'}));await frames(page);await page.waitForTimeout(300);
  points=[...points].reverse();
 }
 const samples=[],shots=new Set();
 for(const y of points){
  const s=await at(page,y);samples.push(s);
  const stop=stops[s.stop];
  assert.equal(s.stopId,stop.id);
  assert.equal(s.clip.start,stop.clip.start);assert.equal(s.clip.end,stop.clip.end);
  assert.ok(s.current>=stop.clip.start-EPS&&s.current<=stop.clip.end+EPS,`${stop.id}: film time ${s.current} outside ${stop.clip.start}-${stop.clip.end}`);
  assert.ok(await page.locator(`[data-stop="${stop.id}"]`).evaluate(el=>el.classList.contains('is-active')),`${stop.id} section marked active`);
  if(!shots.has(stop.id)){shots.add(stop.id);await page.screenshot({path:path.join(out,`${direction}-${tag(viewport)}-${s.stop+1}-${stop.id}.png`)});}
 }
 await noSideways(page);
 const order=collapse(samples.map(s=>s.stopId)),want=direction==='reverse'?[...ids].reverse():ids;
 assert.deepEqual(order,want,`stops active in ${direction==='reverse'?'reverse ':''}order`);
 await page.waitForTimeout(400);await context.close();
 finish(viewport,errors,failed);
 report.views.push({viewport,direction,order,samples});
 const line=`PASS ${direction} ${tag(viewport)}: stops active in ${direction==='reverse'?'reverse ':''}order ${order.join(', ')}; film time inside each stop's start and end at ${samples.length} positions; ${errors.length} console errors; ${failed.length} failed requests`;
 report.lines.push(line);console.log(line);
}

async function postersAndCards(page,viewport,label){
 const stops=await manifest(page);
 assert.equal(await page.locator('[data-stop]').count(),7);
 for(const [i,stop] of stops.entries()){
  const section=page.locator(`[data-stop="${stop.id}"]`);
  await section.scrollIntoViewIfNeeded();await frames(page);
  const img=section.locator('.stop-poster');
  await until(page,id=>{const im=document.querySelector(`[data-stop="${id}"] .stop-poster`);return im.complete&&im.naturalWidth>0;},stop.id);
  assert.equal(await img.isVisible(),true,`${stop.id} poster visible`);
  const src=await img.getAttribute('src');assert.ok(src.includes(stop.clip.poster),`${stop.id} poster is its slot poster`);
  assert.equal(await section.locator('h2').textContent(),stop.title);assert.equal(await section.locator('h2').isVisible(),true);
  assert.equal((await section.locator('.stop-line').first().textContent()).trim(),stop.lines[0]);
  await page.screenshot({path:path.join(out,`fallback-${label}-${tag(viewport)}-${i+1}-${stop.id}.png`)});
 }
 await noSideways(page);
 // Still usable: stop 7's button reaches the packages page.
 const book=page.locator('[data-stop="book"] a.exp-button');
 assert.equal(await book.getAttribute('href'),'/packages');
 await book.click();await page.waitForURL('**/packages');
 assert.equal((await page.request.get(server.base+'/packages')).status(),200);
}

async function fallback(viewport){
 const reduced=await open(viewport,{reducedMotion:'reduce'});const requests=[];reduced.page.on('request',r=>requests.push(r.url()));
 await load(reduced.page);
 assert.equal(await reduced.page.evaluate(()=>window.__experience.mode),'static');
 await postersAndCards(reduced.page,viewport,'reduced');
 assert.equal(requests.some(x=>x.includes('.mp4')),false,'no film requested with reduced motion');
 await reduced.context.close();finish(viewport,reduced.errors,reduced.failed);
 let line=`PASS fallback ${tag(viewport)} reduced motion: 7 posters with their cards, no film requested, booking button works; ${reduced.errors.length} console errors; ${reduced.failed.length} failed requests`;
 report.lines.push(line);console.log(line);

 const blocked=await open(viewport);blocked.page.blockedMedia=true;await blocked.page.route('**/*.mp4*',r=>r.abort('failed'));
 await load(blocked.page);
 await until(blocked.page,()=>['error','poster'].includes(document.getElementById('experience').dataset.mediaStatus));
 await postersAndCards(blocked.page,viewport,'blocked');
 await blocked.context.close();finish(viewport,blocked.errors,blocked.failed);
 line=`PASS fallback ${tag(viewport)} film blocked: 7 posters with their cards, booking button works; ${blocked.errors.length} console errors; ${blocked.failed.length} failed requests`;
 report.lines.push(line);console.log(line);
 report.views.push({viewport,reduced:true,blocked:true});
}

// Card wording comes straight from GAPS.md G-04, not from the manifest under test.
async function cardWording(){
 const gaps=await fs.readFile(path.join(root,'GAPS.md'),'utf8');
 const section=gaps.split(/^## /m).find(x=>x.startsWith('G-04'));assert.ok(section,'GAPS.md has G-04');
 const cards=[...section.matchAll(/^\d+\. `([^`]+)` \/ `([^`]+)`(?: Button: `([^`]+)`)?/gm)].map(m=>({title:m[1],line:m[2],button:m[3]||null}));
 assert.equal(cards.length,7,'G-04 lists seven cards');return cards;
}
async function cards(viewport){
 const wording=await cardWording();
 const {context,page,errors,failed}=await open(viewport);
 await load(page);
 await until(page,()=>window.__experience.mode==='video'&&window.__experience.video?.ready);
 const stops=await manifest(page);assert.equal(stops.length,7,'seven stops in the manifest');
 assert.equal(await page.locator('.stop-card').count(),7,'seven cards on the page');
 // Positions from just after the stop's top reaches mid-screen (when it turns
 // active; stop 1 is also active over the hero, where its card is not yet in
 // view) to just before the next stop takes over.
 const spans=await page.evaluate(()=>{const half=innerHeight*.5,r=[...document.querySelectorAll('[data-stop]')].map(el=>el.getBoundingClientRect());
  return r.map((b,i)=>[b.top+scrollY-half,i<r.length-1?r[i+1].top+scrollY-half:b.bottom+scrollY-half]);});
 const seen=[];
 for(const [i,stop] of stops.entries()){
  for(const f of [.04,.5,.94]){
   const [a,b]=spans[i],s=await at(page,Math.round(a+(b-a)*f));assert.equal(s.stopId,stop.id,`stop ${stop.id} active at sample ${f}`);
   // Wait for the card fade to settle, then count what is showing.
   await until(page,()=>{const cs=[...document.querySelectorAll('.stop-card')].map(c=>getComputedStyle(c));return cs.every(c=>c.opacity==='1'||c.opacity==='0')&&cs.filter(c=>c.visibility==='visible'&&c.opacity!=='0').length===1;});
   const shown=await page.evaluate(()=>[...document.querySelectorAll('[data-stop]')].filter(el=>{const c=getComputedStyle(el.querySelector('.stop-card'));return c.visibility==='visible'&&Number(c.opacity)>0;}).map(el=>el.dataset.stop));
   assert.deepEqual(shown,[stop.id],`only ${stop.id}'s card shows`);
   const card=page.locator(`[data-stop="${stop.id}"] .stop-card`);
   assert.equal(await card.isVisible(),true,`${stop.id} card visible`);
   const box=await card.boundingBox();assert.ok(box&&box.y<viewport.height&&box.y+box.height>0,`${stop.id} card on screen`);
   const want=wording[i];
   assert.equal((await card.locator('h2').textContent()).trim(),want.title,`${stop.id} title`);
   const lines=(await card.locator('.stop-line').allTextContents()).map(x=>x.trim());
   assert.deepEqual(lines,[want.line],`${stop.id} line`);
   const buttons=card.locator('a.exp-button');
   if(want.button){assert.equal(await buttons.count(),1);assert.equal((await buttons.innerText()).replace('↗','').trim(),want.button,`${stop.id} button`);assert.equal(await buttons.getAttribute('href'),'/packages');}
   else assert.equal(await buttons.count(),0,`${stop.id} has no button`);
   if(f===.5){await page.screenshot({path:path.join(out,`cards-${tag(viewport)}-${i+1}-${stop.id}.png`)});seen.push({stop:stop.id,title:want.title,line:want.line,button:want.button,shown});}
  }
 }
 await noSideways(page);
 await page.waitForTimeout(400);await context.close();
 finish(viewport,errors,failed);
 report.views.push({viewport,cards:seen});
 const line=`PASS cards ${tag(viewport)}: at 21 positions the active stop's card shows the exact G-04 title and line (stop 7 with its See packages button to /packages) and it is the only card showing; ${errors.length} console errors; ${failed.length} failed requests`;
 report.lines.push(line);console.log(line);
}

// Map labels come straight from GAPS.md G-03, not from the manifest under test.
async function mapLabels(){
 const gaps=await fs.readFile(path.join(root,'GAPS.md'),'utf8');
 const section=gaps.split(/^## /m).find(x=>x.startsWith('G-03'));assert.ok(section,'GAPS.md has G-03');
 const labels=[...section.matchAll(/^\d+\. `([^`]+)` — map label "([^"]+)"/gm)].map(m=>({id:m[1],label:m[2]}));
 assert.equal(labels.length,7,'G-03 lists seven stops');return labels;
}
const activeMarkers=page=>page.evaluate(()=>[...document.querySelectorAll('#journey-map [data-go-stop]')].filter(b=>b.getAttribute('aria-current')==='step').map(b=>b.dataset.mapStop));
async function mapOnScreen(page,viewport,id){
 const map=page.locator('#journey-map');assert.equal(await map.isVisible(),true,'journey map visible');
 await until(page,()=>getComputedStyle(document.getElementById('journey-map')).opacity==='1');
 const box=await map.boundingBox();assert.ok(box&&box.x>=0&&box.y>=0&&box.x+box.width<=viewport.width&&box.y+box.height<=viewport.height,'journey map fully on screen');
 assert.deepEqual(await activeMarkers(page),[id],`only ${id}'s marker is marked active`);
 const label=page.locator(`#journey-map [data-map-stop="${id}"] .map-label`);
 await until(page,id=>getComputedStyle(document.querySelector(`#journey-map [data-map-stop="${id}"] .map-label`)).opacity==='1',id);
 assert.equal(await label.isVisible(),true,`${id} label shows on the active marker`);
}
async function journeyMap(viewport){
 const labels=await mapLabels();
 const {context,page,errors,failed}=await open(viewport);
 await load(page);
 await until(page,()=>window.__experience.mode==='video'&&window.__experience.video?.ready);
 const stops=await manifest(page);assert.equal(stops.length,7,'seven stops in the manifest');
 const markers=page.locator('#journey-map [data-go-stop]');
 assert.equal(await markers.count(),7,'seven markers on the map');
 for(const [i,want] of labels.entries()){
  const m=markers.nth(i);
  assert.equal(await m.getAttribute('data-map-stop'),want.id,`marker ${i+1} is ${want.id}`);
  assert.equal(stops[i].id,want.id);
  assert.equal((await m.locator('.map-label').textContent()).trim(),want.label,`marker ${i+1} label`);
  assert.equal(await m.isVisible(),true,`marker ${want.id} visible`);
 }
 assert.equal(await page.locator('#journey-map svg polyline').count(),1,'one journey line drawn');
 // Scrolling: the marker follows the active stop.
 const spans=await page.evaluate(()=>{const half=innerHeight*.5,r=[...document.querySelectorAll('[data-stop]')].map(el=>el.getBoundingClientRect());
  return r.map((b,i)=>[b.top+scrollY-half,i<r.length-1?r[i+1].top+scrollY-half:b.bottom+scrollY-half]);});
 const tracked=[];
 for(const [i,stop] of stops.entries())for(const f of [.1,.5,.9]){
  const [a,b]=spans[i],want=Math.round(a+(b-a)*f),s=await at(page,want);
  assert.equal(s.stopId,stop.id);
  await mapOnScreen(page,viewport,stop.id);tracked.push(stop.id);
  if(f===.5)await page.screenshot({path:path.join(out,`map-scroll-${tag(viewport)}-${i+1}-${stop.id}.png`)});
 }
 // Below the journey the map steps aside.
 await page.locator('#sessions').scrollIntoViewIfNeeded();await frames(page);
 await until(page,()=>getComputedStyle(document.getElementById('journey-map')).visibility==='hidden');
 // Choosing a marker scrolls to that stop, with its card on screen; both directions.
 await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));await frames(page);
 await until(page,()=>window.__experience.stopId==='arriving'&&getComputedStyle(document.getElementById('journey-map')).opacity==='1');
 const chosen=[];
 for(const i of [3,6,0,5,1,4,2]){
  const id=stops[i].id;
  await markers.nth(i).click();
  await until(page,id=>window.__experience.stopId===id,id);
  // Wait for the smooth scroll to come to rest.
  let y=-1;for(let n=0;n<100;n++){await page.waitForTimeout(120);const now=await page.evaluate(()=>scrollY);if(now===y)break;y=now;}
  const s=await page.evaluate(()=>({stopId:window.__experience.stopId,y:scrollY}));
  assert.equal(s.stopId,id,`marker ${id} lands on ${id}`);
  const card=page.locator(`[data-stop="${id}"] .stop-card`);
  await until(page,id=>getComputedStyle(document.querySelector(`[data-stop="${id}"] .stop-card`)).opacity==='1',id);
  const box=await card.boundingBox();assert.ok(box&&box.y>=0&&box.y+box.height<=viewport.height,`${id} card fully on screen after choosing its marker`);
  await mapOnScreen(page,viewport,id);
  await page.screenshot({path:path.join(out,`map-choose-${tag(viewport)}-${i+1}-${id}.png`)});
  chosen.push({marker:id,landed:s.stopId,y:s.y});
 }
 await noSideways(page);
 await page.waitForTimeout(400);await context.close();
 finish(viewport,errors,failed);
 report.views.push({viewport,map:{labels,tracked,chosen}});
 const line=`PASS map ${tag(viewport)}: 7 markers labelled as G-03 on one drawn line; at 21 scroll positions only the active stop's marker is marked and labelled; choosing each of the 7 markers (order ${chosen.map(c=>c.marker).join(', ')}) scrolled to that stop with its card fully on screen; ${errors.length} console errors; ${failed.length} failed requests`;
 report.lines.push(line);console.log(line);
}

// Keyboard alone: every marker is a real button with a spoken name, Tab reaches
// all seven in order, focus is visible, and Enter or Space scrolls to the stop.
const focused=page=>page.evaluate(()=>{const a=document.activeElement;return a?.closest?.('#journey-map')?a.dataset.mapStop||null:null;});
async function keyboard(viewport){
 const labels=await mapLabels();
 const {context,page,errors,failed}=await open(viewport);
 await load(page);
 await until(page,()=>window.__experience.mode==='video'&&window.__experience.video?.ready);
 const stops=await manifest(page);assert.equal(stops.length,7,'seven stops in the manifest');
 const markers=page.locator('#journey-map [data-go-stop]');assert.equal(await markers.count(),7,'seven markers');
 const names=[];
 for(const [i,want] of labels.entries()){
  const m=markers.nth(i);
  const info=await m.evaluate(b=>({tag:b.tagName,type:b.getAttribute('type'),role:b.getAttribute('role'),tabindex:b.getAttribute('tabindex'),disabled:b.disabled,id:b.dataset.mapStop}));
  assert.equal(info.tag,'BUTTON',`marker ${i+1} is a button element`);assert.equal(info.type,'button');
  assert.equal(info.role,null,'no role override');assert.ok(info.tabindex===null||Number(info.tabindex)>=0,'not taken out of the tab order');assert.equal(info.disabled,false);
  const name=`Go to stop ${i+1} of 7: ${want.label}`;
  // The accessibility tree, not the markup, decides what a screen reader says.
  const byRole=page.getByRole('button',{name,exact:true});
  assert.equal(await byRole.count(),1,`one button named "${name}"`);
  assert.equal(await byRole.getAttribute('data-map-stop'),want.id,`"${name}" is ${want.id}'s marker`);
  names.push({id:want.id,name});
 }
 const cdp=await context.newCDPSession(page);await cdp.send('Accessibility.enable');
 const {nodes}=await cdp.send('Accessibility.getFullAXTree');await cdp.detach();
 const axButtons=nodes.filter(n=>!n.ignored&&n.role?.value==='button').map(n=>n.name?.value);
 for(const n of names)assert.equal(axButtons.filter(x=>x===n.name).length,1,`accessibility tree lists button "${n.name}" once`);
 // Tab from the top of the page until all seven markers have had focus.
 await page.evaluate(()=>{scrollTo({top:0,behavior:'instant'});document.activeElement?.blur();});await frames(page);
 await until(page,()=>window.__experience.stopId==='arriving'&&getComputedStyle(document.getElementById('journey-map')).opacity==='1');
 const order=[];let presses=0;
 while(order.length<7&&presses<120){await page.keyboard.press('Tab');presses++;const id=await focused(page);if(id&&order.at(-1)!==id)order.push(id);}
 assert.deepEqual(order,labels.map(l=>l.id),'Tab reaches the seven markers in journey order');
 // Focus is visible: a ring is drawn on the focused marker.
 const ring=await markers.nth(6).evaluate(b=>{const c=getComputedStyle(b);return {style:c.outlineStyle,width:parseFloat(c.outlineWidth),focusVisible:b.matches(':focus-visible')};});
 assert.equal(ring.focusVisible,true,'marker matches :focus-visible after Tab');
 assert.ok(ring.style!=='none'&&ring.width>=2,`focus ring drawn (${ring.style} ${ring.width}px)`);
 await page.screenshot({path:path.join(out,`keyboard-${tag(viewport)}-focus-ring.png`)});
 // Shift+Tab walks back to the first marker.
 for(let n=0;n<6;n++)await page.keyboard.press('Shift+Tab');
 assert.equal(await focused(page),'arriving','Shift+Tab walks back to the first marker');
 // Activate markers with Enter and Space, moving between them with Tab and Shift+Tab only.
 let at=0;const chosen=[];
 for(const [k,i] of [3,6,0,5,1,4,2].entries()){
  const id=stops[i].id,key=k%2?'Space':'Enter';
  while(at<i){await page.keyboard.press('Tab');at++;}while(at>i){await page.keyboard.press('Shift+Tab');at--;}
  assert.equal(await focused(page),id,`focus on ${id}'s marker before ${key}`);
  await page.keyboard.press(key);
  await until(page,id=>window.__experience.stopId===id,id);
  let y=-1;for(let n=0;n<100;n++){await page.waitForTimeout(120);const now=await page.evaluate(()=>scrollY);if(now===y)break;y=now;}
  const s=await page.evaluate(()=>({stopId:window.__experience.stopId,y:scrollY}));
  assert.equal(s.stopId,id,`${key} on ${id}'s marker lands on ${id}`);
  await until(page,id=>getComputedStyle(document.querySelector(`[data-stop="${id}"] .stop-card`)).opacity==='1',id);
  const box=await page.locator(`[data-stop="${id}"] .stop-card`).boundingBox();
  assert.ok(box&&box.y>=0&&box.y+box.height<=viewport.height,`${id} card fully on screen after ${key}`);
  assert.deepEqual(await activeMarkers(page),[id],`${id}'s marker is marked current`);
  assert.equal(await focused(page),id,`focus stays on ${id}'s marker after ${key}`);
  await page.screenshot({path:path.join(out,`keyboard-${tag(viewport)}-${i+1}-${id}-${key}.png`)});
  chosen.push({marker:id,key,landed:s.stopId,y:s.y});
 }
 await noSideways(page);
 await page.waitForTimeout(400);await context.close();
 finish(viewport,errors,failed);
 report.views.push({viewport,keyboard:{names,tabOrder:order,tabPresses:presses,ring,chosen}});
 const line=`PASS keyboard ${tag(viewport)}: 7 markers are <button type=button> named "Go to stop N of 7: <G-03 label>" in the accessibility tree; Tab reached all 7 in order (${presses} presses) with a ${ring.width}px ${ring.style} focus ring, Shift+Tab walks back; Enter/Space on each (order ${chosen.map(c=>c.marker+' '+c.key).join(', ')}) scrolled to that stop with its card fully on screen and focus kept on the marker; ${errors.length} console errors; ${failed.length} failed requests`;
 report.lines.push(line);console.log(line);
}

// Stop 7 (GAPS.md G-04, G-07): the catalogue's packages, or three "coming soon"
// cards when it is empty, with the See packages button to /packages. Run against
// an empty catalogue and against one seeded by serve_experience_check.py --packages.
const SEEDED=['Half day film','Full day film','Group day film'];
async function book(viewport,catalogue){
 const {context,page,errors,failed}=await open(viewport);
 await load(page);
 await until(page,()=>window.__experience.mode==='video'&&window.__experience.video?.ready);
 const stops=await manifest(page);assert.equal(stops.length,7);assert.equal(stops[6].id,'book','stop 7 is book');
 const span=await page.evaluate(()=>{const half=innerHeight*.5,b=document.querySelector('[data-stop="book"]').getBoundingClientRect();return [b.top+scrollY-half,b.bottom+scrollY-half];});
 const s=await at(page,Math.round(span[0]+(span[1]-span[0])*.5));assert.equal(s.stopId,'book','stop 7 active');
 await until(page,()=>getComputedStyle(document.querySelector('[data-stop="book"] .stop-card')).opacity==='1');
 const card=page.locator('[data-stop="book"] .stop-card');
 const box=await card.boundingBox();assert.ok(box&&box.y>=0&&box.y+box.height<=viewport.height,'stop 7 card fully on screen');
 const items=card.locator('.stop-packages > li');
 // The homepage's own packages section is the reference for what the catalogue holds.
 const section=(await page.locator('#sessions .flow-package h3').allTextContents()).map(x=>x.trim());
 const names=(await items.locator('.stop-package-name').allTextContents()).map(x=>x.trim());
 const shown=[];
 if(catalogue==='empty'){
  assert.equal(await items.count(),3,'three coming soon cards');
  assert.equal(await card.locator('.stop-packages > li.is-soon').count(),3,'all three marked coming soon');
  assert.deepEqual(names,section,'coming soon cards match the empty packages section');
  for(const n of names)assert.match(n,/coming soon/i,'coming soon wording');
  assert.equal(await items.locator('a').count(),0,'coming soon cards link nowhere');
 }else{
  assert.equal(await items.count(),SEEDED.length,'one item per catalogue package');
  assert.deepEqual([...names].sort(),[...SEEDED].sort(),'stop 7 lists the catalogue packages');
  assert.deepEqual(names,section,'same packages, same order as the packages section');
  assert.equal(await card.locator('.stop-packages > li.is-soon').count(),0,'no coming soon cards when the catalogue has packages');
  for(let i=0;i<SEEDED.length;i++){
   const a=items.nth(i).locator('a');const href=await a.getAttribute('href');
   assert.match(href,/^\/packages\/\d+$/,`${names[i]} links to its package page`);
   assert.match((await items.nth(i).locator('.stop-package-note').textContent()).trim(),/^€\d+\.\d\d \/ \d+ hours$/,`${names[i]} shows price and hours`);
   assert.equal((await page.request.get(server.base+href)).status(),200,`${href} answers 200`);
  }
 }
 for(let i=0;i<await items.count();i++){const b=await items.nth(i).boundingBox();assert.ok(await items.nth(i).isVisible()&&b.y>=0&&b.y+b.height<=viewport.height,`item ${i+1} visible on screen`);shown.push(names[i]);}
 const button=card.locator('a.exp-button');assert.equal(await button.count(),1,'one booking button');
 assert.equal((await button.innerText()).replace('↗','').trim(),'See packages');assert.equal(await button.getAttribute('href'),'/packages');
 await page.screenshot({path:path.join(out,`book-${catalogue}-${tag(viewport)}.png`)});
 await noSideways(page);
 await button.click();await page.waitForURL('**/packages');
 assert.equal((await page.request.get(server.base+'/packages')).status(),200);
 await page.waitForTimeout(400);await context.close();
 finish(viewport,errors,failed);
 report.views.push({viewport,book:{catalogue,items:shown}});
 const line=`PASS book ${tag(viewport)} ${catalogue} catalogue: stop 7's card, fully on screen, shows ${catalogue==='empty'?'the three "coming soon" cards':`the ${shown.length} catalogue packages (${shown.join(', ')}) linking to their pages`} and a See packages button that opens /packages; ${errors.length} console errors; ${failed.length} failed requests`;
 report.lines.push(line);console.log(line);
}

// The phone's first screen (GAPS.md G-08): at 375 wide, before any scrolling, a
// Book button to /packages and a Message us button to /contact, each fully on
// screen and at least 48 px tall, and nothing scrolls sideways.
const THUMB=[{name:'Book your session',href:'/packages'},{name:'Message us',href:'/contact'}];
async function thumb(viewport){
 const {context,page,errors,failed}=await open(viewport,{isMobile:true,hasTouch:true,deviceScaleFactor:2});
 await load(page);
 assert.equal(await page.evaluate(()=>scrollY),0,'first screen: not scrolled');
 const hero=page.locator('#summit');const buttons=[];
 for(const want of THUMB){
  const b=hero.getByRole('link',{name:want.name,exact:false});
  assert.equal(await b.count(),1,`one "${want.name}" button on the first screen`);
  assert.equal(await b.isVisible(),true,`"${want.name}" visible`);
  assert.equal(await b.getAttribute('href'),want.href,`"${want.name}" goes to ${want.href}`);
  const box=await b.boundingBox();
  assert.ok(box&&box.x>=0&&box.y>=0&&box.x+box.width<=viewport.width&&box.y+box.height<=viewport.height,`"${want.name}" fully on the first screen (${JSON.stringify(box)})`);
  assert.ok(box.height>=48,`"${want.name}" is ${box.height} px tall, needs 48`);
  const top=await b.evaluate(el=>{const r=el.getBoundingClientRect(),hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!hit&&(hit===el||el.contains(hit));});
  assert.equal(top,true,`"${want.name}" is not covered at its centre`);
  buttons.push({name:want.name,href:want.href,x:Math.round(box.x),y:Math.round(box.y),width:Math.round(box.width),height:Math.round(box.height)});
 }
 const width=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,inner:innerWidth}));
 await noSideways(page);
 await page.screenshot({path:path.join(out,`thumb-${tag(viewport)}.png`)});
 for(const want of THUMB){
  await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
  await hero.getByRole('link',{name:want.name,exact:false}).tap();await page.waitForURL('**'+want.href);
  assert.equal((await page.request.get(server.base+want.href)).status(),200,`${want.href} answers 200`);
  await page.goBack();await load(page);
 }
 await page.waitForTimeout(400);await context.close();
 finish(viewport,errors,failed);
 report.views.push({viewport,thumb:{buttons,width}});
 const line=`PASS thumb ${tag(viewport)}: first screen shows ${buttons.map(b=>`"${b.name}" to ${b.href} (${b.height} px tall at y ${b.y})`).join(' and ')}, both fully on screen, uncovered, and opening their pages when tapped; page ${width.scroll} px wide in a ${width.inner} px window, no sideways scroll; ${errors.length} console errors; ${failed.length} failed requests`;
 report.lines.push(line);console.log(line);
}

// The showcase switch (GAPS.md G-10): /showcase plays the same seven stops with
// every booking part off, and tells search engines not to index it.
const SHOWCASE_CLOSING='Built by Momentum Clips.';
async function showcase(viewport){
 const {context,page,errors,failed}=await open(viewport);
 const response=await page.goto(server.base+'/showcase',{waitUntil:'domcontentloaded'});
 assert.equal(response.status(),200,'/showcase answers 200');
 const header=response.headers()['x-robots-tag']||'';assert.match(header,/noindex/,'X-Robots-Tag header says noindex');
 await until(page,()=>!!window.__experience&&window.__experience.frames>1);
 await until(page,()=>window.__experience.mode==='video'&&window.__experience.video?.ready);
 const robots=await page.locator('meta[name="robots"]').getAttribute('content');assert.match(robots,/noindex/,'robots meta says noindex');
 assert.equal(await page.locator('script[type="application/ld+json"]').count(),0,'no business listing data on the showcase');
 // The same seven stops as the homepage, in the same order, with the same clips.
 const home=await context.request.get(server.base+'/');const homeStops=JSON.parse((await home.text()).match(/id="experience-data"[^>]*>([\s\S]*?)<\/script>/)[1]).journey.stops;
 const stops=await manifest(page),ids=stops.map(s=>s.id);
 assert.equal(stops.length,7,'seven stops in the manifest');assert.equal(await page.locator('[data-stop]').count(),7,'seven stop sections on the page');
 assert.deepEqual(ids,homeStops.map(s=>s.id),'same stops as the homepage');
 assert.deepEqual(stops.map(s=>s.clip),homeStops.map(s=>s.clip),'same clips as the homepage');
 assert.equal(await page.locator('#journey-map [data-go-stop]').count(),7,'seven map markers');
 const samples=[],shots=new Set();
 for(const y of await samplePoints(page)){
  const s=await at(page,y);samples.push(s);const stop=stops[s.stop];
  assert.equal(s.stopId,stop.id);
  assert.ok(s.current>=stop.clip.start-EPS&&s.current<=stop.clip.end+EPS,`${stop.id}: film time ${s.current} outside ${stop.clip.start}-${stop.clip.end}`);
  if(!shots.has(stop.id)){shots.add(stop.id);await page.screenshot({path:path.join(out,`showcase-${tag(viewport)}-${s.stop+1}-${stop.id}.png`)});}
 }
 const order=collapse(samples.map(s=>s.stopId));assert.deepEqual(order,ids,'stops active in order');
 // Stop 7's card: the closing line only, no button, no packages.
 const card=page.locator(`[data-stop="${ids[6]}"] .stop-card`);
 await until(page,id=>getComputedStyle(document.querySelector(`[data-stop="${id}"] .stop-card`)).opacity==='1',ids[6]);
 assert.equal((await card.locator('h2').textContent()).trim(),SHOWCASE_CLOSING,'stop 7 card says who built it');
 assert.equal(await card.locator('h2').isVisible(),true,'closing line visible');
 assert.equal(await card.locator('a, button').count(),0,'stop 7 card has no button');
 assert.equal(await card.locator('.stop-line').count(),0,'stop 7 card has nothing else');
 // No booking parts anywhere on the page.
 assert.equal(await page.locator('.stop-packages, .stop-package, #sessions, .flow-package, .exp-price, .exp-book, #hero-book, #hero-message').count(),0,'no packages, prices or booking buttons');
 const links=await page.evaluate(()=>[...document.querySelectorAll('a, button')].map(e=>({text:e.innerText.trim(),href:e.getAttribute('href')||''})));
 const booking=links.filter(l=>/\bbook\b|message us|see packages|choose /i.test(l.text)||/^\/(packages|payment|booking|contact)\b/.test(l.href));
 assert.deepEqual(booking,[],'no Book, Message or package links');
 const text=await page.evaluate(()=>document.body.innerText),html=await page.content();
 assert.ok(!/€|\bEUR\b|\bprice/i.test(text),'no prices in the page text');
 assert.ok(!html.includes('€'),'no prices in the page source');
 assert.ok(!/\bbook\b/i.test(text),'no booking wording in the page text');
 assert.equal(await page.locator('#journey-map').isVisible(),true,'journey map shown');
 await noSideways(page);
 await page.screenshot({path:path.join(out,`showcase-${tag(viewport)}-stop7.png`)});
 // Left out of the sitemap and of the homepage navigation.
 const sitemap=await (await context.request.get(server.base+'/sitemap.xml')).text();
 assert.ok(sitemap.includes('<urlset')&&!sitemap.includes('/showcase'),'sitemap leaves out /showcase');
 assert.ok(!(await home.text()).includes('href="/showcase"'),'homepage does not link to /showcase');
 await page.waitForTimeout(400);await context.close();
 finish(viewport,errors,failed);
 report.views.push({viewport,showcase:{order,robots,header,links:links.length,samples:samples.length}});
 const line=`PASS showcase ${tag(viewport)}: /showcase plays the homepage's seven stops in order (${order.join(', ')}) with film time inside each stop at ${samples.length} positions; stop 7 card reads "${SHOWCASE_CLOSING}" with no button; 0 Book/Message/package links among ${links.length} links and buttons, no packages section, no prices; robots meta "${robots}", X-Robots-Tag "${header}"; not in the sitemap or the homepage; ${errors.length} console errors; ${failed.length} failed requests`;
 report.lines.push(line);console.log(line);
}

try{
 if(group!=='all'&&!GROUPS.includes(group))throw Error(`Unknown group ${group}; known: ${GROUPS.join(' ')} all`);
 server=await startServer();report.base=server.base;
 browser=await pw.chromium.launch({channel:'chrome',headless:true});
 if(group==='all'){
  // Every group in turn, each in its own process, so each keeps its own report.
  for(const g of GROUPS){
   const code=await new Promise(resolve=>{const c=spawn(process.execPath,[fileURLToPath(import.meta.url),'--group',g],{stdio:'inherit'});c.on('exit',resolve);});
   report.lines.push(`${code===0?'PASS':'FAIL'} group ${g}`);if(code!==0)throw Error(`group ${g} failed`);
  }
 }
 else for(const viewport of views){
  if(group==='scroll')await walk(viewport,'scroll');
  else if(group==='reverse')await walk(viewport,'reverse');
  else if(group==='fallback')await fallback(viewport);
  else if(group==='cards')await cards(viewport);
  else if(group==='map')await journeyMap(viewport);
  else if(group==='keyboard')await keyboard(viewport);
  else if(group==='book')await book(viewport,'empty');
  else if(group==='thumb')await thumb(viewport);
  else if(group==='showcase')await showcase(viewport);
 }
 if(group==='book'){
  server.child.kill();server=await startServer(['--packages']);report.seededBase=server.base;
  for(const viewport of views)await book(viewport,'filled');
 }
 report.pass=true;
}catch(error){report.failure=error.stack||String(error);process.exitCode=1;console.error('FAIL '+group+': '+report.failure);}
finally{
 await browser?.close().catch(()=>{});
 server?.child.kill();
 await fs.writeFile(path.join(out,`${group}.json`),JSON.stringify(report,null,2));
 console.log(`${report.pass?'PASS':'FAIL'} group ${group}: ${report.views.length} views, ${report.errors.length} console errors, ${report.failed.length} failed requests, report ${path.join(out,group+'.json')}`);
}
