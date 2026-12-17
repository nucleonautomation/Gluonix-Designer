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
    const area=await p.evaluate(()=>[...document.querySelectorAll('.node')].filter(n=>n.data?.canvas_zoom)
      .map(n=>n.getBoundingClientRect().toJSON()).sort((a,b)=>b.width*b.height-a.width*a.height)[0]);
    await p.mouse.move(area.x+20,area.y+280);
    await p.mouse.down();await delay(140);
    await p.mouse.move(area.x+495,area.y+359,{steps:4});
    await p.mouse.up();await expectValue(1,'Reset');
    await click(960,115);
    const code=p.locator('textarea').first();
    const original=await code.inputValue();
    const search=p.locator('input[placeholder="Filter by name"]');
    const widgets=p.locator('input[placeholder="Find a widget or screen"]');
    const selected=()=>code.evaluate(el=>el.value.slice(el.selectionStart,el.selectionEnd));
    const snapshot=async name=>p.screenshot({path:path.join(temp,name+'.png')});
    const opened=()=>search.waitFor({state:'visible'});
    const closed=()=>search.waitFor({state:'detached'});
    const shortcut=async()=>{await code.press('Control+Space');await opened()};
    await code.press('Control+End');
    await shortcut();
    await search.press('Enter');await closed();
    await until(async()=> (await code.inputValue()).includes('Root.Main.Reset.Get()'),'primary selection in the picker',3500);
    await code.press('Control+z');
    await until(async()=> (await code.inputValue())===original,'undo picker insertion',3500);
    await code.press('Control+Shift+z');
    await until(async()=> (await code.inputValue()).includes('Root.Main.Reset.Get()'),'redo picker insertion',3500);
    await code.press('Control+z');
    await until(async()=> (await code.inputValue())===original,'undo restored insert',3500);
    console.log('PASS WB multi-selection uses the Properties widget and keyboard history');
    await click(877,113);
    await click(area.x+18,area.y+12);
    await click(area.x+60,area.y+315);
    await expectValue(1,'Add');
    await click(960,115);
    await p.mouse.move(16,806);
    await delay(350);
    await snapshot('Picker_Code');
    await code.press('Control+End');
    await click(66,72);
    await opened();
    await click(675,237);
    await snapshot('Picker_Bind');
    await click(603,648);
    await closed();
    assert.equal(await code.inputValue(),original);
    const source=original+'\n# 🌱\ndef On_Start(App):\n    App.Count.Se\n    # keep this line\n';
    await code.fill(source);
    await code.press('Control+End');
    await code.press('ArrowUp');
    await code.press('ArrowUp');
    await code.press('End');
    await shortcut();
    assert.equal(await search.inputValue(),'Se');
    await search.press('Enter');
    await closed();
    await delay(300);
    const completed=await code.inputValue();
    assert.ok(completed.includes('App.Count.Set(')&&completed.endsWith('\n    # keep this line\n'),completed);
    assert.ok((await selected()).includes('glasses'),await selected());
    await click(265,71);
    assert.equal(await code.inputValue(),source);
    await click(330,71);
    assert.equal(await code.inputValue(),completed);
    await code.press('Control+End');
    await p.getByPlaceholder("Search project").fill("Count");
    await delay(450);
    await click(1162,245);
    await opened();
    await search.fill('Get');
    await search.press('Enter');
    await closed();
    assert.equal(await code.inputValue(),completed+'App.Count.Get()');
    await code.press('Shift+Home');
    await shortcut();
    await widgets.fill('Reset');
    await click(672,236);
    await search.fill('click');
    await delay(250);
    await search.press('Enter');
    await closed();
    await delay(200);
    assert.equal(await code.inputValue(),completed+'App.Reset.Bind(On_Click=lambda Event: None)');
    assert.equal(await selected(),'None');
    await shortcut();
    await search.press('Escape');
    await closed();
    await delay(180);
    assert.equal(await selected(),'None');
    await code.press('Control+End');
    await shortcut();
    await widgets.fill('Add');
    await click(768,239);
    await search.fill('background');
    await delay(250);
    await click(1000,650);
    await closed();
    assert.ok((await code.inputValue()).includes("App.Add.Config(Background='#5146DE')"));
    await shortcut();
    await click(670,238);
    await search.press('ArrowDown');
    await delay(180);
    await click(604,649);
    await closed();
    assert.ok((await code.inputValue()).includes("def Add_On_Double_Click(Root, Widget, Event)"),await code.inputValue());
    assert.equal(await selected(),'pass');
    await click(440,72);
    assert.equal((await code.inputValue()).split("def On_Start(").length,2);
    await code.fill('');
    await click(440,72);
    assert.equal(await selected(),'pass');
    await shortcut();
    await widgets.fill('Hint');
    await search.fill('Set');
    await delay(200);
    await search.press('Enter');
    await closed();
    assert.ok((await code.inputValue()).includes("def On_Start(Root):\n    Root.Main.Hint.Set("));
    assert.deepEqual(errors,[]);
    console.log('WB picker, cursor, selection, search, keyboard, handlers and history passed.');
  } catch(e){
    await p.screenshot({path:path.join(temp,'Picker_Error.png')});throw e;
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
