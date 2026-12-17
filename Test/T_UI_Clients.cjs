const {chromium}=require('playwright'), {spawn}=require('node:child_process'), assert=require('node:assert/strict');
const path=require('node:path');
const host=spawn(process.env.PYTHON||'python',['-Bu',path.join(__dirname,'T_UI_Clients.py')],{windowsHide:true});
let log='', errors=[], browser;
host.stdout.on('data',data=>{log+=data;console.log(data.toString().trim())});
host.stderr.on('data',data=>errors.push(data.toString()));
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function run(){
 browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
 for(let i=0;i<50&&!log.includes('http');i++)await wait(100);
 const url=log.trim().split('\n')[0].trim();
 async function page(colorScheme){
    const p=await browser.newPage({colorScheme,viewport:{width:930,height:720}});
    p.on('pageerror',e=>errors.push(e.message));
    await p.goto(url);
    await p.locator("textarea").waitFor();
    return p
 }
 const a=await page("dark"),b=await page("light");
 const colors=p=>p.locator('input[type=text]').evaluateAll(els=>els.map(e=>getComputedStyle(e.parentElement).backgroundColor));
 await wait(500);
 const ca=await colors(a),cb=await colors(b);
 console.log(ca,cb);
 assert.equal(ca[0],cb[0]);assert.notEqual(ca[1],cb[1]);
 let code=a.locator('textarea');
 await code.fill("ab🌱c");
 await code.evaluate(e=>e.setSelectionRange(2,4));
 await code.press('(');
 await wait(350);
 assert.equal(await code.inputValue(),"ab(🌱)c");
 await a.emulateMedia({colorScheme:"light"});
 await wait(650);
 assert.deepEqual(await colors(a),cb);
 assert.equal(await code.inputValue(),"ab(🌱)c");
 assert.equal(await b.locator('textarea').inputValue(),"print('🌱')");
 await a.mouse.click(82,554);
 await wait(150);
 await a.keyboard.press('F5');
 await a.keyboard.press('F12');
 await a.keyboard.press('NumpadEnter');
 await a.mouse.wheel(0,-30);
 await wait(600);
 assert.match(log,/key 344/);assert.match(log,/key 351/);assert.match(log,/key 370/);assert.match(log,/wheel 30/);
 assert.deepEqual(errors,[]);
 console.log('PASS two browsers, Auto, authored + bound colors, Unicode pairing and terminal events');
}
run().catch(e=>{console.error(e,errors);process.exitCode=1}).finally(async()=>{if(browser)await browser.close();host.stdin.end('\n')})

