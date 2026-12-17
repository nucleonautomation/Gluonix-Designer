"""Launch each preview with a separate UI backend and capture its console."""

import atexit
import filecmp
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from copy import deepcopy
from pathlib import Path

from Lib.L_Project import Project_Filename, Project_Sources, Require_Project
from Lib.L_Version import Version
from Lib import L_Runtime

Source_Root = Path(__file__).resolve().parents[1]
Runtime_Root = Path(L_Runtime.__file__).resolve().parents[1]
# Installed package resources can be read-only. Keep projects and recovery files outside site-packages.
Installed = Source_Root.name=="_source" and Source_Root.parent.name=="GluonixDesigner"
Workspace_Root = Path(os.environ.get("GLUONIX_HOME") or (Path.home() / "Gluonix" if Installed else Source_Root)).expanduser().resolve()
Temporary_Root = Workspace_Root / "Temp"

def Copy_Code_Assets(Document, Source_Folder, Folder):
    for Key in Document.get("code_assets", []):
        if not re.fullmatch(r"Assets/[0-9a-f]{24}\.(png|jpeg|bmp|webp|gif|mp4)", Key):
            raise ValueError("Invalid code asset path.")
        Source, Destination = Source_Folder / Key, Folder / Key
        if not Source.resolve().is_relative_to(Source_Folder.resolve()) or not Destination.resolve().is_relative_to(Folder.resolve()):
            raise ValueError("Code image outside the project.")
        Destination.parent.mkdir(parents=True, exist_ok=True)
        if Destination.exists():
            if Destination.read_bytes() != Source.read_bytes():
                raise ValueError("Different file at " + Key)
        else:
            shutil.copyfile(Source, Destination)

def Write_Snapshot(Document, Folder, Source_Folder, Portable):
    Document = deepcopy(Document)
    Require_Project(Document)
    for Name, Source in Project_Sources(Document).items():
        compile(Source["code"], Name, "exec")
    Copy_Code_Assets(Document, Source_Folder, Folder)
    Source_Folder = Source_Folder.resolve()
    Copies = {Folder / Key: Source_Folder / Key for Key in Document.get("code_assets", [])}
    Assets = {File.relative_to(Folder).as_posix().casefold(): File for File in Copies}
    for Page in Document["screens"] + Document.get("components", []):
        for Node in Page["nodes"]:
            Properties = Node["props"]
            if "part" in Node or not Properties.get("Path"):
                continue
            Original = (Source_Folder / Properties["Path"]).resolve()
            # Keep linked Assets paths stable for code that opens the same file.
            Linked = Original.is_relative_to(Source_Folder / "Assets")
            if Linked:
                Key = Original.relative_to(Source_Folder).as_posix()
            elif Portable:
                Key = "Assets/" + Node["name"] + Original.suffix
            else:
                Properties["Path"] = str(Original)
                continue
            # Reserve names of linked files even if the external image is processed first.
            Index = 1
            while True:
                Existing = Assets.get(Key.casefold())
                if Existing and Copies[Existing] == Original:
                    Key = Existing.relative_to(Folder).as_posix()
                    break
                if not Existing and (Linked or not (Source_Folder / Key).exists()):
                    Destination = Folder / Key
                    Destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(Original, Destination)
                    Assets[Key.casefold()] = Destination
                    Copies[Destination] = Original
                    break
                Key = "Assets/" + Node["name"] + "_" + str(Index) + Original.suffix
                Index += 1
            Properties["Path"] = Key if Portable else str(Original)
    from Lib.L_Source import _Sources
    Document["designer"] = Version
    for Name, Text in _Sources(Document, Exported=Portable).items():
        File = Folder / Name
        File.parent.mkdir(parents=True, exist_ok=True)
        File.write_bytes(Text.encode("utf-8"))
    return Copies

def _Clear_Preview_Assets(Work, Copies):
    # A preview can create new files or modify its own copies. Leave those alone.
    for File, Original in Copies.items():
        try:
            if File.resolve() != File or not File.is_relative_to(Work / "Assets"):
                continue
            if not filecmp.cmp(File, Original, shallow=False):
                continue
            File.unlink()
            Parent = File.parent
            while Parent != Work:
                Parent.rmdir()
                Parent = Parent.parent
        except OSError:
            continue

Runtime_Modules = (
    "Lib/__init__.py", "Lib/L_Runtime.py", "Lib/L_Template.py", "Lib/L_Design.py",
    "Lib/L_Appearance.py", "Lib/L_Services.py", "Lib/L_Debug.py", "Lib/L_Project.py",
    "Lib/L_Source.py", "Lib/L_Version.py", "Lib/L_Graphics.py", "Lib/L_Window.py",
)

def Runtime_Requirements():
    File = Runtime_Root/"requirements.txt"
    return [Line for Line in File.read_text(encoding="utf8").splitlines()
            if not Line.startswith(("basedpyright","ruff","psutil","Gluonix=="))]

def _Bundle_Runtime(Runtime_Folder, Report=None):
    (Runtime_Folder / "Lib").mkdir(parents=True)
    Ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "WebappSessions", "WebappSessions.sqlite3*",
                                    ".sessions-*", "WebappSessions.migrated", "NativeNativeSession")
    Count = 0
    Total = len(Runtime_Modules)+1
    if Report:
        for Folder,Directories,Files in os.walk(Runtime_Root/"UI"):
            Ignored = Ignore(Folder,Directories+Files)
            Directories[:] = [Name for Name in Directories if Name not in Ignored]
            Total += sum(Name not in Ignored for Name in Files)
    def _Copy(File, Target, Copy=shutil.copy2):
        nonlocal Count
        if Report:
            Report("Copying runtime",Path(File).name,Count,Total)
        Result = Copy(File,Target)
        Count += 1
        return Result
    Package = Runtime_Root/"Lib/L_Package.py" if Runtime_Root==Source_Root else Runtime_Root.parent/"__init__.py"
    _Copy(Package,Runtime_Folder/"Gluonix.py",shutil.copyfile)
    for Item in Runtime_Modules:
        _Copy(Runtime_Root/Item,Runtime_Folder/Item,shutil.copyfile)
    shutil.copytree(Runtime_Root/"UI",Runtime_Folder/"UI",ignore=Ignore,copy_function=_Copy)
    if Report:
        Report("Runtime copied","",Count,Count)

def Export_Project(Document, File_Path, Folder, Destination=None, Include_Runtime=True, Mesa_Targets=(), Report=None):
    from UI import X_Mesa as Mesa
    Targets = Mesa.Require_Targets(Mesa_Targets)
    if Destination is None:
        Destination = Folder / "Exports" / Path(Project_Filename(Document["title"])).stem
        Index = 1
        while Destination.exists():
            Index += 1
            Destination = Destination.with_name(Document["title"]+" "+str(Index))
    if Targets:
        if Destination.exists() or Destination.is_symlink():
            raise FileExistsError(Destination)
        for Target in Targets:
            if Report:
                Report("Preparing graphics",Target)
            Mesa.Install(Target)
        # Stage large downloads and the project together. A failed export must be retryable.
        Destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Destination.parent) as Work:
            Stage = Path(Work)/"App"
            _Write_Export(Document, File_Path, Folder, Stage, Include_Runtime, Targets, Report)
            if Report:
                Report("Bundling graphics")
            Mesa.Bundle_Packs(Targets, Stage)
            if Destination.exists() or Destination.is_symlink():
                raise FileExistsError(Destination)
            Stage.rename(Destination)
        return Destination
    return _Write_Export(Document, File_Path, Folder, Destination, Include_Runtime, Targets, Report)

def _Write_Export(Document, File_Path, Folder, Destination, Include_Runtime, Targets, Report):
    Destination.mkdir(parents=True)
    if Report:
        Report("Writing project and assets")
    Write_Snapshot(Document, Destination, File_Path.parent if File_Path else Folder, True)
    if Include_Runtime:
        _Bundle_Runtime(Destination / "Runtime",Report)
        # Designer analysis tools are independent of the exported application.
        (Destination/"requirements.txt").write_text("\n".join(Runtime_Requirements())+"\n",encoding="utf8")
        Instructions = "Keep Runtime/Lib and Runtime/UI together in the Runtime folder next to Main.py."
    else:
        (Destination / "requirements.txt").write_text(f"Gluonix=={Version}\n", encoding="utf-8")
        Instructions = "This export uses Gluonix from the active Python environment."
    if Report:
        Report("Writing dependencies")
    from Lib.L_Imports import Requirements
    Extra = Requirements(Document,File_Path.parent if File_Path else Folder)
    if any(Node["kind"]=="Scene" for Page in Document["screens"]+Document.get("components",[]) for Node in Page["nodes"]):
        Extra.extend(["scipy>=1.11","trimesh>=4","PyOpenGL>=3.1"])
    Requirements_File = Destination/"requirements.txt"
    Existing = Requirements_File.read_text(encoding="utf8").splitlines()
    Names = {re.split(r"[<>=; ]",Line)[0].lower() for Line in Existing}
    with Requirements_File.open("a",encoding="utf8") as Stream:
        for Line in Extra:
            if re.split(r"[<>=; ]",Line)[0].lower() not in Names:
                Stream.write(Line+"\n")
    for Name in ("LICENSE.md", ".gitignore", ".gitattributes"):
        shutil.copyfile(Source_Root / Name, Destination / Name)
    if Targets:
        Instructions += ("\n\nOffline Mesa packs for "+", ".join(Targets)+" x86-64 are under Graphics. "
                         "Keep the original archives, dependency sources and licenses together. See Sources.txt in each pack. "
                         "Linux requires a glibc X11 desktop with GLX. Windows uses the system tar.exe. "
                         "Native Scene tries system OpenGL first, then prepares the matching pack in your Gluonix cache.")
        with (Destination/".gitignore").open("a", encoding="utf8") as Ignore:
            Ignore.write("\n!/Graphics/**/*.7z\n!/Graphics/**/*.tar.gz\n")
        with (Destination/".gitattributes").open("a", encoding="utf8") as Attributes:
            Attributes.write("\nGraphics/** binary\n")
    (Destination / "README.md").write_text(
        f"Developed with Gluonix Designer {Version}. The Gluonix runtime and UI use the MIT License in [LICENSE.md](LICENSE.md).\n\n"
        "Install with `python -m pip install -r requirements.txt`. Run `python Main.py` or `python Main.py --base WB`. "
        f"{Instructions}\n\n"
        "Open Main.py in Designer. Edit custom code below the marker in Main.py and Screens/*.py, and helper files in Scripts. "
        "Track Python files and assets together in Git. Keep private web sessions out of source control.\n",
        encoding="utf8",
    )
    return Destination

class Preview:
    def __init__(self, Browser):
        self._Process = None
        self._Browser = Browser
        self._Suspended = None
        self._Messages = queue.Queue(maxsize=500)
        self._Preparing = None
        self._Lock = threading.Lock()
        atexit.register(self.Stop)

    def Dispose(self):
        self.Stop()
        atexit.unregister(self.Stop)

    def Running(self):
        return self._Preparing is not None or self._Process is not None and self._Process.poll() is None

    def Suspended(self):
        return self._Suspended is not None and self.Running()

    def Pause(self):
        # Only Designer controls its own primary preview. Exported apps do not need psutil.
        if self._Preparing or not self.Running() or self.Suspended():
            return
        try:
            import psutil
        except ImportError as Error:
            raise RuntimeError("Install psutil in Designer Python to pause previews.") from Error
        Process = self._Process
        Child = psutil.Process(Process.pid)
        if Process is self._Process and Process.poll() is None:
            Child.suspend()
            self._Suspended = Child

    def Resume(self):
        if self.Suspended():
            self._Suspended.resume()
            self._Suspended = None

    def Send(self, Value):
        if self.Suspended():
            raise ValueError("Resume the preview before sending input.")
        if not self._Preparing and self.Running() and self._Process.stdin:
            self._Process.stdin.write(Value + "\n")
            self._Process.stdin.flush()

    def Configure_Preview(self, Settings, Debug=False):
        if not self._Preparing and self.Running() and getattr(self,"_Work",None):
            Target = self._Work/("Debug.json" if Debug else "Monitor.json")
            Temporary = Target.with_suffix(".tmp")
            Temporary.write_text(json.dumps(Settings),encoding="utf8")
            Temporary.replace(Target)

    def Reload(self, Sources):
        if self._Preparing or not self.Running():
            raise ValueError("Start a preview first.")
        Temporary = self._Work/"Reload.tmp"
        Temporary.write_text(json.dumps(Sources),encoding="utf8")
        Temporary.replace(self._Work/"Reload.json")

    def Update_Properties(self, Document):
        if not self._Preparing and self.Running() and getattr(self,"_Work",None):
            from Lib.L_Live import Publish_Changes
            Publish_Changes(self._Work,self._Original,Document)

    def Prepare(self, Document, File_Path, Folder, Backend, Debug=None, Interpreter=None, Options=None):
        if self.Running():
            return
        self._Suspended = None
        Ticket = self._Preparing = object()
        self._Process = None
        self._Preparation_Error = None
        def _Stage():
            try:
                self.Start(Document,File_Path,Folder,Backend,Debug,Interpreter,Options,Ticket)
            except Exception as Error:
                if self._Preparing is Ticket:
                    self._Preparation_Error = str(Error)
                    self._Messages.put_nowait("Preview error   "+str(Error))
            finally:
                if self._Preparing is Ticket:
                    self._Preparing = None
        threading.Thread(target=_Stage,daemon=True,name="Preview snapshot").start()

    def Start(self, Document, File_Path, Folder, Backend, Debug=None, Interpreter=None, Options=None, Ticket=None):
        if Ticket is None and self.Running():
            return
        Options = Options or {}
        Temporary_Root.mkdir(parents=True,exist_ok=True)
        Work = Path(tempfile.mkdtemp(dir=Temporary_Root, prefix="preview-"))
        Copies = Write_Snapshot(Document, Work, File_Path.parent if File_Path else Folder, False)
        from Lib.L_Live import Visuals
        with self._Lock:
            if Ticket is not None and self._Preparing is not Ticket:
                # No source has run in a cancelled, privately created preview snapshot.
                if Work.resolve().parent==Temporary_Root.resolve() and Work.name.startswith("preview-"):
                    shutil.rmtree(Work,ignore_errors=True)
                return
            self._Original = Visuals(Document)
            self._Work = Work
            Arguments = [
                Interpreter or sys.executable,
                "-B",
                "-u",
                str(Source_Root / "Designer.py"),
                "--service",
                str(Work / "Main.py"),
                "--base",
                Backend,
                "--live-preview",
            ]
            if not self._Browser:
                Arguments.append("--no-browser")
            if Debug is not None:
                Arguments.append("--debug-preview")
            if Options.get("arguments"):
                Arguments.extend(["--preview-arguments",json.dumps(Options["arguments"])])
            self._Suspended = None
            self._Process = subprocess.Popen(
                Arguments,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=Options.get("directory") or Work,
                env={**os.environ,**Options.get("environment",{})},
                text=True,
                encoding="utf8",
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self._Preparing = None
            Process = self._Process
        if Debug is not None:
            self.Send(json.dumps(dict(Debug,control=str(Work/"Debug.json"))))
        threading.Thread(target=self._Reader, args=(Process, Work, tuple(Project_Sources(Document)), Copies), daemon=True).start()

    def _Reader(self, Process, Work=None, Scripts=(), Copies=None):
        with Process.stdout:
            for Line in Process.stdout:
                if not self._Messages.full():
                    self._Messages.put_nowait(Line.rstrip())
        if Process.stdin:
            Process.stdin.close()
        if Work and Work.resolve().parent == Temporary_Root.resolve() and Work.name.startswith("preview-"):
            Process.wait()
            if Copies:
                _Clear_Preview_Assets(Work, Copies)
            # Leave application output alone, including any files created by a preview.
            for Name in Scripts:
                if Name != "main.py":
                    (Work / Name if Name.startswith(("Screens/", "Components/")) else Work / "Scripts" / Name).unlink(missing_ok=True)
            if Scripts:
                try:
                    (Work / "Scripts").rmdir()
                except OSError:
                    pass
            (Work / "Main.py").unlink(missing_ok=True)
            for Name in ("Live.json","Debug.json","Monitor.json","Reload.json","Reload.active"):
                (Work/Name).unlink(missing_ok=True)
            try:
                (Work / "Components").rmdir()
            except OSError:
                pass
            try:
                (Work / "Screens").rmdir()
            except OSError:
                pass
            try:
                Work.rmdir()
            except OSError:
                pass

    def Drain(self):
        while not self._Messages.empty():
            yield self._Messages.get_nowait()

    def Stop(self):
        with self._Lock:
            self._Preparing = None
        if self.Running():
            # A stopped POSIX process cannot handle SIGTERM until it resumes.
            if self.Suspended():
                self._Process.kill()
            else:
                self._Process.terminate()
            try:
                self._Process.wait(3)
            except subprocess.TimeoutExpired:
                self._Process.kill()
