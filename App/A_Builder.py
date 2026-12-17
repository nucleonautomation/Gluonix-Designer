"""Build profiles and explicit, cancellable host operations for Studio."""

from copy import deepcopy
import json
import os
from pathlib import Path
from queue import Empty, Queue
import signal
import subprocess
import tempfile
from threading import Thread

from App.A_Build_Progress import Read_Progress
from App.A_Build_Dialog import Build_Dialog
from App.A_Environment import Environment_Mixin
from Lib.L_Preview import Export_Project, Runtime_Modules, Runtime_Root, Source_Root, Temporary_Root
from Lib.L_Project import Project_Sources
from Lib.L_Window import Window_Options
from UI.X_Mesa import Background

Modes = ("Source","Bytecode","Individual","Grouped","Combined","PyCeler")
Packagers = ("Folder","PyInstaller","One file","cx_Freeze")
Profiles = {"Development":("Source","Folder"),"Bytecode":("Bytecode","Folder"),"Native":("Grouped","Folder"),
            "Optimized":("PyCeler","Folder"),"Standalone":("Source","PyInstaller")}

def Build_Files(Document, Include_Runtime=True):
    Files = [Name if Name=="main.py" or Name.startswith(("Screens/","Components/")) else "Scripts/"+Name for Name in Project_Sources(Document)]
    if Include_Runtime:
        Files.extend("Runtime/"+Name for Name in ("Gluonix.py",*Runtime_Modules))
        Files.extend("Runtime/UI/"+File.name for File in sorted((Runtime_Root/"UI").glob("*.py")))
    return Files

def Mode_For(Profile, Name):
    Rules = Profile.get("rules",{})
    Default = Profile.get("mode","Source")
    if Default=="PyCeler" and not Name.startswith("Scripts/"):
        Default = "Source"
    for Key in [Name,*[Item.as_posix()+"/" for Item in Path(Name).parents]]:
        if Key in Rules:
            return Rules[Key]
    return Default

def Tool_Flags(Build):
    Flags = getattr(subprocess,"CREATE_NO_WINDOW",0)
    # Let diagnostics and indexing get CPU time even when MSVC uses every virtual processor.
    if Build:
        Flags |= getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0)
    return Flags

class Builder_Mixin(Build_Dialog,Environment_Mixin):
    def _Check_Tool(self, Task=None):
        self._Require_Tool_Host()
        Active = getattr(self,"_Tool_Task",None)
        if Active and Active is not Task and Active._Ended is None:
            raise ValueError("A command is running. See Output or choose Cancel tool or build.")

    def _Job(self, Arguments, Directory, Success=None, Build_Task=None):
        self._Check_Tool(Build_Task)
        Directory.mkdir(exist_ok=True,parents=True)
        Process = subprocess.Popen(Arguments,cwd=Directory,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,encoding="utf8",errors="replace",creationflags=Tool_Flags(Build_Task is not None),
                    start_new_session=os.name!="nt",env=dict(os.environ,PYTHONUNBUFFERED="1",PYTHONDONTWRITEBYTECODE="1"))
        self._Tool_Process = Process
        Module = Arguments[Arguments.index("-m")+1] if "-m" in Arguments else ""
        Title = {"venv":"Create environment","pip":"Python packages","unittest":"Project tests",
                 "pytest":"Project tests","coverage":"Coverage","bandit":"Code scan"}.get(Module,"System tool")
        Task = self._Tool_Task = Build_Task or self._Activities.Start(Title,"Running command",True)
        Task._Cancel = lambda:self._Stop_Process(Process)
        self._Show_Output()
        Lines = Queue()
        History = self._History
        Tests = "unittest" in Arguments or "pytest" in Arguments
        if Tests:
            History._Test_Results = []
        if Build_Task:
            self._Workers._Build = True
            History._Build_Times = []
        def _Read():
            with Process.stdout:
                for Line in Process.stdout:
                    Update = Read_Progress(Line) if Build_Task else None
                    if Update:
                        Task.Report(*Update)
                    else:
                        Lines.put(Line.rstrip())
            Process.wait()
            Lines.put(None)
        def _Poll():
            Previous = len(History._Build_Times) if Build_Task else 0
            Batch = []
            for Index in range(80):
                try:
                    Line = Lines.get_nowait()
                except Empty:
                    break
                if Line is None:
                    if Build_Task:
                        self._Workers._Build = False
                    Task.Finish("Exit code "+str(Process.returncode) if Process.returncode else None)
                    Batch.append("Command finished with status "+str(Process.returncode)+"   ·   "+Task._State+f" in {Task.Duration():.1f}s")
                    if Tests:
                        from datetime import datetime
                        History._Test_History = [*getattr(History,"_Test_History",[])[-9:],(datetime.now().strftime("%Y-%m-%d %H:%M:%S"),Task.Duration(),History._Test_Results)]
                    self._Log("\n".join(Batch))
                    self._Refresh_Tools()
                    if Success and Task._State=="Completed":
                        self._Guard(Success)
                    return
                if Build_Task and Line.startswith("GLUONIX_BUILD_TIME "):
                    try:
                        Name,Duration,Cached = json.loads(Line.split(" ",1)[1])
                        if isinstance(Name,str) and type(Duration) in (float,int) and Duration>=0 and type(Cached) is bool:
                            History._Build_Times.append((Name,Duration,Cached))
                            continue
                    except (ValueError,TypeError,RecursionError):
                        pass
                if Tests:
                    from App.A_Test_Tree import Test_Status
                    Status = Test_Status(Line)
                    if Status:
                        History._Test_Results.append((*Status,None))
                    elif Line.strip().startswith("File "):
                        Target = self._Output_Target(Line)
                        if Target:
                            History._Test_Results.append((Line.strip(),"Open failure",Target))
                Batch.append(Line)
            if Batch:
                self._Log("\n".join(Batch))
            elif Build_Task and len(History._Build_Times)!=Previous and History is self._History:
                if self._Console_Tab=="Build times":
                    self._Output.Redraw()
                self._Refresh_Tools()
            self._Root.After(90,_Poll)
        Thread(target=_Read,daemon=True).start()
        self._Root.After(90,_Poll)

    def _Cancel_Job(self):
        Task = getattr(self,"_Tool_Task",None)
        if not Task or Task._Ended is not None:
            return self._Log("No active tool process.")
        Task.Stop()

    def _Stop_Process(self, Process):
        if Process.poll() is not None:
            return
        if os.name=="nt":
            subprocess.Popen(["taskkill","/PID",str(Process.pid),"/T","/F"],creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.killpg(Process.pid,signal.SIGTERM)
        self._Log("Cancellation requested.")

    def _Build_Profile(self):
        return self._Preferences.setdefault("build_profiles",{}).setdefault(str(self._Directory()),{"mode":"Source","packager":"Folder","rules":{}})

    def _Review_Build(self, Run=False, Analyze=False, Clean=False):
        if not self._Apply():
            return
        Profile = deepcopy(self._Build_Profile())
        Folder = self._Directory()
        File = self._Path
        Document = deepcopy(self._Document)
        Python = self._Build_Python()
        Values = Window_Options(Document)
        Output = Path(Profile["output"]).expanduser() if Profile.get("output") else Folder.parent/"Builds"
        if not Output.is_absolute():
            raise ValueError("Choose an absolute build directory.")
        from App.A_Pool import Capacity
        Profile.update(workers=Capacity(self._Preferences),progress=True,clean=Clean,analyze=Analyze,run=Run,output=str(Output),cache=str(Temporary_Root/"BuildCache"))
        Profile.setdefault("embed",True)
        if not Profile["embed"] and Profile["packager"]!="Folder":
            raise ValueError("Use Folder for an installed runtime or embed the runtime for executable builds.")
        Profile["files"] = {Name:Mode_For(Profile,Name) for Name in Build_Files(Document,Profile["embed"])}
        Selected = sum(Mode!="Source" for Mode in Profile["files"].values())
        Total = len(Project_Sources(Document)) if Analyze else Selected or len(Profile["files"])
        def _Start():
            self._Check_Tool()
            Temporary_Root.mkdir(parents=True,exist_ok=True)
            Work = Path(tempfile.mkdtemp(prefix="build-",dir=Temporary_Root))
            (Work/"Profile.json").write_text(json.dumps(Profile),encoding="utf8")
            self._Show_Output()
            self._Log("Preparing a separate build snapshot…")
            Task = self._Tool_Task = self._Activities.Start("PyCeler analysis" if Analyze else Title,"Preparing snapshot",True,
                                                          lambda:self._Log("Stopping before launch."),Document["title"])
            Task.Report("Preparing snapshot","",0,Total)
            def _Finish(Result,Error):
                if Task._State=="Stopping":
                    Task.Finish(Cancelled=True)
                    return self._Log("Build cancelled before launch.")
                if Error:
                    Task.Finish(Error)
                    return self._Log("Build snapshot failed. "+Error)
                Task.Report("Starting build worker","",0,Total)
                try:
                    self._Job([Python,"-I","-B","-u",str(Source_Root/"App/A_Build_Worker.py"),str(Work)],Work,Build_Task=Task)
                except Exception as Problem:
                    Task.Finish(Problem)
                    self._Log("Build failed. "+str(Problem))
            def _Snapshot():
                Destination = Export_Project(Document,File,Folder,Work/"Project",Include_Runtime=Profile["embed"],
                                             Report=lambda Stage,*Rest:Task.Report(Stage,"",0,Total))
                if Profile.get("assets"):
                    import shutil
                    Assets = Folder/"Assets"
                    if Assets.exists():
                        if Assets.is_symlink() or not Assets.resolve().is_relative_to(Folder):
                            raise ValueError("Only project-local assets can be bundled.")
                        for Asset in Assets.rglob("*"):
                            if Task._State=="Stopping":
                                return
                            Task.Report("Copying assets",Asset.name,0,Total)
                            if Asset.is_symlink() or not Asset.resolve().is_relative_to(Assets.resolve()):
                                raise ValueError("Linked asset outside the project. Copy it into Assets first.")
                            if Asset.is_file():
                                Target = Destination/Asset.relative_to(Folder)
                                Target.parent.mkdir(parents=True,exist_ok=True)
                                if not Target.exists():
                                    shutil.copy2(Asset,Target)
                return Destination
            Background(self._Root,_Snapshot,_Finish)
        Title = "Analyze" if Analyze else "Build and run" if Run else "Build"
        Checks = self._Preflight(Profile,Document,Folder,Python)
        self._Build_Review(Profile,Title,Total,Values["backend"],Python,Output,Checks,_Start)
