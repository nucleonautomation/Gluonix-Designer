"""Pure text operations for the Code control. Positions count Unicode characters."""

from difflib import SequenceMatcher
import io
import tokenize

def Edit_Lines(Text, Start, End, Action):
    # Preserve the existing line separator when moving a block through the last row.
    Separator = "\r\n" if "\r\n" in Text and Text.count("\r\n") == Text.count("\n") else "\n"
    Lines = Text.split(Separator)
    First = Text.count("\n", 0, Start)
    Last = Text.count("\n", 0, max(Start, End - 1))
    Block = Lines[First:Last + 1]
    if Action == "Comment":
        Remove = all(not Line.strip() or Line.lstrip().startswith("#") for Line in Block)
        for Index, Line in enumerate(Block):
            Rest = Line.lstrip()
            if Rest:
                Prefix = Line[:len(Line) - len(Rest)]
                Block[Index] = Prefix + (Rest[1:].removeprefix(" ") if Remove else "# " + Rest)
        Lines[First:Last + 1] = Block
    elif Action == "Duplicate":
        First = Last + 1
        Lines[First:First] = Block
    elif Action == "Up" and First:
        Lines[First - 1:Last + 1] = Block + [Lines[First - 1]]
        First -= 1
    elif Action == "Down" and Last + 1 < len(Lines):
        Lines[First:Last + 2] = [Lines[Last + 1]] + Block
        First += 1
    else:
        return Text, Start, End
    Position = sum(len(Line) + len(Separator) for Line in Lines[:First])
    return Separator.join(Lines), Position, Position + len(Separator.join(Block))

class Changed_Lines(list):
    def __init__(self):
        super().__init__()
        self._Added = []

def Analyze(Text, Original, Width):
    # All reported positions are Python character offsets, including any CR in CRLF.
    Lines = Text.split("\n")
    Offsets, Guides, Changes = [0], [], Changed_Lines()
    for Line in Lines:
        Start = Offsets[-1]
        Guides.extend(Start + Index for Index in range(0, len(Line) - len(Line.lstrip(" ")), Width))
        Offsets.append(Start + len(Line) + 1)
    if Original is not None and Text != Original:
        for Tag, A, B, I, J in SequenceMatcher(None, Original.split("\n"), Lines).get_opcodes():
            if Tag=="insert":
                Changes._Added.extend(range(I+1,J+1))
            if Tag != "equal":
                Changes.extend(range(I + 1, J + 1) if I < J else [min(I + 1, len(Lines))])
    Pairs, Stack = {}, []
    try:
        for Token in tokenize.generate_tokens(io.StringIO(Text).readline):
            if Token.type != tokenize.OP:
                continue
            Here = Offsets[Token.start[0] - 1] + Token.start[1]
            if Token.string in "([{":
                Stack.append((Token.string, Here))
            elif Token.string in ")]}" and Stack:
                Opener, Other = Stack.pop()
                if "([{".index(Opener) == ")]}".index(Token.string):
                    Pairs[Other], Pairs[Here] = Here, Other
    except (tokenize.TokenError, SyntaxError, ValueError):
        pass
    Error = None
    try:
        # Request normal Python syntax and scope checks. Discard the result without running it.
        compile(Text, "<editor>", "exec", dont_inherit=True)
    except SyntaxError as Problem:
        Row = max(1, min(Problem.lineno or 1, len(Lines)))
        Error = (Row, Problem.msg, Offsets[Row - 1], Offsets[Row] - 1)
    except (ValueError, RecursionError, OverflowError) as Problem:
        Error = (1, str(Problem), 0, len(Lines[0]))
    return Pairs, Guides, Changes, Error

Browser_Aids = r'''
// Shared by the WB client and the station's independent textarea renderer.
function Code_Insert(Editor,First,Last,Text,A,B){
  const Before=Editor.value,Direction=Editor.selectionDirection;
  if(document.activeElement!==Editor)Editor.focus({preventScroll:true});
  Editor.setSelectionRange(First,Last);
  if((document.activeElement!==Editor||!document.execCommand(Text?'insertText':'delete',false,Text))&&Editor.value===Before){
    Editor.setRangeText(Text,First,Last,'end');
    Editor.dispatchEvent(new Event('input',{bubbles:true}));
  }
  Editor.setSelectionRange(A,B,Direction);
}
function Code_Edit_Lines(Editor,Action){
  if(Editor.readOnly||Editor.disabled)return false;
  const Text=Editor.value,A=Editor.selectionStart,B=Editor.selectionEnd;
  let First=Text.slice(0,A).lastIndexOf('\n')+1,Last=Text.indexOf('\n',Math.max(A,B-1));
  if(Last<0)Last=Text.length;
  let Block=Text.slice(First,Last),Value=Block,Start=First;
  if(Action==='Comment'){
    const Lines=Block.split('\n'),Remove=Lines.every(Row=>!Row.trim()||Row.trimStart().startsWith('#'));
    Block=Value=Lines.map(Row=>!Row.trim()?Row:Remove?Row.replace(/^(\s*)# ?/,'$1'):Row.replace(/^(\s*)/,'$1# ')).join('\n');
  }else if(Action==='Duplicate'){
    First=Last;Start=Last+1;Value='\n'+Block;
  }else if(Action==='Up'&&First){
    Start=Text.slice(0,First-1).lastIndexOf('\n')+1;
    Value=Block+'\n'+Text.slice(Start,First-1);First=Start;
  }else if(Action==='Down'&&Last<Text.length){
    const Next=Text.indexOf('\n',Last+1),End=Next<0?Text.length:Next;
    const Row=Text.slice(Last+1,End);
    Start=First+Row.length+1;Value=Row+'\n'+Block;Last=End;
  }else return false;
  if(Value===Text.slice(First,Last))return false;
  Code_Insert(Editor,First,Last,Value,Start,Start+Block.length);
  return true;
}
function Code_Aid_Key(Editor,Event){
  if(Event.defaultPrevented||Event.isComposing||Event.metaKey||Editor.disabled||Editor.readOnly)return false;
  const Key=Event.key.toLowerCase(),A=Editor.selectionStart,B=Editor.selectionEnd;
  if(Event.ctrlKey||Event.altKey){
    if(Event.shiftKey||Event.ctrlKey&&Event.altKey)return false;
    const Action=Event.ctrlKey?({'/':'Comment',d:'Duplicate'})[Key]:({arrowup:'Up',arrowdown:'Down'})[Key];
    if(!Action)return false;
    Event.preventDefault();Code_Edit_Lines(Editor,Action);return true;
  }
  const Close={'(':')','[':']','{':'}'}[Key];
  if(Close){
    Event.preventDefault();
    Code_Insert(Editor,A,B,Key+Editor.value.slice(A,B)+Close,A+1,B+1);
    return true;
  }
  if(A===B&&[')',']','}'].includes(Key)&&Editor.value[A]===Key){
    Event.preventDefault();Editor.setSelectionRange(A+1,A+1);return true;
  }
  return false;
}
function Code_Mark_Text(Paint,Marks,Dark,Search){
  const [Found,Selected]=Search||[[],[]];
  let Hit=0;
  // Split only the intersecting text within each already-colored token.
  const [,Pair,Guides,,Error,,Issues=[]]=Marks;
  if(!Found.length&&!Pair.length&&!Guides.length&&!Error&&!Issues.length)return;
  const Badges=new Map();
  for(const Issue of Issues)for(let I=Issue[2];I<Issue[3];I++)Badges.set(I,Issue);
  const Roles=new Map(Guides.map(I=>[I,'guide']));
  for(const I of Pair)Roles.set(I,'pair');
  const Walk=document.createTreeWalker(Paint,NodeFilter.SHOW_TEXT),Nodes=[];
  while(Walk.nextNode())Nodes.push(Walk.currentNode);
  let At=0;
  for(const Node of Nodes){
    let Plain='',Role='',Problem=false,Fragment=null;
    function Flush(){
      if(!Plain)return;
      Fragment??=document.createDocumentFragment();
      if(!Role&&!Problem)Fragment.append(Plain);
      else{
        const Span=document.createElement('span');
        Span.textContent=Plain;
        if(Role)Span.dataset.codeMark=Role;
        if(Role==='pair')Object.assign(Span.style,{background:'#d9b34d',color:'#10192a'});
        if(Role==='found'||Role==='chosen')Object.assign(Span.style,{background:Role==='chosen'?'#ff9a46':'#ffdf78',color:'#151e32'});
        if(Role==='guide')Span.style.background=Dark?'#415474':'#dfe7fa';
        if(Problem){Span.dataset.problem='true';Span.title=Problem[1]||Error?.[1]||'';Span.style.textDecoration='underline wavy '+(Problem[4]==='warning'?'#de9919':'#ed475d');}
        Fragment.append(Span);
      }
      Plain='';
    }
    for(const Char of Node.data){
      while(Hit<Found.length&&At>=Found[Hit][1])Hit++;
      const Item=Found[Hit],Here=Item&&At>=Item[0];
      const Next=Here?(Item[0]===Selected[0]&&Item[1]===Selected[1]?'chosen':'found'):Roles.get(At)||'',Bad=Badges.get(At)||(!!Error&&At>=Error[2]&&At<Error[3]);
      if(Next!==Role||Bad!==Problem){Flush();Role=Next;Problem=Bad;}
      Plain+=Char;At++;
    }
    if(Fragment||Role||Problem){Flush();Node.replaceWith(Fragment);}
  }
}
function Code_Rail(Node,Marks,Search,LineHeight){
  if(!Node.vbar)return;
  const Rail=Node.rail??=Node.ownerDocument.createElement('canvas');
  if(!Rail.parentNode)Node.vbar.append(Rail);
  Rail.width=7;Rail.height=Math.max(1,Node.data.r[3]-(Node.data.hbar?17:0));
  Rail.style.cssText='position:absolute;left:0;top:0;width:7px;pointer-events:auto;cursor:pointer';
  const Brush=Rail.getContext('2d'),Targets=new Map(),Input=Node.input;
  const Tick=(Line,Color,Item)=>{
    const Y=Math.min(Rail.height-3,Math.round((Line-1)*(Rail.height-3)/Math.max(1,Node.lineCount-1)));
    Brush.fillStyle=Color;Brush.fillRect(0,Y,7,3);Targets.set(Y,Item||Line);
  };
  for(const Line of Marks?.[3]||[])Tick(Line,'#438be2');
  for(const Line of Marks?.[7]||[])Tick(Line,'#24af8b');
  for(const Issue of Marks?.[6]||[])Tick(Issue[0],Issue[4]==='warning'?'#de9919':'#ed475d');
  if(Marks?.[4])Tick(Marks[4][0],'#ed475d');
  let Current;
  for(const Item of Search?.[0]||[]){
    Tick(Item[2],'#dfb022',Item);
    if(Item[0]===Search[1][0]&&Item[1]===Search[1][1])Current=Item;
  }
  if(Current)Tick(Current[2],'#ff7929',Current);
  Rail.onpointerdown=Event=>{
    if(!Targets.size)return;
    Event.stopPropagation();Event.preventDefault();
    const Y=Event.clientY-Rail.getBoundingClientRect().top;
    const Rows=[...Targets.keys()],Near=Rows.filter(Row=>Array.isArray(Targets.get(Row))&&Math.abs(Row-Y)<=5);
    const Item=Targets.get((Near.length?Near:Rows).reduce((A,B)=>Math.abs(A-Y)<Math.abs(B-Y)?A:B));
    Input.focus();
    if(Array.isArray(Item))Input.setSelectionRange(...offsets(Input.value,Item[0],Item[1]));
    Input.scrollTop=Math.max(0,((Item[2]||Item)-1)*LineHeight-Input.clientHeight/3);
    Input.onselect();
  };
}
function Code_Mark_Rows(Gutter,Paint,Marks,Dark,Missing,First=0){
  const Uncovered=new Set(Missing);
  // Preserve blank continuation rows supplied by the wrapping measurement.
  const Rows=Gutter.textContent.match(/\d+\n*/g)||[],Fragment=document.createDocumentFragment();
  const Changed=new Set(Marks?.[3]),Stops=new Set(Marks?.[5]);
  let Visual=First,Pending="";
  Paint.style.background='transparent';
  for(const Row of Rows){
    const Number=parseInt(Row),Length=String(Number).length,Height=Math.max(1,Row.length-Length);
    if(Number===Marks?.[0]||Uncovered.has(Number)||(Changed.has(Number)&&(Rows.length<3000||!Changed.has(Number-1)))||Stops.has(Number)){
      if(Pending){Fragment.append(Pending);Pending=""}
      const Label=document.createElement('span');
      Label.textContent=String(Number);
      Object.assign(Label.style,{display:'inline-block',width:'100%',position:'relative'});
      if(Number===Marks?.[0]){
        Label.dataset.activeLine=String(Number);
        Label.style.background=Dark?'#304360':'#d6e4ff';
        const Line=parseFloat(getComputedStyle(Paint).lineHeight),Y=Visual*Line+parseFloat(getComputedStyle(Paint).paddingTop);
        Paint.style.background='linear-gradient(transparent '+Y+'px,'+(Dark?'#1c2b44':'#eef3ff')+' '+Y+'px '+(Y+Height*Line)+'px,transparent '+(Y+Height*Line)+'px) local';
      }
      if(Changed.has(Number)){Label.dataset.changed='true';Label.style.boxShadow='inset 3px 0 #24af8b';}
      if(Uncovered.has(Number)){Label.dataset.uncovered="true";Label.style.boxShadow="inset 4px 0 #e79524";}
      if(Stops.has(Number)){
        const Dot=document.createElement('i');Dot.dataset.breakpoint=String(Number);
        Dot.style.cssText='position:absolute;left:5px;top:50%;transform:translateY(-50%);background:#ed475d;border-radius:50%;width:8px;height:8px';
        Label.append(Dot);
      }
      Fragment.append(Label,Row.slice(Length));
    }else Pending+=Row;
    Visual+=Height;
  }
  if(Pending)Fragment.append(Pending);
  Gutter.replaceChildren(Fragment);
}
'''
