// Inspect live browser frames during real pointer drags, including splitter release.
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname,'..');
const python = process.env.PYTHON || 'python';
fs.mkdirSync(path.join(root,'Temp'),{recursive:true});
const folder = fs.mkdtempSync(path.join(root,'Temp','motion-'));
const project = path.join(folder,'LayerReview','Main.py');
const env = {...process.env,GLUONIX_HOME:folder,PYTHONUTF8:'1'};
const delay = ms => new Promise(resolve=>setTimeout(resolve,ms));
let server,browser,log='',errors=[];
async function until(condition,label){
  const end = Date.now()+18000;
  while(Date.now()<end){
    const result=await condition();
    if(result)return result;
    await delay(100);
  }
  throw Error('Timed out waiting for '+label);
}
async function run(){
  execFileSync(python,['-B','-c','from Test.T_Designer_Motion import Motion_Project,Save_Project,Path,sys; Save_Project(Motion_Project(),Path(sys.argv[1]))',project],{cwd:root,env,windowsHide:true});
  server=spawn(python,['-Bu','Designer.py','--base','WB','--no-browser','--projects',folder,project],{cwd:root,env,windowsHide:true});
  server.stdout.on('data',chunk=>log+=chunk);
  server.stderr.on('data',chunk=>errors.push(chunk.toString()));
  const url=await until(()=>log.match(/http:\/\/127\.0\.0\.1:\d+\/[\w-]+/)?.[0],'Designer');
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const page=await browser.newPage({viewport:{width:1360,height:850}});
  page.on('pageerror',error=>errors.push(error.message));
  const box=async(w,h)=>page.evaluate(([w,h])=>{
    const boxes=Array.from(document.querySelectorAll('.node'),e=>e.getBoundingClientRect());
    return boxes.find(r=>r.width===w&&r.height===h)?.toJSON();
  },[w,h]);
  const shot=async name=>page.screenshot({path:path.join(folder,name+'.png')});
  const drag=async(x,y,dx,dy)=>{
    await page.mouse.move(x,y);
    await page.mouse.down();
    await delay(110);
    for(let i=1;i<=12;i++){
      await page.mouse.move(x+dx*i/12,y+dy*i/12);
      await delay(30);
    }
    await delay(160);
    await page.mouse.up();
    await delay(550);
  };
  await page.goto(url);
  const back=await until(()=>box(307,194),'back panel');
  await page.mouse.click(back.x+62,back.y+90);
  const grip=await until(()=>box(24,20),'grip');
  await delay(400);
  await page.evaluate(()=>{
    const all=[...document.querySelectorAll('.node')];
    function find(w,h){
      return all.find(e=>{const r=e.getBoundingClientRect();return r.width===w&&r.height===h});
    }
    const back=find(307,194), middle=find(286,100), front=find(205,66);
    const fixed=[back,middle,front,find(600,376),find(24,20),find(1360,52),find(1360,41),
                 document.querySelector('input[placeholder="Search widgets"]'),document.querySelector('input[placeholder="Search project"]')];
    if(fixed.some(n=>!n))throw Error('Missing workspace anchors');
    const check=window.motion={samples:0,missing:0,reordered:0,removed:0,blank:0};
    new MutationObserver(records=>{
      for(const record of records)for(const removed of record.removedNodes){
        if(fixed.some(n=>removed.contains(n)))check.removed++;
      }
    }).observe(document.body,{childList:true,subtree:true});
    const initial=[back,middle,front].map(n=>n.style.zIndex);
    const canvas=front.querySelector(':scope > canvas');
    if(!canvas)throw Error('No foreground canvas');
    function watch(){
      check.samples++;
      if(fixed.some(n=>!n.isConnected||!n.getClientRects().length))check.missing++;
      if([back,middle,front].some((n,i)=>n.style.zIndex!==initial[i]))check.reordered++;
      const pixel=canvas.getContext('2d').getImageData(15,15,1,1).data;
      if(pixel[3]<240||pixel[2]<150||pixel[0]>175)check.blank++;
      requestAnimationFrame(watch);
    }
    requestAnimationFrame(watch);
  });
  await shot('Before');
  await drag(grip.x+10,grip.y+10,84,-28);
  const moved=await box(307,194);
  assert.equal(moved.x,back.x+84);
  assert.equal(moved.y,back.y-28);
  await shot('Moved');
  await drag(moved.right,moved.bottom,88,68);
  assert.ok(await box(395,262),'resized background');
  await shot('Resized');
  await drag(200,400,64,0);
  await drag(1074,400,-60,0);
  await drag(600,747,0,-164);
  await shot('Docks');
  const explorer=page.getByPlaceholder('Search project');
  const rightMargin=1360-(await explorer.boundingBox()).x;
  for(const [width,height] of [[1180,790],[1440,910],[1360,850]]){
    await page.setViewportSize({width,height});
    await until(()=>box(width,52),'header resized');
    await delay(300);
    assert.equal((await explorer.boundingBox()).x,width-rightMargin,'Explorer aligned to window');
  }
  const result=await page.evaluate(()=>window.motion);
  console.log('Frame checks',JSON.stringify(result));
  assert.ok(result.samples>20);
  for(const name of ['missing','reordered','removed','blank'])assert.equal(result[name],0,name);
  assert.ok((await page.getByPlaceholder('Search widgets').boundingBox()).width>200);
  assert.ok((await page.getByPlaceholder('Search project').boundingBox()).width>280);
  assert.ok((await box(205,66))===undefined,'design scaled with the taller footer');
  assert.deepEqual(errors,[]);
  console.log('PASS WB overlap, foreground paint, canvas and workspace continuity');
}
run().catch(error=>{console.error(error,errors);process.exitCode=1}).finally(async()=>{
  console.log('Captures',folder);
  if(browser)await browser.close();
  if(server)server.kill();
});
