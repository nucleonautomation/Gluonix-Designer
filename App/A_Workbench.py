"""Live lists shared by the bottom panel and docked or floating tools."""
import ast
import json
from App.A_Panel import Ink, Muted, Pale, Tint, Violet
from App.A_Progress import Elapsed
from App.A_Performance import Performance
from App.A_Addons import Addons
from App.A_Profiles import Profiles
from App.A_Test_Tree import Test_Tree
from App.A_Language_Tools import Language_Tools
from Lib.L_Project import Project_Sources

Panels = ("Problems","Debug","Tests","Tasks","Profiler","Outline","Dependencies","Layout","State","Events log","Build times","Performance")

def Listings(Index, File):
    Problems,Outline,Links = [],[],[]
    for Name,Source in Index._Files.items():
        Problems.extend((Message,Name,Line) for Line,Message in Source._Errors)
        for Item in Source._Items:
            if Item.Kind in ("class","method","function") or not Item.Scope and Item.Kind=="variable":
                Outline.append((".".join((*Item.Scope,Item.Name))+"   "+Item.Detail(),Name,Item.Line))
            if Name==File and Item.Kind in ("module","import"):
                Links.append(("Import   "+Item.Name+"   "+Item.Type,Name,Item.Line))
        for Key,Line in Source._References.items():
            Matches = Index._Globals.get(Key,())
            if not Matches or Name!=File and not any(Item.File==File for Item in Matches):
                continue
            Item = Index.Lookup(Name,Line,Key)
            if Item and Item.File!=Name:
                if Name==File:
                    Links.append(("Uses   "+Key,Item.File,Item.Line))
                elif Item.File==File:
                    Links.append(("Used by   "+Name+"   ·   "+Key,Name,Line))
    Outline.sort(key=lambda Row:Row[1]!=File)
    return Problems,Outline,Links

class _Locations:
    # Bind actions only for visible rows, even for a very large project outline.
    def __init__(self, Owner, Rows):
        self._Owner,self._Rows = Owner,Rows

    def __len__(self):
        return len(self._Rows)

    def __getitem__(self, Index):
        if isinstance(Index,slice):
            return [self[Number] for Number in range(*Index.indices(len(self)))]
        Message,Name,Line = self._Rows[Index]
        return Message,Name+"   ·   "+str(Line),lambda:self._Owner._Jump(Name,Line)

class Workbench(Addons,Performance,Language_Tools,Profiles,Test_Tree):
    def _Show_Listings(self, File, Issues, Lists):
        Problems,Outline,Links = Lists
        if getattr(self,"_Import_Key",()) and self._Import_Key[:2]==(File,self._History._Symbols._Files[File]._Text):
            Issues = Issues+self._Import_Issues
        Current = list(dict.fromkeys((Item[1],File,Item[0]) for Item in Issues))
        if getattr(self._History,"_Checked_Sources",None) and self._History._Checked_Sources!=self._Snapshot()[0]:
            self._History._Checked_Sources = None
            self._History._Type_Errors = []
        Checked,More = getattr(self._History,"_All_Checks",(None,[]))
        if Checked and Checked!=self._Snapshot()[0]:
            self._History._All_Checks = None,[]
            More = []
        Items = list(dict.fromkeys(map(tuple,Problems+Current+More+getattr(self._History,"_Type_Errors",[]))))
        self._History._Problems_List = _Locations(self,Items)[:]
        self._History._Outline_List = _Locations(self,Outline)
        self._History._Dependencies_List = _Locations(self,Links)
        if self._Console_Tab in Panels:
            self._Output.Redraw()
        self._Refresh_Tools()

    def _Panel_Commands(self):
        return self._Language_Commands()+[("View "+Name,"Bottom panel",lambda Key=Name:self._Open_Panel(Key)) for Name in Panels]+[
            ("Discover test cases","unittest and pytest",self._Discover_Cases),
            ("Run failed tests","Test Explorer",self._Failed_Cases),
            ("Environment health","Dependency checks and requirements snapshot",self._Python_Health),
            ("Python extensions","Trusted local files only",self._Extensions),
            ("Run configurations","Named profiles for this saved project",self._Profiles),
            ("Running previews","Independent instances and output",self._Preview_Sessions),
            ("Performance settings","CPU and memory",self._Performance_Settings),
            ("Check Python types","Optional Pyright diagnostics",self._Check_Types),
            ("Monitor preview","CPU, Python memory, events and widget selection",self._Monitor_Preview),
            ("Next problem","F8",self._Next_Problem),("Previous problem","Shift+F8",lambda:self._Next_Problem(True)),
            ("Inspect running widget","Click a widget in the monitored preview",lambda:self._Open_Panel("State")),
            ("Backend compatibility","Check optional controls and direct backend access",self._Compatibility),
            ("Breakpoint options","Conditions, hit counts and logpoints",self._Breakpoint_Options),
            ("Debug console","Inspect values or assign a literal",self._Debug_Console)]

    def _Check_Types(self):
        self._Require_Tool_Host()
        from App.A_Type_Check import Check
        from UI.X_Mesa import Background
        self._Open_Code()
        Sources,Templates = self._Snapshot()
        History = self._History
        Task = self._Activities.Start("Python types","Preparing",True,Project=self._Document["title"])
        def _Finish(Items,Error):
            Task.Finish(Error)
            if Error:
                return self._Log("Type check   "+Error)
            if History is not self._History or (Sources,Templates)!=self._Snapshot():
                return self._Log("Project changed during type check. Run it again for current results.")
            History._Type_Errors = Items
            History._Checked_Sources = Sources
            self._Log("Type check   "+str(len(Items))+" findings")
            self._Open_Panel("Problems")
        Background(self._Root,lambda:Check(Sources,Templates,Task.Report),_Finish)

    def _More_Panels(self):
        Rows = [(Name,"Bottom panel",lambda Key=Name:self._Open_Panel(Key)) for Name in Panels]
        self._Menu("Workspace panels",Rows+[("Dock panels","Open floating tools",self._Tool_Menu)],"","Cards")

    def _Open_Panel(self, Name):
        if Name=="Tests":
            self._Test_Files()
        if Name=="Layout":
            self._Layout_Rows()
        if Name in ("Outline","Dependencies","Problems") and not self._Code:
            self._Open_Code()
        self._Panel_Tab(Name)
        if Name in ("Problems","Dependencies","Outline"):
            self._Queue_Index()

    def _Test_Files(self):
        Rows = [("Run saved tests","Choose tests and coverage",self._Project_Tests),("Coverage","Last report",self._Coverage_View)]
        if self._Path:
            Seen = set()
            for Name in ("Test","Tests","tests","Scripts"):
                Directory = self._Directory()/Name
                if Directory in Seen or Directory.is_symlink() or not Directory.is_dir():
                    continue
                Seen.add(Directory)
                for File in sorted(Directory.glob("test*.py")):
                    if File.is_file() and not File.is_symlink():
                        Rows.append((File.name,"Review and run",lambda Target=File:self._Test_Review(Target.parent,False,Target.name)))
        self._History._Test_List = Rows

    def _Monitor_Preview(self):
        if not self._Runner.Running() or self._Running_Tab!=self._Recovery:
            return self._Log("Run this project first, then choose Monitor preview.")
        Enabled = not getattr(self,"_Monitoring",False)
        self._Runner.Configure_Preview(dict(enabled=Enabled))
        self._Monitoring = Enabled
        if Enabled:
            self._Monitor_Data = {}
        self._Panel_Tab("Profiler")

    def _Receive_Metrics(self, Line):
        try:
            Data = json.loads(Line.partition(" ")[2])
            if not isinstance(Data,dict) or not all(isinstance(Data.get(Key),list) for Key in ("calls","handlers","events")):
                return
            if not all(isinstance(Data.get(Key),dict) for Key in ("state","screens","properties")):
                return
            if not all(type(Data.get(Key)) in (int,float) for Key in ("cpu","memory")):
                return
            if any(not isinstance(Row,list) or len(Row)!=Length for Key,Length in (("calls",5),("handlers",4),("events",3)) for Row in Data[Key]):
                return
            self._Monitor_Data = Data
            if self._Console_Tab in ("Profiler","Events log","State"):
                self._Output.Redraw()
            self._Refresh_Tools()
        except (TypeError,ValueError):
            self._Log("Invalid preview sample.")

    def _Show_Widget(self, Key):
        for Number,Page in enumerate(self._Document["screens"]):
            if Key==Page["id"]:
                return self._Switch(Number)
            if any(Item["id"]==Key for Item in Page["nodes"]):
                return self._Locate_Widget(Number,Key)

    def _Metric_Rows(self, Kind):
        Current = getattr(self,"_Running_Tab",None)==self._Recovery
        Enabled = Current and getattr(self,"_Monitoring",False) and self._Runner.Running()
        Data = getattr(self,"_Monitor_Data",{}) if Current else {}
        Rows = [("Stop monitoring" if Enabled else "Monitor preview","Running preview required" if not Enabled else "Recording",self._Monitor_Preview)]
        if Kind=="State":
            Key = Data.get("widget")
            Rows.append(("Show picked widget in Design" if Key else "Click a preview widget","Select",lambda:self._Show_Widget(Key)))
            Rows.append(("Live property updates","On" if getattr(self,"_Live_Properties",False) else "Off",self._Toggle_Properties))
            for Title,Field in (("Widget","properties"),("State","state"),("Screen state","screens")):
                Rows.extend((f"{Name} = {Value}",Title,None) for Name,Value in Data.get(Field,{}).items())
        elif Kind=="Events log":
            Rows.extend((f"{Path}   ·   {Event}",f"{Duration} ms",None) for Path,Event,Duration in Data.get("events",[]))
        else:
            Rows += [("Inspect state and widget","Open",lambda:self._Open_Panel("State")),
                     ("Event monitor","Recent callbacks",lambda:self._Open_Panel("Events log"))]
            if Data:
                Rows.insert(1,(f"Process CPU   {Data['cpu']}%     ·     Python allocations   {Data['memory']} MiB","Sample",None))
                for File,Function,Line,Count,Time in Data["calls"]:
                    Rows.append((Function+"   ·   "+File,f"{Count} calls   ·   {Time} ms",lambda Name=File,Row=Line:self._Jump(Name,Row)))
                for Path,Key,Count,Time in Data["handlers"]:
                    Rows.append((Path+"   ·   "+Key,f"{Count} events   ·   {Time} ms",None))
        return Rows

    def _Layout_Rows(self):
        from App.A_Checks import Layout_Issues
        from Lib.L_Runtime import Layout_Geometry
        Rows = [("Refresh layout","Recalculate",lambda:self._Open_Panel("Layout"))]
        for Message,Name,Line,Position in Layout_Issues(self._Document):
            Rows.append((Message,Name,lambda Key=Position:self._Locate_Widget(*Key)))
        for Index,Page in enumerate(self._Document["screens"]):
            Boxes,Origins,Hidden = Layout_Geometry(Page)
            for Node in Page["nodes"]:
                Key = Node["id"]
                if Key in Boxes:
                    X,Y,W,H = Boxes[Key]
                    Rows.append((Page["name"]+" / "+Node["name"]+"   ·   padding "+str(Node["props"].get("Padding",0)),
                                 f"{X}, {Y}   {W} × {H}",lambda Number=Index,Target=Key:self._Locate_Widget(Number,Target)))
        self._History._Layout_List = Rows

    def _Compatibility(self):
        Rows = []
        for Index,Page in enumerate(self._Document["screens"]):
            for Node in Page["nodes"]:
                if Node["kind"] in ("Scene","Terminal","Video","Web"):
                    Rows.append((Node["name"],Node["kind"]+"   ·   Check host support on TK and WB",lambda Number=Index,Key=Node["id"]:self._Locate_Widget(Number,Key)))
        for Name,Source in Project_Sources(self._Document).items():
            try:
                Tree = ast.parse(Source["code"])
            except SyntaxError as Error:
                Rows.append(("Syntax error",Name,lambda File=Name,Row=Error.lineno:self._Jump(File,Row or 1)))
                continue
            for Node in ast.walk(Tree):
                if isinstance(Node,ast.Attribute) and Node.attr in ("native","_Widget","_Window") or isinstance(Node,(ast.Import,ast.ImportFrom)) and any(Word in ast.unparse(Node) for Word in ("tkinter","win32","ctypes","X_Tk","X_WB")):
                    Rows.append((ast.unparse(Node)[:90],Name+"   ·   Backend-specific access",lambda File=Name,Row=Node.lineno:self._Jump(File,Row)))
        self._Menu("Backend compatibility",Rows or [("No known issues","Test both runtimes to verify behavior",None)],"","Report")

    def _Next_Problem(self, Back=False):
        self._Open_Code()
        Rows = self._Rows_For("Problems")[2:]
        if not Rows:
            return self._Open_Panel("Problems")
        Position = (getattr(self._History,"_Problem_Position",0 if Back else -1)+(-1 if Back else 1))%len(Rows)
        self._History._Problem_Position = Position
        self._Output._List_Start = Position
        Rows[Position][2]()

    def _Rows_For(self, Kind):
        if Kind in ("Profiler","Events log","State"):
            return self._Metric_Rows(Kind)
        if Kind=="Debug":
            return self._Debug_Rows()
        if Kind=="Performance":
            return self._Performance_Rows()
        if Kind=="Problems":
            Sources,Semantic = getattr(self._History,"_Semantic",(None,[]))
            if not getattr(self,"_Language_Service",None) or not Sources or Sources!=self._Snapshot()[0]:
                Semantic = []
            return [("Check all files","Background Python diagnostics",self._Check_All),("Project validation","Widgets, images and imports",self._Problems)]+getattr(self._History,"_Problems_List",[])+Semantic
        if Kind=="Tests":
            return getattr(self._History,"_Test_List",[("Discover tests","Saved project",lambda:self._Open_Panel("Tests"))])+getattr(self._History,"_Test_Results",[])+self._Case_Rows()
        if Kind=="Layout":
            return getattr(self._History,"_Layout_List",[("Inspect layout","Open",lambda:self._Open_Panel("Layout"))])
        if Kind=="Tasks":
            return [("Background tasks","Details",self._Activities.Open)]+[(Item._Title+"   ·   "+Item._Progress.Stage+"   "+Item._Progress.Counts(),
                    Item._State+"   "+Elapsed(Item.Duration()),self._Activities.Open) for Item in self._Activities._Rows()]
        if Kind=="Build times":
            return [(Name,"Cached" if Cached else f"{Seconds:.3f} s",None) for Name,Seconds,Cached in sorted(list(getattr(self._History,"_Build_Times",[])),key=lambda Item:-Item[1])]
        return getattr(self._History,"_Outline_List" if Kind=="Outline" else "_Dependencies_List",[])

    def _Draw_List(self, View, Name, Top=32):
        Rows = self._Rows_For(Name)
        if Name=="Debug":
            Top = self._Debug_Controls(View,Top)
        Width = View._Canvas_Width
        Limit = max(1,(View._Canvas_Height-Top)//23)
        if Name!=getattr(View,"_Last_List",None):
            View._Last_List,View._List_Start = Name,0
        Start = View._List_Start = min(View._List_Start,max(0,len(Rows)-Limit))
        if len(Rows)>Limit:
            Height = View._Canvas_Height-Top
            Thumb = max(10,int(Height*Limit/len(Rows)))
            View.Draw_Box(Width-6,Top+int((Height-Thumb)*Start/(len(Rows)-Limit)),4,Thumb,Violet,2)
        if not Rows:
            View.Text(15,Top+15,"No results yet",Muted,12)
        for Index,(Label,Info,Action) in enumerate(Rows[Start:Start+Limit]):
            Y = Top+Index*23
            Over = Action and View.Action(9,Y,Width-18,23,lambda Callback=Action:self._Guard(Callback))
            if Over or Index%2==0:
                View.Draw_Box(8,Y,Width-16,23,Tint if Over else Pale,3)
            View.Text(16,Y+12,Label,Violet if Action else Ink,12,Limit=max(20,int(Width*.62)-24))
            View.Text(Width-17,Y+12,Info,Muted,11,Anchor="rm",Limit=max(20,int(Width*.38)-12))

    def _List_Wheel(self, View, Event):
        View._List_Start = max(0,getattr(View,"_List_Start",0)+(-3 if Event.GetWheelRotation()>0 else 3))
        View.Redraw()
