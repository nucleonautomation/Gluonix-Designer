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
  const Timer=setTimeout(()=>browser.close(),60000);
  p.on('crash',()=>console.error('page crashed'));p.setDefaultTimeout(15000);
  const click=async(x,y)=>{await p.mouse.click(x,y);await delay(500)};
  const inputs=p.locator('input:not([placeholder="Search project"])');
  const values=()=>inputs.evaluateAll(a=>a.map(x=>x.value));
  async function expectValue(i,v){
    try{await until(async()=> (await values())[i]===v,'field '+i+' = '+v,9000)}
    catch(e){console.log(await values());throw e}
  }
  try {
    await p.goto(url);
    await expectValue(1,'Add');
    await click(960,115);
    const code=p.locator('textarea').first();
    const text="def Price(): return 23\n".repeat(12000);
    await code.click();console.log('Editor ready');await code.press('Control+a');console.time('Large insertion');await p.keyboard.insertText(text);console.timeEnd('Large insertion');
    const info=()=>code.evaluate(el=>{
      const g=el.parentNode.querySelector('pre'),pre=el.parentNode.querySelector('pre.code');
      const top=Math.floor(el.scrollTop/parseFloat(getComputedStyle(el).lineHeight))+1;
      return {top,first:g.textContent.split('\n')[0],count:g.textContent.split('\n').length,
        offset:g.scrollTop,spans:pre.querySelectorAll('span').length,painted:pre.textContent===el.value,
        active:!!g.querySelector('[data-active-line]'),visible:!pre.hidden}
    });
    await until(async()=>{const row=await info();return row.count>10&&row.painted&&row.spans>0},'large syntax paint');
    console.log("Initial",await info());await code.press("Control+Home");await code.press("Control+End");
    console.log("After jump",await info());
    await until(async()=>{const row=await info();return row.top>11800&&row.first>11800&&row.count<180&&row.active},'last gutter marker');
    const last=await info();
    assert(last.spans<3000&&last.visible);
    console.log('PASS last visible window',last);
    await code.pressSequentially('# checkpoint');
    await until(async()=>{const row=await info();return row.painted&&row.visible&&row.active},'updated code');
    assert.equal(await code.inputValue(),text+'# checkpoint');
    await code.press("Control+Home");
    await until(async()=>{const row=await info();return row.top===1&&row.first==="1"&&row.active},'first gutter marker');
    await code.press('Control+a');await p.keyboard.insertText("def Short(): return 1\n");
    await until(async()=>{const row=await info();return row.count===2&&row.painted&&row.visible},'short editor after long buffer');
    await code.press("Control+z");
    await until(async()=> (await code.inputValue())===text+'# checkpoint','undo shrink');
    await code.press("Control+y");
    await until(async()=> (await code.inputValue())==="def Short(): return 1\n",'redo shrink');
    console.log('PASS WB 12000 lines, virtual gutter, last/first, editing, shrink, undo, redo');
    assert.deepEqual(errors,[]);
  } catch(e) {
    console.error(e.message.slice(0,300),errors);console.log('EDITOR',await p.locator('textarea').first().evaluate(el=>[...el.parentNode.querySelectorAll('pre')].map(e=>[e.textContent.length,e.textContent.slice(0,66),e.hidden,e.children.length,e.scrollTop,e.querySelector('[data-active-line]')?.textContent])));
    throw e;
  } finally {
    clearTimeout(Timer);
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
