// Click the actual rendered fields and popup buttons on all four viewport edges.
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const path = require('node:path');
const root=path.resolve(__dirname,'..');
const server=spawn('python',['-Bu','Test/T_Pickers.py','WB'],{cwd:root,windowsHide:true});
let browser, page, log='', errors=[];
server.stdout.on('data',data=>{log+=data;console.log(data.toString().trim())});
server.stderr.on('data',data=>errors.push(data.toString()));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(ok) {
  for(let n=0;n<70;n++){if(errors.length)throw Error(errors.join('\n'));if(ok())return;await wait(100)}
  throw Error('Picker timed out '+log.slice(-250));
}
async function click(x,y){await page.mouse.click(x,y);await wait(360)}
async function run(){
  await until(()=>log.includes('http://'));
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  page=await browser.newPage({viewport:{width:800,height:540}});
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(log.match(/http:\/\/127\.0\.0\.1:\d+\//)[0]);
  await until(()=>log.includes('READY'));
  await wait(500);
  await click(100,40);
  await until(()=>log.includes('BOX (24, 65, 320, 340)'));
  await page.screenshot({path:'Temp/ColorPicker.png'});
  await click(24+30,65+185);
  await click(24+258,65+314);
  await until(()=>log.includes('CHANGE #EF4444'));
  await click(650,40);
  await until(()=>log.includes('BOX (475, 65, 320, 340)'));
  await page.screenshot({path:'Temp/DatePicker.png'});
  await click(475+160,65+202);
  await click(475+258,65+314);
  await until(()=>log.includes('CHANGE 2024-02-29'));
  await click(80,495);
  await until(()=>log.includes('BOX (24, 133, 320, 340)'));
  await page.screenshot({path:'Temp/TimePicker.png'});
  await click(24+164,133+66);
  await click(24+258,133+314);
  await until(()=>log.includes('CHANGE 00:00'));
  await click(655,495);
  await until(()=>log.includes('BOX (475, 133, 320, 340)'));
  await click(475+258,133+314);
  await click(475+260,133+132);
  await click(475+258,133+314);
  await until(()=>log.includes('CHANGE 2024-02-28 21:05'));
  await click(80,495);
  await page.keyboard.press('Escape');
  await until(()=>log.trim().endsWith('BOX None'));
  await click(80,495);
  await click(710,300);
  await until(()=>log.trim().endsWith('BOX None'));
  await click(100,40);
  await page.setViewportSize({width:292,height:265});
  await wait(1200);
  await page.screenshot({path:'Temp/SmallPicker.png'});
  const box=Array.from(log.matchAll(/BOX \((\d+), (\d+), (\d+), (\d+)\)/g)).at(-1).slice(1).map(Number);
  assert.ok(box[0]+box[2]<=292&&box[1]+box[3]<=265,JSON.stringify(box));
  await page.keyboard.press('Escape');
  await until(()=>log.trim().endsWith('BOX None'));
  assert.equal(log.match(/CHANGE/g).length,4);
  assert.deepEqual(errors,[]);
}
run().catch(async error=>{
  console.error(error);
  if(page)await page.screenshot({path:'Temp/PickerError.png'});
  process.exitCode=1;
}).finally(async()=>{server.kill();if(browser)await browser.close()});
