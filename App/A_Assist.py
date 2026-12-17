"""Shared analysis snapshots, caret hints and completion choices."""
import re
from copy import copy
from concurrent.futures import ThreadPoolExecutor
from App.A_Code_Picker import Catalog, Members
from difflib import get_close_matches
import ast
from App.A_Panel import Panel, Ink, Muted, Violet, Tint, Pale, Stroke, White
from App.A_Results import Minimum
from App.A_Symbols import Project_Index, Ranked, Symbol
from Lib.L_Project import Project_Sources

_Analysis = ThreadPoolExecutor(max_workers=1,thread_name_prefix="Designer analysis")

def _Call(Before):
    Balance = Argument = 0
    for Index in range(len(Before)-1,max(-1,len(Before)-1500),-1):
        Character = Before[Index]
        if Character in ")]}":
            Balance += 1
        elif Character in "([{":
            if not Balance:
                Match = re.search(r"([\w.]+)\s*$",Before[max(0,Index-256):Index])
                if Character=="(" and Match:
                    return Match[1],Argument,Before[Index+1:]
                break
            Balance -= 1
        elif not Balance and Character==",":
            Argument += 1
    return "",0,""

def _Outside(Line):
    Clean = re.sub(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'","",Line)
    return not any(Character in Clean for Character in ("#","'",'"'))

def Widget_Issues(Index, File, Document):
    Source = Index._Files[File]
    if "Root." not in Source._Text:
        return []
    Nodes = Catalog(Document)
    Issues = []
    for Call in ast.walk(Source._Tree):
        if not isinstance(Call,ast.Call) or not isinstance(Call.func,ast.Attribute):
            continue
        Receiver = Call.func.value
        if not isinstance(Receiver,ast.Attribute):
            continue
        Path = ast.unparse(Receiver)
        if not Path.startswith("Root.") or Receiver.lineno!=Receiver.end_lineno:
            continue
        Path = Path[5:]
        Target = Nodes.get(Path)
        if Target and Call.func.attr in ("Config","Bind"):
            Fields = dict(Members(Document,Target,"Options" if Call.func.attr=="Config" else "Bind"))
            for Option in Call.keywords:
                if Option.arg and Option.arg not in Fields:
                    First = Source.Position(Option)
                    Issues.append((Option.lineno,"Check "+Target["kind"]+" option "+Option.arg,First,First+len(Option.arg),"warning",Option.arg))
        elif not Target and Path.split(".")[0] not in ("State","Screen_State","Theme","Widgets","Pages","Active"):
            if any(Key in Path.split(".") for Key in ("Control","Parent","Children","Root")):
                continue
            Nearby = get_close_matches(Path,Nodes,n=1,cutoff=.6)
            Message = "Unknown widget path Root."+Path
            if Nearby:
                Message += " · Try Root."+Nearby[0]
            First = Source.Position(Receiver)
            Issues.append((Receiver.lineno,Message,First,First+len(Path)+5,"warning","Root."+Path))
    return Issues

def _Tips(Index, File):
    Source = Index._Files[File]
    Names = {}
    for Item in Source._Items:
        Names.setdefault(Item.Name,Item)
    for Scope,Node in Source._Uses:
        if len(Names)>700:
            break
        if Node.id not in Names:
            Item = Index.Lookup(File,Node.lineno,Node.id)
            if Item:
                Names[Node.id] = Item
    return {Name:f"{Name}   {Item.Detail()}   ·   {Item.File}   {Item.Line}\n{Item.Note}".strip()[:400]
            for Name,Item in list(Names.items())[:700]}

class Assistance:
    def _Selection_Marks(self):
        if self._Find_Bar or self._Results and self._Results._Active() or getattr(self._Code,"_Multiple",None):
            return
        Text = self._Code.Get()
        Start,End = self._Code._Editor.GetSelection()
        Key = (self._Code,Text,Start,End)
        if Key==getattr(self,"_Marked_Selection",None):
            return
        self._Marked_Selection = Key
        if 0<End-Start<=120 and Text[Start:End].isidentifier() and len(Text)<180000:
            Word = re.escape(Text[Start:End])
            self._Code.Mark_Search([Match.span() for Match in re.finditer(r"\b"+Word+r"\b",Text)])
        elif getattr(self._Code,"_Search_Ranges",None):
            self._Code.Mark_Search([])

    def _Snapshot(self):
        Sources = {Name:Item["code"] for Name,Item in Project_Sources(self._Document).items()}
        if self._Code:
            Sources[self._Active_File] = self._Code.Get()
        Templates = {Node["template"]["file"] for Page in self._Document["screens"] for Node in Page["nodes"] if "template" in Node}
        Templates.update(Name for Name,Text in Sources.items() if Text.startswith("# Gluonix template class"))
        return Sources,Templates

    def _Index(self, Suggestions=False):
        Index = getattr(self._History,"_Symbols",None)
        if Index is None:
            Index = self._History._Symbols = Project_Index()
        Sources,Templates = self._Snapshot()
        Changed = sum(len(Text) for Name,Text in Sources.items() if Name not in Index._Files or Index._Files[Name]._Text!=Text)
        Cold = not Index._Files and len(Sources)>=24
        if not Cold and Changed<32000 and (Changed==0 or len(Index._Sorted)<10000):
            Index.Update(Sources,Templates)
        else:
            if not getattr(self,"_Analysis_Ticket",None):
                self._Queue_Index()
            if not Suggestions or self._Active_File not in Index._Files:
                return None
        return Index

    def _Queue_Index(self):
        if not self._Code:
            return
        History = self._History
        Ticket = self._Analysis_Ticket = object()
        def _Start():
            if not self._Code or History is not self._History or self._Analysis_Ticket is not Ticket:
                return
            Sources,Templates = self._Snapshot()
            Index = copy(getattr(History,"_Symbols",Project_Index()))
            Index._Priority = self._Active_File
            Owner = getattr(self,"_Owner",self)
            if Owner._History is History and (Owner is self or not Owner._Code or self._Active_File==Owner._Active_File):
                Owner._Refresh_Language(Sources,Templates,self._Active_File)
            Index._Pool = getattr(self,"_Owner",self)._Workers
            def _Analyze():
                Index.Update(Sources,Templates,Task.Report)
                if not Light:
                    Task.Report("Checking code",File,len(Sources),len(Sources),Task._Progress.Cached)
                from App.A_Issues import Inspect
                from App.A_Workbench import Listings
                return Inspect(Index,File) if not Light else [],Listings(Index,File)
            File = self._Active_File
            Light = getattr(self,"_Owner",self)._Preferences.get("light_editor",False) or len(Sources[File])>250000
            # A second view of the same revision reuses work already in flight.
            Pending = getattr(History,"_Pending_Index",None)
            if Pending and Pending[:3]==(File,Sources,Light) and Pending[5]==Templates and not Pending[3].cancelled():
                Job,Index = Pending[3:5]
                Task = Pending[6]
            else:
                Previous = getattr(self,"_Index_Job",None)
                if Previous and not Previous.running():
                    Previous.cancel()
                Owner = getattr(self,"_Owner",self)
                Task = Owner._Activities.Start("Python index","Queued",Project=self._Document["title"])
                Job = self._Index_Job = _Analysis.submit(_Analyze)
                Job.add_done_callback(lambda Result:Task.Finish(Cancelled=True) if Result.cancelled() else Task.Finish(Result.exception()))
                History._Pending_Index = File,Sources,Light,Job,Index,Templates,Task
            self._Index_Task = Task
            def _Finish():
                if not self._Code or History is not self._History or self._Analysis_Ticket is not Ticket:
                    return
                if not Job.done():
                    self._Root.After(50,_Finish)
                    return
                self._Analysis_Ticket = None
                if Job.cancelled():
                    return self._Queue_Index()
                try:
                    Issues,Lists = Job.result()
                except Exception as Error:
                    self._Log("Code analysis   "+str(Error))
                    return
                if (Sources,Templates)!=self._Snapshot() or File!=self._Active_File:
                    return self._Queue_Index()
                History._Symbols = Index
                if not Light:
                    Issues = Issues+Widget_Issues(Index,File,self._Document)
                self._Static_Issues = (File,Sources[File],Issues)
                Owner = getattr(self,"_Owner",self)
                if Owner._History is History and (not Owner._Code or File==Owner._Active_File):
                    Owner._Show_Listings(File,Issues,Lists)
                self._Code._Editor.Set_Hints({} if Light else _Tips(Index,File))
                self._Last_Mark = None
                if hasattr(self,"_Toolbar"):
                    self._Toolbar.Redraw()
                self._Queue_Marks()
                if getattr(self,"_Await_Suggestions",False):
                    self._Await_Suggestions = False
                    self._Suggest(None)
            _Finish()
        self._Root.After(340,_Start)

    def _Python_Suggest(self, Text, Start, Manual=False):
        Owner = getattr(self,"_Owner",self)
        Before = Text[:Start]
        Line = Before.count("\n")+1
        Tail = Before.rsplit("\n",1)[-1]
        Term = re.search(r"\w*$",Tail)[0]
        Receiver = re.search(r"((?:[^\W\d]\w*(?:\(\))?\.)+)(\w*)$",Tail)
        String = re.search(r"""(?:Root\.State\[|Root\.Show\(|(?:Path|Image|File)\s*=\s*)['"]([^'"]*)$""",Tail)
        Call,Number,Arguments = _Call(Before)
        if not Manual and not String and (not _Outside(Tail) or not (Receiver or Call or len(Term)>=Minimum(Owner))):
            return self._Dismiss_Hints()
        if not Manual and re.search(r"\b(?:def|class)\s+\w*$",Tail):
            return self._Dismiss_Hints()
        Index = self._Index(Suggestions=True)
        if not Index:
            self._Await_Suggestions = True
            return self._Dismiss_Hints()
        File = self._Active_File
        Info = None
        Values = []
        Previous = getattr(self,"_Member_Key",None)
        Key = (File,Before[:-len(Term)] if Term else Before,Text[Start:]) if Receiver else None
        if Receiver and Previous==Key and self._Hints:
            Values = self._Member_Values
        elif String:
            Term = String[1]
            if ".State[" in String[0]:
                Values = [Symbol(Key,"state") for Key in sorted(set().union(*(Source._Keys for Source in Index._Files.values())))]
            elif ".Show(" in String[0]:
                Values = [Symbol(Page["name"],"screen") for Page in self._Document["screens"]]
            elif self._Path:
                Folder = self._Path.parent/"Assets"
                if Folder.is_dir() and not Folder.is_symlink():
                    Values = [Symbol(Item.relative_to(Folder.parent).as_posix(),"asset") for Item in Folder.rglob("*") if Item.is_file() and not Item.is_symlink()]
        elif Receiver:
            Values = [Item for Item in Index.Members(File,Line,Receiver[1][:-1]) if Term.startswith("_") or not Item.Name.startswith("__")]
        else:
            if Call:
                Info = Index.Signature(File,Line,Call)
                Path,Dot,Method = Call.rpartition(".")
                if Path.startswith(("Root.","Widget","self")):
                    Target = Path.partition(".")[2]
                    if Path.startswith("Widget"):
                        Target = self._Relative_Path(Before,Target)
                    if Path.startswith("self"):
                        Target = self._Class_Path(Target)
                    Node = Catalog(self._Document).get(Target)
                    if Node and Method in ("Config","Bind"):
                        Fields = Members(self._Document,Node,"Options" if Method=="Config" else "Bind")
                        Values = [Symbol(Name+"=","option",str(Value)) for Name,Value in Fields if Name+"=" not in Arguments]
                    elif Node:
                        Signature = dict(Members(self._Document,Node,"Methods")).get(Method)
                        if Signature:
                            Info = Symbol(Method,"method",Signature=str(Signature))
                if Info and Info.Signature:
                    Keys = re.findall(r"(?:^|,\s*)\*{0,2}([^\W\d]\w*)",Info.Signature.lstrip("("))
                    if Term and not Arguments.rstrip().endswith("="):
                        Values.extend(Symbol(Name+"=","argument") for Name in Keys if Name+"=" not in Arguments)
                if Call.endswith(".Bind") and "=" in Arguments.split(",")[-1]:
                    Values.extend(Item for Items in Index._Globals.values() for Item in Items if Item.Kind=="function")
            if Manual or len(Term)>=Minimum(Owner):
                Values.extend(Index.Visible(File,Line,Term))
                Values.extend(Symbol(Key,"runtime") for Key in ("Root","Widget","Event","Theme"))
        if Receiver:
            self._Member_Key,self._Member_Values = Key,Values
        Choices = Ranked(Values,Term)
        Seen = set()
        Rows = []
        for Item in Choices:
            Key = Item.Name,Item.File,Item.Scope,Item.Line if Item.Kind in ("function","class","method") else 0
            if Key not in Seen:
                Seen.add(Key)
                Rows.append((Item.Name,Item.Detail(),"python",Item))
        if Rows or Info and Info.Signature:
            self._Hint_Source = "",None,Rows
            self._Present(Text,Start-len(Term),Start,Term,Rows,Info,Number)
        else:
            self._Dismiss_Hints()
        Server = getattr(Owner,"_Language_Service",None)
        if Server and not String and len(Text)<=1000000 and not Owner._Preferences.get("light_editor") and (Receiver or Manual or len(Term)>=Minimum(Owner)):
            self._Request_Completions(Server,Text,Start,Term,Rows,Info,Number)

    def _Request_Completions(self, Server, Text, Start, Term, Rows, Info, Number):
        Owner = getattr(self,"_Owner",self)
        Ticket = self._Language_Ticket = object()
        Code,File = self._Code,self._Active_File
        def _Valid():
            return self._Language_Ticket is Ticket and Code is self._Code and Owner._Language_Service is Server and self._Active_File==File and not self._Dialog and Code._Editor.GetSelection()==(Start,Start) and Code.Get()==Text
        def _Start():
            if not _Valid():
                return
            Sources,Templates = self._Snapshot()
            Job = Server.Request("completion",Sources,Templates,File,Start)
            def _Finish():
                if not _Valid() or Job.cancelled():
                    return
                if not Job.done():
                    return self._Root.After(32,_Finish)
                if Job.exception() or self._Snapshot()!=(Sources,Templates):
                    return
                Reply = Job.result()[0] or []
                Names = {Row[0] for Row in Rows}
                Extra = []
                for Item in Reply.get("items",[]) if isinstance(Reply,dict) else Reply:
                    Name = Item["label"]
                    if Name not in Names and Name.isidentifier() and Name.casefold().startswith(Term.casefold()) and (Term.startswith("_") or not Name.startswith("_")) and not Item.get("additionalTextEdits"):
                        Extra.append((Name,Item.get("detail","Language server"),"python",Symbol(Name,"Python")))
                        Names.add(Name)
                        if len(Extra)>=80:
                            break
                if Extra:
                    Combined = Rows+Extra
                    Selected = self._Hint_Index if self._Hints else 0
                    self._Hint_Source = "",None,Combined
                    self._Present(Text,Start-len(Term),Start,Term,Combined,Info,Number)
                    self._Hint_Index = min(Selected,len(Combined)-1)
            _Finish()
        self._Root.After(60,_Start)

    def _Present(self, Text, Beginning, Start, Term, Rows, Info=None, Number=0):
        Prefix,Target,Original = self._Hint_Source
        self._Candidates = Rows
        self._Hint_Index = 0
        self._Hint_Term = Term
        self._Call_Info = Info,Number
        self._Context = Text,Beginning,Start,Prefix,Target
        Editor = self._Code._Editor
        Surface = self._Host
        Width = min(424,max(220,self._Width-14))
        Height = 68+min(6,len(Rows))*24
        Before = Text[:Start]
        Left = 0 if hasattr(self,"_Owner") else (self._Code_Host or self._Stage)._Left
        Top = 66 if hasattr(self,"_Owner") else 134+self._Main_Offset
        Line = Editor.TextHeight(0)
        if self._Backend=="TK":
            Box = Editor.native.bbox("insert")
            if Box:
                Left = Editor.native.winfo_rootx()-Surface._Widget.native.winfo_rootx()+Box[0]
                Top = Editor.native.winfo_rooty()-Surface._Widget.native.winfo_rooty()+Box[1]
        else:
            Left += 48+Editor.TextWidth(0,Before.rsplit("\n",1)[-1])-Editor.GetXOffset()
            Top += (Before.count("\n")-Editor.GetFirstVisibleLine())*Line
        X = min(max(4,Left),max(4,self._Width-Width-5))
        Y = Top+Line+4 if Top+Line+Height+4<self._Height else Top-Height-4
        Y = min(max(4,Y),max(4,self._Height-Height-4))
        if self._Hints and self._Hints._Canvas_Height!=Height:
            self._Hints.Delete()
            self._Hints = None
        if self._Hints:
            self._Hints.Config(Left=X,Top=Y)
            self._Hints.Redraw()
        else:
            self._Hints = Panel(Surface,X,Y,Width,Height,self._Draw_Hints)
            self._Hints.Bind(On_Mouse_Wheel=lambda Event:self._Move_Hint(-1 if Event.event.GetWheelRotation()>0 else 1))
        if self._Backend=="WB":
            Editor.extra["completion"] = bool(Rows)
            Editor.dirty()

    def _Move_Hint(self, Step):
        if self._Candidates:
            self._Hint_Index = (self._Hint_Index+Step)%len(self._Candidates)
            self._Hints.Redraw()

    def _Draw_Hints(self, View):
        Width,Height = View._Canvas_Width,View._Canvas_Height
        View.Draw_Box(0,0,Width,Height,White,7,Stroke)
        Info,Number = self._Call_Info
        Top = 0
        Title = Detail = ""
        if self._Candidates:
            Top = Height-62
            First = self._Hint_Index//6*6
            for Index in range(First,min(len(self._Candidates),First+6)):
                Row = self._Candidates[Index]
                Name,Label,Kind = Row[:3]
                Item = Row[3] if len(Row)>3 else None
                Role = Item.Kind if Item else Kind
                Color = {"method":"#117767","function":"#117767","class":"#6B48D8","variable":"#096C5A","parameter":"#905809"}.get(Role,Violet)
                Y = 4+(Index-First)*24
                Over = View.Action(4,Y,Width-8,24,lambda Position=Index:self._Accept_Hint(Position))
                if Index==self._Hint_Index or Over:
                    View.Draw_Box(4,Y,Width-8,24,Tint,4)
                View.Text(12,Y+12,Role[:1].upper(),Color,11,True)
                Match = Name.casefold().find(self._Hint_Term.casefold())
                if self._Hint_Term and Match>=0:
                    Left = 32+Match*8
                    if Left<Width//2-5:
                        View.Draw_Box(Left,Y+3,min(Width//2-Left,len(self._Hint_Term)*8),18,"#FFF1D7",3)
                View.Text(32,Y+12,Name,Violet if Index==self._Hint_Index else Ink,14,True,Limit=Width//2-24,Mono=True)
                Origin = (Item.Type+"   " if Item.Type and not Item.Signature and Item.Type!=Name else "")+Item.File+" · "+str(Item.Line) if Item and Item.Line else Label
                View.Text(Width-12,Y+12,Origin,Muted,11,Anchor="rm",Limit=Width//2-12)
            Chosen = self._Candidates[self._Hint_Index]
            Title = Chosen[0]+"   "+Chosen[1]
            Detail = Chosen[3].Note if len(Chosen)>3 else ""
        View.Draw_Box(3,Top+1,Width-6,Height-Top-4,Pale,4)
        if Info and Info.Signature:
            Title = Info.Name+Info.Signature
            Parameters = Info.Signature.split(")")[0].lstrip("(").split(",")
            Detail = "Argument "+str(Number+1)+"   "+(Parameters[Number].strip() if Number<len(Parameters) else "Check argument count")
        View.Text(12,Top+13,Title,Ink,12,True,Limit=Width-24)
        View.Text(12,Top+32,Detail or "↑ ↓  Choose     Tab  Insert     Esc  Close",Muted,11,Limit=Width-24)
        Count = f"{self._Hint_Index+1} of {len(self._Candidates)}" if self._Candidates else Info.Note
        View.Text(12,Top+49,Count,Violet,11,Limit=Width-24)
