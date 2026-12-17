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
    const shot=name=>p.screenshot({path:path.join(dir,name+'.png')});
    const wheel=async(x,y,delta)=>{await p.mouse.move(x,y);await p.mouse.wheel(0,delta);await delay(430)};
    const pos=async i=>inputs.nth(i).boundingBox();
    const focused=i=>inputs.nth(i).evaluate(n=>document.activeElement===n);
    const search=p.getByPlaceholder('Search project');
    async function checkList(label,x,y,track,top,bottom){
      const clip={x:track-4,y:top,width:8,height:bottom-top};
      const thumb=()=>p.screenshot({clip});
      await p.mouse.move(x,y);await delay(440);
      const before=await thumb();
      await wheel(x,y,120);
      assert.ok(!before.equals(await thumb()),label+' wheel moved the scrollbar');
      await wheel(x,y,-120);
      assert.ok(before.equals(await thumb()),label+' returns to the top');
      await drag(track,top+10,track,bottom-5);
      await p.mouse.move(x,y);await delay(440);
      const end=await thumb();
      assert.ok(!before.equals(end),label+' drag to bottom');
      await wheel(x,y,120);
      assert.ok(end.equals(await thumb()),label+' clamps at the bottom');
      await drag(track,bottom-10,track,top+3);
      await p.mouse.move(x,y);await delay(450);
      assert.ok(before.equals(await thumb()),label+' drag back to top');
      console.log('PASS '+label+' wheel and scrollbar');
    }
    await shot('stacked');
    await checkList('Explorer',1140,237,1353,160,385);
    await checkList('Properties',1200,521,1353,436,776);
    await click(1201,414);
    await checkList('Events',1157,588,1353,436,776);
    await click(1124,414);
    await checkList('Widgets',76,378,193,175,821);
    await click(148,112);
    await checkList('Templates',44,408,193,241,821);
    await click(37,111);
    const first=await pos(1);
    await inputs.nth(1).fill('Draft');
    await p.keyboard.press('Tab');await until(()=>focused(2),'forward focus',2500);
    await p.keyboard.press('Shift+Tab');await until(()=>focused(1),'backward focus',2500);
    await wheel(first.x+20,first.y+8,120);
    await shot('scroll');
    let change=first.y-(await pos(1)).y;
    assert.ok(change>0&&change<120,change);
    await wheel(1114,587,-120);
    assert.equal((await pos(1)).y,first.y);
    await inputs.nth(1).focus();
    await p.keyboard.press('Shift+Tab');await delay(500);
    await shot('bottom');
    assert.ok((await pos(1)).y<first.y-200);
    await p.keyboard.press('Tab');await delay(450);
    assert.ok(await focused(1));
    await expectValue(1,'Draft');
    await inputs.nth(1).fill('Add');
    await drag(1353,456,1353,764);
    assert.ok((await pos(1)).y<first.y-200);
    await drag(1353,756,1353,441);
    assert.equal((await pos(1)).y,first.y);
    console.log('PASS field traversal, wheel, scrollbar and draft preservation');
    await click(1323,414);await delay(750);
    await shot('split');
    const explorer=()=>search.boundingBox();
    const tree=await explorer();
    const props=await pos(1);
    assert.ok(tree.x<950&&props.y<170,JSON.stringify({tree,props}));
    await drag(tree.x-16,378,tree.x-61,378);await delay(600);
    const wider=await explorer();
    assert.ok(wider.width>tree.width+36,JSON.stringify(wider));
    assert.equal((await pos(1)).width,props.width);
    await drag(props.x-119,388,props.x-155,388);await delay(600);
    assert.ok((await pos(1)).width>props.width+28,JSON.stringify(await pos(1)));
    assert.equal((await explorer()).width,wider.width);
    await shot('resized');
    await click(1324,113);await delay(750);
    assert.ok((await pos(1)).y>400);
    console.log('PASS independent full-height columns and stacking');
    await wheel(80,375,120);await shot('toolscroll');
    await click(149,111);await delay(550);
    await wheel(98,453,120);await shot('templates');
    await click(42,111);await delay(500);
    await click(1166,414);await delay(450);
    await wheel(1174,540,120);await shot('events');
    assert.deepEqual(errors,[]);
    console.log('PASS sidebar inputs');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
