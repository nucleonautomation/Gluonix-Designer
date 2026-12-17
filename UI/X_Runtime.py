"""Small retained browser client. All application callbacks live in Python."""

HTML = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><link rel=icon href="data:,"><title>Webapp</title>
<style>
*{box-sizing:border-box}body{margin:0;user-select:none;font:14px 'Segoe UI',sans-serif}
.node{position:absolute;overflow:hidden;outline:0;touch-action:none;isolation:isolate}
canvas,.content,pre{position:absolute;inset:0;width:100%;height:100%;border:none;padding:0;margin:0}
canvas,pre{pointer-events:none}
.raster:focus-within:not(.atEnd) canvas{display:none}
.raster.atEnd:focus-within input{color:transparent!important;caret-color:transparent!important}
.raster.atEnd:focus-within::after{content:"";position:absolute;pointer-events:none;width:1px;height:var(--ch);top:var(--cy);left:var(--cx);background:var(--cc);animation:blink 1.06s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
@media(prefers-reduced-motion:reduce){.raster.atEnd:focus-within::after{animation:none}}
.raster:not(:focus-within) pre{visibility:hidden}
.raster:not(:focus-within) .content{color:transparent!important}
textarea,input,pre{font:inherit;white-space:pre;resize:none;outline:none;background:transparent;scrollbar-width:none;user-select:text}
input::placeholder{color:var(--hint,#757575);opacity:1}
pre{overflow:hidden}pre.code::after{content:'\\200b'}textarea::selection,input::selection{background:var(--selbg,#0078d7);color:var(--selfg,white)}
#notice{position:fixed;bottom:15px;left:50%;transform:translateX(-50%);color:white;background:#18212d;border-radius:6px;padding:10px 16px;z-index:2147483647}#notice:empty{display:none}
table{border-collapse:collapse;table-layout:fixed;white-space:nowrap}td,th{border:1px solid #ddd;overflow:hidden;padding:3px 6px;text-overflow:ellipsis}th{position:sticky;top:0;background:#eee}
</style></head><body><div id=notice></div><script defer src="/_client.js"></script></body></html>"""
JS = r"""
"use strict";
const nodes=new Map(), blobs=new Map(), imgs=new Map(), notice=document.querySelector('#notice');
let socket,queue=[],pending=false,chain=Promise.resolve(),resume=null,capture=0,pointer=1,attempt=0,toast;
function notify(t,delay=3000){notice.textContent=t;clearTimeout(toast);if(delay)toast=setTimeout(()=>notice.textContent='',delay)}
// Ignore delayed server focus commands that predate the user's latest click.
let focusEpoch=0, suspendedInput=null;
// Browsers blur an input when its parent is hidden. Restore it on redisplay
// unless another widget has received focus or the user has clicked elsewhere.
document.addEventListener('focusin',()=>{suspendedInput=null},true);
document.addEventListener('pointerdown',()=>focusEpoch++,true);
document.addEventListener('keydown',e=>{if(e.key==='Tab')focusEpoch++},true);
// Only Designer opts in. The document has no widget to bubble through before the first click.
for(const type of ['keydown','keyup'])document.addEventListener(type,e=>{
 if(!['F5','F10','F11'].includes(e.key)||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey&&e.key!=='F11'||e.isComposing)return;
 const host=Array.from(nodes.values()).find(n=>n.data?.designer_debug_keys);
 if(!host)return;
 e.preventDefault();
 if(e.repeat){e.stopPropagation();return}
 if(e.target.closest('.node'))return;
 send({id:+host.dataset.id,k:type==='keydown'?'<KeyPress>':'<KeyRelease>',sym:e.key,char:'',state:e.shiftKey?1:0,x:0,y:0})
},true);
function send(e){
 e.epoch=focusEpoch;
 if(socket.readyState!==1)return;
 const prev=queue.at(-1);
 if(prev&&prev.k===e.k&&prev.id===e.id&&['resize','sel'].includes(e.k))queue.pop();
 queue.push(e);
 if(!pending){pending=true;queueMicrotask(()=>{pending=false;if(socket.readyState===1)socket.send(JSON.stringify(queue));queue=[]})}
}
const systemAppearance=window.matchMedia('(prefers-color-scheme: dark)');
function viewport(){return {width:innerWidth,height:innerHeight,sw:screen.width,sh:screen.height,dark:systemAppearance.matches}}
// Scope window recovery to this Gluonix route and tab. A cookie is still required by the host.
const tabKey='gluonix:resume:'+location.pathname;
try { resume=sessionStorage.getItem(tabKey) } catch { resume=null }
function connect(){
 const endpoint=new URL('/_socket',location.origin);
 endpoint.protocol=location.protocol==='https:'?'wss:':'ws:';
 const channel=new WebSocket(endpoint);
 let incoming=[];
 socket=channel;
 channel.binaryType='arraybuffer';
 channel.onopen=()=>{
   if(channel===socket)channel.send(JSON.stringify({resume,...viewport()}))
 };
 socket.onmessage=e=>{
   if(typeof e.data!=='string'){
     const h=new TextDecoder().decode(new Uint8Array(e.data,0,32));
     incoming.push([h,e.data.slice(32)]);return;
   }
   const [patches,ops]=JSON.parse(e.data);
   // Commit uploads and frees in wire order. The previous frame can still
   // be decoding when the server reuses an image after evicting its hash.
   const uploads=incoming;
   incoming=[];
   chain=chain.then(async()=>{
     for(const [h,data] of uploads)blobs.set(h,data);
     const promises=[];
     for(const [,d] of patches)if(d){
       for(const cmd of d.cmd)if(cmd[0]==='im')promises.push(image(cmd[3]));
     }
     await Promise.all(promises);
     const init=ops.find(o=>o[0]==='resume');
     if(init){
        if(resume!==init[1]){for(const el of nodes.values())el.remove();nodes.clear()}
        resume=init[1];attempt=0;notify('');
        try{if(init[2])sessionStorage.setItem(tabKey,resume);else sessionStorage.removeItem(tabKey)}catch{}
     }
     for(const [id,d] of patches){
       if(!d){const old=nodes.get(id);nodes.delete(id);old?.remove();old?.portal?.close();continue}
       if(!nodes.has(id))make(id,d)
     }
     for(const [id,d] of patches)if(d)apply(nodes.get(id),d);
     for(const op of ops)command(...op);
     if(suspendedInput){
       const {id,epoch}=suspendedInput,el=nodes.get(id)?.input;
       if(!el||epoch!==focusEpoch||el.disabled)suspendedInput=null;
       else if(el.getClientRects().length){
          suspendedInput=null;
          if(document.activeElement===document.body)el.focus({preventScroll:true})
       }
     }
   }).catch(err=>{console.error(err);notify(String(err),0)})
 };
 socket.onclose=e=>{
    if(e.code===1000||e.code===1008||attempt>6){notify(e.reason||'Session closed',0);document.body.inert=true;return}
    notify('Reconnecting…',0);setTimeout(connect,Math.min(4000,150*2**attempt++))
 }
}
function image(h){
 if(!imgs.has(h)){
   if(!blobs.has(h))throw Error('Missing image resource '+h);
   imgs.set(h,createImageBitmap(new Blob([blobs.get(h)],{type:'image/png'})).then(
     b=>{imgs.set(h,b);return b},error=>{imgs.delete(h);throw error}
   ))
 }
 return imgs.get(h)
}
function add(p,tag,cls=''){const e=document.createElement(tag);e.className=cls;p.append(e);return e}
function font(f){return f[2]+' '+f[1]+'px "'+f[0].replaceAll('"','')+'",sans-serif'}
function paint(c,d){
 const inset=d.border?2:0;
 c.width=Math.max(1,d.r[2]-inset);c.height=Math.max(1,d.r[3]-inset);
 const ctx=c.getContext('2d');
 for(const [type,a,b,t,f,color,angle,lh] of d.cmd){
  if(type==='im'){ctx.drawImage(imgs.get(t),a,b);continue}
  if(type==='text'){
    ctx.save();ctx.fillStyle=color;ctx.font=font(f);ctx.textBaseline='middle';ctx.translate(a,b);ctx.rotate(-angle*Math.PI/180);
    const lines=t.split('\n');for(let j=0;j<lines.length;j++){ctx.fillText(lines[j],0,(j+.5)*lh);if(f[3])ctx.fillRect(0,(j+1)*lh-1,ctx.measureText(lines[j]).width,1)}
    ctx.restore();continue
  }
  const pts=a.flat(3), [x,y,x2,y2]=pts;
  ctx.beginPath();ctx.lineWidth=b.width||1;ctx.lineCap=b.capstyle||'butt';ctx.setLineDash(b.dash||[]);
  if(type==='rect'){
    const off=b.outline&&b.width%2?.5:0;
    ctx.rect(x+off,y+off,x2-x,y2-y)
  }
  else if(type==='oval'||type==='arc')ctx.ellipse((x+x2)/2,(y+y2)/2,Math.abs(x2-x)/2,Math.abs(y2-y)/2,0,-(b.start||0)*Math.PI/180,b.extent?-(b.start+b.extent)*Math.PI/180:2*Math.PI,!!b.extent);
  else if(type==='line'&&pts.length===4&&ctx.lineWidth===1&&(x===x2||y===y2)&&!b.dash?.length){
    ctx.fillStyle=b.fill;ctx.fillRect(Math.round(Math.min(x,x2))+(b.directed&&x>x2?1:0),Math.round(Math.min(y,y2))+(b.directed&&y>y2?1:0),Math.max(1,Math.round(Math.abs(x-x2))),Math.max(1,Math.round(Math.abs(y-y2))));continue
  }
  else{let off=type==='line'&&ctx.lineWidth===1?.5:0;ctx.moveTo(x+off,y+off);for(let j=2;j<pts.length;j+=2)ctx.lineTo(pts[j]+off,pts[j+1]+off);if(type==='poly')ctx.closePath()}
  if(type!=='line'&&b.fill){ctx.fillStyle=b.fill;ctx.fill()}
  if(type==='line'||b.outline){ctx.strokeStyle=b.outline||b.fill;ctx.stroke()}
 }
}
function Code_Edit_Key(Editor,Event,Python,Width){
  if(Event.defaultPrevented||Event.isComposing||Event.ctrlKey||Event.altKey||Event.metaKey||Editor.readOnly||Editor.disabled)return;
  if(Event.key!=='Tab'&&Event.key!=='Enter')return;
  Event.preventDefault();
  const Value=Editor.value,A=Editor.selectionStart,B=Editor.selectionEnd,Direction=Editor.selectionDirection;
  const Line=Value.slice(0,A).lastIndexOf('\n')+1,Spaces=' '.repeat(Width);
  let First=A,Last=B,Insert=Spaces,Block=false;
  if(Event.key==='Enter'){
    const Prefix=Value.slice(Line,A);
    Insert='\n'+Prefix.match(/^[ \t]*/)[0];
    const Statement=Prefix.replace(/'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"/g,"''").split('#',1)[0];
    if(Python&&/[:(\[{]\s*$/.test(Statement))Insert+=Spaces;
  }else if(Event.shiftKey||A!==B){
    Block=true;First=Line;Last=Value.indexOf('\n',Math.max(A,B-1));
    if(Last<0)Last=Value.length;
    const Remove=new RegExp('^(?:\\t| {1,'+Width+'})');
    Insert=Value.slice(First,Last).split('\n').map(Row=>Event.shiftKey?Row.replace(Remove,''):Row?Spaces+Row:'').join('\n');
    if(Insert===Value.slice(First,Last))return;
    Editor.setSelectionRange(First,Last);
  }
  // A single native edit keeps browser undo and input listeners together.
  const Changed=document.execCommand(Insert?'insertText':'delete',false,Insert);
  if(!Changed&&Editor.value===Value){
    Editor.setRangeText(Insert,First,Last,'end');
    Editor.dispatchEvent(new Event('input',{bubbles:true}));
  }
  if(Block){
    const Caret=Math.max(First,A+Insert.length-(Last-First));
    if(A!==B)Editor.setSelectionRange(First,First+Insert.length,Direction);
    else Editor.setSelectionRange(Caret,Caret);
  }
}
function Code_Wrapped_Numbers(Gutter,Paint,Text){
  // Measure visual rows only on text or layout changes. A wrapped continuation has no number.
  const Style=getComputedStyle(Paint),Width=Paint.clientWidth;
  if(!Width)return;
  const Probe=Paint.cloneNode(false);
  Object.assign(Probe.style,{position:'absolute',visibility:'hidden',width:Width+'px',height:'auto',inset:'0 auto auto 0'});
  for(const Row of Text.split('\n')){
    const Line=document.createElement('div');Line.textContent=Row||'\u200b';Probe.append(Line);
  }
  Paint.parentNode.append(Probe);
  const Height=parseFloat(Style.lineHeight);
  const Numbers=Array.from(Probe.children,(Line,Index)=>(Index+1)+'\n'.repeat(Math.max(1,Math.round(Line.getBoundingClientRect().height/Height)))).join('');
  Probe.remove();
  if(Gutter.textContent!==Numbers)Gutter.textContent=Numbers;
}
function paintEdit(n){
 // Keep unchanged tokens visible while the server classifies the new text.
 if(n.data.gutter===undefined||n.pre.hidden)return false;
 const before=n.pre.textContent,after=n.input.value;
 if(before===after)return true;
 if(!before){n.pre.textContent=after;return true}
 let first=0,end=before.length,last=after.length;
 while(first<end&&first<last&&before[first]===after[first])first++;
 while(end>first&&last>first&&before[end-1]===after[last-1]){end--;last--}
 // Do not split a surrogate pair across text nodes when one emoji replaces another.
 if(first&&/[\uDC00-\uDFFF]/.test(before[first]))first--;
 if(/[\uDC00-\uDFFF]/.test(before[end])){end++;last++}
 const range=document.createRange(),walker=document.createTreeWalker(n.pre,NodeFilter.SHOW_TEXT);
 let node,offset=0,started=false;
 while((node=walker.nextNode())){
   const limit=offset+node.length;
   if(!started&&first<=limit){range.setStart(node,first-offset);started=true}
   if(end<=limit){
     range.setEnd(node,end-offset);range.deleteContents();
     if(first<last)range.insertNode(document.createTextNode(after.slice(first,last)));
     n.pre.scrollTop=n.input.scrollTop;n.pre.scrollLeft=n.input.scrollLeft;
     return true
   }
   offset=limit
 }
 return false
}
function make(id,d){
 const n=document.createElement('div');n.className='node';n.dataset.id=id;n.dataset.kind=d.kind;n.tabIndex=-1;nodes.set(id,n);
 if(d.kind==='scene')n.gl=add(n,'canvas');
 if(d.kind==='input'||d.kind==='spin'){
   n.gutter=add(n,'pre');n.pre=add(n,'pre');
   const el=n.input=add(n,d.multi?'textarea':'input','content');
   n.gutter.onpointerdown=e=>{
     if(!n.data.designer_keys||e.button!==0)return;
     e.preventDefault();e.stopPropagation();
     const gutter=n.gutter;
     let row=Math.floor((e.clientY-gutter.getBoundingClientRect().top+gutter.scrollTop)/n.lineHeight);
     // The gutter contains logical numbers, empty wrap rows and a moving window for large files.
     const labels=gutter.textContent.split('\n');
     if(row<0||row>=labels.length)return;
     while(row>0&&!labels[row]&&n.data.wrap)row--;
     const line=Number(labels[row]);
     if(!line||line>n.lineCount)return;
     let offset=0;
     for(let i=1;i<line;i++)offset=el.value.indexOf('\n',offset)+1;
     el.focus({preventScroll:true});el.setSelectionRange(offset,offset);el.onselect();
     send({id,k:'<KeyPress>',sym:'F9',char:'',state:0,x:0,y:0});
   };
   el.autocomplete='off';el.spellcheck=false;el.rev=0;
   if(!d.multi)el.type=d.password?'password':d.kind==='spin'?'number':'text';
   if(!d.multi&&d.kind==='input'){
     for(const event of ['selectionchange','select','focus','keyup','pointerup','scroll','compositionstart'])
       el.addEventListener(event,e=>{if(e.type==='compositionstart')n.classList.remove('raster');syncCaret(n)})
   }
   // The Designer owns undo. Avoid Chromium's per-line edit path for large inserts.
   el.onbeforeinput=e=>{
     if(!n.data.designer_keys||n.data.gutter===undefined||!e.cancelable||e.isComposing||
        !['insertText','insertFromPaste'].includes(e.inputType)||!e.data||e.data.length<16000)return;
     e.preventDefault();
     el.setRangeText(e.data.replace(/\r\n?/g,'\n'),el.selectionStart,el.selectionEnd,'end');
     const row=el.value.slice(0,el.selectionEnd).split('\n').length;
     el.scrollTop=Math.max(0,row*n.lineHeight-el.clientHeight+n.lineHeight);
     el.dispatchEvent(new Event('input',{bubbles:true}))
   };
   el.oninput=()=>{
     if(n.data.gutter!==undefined&&!n.measure){
       const start=performance.now();
       n.measure=requestAnimationFrame(()=>{n.measure=0;if(el.isConnected)send({k:'frame',id,ms:performance.now()-start})})
     }
     n.classList.remove('raster','atEnd');send({k:'edit',id,v:el.value,s:selection(el),rev:++el.rev});if(!paintEdit(n)){n.pre.hidden=true;el.style.color=n.data.fg}else syncScroll(n)};
   el.onselect=()=>{if(!n.matches(':focus-within')&&el.scrollTop!==n.data.line*n.lineHeight)n.classList.remove('raster');syncScroll(n);send({k:'sel',id,s:selection(el),line:Math.round(el.scrollTop/n.lineHeight),offset:el.scrollLeft})};
   el.onscroll=()=>{
     if(n.data.gutter===undefined)return el.onselect();
     if(!n.pendingScroll)n.pendingScroll=requestAnimationFrame(()=>{
       n.pendingScroll=0;if(el.isConnected)el.onselect()
     })
   };
   el.addEventListener('blur',()=>el.onselect());
   if(d.gutter!==undefined)n.pre.classList.add('code');
   {
     el.addEventListener('pointerup',()=>el.onselect());
     el.addEventListener('selectionchange',()=>{if(n.data.editing_aids)el.onselect()});
     el.addEventListener('keyup',e=>{if(/^(Arrow|Home|End|Page|Tab|Enter)/.test(e.key))el.onselect()});
   }
   el.onkeydown=e=>{
     if(n.data.property_field&&e.key==='Tab')e.preventDefault();
     if(d.multi&&n.data.designer_keys&&((n.data.multiple&&!e.ctrlKey&&!e.altKey&&(e.key.length===1||['Enter','Backspace'].includes(e.key)))||
        (e.ctrlKey&&(e.shiftKey&&e.key.toLowerCase()==='l'||e.altKey&&e.key.toLowerCase()==='n')))){
        e.preventDefault();return
     }
     if(n.data.completion && ['Tab','Enter','ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();return}
     if(n.data.designer_keys&&(e.key==='F3'||e.ctrlKey&&['f','h','g','s'].includes(e.key.toLowerCase()))){
        e.preventDefault();if(d.multi)el.onselect();return
     }
     if((n.data.touch_history||d.multi&&(n.data.designer_keys||n.data.editor_zoom)) && e.ctrlKey && ['z','y'].includes(e.key.toLowerCase())) {
        e.preventDefault();return
     }
     if(d.multi&&n.data.designer_keys&&(['F1','F2','F5','F8','F9','F10','F11','F12'].includes(e.key)||
        (e.ctrlKey&&['0','p','[','t','.',' '].includes(e.key.toLowerCase()))||(e.altKey&&['ArrowLeft','ArrowRight'].includes(e.key))||(e.ctrlKey&&e.shiftKey&&e.key.toLowerCase()==='o')||(e.ctrlKey&&e.altKey&&n.data.bound_keys?.includes(e.key.toUpperCase()))||(e.shiftKey&&e.altKey&&e.code==='KeyF'))){
       e.preventDefault();el.onselect();return
     }
     if(n.data.editing_aids&&Code_Aid_Key(el,e)){el.onselect();return}
     if(n.data.gutter!==undefined){
        Code_Edit_Key(el,e,n.data.python,n.data.indent||4);
        return
     }
     if(e.key==='Tab'&&d.multi&&!el.readOnly){
        e.preventDefault();el.setRangeText(n.data.tabs?'\t':' '.repeat(n.data.indent||4),el.selectionStart,el.selectionEnd,'end');el.oninput()
     }
   }
 }else if(['button','label','check','choice','progress','list'].includes(d.kind)){
   const el=n.control=add(n,({button:'button',label:'div',check:'label',choice:'select',progress:'progress',list:'div'})[d.kind],'content');
   if(d.kind==='button')el.onclick=()=>send({k:'click',id});
   if(d.kind==='choice')el.onchange=()=>send({k:'choice',id,v:el.selectedIndex});
   if(d.kind==='check'){n.check=add(el,'input');n.check.type='checkbox';n.caption=add(el,'span');n.check.onchange=()=>send({k:'check',id,v:n.check.checked})}
 }
 n.addEventListener('focusin',e=>{if(e.target.closest('.node')===n)send({k:'focus',id,on:true})});
 n.addEventListener('focusout',e=>{if(e.target.closest('.node')===n)send({k:'focus',id,on:false})});
 for(const type of ['pointerdown','pointerup','pointermove','pointercancel','pointerenter','pointerleave','wheel','keydown','keyup']){
  n.addEventListener(type,e=>{
    if(e.target.closest('.node')!==n||e.isComposing)return;
    if(e instanceof PointerEvent)pointer=e.pointerId;
    if(n.data.touch&&e.pointerType==='touch'&&!['pointerenter','pointerleave'].includes(type)){
      const touches=n.touches??=new Map();
      const end=type==='pointerup'||type==='pointercancel';
      if(type==='pointerdown'||touches.has(pointer))touches.set(pointer,[e.pageX,e.pageY]);
      if(touches.size===2){
        const [[x,y],[u,v]]=[...touches.values()];
        const center=[(x+u)/2,(y+v)/2],distance=Math.max(1,Math.hypot(u-x,v-y));
        const phase=end?'end':n.pinch?'move':'start';
        if(!n.pinch)n.pinch={distance,center};
        send({id,k:'zoom',phase,x:center[0],y:center[1],factor:distance/n.pinch.distance,delta:center.map((a,i)=>a-n.pinch.center[i])});
        n.pinch.center=center;
        if(end){touches.delete(pointer);n.pinch=null;n.endZoom=true}
        return
      }
      if(end)touches.delete(pointer);
      if(n.endZoom||touches.size>2){if(!touches.size)n.endZoom=false;return}
    }
    if(type==='pointercancel'){send({id,k:'<ButtonRelease-1>',x:e.pageX,y:e.pageY,state:0});return}
    const k=({pointerdown:(e.detail===2?'<Double-':'<Button-')+(e.button+1)+'>',pointerup:'<ButtonRelease-'+(e.button+1)+'>',pointerenter:'<Enter>',pointerleave:'<Leave>',pointermove:'<Motion>',wheel:'<MouseWheel>',keydown:'<KeyPress>',keyup:'<KeyRelease>'})[type];
    const state=(e.shiftKey?1:0)|(e.ctrlKey?4:0)|(e.altKey?8:0)|(e.metaKey?64:0)|(e.buttons&1?256:0)|(e.buttons&4?512:0)|(e.buttons&2?1024:0);
    const data={id,k,state,x:Math.round(e.pageX||0),y:Math.round(e.pageY||0)};
    if(type==='pointerdown'){
      const editor=nodes.get(n.data.editor_target)?.input;
      if(editor&&e.button===0&&!editor.readOnly&&!editor.disabled){
        e.preventDefault();editor.focus({preventScroll:true})
      }else if(!n.control&&!n.input&&e.isTrusted)n.focus({preventScroll:true});
      if(e.detail!==2&&n.press&&performance.now()-n.press.time<450&&e.button===n.press.button&&Math.abs(e.pageX-n.press.x)+Math.abs(e.pageY-n.press.y)<5){data.k='<Double-'+(e.button+1)+'>';n.press=null}
      else n.press={time:performance.now(),x:e.pageX,y:e.pageY,button:e.button}
    }
    if(type==='wheel'){
      const mode=e.deltaMode;
      const fontWheel=n.data.font_wheel&&e.ctrlKey&&!e.shiftKey&&e.deltaY;
      data.delta=(fontWheel||n.data.precise_wheel)?-e.deltaY*(mode===1?40:mode===2?120:1):-Math.sign(e.deltaY||e.deltaX)*120;
      if(fontWheel||!n.input||n.data.property_field||e.ctrlKey&&(n.data.designer_keys||n.data.canvas_zoom||n.data.editor_zoom))e.preventDefault()
    }
    if(type.startsWith('key')){
      data.sym=({Enter:e.code==='NumpadEnter'?'KP_Enter':'Return',Backspace:'BackSpace',Control:'Control_L',' ':'space'})[e.key]||e.key.replace('Arrow','');
      data.char=Array.from(e.key).length===1?e.key:'';
      if(n.data.terminal_input&&/^F(?:[1-9]|1[0-2])$/.test(e.key)&&!e.altKey&&!e.metaKey&&!e.ctrlKey)e.preventDefault();
      if(!n.input&&!n.control&&!n.data.canvas_zoom&&e.key==='v'&&e.ctrlKey&&type==='keydown')return;
      if(!n.input&&!n.control&&(e.key.startsWith('Arrow')||[' ','Tab','Backspace'].includes(e.key)||e.ctrlKey))e.preventDefault()
    }
    send(data)
  },{passive:false})
 }
}
function selection(el){
 const v=el.value,a=el.selectionStart||0,b=el.selectionEnd||0;
 return /[\uD800-\uDBFF]/.test(v)?[Array.from(v.slice(0,a)).length,Array.from(v.slice(0,b)).length]:[a,b]
}
function offsets(v,a,b){
 if(!/[\uD800-\uDBFF]/.test(v))return [a,b];
 const chars=Array.from(v);return [chars.slice(0,a).join('').length,chars.slice(0,b).join('').length]
}
function scrollTrack(n,vertical,change){
 const track=add(n,'div'),thumb=add(track,'div');
 Object.assign(track.style,{position:'absolute',bottom:'0',right:'0',zIndex:2147483000,background:'#f0f0f0',boxShadow:vertical?'inset 1px 0 white':'inset 0 1px white',touchAction:'none',...(vertical?{top:'0',width:'17px'}:{left:'0',height:'17px'})});
 // Two-pixel Windows thumb with a one-pixel antialiased cap at either end.
 Object.assign(thumb.style,{position:'absolute',background:'#858585',...(vertical?{width:'2px',left:'8px'}:{height:'2px',top:'8px',borderLeft:'1px solid #929292',borderRight:'1px solid #939393'})});
 if(vertical){
   for(const edge of ['top','bottom']){
     const end=add(thumb,'div');
     Object.assign(end.style,{position:'absolute',[edge]:'0',height:'1px',width:'2px',borderLeft:'1px solid #929292',borderRight:'1px solid #939393',pointerEvents:'none'})
   }
 }
 let distance=0,range=0,offset=0,start=0,value=0;
 const coord=e=>vertical?e.clientY:e.clientX;
 track.onpointerdown=e=>{
    e.stopPropagation();track.setPointerCapture(e.pointerId);start=coord(e);value=offset;
    if(e.target!==thumb){const r=thumb.getBoundingClientRect();value=Math.max(0,Math.min(range,value+(start<(vertical?r.y:r.x)?-1:1)*track.page));change(value)}
 };
 track.onpointermove=e=>{if(track.hasPointerCapture(e.pointerId))change(Math.round(Math.max(0,Math.min(range,value+(coord(e)-start)*range/Math.max(1,distance)))))};
 track.update=(total,page,origin,cross)=>{
   track.hidden=total<=page;
   track.page=page;track.style[vertical?'bottom':'right']=cross?'17px':'0';
   let len=Math.max(1,(vertical?n.data.r[3]:n.data.r[2])-34-(cross?17:0)),size=Math.max(10,Math.round(len*page/total));
   range=Math.max(0,total-page);distance=len-size;offset=origin;
   thumb.style[vertical?'height':'width']=size+'px';
   thumb.style[vertical?'top':'left']=(17+Math.round(origin*distance/Math.max(1,range)))+'px'
 };
 return track
}
function syncScroll(n){
 if(n.note&&!n.note.hidden){
   const e=n.input,s=n.note.style,row=n.data.debug_note[0];
   s.top=((row-1)*n.lineHeight+parseFloat(getComputedStyle(e).paddingTop)-e.scrollTop)+'px';
   s.left=(e.offsetLeft+n.note.indent-e.scrollLeft)+'px';
   s.visibility=parseFloat(s.left)<e.offsetLeft||n.data.wrap?'hidden':'visible';
 }
 n.pre.scrollTop=n.input.scrollTop;n.pre.scrollLeft=n.input.scrollLeft;
 const g=n.gutter;
 if(n.virtualRows){
   const first=Math.max(0,Math.floor(n.input.scrollTop/n.lineHeight)-12);
   const count=Math.max(0,Math.min(n.lineCount-first,Math.ceil(n.input.clientHeight/n.lineHeight)+25));
   const key=[first,count,n.decoration,n.lineCount,n.lineHeight].join('/');
   if(n.rowKey!==key){
     n.rowKey=key;
     g.textContent=Array.from({length:count},(_,i)=>first+i+1).join('\n')+'\n';
     Code_Mark_Rows(g,n.pre,n.data.marks,n.data.dark_bars,n.data.uncovered,first)
   }
   g.scrollTop=n.input.scrollTop-first*n.lineHeight
 }else g.scrollTop=n.input.scrollTop;
 if(n.hbar){
    const i=n.input,d=n.data;
    const vertical=d.vbar&&i.scrollHeight>i.clientHeight;
    const page=Math.max(1,d.r[2]-(vertical?17:0)-(d.gutter||0));
    n.hbar.update(d.hbar?i.scrollWidth:page,page,i.scrollLeft,vertical);
    n.vbar.update(i.scrollHeight,i.clientHeight,i.scrollTop,d.hbar);
    n.corner.hidden=!vertical||!d.hbar;n.corner.style.background=d.bg
 }
}
// Match the desktop insertion point at the end of a fitted line. The browser
// handles range selections, mid-line editing, composition and scrolling.
function syncCaret(n){
 const el=n.input,d=n.data;
 const active=d.endCaret&&el.value===d.value&&el.selectionStart===el.value.length&&el.selectionEnd===el.selectionStart&&!el.scrollLeft;
 n.classList.toggle('atEnd',!!active);
 if(active){
   n.style.setProperty('--cx',d.endCaret[0]+'px');
   n.style.setProperty('--cy',d.endCaret[1]+'px');
   n.style.setProperty('--ch',d.lh+'px');
   n.style.setProperty('--cc',d.caret||d.fg)
 }
}
function updateInput(n,d){
 const el=n.input;if(d.rev<el.rev)return;
 // Preserve in-progress browser selections when an older focus or style update arrives.
 const setRange=document.activeElement!==el||el.value!==d.value||el.selectionId!==d.selection_id;
 el.selectionId=d.selection_id;
 if(el.value!==d.value)el.value=d.value;
 el.style.setProperty('--hint',d.hint_color||'#757575');
 el.readOnly=!d.editable;el.placeholder=d.hint||'';el.disabled=!d.enabled;
 const lh=n.lineHeight=d.lh||Math.ceil(d.font[1]*1.3);
 const [mx,my]=[d.margin[0],0],code=d.gutter!==undefined;
 const styled=code||d.styles.length>0;
 if(code&&n.countValue!==d.value){
   n.countValue=d.value;n.sourceLines=d.value.split('\n');n.lineCount=n.sourceLines.length
 }
 const style={font:font(d.font),lineHeight:lh+'px',padding:my+'px '+mx+'px '+my+'px '+mx+'px',tabSize:d.tab||4,whiteSpace:d.wrap?'pre-wrap':'pre',textAlign:d.align||'left'};
 Object.assign(el.style,style,{caretColor:d.caret||d.fg,color:styled?'transparent':d.fg});
 el.style.setProperty('--selbg',d.selbg||'#0078d7');el.style.setProperty('--selfg',d.selfg||'white');
 n.style.border=d.border?'1px solid #646464':'none';
 if(d.border)el.style.paddingLeft='4px';
 if(d.gutter!==undefined){
   if(!n.hbar){
     n.hbar=scrollTrack(n,false,v=>{el.scrollLeft=v});
     n.vbar=scrollTrack(n,true,v=>{el.scrollTop=v});
     n.corner=add(n,'div');
     Object.assign(n.corner.style,{position:'absolute',width:'17px',height:'17px',right:'0',bottom:'0',background:d.bg,zIndex:2147483000})
   }
   if(n.darkBars!==d.dark_bars){
     n.darkBars=d.dark_bars;
     for(const track of [n.hbar,n.vbar]){
       track.style.background=d.dark_bars?'#162238':'#f0f0f0';
       track.style.boxShadow=d.dark_bars?'none':track===n.hbar?'inset 0 1px white':'inset 1px 0 white';
       track.firstChild.style.background=d.dark_bars?'#98a9c3':'#858585'
     }
   }
   n.corner.style.background=d.bg;
   const h=d.r[3]-(d.hbar?17:0);
   const w=Math.max(1,d.r[2]-d.gutter);
   style.overflowWrap=d.wrap?'break-word':'normal';
   style.fontVariantLigatures='none';
   style.font=style.font.replace(',sans-serif',',monospace');
   Object.assign(el.style,style);
   const wrap=d.wrap?'soft':'off';
   if(el.wrap!==wrap)el.wrap=wrap;
   for(const t of [el,n.pre,n.gutter])t.style.height=h+'px';
   // A temporary full-width textarea would clamp the last scrollbar-width of horizontal travel.
   const size=[w,h,d.gutter,d.vbar,d.wrap,lh,style.font,d.wrap?d.syntax_revision:n.lineCount].join('/');
   if(n.codeSize!==size){
     n.codeSize=size;
     const top=el.scrollTop;
     if(d.wrap)el.style.width=w+'px';
     const vertical=d.vbar&&(d.wrap?el.scrollHeight>h:n.lineCount*lh>h);
     const width=Math.max(1,w-(vertical?17:0))+'px';
     for(const t of [el,n.pre])Object.assign(t.style,{left:d.gutter+'px',width});
     if(d.wrap)el.scrollTop=top
   }
 }
 const marks=d.editing_aids?d.marks:null;
 const decoration=marks||d.search?JSON.stringify([d.dark_bars,marks,d.search,d.uncovered]):'';
 const changed=code&&decoration!==(n.decoration||'');
 n.gutter.hidden=!d.gutter;
 if(code){
   Object.assign(n.gutter.style,{zIndex:'1',pointerEvents:d.designer_keys?'auto':'none',cursor:d.designer_keys?'pointer':'default'});
   if(d.designer_keys)n.gutter.title='Toggle breakpoint (F9)'
 }
 if(d.gutter||marks){
   Object.assign(n.gutter.style,{font:style.font,lineHeight:lh+'px',width:d.gutter+'px',background:d.gutbg||d.bg,color:d.gutfg||d.fg,textAlign:'right',paddingRight:'4px'});
   n.virtualRows=!d.wrap&&n.lineCount>1500;
   if(n.virtualRows)n.gutterCount=null;
   else n.rowKey=null;
   if(!n.virtualRows&&!d.wrap&&n.gutterCount!==n.lineCount){
     n.gutterCount=n.lineCount;
     n.gutter.textContent=Array.from({length:n.lineCount},(_,i)=>i+1).join('\n')
   }
 }
 n.pre.hidden=!styled;
 if(styled)Object.assign(n.pre.style,style);
 const repaint=styled&&(!code||n.syntaxRevision!==d.syntax_revision||changed);
 if(repaint){
   n.decoration=decoration;
   n.syntaxRevision=d.syntax_revision;
   n.pre.replaceChildren();
   let start=0;
   const chars=/[\uD800-\uDBFF]/.test(d.value)?Array.from(d.value):null;
   const segment=(a,b)=>chars?chars.slice(a,b).join(''):d.value.slice(a,b);
   // Coalesce same-colour runs separated by whitespace in large files.
   let previous=null;
   for(const [i,j,fg,bg,weight] of d.styles){
     if(i<start)continue;
     if(previous&&!bg&&previous.fg===fg&&previous.weight===weight&&i-start<=4&&/^\s*$/.test(segment(start,i))&&j-previous.first<4000){
       previous.end=j;start=j;continue;
     }
     if(previous)previous.span.textContent=segment(previous.first,previous.end);
     if(i>start)n.pre.append(segment(start,i));
     let span=add(n.pre,'span');span.style.color=fg;if(weight)span.style.fontWeight=weight;if(bg)span.style.background=bg;
     previous={span,fg:bg?null:fg,weight,first:i,end:j};start=j
   }
   if(previous)previous.span.textContent=segment(previous.first,previous.end);
   n.pre.append(segment(start));
   if(marks||d.search)Code_Mark_Text(n.pre,marks||[0,[],[]],d.dark_bars,d.search);
   if(code&&d.editing_aids)Code_Rail(n,marks,d.search,lh);
   if(code){
     const problems=[...n.pre.querySelectorAll('[data-problem]')];
     el.title='';
     const measure=el.ownerDocument.createElement("canvas").getContext("2d");
     measure.font=getComputedStyle(el).font;
     const cell=measure.measureText("M").width||8;
     el.onmousemove=event=>{
       const hit=problems.find(span=>[...span.getClientRects()].some(rect=>
         event.clientX>=rect.left&&event.clientX<rect.right&&event.clientY>=rect.top&&event.clientY<rect.bottom));
       if(hit){el.title=hit.title;return}
       const row=n.sourceLines?.[Math.floor((event.offsetY+el.scrollTop)/lh)]||'';
       const column=Math.floor((event.offsetX+el.scrollLeft-mx)/cell);
       const word=(row.slice(0,column).match(/\w+$/)?.[0]||'')+(row.slice(column).match(/^\w+/)?.[0]||'');
       el.title=Object.hasOwn(n.data.tips||{},word)?n.data.tips[word]:''
     }
   }
 }
 if((d.gutter||marks)&&d.wrap){
   const layout=[n.pre.clientWidth,style.font,lh,d.tab,d.syntax_revision].join('/');
   if(n.wrapLayout!==layout){
     n.wrapLayout=layout;n.gutterCount=null;
     Code_Wrapped_Numbers(n.gutter,n.pre,d.value)
   }
 }else n.wrapLayout=null;
 if(code&&!n.virtualRows&&(marks||changed||n.markLayout!==n.wrapLayout)){
   if(changed||(marks&&(repaint||n.markLayout!==n.wrapLayout)))Code_Mark_Rows(n.gutter,n.pre,marks,d.dark_bars,d.uncovered);
   n.markLayout=n.wrapLayout
 }
 if(setRange&&d.kind!=='spin'){
    const [a,b]=offsets(d.value,...d.selection);
    if(el.selectionStart!==a||el.selectionEnd!==b)el.setSelectionRange(a,b)
 }
 if(!code||n.scrollRevision!==d.scroll_revision){
   n.scrollRevision=d.scroll_revision;
   el.scrollTop=d.line*lh;el.scrollLeft=d.offset
 }
 if(code&&d.debug_note){
   if(!n.note){n.note=document.createElement('span');n.appendChild(n.note)}
   const t=n.note;t.hidden=false;t.textContent=d.debug_note[1];
   t.style.cssText='position:absolute;pointer-events:none;white-space:pre;background:#ffe6a2;color:#392b04;z-index:2';
   // The font shorthand can be empty when ligatures are disabled. Measure with the editor font.
   const style=getComputedStyle(el),ctx=document.createElement('canvas').getContext('2d');
   ctx.font=t.style.font=style.fontSize+' '+style.fontFamily;
   const row=d.debug_note[0],text=n.sourceLines[row-1]||'';
   t.indent=16+parseFloat(style.paddingLeft)+ctx.measureText(text.replaceAll('\t',' '.repeat(d.tab||4))).width;
   t.dataset.debugLine=String(row);
 }else if(n.note)n.note.hidden=true;
 syncScroll(n);
 if(!d.multi&&d.kind==='input')syncCaret(n)
}
// A detached surface stays on the original socket and retains its event handlers.
function floatHost(n,d){
 const id=+n.dataset.id;
 const dock=()=>{if(nodes.get(id)===n)send({k:'float',id,width:0,height:0})};
 if(!n.portal){
   const win=window.open('','_blank','popup,width='+d.r[2]+',height='+d.r[3]);
   if(!win){notify('Window blocked. Allow popups to detach a group.');dock();return document.body}
   n.portal=win;
   const icon=document.querySelector('link[rel=icon]');
   if(icon)win.document.head.append(icon.cloneNode(true));
   win.document.head.append(document.querySelector('style').cloneNode(true));
   win.document.body.style.overflow='hidden';
   const resize=()=>send({k:'float',id,width:win.innerWidth,height:win.innerHeight});
   win.addEventListener('resize',resize);
   win.addEventListener('pagehide',dock,{once:true});
   win.addEventListener('focusin',()=>focusEpoch++);
   resize()
 }
 if(n.portal.document && n.portal.document.title!==d.portal)n.portal.document.title=d.portal;
 return n.portal.document?.body||document.body
}
window.addEventListener('pagehide',()=>{for(const n of nodes.values())n.portal?.close()});
function apply(n,d){
 let parent=d.portal?floatHost(n,d):nodes.get(d.parent)||document.body;
 if(n.parentElement!==parent)parent.append(n);
 if(!d.visible&&n.contains(document.activeElement)&&document.activeElement.tagName==='INPUT'){
    const owner=document.activeElement.closest('.node');
    if(owner?.input)suspendedInput={id:+owner.dataset.id,epoch:focusEpoch}
 }
 n.data=d;
 const [x,y,w,h]=d.r;
 Object.assign(n.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px',background:d.bg,color:d.fg,font:font(d.font),zIndex:d.z,display:d.visible?'block':'none',opacity:d.opacity/255,cursor:({hand2:'pointer',watch:'wait',sb_h_double_arrow:'ew-resize',sb_v_double_arrow:'ns-resize',fleur:'move'})[d.cursor]||'default'});
 n.inert=!d.enabled;
 if(!d.parent&&d.title)document.title=d.title;
 if(n.input)updateInput(n,d);
 if(d.scrollarea&&d.extent>d.r[3]){
    if(!n.slider)n.slider=scrollTrack(n,true,v=>send({id:+n.dataset.id,k:'scroll',v}));
    const step=d.scrollunit||1;
    const page=Math.max(step,Math.floor(d.r[3]/step)*step);
    n.slider.update(d.extent,page,d.scrolltop||0,false)
 }else if(n.slider)n.slider.hidden=true;
 if(n.gl&&d.scene)renderScene(n,d);
 if(d.cmd.length||n.canvas){if(!n.canvas)n.canvas=add(n,'canvas');paint(n.canvas,d);if(n.input)n.classList.toggle('raster',d.cmd.length>0)}
 const el=n.control;if(!el)return;
 el.style.font='inherit';el.style.color='inherit';
 if(n.check){n.check.checked=!!d.value;n.caption.textContent=d.label}
 else if(d.kind==='choice'){el.replaceChildren(...d.choices.map(t=>new Option(t)));el.selectedIndex=d.index}
 else if(d.kind==='progress'){el.max=100;if(d.progress==null)el.removeAttribute('value');else el.value=d.progress}
 else if(d.kind==='list'){
    el.style.overflow='auto';el.style.border='1px solid #646464';el.replaceChildren();let table=add(el,'table'),head=add(table,'tr');
    let pos=-1;
    el.style.backgroundImage=d.columns.map(([,w])=>{
       pos+=w;
       return 'linear-gradient(to right,transparent '+pos+'px,#ebf4fe '+pos+'px,#ebf4fe '+(pos+1)+'px,transparent '+(pos+1)+'px)'
    }).join(',');
    if(d.cmd.length)table.style.color='transparent';
    table.style.borderCollapse='separate';table.style.borderSpacing='0';
    table.style.width=d.columns.reduce((v,c)=>v+c[1],0)+'px';
    for(let [t,w] of d.columns){
       let th=add(head,'th');th.textContent=t;
       Object.assign(th.style,{width:w+'px',height:'24px',border:'none',borderRight:'1px solid #e5e5e5',padding:'0 6px',textAlign:'left',fontWeight:'normal',background:'#fff'})
    }
    d.rows.forEach((row,v)=>{
      const tr=add(table,'tr'),selected=v===d.index;
      if(selected){tr.style.background='#d9d9d9';tr.style.color=d.cmd.length?'transparent':'black'}
      tr.onclick=e=>send({k:'row',id:+n.dataset.id,v,dbl:e.detail===2});
      for(let [index,t] of row.entries()){
         const cell=add(tr,'td');cell.textContent=t;
         const edge=selected?'1px solid #949494':'none';
         Object.assign(cell.style,{height:'16px',padding:'0 5px',border:'none',borderBlock:edge,borderRight:selected?(index===d.columns.length-1?'1px solid #888e93':'1px solid #c8d0d8'):'1px solid #ebf4fe'});
         if(selected){
            if(!index)cell.style.borderLeft=edge;
            // Draw the selection outline over the divider instead of joining CSS borders diagonally.
            cell.style.position='relative';cell.style.overflow='visible';
            cell.textContent='';
            const value=add(cell,'span');
            Object.assign(value.style,{display:'block',overflow:'hidden',textOverflow:'ellipsis'});
            value.textContent=t;
            const divider=index===d.columns.length-1?'#91969c':'#888e93';
            for(const side of ['top','bottom']){
               const line=add(cell,'span');
               Object.assign(line.style,{position:'absolute',pointerEvents:'none',height:'1px',
                 [side]:'-1px',left:index?'0':'-1px',right:'-1px',background:'#949494',
                 borderLeft:index?'none':'1px solid #9d9d9d',borderRight:'1px solid '+divider})
            }
         }
      }
    })
 }else {el.style.whiteSpace='pre';el.textContent=d.label}
}
document.oncontextmenu=e=>e.preventDefault();
document.onpaste=e=>{const n=e.target.closest('.node');if(n&&!n.input)send({id:+n.dataset.id,k:'<KeyPress>',sym:'v',char:'v',state:4,paste:e.clipboardData.getData('text')})};
systemAppearance.addEventListener('change',e=>send({k:'appearance',dark:e.matches}));
window.onresize=()=>send({k:'resize',...viewport()});
async function ask(id,action,a,b,c,limit){
 let v=null;
 if(action==='pixels')v=nodes.get(a)?.gl?.toDataURL('image/png').split(',')[1]||null;
 else if(action==='confirm')v=confirm(a+'\n'+b);
 else if(action==='alert')alert(a+'\n'+b);
 else if(action==='prompt')v=prompt(a+'\n'+b,c);
 else if(action==='file'||action==='color'){
   const el=add(document.body,'input');el.type=action;el.hidden=true;el.multiple=!!a;el.accept=b||'';if(c)el.webkitdirectory=true;
   if(action==='color')el.value=a;
   v=await new Promise(resolve=>{
     el.oncancel=()=>resolve(null);
     el.onchange=async()=>{
       if(action==='color')return resolve(el.value);
       if([...el.files].reduce((s,f)=>s+f.size,0)>limit){notify('Upload limit exceeded');return resolve([])}
       resolve(await Promise.all([...el.files].map(f=>new Promise(done=>{let r=new FileReader();r.onload=()=>done([f.webkitRelativePath||f.name,r.result.split(',')[1]]);r.readAsDataURL(f)}))))
     };
     el.click()
   });el.remove()
 }else{
   const box=add(document.body,'dialog');
   if(action==='menu')Object.assign(box.style,{position:'absolute',margin:'0',left:a[0]+'px',top:a[1]+'px',padding:'3px'});
   else box.textContent=a+'\n'+b;
   for(const item of action==='menu'?b:c.map((t,i)=>[i,t])){
     if(!item){add(box,'hr');continue}
     const button=add(box,'button');button.textContent=item[1];button.style.display='block';button.onclick=()=>{v=item[0];box.close()}
   }
   box.onclick=e=>{if(e.target===box)box.close()};box.showModal();await new Promise(resolve=>box.onclose=resolve);box.remove()
 }
 send({k:'answer',id,v})
}
function command(op,a,b,...rest){
 if(op==='designer-help'){
   const manual='/_designer_help/index.html?theme='+(a==='dark'?'dark':'light');
   const tab=window.open(manual,'_blank');
   if(tab)tab.opener=null;
   else {
     const link=document.createElement('a');
     link.href=manual;link.target='_blank';link.rel='noopener';
     link.style.color='white';link.textContent='Open Gluonix Help';
     notice.replaceChildren(link);link.onclick=()=>notice.replaceChildren();
   }
   return;
 }
 const n=nodes.get(a);
 if(op==='focus'&&n&&(b==null||b===focusEpoch)){
    const target=n.input||n.control||n;
    target.focus({preventScroll:true});
    suspendedInput=n.input&&!target.getClientRects().length?{id:a,epoch:focusEpoch}:null
 }
 if(op==='capture'){try{if(a)n.setPointerCapture(pointer);else nodes.get(capture)?.releasePointerCapture(pointer)}catch{}capture=a}
 if(op==='scroll'){
    const mode=v=>v===false?'hidden':v===true?'auto':(['scroll','auto','hidden'].includes(v)?v:'auto');
    document.documentElement.style.overflowX=mode(b??a);
    document.documentElement.style.overflowY=mode(rest[0]??a)
 }
 if(op==='notify')notify(a);
 if(op==='loading')notify(a?'Loading…':'',0);
 if(op==='ask')ask(a,b,...rest);
 if(op==='fullscreen'){if(a)document.documentElement.requestFullscreen()?.catch(()=>{});else if(document.fullscreenElement)document.exitFullscreen()}
 if(op==='clipboard')navigator.clipboard?.writeText(a)?.catch(()=>{});
 if(op==='row')n?.querySelectorAll('tr')[b+1]?.scrollIntoView({block:'nearest'});
 if(op==='icon'){const el=document.querySelector('link[rel=icon]')||add(document.head,'link');el.rel='icon';el.href=URL.createObjectURL(new Blob([blobs.get(a)],{type:'image/png'}))}
 if(op==='free'){imgs.get(a)?.close?.();imgs.delete(a);blobs.delete(a)}
 if(op==='download'){const link=add(document.body,'a');link.href='data:application/octet-stream;base64,'+b;link.download=a;link.click();link.remove()}
}
connect();
"""

from . import X_WebGL

from .X_Code_Tools import Browser_Aids

JS += Browser_Aids + X_WebGL.JS
