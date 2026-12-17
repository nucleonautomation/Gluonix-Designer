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
    await p.mouse.move(u,v,{steps:7});await delay(220);await p.mouse.up();await delay(650);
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

    const {readProject,writeProject}=require('./T_Source.cjs');
    const original=readProject(path.join(root,'Program','Camera_Panels'));
    const updated=JSON.parse(JSON.stringify(original));
    updated.title='Studio monitor';
    const page=updated.screens[0];
    page.nodes=page.nodes.filter(item=>item.name!=='Camera_2' && item.parent!=='Camera_2');
    page.nodes[0].props.Value='Studio monitor';
    page.nodes[1].props.Value='Select a camera to begin.';
    page.nodes[4].props.Value='Offline';
    page.nodes[5].props.Background='#0F8270';
    updated.code=updated.code.replaceAll('Running','Live');
    const src=path.join(dir,'Cameras','Main.py'), dest=path.join(dir,'Monitor','Main.py');
    writeProject(src,original);
    writeProject(dest,updated);
    const shot=async name=>p.screenshot({path:path.join(temp,name+'.png')});
    await click(238,24);await p.mouse.dblclick(630,368);await expectValue(1,'Main');
    await click(238,24);await p.mouse.dblclick(630,402);await expectValue(1,'Main');
    await shot('Project_Tabs');
    await click(750,70);
    await delay(400);await shot('Compare');
    await click(1158,519);await shot('Differences');
    await click(283,27);await shot('Compare_Code');
    await click(185,27);
    await click(1158,519);
    await click(182,710);
    await shot('Selected_Compare');
    await click(1249,821);
    await click(320,25);
    const loaded=()=>readProject(dest);
    assert.deepEqual(readProject(src),original);
    assert.equal(loaded().screens[0].nodes[7].name,'Camera_2');
    assert.notEqual(loaded().screens[0].nodes[7].id,original.screens[0].nodes[7].id);
    assert.equal(loaded().screens[0].nodes.length,12);
    await click(35,72);await click(320,25);
    assert.equal(loaded().screens[0].nodes.length,7);
    await click(97,72);await click(320,25);
    assert.equal(loaded().screens[0].nodes.length,12);
    await click(750,70);
    await click(1158,519);
    await click(153,586);
    await click(900,822);
    await click(320,25);
    assert.equal(loaded().screens[0].nodes[0].props.Value,'Camera panels');
    assert.equal(loaded().screens[0].nodes.length,12);
    await click(750,70);
    await click(165,91);
    await delay(250);await shot('Pick_Compare');
    await p.mouse.dblclick(584,319);await delay(500);
    await click(682,91);
    await p.setViewportSize({width:1000,height:660});await delay(750);
    await shot('Compact_Compare');
    await click(932,27);
    await delay(400);
    const folder=path.join(dir,'Bundle');
    fs.mkdirSync(folder);
    writeProject(path.join(folder,'Cameras','Main.py'),original);
    writeProject(path.join(folder,'Office','Main.py'),updated);
    await click(207,24);
    const picker=p.waitForEvent('filechooser');
    await click(453,462);
    await (await picker).setFiles(folder);
    await delay(1100);
    await click(415,26);
    await shot('Compact_Projects');
    assert.deepEqual(errors,[]);
    console.log('PASS project tabs, comparison, panel transfer, save, undo and redo');
  } finally {
    await p.screenshot({path:path.join(temp,'Tabs_Last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
