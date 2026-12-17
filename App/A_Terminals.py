"""Bottom panel and per-project shell sessions, independent of view lifetimes."""

import os
from pathlib import Path
from types import SimpleNamespace

import UI
from App.A_Panel import Ink, Muted, Pale, Tint, Violet
from UI.X_Shell import Shells, Session

def _Elevate(Name):
    if os.name!="nt" or Name not in ("Command Prompt","Windows PowerShell"):
        raise ValueError("Select a Windows system shell.")
    import ctypes
    # Launch a clean, separate console. Never feed it project paths, startup files or commands.
    System = Path(os.environ["SystemRoot"])/"System32"
    Command = Name=="Command Prompt"
    File = System/("cmd.exe" if Command else "WindowsPowerShell/v1.0/powershell.exe")
    Launch = ctypes.windll.shell32.ShellExecuteW
    Launch.restype = ctypes.c_ssize_t
    if Launch(None,"runas",str(File),"/D" if Command else "-NoProfile",str(System),1)<=32:
        raise OSError("Administrator terminal cancelled or unavailable.")

from App.A_Workbench import Workbench, Panels

class Terminals_Mixin(Workbench):
    def _Prepare_Console(self):
        self._Sessions = []
        self._Shell_Owner = object()
        self._Terminal_Views = []
        self._Terminal_Lines = []
        self._Console_Project = None
        self._Panel_Maximum = False
        self._Panel_Previous = 226
        self._Polling_Shells = False
        self._Prepare_Git()

    def _Panel_Size(self, Mode):
        if Mode=="Maximize":
            self._Panel_Maximum = not self._Panel_Maximum
            if not self._Docks.get("bottom",1):
                self._Docks["bottom"] = self._Panel_Previous
        else:
            if self._Output_Height:
                self._Panel_Previous = self._Docks.get("bottom",self._Output_Height) or 226
            self._Panel_Maximum = False
            self._Docks["bottom"] = 0 if self._Output_Height else self._Panel_Previous
        self._Reflow()

    def _Panel_Tab(self, Name):
        self._Console_Tab = Name
        if not self._Output_Height or Name in ("Terminal","Git","Search",*Panels) and self._Output_Height<148:
            self._Docks["bottom"] = max(205,self._Panel_Previous)
            self._Reflow(Resize=True)
            self._Mount_Console()
        else:
            self._Mount_Console()
            self._Output.Redraw()

    def _Console_Tools(self, View):
        Width = View._Canvas_Width
        Narrow = Width<570
        Actions = [("Output",self._Show_Output),("Problems",lambda:self._Open_Panel("Problems")),("Debug",lambda:self._Open_Panel("Debug")),
                   ("Terminal",self._Terminal),("Git",self._Git),("Search",self._Find_Project)]
        if Width>=730:
            Actions.extend((Name,lambda Key=Name:self._Open_Panel(Key)) for Name in ("Tests","Tasks","Profiler"))
        More = self._Console_Tab in Panels and self._Console_Tab not in [Item[0] for Item in Actions]
        Reserve = 224 if More else 210 if not Narrow else 152
        Step = max(22,min(78,(Width-Reserve)//len(Actions)))
        for Index,(Label,Action) in enumerate(Actions):
            Active = Label==self._Console_Tab
            View.Button(4+Step*Index,4,Step-2,23,Label if Step>=60 else Label[:3],lambda A=Action:self._Guard(A),
                        Tint if Active else Pale,Violet if Active else Ink,Active,Size=12,Tip=Label)
        View.Button(4+Step*len(Actions),4,96 if More else 27,23,self._Console_Tab+"  ···" if More else "···",
                    self._More_Panels,Tint if More else Pale,Violet,True,Size=11,Tip="All panels")
        View.Button(Width-57,4,25,23,"↙" if self._Panel_Maximum else "□",lambda:self._Panel_Size("Maximize"),Pale,Tip="Restore" if self._Panel_Maximum else "Maximize")
        View.Button(Width-29,4,25,23,"×",lambda:self._Panel_Size("Toggle"),Pale,Tip="Hide panel  Ctrl+J")
        if self._Console_Tab=="Output":
            View.Button(Width-116,4,55,23,"Clear",self._Clear_Log,Foreground=Muted,Size=12)
            if not Narrow:
                View.Button(Width-175,4,56,23,"Input",self._Preview_Input,Pale,Size=12,Tip="Send input to preview")
        elif self._Console_Tab in Panels:
            View.Button(Width-117,4,56,23,"Float",lambda:self._Add_Group(self._Console_Tab,Floating=True),Pale,Violet,Size=12)
            self._Draw_List(View,self._Console_Tab)
        elif self._Console_Tab=="Terminal":
            self._Draw_Terminals(View)
        elif self._Console_Tab=="Git":
            self._Draw_Git(View)

    def _Project_Shells(self):
        return [Item for Item in self._Sessions if Item._Owner is self._Shell_Owner]

    def _Active_Shell(self):
        return next(iter(self._Project_Shells()),None)

    def _Terminal(self):
        self._Panel_Tab("Terminal")
        if not self._Active_Shell() and self._Terminal_Allowed():
            self._Shell_Menu()

    def _Terminal_Allowed(self):
        return self._Backend=="TK" or os.environ.get("GLUONIX_ALLOW_TERMINAL")=="1"

    def _Terminal_Directory(self):
        return self._Directory() if self._Path else self._Folder.resolve()

    def _Shell_Menu(self):
        Options = Shells()
        Rows = [(Name,File,lambda N=Name:self._Start_Terminal(N)) for Name,File in Options.items()]
        Other = [("Custom executable","Absolute path",lambda:self._Ask("Shell executable","",self._Start_Terminal)),
                 ("Default shell",self._Preferences.get("shell","System default"),self._Default_Shell)]
        if self._Backend=="TK" and os.name=="nt":
            Other += [(Name+" (Administrator)","Separate window • Windows approval",lambda N=Name:_Elevate(N))
                     for Name in ("Command Prompt","Windows PowerShell")]
        self._Menu("New terminal",Rows,"Working folder   ·   "+str(self._Terminal_Directory()),"Cards",None,
                   [("Installed shells",Rows),("Custom and default shells",Other)])

    def _Set_Default_Shell(self, Name):
        self._Preferences["shell"] = Name
        self._Remember_Workspace()

    def _Default_Shell(self):
        self._Menu("Default shell",[(Name,File,lambda N=Name:self._Set_Default_Shell(N)) for Name,File in Shells().items()],
                   "Current shell   ·   "+self._Preferences.get("shell","System default"),"Cards")

    def _Start_Terminal(self, Name=None, Split=False, Directory=None, Debug_Test=None):
        if not self._Terminal_Allowed():
            raise PermissionError("Web terminal disabled. Start the trusted host with GLUONIX_ALLOW_TERMINAL=1.")
        if Directory is None:
            Directory = self._Terminal_Directory()
            if not self._Path:
                Directory.mkdir(parents=True,exist_ok=True)
        Options = Shells()
        Name = Name or self._Preferences.get("shell") or next(iter(Options))
        Environment = dict(os.environ)
        Environment["PATH"] = str(Path(self._Interpreter()).parent)+os.pathsep+Environment["PATH"]
        Connection = Session(self._Interpreter() if Name=="Python" else Name,Directory,Environment=Environment)
        if Debug_Test:
            if Name!="Python":
                raise ValueError("Choose the Python test debugger.")
            Connection._Arguments.extend(Debug_Test)
            Name = "Pdb"
        Connection.Start()
        Previous = self._Active_Shell()
        Item = SimpleNamespace(_Owner=self._Shell_Owner,_Name=Path(Name).name,_Shell=Connection,_Partner=Previous if Split else None)
        self._Sessions.insert(0,Item)
        try:
            self._Panel_Tab("Terminal")
        except Exception:
            self._Sessions.remove(Item)
            Connection.Stop()
            raise
        if not self._Polling_Shells:
            self._Poll_Shells()

    def _Poll_Shells(self):
        self._Polling_Shells = bool(self._Sessions)
        if not self._Polling_Shells:
            return
        for Item in self._Sessions:
            Connection = Item._Shell
            if Connection.Poll():
                if Item is self._Active_Shell():
                    self._Terminal_Lines = Connection.Lines()
                    self._Refresh_Tools()
                for View in self._Terminal_Views:
                    if View._Widget and View._Session is Connection:
                        View._Widget.Refresh(False)
            Running = Connection.Running()
            if Running!=getattr(Item,"_Running",True):
                Item._Running = Running
                self._Output.Redraw()
                if not Running:
                    self._Log(Item._Name+" exited.")
        self._Root.After(55,self._Poll_Shells)

    def _Terminal_Send(self, Value):
        Item = self._Active_Shell()
        if not Item or not Item._Shell.Running():
            return self._Log("Start a terminal for this project first.")
        if "\r" in Value or "\n" in Value:
            return self._Log("Send one line at a time.")
        Item._Shell.Write(Value+"\r")

    def _Stop_Terminal(self):
        Item = self._Active_Shell()
        if Item:
            self._Sessions.remove(Item)
            for Other in self._Sessions:
                if Other._Partner is Item:
                    Other._Partner = None
            Item._Shell.Stop()
            self._Mount_Console()
            self._Output.Redraw()

    def _Close_Shells(self, Owner=None):
        for Item in self._Sessions[:]:
            if Owner is None or Owner is Item._Owner:
                self._Sessions.remove(Item)
                Item._Shell.Stop()

    def _Select_Shell(self, Item):
        self._Sessions.remove(Item)
        self._Sessions.insert(0,Item)
        self._Panel_Tab("Terminal")

    def _Session_Menu(self):
        Active = self._Active_Shell()
        def _Clear():
            # Studio can open this menu while the terminal views are unmounted.
            if not self._Terminal_Views:
                self._Select_Shell(Active)
            if not self._Terminal_Views:
                raise ValueError("Expand the terminal panel to clear the screen.")
            self._Terminal_Views[0].Clear()
            self._Terminal_Lines = Active._Shell.Lines()
            self._Refresh_Tools()
        def _Rename(Text):
            if not Text.strip():
                raise ValueError("Enter a terminal name.")
            Active._Name = Text.strip()
            self._Output.Redraw()
        Rows = [(Item._Name,"Running" if Item._Shell.Running() else "Exited",lambda I=Item:self._Select_Shell(I))
                for Item in self._Project_Shells()]
        if Active:
            Rows.extend([("Rename",Active._Name,lambda:self._Ask("Rename terminal",Active._Name,_Rename)),
                         ("Interrupt","Ctrl+C",lambda:Active._Shell.Write("\x03")),
                         ("Clear screen",Active._Name,_Clear),
                         ("Stop terminal",Active._Name,self._Stop_Terminal)])
        Rows.append(("New terminal","Select shell",self._Shell_Menu))
        self._Menu("Terminal sessions",Rows,"","Cards")

    def _Draw_Terminals(self, View):
        Width = View._Canvas_Width
        Items = self._Project_Shells()
        if not Items and not self._Terminal_Allowed():
            View.Text(12,50,"Disabled on host. Start a trusted host with GLUONIX_ALLOW_TERMINAL=1.",Muted,12,Limit=Width-24)
            return
        for Index,(Label,Tip,Action) in enumerate([("+","New terminal",self._Start_Terminal),("  ▾","Choose shell",self._Shell_Menu),
                ("","Split terminal",lambda:self._Start_Terminal(Split=True)),("…","Sessions and actions",self._Session_Menu),
                ("×","Stop active terminal",self._Stop_Terminal)]):
            View.Button(Width-142+Index*28,31,26,23,Label,lambda A=Action:self._Guard(A),Pale,Tip=Tip,Icon="Split" if Index==2 else None)
        if not Items:
            View.Button(6,31,127,23,"Choose shell",self._Shell_Menu,Tint,Violet,Size=12)
            Message = "Choose a shell to start in "+str(self._Terminal_Directory())
            View.Text(12,80,Message,Muted,12,Limit=Width-24)
        for Index,Item in enumerate(Items[:max(1,(Width-150)//114)]):
            Label = ("● " if Item._Shell.Running() else "○ ")+Item._Name[:13]
            View.Button(5+Index*114,31,111,23,Label,lambda I=Item:self._Select_Shell(I),
                        Tint if not Index else Pale,Violet if not Index else Ink,Size=12,Tip=Item._Name)

    def _Mount_Results(self):
        if self._Console_Tab=="Search" and self._Output_Height:
            self._Results_Panel().Mount(self._Output,30,self._Canvas_Width,self._Output_Height-30)
        elif self._Results:
            self._Results.Unmount()

    def _Mount_Console(self):
        self._Mount_Results()
        for View in self._Terminal_Views:
            if View._Widget:
                View.Delete()
        self._Terminal_Views = []
        self._Console_Project = self._Shell_Owner
        Active = self._Active_Shell()
        self._Terminal_Lines = Active._Shell.Lines() if Active else []
        if self._Console_Tab!="Terminal" or not Active or self._Output_Height<85:
            return
        Items = [Active,Active._Partner] if Active._Partner else [Active]
        Width = self._Canvas_Width//len(Items)
        for Index,Item in enumerate(Items):
            View = UI.Terminal(self._Output,Left=Index*Width,Top=57,Width=Width-1,Height=self._Output_Height-57).Create()
            Item._Shell.Resize(*View._Dimensions(View._Widget.GetClientSize()))
            View._Attach(Item._Shell)
            self._Terminal_Views.append(View)
        self._Terminal_Views[0]._Widget.SetFocus()
