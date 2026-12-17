const { chromium } = require('playwright');
const { spawn, execFileSync } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname,'..');
const python = process.env.PYTHON || 'python';
fs.mkdirSync(path.join(root,'Temp'),{recursive:true});
const folder = fs.mkdtempSync(path.join(root,'Temp','debug-'));
const project = path.join(folder,'Debug_Test','Main.py');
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
  execFileSync(python,['-B','-c','from Lib.L_Project import Create_Project,Save_Project; from pathlib import Path; import sys; Document=Create_Project(); Document["code"]=sys.argv[2]; Document["options"]["window"]={"backend":"TK"}; Save_Project(Document,Path(sys.argv[1]))',project,`def Double(Value):
    Product = Value * 2
    return Product

def On_Start(Root):
    Count = 3
    Total = Double(Count)
    Answer = Total + 1
    print("FINISHED", Answer)
    with open(${JSON.stringify(path.join(folder,'started'))},'a') as Stream:
        Stream.write('x')
`],{cwd:root,env,windowsHide:true});
  server=spawn(python,['-Bu','Designer.py','--base','WB','--no-browser','--projects',folder,project],{cwd:root,env,windowsHide:true});
  server.stdout.on('data',chunk=>log+=chunk);
  server.stderr.on('data',chunk=>errors.push(chunk.toString()));
  const url=await until(()=>log.match(/http:\/\/127\.0\.0\.1:\d+\/[\w-]+/)?.[0],'Designer');
  browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const page=await browser.newPage({viewport:{width:1360,height:850}});
  page.on('pageerror',error=>errors.push(error.message));
  const shot=async name=>page.screenshot({path:path.join(folder,name+'.png')});
  const code=page.locator("textarea").first();
  const active=async()=>code.evaluate(el=>el.value.slice(0,el.selectionStart).split("\n").length);
  const at=async(line,needle)=>{
    await until(async()=>await active()===line && await page.locator("span:visible").filter({hasText:needle}).count()>0,"stop at "+line+" "+needle);
    console.log("PASS browser stopped on",line,needle);
  };
  let launched=false;
  try{
    await page.goto(url);
    await page.getByPlaceholder("Search widgets").waitFor();
    await delay(750);
    const marker=path.join(folder,"started");
    let reloads=0;
    page.on("framenavigated",frame=>{if(frame===page.mainFrame())reloads++});
    await page.keyboard.press("F5");
    launched=true;
    await until(()=>fs.existsSync(marker)&&fs.readFileSync(marker,"utf8")==="x","F5 without a focused widget");
    await page.mouse.click(1280,26);
    launched=false;
    await delay(600);
    await page.mouse.click(625,26);
    await delay(350);
    await page.keyboard.press("F5");
    await delay(700);
    await page.keyboard.press("Escape");
    await delay(350);
    assert.equal(fs.readFileSync(marker,"utf8"),"x","F5 should stay inactive in Settings");
    assert.equal(reloads,0,"browser reloaded");
    console.log("PASS first F5 starts once, no browser refresh or launch through Settings");
    await page.mouse.click(956,115);
    await code.waitFor({timeout:6000});
    await page.mouse.click(248,115);
    await until(async()=>(await code.inputValue()).includes("def Double"),"open Main.py");
    await delay(300);
    await code.press("Control+Home");
    for(let i=1;i<7;i++)await code.press("ArrowDown");
    await delay(320);
    assert.equal(await active(),7);
    await code.press("F9");
    await page.locator('[data-breakpoint="7"]').waitFor({timeout:4500});
    await page.locator('[data-breakpoint="7"]').click();
    await page.locator('[data-breakpoint="7"]').waitFor({state:"detached",timeout:3500});
    await delay(500);
    await page.locator('[data-active-line="7"]').click();
    await page.locator('[data-breakpoint="7"]').waitFor({timeout:3500});
    await code.press("F5");
    launched=true;
    await at(7,"Count=3");
    await delay(250);
    await shot("Debug_Break");
    const clear=await code.evaluate(el=>{
      const note=el.parentNode.querySelector("[data-debug-line='7']");
      const box=el.getBoundingClientRect(),style=getComputedStyle(el);
      const measure=document.createElement("canvas").getContext("2d");
      measure.font=style.fontSize+" "+style.fontFamily;
      return note.getBoundingClientRect().left>box.left+measure.measureText(el.value.split("\n")[6]).width;
    });
    assert.ok(clear,"variable note overlaps source");
    await code.press("F11");
    await at(2,"Value=3");
    await code.press("F10");
    await at(3,"Product=6");
    await code.press("Shift+F11");
    await at(8,"Total=6");
    await code.press("F5");
    await until(async()=>await page.locator("span:visible").filter({hasText:"Total=6"}).count()===0,"Continue");
    await page.mouse.click(1280,26);
    launched=false;
    await delay(450);
    await code.fill("# Scrolling test\n".repeat(1700)+"Value = 1");
    await code.press("Control+End");
    await page.locator('[data-active-line="1701"]').waitFor({timeout:6500});
    await code.press("ArrowUp");
    await delay(450);
    const position=await code.evaluate(el=>{
      const box=el.getBoundingClientRect(),height=parseFloat(getComputedStyle(el).lineHeight);
      return {x:box.left-20,y:box.top+1700.5*height-el.scrollTop};
    });
    await page.mouse.click(position.x,position.y);
    await page.locator('[data-breakpoint="1701"]').waitFor({timeout:4000});
    console.log("PASS scrolled gutter toggled line 1701");
    assert.deepEqual(errors,[]);
    console.log("PASS browser keyboard F9, F5, F11, F10, Shift+F11, F5 and Stop");
  }finally{
    await shot("Last");
    if(launched)await page.mouse.click(1280,26).then(()=>delay(450));
  }
}
run().catch(error=>{console.error(error,errors);process.exitCode=1}).finally(async()=>{
  console.log('Captures',folder);
  if(browser)await browser.close();
  if(server)server.kill();
});
