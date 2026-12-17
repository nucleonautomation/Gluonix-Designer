// Check the static manual directly from disk and through Designer's Help action.
const {chromium} = require("playwright");
const {spawn} = require("node:child_process");
const Path = require("node:path"), Fs = require("node:fs");
const Assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const Root = Path.resolve(__dirname, ".."), Temp = Path.join(Root,"Temp");
Fs.mkdirSync(Temp,{recursive:true});
const Errors=[];
let Browser, Server;
async function _Check(){
    Browser=await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
    const Page=await Browser.newPage({viewport:{width:1440,height:940}});
    Page.on("pageerror",Error=>Errors.push(Error.message));
    Page.setDefaultTimeout(6500);
    const Home=pathToFileURL(Path.join(Root,"Help/index.html")).href;
    await Page.goto(Home);
    await Page.screenshot({path:Path.join(Temp,"Help_Home.png")});
    await Page.locator("article img").first().click();
    Assert.ok(await Page.locator("dialog").isVisible());
    await Page.keyboard.press("Escape");
    await Page.keyboard.press("/");
    await Page.keyboard.type("Button.Get");
    await Page.keyboard.press("Enter");
    await Page.waitForSelector("#methods-Get:target");
    Assert.match(await Page.locator("#methods-Get").textContent(),/two-item/);
    await Page.locator("#member").fill("Border_Radius");
    Assert.equal(await Page.locator(".member:visible").count(),1);
    await Page.locator("#query").fill("GUI.Serve");
    await Page.keyboard.press("Enter");
    await Page.waitForSelector("#methods-Serve:target");
    await Page.locator('[data-mode="TK"]').click();
    Assert.ok(await Page.locator("#methods-Serve").isHidden());
    await Page.locator('[data-mode="WB"]').click();
    await Page.screenshot({path:Path.join(Temp,"Help_Reference.png")});
    const Files=await Page.evaluate(()=>Object.values(Manual_Index.Topics).map(Topic=>Topic[1]));
    Assert.ok(Files.length>=88);
    for (const [Kind,Method] of [['Tabs','Reorder'],['Command_Palette','Set_Commands'],['Dock','Dock_To'],['Splitter','Pane'],['Accordion','Expanded'],['Color_Picker','Open'],['Date_Picker','Get'],['Time_Picker','Set'],['Date_Time_Picker','Close'],['Keyboard','Attach'],['Number_Pad','Press'],['Number','Step'],['Property_Grid','Edit'],['Combo_Box','Search'],['Code','Open_Keyboard'],['Entry','Open_Keyboard'],['Text','Open_Keyboard'],['Tree','RemoveAll'],['Tree','Remove_All']]){
        await Page.locator("#query").fill(Kind+'.'+Method);
        await Page.keyboard.press("Enter");
        await Page.waitForSelector("#methods-"+Method+":target");
        Assert.equal(await Page.locator("h1").innerText(),"UI."+Kind);
    }
    for(const File of Files){
        await Page.goto(new URL(File,Home).href);
        const Status=await Page.evaluate(()=>[
            document.documentElement.scrollWidth<=innerWidth+1,document.querySelectorAll("h1").length,
            [...document.querySelectorAll("article img")].every(Image=>Image.naturalWidth>0),
            !!document.querySelector("#topics [aria-current]")]);
        Assert.deepEqual(Status,[true,1,true,true],File);
    }
    await Page.setViewportSize({width:390,height:820});
    await Page.locator("#browse").click();
    await Page.locator("#filter").fill("Button");
    await Page.locator("#topics a:visible").first().click();
    await Page.waitForSelector('h1:text("UI.Button")');
    await Page.locator("#theme").click();
    await Page.screenshot({path:Path.join(Temp,"Help_Mobile.png")});
    Assert.ok(await Page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    console.log("PASS offline articles, filters, search, images, desktop and mobile",Files.length);
    Server=spawn(process.env.PYTHON||"python",["-Bu","Designer.py","--base","WB","--no-browser","--projects","Temp/Help_App"],
        {cwd:Root,windowsHide:true,env:{...process.env,TEMP:Temp,TMP:Temp}});
    Server.stderr.on("data",Chunk=>Errors.push(Chunk.toString()));
    const Address=await new Promise((Resolve,Reject)=>{
        const Timer=setTimeout(()=>Reject(Error("No app URL")),18000);
        Server.stdout.once("data",Chunk=>{clearTimeout(Timer);Resolve(Chunk.toString().match(/http:\/\/\S+/)[0]);});
    });
    await Page.setViewportSize({width:1320,height:880});
    await Page.goto(Address);
    await Page.locator("input").nth(4).waitFor();
    const Opened=Page.waitForEvent("popup");
    await Page.mouse.click(554,23);
    const Help=await Opened;
    Help.on("pageerror",Error=>Errors.push(Error.message));
    await Help.waitForSelector('h1:text("Gluonix Designer")');
    await Help.locator("article img").first().evaluate(Image=>Image.decode());
    await Help.locator("#query").fill("App.Show");
    await Help.waitForSelector("#results a");
    await Help.locator(".action").click();
    await Help.waitForSelector('h1:text("Tour the workspace")');
    await Help.locator("article img").first().evaluate(Image=>Image.decode());
    Assert.deepEqual(Errors,[]);
    console.log("PASS WB Help route, scripts, image assets and page navigation");
}
_Check().catch(Error=>{console.error(Error, Errors);process.exitCode=1;}).finally(async()=>{
    if(Server) Server.kill();
    if(Browser) await Browser.close();
});
