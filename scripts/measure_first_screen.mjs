/** First-screen measure on the slow-phone profile (GAPS.md G-08).
 * Starts its own empty-database server on a free port (as check_seven_stops.mjs does),
 * drives installed Chrome through Playwright at 375x812 with Chrome's own throttling:
 * 1.6 Mbps down, 750 Kbps up, 150 ms delay, CPU slowed 4 times, cold cache.
 * Three runs; the worst run counts. Saves docs/measurements/first-screen.json.
 * "First screen" = the moment the headline and the Book button are both painted inside
 * the viewport, opaque, unclipped, and the button is the element under its own centre.
 * Usage: node scripts/measure_first_screen.mjs [--max-ms 2500] [--max-kb 400]
 */
import fs from 'node:fs/promises';
import {existsSync,readdirSync} from 'node:fs';
import net from 'node:net';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const outFile=path.join(root,'docs/measurements/first-screen.json');
const python=process.env.MOMENTUM_PYTHON||'C:/Users/Dan/dan_file/white-rabbit/.venv/Scripts/python.exe';
const flag=name=>{const i=process.argv.indexOf(name);return i>0?Number(process.argv[i+1]):null;};
const maxMs=flag('--max-ms'),maxKb=flag('--max-kb');
const PROFILE={viewport:{width:375,height:812},downloadKbps:1600,uploadKbps:750,latencyMs:150,cpuSlowdown:4,cache:'disabled'};
const RUNS=3,WINDOW_MS=15000;
const FILM=/\.(mp4|webm|mov|m4v)(\?|$)/i;

let pw;try{pw=await import('playwright');}catch{
 const cache=path.join(process.env.LOCALAPPDATA,'npm-cache/_npx');
 const found=readdirSync(cache).map(x=>path.join(cache,x,'node_modules/playwright/index.mjs')).find(existsSync);
 if(!found)throw Error('Playwright not found in the npx cache');
 pw=await import(pathToFileURL(found));
}
const freePort=()=>new Promise((resolve,reject)=>{const s=net.createServer();s.unref();s.on('error',reject);s.listen(0,'127.0.0.1',()=>{const {port}=s.address();s.close(()=>resolve(port));});});
async function startServer(){
 const port=await freePort(),base=`http://127.0.0.1:${port}`;
 const child=spawn(python,[path.join(root,'scripts/serve_experience_check.py'),String(port)],{cwd:root,stdio:['ignore','pipe','pipe'],windowsHide:true});
 let log='';child.stdout.on('data',d=>log+=d);child.stderr.on('data',d=>log+=d);
 for(let i=0;i<300;i++){
  if(child.exitCode!==null)throw Error('Server exited early:\n'+log);
  try{const r=await fetch(base+'/');if(r.status===200)return {child,base};}catch{}
  await new Promise(r=>setTimeout(r,200));
 }
 child.kill();throw Error('Server did not start:\n'+log);
}

// Runs inside the page from the first byte: stamps the first frame where both are usable.
function watch(){
 window.__firstScreen={ms:null,headline:null,button:null};
 const usable=el=>{if(!el)return false;const s=getComputedStyle(el),r=el.getBoundingClientRect();
  if(s.visibility==='hidden'||s.display==='none'||Number(s.opacity)<.99||(s.clipPath&&s.clipPath!=='none'))return false;
  for(let p=el.parentElement;p;p=p.parentElement){const ps=getComputedStyle(p);if(Number(ps.opacity)<.99||ps.visibility==='hidden')return false;}
  return r.width>0&&r.height>0&&r.top>=0&&r.left>=0&&r.bottom<=innerHeight&&r.right<=innerWidth;};
 const tick=()=>{const m=window.__firstScreen;if(m.ms!==null)return;
  const h=document.getElementById('summit-title'),b=document.getElementById('hero-book');
  if(h&&b&&document.fonts&&usable(h)&&usable(b)){
   const r=b.getBoundingClientRect(),hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
   if(hit&&(hit===b||b.contains(hit))&&getComputedStyle(b).pointerEvents!=='none'){
    m.ms=performance.now();m.headline=h.textContent.trim();m.button=b.textContent.trim();return;}
  }
  if(performance.now()<15000)requestAnimationFrame(tick);};
 requestAnimationFrame(tick);
}

const report={date:new Date().toISOString(),source:'GAPS.md G-08',profile:PROFILE,browser:null,runs:[],worst:null,limits:{maxMs,maxKb},pass:false};
let server=null,browser=null;
try{
 server=await startServer();report.base=server.base;
 browser=await pw.chromium.launch({channel:'chrome',headless:true});report.browser='Installed Google Chrome '+browser.version()+', headless';
 for(let n=0;n<RUNS;n++){
  const context=await browser.newContext({viewport:PROFILE.viewport,deviceScaleFactor:2,isMobile:true,hasTouch:true});
  const page=await context.newPage();const cdp=await context.newCDPSession(page);
  await cdp.send('Network.enable');await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});
  await cdp.send('Network.emulateNetworkConditions',{offline:false,latency:PROFILE.latencyMs,downloadThroughput:PROFILE.downloadKbps*1000/8,uploadThroughput:PROFILE.uploadKbps*1000/8});
  await cdp.send('Emulation.setCPUThrottlingRate',{rate:PROFILE.cpuSlowdown});
  // CDP times are monotonic seconds; requestWillBeSent carries wallTime too, which ties them to the page clock.
  const req=new Map();let offset=null;
  cdp.on('Network.requestWillBeSent',e=>{offset=e.wallTime-e.timestamp;req.set(e.requestId,{url:e.request.url,type:e.type,sentWall:e.wallTime*1000,chunks:[],finishedWall:null,bytes:0});});
  cdp.on('Network.dataReceived',e=>{const r=req.get(e.requestId);if(r&&offset!==null)r.chunks.push([(e.timestamp+offset)*1000,e.encodedDataLength]);});
  cdp.on('Network.loadingFinished',e=>{const r=req.get(e.requestId);if(r&&offset!==null){r.finishedWall=(e.timestamp+offset)*1000;r.bytes=e.encodedDataLength;}});
  await context.addInitScript(watch);
  await page.goto(server.base+'/',{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.__firstScreen&&(window.__firstScreen.ms!==null||performance.now()>15000),undefined,{timeout:WINDOW_MS+30000,polling:200});
  const shot=await page.evaluate(()=>({...window.__firstScreen,origin:performance.timeOrigin}));
  const atWall=shot.ms===null?Infinity:shot.origin+shot.ms;
  const before=[...req.values()].filter(r=>r.sentWall<=atWall);
  const resources=before.map(r=>{
   const done=r.finishedWall!==null&&r.finishedWall<=atWall;
   const bytes=done?r.bytes:r.chunks.filter(([t])=>t<=atWall).reduce((s,[,b])=>s+b,0);
   return {url:r.url.replace(server.base,''),type:r.type,bytes,finished:done};});
  const run={run:n+1,firstScreenMs:shot.ms===null?null:Math.round(shot.ms),headline:shot.headline,button:shot.button,
   bytesBeforeFirstScreen:resources.reduce((s,r)=>s+r.bytes,0),filmRequestedBefore:resources.filter(r=>FILM.test(r.url)).map(r=>r.url),resources};
  run.kbBeforeFirstScreen=Math.round(run.bytesBeforeFirstScreen/102.4)/10;
  report.runs.push(run);
  console.log(`run ${n+1}: first screen ${run.firstScreenMs===null?'never (15 s)':run.firstScreenMs+' ms'}; ${run.kbBeforeFirstScreen} KB in ${resources.length} requests before it; film requested before it: ${run.filmRequestedBefore.length?run.filmRequestedBefore.join(', '):'none'}`);
  await context.close();
 }
 const times=report.runs.map(r=>r.firstScreenMs===null?Infinity:r.firstScreenMs);
 report.worst={firstScreenMs:Math.max(...times)===Infinity?null:Math.max(...times),kbBeforeFirstScreen:Math.max(...report.runs.map(r=>r.kbBeforeFirstScreen)),filmRequestedBefore:[...new Set(report.runs.flatMap(r=>r.filmRequestedBefore))]};
 const fails=[];
 if(report.runs.some(r=>r.firstScreenMs===null))fails.push('headline and Book button never usable within 15 s in at least one run');
 if(maxMs!==null&&!(report.worst.firstScreenMs<=maxMs))fails.push(`worst first screen ${report.worst.firstScreenMs} ms is over ${maxMs} ms`);
 if(maxKb!==null&&!(report.worst.kbBeforeFirstScreen<maxKb))fails.push(`worst ${report.worst.kbBeforeFirstScreen} KB before first screen is not under ${maxKb} KB`);
 if(maxKb!==null&&report.worst.filmRequestedBefore.length)fails.push('film requested before first screen: '+report.worst.filmRequestedBefore.join(', '));
 report.failures=fails;report.pass=!fails.length;
 const line=`${report.pass?'PASS':'FAIL'} first screen at 375x812, slow phone (1.6 Mbps/750 Kbps/150 ms/CPU x4), ${RUNS} runs: worst ${report.worst.firstScreenMs} ms`+
  (maxMs!==null?` (limit ${maxMs} ms)`:'')+`; worst ${report.worst.kbBeforeFirstScreen} KB before it`+(maxKb!==null?` (limit under ${maxKb} KB)`:'')+
  `; film requested before it: ${report.worst.filmRequestedBefore.length?'yes':'none'}`;
 report.line=line;console.log(line);for(const f of fails)console.error('FAIL: '+f);
 if(!report.pass)process.exitCode=1;
}catch(e){report.failure=e.stack;console.error(e.stack);process.exitCode=1;}
finally{
 await browser?.close();server?.child.kill();
 await fs.mkdir(path.dirname(outFile),{recursive:true});await fs.writeFile(outFile,JSON.stringify(report,null,1)+'\n');
 console.log('saved '+path.relative(root,outFile).replaceAll('\\','/'));
}
