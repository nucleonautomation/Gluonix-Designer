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
  const inputs=p.locator('input:not([placeholder="Search project"])');
  const values=()=>inputs.evaluateAll(a=>a.map(x=>x.value));
  async function expectValue(i,v){
    try{await until(async()=> (await values())[i]===v,'field '+i+' = '+v,9000)}
    catch(e){console.log(await values());throw e}
  }
  try {
    await p.goto(url);
    await expectValue(1,'Add');
    const search=p.locator('input').last();
    async function command(value){
      await click(36,26);
      await search.fill(value);
      await delay(420);
      await search.press('Enter');
      await delay(720);
    }
    await click(960,115);
    const code=p.locator('textarea').first();
    await click(697,114);
    const field=p.getByPlaceholder('Helpers.py');
    await field.fill('Customers.py');await field.press('Enter');
    await field.waitFor({state:'detached'});
    const helper='class Person:\n    def Save(self, Value):\n        pass\nclass Customer(Person):\n    def __init__(self):\n        self.Balance = 1\nCustomer_Name = "A"\n';
    await code.fill(helper);await delay(350);await click(255,114);
    const source='# Customer Customer\n# Customer\n';
    async function check(page,editor){
      page.setDefaultTimeout(5500);
      console.log('Start completion check',page===p?'primary':'detached');
      const hints=()=>editor.evaluate(el=>!!el.parentElement.data.completion);
      await editor.fill('');await editor.pressSequentially('Cu',{delay:100});await delay(400);
      assert.equal(await hints(),false);
      await editor.press('s');await until(hints,'three-character suggestions',3500);
      await editor.press('ArrowDown');await delay(200);
      await page.screenshot({path:path.join(dir,'names'+(page===p?'primary':'extra')+'.png')});
      await editor.press('Tab');await delay(350);
      assert.equal(await editor.inputValue(),'Customer_Name');
      await editor.fill('Active = Customer()\nActive');await editor.press('End');await editor.press('.');
      await until(hints,'class members',3500);
      await editor.press('s');await delay(280);await editor.press('Tab');await delay(350);
      assert.equal(await editor.inputValue(),'Active = Customer()\nActive.Save');
      await editor.fill(source);await delay(450);
      console.log('PASS completion and inheritance');
      await editor.press('Control+Shift+h');
      const find=page.getByPlaceholder('Search Python files',{exact:true});
      const replace=page.getByPlaceholder('Replace with',{exact:true});
      await delay(550);
      await page.screenshot({path:path.join(dir,'search'+(page===p?'primary':'extra')+'.png')});
      await find.fill('Cu');await delay(420);
      const count=()=>editor.evaluate(el=>el.parentElement.querySelectorAll('[data-code-mark=found]').length);
      assert.equal(await count(),0);
      await find.fill('Customer');await replace.fill('Client');await delay(550);
      assert.equal(await count(),3);
      await find.press('Enter');await delay(360);
      assert.equal(await editor.evaluate(el=>el.value.slice(el.selectionStart,el.selectionEnd)),'Customer');
      const box=await find.boundingBox(),other=await replace.boundingBox();
      const apply=async()=>{await page.mouse.click(other.x+other.width+38,box.y+42);await delay(520)};
      await apply();assert.equal(await editor.inputValue(),source);
      await page.screenshot({path:path.join(dir,'review'+(page===p?'primary':'extra')+'.png')});
      await apply();assert.equal(await editor.inputValue(),source.replaceAll('Customer','Client'));
      await editor.press('Control+z');await delay(450);
      assert.equal(await editor.inputValue(),source);
      console.log('PASS replace and undo');
      await editor.press('Escape');await find.waitFor({state:'detached'});
    }
    await code.fill('Word Word Word');await code.press('Home');await code.press('Control+Shift+l');await delay(400);
    await code.press('z');await delay(340);
    assert.equal(await code.inputValue(),'z z z');
    await code.press('Escape');await delay(200);
    await check(p,code);
    const popup=p.waitForEvent('popup',{timeout:9000});
    await command('Detach code');
    const detached=await popup;
    detached.on('pageerror',e=>errors.push(e.message));
    const editor=detached.locator('textarea').first();
    await check(detached,editor);
    await detached.close();
    assert.equal(await code.inputValue(),source);
    await until(async()=>await p.locator("textarea").count()===2,"dock");
    await command("Close extra views");
    await click(409,114);
    assert.equal(await code.inputValue(),helper);
    const longText='# Token\n'+'# row\n'.repeat(120)+'# Token\n';
    await code.fill(longText);await delay(420);
    await code.press('Control+f');await p.getByPlaceholder('Find text',{exact:true}).fill('Token');await delay(480);
    const marker=await code.evaluate(el=>{
      const rail=el.parentElement.rail,rect=rail.getBoundingClientRect();
      const pixels=rail.getContext('2d').getImageData(2,0,1,rail.height).data;
      for(let y=rail.height-1;y>rail.height/2;y--){
        const color=pixels.slice(4*y,4*y+3).join(',');
        if(['223,176,34','255,121,41'].includes(color))return [rect.x+2,rect.top+y];
      }
      throw Error('No colored search marker near end of file');
    });
    await p.mouse.click(...marker);await delay(300);
    assert.equal(await code.evaluate(el=>el.selectionStart),longText.lastIndexOf('Token'));
    console.log('PASS WB clickable scrollbar');
    assert.deepEqual(errors,[]);
    console.log('PASS WB threshold, choices, inherited members, linked highlights, replace preview, apply and undo');
  } finally {
    await p.screenshot({path:path.join(dir,'last.png')}).catch(()=>{});
    console.log('Test directory',dir);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
  if(server)server.kill();
  if(browser)await browser.close();
});
