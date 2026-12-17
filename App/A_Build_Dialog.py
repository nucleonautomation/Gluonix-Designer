"""Build configuration and review with explicit output, runtime and compiler controls."""

import re
from App.A_Delivery import Sheet, Switch, Options, Runtime_Choice
from App.A_Theme import White, Ink, Muted, Pale, Violet, Stroke, Tint

class Build_Dialog:
    def _Build_Menu(self, Tab="Output", Folder="", Page=0):
        from App.A_Builder import Modes, Packagers, Profiles, Build_Files, Mode_For
        from App.A_Panel import Create_Entry
        if not self._Path:
            def _Unsaved(View):
                View.Text(24,89,"Save the project to choose build settings and include its assets.",Ink,13)
                View.Button(24,132,110,34,"Cancel",self._Close_Dialog,Pale)
                View.Button(333,132,148,34,"Save project",self._Save,Violet,White,True)
            Sheet(self,"Build application",505,180,_Unsaved)
            return
        Profile = self._Build_Profile()
        Rules = Profile["rules"]
        Width,Height = 780,518
        Tabs = ("Output","Compilation","Options","Environment")
        Fields = {}
        Error = ""
        def _Store():
            nonlocal Error
            if "imports" in Fields:
                Names = list(dict.fromkeys(Item.strip() for Item in Fields["imports"].Get().split(",") if Item.strip()))
                if any(not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*",Item) for Item in Names):
                    Error = "Use comma-separated Python module names."
                    View.Redraw()
                    return False
                Profile["imports"] = Names
            if "output" in Fields:
                Profile["output"] = Fields["output"].Get().strip()
            Error = ""
            self._Remember_Workspace()
            return True
        def _Go(Action):
            if _Store():
                self._Guard(Action)
        def _Set(Key,Value):
            Profile[Key] = Value
            self._Remember_Workspace()
            View.Redraw()
        def _Format(Value):
            if Value!="Folder":
                Profile["embed"] = True
            _Set("packager",Value)
        def _Runtime(Value):
            if not Value:
                Profile["packager"] = "Folder"
            _Set("embed",Value)
        def _Preset(Name):
            Mode,Format = Profiles[Name]
            Profile.update(mode=Mode,rules={})
            _Format(Format)
            _Go(lambda:self._Build_Menu(Tab))
        def _Browse():
            Location = self._Root.Folder()
            if Location:
                Fields["output"].Set(Location)
        def _Review():
            _Go(lambda:self._Review_Build(Run=Profile.get("run",False),Clean=Profile.get("clean",False)))
        def _Options(View):
            View.Text(24,136,"After building",Ink,13,True)
            for Index,(Key,Label) in enumerate((("run","Run the completed app"),("clean","Rebuild without cached files"),
                    ("assets","Include the entire Assets folder"),("console","Show console when supported"))):
                Switch(View,24+Index%2*376,155+Index//2*42,350,Label,Profile.get(Key,False),
                       lambda K=Key:_Set(K,not Profile.get(K,False)))
            View.Text(24,267,"Extra imports",Ink,13,True)
            View.Text(24,333,"List dynamically loaded modules separated by commas. These are used when freezing the application.",Muted,12)
            View.Button(24,368,202,35,"Application settings",lambda:_Go(self._Application_Settings),Pale,Violet,True)
            View.Button(238,368,182,35,"Background tasks",lambda:_Go(self._Activities.Open),Pale,Violet)
            View.Button(432,368,182,35,"Cancel active build",lambda:_Go(self._Cancel_Job),Pale,"#AB3548")
        def _Output(View):
            View.Text(24,134,"Package format",Ink,13,True)
            Options(View,24,151,732,Packagers,Profile["packager"],_Format)
            Frozen = Profile["packager"]!="Folder"
            View.Text(24,204,"Executables include the runtime. Choosing installed Gluonix switches to Folder." if Frozen else
                      "A folder runs with Python. Executable formats use the build computer’s operating system.",Muted,12)
            Runtime_Choice(View,24,236,732,Profile.get("embed",True),_Runtime,Frozen)
            View.Text(24,346,"Output directory",Ink,13,True)
            if self._Backend=="TK":
                View.Button(654,362,102,34,"Browse",_Browse,Pale,Violet,True)
            View.Text(24,419,"A new folder is created for each build. Existing builds are kept.",Muted,12)
        def _Environment(View):
            from App.A_Environment import Environment_Python
            Managed = Environment_Python()
            View.Text(24,137,"Build Python",Ink,14,True)
            for Index,(Label,Path_Name) in enumerate((("Project interpreter",self._Interpreter()),("Isolated build Python",str(Managed)))):
                Top = 157+Index*83
                Selected = bool(Profile.get("managed"))==bool(Index)
                View.Draw_Box(24,Top,732,72,Tint if Selected else Pale,8,Violet if Selected else Stroke)
                View.Text(40,Top+22,Label,Ink,14,True)
                View.Text(40,Top+48,Path_Name,Muted,12,Limit=566)
                if Index and not Managed.is_file():
                    View.Button(616,Top+19,125,34,"Create…",self._Create_Build_Python,Violet,White,True)
                else:
                    View.Button(616,Top+19,125,34,"Selected" if Selected else "Use this",lambda I=Index:_Set("managed",bool(I)),
                                Violet if Selected else White,White if Selected else Violet,True)
            View.Button(24,339,204,34,"Project interpreter",self._Environment,Pale,Violet,True)
            View.Button(240,339,204,34,"Tools & Dependencies",self._Manager,Pale,Violet,True)
            View.Button(456,339,168,34,"System tools",self._System_Setup,Pale,Violet)
            View.Text(24,403,"The build interpreter needs the selected compiler and packaging tools.",Muted,12)
        if Tab=="Compilation":
            Files = Build_Files(self._Document,Profile.get("embed",True))
            Entries = sorted({File[len(Folder):].split("/")[0] for File in Files if File.startswith(Folder)})
        def _Compilation(View):
            View.Text(24,128,"Presets reset file overrides",Muted,12)
            Options(View,24,142,732,tuple(Profiles),None,_Preset,29)
            View.Text(24,199,"Default",Ink,13,True)
            Options(View,111,183,645,Modes,Profile["mode"],lambda Mode:_Set("mode",Mode),30)
            View.Text(24,239,Folder or "Project files",Ink,13,True,Limit=402)
            if Folder:
                View.Button(454,224,88,30,"Up",lambda:self._Compilation_Menu(Folder.rstrip("/").rpartition("/")[0]+"/" if Folder.count("/")>1 else ""),Pale,Violet)
            if Page:
                View.Button(552,224,96,30,"Previous",lambda:self._Build_Menu(Tab,Folder,Page-1),Pale,Violet)
            if len(Entries)>(Page+1)*4:
                View.Button(658,224,98,30,"Next",lambda:self._Build_Menu(Tab,Folder,Page+1),Pale,Violet)
            for Index,Name in enumerate(Entries[Page*4:Page*4+4]):
                Top = 262+Index*36
                Key = Folder+Name
                File = Key in Files
                if not File:
                    Key += "/"
                View.Line(24,Top,756,Top)
                if File:
                    View.Text(32,Top+17,Name,Ink,12,Limit=360)
                else:
                    View.Button(24,Top+3,365,29,Name+"  ›",lambda K=Key:self._Compilation_Menu(K),Pale,Violet,True)
                View.Text(407,Top+17,Mode_For(Profile,Key if File else Key+"example.py"),Muted,12)
                View.Button(549,Top+3,207,29,"Override · "+Rules[Key] if Key in Rules else "Inherit · change…",
                            lambda K=Key:self._Build_Override(K,Folder,Page),Tint if Key in Rules else Pale,Violet,True)
            View.Button(24,411,203,30,"Analyze with PyCeler",lambda:self._Review_Build(Analyze=True),Pale,Violet)
            View.Text(245,427,"The PyCeler preset optimizes Scripts only.",Muted,12)
        def _Draw(View):
            Options(View,24,69,732,Tabs,Tab,lambda T:_Go(lambda:self._Build_Menu(T)))
            ({"Output":_Output,"Compilation":_Compilation,"Options":_Options,"Environment":_Environment}[Tab])(View)
            View.Button(24,470,98,34,"Close",lambda:_Go(self._Close_Dialog),Pale)
            Detail = Profile["mode"]+"   /   "+Profile["packager"]+"   /   "+("Embedded" if Profile.get("embed",True) else "Installed Gluonix")
            View.Text(140,487,Error or Detail,"#AB3548" if Error else Muted,12,Limit=417)
            View.Button(568,470,188,34,"Review build",_Review,Violet,White,True,Icon="Build")
        View = Sheet(self,"Build application   /   "+self._Document["title"],Width,Height,_Draw)
        if Tab=="Output":
            Fields["output"] = Create_Entry(View,24,362,618 if self._Backend=="TK" else 732,34,Profile.get("output",""),"Default   /   Builds beside the project folder")
        elif Tab=="Options":
            Fields["imports"] = Create_Entry(View,24,282,732,34,", ".join(Profile.get("imports",[])),"Extra module names")

    def _Compilation_Menu(self, Folder=""):
        self._Build_Menu("Compilation",Folder)

    def _Build_Override(self, Key, Folder, Page):
        from App.A_Builder import Modes
        Rules = self._Build_Profile()["rules"]
        def _Back():
            self._Build_Menu("Compilation",Folder,Page)
        def _Select(Mode):
            if Mode=="Inherit":
                Rules.pop(Key,None)
            else:
                Rules[Key] = Mode
            self._Remember_Workspace()
            _Back()
        def _Draw(View):
            View.Text(24,82,"Use the parent setting or select a compilation method.",Muted)
            Choices = ("Inherit",)+tuple(Mode for Mode in Modes if Mode!="PyCeler" or not Key.startswith("Runtime/"))
            Options(View,24,105,732,Choices,Rules.get(Key,"Inherit"),_Select)
            View.Button(24,173,112,33,"Back",_Back,Pale)
        Sheet(self,"Compilation   /   "+Key,780,220,_Draw,_Back)

    def _Build_Review(self, Profile, Title, Total, Backend, Python, Output, Checks, Start):
        def _Start():
            self._Close_Dialog()
            self._Guard(Start)
        def _Draw(View):
            Runtime = "Embedded UI and runtime" if Profile.get("embed",True) else "Installed Gluonix package"
            Rows = [("Package",Profile["packager"]+"   /   "+Profile["mode"]+"   /   "+Backend),("Runtime",Runtime),
                    ("Python",Python),("Destination",str(Output)),("Processing",f"{Total} files"+("   /   Clean build" if Profile["clean"] else ""))]
            for Index,(Label,Value) in enumerate(Rows):
                View.Text(24,82+Index*33,Label,Muted,12)
                View.Text(150,82+Index*33,Value,Ink,13,Index==0,Limit=556)
            for Index,(Label,Detail,Action) in enumerate(Checks):
                View.Button(24,243+Index*38,265,33,Label,Action,Tint,Violet,True)
                View.Text(305,260+Index*38,Detail,Muted,12,Limit=390)
            View.Button(24,331,164,32,"Review imports",self._Missing_Imports,Pale,Violet)
            View.Button(198,331,160,32,"Build environment",self._Build_Environment,Pale,Violet)
            View.Button(368,331,170,32,"Build tools",self._Manager,Pale,Violet)
            View.Text(24,389,"Build tools and benchmarks may execute project code. Continue only with a trusted project.","#905809",12)
            View.Button(24,424,110,34,"Back",self._Build_Menu,Pale)
            View.Button(477,424,229,34,Title+" trusted project",_Start,Violet,White,True,Tip="Confirm build")
        Sheet(self,"Review   /   "+Title,730,472,_Draw)
