// Real Chromium input against a fresh WB server. Uses a disposable project directory.
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('node:child_process');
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
    await expectTitle('Daily goal');
    await until(()=>p.evaluate(async()=>{
      const link=document.querySelector('link[rel=icon]');
      if(!link)return false;
      const icon=new Image();
      icon.src=link.href;
      await icon.decode();
      return icon.naturalWidth===256 && icon.naturalHeight===256;
    }),'Designer tab icon',8000);
    console.log('PASS WB Designer tab icon');
    await drag(500,574,516,586);await expectValue(2,'44');
    await drag(570,538,586,550);await expectValue(2,'60');
    await drag(735,612,747,620);await expectValue(4,'310');
    await drag(60,336,600,350);await expectValue(1,'Button_1');
    await inputs.nth(6).fill("Reader's button");await delay(220);
    await click(1200,798);await expectValue(6,"Reader's button");
    await click(30,70);await expectValue(6,'Button');
    await click(96,70);await expectValue(6,"Reader's button");
    console.log('PASS drag, resize, insert, properties, undo and redo');
    await click(1207,410);await click(1240,453);
    const code=p.locator('textarea').first();
    await until(async()=> (await code.inputValue()).includes('def Button_1_On_Click'),'generated handler');
    await code.fill((await code.inputValue())+'\n# Test code edit\n');
    await delay(400);
    await click(877,113);await click(320,24);
    await p.getByPlaceholder('Project name').fill('BrowserTest');await delay(250);
    await click(850,544);
    const file=path.join(dir,'BrowserTest','Main.py');
    await until(()=>fs.existsSync(file),'saved project',8000);
    await expectTitle('BrowserTest');
    await click(30,70);
    await expectTitle('BrowserTest');
    await click(96,70);
    await expectTitle('BrowserTest');
    const {readProject}=require('./T_Source.cjs');
    const doc=readProject(file);
    assert.ok(doc.screens[0].code.includes('# Test code edit'));
    assert.equal(doc.screens[0].nodes.at(-1).props.Value,"Reader's button");
    await click(179,23);await p.getByPlaceholder('Project name').fill('Fresh');await delay(250);await click(850,544);
    await expectTitle('Fresh');
    await click(238,24);await p.mouse.dblclick(630,369);await delay(500);
    await expectTitle('BrowserTest');
    await click(960,115);assert.ok((await code.inputValue()).includes('Test code edit'));
    await click(877,115);
    const exported=p.waitForEvent('download');
    await click(405,24);
    await p.getByPlaceholder('Export folder').fill('Exports');
    await delay(350);
    await p.screenshot({path:path.join(dir,'Mesa_Export.png')});
    await click(919,642);
    const download=await exported;
    assert.equal(download.suggestedFilename(),'BrowserTest.zip');
    assert.equal(await download.failure(),null);
    await p.getByPlaceholder('Project name').waitFor({state:'detached'});
    await until(()=>fs.existsSync(path.join(dir,'Exports','BrowserTest','Runtime','UI','__init__.py')),'export');
    const output=path.join(dir,'Exports','BrowserTest');
    assert.ok(fs.existsSync(path.join(output,'Runtime','Lib','L_Runtime.py')));
    assert.deepEqual(fs.readdirSync(output).filter(name=>name.endsWith('.py')),['Main.py']);
    const archive=path.join(dir,'BrowserTest.zip');
    await download.saveAs(archive);
    const listing=execFileSync(process.env.PYTHON || 'python',['-B','-m','zipfile','-l',archive],{encoding:'utf8',windowsHide:true});
    assert.match(listing,/^Main\.py\s/m);
    assert.match(listing,/^Runtime\/Lib\/L_Runtime\.py\s/m);
    assert.match(listing,/^Runtime\/UI\/__init__\.py\s/m);
    assert.doesNotMatch(listing,/^(runtime\.py\s|Lib\/|UI\/)/im);
    assert.doesNotMatch(listing,/^Runtime\/Gluonix\//m);
    await click(405,24);
    await p.getByPlaceholder('Project name').fill('SharedRuntime');
    await click(846,444);
    const shared=p.waitForEvent('download');
    await click(919,642);
    const small=await shared;
    const compact=path.join(dir,'SharedRuntime.zip');
    await small.saveAs(compact);
    const files=execFileSync(process.env.PYTHON || 'python',['-B','-m','zipfile','-l',compact],{encoding:'utf8',windowsHide:true});
    assert.match(files,/^Main\.py\s/m);
    assert.doesNotMatch(files,/^Runtime\//m);
    const requirements=fs.readFileSync(path.join(dir,'Exports','SharedRuntime','requirements.txt'),'utf8');
    assert.match(requirements,/^Gluonix==\d+\.\d+\.\d+\s*$/);
    console.log('PASS handlers, code editing, save, new, reopen and both export choices');
    await click(476,25);
    const projectName=p.getByPlaceholder('Project name');
    await projectName.fill('AReview');
    await until(async()=>await projectName.inputValue()==='AReview','Save as name',3000);
    await click(850,544);
    const review=path.join(dir,'AReview','Main.py');
    await until(()=>fs.existsSync(review),'Python copy');
    await expectTitle('AReview');
    console.log('PASS browser title on startup, save, new, reopen and Save As');
    assert.deepEqual(readProject(review).screens,doc.screens);
    assert.deepEqual(readProject(file),doc);
    console.log('PASS independent Python copy');
    await p.setViewportSize({width:1100,height:720});await delay(900);
    await click(63,336);await expectValue(1,'Button_2');
    await click(30,70);
    assert.deepEqual(errors,[]);
    console.log('PASS resized workspace');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
