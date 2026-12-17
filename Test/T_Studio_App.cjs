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
  server=spawn(process.env.PYTHON || 'python',['-Bu','Test/T_Studio_App.py','WB'],
               {cwd:root,windowsHide:true,env:{...process.env,TEMP:temp,TMP:temp,PYTHONUTF8:'1'}});
  server.stdout.on('data',d=>{log+=d;console.log(d.toString().trim())});
  server.stderr.on('data',d=>{errors.push(d.toString());console.error(d.toString())});
  const url=await until(()=>log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0],'server');
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const p=await browser.newPage({viewport:{width:1360,height:850}});
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(10000);
  const click=async(x,y)=>{await p.mouse.click(x,y);await delay(500)};
  try {
    await p.goto(url);
    await until(()=>log.includes("SIZE 1360 850"),'wide screen');
    await delay(550);
    await click(85,53);
    await click(1150,53);
    await until(()=>log.includes("CLICK Panel_1 1"),'right anchor');
    await click(180,390);
    await until(()=>log.includes("CLICK Inner 1"),'scaled desktop button',4500);
    await p.setViewportSize({width:390,height:844});
    await until(()=>log.includes("SIZE 390 844"),'mobile viewport',6500);
    await delay(450);
    await click(70,53);
    await click(210,53);
    await until(()=>log.includes("CLICK Panel_1 2"),'mobile right anchor',4500);
    await click(48,390);
    await until(()=>log.includes("CLICK Inner 2"),'scaled mobile button',4500);
    assert.ok(log.includes('CLICK First 2'));
    assert.deepEqual(errors,[]);
    console.log('PASS linked instances, button handlers and responsive browser resize');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
