// Send real pointer, text, selection and keyboard events to the shared controls.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const server=spawn('python',['-Bu','Test/T_Focus.py','WB'],{cwd:root,windowsHide:true});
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
  const fields=[await field(140,45),await field(140,140),await field(140,290)];
  async function check(index) {
    const input=fields[index];
    assert.ok(await focused(input),'wrong target for field '+index);
    const before=await input.inputValue();
    await page.keyboard.type('x');
    await wait(175);
    assert.notEqual(await input.inputValue(),before);
  }
  await click(450,42);
  assert.deepEqual(await fields[0].evaluate(el=>[el.selectionStart,el.selectionEnd]),[0,3]);
  for(let i=0;i<3;i++){
    await click(450,101+60*i);
    await check((i+1)%3);
  }
  for (const [y,i] of [[123,1],[298,2],[48,0]]){
    await click(25,y);
    await check(i);
  }
  for(let i=0;i<3;i++){
    await fields[i].click();
    await wait(150);
    await check(i);
  }
  assert.deepEqual(errors,[]);
  console.log('PASS WB focus, selection, editor padding and typing');
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  server.kill();
  if(browser)await browser.close();
});
