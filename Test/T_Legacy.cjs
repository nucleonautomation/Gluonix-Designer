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
    await click(238,24);
    const picker=p.waitForEvent('filechooser');
    await click(790,562);
    const folder=process.argv[2] ? path.resolve(process.argv[2]) : path.join(dir,'Example');
    if (!process.argv[2]) require('node:child_process').execFileSync(process.env.PYTHON || 'python',['-B','Test/test_Legacy.py',folder],{cwd:root,windowsHide:true});
    await (await picker).setFiles(folder);
    const width=p.getByPlaceholder('Target width',{exact:true});
    const height=p.getByPlaceholder('Target height',{exact:true});
    await width.waitFor();
    assert.equal(await width.inputValue(),'1280');
    assert.equal(await height.inputValue(),'720');
    await click(825,293);
    assert.deepEqual([await width.inputValue(),await height.inputValue()],['1360','850']);
    await width.fill('960');
    await height.fill('540');
    await delay(350);
    await p.screenshot({path:path.join(temp,'Import.png')});
    await click(815,552);
    const file=await until(()=>fs.readdirSync(dir).find(n=>n.endsWith(' Converted')),'conversion',5000);
    const {readProject}=require('./T_Source.cjs');
    const project=readProject(path.join(dir,file,'Main.py'));
    assert.deepEqual(project.migration.target_size,[960,540]);
    assert.equal(project.screens[0].props.Width,960);
    await width.waitFor({state:'detached'});
    await delay(650);
    await p.screenshot({path:path.join(temp,'Imported.png')});
    if (!process.argv[2]) {
      // Only execute the synthetic test fixture, never a supplied project.
      const runtime=spawn(process.env.PYTHON || 'python',['-Bu','Designer.py','--service',path.join(dir,file,'Main.py'),'--base','WB','--no-browser'],
        {cwd:root,windowsHide:true,env:{...process.env,TEMP:temp,TMP:temp,PYTHONUTF8:'1'}});
      try {
        let output='';
        runtime.stdout.on('data',d=>output+=d);
        runtime.stderr.on('data',d=>errors.push(d.toString()));
        const address=await until(()=>output.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0],'runtime');
        await p.goto(address);
        await until(()=>output.includes('Application ready (WB)'),'startup');
        const entry=p.locator('input').first();
        await entry.click();
        await p.keyboard.type('Test');
        assert.equal(await entry.inputValue(),'Test');
      } finally {runtime.kill()}
    }
    assert.deepEqual(errors,[]);
    console.log('Passed browser folder import, scaling and open.');
  } catch(e){
    await p.screenshot({path:path.join(temp,'Legacy_Error.png')});throw e;
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
