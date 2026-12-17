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
  const themeX=()=>p.viewportSize().width-82;
  const inputs=p.locator('input:not([placeholder="Search project"])');
  const values=()=>inputs.evaluateAll(a=>a.map(x=>x.value));
  async function expectValue(i,v){
    try{await until(async()=> (await values())[i]===v,'field '+i+' = '+v,9000)}
    catch(e){console.log(await values());throw e}
  }
  try {
    await p.goto(url);
    await expectValue(1,'Add');
    const shot=async name=>p.screenshot({path:path.join(temp,name+'.png')});
    const fieldColor=page=>page.locator('input').first().evaluate(el=>getComputedStyle(el).color);
    const light=await fieldColor(p);
    await shot('WorkspaceLight');
    await click(1204,411);
    await shot('Events');
    await click(1125,411);
    await expectValue(1,'Add');
    await inputs.nth(1).fill('Pending');
    await click(themeX(),26);
    await expectValue(1,'Pending');
    const dark=await fieldColor(p);
    assert.notEqual(dark,light);
    await inputs.nth(1).fill('Add');
    await p.mouse.move(912,56);await delay(300);
    await shot('WorkspaceDark');
    const other=await browser.newPage({viewport:{width:1360,height:850}});
    await other.goto(url);
    await other.locator('input').nth(4).waitFor();
    assert.equal(await fieldColor(other),dark);
    await other.mouse.click(themeX(),26);await delay(600);
    assert.equal(await fieldColor(other),light);
    assert.equal(await fieldColor(p),dark);
    await other.close();
    await p.bringToFront();
    const opened=p.waitForEvent('popup');
    await click(554,24);
    const manual=await opened;
    await manual.waitForSelector('html.dark');
    await manual.locator('.action').click();
    await manual.waitForSelector('html.dark');
    await manual.close();
    await click(745,72);await delay(350);
    await shot('CompareDark');
    await click(1216,27);await shot('CompareLight');
    await click(1216,27);await click(1295,27);
    await click(960,115);
    const code=p.locator('textarea').first();
    const text=await code.inputValue()+'\n# Unsaved text\n';
    await code.fill(text);
    await code.press('Control+Home');await code.press('Control+h');
    const find=p.getByPlaceholder('Find text',{exact:true});
    await find.fill('Glasses');
    await p.getByPlaceholder('Replace with').fill('Total');
    await delay(360);await shot('SearchDark');
    await click(themeX(),26);
    assert.equal(await code.inputValue(),text);
    assert.equal(await find.inputValue(),'Glasses');
    assert.equal(await fieldColor(p),light);
    await click(themeX(),26);
    await p.setViewportSize({width:920,height:600});await delay(900);
    assert.equal(await find.inputValue(),'Glasses');
    await shot('CompactDark');
    await click(themeX(),26);
    assert.equal(await fieldColor(p),light);
    assert.equal(await code.inputValue(),text);
    assert.deepEqual(errors,[]);
    console.log('PASS WB preferences, independent live sessions, Help, compare, draft input, search, resize and compact switch');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
