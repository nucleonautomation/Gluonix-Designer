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
  server=spawn(process.env.PYTHON || 'python',['-Bu','Test/T_Containers.py','WB'],
               {cwd:root,windowsHide:true,env:{...process.env,TEMP:temp,TMP:temp,PYTHONUTF8:'1'}});
  server.stdout.on('data',d=>{log+=d;console.log(d.toString().trim())});
  server.stderr.on('data',d=>{errors.push(d.toString());console.error(d.toString())});
  const url=await until(()=>log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0],'server');
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const p=await browser.newPage({viewport:{width:1020,height:670}});
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(10000);
  const click=async(x,y)=>{await p.mouse.click(x,y);await delay(500)};
  try {
    await p.goto(url);
    await until(()=>log.includes("READY []"),'initial build',7000);
    await delay(600);
    const shot=name=>p.screenshot({path:path.join(temp,name+'.png')});
    const drag=async(x,y,end)=>{await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(end,y,{steps:8});await p.mouse.up();await delay(450)};
    await shot('Containers');
    await drag(225,74,285);
    assert.ok(log.includes("Splitter Resize 260"),log);
    await click(672,95);
    assert.ok(log.includes("Dock Collapse 0"),log);
    await click(526,95);
    assert.ok(log.includes("Dock Expand 145"),log);
    await click(180,218);
    assert.ok(log.includes("Tabs Select Reports"),log);
    await drag(180,218,54);
    assert.ok(log.includes("Tabs Move Reports"),log);
    await click(160,492);
    await click(170,622);
    assert.ok(log.includes("Accordion Expand Settings"),log);
    const search=p.locator('input').last();
    await search.fill('save');
    await delay(350);
    await shot('ContainersChanged');
    await search.press('Enter');await delay(500);
    assert.ok(log.includes("SAVED"),log);
    await click(140,220);
    assert.ok(log.includes("Tabs Close Reports"),log);
    await search.fill('');await delay(350);
    await search.press('ArrowDown');await search.press('Enter');await delay(500);
    assert.ok(log.split("SAVED").length===3,log);
    assert.deepEqual(errors,[]);
    console.log('PASS browser resize drag, dock, tab reorder/close, accordion and searchable commands');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
