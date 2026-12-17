// Send real pointer, text, selection and keyboard events to the shared controls.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const server=spawn('python',['-Bu','Test/T_Inputs.py','WB'],{cwd:root,windowsHide:true});
let browser,page,log='',errors=[];
server.stdout.on('data',data=>{log+=data;console.log(data.toString().trim())});
server.stderr.on('data',data=>errors.push(data.toString()));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(fn) {
  for(let n=0;n<65;n++){if(errors.length)throw Error(errors.join('\n'));if(await fn())return;await wait(110)}
  throw Error('Timed out '+String(fn)+' '+log.slice(-180));
}
async function click(x,y){await page.mouse.click(x,y);await wait(340)}
async function field(x,y){
  for(const input of await page.locator('input,textarea').all()){
    const b=await input.boundingBox();
    if(b&&b.x<=x&&b.y<=y&&x<b.x+b.width&&y<b.y+b.height)return input;
  }
  throw Error('No field at '+x+','+y);
}
async function focused(input){return input.evaluate(el=>el===document.activeElement)}
async function run(){
  await until(()=>log.includes('http://'));
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  page=await browser.newPage({viewport:{width:1050,height:790}});
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(log.match(/http:\/\/127\.0\.0\.1:\d+\//)[0]);
  await until(()=>log.includes('READY'));
  await wait(700);
  await page.screenshot({path:'Temp/Inputs.png'});
  const entry=await field(390,142);
  await click(369,141);
  await wait(500);
  await page.screenshot({path:'Temp/KeysOpen.png'});
  assert.ok(!await focused(entry),'keyboard should take focus');
  await click(350,245);
  await until(()=>log.includes('CHANGE Entry'));
  await click(848,393);
  await until(()=>focused(entry));
  const original='before'+'\nsecond line'.repeat(350)+'after';
  for (const [x,y] of [[400,208],[260,370]]) {
    const target=await field(x,y);
    await target.fill(original);
    await wait(400);
    await page.keyboard.press('Control+End');
    for(let i=0;i<5;i++)await page.keyboard.press('Shift+ArrowLeft');
    await wait(400);
    await click(48,558);
    await wait(350);
    assert.ok(!await focused(target),'focus moved to keyboard');
    const value=await target.inputValue();
    assert.ok(value===original.slice(0,-5)+'q',value.slice(-30)+' len '+value.length);
    await click(674,701);
    await until(()=>focused(target));
    await page.keyboard.press('Control+z');
    await wait(600);
    assert.ok((await target.inputValue())===original,'undo range');
  }
  await click(164,90);
  await until(()=>log.includes('CHANGE Number 0.25'));
  const num=await field(62,90);
  await num.focus();
  await click(983,557);
  await click(746,651);
  await click(840,651);
  await click(837,558);
  await click(832,696);
  await until(()=>log.includes('CHANGE Number 0.5'));
  const mask=await field(410,90);
  await mask.fill('1234567890');
  await until(async()=>await mask.inputValue()==='123-456-7890');
  const combo=await field(226,90);
  await combo.fill('ap');
  await wait(400);
  await click(232,161);
  await until(async()=>await combo.inputValue()==='Apricot');
  const tags=await field(105,215);
  await tags.fill('Green');
  await page.keyboard.press('Enter');
  await until(()=>log.includes("'Green'"));
  await click(626,90);
  await wait(450);
  await page.screenshot({path:'Temp/FontPicker.png'});
  await click(675,267);
  await click(857,414);
  await until(()=>log.includes('CHANGE Font_Picker'));
  await click(636,230);
  await until(()=>log.includes('CHANGE Property_Grid False'));
  await click(42,32);
  await until(()=>log.includes('CHANGE Toolbar'));
  await click(622,34);
  await until(()=>log.includes('CHANGE Breadcrumb'));
  await page.setViewportSize({width:760,height:520});
  await wait(400);
  const code=await field(250,388);
  await click(220,425);
  await wait(400);
  await page.screenshot({path:'Temp/CodeKeyboard.png'});
  assert.ok(!await focused(code),'popup moved focus');
  const before=await code.inputValue();
  await click(52,134);
  await until(async()=>(await code.inputValue()).length===before.length+1);
  await page.keyboard.press('Escape');
  await until(()=>focused(code));
  assert.deepEqual(errors,[]);
}
run().catch(async error=>{
  console.error(error);
  if(page)await page.screenshot({path:'Temp/InputsError.png'});
  process.exitCode=1;
}).finally(async()=>{server.kill();if(browser)await browser.close()});
