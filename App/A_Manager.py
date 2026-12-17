"""Studio dependency manager and project import review."""

import importlib
import os
from pathlib import Path
import shutil
import sys
import webbrowser

from App.A_Dependencies import Check_Updates, Core, Diagnostic_Lines, Groups, Installed, Newer, Package_Name, Ready, Require_Package, System_Tools
from App.A_Delivery import Review_Actions
from Lib.L_Imports import Distributions, Import_Marks, Packages
from Lib.L_Preview import Temporary_Root
from Lib.L_Project import Project_Sources
from Lib.L_Version import Version
from UI.X_Mesa import Background

class Manager_Mixin:
    def _Open_Settings(self):
        from App.A_Settings import Settings_Window
        if isinstance(self._Dialog,Settings_Window):
            return self._Dialog._Dismiss()
        self._Close_Dialog()
        Settings_Window(self)

    def _Manager_Commands(self):
        return [
            ("Settings","Designer, project, tools and shortcuts",self._Open_Settings),
            ("Tools & Dependencies","Scene, build tools, compilers and packages",self._Manager),
            ("Application settings","Title, icon, startup and window behavior",self._Application_Settings),
            ("Build application","Package, compile and optimize",self._Build_Menu),
            ("Resolve imports","Missing modules and Python environment",self._Missing_Imports),
            ("Check for updates","Compare installed versions with PyPI",self._Check_Updates),
            ("System diagnostics","Review, copy or save a report",self._Diagnostics),
            ("Keyboard shortcuts","Search key combinations",self._Shortcuts_Menu),
            ("Report a bug","Review a diagnostic report before sharing",self._Diagnostics),
            ("Run Bandit","Review Python source in a saved project",self._Bandit),
            ("Cancel tool or build","Stop the running command",self._Cancel_Job),
        ]

    def _Bandit(self):
        self._Require_Tool_Host()
        if not Ready(Groups["Bandit"][0]):
            return self._Pip(Groups["Bandit"])
        Folder = self._Directory()
        Files = [Folder/"Main.py",*[Folder/Name for Name in ("Screens","Components","Scripts") if (Folder/Name).is_dir()]]
        self._Job([sys.executable,"-I","-m","bandit","-r",*map(str,Files)],Temporary_Root)

    def _Require_Tool_Host(self):
        if self._Backend=="WB" and os.environ.get("GLUONIX_ALLOW_TERMINAL")!="1":
            raise PermissionError("Run from Native Designer or enable GLUONIX_ALLOW_TERMINAL=1 on a trusted local web host.")

    def _Refresh_Imports(self):
        importlib.invalidate_caches()
        Distributions.cache_clear()
        self._Last_Mark = self._Import_Key = self._Scene_Ready = None
        self._Queue_Marks()
        if getattr(self,"_Palette",None):
            self._Filter_Tools()
        self._Log("Refreshed import checks. Restart Designer after changing loaded packages.")

    def _Import_Marks(self, Text):
        if not self._Preferences.get("check_imports",True):
            return []
        Folder = self._Path.parent if self._Path else self._Folder
        Ignored = self._Preferences.get("ignored_imports",{}).get(str(Folder),[])
        Local = {Path(Item["name"]).stem for Item in self._Document.get("scripts",[])}
        return Import_Marks(Text,Folder,self._Interpreter(),Ignored=Ignored,Local=Local)

    def _Missing_Imports(self):
        self._Sync_Code()
        self._Refresh_Imports()
        Folder = self._Path.parent if self._Path else self._Folder
        def _Ignore(Name=None):
            Values = self._Preferences.setdefault("ignored_imports",{}).setdefault(str(Folder),[])
            Values.clear() if Name is None else Values.append(Name)
            self._Remember_Workspace()
            self._Missing_Imports()
        def _Options(Name,File,Row):
            Suggested = Packages.get(Name.split(".")[0],"")
            def _Install(Value):
                self._Pip([Require_Package(Value)],self._Interpreter())
            Review_Actions(self,Name,"Import in "+File+"   /   Line "+str(Row),[
                ("Go to import",File+"  ·  "+str(Row),lambda:self._Jump(File,Row)),
                ("Review package",Suggested or "Enter a verified distribution name",lambda:self._Ask("Package on PyPI",Suggested,_Install,
                 "Check publisher and spelling. Import and distribution names can differ.","Review install")),
                ("Select interpreter",self._Interpreter(),self._Environment),
                ("Ignore in this project",Name,lambda:_Ignore(Name))],self._Missing_Imports)
        Rows = []
        for File,Item in Project_Sources(self._Document).items():
            for Row,Message,Start,End,Level,Name in self._Import_Marks(Item["code"]):
                Rows.append((Message,File+"  ·  "+str(Row),lambda N=Name,F=File,R=Row:_Options(N,F,R)))
        if not Rows:
            Rows.append(("No unresolved imports" if self._Preferences.get("check_imports",True) else "Import checks disabled","Static analysis",None))
        Review_Actions(self,"Import checks","Review the imports in this project without executing its code.",Rows+[("Python environment",self._Interpreter(),self._Environment),
                   ("Reset ignored imports","This project",_Ignore),("Preferences","Configure checks",self._Feature_Settings)])

    def _Pip(self, Values, Python=None, Operation="install", Offline=None):
        self._Require_Tool_Host()
        Python = Python or sys.executable
        Values = [Require_Package(Value) for Value in dict.fromkeys(Values)]
        if not Values:
            return self._Log("All selected requirements are already installed.")
        if any(Value.lower().startswith("pyceler") for Value in Values) and sys.version_info<(3,11):
            raise ValueError("PyCeler requires Python 3.11 or later.")
        Commands = {"install":["install"],"upgrade":["install","--upgrade"],"repair":["install","--force-reinstall"],
                    "remove":["uninstall","-y"]}
        Options = Commands[Operation]
        if Offline:
            Wheelhouse = Path(Offline).expanduser().resolve(strict=True)
            if not Wheelhouse.is_dir():
                raise ValueError("Choose a wheel folder.")
            Options += ["--no-index","--find-links",str(Wheelhouse)]
        Arguments = [Python,"-I","-m","pip","--disable-pip-version-check",*Options,*Values]
        def _Confirm():
            self._Job(Arguments,Temporary_Root,self._Refresh_Imports)
        from App.A_Delivery import Sheet
        from App.A_Panel import White, Pale, Violet, Muted
        Page = 0
        def _Page(Step):
            nonlocal Page
            Page += Step
            View.Redraw()
        def _Start():
            self._Close_Dialog()
            self._Guard(_Confirm)
        def _Draw(View):
            View.Text(24,82,Python,Limit=652)
            View.Text(24,111,str(Offline or "Configured pip index"),Muted,12,Limit=652)
            for Index,Requirement in enumerate(Values[Page*7:Page*7+7]):
                View.Text(32,151+Index*28,Requirement,Size=13,Bold=True,Limit=620)
            if Page:
                View.Button(24,344,109,30,"Previous",lambda:_Page(-1),Pale)
            if len(Values)>(Page+1)*7:
                View.Button(142,344,109,30,"Next",lambda:_Page(1),Pale)
            View.Text(24,397,"This changes the selected Python environment. Package setup may execute code.","#905809",12)
            View.Button(24,437,108,34,"Cancel",self._Manager,Pale)
            View.Button(473,437,203,34,"Confirm "+Operation,_Start,Violet,White,True)
        View = Sheet(self,Operation.capitalize()+" Python packages   /   "+str(len(Values)),700,485,_Draw)

    def _Scene_Available(self):
        if getattr(self,"_Scene_Ready",None) is None:
            Group = "Web Scene" if self._Backend=="WB" else "Native Scene"
            self._Scene_Ready = all(Ready(Name) for Name in Groups[Group])
        return self._Scene_Ready

    def _Manager(self, Section=None):
        Selected = getattr(self,"_Selected_Tools",set())
        self._Selected_Tools = Selected
        def _Toggle(Group):
            Selected.symmetric_difference_update([Group])
            self._Manager(Section)
        def _Install():
            self._Pip([Value for Group in sorted(Selected) for Value in Groups[Group] if not Ready(Value)])
        from App.A_Delivery import Sheet, Switch
        from App.A_Panel import White, Pale, Violet, Muted, Stroke
        Status = {}
        for Name,Values in Groups.items():
            Missing = [Package_Name(Value) for Value in Values if not Ready(Value)]
            Status[Name] = "Needs "+", ".join(Missing) if Missing else "Installed"
        def _Draw(View):
            View.Text(24,80,"Designer Python",Muted,12)
            View.Text(150,80,sys.version.split()[0]+"   /   Review the interpreter and packages before installing.",Size=12,Limit=594)
            for Index,(Name,Detail) in enumerate(Status.items()):
                X,Y = 20+Index%2*378,102+Index//2*54
                Switch(View,X,Y,355,Name,Name in Selected,lambda N=Name:_Toggle(N))
                View.Text(X+5,Y+40,Detail,"#096C5A" if Detail=="Installed" else Muted,11,Limit=344)
            View.Line(24,378,756,378,Stroke)
            Links = (("Individual packages",self._Packages),("System build tools",self._System_Setup),
                     ("Graphics manager",self._Graphics_Manager),("Resolve imports",self._Missing_Imports),
                     ("Preferences",self._Feature_Settings),("Updates",self._Check_Updates),("Diagnostics",self._Diagnostics))
            for Index,(Label,Action) in enumerate(Links):
                View.Button(24+Index%4*184,388+Index//4*35,178,30,Label,Action,Pale,Violet,Size=12)
            View.Button(24,View._Canvas_Height-48,116,33,"Done",self._Close_Dialog,Pale)
            View.Button(530,View._Canvas_Height-48,226,33,"Install selected  ·  "+str(len(Selected)),_Install if Selected else None,
                        Violet if Selected else Pale,White,True)
        Sheet(self,"Tools & Dependencies",780,527,_Draw,Section=Section)

    def _Packages(self):
        def _Package(Value):
            Name = Package_Name(Value)
            Rows = [("Install or update",Value,lambda:self._Pip([Value],Operation="upgrade")),
                    ("Repair",Value,lambda:self._Pip([Value],Operation="repair")),
                    ("Offline install","Use a trusted local wheel folder",lambda:self._Ask("Offline wheels","",
                     lambda Folder:self._Pip([Value],Offline=Folder),"Folder containing this package and dependencies"))]
            Users = [Group for Group,Values in Groups.items() if Value in Values]
            if Users and Ready(Value) and Name!="setuptools":
                Rows.append(("Remove  ·  affects "+", ".join(Users),"May affect other installed applications",lambda:self._Pip([Name],Operation="remove")))
            Review_Actions(self,Name,"Installed version   /   "+(Installed(Name) or "Not installed"),Rows,self._Packages)
        Items = list(dict.fromkeys(Value for Values in Groups.values() for Value in Values))
        Review_Actions(self,"Individual packages",sys.executable,[(Name,Installed(Name) or "Not installed",lambda V=Name:_Package(V))
                       for Name in Items]+[(Name,Installed(Name) or "Check environment",None) for Name in Core],self._Manager)

    def _System_Setup(self):
        def _Setup(Detail):
            Arguments = Detail.removeprefix("sudo ").split()
            Rows = [("Copy command",Detail,lambda:self._Git_Copy(Detail))]
            if Arguments[0] in ("apt","dnf","pacman","apk") and shutil.which("pkexec") and shutil.which(Arguments[0]):
                def _Install():
                    Manager = shutil.which(Arguments[0])
                    Flags = {"apt":["-y"],"dnf":["-y"],"pacman":["--noconfirm"],"apk":[]}
                    self._Job([shutil.which("pkexec"),Manager,*Arguments[1:],*Flags[Arguments[0]]],Temporary_Root)
                Rows.append(("Authorize system install",Detail,_Install))
            self._Menu("System package manager",Rows,"","Review")
        Rows = [(Name,Detail,(lambda Link=Url:webbrowser.open(Link)) if Url else (lambda Text=Detail:_Setup(Text)))
                for Name,Detail,Url in System_Tools()]
        Rows.extend([(Name,shutil.which(Name) or "Not on PATH",None) for Name in ("gcc","clang","cl","make","git","gh")])
        Review_Actions(self,"System build tools","Open the vendor site or review a setup command.",Rows,self._Manager)

    def _Feature_Options(self):
        return (("check_imports","Underline unresolved imports",True),("hide_scene","Hide unavailable Scene",False),
                ("updates","Check PyPI at startup",False),("poll_git","Background Git refresh",True))

    def _Set_Feature(self, Key, Value):
        self._Preferences[Key] = Value
        self._Remember_Workspace()
        self._Refresh_Imports()

    def _Feature_Settings(self):
        def _Set(Key,Value):
            self._Set_Feature(Key,Value)
            self._Feature_Settings()
        from App.A_Delivery import Sheet, Switch
        from App.A_Panel import White, Pale, Violet
        def _Draw(View):
            for Index,(Key,Title,Default) in enumerate(self._Feature_Options()):
                Value = self._Preferences.get(Key,Default)
                Switch(View,20,77+Index*43,474,Title,Value,lambda K=Key,V=Value:_Set(K,not V))
            View.Button(24,267,212,33,"Workspace presets",self._Presets,Pale,Violet)
            View.Button(246,267,212,33,"Reset panel sizes",self._Reset_Docks,Pale,Violet)
            View.Button(358,334,132,34,"Done",self._Close_Dialog,Violet,White,True)
        Sheet(self,"Designer preferences",514,382,_Draw)

    def _Check_Updates(self, Automatic=False, All=False):
        Names = ["GluonixDesigner","Gluonix"]
        if All:
            Names.extend(dict.fromkeys(Package_Name(Item) for Items in Groups.values() for Item in Items if Installed(Item)))
        if not Automatic:
            self._Log("Checking PyPI…")
        Task = self._Activities.Start("Package updates","Checking PyPI") if not Automatic else None
        def _Finish(Results,Error):
            if Task:
                Task.Finish(Error)
            if Error:
                return self._Log(Error)
            Latest = Results["GluonixDesigner"]
            Matching = Latest==Results["Gluonix"] and Newer(Version,Latest)
            if Automatic:
                if Matching:
                    self._Log("Gluonix "+Latest+" is available. Choose Check for updates in Studio.")
                return
            Rows = []
            if Matching:
                Rows.append(("Review matching update",Latest,lambda:self._Pip(["Gluonix=="+Latest,"GluonixDesigner=="+Latest],Operation="upgrade")))
            for Name,Remote in Results.items():
                Local = Version if Name in ("Gluonix","GluonixDesigner") else Installed(Name)
                Rows.append((Name,"Current "+Local+"  ·  PyPI "+Remote,None))
            Rows.extend([("Check optional packages","Query installed add-ons",lambda:self._Check_Updates(All=True)),
                         ("Manage packages","Review updates",self._Packages)])
            Review_Actions(self,"Package updates","Compare installed versions with PyPI.",Rows,self._Manager)
        Background(self._Root,lambda:Check_Updates(Names),_Finish)

    def _Diagnostics(self):
        Lines = Diagnostic_Lines(Version)
        Lines.append("Backend   "+self._Backend)
        Lines.append("Free space   "+str(shutil.disk_usage(self._Folder).free//(1024**2))+" MiB")
        Text = "\n".join(Lines)
        def _Save():
            Temporary_Root.mkdir(parents=True,exist_ok=True)
            import tempfile
            with tempfile.NamedTemporaryFile(mode="w",dir=Temporary_Root,prefix="Diagnostics-",suffix=".txt",delete=False,encoding="utf8") as Report:
                Report.write(Text)
            self._Log("Saved "+Report.name)
        from App.A_Delivery import Sheet
        from App.A_Panel import White, Pale, Ink, Violet, Muted
        Page = 0
        def _Step(Step):
            nonlocal Page
            Page += Step
            View.Redraw()
        def _Draw(View):
            View.Text(24,80,"Local system and installed tools. The report excludes paths, credentials and project code.",Muted,12)
            for Index,Line in enumerate(Lines[Page*20:Page*20+20]):
                X,Y = 24+Index//10*355,103+Index%10*27
                if Index%2==0:
                    View.Draw_Box(X,Y,340,27,Pale,3)
                View.Text(X+7,Y+14,Line,Ink,12,Limit=330)
            if Page:
                View.Button(24,389,96,31,"Previous",lambda:_Step(-1),Pale)
            if len(Lines)>(Page+1)*20:
                View.Button(127,389,84,31,"Next",lambda:_Step(1),Pale)
            View.Button(385,389,155,31,"Graphics manager",self._Graphics_Manager,Pale,Violet)
            View.Button(552,389,164,31,"Open issue tracker",lambda:webbrowser.open("https://github.com/nucleonautomation/Gluonix/issues/new"),Pale,Violet)
            View.Button(24,451,104,34,"Close",self._Close_Dialog,Pale)
            View.Button(402,451,150,34,"Save report",_Save,Pale,Violet)
            View.Button(565,451,151,34,"Copy report",lambda:self._Git_Copy(Text),Violet,White,True)
        View = Sheet(self,"System diagnostics",740,499,_Draw)

    def _Shortcut_Rows(self):
        Rows = [(Name,Keys,Action) for Name,Keys,Action in self._Python_Actions()+self._Process_Commands()+self._Arrange_Actions()
                if any(Key in Keys for Key in ("Ctrl","Shift","Alt","F2","F9","F12"))]
        return Rows+[("Search commands","Ctrl+Shift+P",self._Studio),("Project Explorer","Ctrl+P",self._Explorer)]

    def _Shortcuts_Menu(self):
        self._Menu("Keyboard shortcuts",self._Shortcut_Rows(),"","Report")
