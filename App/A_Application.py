"""Application identity, window settings and readable visual event handlers."""

from copy import deepcopy
import hashlib
from io import BytesIO

from Lib.L_Project import Project_Sources, Widget_Paths
from Lib.L_Window import Require_Window, Window_Options

class Application_Mixin:
    def _Set_Window(self, Key, Value):
        Current = self._Document.get("options",{}).get("window",{})
        Updated = {**Current,Key:Value}
        Require_Window(Updated)
        def _Apply_Window():
            self._Document.setdefault("options",{})["window"] = Updated
            if Key=="icon" and Value:
                Assets = self._Document.setdefault("code_assets",[])
                if Value not in Assets:
                    Assets.append(Value)
        self._Change_Design(_Apply_Window)
        self._Application_Settings()

    def _Application_Icon(self):
        self._Directory()
        File = self._Root.File(Accept="image/*" if self._Backend=="WB" else "*.*")
        if File:
            from PIL import Image
            from App.A_Panel import Panel, Ink, White, Pale, Violet
            with Image.open(File) as Picture:
                if Picture.format not in ("PNG","ICO"):
                    raise ValueError("Choose a PNG or ICO image.")
                Preview = Picture.convert("RGBA")
                Preview.thumbnail((88,88))
            self._Close_Dialog()
            def _Draw(View):
                View.Text(20,27,"Application icon",Ink,16,True)
                View._Bitmap.alpha_composite(Preview,((360-Preview.width)//2,53+(88-Preview.height)//2))
                View.Button(18,162,120,32,"Cancel",self._Application_Settings,Pale)
                View.Button(160,162,182,32,"Use icon",lambda:self._Guard(lambda:self._Import_Icon(File)),Violet,White,True)
            self._Dialog = Panel(self._Host,(self._Width-360)//2,(self._Height-214)//2,360,214,_Draw)
            self._Dialog.Navigation(self._Close_Dialog)

    def _Import_Icon(self, File):
        Folder = self._Directory()
        from PIL import Image
        with Image.open(File) as Source:
            if Source.format not in ("PNG","ICO"):
                raise ValueError("Choose a PNG or ICO image.")
            Picture = Source.convert("RGBA")
            Picture.thumbnail((512,512),Image.Resampling.LANCZOS)
            Buffer = BytesIO()
            Picture.save(Buffer,format="PNG")
        Data = Buffer.getvalue()
        Name = "Assets/"+hashlib.sha256(Data).hexdigest()[:24]+".png"
        Destination = Folder/Name
        if not Destination.resolve().is_relative_to(Folder) or Destination.is_symlink():
            raise ValueError("Invalid project Assets directory.")
        Destination.parent.mkdir(parents=True,exist_ok=True)
        if Destination.exists():
            if Destination.read_bytes()!=Data:
                raise ValueError("Conflicting asset name.")
        else:
            with Destination.open("xb") as Stream:
                Stream.write(Data)
        self._Set_Window("icon",Name)

    def _Application_Settings(self, Tab="Identity", Draft=None, Section=None):
        from App.A_Delivery import Sheet, Switch, Options
        from App.A_Panel import Ink, Muted, Pale, Violet, White, Create_Entry
        Values = Draft if Draft is not None else Window_Options(self._Document)
        Fields = {}
        Error = ""
        def _Read():
            for Key,Field in Fields.items():
                Values[Key] = Field.Get().strip()
        def _Tab(Name):
            _Read()
            self._Application_Settings(Name,Values,Section)
        def _Set(Key,Value):
            Values[Key] = Value
            View.Redraw()
        def _Save(Next=None):
            nonlocal Error
            _Read()
            try:
                Require_Window(Values)
            except ValueError as Problem:
                Error = str(Problem)
                View.Redraw()
                return
            Previous = Window_Options(self._Document)
            self._Close_Dialog()
            if Values!=Previous:
                self._Change_Design(lambda:self._Document.setdefault("options",{}).update(window=Values.copy()))
            if Next:
                Next()
        Identity = (("title","Application title"),("executable","Executable name"),("version","Version"),("publisher","Publisher"),
                    ("description","Description"),("copyright","Copyright"))
        Position = (("position","Position"),("minimum","Minimum size"),("maximum","Maximum size"))
        def _Draw(View):
            Options(View,24,68,692,("Identity","Window"),Tab,_Tab)
            if Tab=="Identity":
                for Index,(Key,Label) in enumerate(Identity):
                    View.Text(24+Index%2*353,126+Index//2*70,Label,Ink,13,True)
                View.Text(24,348,"Application icon",Ink,13,True)
                View.Text(24,375,Values["icon"] or "Use a PNG or ICO file from this computer.",Muted,12,Limit=388)
                if Values["icon"]:
                    View.Button(428,343,89,34,"Clear",lambda:_Set("icon",""),Pale)
                View.Button(532,343,184,34,"Apply & choose icon",lambda:_Save(self._Application_Icon),Pale,Violet,True)
            else:
                View.Text(24,132,"Default backend",Ink,13,True)
                Options(View,205,115,511,("TK","WB"),Values["backend"],lambda Value:_Set("backend",Value))
                View.Text(24,177,"Native startup",Ink,13,True)
                Options(View,205,160,511,("Normal","Maximized","Minimized","Fullscreen"),Values["startup"],lambda Value:_Set("startup",Value))
                for Index,(Key,Label) in enumerate((("topmost","Always on top"),("persistent","Block window close"),("resizable","Resizable"),
                        ("closable","Closable"),("decorations","Window decorations"),("remember","Remember size and position"))):
                    Switch(View,20+Index%2*357,209+Index//2*36,337,Label,Values[Key],lambda K=Key:_Set(K,not Values[K]))
                for Index,(Key,Label) in enumerate(Position):
                    View.Text(24+Index*234,339,Label,Ink,13,True)
            Warn = Values["persistent"] or not Values["closable"] or not Values["decorations"] or Values["startup"]=="Fullscreen"
            View.Text(24,417,Error or ("Provide an Exit button when normal window controls are hidden or disabled." if Warn else
                      "Settings are saved with this project. Native window controls apply to TK."),"#AB3548" if Error else Muted,12,Limit=692)
            View.Button(24,View._Canvas_Height-48,112,34,"Cancel",self._Close_Dialog,Pale)
            View.Button(539,View._Canvas_Height-48,177,34,"Apply settings",_Save,Violet,White,True,Tip="Apply settings")
        View = Sheet(self,"Application settings",740,505,_Draw,Section=Section)
        if Section:
            def _Pending():
                _Read()
                return Values!=Window_Options(self._Document)
            View._Fields = Fields
            View._Pending = _Pending
        if Tab=="Identity":
            for Index,(Key,Label) in enumerate(Identity):
                Hint = self._Document["title"] if Key=="title" else "Optional"
                Fields[Key] = Create_Entry(View,24+Index%2*353,142+Index//2*70,339,34,Values[Key],Hint)
        else:
            for Index,(Key,Label) in enumerate(Position):
                Hint = "Center or left,top" if Index==0 else "Example 640x400"
                Fields[Key] = Create_Entry(View,24+Index*234,357,222,34,Values[Key],Hint)
        if Section:
            Section.Bind_Escape(Fields.values())

    def _Actions(self, Event=None):
        if not self._Selected:
            raise ValueError("Select a widget first.")
        if not Event:
            Events = self._Event_List()
            Rows = [(Key,self._Node["events"].get(Key) or "No handler yet",lambda K=Key:self._Actions(K)) for Key in Events]
            return self._Menu("Choose event",Rows,self._Node["name"]+"   ·   Select an event to add an action.","Cards")
        def _Add(Line):
            self._Add_Action(Event,Line)
        def _Target():
            Rows = []
            for Path_Name in Widget_Paths(self._Document).values():
                Name = Path_Name if Path_Name.startswith("Root.") else "Root."+Path_Name
                def _Methods(Target=Name):
                    Options = [(Label,Target,lambda Call=Method:_Add(Target+"."+Call)) for Label,Method in (
                        ("Show","Show()"),("Hide","Hide()"),("Enable","Config(Disable=False)"),
                        ("Disable","Config(Disable=True)"),("Copy event widget value","Set(Widget.Get())"))]
                    for Property in ("Value","Background","Foreground"):
                        def _Set(Key=Property):
                            self._Ask(Key,"",lambda Value:_Add(Target+".Config("+Key+"="+repr(Value)+")"),"Text or color accepted by the target")
                        Options.append(("Set "+Property,Target,_Set))
                    self._Menu(Target,Options,"","Cards")
                Rows.append((Name,"Choose a supported operation",_Methods))
            self._Menu("Target widget",Rows)
        Rows = [("Open Python handler","Edit existing code",lambda:self._Handler(Event)),
                ("Change a widget","Visibility, value, color or enabled state",_Target),
                ("Close application","Run shutdown handlers",lambda:_Add("Root.Close()"))]
        for Label,Method in (("Toggle fullscreen","Full_Screen_Toggle"),("Toggle always on top","Always_On_Top_Toggle"),
                             ("Toggle persistence","Persistent_Toggle"),("Minimize","Minimize"),("Maximize","Maximize"),("Restore","Restore")):
            Rows.append((Label,"Native window",lambda M=Method:_Add("Root.Root."+M+"()")))
        for Name in ("Always_On_Top","Persistent","Full_Screen"):
            Rows.append(("Bind "+Name.replace("_"," "),"Native  ·  use switch or checkbox value",
                         lambda Key=Name:_Add("Root.Root."+Key+"(bool(Widget.Get()))")))
        Screens = []
        for Page in self._Document["screens"]:
            Screens.append(("Show screen",Page["name"],lambda N=Page["name"]:_Add("Root.Show("+repr(N)+")")))
        for Theme in self._Document.get("options",{}).get("themes",{"Light":{},"Dark":{}}):
            Screens.append(("Change theme",Theme,lambda N=Theme:_Add("Root.Set_Theme("+repr(N)+")")))
        self._Menu("Add action   /   "+self._Node["name"]+"   ·   "+Event,Rows[:2],"Existing handlers run first.",
                   "Cards",None,[("Widget and code",Rows[:2]),("Window",Rows[2:]),("Screens and themes",Screens)])

    def _Add_Action(self, Event, Line):
        self._Sync_Code()
        Before = deepcopy(self._Document)
        Node = self._Node
        Existing = Node["events"].get(Event)
        File = "Screens/"+self._Page["name"]+".py"
        Source = Project_Sources(self._Document)[File]
        Base = Node["name"]+"_"+Event+"_Action"
        Name = Base
        Index = 1
        while self._Function_File(Name):
            Index += 1
            Name = Base+"_"+str(Index)
        # Wrap the prior callback to preserve custom code and bindings shared with other widgets.
        Previous = ""
        if Existing:
            Previous = f"    Root._Invoke_Handler({Existing}, Widget, Event)\n"
        Source["code"] += f"\n\ndef {Name}(Root, Widget, Event):\n{Previous}    {Line}\n"
        Node["events"][Event] = Name
        self._History.Commit(Before)
        if self._Code and self._Active_File==File:
            self._Load_File(File)
        self._Refresh()
        self._Log("Added "+Line+" to "+Node["name"]+"."+Event)
