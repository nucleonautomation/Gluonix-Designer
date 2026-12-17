// Exercise the WB tree with real pointer events and compare its empty rendering.
const {chromium} = require('playwright');
const {spawn} = require('node:child_process');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname,'..');
const server = spawn('python',['-Bu','Test/T_Tree.py','WB'],{cwd:root,windowsHide:true});
let browser,page,log='',errors=[];
server.stdout.on('data',data=>{log+=data; console.log(data.toString().trim())});
server.stderr.on('data',data=>errors.push(data.toString()));
const wait = ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(check) {
  for(let i=0;i<70;i++) {
    if(errors.length||log.includes('ERROR'))throw Error(errors.join(' ')+' '+log.slice(-300));
    if(check())return;
    await wait(90);
  }
  throw Error('Timeout '+check+' '+log.slice(-300));
}
async function tip(x,y,text){
  await page.mouse.move(x,y);
  await until(()=>log.trimEnd().endsWith("TIP '"+text+"'"));
  await wait(190);
}
async function run() {
  await until(()=>log.includes('http://'));
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  page=await browser.newPage({viewport:{width:520,height:300}});
  page.on('pageerror',error=>errors.push(error.message));
  await page.goto(log.match(/http:\/\/127\.0\.0\.1:\d+\//)[0]);
  await until(()=>log.includes("TIP '-'"));
  const capture = ()=>page.screenshot({clip:{x:16,y:16,width:488,height:204}});
  await wait(420);
  const blank=await capture();
  for(let pass=1;pass<=2;pass++){
    await page.mouse.click(243,258);
    await until(()=>log.match(/ROWS [\d ]+/g)?.length===pass);
    const [parent,child,other,long]=log.match(/ROWS [\d ]+/g).at(-1).split(' ').slice(1).map(Number);
    await wait(360);
    assert.ok(!blank.equals(await capture()));
    await tip(178,parent,'Browse project files');
    await tip(178,child,'Notes\\nToday');
    await page.screenshot({path:'Temp/TreeHint.png'});
    await tip(178,other,'-');
    await tip(475,long,'Wrapped');
    await page.screenshot({path:'Temp/TreeLong.png'});
    await tip(475,parent,'Browse project files');
    await page.screenshot({path:'Temp/TreeEdge.png'});
    await page.mouse.click(81,257);
    await until(()=>log.match(/EMPTY/g)?.length===pass);
    await wait(400);
    assert.ok(blank.equals(await capture()),'cleared tree should render exactly like an empty tree');
    await page.mouse.move(125,child);
    await wait(330);
    assert.ok(log.trimEnd().split('\n').filter(line=>line.startsWith('TIP')).at(-1).trim()==="TIP '-'");
  }
  await tip(400,255,'Label hint');
  await tip(6,5,'-');
  assert.deepEqual(errors,[]);
  assert.ok(!log.includes('ERROR'),log);
  console.log('PASS Tree WB');
}
run().catch(async error=>{
  console.error(error);
  if(page)await page.screenshot({path:'Temp/TreeError.png'});
  process.exitCode=1;
}).finally(async()=>{server.kill();if(browser)await browser.close()});
