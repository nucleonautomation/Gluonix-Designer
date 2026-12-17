"use strict";
const By_Id = Id => document.getElementById(Id);
const All = Selector => Array.from(document.querySelectorAll(Selector));
const Prefix = document.documentElement.dataset.root;
const Query = By_Id("query"), Results = By_Id("results"), Preview = By_Id("preview");
const Normalize = Text => Text.toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
let Selected = 0, Mode = "TK";
const {Topics, Members} = Manual_Index;
const Records = Object.entries(Topics).map(([Key, [Title, File, Section, Summary, Text]]) =>
    [Title, File, Section, Summary, Normalize(Text+" "+Section)]);
for (const [Title, Key, Anchor, Summary, Modes] of Members) {
    const Target = Topics[Key][1] + (Modes==="WB"?"?base=WB":"") + "#" + Anchor;
    Records.push([Title, Target, Modes==="TKWB"?"TK · WB":Modes, Summary, Normalize(Summary)]);
}
function _Select(Index) {
    const Links = Results.querySelectorAll("a");
    if (!Links.length) return;
    Selected = (Index+Links.length)%Links.length;
    Links.forEach((Link,I)=>Link.classList.toggle("active",I===Selected));
    Links[Selected].scrollIntoView({block:"nearest"});
}
function _Search() {
    const Text=Normalize(Query.value);
    Results.hidden=!Text;
    Results.replaceChildren();
    if(!Text) return;
    const Words=Text.split(" ");
    const Matches=[];
    for(const Entry of Records){
        const Title=Normalize(Entry[0]);
        const Combined=Title+" "+Entry[4];
        if(!Words.every(Word=>Combined.includes(Word))) continue;
        const Score=Title===Text?0:Title.startsWith(Text)?1:Title.includes(Text)?2:Combined.includes(Text)?3:4;
        Matches.push([Score,Entry]);
    }
    Matches.sort((A,B)=>A[0]-B[0]);
    for(const [, [Title, File, Section, Summary]] of Matches.slice(0,24)){
        const Link=document.createElement("a"), Detail=document.createElement("small");
        Link.href=Prefix+File;
        Link.textContent=Title;
        Detail.textContent=Section+"  ·  "+Summary.slice(0,108);
        Link.append(Detail);
        Link.onclick=()=>{Results.hidden=true;Query.blur();};
        Results.append(Link);
    }
    if(!Matches.length) Results.textContent="No matching topics. Try a class or method name.";
    _Select(0);
}
function _Browse(Open){
    document.body.classList.toggle("open",Open);
    By_Id("shade").hidden=!Open;
    By_Id("browse").setAttribute("aria-expanded",String(Open));
}
function _Filter(){
    const Input=By_Id("member");
    if(!Input) return;
    const Text=Normalize(Input.value);
    for(const Button of All("[data-mode]")) Button.setAttribute("aria-pressed",String(Button.dataset.mode===Mode));
    for(const Line of All(".member div[data-for]")) Line.hidden=!Line.dataset.for.includes(Mode);
    let Count=0;
    for(const Member of All(".member")){
        Member.hidden=!Member.dataset.for.includes(Mode)||!Normalize(Member.textContent).includes(Text);
        if(!Member.hidden) Count++;
    }
    By_Id("count").textContent=Count?Count+" matching methods and options":"No matches on this backend";
}
function _Target(){
    const Target=By_Id(location.hash.slice(1));
    if(!Target?.matches(".member")) return;
    if(!Target.dataset.for.includes(Mode)) Mode=Target.dataset.for;
    By_Id("member").value="";
    _Filter();
    Target.scrollIntoView({block:"start"});
}
if (matchMedia("(max-width:620px)").matches) Query.placeholder="Search";
Query.oninput=_Search;
Query.onfocus=_Search;
Query.onkeydown=Event=>{
    if(Results.hidden) return;
    if(["ArrowDown","ArrowUp","Enter"].includes(Event.key)) Event.preventDefault();
    if(Event.key==="ArrowDown") _Select(Selected+1);
    if(Event.key==="ArrowUp") _Select(Selected-1);
    if(Event.key==="Enter") Results.querySelector("a.active")?.click();
};
document.addEventListener("click",Event=>{if(!Event.target.closest(".search")) Results.hidden=true;});
document.addEventListener("keydown",Event=>{
    if(Event.key==="Escape"){Results.hidden=true;_Browse(false);Query.blur();Preview.close();}
    if((Event.key==="/"&&!Event.target.matches("input"))||((Event.ctrlKey||Event.metaKey)&&Event.key==="k")){
        Event.preventDefault();Query.focus();Query.select();
    }
});
By_Id("browse").onclick=()=>_Browse(!document.body.classList.contains("open"));
By_Id("close").onclick=By_Id("shade").onclick=()=>_Browse(false);
By_Id("filter").oninput=Event=>{
    const Term=Normalize(Event.target.value);
    for(const Link of All("#topics a")) Link.hidden=!Normalize(Link.textContent).includes(Term);
    for(const Group of All("#topics h3")){
        let Item=Group.nextElementSibling;
        while(Item?.hidden&&Item.tagName==="A") Item=Item.nextElementSibling;
        Group.hidden=Item?.tagName!=="A";
    }
};
const Requested_Theme = new URLSearchParams(location.search).get("theme");
if(["dark","light"].includes(Requested_Theme)){
    document.documentElement.classList.toggle("dark",Requested_Theme==="dark");
    try{localStorage.setItem("GluonixTheme",Requested_Theme);}catch{}
}else{
    try{document.documentElement.classList.toggle("dark",localStorage.getItem("GluonixTheme")==="dark");}catch{}
}
By_Id("theme").onclick=()=>{
    const Dark=document.documentElement.classList.toggle("dark");
    try{localStorage.setItem("GluonixTheme",Dark?"dark":"light");}catch{}
};
for(const Image of All("article img")){
    Image.tabIndex=0;
    Image.onclick=()=>{const View=Preview.querySelector("img");View.src=Image.src;View.alt=Image.alt;Preview.showModal();};
    Image.onkeydown=Event=>{if(Event.key==="Enter") Image.click();};
}
Preview.onclick=()=>Preview.close();
for(const Block of All("pre")){
    const Button=document.createElement("button");
    Button.textContent="Copy";
    Button.onclick=async()=>{
        try{await navigator.clipboard.writeText(Block.querySelector("code").textContent);Button.textContent="Copied";}
        catch{
            const Range=document.createRange();Range.selectNodeContents(Block.querySelector("code"));
            const Selection=getSelection();Selection.removeAllRanges();Selection.addRange(Range);Button.textContent="Press Ctrl+C";
        }
        setTimeout(()=>Button.textContent="Copy",1800);
    };
    Block.prepend(Button);
}
if(By_Id("member")){
    Mode=new URLSearchParams(location.search).get("base")==="WB"?"WB":"TK";
    for(const Button of All("[data-mode]")) Button.onclick=()=>{
        Mode=Button.dataset.mode;
        _Filter();
    };
    By_Id("member").oninput=_Filter;
    _Filter();
}
const Current=document.querySelector("#topics [aria-current]");
if(Current) By_Id("tree").scrollTop=Math.max(0,Current.offsetTop-220);
window.addEventListener("hashchange",_Target);
_Target();
