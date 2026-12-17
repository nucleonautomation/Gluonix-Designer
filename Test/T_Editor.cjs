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
    await click(960,115);
    const code=p.locator('textarea').first();
    const original=await code.inputValue();
    const find=p.getByPlaceholder('Find text',{exact:true});
    const replace=p.getByPlaceholder('Replace with',{exact:true});
    const position=()=>code.evaluate(el=>el.selectionStart);
    const selected=()=>code.evaluate(el=>el.value.slice(el.selectionStart,el.selectionEnd));
    const shot=async name=>p.screenshot({path:path.join(temp,name+'.png')});
    assert.ok(original.includes('def Add_Glass'));
    await click(179,72);
    await until(async()=>await selected()==='Add_Glass','selected widget handler');
    await shot('WidgetCode');
    await click(817,72);
    await code.waitFor({state:'detached'});
    await expectValue(1,'Add');
    await click(960,115);
    await click(255,114);
    const shared=await code.inputValue();
    assert.ok(!shared.includes('def Add_Glass'));
    await click(389,114);
    assert.equal(await code.inputValue(),original);
    console.log('PASS WB widget code, design selection and separate shared source');
    const add=async name=>{
      await click(697,114);
      const field=p.getByPlaceholder('Helpers.py');
      await field.fill(name);await field.press('Enter');
      await field.waitFor({state:'detached'});
      assert.equal(await code.inputValue(),'');
    };
    await code.press('Control+End');
    await code.pressSequentially('# first');
    await delay(1050);
    await code.pressSequentially(' and second');
    await code.press('Control+z');
    await until(async()=>await code.inputValue()===original+'# first','undo only the latest typing burst',3000);
    await code.press('Control+y');
    await until(async()=>await code.inputValue()===original+'# first and second','redo typing',3000);
    await code.press('Control+z');await delay(300);
    await code.press('Control+z');
    await until(async()=>await code.inputValue()===original,'restore original source',3000);
    console.log('PASS WB separate typing bursts');
    await add('Helpers');
    const helper="# 🌱\ndef Format_Total(Glasses):\n    return f'{Glasses} glasses'\n";
    await code.fill('    if Value:');
    await code.press('End');await code.press('Enter');
    assert.equal(await code.inputValue(),'    if Value:\n        ');
    await code.fill(Array.from({length:180},(_,i)=>'print("🌊 # '+i+'")  # note').join('\n'));
    await code.press('Control+End');
    await until(()=>code.evaluate(el=>{
      const [gutter,overlay]=el.parentElement.querySelectorAll('pre');
      return el.scrollTop>0 && Math.abs(gutter.scrollTop-el.scrollTop)<2 &&
        Math.abs(overlay.scrollTop-el.scrollTop)<2 && overlay.textContent===el.value
    }),'Scrolled tokens and gutter must align',5000);
    await code.press('Control+Home');await code.press('End');
    await code.pressSequentially(' active');
    assert.ok(await code.evaluate(el=>{
      const overlay=el.parentElement.querySelectorAll('pre')[1];
      return !overlay.hidden&&overlay.textContent===el.value;
    }),'Typing should keep highlighted text visible');
    await code.fill("First\nSecond");
    await code.press('Control+a');await code.press('Tab');await delay(200);
    assert.equal(await code.inputValue(),"    First\n    Second");
    await code.press('Shift+Tab');await delay(200);
    assert.equal(await code.inputValue(),"First\nSecond");
    await code.fill("raise RuntimeError('Never run')\nif :\n");
    await click(255,114);await click(705,71);
    assert.equal(await selected(),'if :');
    await code.fill(helper);
    await until(async()=>code.evaluate(el=>[...el.parentElement.querySelectorAll('pre span')].some(s=>s.textContent==='def')),'Python colors');
    const colors=await code.evaluate(el=>Object.fromEntries([...el.parentElement.querySelectorAll('pre span')].map(s=>[s.textContent,s.style.color])));
    assert.equal(colors['def'],'rgb(119, 39, 179)');
    assert.equal(colors['Format_Total'],'rgb(20, 89, 184)');
    assert.equal(colors['# 🌱'],'rgb(88, 113, 99)');
    await add('Events.py');
    const events="def On_Start(App):\n    App.Hint.Set('Ready')\n";
    await code.fill(events);
    await click(669,114);
    assert.equal(await code.inputValue(),original);
    // Keep the footer at normal height so the search dialog fits.
    await click(705,71);
    await click(p.viewportSize().width-82,26);
    await shot('EditorDark');
    assert.equal(await code.evaluate(el=>getComputedStyle(el.parentElement).backgroundColor),'rgb(15, 23, 42)');
    assert.equal(await code.evaluate(el=>[...el.parentElement.querySelectorAll('pre span')].find(s=>s.textContent==='def').style.color),'rgb(196, 165, 255)');
    await click(p.viewportSize().width-82,26);
    await shot('EditorLight');
    await code.press('Control+Home');
    const layout=await code.boundingBox();
    await code.press('Control+f');
    await find.fill('Glasses');
    await find.press('Control+h');
    await replace.waitFor();
    assert.equal(await find.count(),1);
    assert.deepEqual(await code.boundingBox(),layout);
    assert.equal(await find.inputValue(),'Glasses');
    await replace.fill('Total');
    await delay(300);
    await click(1015,312);
    await click(1059,312);
    await click(1316,239);
    await shot('Editor');
    assert.equal(await selected(),'Glasses');
    await click(1205,312);
    const once=original.replace('Glasses','Total');
    assert.equal(await code.inputValue(),once);
    await click(1288,312);
    assert.equal(await code.inputValue(),original.replaceAll('Glasses','Total'));
    await click(271,72);
    assert.equal(await code.inputValue(),once);
    await click(271,72);
    assert.equal(await code.inputValue(),original);
    const before=await find.boundingBox();
    await p.mouse.move(1002,200);await p.mouse.down();await p.mouse.move(902,244,{steps:5});await p.mouse.up();await delay(350);
    assert.ok((await find.boundingBox()).x<before.x-50,'drag popup');
    await code.press('Escape');
    await find.waitFor({state:'detached'});
    await click(646,114);
    await click(389,114);
    assert.equal(await code.inputValue(),helper);
    await code.press('Control+g');
    const line=p.getByPlaceholder('Line number');
    await line.fill('3');await line.press('Enter');
    await line.waitFor({state:'detached'});
    assert.equal(await position(),helper.indexOf('    return'));
    await code.press('Control+f');
    await find.fill('Glasses');
    await find.press('Enter');await delay(300);
    assert.equal(await selected(),'Glasses');
    await code.press('Shift+F3');await delay(230);
    assert.equal(await position(),helper.indexOf('Glasses'));
    await code.press('Escape');
    await click(439,71);
    assert.equal(await code.inputValue(),events);
    await click(581,114);
    assert.equal(await code.inputValue(),helper);
    await click(741,114);
    await shot('FileList');
    await p.mouse.dblclick(557,408);await delay(500);
    assert.equal(await code.inputValue(),events);
    await code.press('Control+s');
    const name=p.getByPlaceholder('Project name');
    await name.fill('Editor');
    await click(850,544);
    const file=path.join(dir,'Editor','Main.py');
    await until(()=>fs.existsSync(file),'saved tabs',5000);
    assert.equal(fs.readFileSync(file,'utf8').split('# --- Custom Python ---\n')[1],shared);
    assert.equal(require('./T_Source.cjs').readProject(file).screens[0].code,original);
    assert.equal(fs.readFileSync(path.join(dir,'Editor','Scripts','Helpers.py'),'utf8'),helper);
    assert.equal(fs.readFileSync(path.join(dir,'Editor','Scripts','Events.py'),'utf8'),events);
    await p.setViewportSize({width:920,height:600});await delay(900);
    await click(358,114);
    await find.waitFor();
    await find.press('Control+h');
    await replace.waitFor();
    await shot('EditorSmall');
    const bounds=await code.boundingBox();
    assert.ok(bounds.x+bounds.width<685 && bounds.y+bounds.height<=530, JSON.stringify(bounds));
    assert.equal(await code.inputValue(),events);
    assert.deepEqual(errors,[]);
    console.log('Passed WB file tabs, search, replace, undo, go to line, navigation, save and resize.');
  } catch(e){
    await p.screenshot({path:path.join(temp,'Editor_Error.png')});throw e;
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
