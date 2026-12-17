// Real Chromium input against a fresh WB server. Uses a disposable project directory.
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const temp = path.join(root, 'Temp');
fs.mkdirSync(temp,{recursive:true});
const dir = fs.mkdtempSync(path.join(temp,'browser-'));
let server, browser, log='', errors=[];
const delay = t => new Promise(r=>setTimeout(r,t));
async function until(test,label,max=30000) {
  const end=Date.now()+max;
  while(Date.now()<end) {
    const ok=await test();
    if(ok)return ok;
    await delay(160);
  }
  throw Error('Timed out waiting for '+label);
}
async function run(){
  server=spawn(process.env.PYTHON || 'python',['-Bu','Designer.py','--base','WB','--no-browser','--projects',dir],
               {cwd:root,windowsHide:true,env:{...process.env,TEMP:temp,TMP:temp,PYTHONUTF8:'1'}});
  server.stdout.on('data',d=>{log+=d;console.log(d.toString().trim())});
  server.stderr.on('data',d=>{errors.push(d.toString());console.error(d.toString())});
  const url=await until(()=>log.match(/http:\/\/127\.0\.0\.1:\d+\/[\w-]+/)?.[0],'server');
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const p=await browser.newPage({viewport:{width:1360,height:850}});
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(10000);
  const click=async(x,y)=>{await p.mouse.click(x,y);await delay(500)};
  const drag=async(x,y,u,v)=>{
    await p.mouse.move(x,y);await p.mouse.down();await delay(180);
    await p.mouse.move(u,v,{steps:7});await delay(450);
    const ghost=()=>p.evaluate(([x,y])=>Array.from(document.querySelectorAll('.node'),n=>n.getBoundingClientRect())
      .some(b=>b.width>100&&b.height>50&&Math.abs(b.x+b.width/2-x)<2&&Math.abs(b.y+b.height/2-y)<2),[u,v]);
    assert.ok(await ghost(),'template preview follows the pointer');
    await p.screenshot({path:path.join(dir,'Template_Drag.png')});
    await p.mouse.up();await delay(650);
  };
  const inputs=p.locator('input:not([placeholder="Search project"])');
  const values=()=>inputs.evaluateAll(a=>a.map(x=>x.value));
  async function expectValue(i,v){
    try{await until(async()=> (await values())[i]===v,'field '+i+' = '+v,9000)}
    catch(e){console.log(await values());throw e}
  }
  try {
    await p.goto(url);
    await expectValue(1,'Add');
    await click(150,113);
    await until(async()=>await inputs.first().getAttribute('placeholder')==='Search templates','templates palette');
    await inputs.first().fill('Loading Panel');
    await delay(700);
    await click(60,217);
    await delay(550);
    await p.screenshot({path:path.join(dir,'Template_Preview.png')});
    await click(365,628);
    await expectValue(1,'Loading_Panel');
    await expectValue(6,'Preparing your workspace');
    await click(30,70);
    await click(95,70);
    await click(30,70);
    await drag(75,217,420,333);
    await expectValue(1,'Loading_Panel');
    await click(1127,413);
    await delay(500);
    assert.deepEqual(errors,[]);
    console.log('PASS WB search, preview, insert, custom field, undo, redo and drag');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
