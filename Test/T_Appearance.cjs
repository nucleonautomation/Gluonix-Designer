// Run the exported app in two independent browser sessions with opposite preferences.
const {chromium}=require('playwright');
const {spawn,execFileSync}=require('node:child_process');
const {mkdtempSync}=require('node:fs');
const assert=require('node:assert/strict');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const work=mkdtempSync(path.join(root,'Temp','Appearance-'));
const cwd=execFileSync('python',['-Bu','Test/T_Appearance.py','WB',work],{cwd:root,windowsHide:true,encoding:'utf8'}).trim();
const server=spawn('python',['-Bu','Main.py','--base','WB','--no-browser'],{cwd,windowsHide:true});
let browser,log='',errors=[];
server.stdout.on('data',data=>{log+=data;console.log(data.toString().trim())});
server.stderr.on('data',data=>errors.push(data.toString()));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(check){
  for(let n=0;n<90;n++){
    if(errors.length||log.includes('Traceback'))throw Error(errors.join(' ')+' '+log.slice(-400));
    if(await check())return;
    await wait(100);
  }
  throw Error('Timeout '+check+' '+log.slice(-400));
}
async function open(scheme){
  const page=await browser.newPage({viewport:{width:560,height:406},colorScheme:scheme});
  page.on('pageerror',error=>errors.push(error.message));
  await page.goto(log.match(/http:\/\/127\.0\.0\.1:\d+\//)[0]);
  await page.locator('input').first().waitFor({state:'visible',timeout:6500});
  return page;
}
async function foreground(page){
  return page.locator('input').first().evaluate(el=>getComputedStyle(el.closest('.node')).color);
}
async function run(){
  await until(()=>log.includes('http://'));
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const first=await open('dark');
  await until(()=>log.includes('THEME Auto Dark'));
  const other=await open('light');
  await until(()=>log.includes('THEME Auto Light'));
  await wait(500);
  const dark=await foreground(first),light=await foreground(other);
  console.log('Foregrounds',dark,light);
  assert.notEqual(dark,light);
  const input=first.locator('input').first();
  await input.fill('Project alpha');
  await first.keyboard.press('Shift+ArrowLeft');
  await wait(350);
  await first.screenshot({path:'Temp/ProjectDark.png'});
  await first.emulateMedia({colorScheme:'light'});
  await until(()=>log.includes('THEME Auto Light Project alpha 1'));
  await until(async()=>await foreground(first)===light);
  assert.equal(await input.inputValue(),'Project alpha');
  assert.deepEqual(await input.evaluate(el=>[el.selectionStart,el.selectionEnd,el===document.activeElement]),[12,13,true]);
  await wait(280);
  await first.screenshot({path:'Temp/ProjectLight.png'});
  await first.mouse.click(265,362);
  await until(async()=>await foreground(first)===dark);
  await first.emulateMedia({colorScheme:'dark'});
  await wait(350);
  await first.emulateMedia({colorScheme:'light'});
  await wait(650);
  assert.equal(await foreground(first),dark);
  assert.equal(await foreground(other),light);
  await first.mouse.click(457,362);
  await until(async()=>await foreground(first)===light);
  await other.emulateMedia({colorScheme:'dark'});
  await until(async()=>await foreground(other)===dark);
  assert.equal(await foreground(first),light);
  assert.equal(await input.inputValue(),'Project alpha');
  assert.deepEqual(errors,[]);
  console.log('PASS standalone WB export, live updates, override, session isolation and retained selection');
}
run().catch(error=>{console.error(error);process.exitCode=1}).finally(async()=>{server.kill();if(browser)await browser.close()});
