const { chromium } = require('playwright');
const { spawn, execFileSync } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname,'..');
const python = process.env.PYTHON || 'python';
fs.mkdirSync(path.join(root,'Temp'),{recursive:true});
const folder = fs.mkdtempSync(path.join(root,'Temp','studio-'));
const project = path.join(folder,'LayerReview','Main.py');
const env = {...process.env,GLUONIX_HOME:folder,PYTHONUTF8:'1'};
const delay = ms => new Promise(resolve=>setTimeout(resolve,ms));
let server,browser,log='',errors=[];
async function until(condition,label){
  const end = Date.now()+18000;
  while(Date.now()<end){
    const result=await condition();
    if(result)return result;
    await delay(100);
  }
  throw Error('Timed out waiting for '+label);
}
async function run(){
  execFileSync(python,['-B','-c','from Test.T_Designer_Motion import Motion_Project,Save_Project,Path,sys; Project=Motion_Project(); Project["code"]="import os, missing_module as Example\\nfrom missing_library import Settings\\ntry:\\n    import optional_library\\nexcept ImportError:\\n    pass\\n"; Save_Project(Project,Path(sys.argv[1]))',project],{cwd:root,env,windowsHide:true});
  server=spawn(python,['-Bu','Designer.py','--base','WB','--no-browser','--projects',folder,project],{cwd:root,env,windowsHide:true});
  server.stdout.on('data',chunk=>log+=chunk);
  server.stderr.on('data',chunk=>errors.push(chunk.toString()));
  const url=await until(()=>log.match(/http:\/\/127\.0\.0\.1:\d+\/[\w-]+/)?.[0],'Designer');
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const page=await browser.newPage({viewport:{width:1360,height:850}});
  page.on('pageerror',error=>errors.push(error.message));
  const shot=async name=>page.screenshot({path:path.join(folder,name+'.png')});
  const command=async text=>{
    await page.mouse.click(32,26);
    const input=page.getByPlaceholder('Search commands or keyboard shortcuts');
    await input.waitFor({timeout:6000});
    await input.fill(text);
    await delay(500);
    await input.press('Enter');
    await delay(700);
    assert.equal(await page.getByPlaceholder('Filter actions').count(),0);
  };
  const close=async()=>{await page.keyboard.press('Escape');await delay(360)};
  await page.goto(url);
  await page.getByPlaceholder('Search widgets').waitFor({timeout:10000});
  await delay(700);
  await page.mouse.click(960,114);
  await delay(650);
  await page.mouse.click(247,114);
  await delay(800);
  const marks=await page.locator('[data-problem]').evaluateAll(spans=>spans.map(s=>[s.innerText,s.style.textDecoration,s.title]));
  console.log(marks);
  await shot('Import_Checks');
  const imports=marks.filter(item=>/^(Cannot resolve import|Check conditional or dynamic import)/.test(item[2]));
  assert.deepEqual(imports.map(item=>item[0]),['missing_module','missing_library','optional_library']);
  assert.ok(imports[0][1].includes('237, 71, 93'));
  assert.ok(imports[2][1].includes('222, 153, 25'));
  assert.ok(marks.some(item=>item[2]==='Unused import os'));
  for(const [query,image] of [['Tools & Dependencies','Dependencies'],['Application settings','Application_Settings'],['Build application','Application_Build'],['Resolve imports','Import_Options'],['System diagnostics','Diagnostics']]){
    console.log(query);
    await command(query);
    await shot(image);
    const hit=async(x,y)=>{await page.mouse.click(x,y);await delay(420)};
    if(image==='Application_Build'){
      await hit(859,445);
      await hit(565,248);
      await shot('Compilation');
      await hit(777,248);
      await hit(633,338);
      await shot('Build_Options');
      await hit(976,649);
      await page.getByPlaceholder('Extra module names').waitFor({state:'detached',timeout:12000});
      await delay(500);
      await shot('Build_Review');
    }
    if(image==='Application_Settings'){
      await hit(842,256);
      await shot('Window_Settings');
    }
    await close();
  }
  assert.deepEqual(errors,[]);
  console.log('PASS WB diagnostic ranges, warning colors, Studio commands and settings');
}
run().catch(error=>{console.error(error,errors);process.exitCode=1}).finally(async()=>{
  console.log('Captures',folder);
  if(browser)await browser.close();
  if(server)server.kill();
});
