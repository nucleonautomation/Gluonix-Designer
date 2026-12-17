// Real Chromium input against a fresh WB server. Uses a disposable project directory.
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const temp = path.join(root, 'Temp');
fs.mkdirSync(temp,{recursive:true});
const dir = fs.mkdtempSync(path.join(temp,'browser-'));
const {readProject,writeProject}=require('./T_Source.cjs');
const copy=path.join(dir,'Camera','Main.py');
writeProject(copy,readProject(path.join(root,'Program','Camera_Panels')));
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
  server=spawn(process.env.PYTHON || 'python',['-Bu','Designer.py','--base','WB','--no-browser','--projects',dir,copy],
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
    await expectValue(1,'Main');
    const shot=async name=>p.screenshot({path:path.join(temp,name+'.png')});
    await p.getByPlaceholder("Search project").fill("Camera_2"); await delay(380);
    await click(1185,226);
    await expectValue(1,'Camera_2');
    await shot('Hierarchy');
    await click(960,115);await click(245,114);
    const code=p.locator('textarea').first();
    const base=await code.inputValue();
    const type=async text=>{await code.pressSequentially(text,{delay:35});await delay(360)};
    await code.press('Control+End');
    await type('    Root.Main.Camera_2.');
    await shot('Children');
    await type('Sta');
    await code.press('Tab');await delay(250);
    assert.ok((await code.inputValue()).endsWith('Camera_2.Status'),await code.inputValue());
    await type('.Se');
    await code.press('Enter');await delay(240);
    assert.ok((await code.inputValue()).endsWith("Camera_2.Status.Set('Stopped')"),await code.inputValue());
    await code.fill(base+'    Root.Main.Camera_1.Status.Se');
    await code.press('Control+End');
    await code.press('Control+Space');
    const search=p.getByPlaceholder('Filter by name');
    await search.waitFor({state:'visible'});
    assert.equal(await search.inputValue(),'Se');
    await shot('HierarchyPicker');
    await search.press('Enter');await delay(240);
    assert.ok((await code.inputValue()).endsWith("Camera_1.Status.Set('Stopped')"));
    await code.fill(base.split("def Stop_Click")[0]+'    ');
    await code.press('Control+End');
    await type('Widget.Parent.Statu');
    await code.press('Tab');await delay(220);
    assert.ok((await code.inputValue()).endsWith('Widget.Parent.Status'),await code.inputValue());
    await code.fill(base);
    await click(877,113);
    await p.getByPlaceholder("Search project").fill("Camera_2"); await delay(380);
    await click(1185,226);
    await expectValue(1,'Camera_2');
    await click(389,72);
    await shot('Duplicated');
    await expectValue(1,'Camera_3');
    await click(326,24);
    await delay(350);
    const saved=readProject(copy);
    const nodes=saved.screens[0].nodes;
    const third=nodes.find(n=>n.name==='Camera_3');
    assert.deepEqual(nodes.filter(n=>n.parent_id===third.id).map(n=>n.name),['Title','Status','Start','Stop']);
    assert.equal(new Set(nodes.map(n=>n.id)).size,nodes.length);
    assert.deepEqual(errors,[]);
    console.log('PASS browser nested completion, picker, duplicate and save');
  } catch(e){
    await p.screenshot({path:path.join(temp,'Hierarchy_Error.png')});throw e;
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
