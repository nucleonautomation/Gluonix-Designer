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
    const shot=async name=>p.screenshot({path:path.join(temp,name+'.png')});
    const search=p.locator('input').last();
    async function command(value){
      await click(36,26);
      await search.fill(value);
      await delay(420);
      await search.press('Enter');
      await delay(720);
    }
    await click(36,26);
    await shot('Studio');
    await search.press('Escape');
    await delay(300);
    await command('Split design');
    const code=p.locator('textarea').first();
    await code.waitFor();
    assert.ok((await code.inputValue()).includes('Add_Glass'));
    await shot('Split');
    const source=await code.inputValue();
    await code.fill("Counter = 8\ndef Incomplete(:\n    pass\n");
    await command("View Problems");
    await delay(950);
    await code.press("Control+Home");
    await code.press("F8");
    await until(async()=>await code.evaluate(el=>el.selectionStart===el.value.indexOf("def Incomplete")),"F8 to syntax error",5000);
    await shot("WorkbenchWB");
    await code.fill(source);
    await delay(600);
    console.log("PASS WB Problems and F8 from real editor input");
    await code.press('Control+Shift+p');
    await delay(550);
    await search.fill('toggle bookmark');
    await delay(300);
    await search.press('Enter');
    await delay(400);
    await code.press('Control+End');
    await code.press('Enter');
    await code.press('(');
    await delay(460);
    assert.ok((await code.inputValue()).trimEnd().endsWith('()'));
    await code.press('Control+d');
    await delay(500);
    assert.match(await code.inputValue(),/\(\)\n\(\)/);
    await code.press('F9');
    await delay(400);
    await command('Find in project');
    const projectFind=p.getByPlaceholder('Search Python files',{exact:true});
    await projectFind.fill('Add_Glass');
    await delay(500);
    await projectFind.press('Enter');
    await delay(650);
    assert.equal(await code.evaluate(e=>e.value.slice(e.selectionStart,e.selectionEnd)),'Add_Glass');
    await click(p.viewportSize().width-82,26);
    assert.equal(await code.evaluate(el=>getComputedStyle(el.parentElement).backgroundColor),'rgb(15, 23, 42)');
    await shot('SplitDark');
    await p.setViewportSize({width:920,height:600});
    await delay(1000);
    assert.ok(await code.evaluate(el=>el.parentElement.clientWidth>400 && el.clientWidth>370));
    await shot('SplitSmall');
    assert.deepEqual(errors,[]);
    console.log('PASS Studio browser commands, split, pairs, line edits, project search, theme and resize');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
