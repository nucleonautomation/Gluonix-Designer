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
    async function drag(x,y,endX,endY){
      await p.mouse.move(x,y);await p.mouse.down();
      await p.mouse.move(endX,endY,{steps:7});await p.mouse.up();await delay(920);
    }
    await click(757,114);
    await expectValue(1,"Screen_1");
    await drag(350,112,239,112);
    await click(350,112);
    await expectValue(1,"Add");
    await click(242,112);
    await expectValue(1,"Screen_1");
    const inspector=()=>inputs.nth(1).boundingBox();
    const before=await inspector();
    await click(1217,390);
    await delay(750);
    assert.ok((await inspector()).y<before.y-160);
    await click(1217,97);
    await delay(750);
    assert.ok(Math.abs((await inspector()).y-before.y)<5);
    const toolbox=()=>inputs.first().boundingBox();
    const start=await toolbox();
    await drag(200,470,240,470);
    assert.ok((await toolbox()).width>start.width+25);
    const count=await inputs.count();
    await command('panel settings');
    assert.equal(await inputs.count(),count);
    await shot('PanelSettings');
    await click(624,541);
    await delay(550);
    await click(745,438);
    await delay(850);
    assert.ok(Math.abs((await inspector()).x-(1360-360+110))<10,JSON.stringify(await inspector()));
    await inputs.first().fill("Command_Palette");
    await delay(500);
    await click(90,219);
    await expectValue(1,'Command_Palette_1');
    await shot("DesignedPalette");
    assert.deepEqual(errors,[]);
    console.log('PASS Designer screen reorder, inspector collapse and restore, splitter resize, panel settings and palette insertion');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
