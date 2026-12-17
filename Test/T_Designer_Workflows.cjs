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
  const expectTitle=name=>until(async()=>await p.title()==='Gluonix Designer - '+name,'active project title '+name,8000);
  async function expectValue(i,v){
    try{await until(async()=> (await values())[i]===v,'field '+i+' = '+v,9000)}
    catch(e){console.log(await values());throw e}
  }
  try {
    await p.goto(url);
    await expectValue(1,'Add');
    await p.getByPlaceholder('Search project').fill('Files');
    await delay(380);
    await click(1341,172);
    await p.getByPlaceholder('Helpers.py').fill('Shared/Feature');
    await click(824,487);
    await p.locator('textarea').first().fill('# stored helper');
    await click(450,114);
    await p.getByPlaceholder('Search project').fill('Feature');
    await delay(440);
    await click(1156,220);
    assert.equal(await p.locator('textarea').first().inputValue(),'# stored helper');
    await p.getByPlaceholder('Search project').fill('');
    await click(875,113);
    await expectValue(1,'Add');
    console.log('PASS Explorer file creation, tab close and nested file search');
    const shot=name=>p.screenshot({path:path.join(dir,name+'.png')});
    const boxes=()=>p.evaluate(()=>Array.from(document.querySelectorAll('.node'),n=>n.getBoundingClientRect().toJSON()));
    const has=async(x,y,w,h)=>(await boxes()).some(b=>Math.abs(b.x-x)<2&&Math.abs(b.y-y)<2&&b.width===w&&b.height===h);
    async function hold(x,y,u,v){
      await p.mouse.move(x,y);await p.mouse.down();await delay(190);
      await p.mouse.move(u,v,{steps:6});await delay(480);
    }
    async function release(){await p.mouse.up();await delay(650)}
    await shot('workspace');
    await p.mouse.move(1235,460);await p.mouse.wheel(0,120);await delay(440);
    assert.ok((await inputs.nth(1).boundingBox()).y<428);
    assert.equal((await values())[1],'Add');
    await p.mouse.wheel(0,-120);await delay(430);await expectValue(1,'Add');
    console.log('PASS input wheel');
    await hold(570,538,586,550);
    await shot('moving');
    assert.ok(await has(574,540,24,20),'live grip');
    await release();await expectValue(2,'60');
    await hold(735,612,747,620);await shot('resizing');
    assert.ok(await has(742,615,10,10),'live resize');
    await release();await expectValue(4,'310');
    await click(35,70);await click(35,70);
    await hold(58,335,660,382);await shot('ghost');
    assert.ok(await has(594,362,132,40),'widget ghost');
    await p.keyboard.press('Escape');await delay(420);await release();
    await expectValue(1,'Add');
    assert.ok(!(await has(594,362,132,40)),'ghost cleanup');
    console.log('PASS held widget, handles and escape');
    await hold(634,747,634,677);await shot('divider');
    assert.ok((await boxes()).some(b=>b.height===3&&b.width>830&&b.y<690),'divider line');
    await p.keyboard.press('Escape');await release();
    assert.ok(!(await boxes()).some(b=>b.height===3&&b.width>830&&b.y<690));
    await p.keyboard.down('Control');await hold(386,531,875,620);
    await release();await p.keyboard.up('Control');await shot('multi');
    await expectValue(1,'Reset');
    await hold(635,537,647,545);await release();await shot('group');
    await expectValue(2,'368');
    console.log('PASS divider, ctrl rectangle and shared movement');
    await p.mouse.click(496,591,{button:'right'});await delay(560);await shot('context');
    await click(544,651);await delay(450);
    const search=p.getByPlaceholder('Search project');
    await search.fill('count');await delay(550);await shot('filtered');
    await click(1145,246);await expectValue(1,'Count');
    await search.fill('');await delay(300);
    await click(1165,290);await expectValue(1,'Summary');await shot('container');
    await click(1115,290);await delay(350);await shot('collapsed');
    await click(1115,290);
    await click(757,113);await delay(400);
    await click(560,400);
    await p.keyboard.press('Control+v');await expectValue(1,'Reset');
    await click(959,115);
    await p.locator('textarea').first().fill('# Second screen');await delay(320);
    await click(646,114);await delay(500);
    assert.notEqual(await p.locator('textarea').first().inputValue(),'# Second screen');
    await click(669,115);await delay(400);
    assert.equal(await p.locator('textarea').first().inputValue(),'# Second screen');
    await click(875,114);await click(416,114);
    await shot('closed');
    await p.mouse.click(243,112,{button:'right'});await delay(500);await shot('screenmenu');
    await p.keyboard.press('Escape');
    await delay(400);await click(183,26);
    const name=p.getByPlaceholder('Project name');
    await name.fill('Spare');await click(857,545);
    await expectTitle('Spare');
    await click(182,26);await name.fill('Active');await click(857,545);
    await expectTitle('Active');
    await click(p.viewportSize().width-130,27);await shot('projects');
    await click(523,365);await shot('chosen');
    assert.equal(await p.title(),'Gluonix Designer - Active');
    await click(715,589);await shot('removed');
    assert.equal(await p.title(),'Gluonix Designer - Active');
    await p.mouse.dblclick(530,316);await delay(650);
    await expectTitle('Daily goal');
    console.log('PASS project selection, inactive close, double-click activation');
    assert.deepEqual(errors,[]);
    console.log('PASS explorer search and screen/code navigation');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
