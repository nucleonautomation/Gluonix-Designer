// Real input and browser transfers against unmodified template sources.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {spawn,execFileSync}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const temp=fs.mkdtempSync(path.join(root,'Temp','media-'));
const video=path.join(temp,'Sample.mp4');
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
execFileSync('python',['-B','-c',[
'import sys, cv2, numpy',
'Writer = cv2.VideoWriter(sys.argv[1], cv2.VideoWriter_fourcc(*"mp4v"), 10, (320,180))',
'assert Writer.isOpened()',
'for Index in range(40):',
'    Writer.write(numpy.full((180,320,3),(40,130+Index,210),numpy.uint8))',
'Writer.release()'].join('\n'),video],{windowsHide:true});
async function check(browser,name,width,height){
  let output='',errors=[];
  const server=spawn('python',['-Bu','Main.py','--base','WB','--no-browser'],{cwd:path.join(root,'Program',name),windowsHide:true});
  server.stdout.on('data',data=>output+=data);
  server.stderr.on('data',data=>errors.push(data.toString()));
  const page=await browser.newPage({viewport:{width,height},acceptDownloads:true});
  page.on('pageerror',error=>errors.push(error.message));
  page.setDefaultTimeout(6000);
  const click=async(x,y)=>{await page.mouse.click(x,y);await wait(440)};
  const capture=async suffix=>page.screenshot({path:path.join(root,'Temp',name+suffix+'.png')});
  const open=async(x,y,file)=>{
    const picker=page.waitForEvent('filechooser');
    await click(x,y);
    await (await picker).setFiles(file);
    await wait(1100);
  };
  try {
    for(let n=0;n<100&&!output.includes('Listening at');n++)await wait(100);
    await page.goto(output.match(/http:\/\/127\.0\.0\.1:\d+\//)[0]);
    for(let n=0;n<100&&!output.includes('Application ready');n++)await wait(100);
    assert.ok(output.includes('Application ready'),errors.join('\n'));
    await wait(600);
    await capture('');
    if(name==='Touch_Desk'){
      const entry=page.locator('input').first();
      await click(80,115);
      await click(50,476);
      assert.equal(await entry.inputValue(),'q');
      await click(202,222);
      await click(50,476);
      await click(612,609);
      assert.equal(await page.locator('textarea').first().inputValue(),'q');
      await click(715,120);
      for(const digit of [1,2,3,4,5,6,7,8,9,0]){
        const index=[7,8,9,null,4,5,6,null,1,2,3,null,0].indexOf(digit);
        await click(690+(index%4)*68,428+Math.floor(index/4)*45);
      }
      await click(780,611);
      assert.equal(await page.locator('input').filter({visible:true}).evaluateAll(items=>items.find(item=>item.value.startsWith('('))?.value),'(123) 456-7890');
      await click(380,34);
      await capture('Ready');
    }else if(name==='Event_Card'){
      await page.locator('input').first().fill('Friday club');
      await click(200,330);
      await capture('Color');
      await page.keyboard.press('Escape');
      await click(140,246);
      await capture('Calendar');
    }else if(name==='Photo_Studio'){
      await open(520,44,path.join(root,'Temp','Event_Card.png'));
      await click(610,149);
      await click(610,261);
      await capture('Edit');
      const download=page.waitForEvent('download');
      await click(664,44);
      const png=fs.readFileSync(await (await download).path());
      assert.equal(png.readUInt32BE(16),416);
      assert.equal(png.readUInt32BE(20),720);
    }else{
      await click(72,457);
      await wait(600);
      await click(72,457);
      await capture('Paused');
      await open(610,39,video);
      await click(360,412);
      await click(72,457);
      await wait(510);
      await capture('Clip');
      const png=await page.screenshot({clip:{x:354,y:227,width:2,height:2}});
      execFileSync('python',['-B','-c','import sys,io; from PIL import Image; R,G,B=Image.open(io.BytesIO(sys.stdin.buffer.read())).convert("RGB").getpixel((0,0)); assert R>180 and G>100 and B<70,(R,G,B)'],{input:png,windowsHide:true});
    }
    assert.deepEqual(errors,[]);
    console.log('PASS',name);
  }catch(e){console.error(output,errors);await capture('Error');throw e}
  finally{await page.close();server.kill()}
}
(async()=>{
  const browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  try{await check(browser,'Touch_Desk',950,706);await check(browser,'Event_Card',720,416);await check(browser,'Photo_Studio',760,500);await check(browser,'Video_Player',720,502)}
  finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
