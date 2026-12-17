"""Read-only design inspection and reviewed changes to widget paths."""

import ast
from copy import deepcopy
from difflib import unified_diff
from App.A_Panel import Ink, Muted, Pale, Panel, Stroke, Tint, Violet, White
from Lib.L_Design import Responsive_Page
from Lib.L_Project import History, Project_Sources, Widget_Paths
from Lib.L_Runtime import Layout_Geometry
from UI.X_Mesa import Background

Sizes = (("Mobile",390,844),("Tablet",768,1024),("Laptop",1366,768),("Desktop",1920,1080))

def _Attribute(Node):
    Parts = []
    while isinstance(Node,ast.Attribute):
        Parts.append(Node.attr)
        Node = Node.value
    if isinstance(Node,ast.Name) and Node.id in ("app","App","Root"):
        return ".".join(reversed(Parts))
    return ""

def _Reference_Path(Node, Known, Aliases):
    if isinstance(Node,ast.Subscript) and _Attribute(Node.value).lower()=="widgets" and isinstance(Node.slice,ast.Constant):
        Name = Node.slice.value
    else:
        Name = _Attribute(Node)
    if Name in Known:
        return Name
    Matches = Aliases.get(Name,[])
    return Matches[0] if len(Matches)==1 else ""

def Design_Index(Document):
    Pages = Document["screens"]
    Paths = Widget_Paths(Document)
    Known = set(Paths.values())
    Aliases,References,Handlers,Definitions = {},{},{},{}
    Routes,Warnings,Calls = [],[],[]
    for Page in Pages:
        for Node in Page["nodes"]:
            Aliases.setdefault(Node["name"],[]).append(Paths[Node["id"]])
            for Event,Handler in Node.get("events",{}).items():
                if Handler:
                    Handlers.setdefault(Handler,[]).append((Page["name"],Node["id"],Event))
    for File,Source in Project_Sources(Document).items():
        try:
            Tree = ast.parse(Source["code"])
        except SyntaxError as Error:
            Warnings.append(("Incomplete Python",File,Error.lineno or 1))
            continue
        Owners = {}
        for Body in Tree.body:
            if isinstance(Body,(ast.FunctionDef,ast.AsyncFunctionDef)):
                Definitions.setdefault(Body.name,[]).append((File,Body.lineno))
                for Child in ast.walk(Body):
                    if isinstance(Child,ast.Call):
                        Owners[Child] = Body.name
        for Item in ast.walk(Tree):
            if isinstance(Item,(ast.Attribute,ast.Subscript)):
                Name = _Reference_Path(Item,Known,Aliases)
                if Name:
                    References.setdefault(Name,set()).add((File,Item.lineno))
            if isinstance(Item,ast.Call) and _Attribute(Item.func) in ("Show","show"):
                Target = Item.args[0] if Item.args else next((Entry.value for Entry in Item.keywords if Entry.arg in ("Name","name")),None)
                Name = Target.value if isinstance(Target,ast.Constant) and isinstance(Target.value,str) else ""
                Calls.append((Owners.get(Item),File,Item.lineno,Name))
    Names = {Page["name"] for Page in Pages}
    for Owner,File,Line,Target in Calls:
        Origins = {Row[0] for Row in Handlers.get(Owner,[])}
        if not Origins:
            Origins = {File[8:-3] if File.startswith("Screens/") else "Shared"}
        for Origin in sorted(Origins):
            Routes.append((Origin,Target or "Dynamic",File,Line))
        if Target and Target not in Names:
            Warnings.append(("Missing screen "+Target,File,Line))
    return {Name:sorted(Lines) for Name,Lines in References.items() if Name in Known},Handlers,Definitions,Routes,Warnings

def Layout_Issues(Document):
    Problems = []
    for Name,W,H in Sizes:
        for Index,Page in enumerate(Document["screens"]):
            Boxes,Parents,Hidden = Layout_Geometry(Responsive_Page(Page,(W,H)))
            for Key,(X,Y,Width,Height) in Boxes.items():
                if Key in Hidden:
                    continue
                Left,Top,Across,Down = Parents[Key]
                if min(Width,Height)<=0 or X<Left or Y<Top or X+Width>Left+Across or Y+Height>Top+Down:
                    Problems.append((Name,W,H,Index,Key))
    return Problems

def Rename_Preview(Document, Key, Name):
    Model = History(deepcopy(Document))
    Target = next(Node for Page in Model._Document["screens"] for Node in Page["nodes"] if Node["id"]==Key)
    Model.Rename(Target,Name)
    Original = Project_Sources(Document)
    Lines = []
    for File,Item in Project_Sources(Model._Document).items():
        Before = Original[File]["code"]
        if Before!=Item["code"]:
            Lines.extend(unified_diff(Before.splitlines(),Item["code"].splitlines(),File,File,n=1,lineterm=""))
    return Model._Document,Lines

class Design_Audit:
    def _Widget_Code(self):
        if not self._Apply():
            return
        if len(self._Selected)!=1:
            raise ValueError("Select one widget in Design or Split, then choose Widget code.")
        Key = self._Selected[0]
        Path = Widget_Paths(self._Document)[Key]
        def _Show(Report):
            if self._Selected!=[Key]:
                return
            References,Handlers,Definitions,Routes,Warnings = Report
            Sources,Templates = self._Snapshot()
            Rows = []
            def _Link(Label,File,Line,Word):
                Text = Sources[File].splitlines()[Line-1]
                Column = Text.find(Word)
                Start = max(0,Column)
                Length = len(Word) if Column>=0 else 0
                Display = "Main.py" if File=="main.py" else File
                Rows.append((Label,f"{Display}   ·   {Line}",lambda:self._Jump(File,Line,Start,Length)))
            for Event,Handler in self._Node["events"].items():
                if not Handler:
                    continue
                Matches = [(File,Line) for File,Line in Definitions.get(Handler,[]) if File not in Templates]
                for File,Line in Matches:
                    _Link(Event+"   ·   "+Handler,File,Line,Handler)
                if not Matches:
                    Rows.append((Event+"   ·   "+Handler,"No top-level definition found",lambda Name=Handler:self._Find_Project(Name,True)))
            if not Rows:
                for File,Line in References.get(Path,[]):
                    if File not in Templates:
                        _Link("Reference   ·   "+Path,File,Line,Path)
            if len(Rows)==1:
                return Rows[0][2]()
            if not Rows:
                Rows.append(("Open screen code",self._Screen_File(),lambda:self._Show_File(self._Screen_File())))
                for Event in self._Event_List():
                    Rows.append(("Create "+Event,self._Screen_File(),lambda Name=Event:self._Handler(Name)))
            self._Menu("Widget code   /   "+Path,Rows)
        self._Inspect_Copy("Design references",Design_Index,_Show)

    def _Show_Widget_At_Caret(self):
        if not self._Code:
            return self._Open_Code()
        if not self._Apply():
            return
        Index = self._Index()
        Source = Index and Index._Files.get(self._Active_File)
        if not Source or not Source._Tree or Source._Text!=self._Code.Get():
            raise ValueError("Wait for the Python index or fix incomplete code and try again.")
        Text = Source._Text
        Position = self._Code._Editor.GetSelection()[0]
        Line = Text.count("\n",0,Position)+1
        Column = len(Text[Text.rfind("\n",0,Position)+1:Position].encode())
        Paths = Widget_Paths(self._Document)
        Widgets = {Paths[Item["id"]]:(Number,Item) for Number,Page in enumerate(self._Document["screens"]) for Item in Page["nodes"]}
        Known = set(Paths.values())
        Aliases = {}
        for Name in Widgets:
            Aliases.setdefault(Name.rsplit(".",1)[1],[]).append(Name)
        # Python AST columns are UTF-8 byte offsets. Prefer the deepest path at the caret.
        Found = {}
        for Node in ast.walk(Source._Tree):
            if not isinstance(Node,(ast.Attribute,ast.Subscript)) or not Node.lineno<=Line<=Node.end_lineno:
                continue
            Path = _Reference_Path(Node,Known,Aliases)
            if Path in Widgets:
                Inside = (Node.lineno,Node.col_offset)<=(Line,Column)<=(Node.end_lineno,Node.end_col_offset)
                Found[Path] = Found.get(Path,False) or Inside
        Matches = [Path for Path in Found if Found[Path]] or list(Found)
        Matches = [Path for Path in Matches if not any(Other.startswith(Path+".") for Other in Matches)]
        if not Matches and self._Active_File not in self._Snapshot()[1]:
            Handler = next((Body.name for Body in Source._Tree.body if isinstance(Body,(ast.FunctionDef,ast.AsyncFunctionDef))
                            and Body.lineno<=Line<=Body.end_lineno),None)
            if Handler:
                Matches = [Path for Path,(Number,Item) in Widgets.items() if Handler in Item["events"].values()]
        def _Select(Path):
            Number,Item = Widgets[Path]
            if self._Code_Host and Number==self._Screen_Index:
                self._Select(Item["id"])
            else:
                self._Navigate(Number,"Design",Item["id"])
        if not Matches:
            raise ValueError("Place the caret on a widget path or inside a bound event handler.")
        if len(Matches)==1:
            return _Select(Matches[0])
        self._Menu("Show widget in Design",[(Path,Widgets[Path][1]["kind"],lambda Name=Path:_Select(Name)) for Path in Matches])

    def _Inspect_Copy(self, Title, Read, Present):
        self._Sync_Code()
        Before,Model = deepcopy(self._Document),self._History
        def _Present(Result):
            self._Sync_Code()
            if Model is not self._History or Before!=self._Document:
                return self._Log("Project changed. Repeat "+Title.lower()+".")
            self._Guard(lambda:Present(Result))
        if Read in (Design_Index,Layout_Issues):
            return self._Dispatch_Work(Title,Before,_Present)
        Task = self._Activities.Start(Title,"Checking project")
        def _Finish(Result,Error):
            Task.Finish(Error)
            if Error:
                return self._Log(str(Error))
            _Present(Result)
        Background(self._Root,lambda:Read(Before),_Finish)

    def _Screen_Routes(self):
        self._Inspect_Copy("Screen navigation",Design_Index,lambda Data:self._Route_View(Data[3]))

    def _Inspect_Design(self):
        self._Inspect_Copy("Design references",Design_Index,self._Design_Report)

    def _Design_Report(self, Report):
        References,Handlers,Definitions,Routes,Warnings = Report
        Paths = Widget_Paths(self._Document)
        Rows = [("Screen navigation",f"Show connections   ·   calls found {len(Routes)}",lambda:self._Route_View(Routes)),
                ("Check responsive layouts","Four device sizes",self._Check_Layouts)]
        def _Show(Index,Node):
            Name = Paths[Node["id"]]
            Items = [("Select in Design",Name,lambda:self._Locate_Widget(Index,Node["id"])),
                     ("Rename with preview","Review Python references",lambda:self._Rename_Widget(Node["id"]))]
            for File,Line in sorted(References.get(Name,[])):
                Items.append((f"{File}   ·   {Line}","Open Python reference",lambda F=File,L=Line:self._Jump(F,L)))
            for Event,Handler in Node["events"].items():
                if not Handler:
                    continue
                Locations = Definitions.get(Handler,[])
                if not Locations:
                    Items.append((Event+"   ·   "+Handler,"No top-level definition found",None))
                for File,Line in Locations:
                    Items.append((Event+"   ·   "+Handler,f"{File}   ·   {Line}",lambda F=File,L=Line:self._Jump(F,L)))
            self._Menu(Name,Items)
        for Message,File,Line in Warnings:
            Rows.append((Message,f"{File}   ·   {Line}",lambda F=File,L=Line:self._Jump(F,L)))
        Selected = self._Node["id"]
        for Index,Page in enumerate(self._Document["screens"]):
            for Node in Page["nodes"]:
                Name = Paths[Node["id"]]
                Missing = [Handler for Handler in Node["events"].values() if Handler and Handler not in Definitions]
                Count = len(References.get(Name,[]))
                Bound = [Handler for Handler in Node["events"].values() if Handler]
                Info = "No static references"
                if Count:
                    Info = "1 Python line" if Count==1 else f"{Count} Python lines"
                if Bound:
                    Info = "Check handler   "+", ".join(Missing) if Missing else "Bound   "+", ".join(Bound)
                Row = Name,Info,lambda I=Index,N=Node:_Show(I,N)
                if Node["id"]==Selected:
                    Rows.insert(0,Row)
                else:
                    Rows.append(Row)
        self._Menu("Design references",Rows,"Filter by widget path, handler or status","Report")

    def _Rename_Widget(self, Key):
        def _Preview(Name):
            def _Show(Result):
                Edited,Lines = Result
                Model,Before = self._History,deepcopy(self._Document)
                def _Apply():
                    self._Sync_Code()
                    if Model is not self._History or Before!=self._Document:
                        return self._Log("Project changed. Review the rename again.")
                    Model._Document = Edited
                    Model.Commit(Before)
                    if self._Code:
                        self._Load_File(self._Active_File)
                    self._Refresh()
                self._Menu("Rename to "+Name,[("Cancel","Keep current name",lambda:None),
                           ("Apply rename","One undo step   ·   check dynamic lookups separately",_Apply)]+[(Line,"",None) for Line in Lines],"","Review")
            self._Inspect_Copy("Widget rename",lambda Document:Rename_Preview(Document,Key,Name),_Show)
        self._Ask("Rename widget",Widget_Paths(self._Document)[Key].split(".")[-1],_Preview,"Review direct references before applying","Preview")

    def _Check_Layouts(self):
        def _Show(Problems):
            Paths = Widget_Paths(self._Document)
            def _Visit(W,H,Index,Key):
                self._Device = (W,H)
                self._Zoom,self._Pan_X,self._Pan_Y = 1,0,0
                self._Locate_Widget(Index,Key)
            Rows = [("Preview size","Choose Design size to resume editing",self._Devices)]
            for Name,W,H,Index,Key in Problems:
                Rows.append((Paths[Key],f"{Name}   {W} × {H}   ·   outside parent",lambda W=W,H=H,I=Index,K=Key:_Visit(W,H,I,K)))
            self._Menu(f"Layout check   /   {len(Problems)} possible overflows",Rows,"Visible controls in four device sizes","Report")
        self._Inspect_Copy("Responsive layouts",Layout_Issues,_Show)

    def _Route_View(self, Routes, Offset=0):
        self._Close_Dialog()
        Names = [Page["name"] for Page in self._Document["screens"]]
        Missing = set(Names[1:])-{Target for Origin,Target,File,Line in Routes}
        Entries = Routes+[(Name,"No direct incoming link","",0) for Name in sorted(Missing)]
        if not Entries:
            Entries = [(Names[0],"No outgoing calls","",0)]
        Width = min(760,self._Width-28)
        Box = min(228,max(82,(Width-234)//2))
        Count = max(2,min(9,(self._Height-180)//48))
        Height = 128+min(Count,len(Entries))*48
        def _Screen(Name):
            self._Switch(Names.index(Name))
        def _Visit(File,Line):
            self._Close_Dialog()
            self._Jump(File,Line)
        def _Draw(View):
            View.Draw_Box(0,0,Width,Height,White,10,Stroke)
            View.Text(22,24,"Screen navigation",Ink,18,True)
            View.Text(22,50,"Select a screen or open its Python call. Dynamic routes may be missing.",Muted,12)
            View.Button(Width-90,14,70,30,"Close",self._Close_Dialog,Pale)
            for Number,(Start,Target,File,Line) in enumerate(Entries[Offset:Offset+Count]):
                Y = 74+48*Number
                End = Width-20-Box
                for X,Name in ((20,Start),(End,Target)):
                    if Name in Names:
                        View.Button(X,Y,Box,33,Name,lambda N=Name:_Screen(N),Tint,Violet,True)
                    else:
                        View.Text(X+8,Y+16,Name,Muted,13,Limit=Box-10)
                if File:
                    View.Line(20+Box,Y+16,End-7,Y+16,Violet,2)
                    View.Line(End-14,Y+10,End-7,Y+16,Violet,2)
                    View.Line(End-14,Y+22,End-7,Y+16,Violet,2)
                    View.Button(Width//2-74,Y+2,148,29,File.split("/")[-1]+"  ·  "+str(Line),lambda F=File,L=Line:_Visit(F,L),Violet,White)
            if Offset:
                View.Button(20,Height-42,90,28,"Previous",lambda:self._Route_View(Routes,Offset-Count),Pale)
            if Offset+Count<len(Entries):
                View.Button(Width-110,Height-42,90,28,"Next",lambda:self._Route_View(Routes,Offset+Count),Pale)
            View.Text(Width//2,Height-26,f"Screens   {len(Names)}     ·     Calls   {len(Routes)}",Muted,12,Anchor="mm")
        self._Dialog = Panel(self._Host,(self._Width-Width)//2,(self._Height-Height)//2,Width,Height,_Draw)
