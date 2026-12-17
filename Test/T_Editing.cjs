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
  const inputs=p.locator('input:not([placeholder="Search project"])');
  const values=()=>inputs.evaluateAll(a=>a.map(x=>x.value));
  async function expectValue(i,v){
    try{await until(async()=> (await values())[i]===v,'field '+i+' = '+v,9000)}
    catch(e){console.log(await values());throw e}
  }
  try {
    await p.goto(url);
    await expectValue(1,'Add');
    const search=p.locator('input').last();
    async function command(value){
      await click(36,26);
      await search.fill(value);
      await delay(420);
      await search.press('Enter');
      await delay(720);
    }
    const board=()=>p.evaluate(()=>[...document.querySelectorAll('.node')].filter(n=>n.data?.canvas_zoom).map(n=>n.getBoundingClientRect().toJSON()).sort((a,b)=>b.width*b.height-a.width*a.height)[0]);
    const before=await board();
    const wheel=async(page,x,y,dy)=>{
      await page.mouse.move(x,y);
      await page.keyboard.down('Control');await page.mouse.wheel(0,dy);await page.keyboard.up('Control');await delay(450);
    };
    await wheel(p,before.x+54,before.y+315,-120);
    const after=await board();
    assert.ok(after.width>before.width,JSON.stringify({before,after}));
    assert.ok(Math.abs(after.x+54*1.1-before.x-54)<2);
    await wheel(p,before.x+54,before.y+315,120);
    const area=await board();
    await p.mouse.move(area.x+20,area.y+280);await p.mouse.down();await delay(160);
    await p.mouse.move(area.x+495,area.y+359,{steps:4});await delay(200);await p.mouse.up();await delay(450);
    await expectValue(1,'Reset');
    await command('Match width');
    await click(area.x+18,area.y+12);
    await click(area.x+60,area.y+315);
    await expectValue(1,'Add');await expectValue(4,'120');
    await click(28,70);await expectValue(4,'298');
    console.log('PASS WB anchored zoom, box selection, match width and undo');
    await command('Split design and code');
    const code=p.locator('textarea').first();
    await code.waitFor();
    const initial=await code.inputValue();
    const rect=await code.boundingBox();
    const font=()=>code.evaluate(el=>parseFloat(getComputedStyle(el).fontSize));
    const original=await font();
    await wheel(p,rect.x+75,rect.y+70,-120);
    assert.ok(await font()>original);
    assert.equal(await code.inputValue(),initial);
    await command('New code group');
    const extra=p.locator('textarea').last();
    await until(async()=>await p.locator('textarea').count()===2,'two code views');
    await extra.fill(initial+'\n# second');await delay(420);
    assert.equal(await code.inputValue(),initial+'\n# second');
    await extra.press('Control+z');
    await until(async()=>await code.inputValue()===initial&&await extra.inputValue()===initial,'linked keyboard undo',5000);
    await extra.press('Control+y');
    await until(async()=>await code.inputValue()===initial+'\n# second'&&await extra.inputValue()===await code.inputValue(),'linked keyboard redo',5000);
    console.log('PASS WB linked keyboard undo and redo');
    const popup=p.waitForEvent('popup',{timeout:9000});
    await command('Detach code');
    const detached=await popup;
    detached.on('pageerror',e=>errors.push(e.message));
    const editor=detached.locator('textarea').first();
    await editor.waitFor({timeout:7000});
    assert.equal(await detached.title(),'Gluonix Designer - Daily goal');
    assert.equal(await detached.locator('link[rel=icon]').getAttribute('href'),await p.locator('link[rel=icon]').getAttribute('href'));
    await editor.fill(initial+'\n# detached');await delay(640);
    assert.equal(await code.inputValue(),initial+'\n# detached');
    await detached.close();
    await until(async()=>await p.locator('textarea').count()===3,'return to dock');
    assert.equal(await code.inputValue(),initial+'\n# detached');
    assert.deepEqual(errors,[]);
    console.log('PASS WB code zoom, shared edits, browser window and docking');
    await code.fill(initial);await delay(410);
    await command('Close extra views');
    await click(946,112);
    await until(async()=>await p.locator('textarea').count()===0,'switch from split to design');
    await p.setViewportSize({width:1680,height:940});
    await delay(850);
    await command('New code group');
    await until(async()=>await p.locator('textarea').count()===1,'linked source');
    await p.screenshot({path:path.join(dir,'groups.png')});
    await command('Close extra views');
    await command('Device previews');
    await delay(740);
    await p.screenshot({path:path.join(dir,'devices.png')});
    await command('Close extra views');
    await command('Context help');
    await delay(500);
    await p.screenshot({path:path.join(dir,'context.png')});
    assert.deepEqual(errors,[]);
    console.log('PASS WB linked workspace, device and help views');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
