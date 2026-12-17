"""Designer files commands and event handlers."""

import hashlib
import shutil
import uuid
from copy import deepcopy
from pathlib import Path

from App.A_Panel import (
    Create_Entry,
    Ink,
    Muted,
    Pale,
    Panel,
    Violet,
    White,
)
from Lib.L_Legacy import Convert_Legacy, Inspect_Legacy
from Lib.L_Preview import Copy_Code_Assets, Export_Project
from Lib.L_Project import (
    Create_Project,
    History,
    Project_Filename,
    Project_Sources,
    Read_Project,
    Save_Project,
)
from Lib.L_Version import Version
from Lib.L_Source import Is_Source

from App.A_Locations import Locations_Mixin

class Files_Mixin(Locations_Mixin):
    def _Close_Dialog(self):
        self._Dismiss_Hints()
        if self._Dialog:
            self._Dialog.Delete()
            self._Dialog = self._Fold_Editor = None

    def _Prompt(self, Title, Action, Callback, Initial="", Options=None):
        if Action=="Save" and Title!="Save template to My library":
            return self._Location(Title,"Save",Initial,"project_folder",lambda Target:Callback(Target.name,Target.parent))
        self._Close_Dialog()
        self._Option_Page = 0
        def _Draw(Panel_View):
            Panel_View.Draw_Box(0, 0, Panel_View._Canvas_Width, Panel_View._Canvas_Height, White, 7, "#AEB9D3")
            Panel_View.Text(22, 27, Title, Ink, 17, True)
            Panel_View.Text(22, 55, "Project folder on this computer", Muted, 12)
            Panel_View.Text(22, 75, self._Template_Folder if Title=="Save template to My library" else self._Folder, Ink, 12, Limit=Panel_View._Canvas_Width - 40)
            if Options is not None:
                First = self._Pager(Panel_View, "_Option_Page", len(Options), 5, 14)
                for I, File_Path in enumerate(Options[First : First + 5]):
                    Y = 96+I*34
                    Box = (20,Y,Panel_View._Canvas_Width-40,30)
                    Hover = Panel_View.Choice(Box,File_Path,lambda Item=File_Path:Callback(Item))
                    Panel_View.Draw_Box(*Box,"#EFEEFF" if Panel_View._Choice==File_Path else Pale if Hover else White,5)
                    Label = "Recover "+Read_Project(File_Path)["title"] if File_Path.parent==self._Recovery_Dir else str(File_Path)
                    Panel_View.Text(27,Y+15,Label,Ink,12,Limit=Box[2]-10)
                if Panel_View._Choice:
                    Panel_View.Button(345,264,98,26,"Open",lambda:Callback(Panel_View._Choice),Violet,White,True)
                if not Options:
                    Panel_View.Text(22, 128, "No saved projects in this folder.", Muted)
            else:
                Panel_View.Button(
                    Panel_View._Canvas_Width - 126,
                    Panel_View._Canvas_Height - 50,
                    105,
                    32,
                    Action,
                    lambda: Callback(self._Prompt_Entry.Get()),
                    Violet,
                    White,
                    True,
                )
            Panel_View.Button(18, Panel_View._Canvas_Height - 50, 80, 32, "Cancel", self._Close_Dialog, Pale)
            if Action == "Save":
                Panel_View.Text(114, 179, "Python folder  /  Main.py", Muted, 12)
            if Action == "Open":
                Label = "Browse files" if self._Backend == "TK" else "Import folder"
                Panel_View.Button(109, 293, 156, 32, Label, lambda: self._Guard(self._Browse_Projects), Pale, Violet, True)
                Panel_View.Button(278, 293, 166, 32, "Import 7.x folder", self._Choose_Legacy, Violet, White, True)
            if Action == "New":
                Panel_View.Text(
                    21, Panel_View._Canvas_Height - 72, "Opens in a new project tab.", Muted, 12
                )
        Height = 343 if Options is not None else 213
        self._Dialog = Panel(self._Host, (self._Width - 465) // 2, (self._Height - Height) // 2, 465, Height, _Draw)
        if Options is not None:
            self._Dialog.Navigation(self._Close_Dialog)
        if Options is None:
            self._Prompt_Entry = Create_Entry(self._Dialog, 21, 96, 423, 36, Initial, "Project name")

    def _Reset(self, Document, File_Path=None, Backup=True):
        if Backup:
            self._Backup(Reschedule=False)
        self._Close_Dialog()
        self._Close_Code()
        if self._Results:
            self._Results.Unmount()
        self._Reset_Editor()
        self._Tree._Filter.Set("")
        self._Device = None
        self._Hidden, self._Locked = set(), set()
        self._Breakpoints, self._Warnings = {}, []
        self._Recovery = self._Recovery_Dir / (uuid.uuid4().hex + ".gluonix")
        self._Last_Backup = None
        self._Load_Preview_Target(File_Path)
        self._History = History(Document)
        self._Saved = deepcopy(Document) if File_Path else None
        self._Path = File_Path
        self._Screen_Views = {}
        if self._Console_Tab=="Search":
            self._Mount_Console()
        self._Switch(0, Remember=False)
        self._Prune_Groups()
        self._Remember_Workspace()
        self._Log("Opened " + Document["title"] + ".")
        if Document.get("migration"):
            State = "Legacy Python inactive." if any(Item["name"] == "Legacy_Source.py" for Item in Document.get("scripts", [])) else "Review before Run."
            self._Log(State + " See Code > Import_Notes.py.")

    def _New(self):
        if not self._Apply():
            return
        def _Create(Target):
            Document = dict(Create_Project(),title=Target.name)
            Save_Project(Document,Target/"Main.py")
            self._Add_Project(Document,Target/"Main.py")
        self._Location("New project","Create project","Untitled","project_folder",_Create)

    def _Import_Export(self, Document, File_Path):
        """Bring a generated project back into Designer without modifying the exported app."""
        Document.pop("external_code", None)
        Copy_Code_Assets(Document, File_Path.parent, self._Folder)
        for Page in Document["screens"] + Document.get("components", []):
            for Node in Page["nodes"]:
                Source_Folder = Node["props"].get("Path")
                if Source_Folder:
                    File = (File_Path.parent / Source_Folder).resolve()
                    if not File.is_relative_to(File_Path.parent.resolve()):
                        raise ValueError("Export asset is outside the app directory.")
                    self._Folder.mkdir(parents=True, exist_ok=True)
                    Destination = self._Folder / "Assets"
                    Destination.mkdir(exist_ok=True)
                    Key = hashlib.sha256(File.read_bytes()).hexdigest()[:24] + File.suffix
                    if not (Destination / Key).is_file():
                        shutil.copyfile(File, Destination / Key)
                    Node["props"]["Path"] = "Assets/" + Key
        return Document

    def _Browse_Projects(self):
        if self._Backend == "TK":
            Files = self._Root.File(Multiple=True, Accept="Gluonix projects|Main.py *.gluonix *.gluonix.json")
            for File in Files:
                self._Open_File(Path(File))
            return
        Location = self._Root.Folder()
        if not Location:
            return
        Folder = Path(Location)
        Files = self._Project_Files(Folder)
        if not Files:
            return self._Log("Choose a Python project folder containing Main.py and Screens.")
        for File in Files:
            Document = Read_Project(File)
            Identity = ("upload",File.parent.name,hashlib.sha256(repr(Document).encode()).hexdigest())
            if not self._Activate_Open_Project(Identity):
                self._Add_Project(self._Import_Export(Document,File),Origin=Identity)

    def _Project_Files(self, Folder):
        if Is_Source(Folder):
            return [Folder / "Main.py"]
        Sources = [Path_Name for Path_Name in Folder.glob("*/Main.py") if Is_Source(Path_Name)]
        return sorted([*Sources, *Folder.glob("*.gluonix"), *Folder.glob("*.gluonix.json")])

    def _Activate_Open_Project(self, Identity):
        for Index in range(len(self._Projects)):
            Tab = self._Project(Index)
            Match = Tab._Origin_File==Identity or Tab._Path and Tab._Path.resolve()==Identity
            if isinstance(Identity,tuple) and Tab._Path and Tab._Saved:
                Match = Match or Identity==("upload",Tab._Path.parent.name,hashlib.sha256(repr(Tab._Saved).encode()).hexdigest())
            if Identity and Match:
                self._Activate_Project(Index)
                return True
        return False

    def _Open_File(self, File_Path):
        File_Path = Path(File_Path).resolve()
        if File_Path.is_dir():
            File_Path = File_Path/"Main.py"
        for Index in range(len(self._Projects)):
            Tab = self._Project(Index)
            if Tab._Path and Tab._Path.resolve() == File_Path.resolve():
                if self._Activate_Project(Index) and self._Apply():
                    if not self._Project_Dirty(Index) and Read_Project(File_Path) != self._Saved:
                        self._Reset(Read_Project(File_Path), File_Path)
                    else:
                        self._Log("Already open. Kept the current edits.")
                return
        if self._Activate_Open_Project(File_Path):
            return
        Document = Read_Project(File_Path)
        from App.A_Recovery import Restore
        State = Restore(File_Path,Document) if File_Path.parent==self._Recovery_Dir else None
        if File_Path.parent == self._Recovery_Dir and Document.get("recovery_source"):
            Source = Path(Document.pop("recovery_source"))
            self._Add_Project(self._Import_Export(Document, Source))
            self._Log("Recovered a copy. Save under a new name to keep your edits.")
        elif Document.get("external_code") or File_Path.parent.parent == self._Folder / "Exports":
            self._Add_Project(self._Import_Export(Document,File_Path),Origin=File_Path)
            self._Log("Imported a copy. Save under a new name to keep your edits.")
        else:
            self._Add_Project(Document, None if File_Path.parent == self._Recovery_Dir else File_Path)

        if State:
            self._Recovered_State(State)

    def _Choose_Legacy(self):
        def _Choose():
            Folder = self._Root.Folder()
            if Folder:
                Screen = self._Root.Screen()
                Reference = Screen["Width"] or 1920, Screen["Height"] or 1080
                self._Import_Legacy(Inspect_Legacy(Folder, Reference))
        self._Guard(_Choose)

    def _Import_Legacy(self, Design):
        self._Close_Dialog()
        Width, Height = Design.Size
        Title = Design.Displays[0].get("Title") or Design.Folder.name
        Type = "Runtime" if Design.Script else "Design"
        def _Use_Screen():
            Width_Entry.Set(str(Design.Reference[0]))
            Height_Entry.Set(str(Design.Reference[1]))
        def _Convert():
            try:
                Size = (int(Width_Entry.Get()), int(Height_Entry.Get()))
            except ValueError:
                self._Log("Enter a width and height in whole pixels.")
                return
            self._Open_File(Convert_Legacy(Design, self._Folder, Size))
        def _Draw(View):
            View.Draw_Box(0, 0, 500, 330, White, 9, "#B5C0D6")
            View.Text(24, 30, "Import Gluonix 7.x", Ink, 19, True)
            View.Button(334, 19, 142, 28, "Use this screen", _Use_Screen, Pale, Violet, True)
            View.Text(24, 67, Title, Violet, 15, True, Limit=452)
            View.Text(24, 92, f"{Type}    /    {len(Design.Rows)} controls    /    {Width} × {Height} px", Muted, 13)
            View.Text(24, 131, "Target width (px)", Ink, 13, True)
            View.Text(262, 131, "Target height (px)", Ink, 13, True)
            View.Text(24, 211, "Positions and sizes scale to the new screen.", Ink, 13)
            View.Text(24, 233, "The original stays intact. Review imported code before Run.", Muted, 12)
            View.Button(23, 275, 94, 34, "Cancel", self._Close_Dialog, Pale)
            View.Button(295, 275, 181, 34, "Create editable copy", lambda: self._Guard(_Convert), Violet, White, True)
        self._Dialog = Panel(self._Host, (self._Width - 500) // 2, (self._Height - 330) // 2, 500, 330, _Draw)
        Width_Entry = Create_Entry(self._Dialog, 24, 149, 214, 36, str(Width), "Target width")
        Height_Entry = Create_Entry(self._Dialog, 262, 149, 214, 36, str(Height), "Target height")

    def _Open(self):
        if not self._Apply():
            return
        Drafts = sorted(
            self._Recovery_Dir.glob("*.gluonix"), key=lambda Draft: Draft.stat().st_mtime, reverse=True
        )
        Open_Drafts = {self._Project(Index)._Recovery for Index in range(len(self._Projects))}
        Files = self._Project_Files(self._Folder)
        for Recent in self._Preferences.get("recent",[]):
            File = Path(Recent)
            if File not in Files and File.is_file() and (self._Backend=="TK" or File.resolve().is_relative_to(self._Folder.resolve())):
                Files.append(File)
        self._Prompt(
            "Open project",
            "Open",
            lambda File_Path: self._Guard(lambda: self._Open_File(File_Path)),
            Options=Files
            + sorted(self._Folder.glob("Exports/*/Main.py"))
            + [Draft for Draft in Drafts if Draft not in Open_Drafts],
        )

    def _Save(self, As_Copy=False, Automatic=False, Agent=False):
        if self._Path in self._Auto_Jobs and not As_Copy:
            return self._Log("An automatic save is completing. Newer edits remain unsaved.")
        if not self._Apply():
            return
        if self._Preferences.get("format_save") and self._Code:
            from App.A_Development import Format_Code
            try:
                self._Apply_Buffers({self._Active_File:Format_Code(self._Code.Get())})
            except Exception as Error:
                self._Log("Format skipped   "+str(Error))
        if self._Preferences.get("trim_save") and self._Code:
            from App.A_Transforms import Trim
            self._Apply_Buffers({self._Active_File:Trim(self._Code.Get())})
        def _Write(Name, Location=None):
            try:
                New = As_Copy or not self._Path
                Base = Location or self._Folder
                if self._Document.get("options",{}).get("template_editor"):
                    from Lib.L_Template_Library import Require_Panel
                    Require_Panel(self._Document)
                    Base = self._Template_Folder
                File_Path = Base / Path(Project_Filename(Name)).stem / "Main.py" if New else self._Path
                Document = deepcopy(self._Document)
                Document["title"] = Name.strip()
                Document["designer"] = Version
                if self._Path and not As_Copy and Read_Project(File_Path) != self._Saved:
                    raise ValueError("Project changed on disk. Reopen it before saving.")
                Resources = self._Path.parent if self._Path else self._Folder
                if not New:
                    self._Checkpoint(self._Saved)
                Save_Project(Document, File_Path, not New, Resources if New else None)
                self._Path = File_Path
                if New:
                    self._Store_Preview_Target()
                self._Mount_Console()
                self._Origin_File = None
                self._History.Accept_Save(Document)
                self._Saved = deepcopy(Document)
                self._Sync_Title()
                self._Clear_Recovery(self._Recovery)
                self._Last_Backup = None
                self._Close_Dialog()
                self._Top.Redraw()
                if self._File_Tabs:
                    self._File_Tabs.Redraw()
                self._Log("Saved " + str(File_Path))
                if self._Template_Mode:
                    self._Read_Library()
                    self._Palette.Redraw()
                self._Remember_Workspace()
                self._Mark_Editor()
                if not Agent and not Automatic and self._Live and self._Runner.Running() and self._Running_Tab == self._Recovery:
                    self._Runner.Stop()
                    self._Run()
                return True
            except FileExistsError:
                if Location:
                    raise
                self._Log("Already exists. Choose a different name.")
            except Exception as Error:
                if Location:
                    raise
                self._Log(Error)
        if Agent and not self._Path:
            return _Write(self._Document["title"], self._Folder)
        if self._Path and not As_Copy:
            return _Write(self._Document["title"])
        else:
            Caption = "Save template to My library" if self._Document.get("options",{}).get("template_editor") else ("Save project as" if As_Copy else "Save project")
            self._Prompt(Caption, "Save", _Write, self._Document["title"])

    def _Export(self):
        if self._Apply():
            def _Make(Target, Include_Runtime, Targets, Finish):
                import tempfile
                from UI import X_Mesa as Mesa
                from Lib.L_Preview import Temporary_Root
                Document, File, Folder = deepcopy(self._Document), self._Path, self._Folder
                History = self._History
                Download = self._Backend=="WB"
                Task = self._Export_Task = self._Activities.Start("Export application","Preparing files",True)
                def _Work():
                    Destination = Export_Project(Document,File,Folder,Target,Include_Runtime,Targets,Report=Task.Report)
                    if not Download:
                        return Destination,None,None
                    Task.Report("Creating download",Destination.name+".zip")
                    Temporary_Root.mkdir(exist_ok=True,parents=True)
                    Temporary = tempfile.TemporaryDirectory(dir=Temporary_Root)
                    try:
                        Archive = shutil.make_archive(str(Path(Temporary.name)/"Bundle"),"zip",Destination)
                    except Exception as Error:
                        Temporary.cleanup()
                        raise RuntimeError(f"Export saved at {Destination}. Archive failed. {Error}") from Error
                    return Destination,Temporary,Archive
                def _Done(Result, Error):
                    if not Error:
                        Destination,Temporary,Archive = Result
                        for Index in range(len(self._Projects)):
                            Tab = self._Project(Index)
                            if Tab._History is History:
                                Tab._Last_Export = Destination
                        try:
                            if Archive:
                                self._Root.Download(Archive,Destination.name+".zip")
                            self._Log("Exported "+str(Destination))
                        except Exception as Problem:
                            Error = f"Export saved at {Destination}. Download failed. {Problem}"
                        finally:
                            if Temporary:
                                Temporary.cleanup()
                    Task.Finish(Error)
                    Finish(Error)
                Mesa.Background(self._Root,_Work,_Done)
            self._Location("Export application","Export and download" if self._Backend=="WB" else "Export",
                           self._Document["title"],"export_folder",_Make)

    @property
    def _Target(self):
        return self._Preview_Target or self._Document.get("options",{}).get("window",{}).get("backend",self._Backend)

    def _Target_Label(self):
        return "Native" if self._Target=="TK" else "Web app"

    def _Load_Preview_Target(self, File_Path):
        Value = self._Preferences.get("preview_targets",{}).get(str(File_Path.resolve())) if File_Path else None
        self._Preview_Target = Value if Value in ("TK","WB") else None

    def _Store_Preview_Target(self):
        if self._Path:
            Targets = self._Preferences.setdefault("preview_targets",{})
            Key = str(self._Path.resolve())
            if self._Preview_Target:
                Targets[Key] = self._Preview_Target
            else:
                Targets.pop(Key,None)
            self._Remember_Workspace()

    def _Change_Target(self, Key):
        if Key not in ("TK","WB",None):
            raise ValueError("Choose Native or Web app.")
        self._Preview_Target = Key
        self._Top.Redraw()

    def _Pause_Preview(self):
        self._Runner.Pause()
        if self._Runner.Suspended():
            self._Log("Preview paused. Press Play to resume.")
        self._Top.Redraw()

    def _Resume_Preview(self):
        self._Runner.Resume()
        self._Log("Preview resumed.")
        self._Top.Redraw()

    def _Stop_Preview(self):
        self._Runner.Stop()
        if getattr(self,"_Launch_Task",None):
            self._Launch_Task.Finish(Cancelled=True)
        self._Paused = False
        self._Debug_Note()
        self._Log("Stopped.")
        self._Top.Redraw()

    def _Run(self, Debug=None, Profile=None):
        if self._Runner.Running():
            self._Stop_Preview()
        elif self._Apply():
            def Launch():
                self._Monitor_Data,self._Monitoring,self._Pause_Data = {},False,{}
                self._Running_Tab = self._Recovery
                self._Debug_Values = {}
                self._Debugging, self._Paused = Debug is not None, False
                self._Show_Output()
                Profile_Data = Profile or {}
                Target = Profile_Data.get("backend",self._Target)
                self._Runner.Prepare(deepcopy(self._Document),self._Path,self._Folder,Target,deepcopy(Debug),
                    Interpreter=Profile_Data.get("python") or self._Interpreter(),Options=Profile_Data)
                Ticket = self._Launch_Ticket = object()
                self._Launch_Task = self._Activities.Start("Preview","Starting "+Target)
                self._Log("Starting " + ("native window" if Target == "TK" else "web app") + "…")
                self._Top.Redraw()
                Task = self._Launch_Task
                def _Ready():
                    if self._Launch_Ticket is not Ticket:
                        return Task.Finish(Cancelled=True)
                    if self._Runner._Preparing:
                        return self._Root.After(35,_Ready)
                    if self._Runner._Process is None:
                        Error = self._Runner._Preparation_Error
                        Task.Finish(Error,Cancelled=not Error)
                        if Error:
                            self._Log(Error)
                        self._Top.Redraw()
                        return
                    self._Top.Redraw()
                    self._Poll(self._Runner._Process,Task)
                self._Root.After(40,_Ready)
            Imported = self._Document.get("options",{}).get("imported_templates")
            Missing = {Mark[5] for Item in Project_Sources(self._Document).values() for Mark in self._Import_Marks(Item["code"]) if Mark[4]=="error"}
            if Missing:
                self._Log("Unresolved imports · "+", ".join(sorted(Missing))+". Use Studio → Resolve imports.")
            if (self._Document.get("migration") or Imported) and self._Recovery not in self._Trusted:
                def _Confirm(Value):
                    if Value != "RUN":
                        raise ValueError("Type RUN to start this project.")
                    self._Trusted.add(self._Recovery)
                    Launch()
                self._Ask("Run imported Python" if Imported else "Run converted Python", "", _Confirm, "This code runs on the host computer. Review the source, then type RUN if you trust it.", "Run")
            else:
                self._Guard(Launch)

    def _Poll(self, Process, Task=None):
        if Process is not self._Runner._Process:
            if Task:
                Task.Finish(Cancelled=True)
            return
        for Line in self._Runner.Drain():
            if Task and Line in ("Application ready (TK)","Application ready (WB)"):
                Task.Finish()
            if Line.startswith("@GluonixMonitor "):
                if getattr(self,"_Monitoring",False):
                    self._Receive_Metrics(Line)
            else:
                self._Debug_Message(Line)
                if Task and self._Paused:
                    Task.Finish()
        if self._Runner.Running():
            self._Root.After(45 if self._Debugging else 150,lambda:self._Poll(Process,Task))
        else:
            self._Paused = self._Monitoring = False
            self._Debug_Note()
            if Task:
                Task.Finish("Preview exited before startup" if Process.returncode else None)
            self._Top.Redraw()
            self._Output.Redraw()
