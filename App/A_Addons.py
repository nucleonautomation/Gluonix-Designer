"""Explicit, local Python tools. Discovery never imports an extension or a project."""
import hashlib
import json
import re
import uuid
from pathlib import Path
import subprocess
import sys
import tempfile
from App.A_Dependencies import Require_Package
from Lib.L_Preview import Temporary_Root
from UI.X_Mesa import Background

def Pins(Interpreter):
    Result = subprocess.run([Interpreter,"-I","-B","-m","pip","--disable-pip-version-check","list","--format=json"],
            cwd=Temporary_Root,capture_output=True,encoding="utf8",timeout=45,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if Result.returncode:
        raise ValueError("Could not read packages. Check pip in the selected interpreter.")
    return sorted(Require_Package(Item["name"]+"=="+Item["version"]) for Item in json.loads(Result.stdout))

def Require_Addon(Folder, File):
    if Folder.is_symlink() or File.is_symlink() or File.resolve().parent!=Folder.resolve() or File.suffix!=".py" or not File.is_file():
        raise ValueError("Choose a regular Python file from the local Extensions folder.")
    if File.stat().st_size>500000:
        raise ValueError("Choose a Python extension under 500 KB.")
    return hashlib.sha256(File.read_bytes()).hexdigest()

def Require_Pins(Items):
    Pins_By_Name = {}
    for Item in Items:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*==[A-Za-z0-9][A-Za-z0-9_.+!-]*",Item):
            raise ValueError("Expected one exact package==version pin per line.")
        Name = re.sub("[-_.]+","-",Item.split("==")[0]).lower()
        if Name in Pins_By_Name:
            raise ValueError("Duplicate package "+Name)
        Pins_By_Name[Name] = Item
    if not Pins_By_Name:
        raise ValueError("No pinned packages found.")
    return Pins_By_Name

def _Isolated(Source, Payload, Output, Private):
    Label = "gluonix-extension-"+uuid.uuid4().hex
    # Feed the reviewed source and buffer over stdin. No host directories or ambient project credentials.
    Bootstrap = ("import json,sys,io;source,payload=json.load(sys.stdin);"
                 "sys.stdin=io.TextIOWrapper(io.BytesIO(payload.encode()),encoding='utf8');"
                 "exec(compile(source,'extension.py','exec'),{'__name__':'__main__','__file__':'extension.py'})")
    Arguments = ["docker","--context","desktop-linux","run","--rm","--pull=never","--name",Label,"-i",
                 "--network","none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges",
                 "--pids-limit=16","--cpus=1","--memory=192m","--user=65534:65534","--tmpfs=/tmp:rw,noexec,nosuid,size=8m",
                 "python:3.11-trixie","python","-IB","-c",Bootstrap]
    if sys.platform!="win32":
        Arguments[1:3] = []
    try:
        return subprocess.run(Arguments,cwd=Private,input=json.dumps([Source,Payload]).encode(),stdout=Output,
                              stderr=subprocess.DEVNULL,timeout=15,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired:
        subprocess.run(Arguments[:Arguments.index("run")]+["rm","-f",Label],cwd=Private,capture_output=True,timeout=8,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        raise

def Execute(Folder, File, Digest, Name, Text, Isolated=False):
    if Require_Addon(Folder,File)!=Digest:
        raise ValueError("Extension changed. Review the file again.")
    with tempfile.TemporaryDirectory(dir=Temporary_Root) as Private, tempfile.TemporaryFile(dir=Temporary_Root) as Output:
        Payload = json.dumps(dict(file=Name,code=Text))
        if Isolated:
            Source = File.read_bytes()
            if hashlib.sha256(Source).hexdigest()!=Digest:
                raise ValueError("Extension changed. Review it again.")
            Result = _Isolated(Source.decode("utf-8-sig"),Payload,Output,Private)
            if Result.returncode:
                raise ValueError("Isolated run failed. Check local Linux Docker and the python:3.11-trixie image. No host retry.")
        else:
            Result = subprocess.run([sys.executable,"-I","-B",str(File.resolve())],cwd=Private,
                    input=Payload.encode(),stdout=Output,stderr=subprocess.DEVNULL,
                    timeout=15,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if Result.returncode or Output.tell()>4000000:
            raise ValueError("Extension failed or returned more than 4 MB.")
        Output.seek(0)
        Value = json.load(Output)
        if not isinstance(Value,dict) or not isinstance(Value.get("code"),str):
            raise ValueError("The extension must return a JSON object with a code string.")
        return Value["code"]

class Addons:
    def _Dependency_Lock(self):
        self._Require_Tool_Host()
        Project,Python = self._Path,self._Interpreter()
        if not Project:
            raise ValueError("Save this project first.")
        Target = Project.parent/"requirements.lock"
        Task = self._Activities.Start("Dependency lock","Checking installed versions")
        def _Check():
            self._Require_Tool_Host()
            if self._Path!=Project or self._Interpreter()!=Python or Target.is_symlink():
                raise ValueError("Project, environment or lock path changed. Review again.")
        def _Finish(Items,Error):
            Task.Finish(Error)
            if Error:
                return self._Log(str(Error))
            self._Guard(lambda:_Show(Items))
        def _Show(Items):
            _Check()
            Current = Require_Pins(Items)
            if not Target.exists():
                def _Write():
                    _Check()
                    with Target.open("x",encoding="utf8",newline="\n") as Stream:
                        Stream.write("\n".join(Items)+"\n")
                    self._Log("Created "+str(Target))
                return self._Menu("Pin installed versions",[("Create requirements.lock","Includes all installed packages",_Write)]+[(Item,"",None) for Item in Items],"","Review")
            if not Target.is_file() or Target.stat().st_size>500000:
                raise ValueError("Choose a project with a regular lock file under 500 KB.")
            Locked = Require_Pins(Target.read_text(encoding="utf8").splitlines())
            Changed = [Value for Key,Value in Locked.items() if Current.get(Key,"").casefold()!=Value.casefold()]
            Rows = [(Value,Current.get(Key,"Missing"),None) for Key,Value in Locked.items() if Value in Changed]
            Rows += [(Value,"Extra package   ·   kept",None) for Key,Value in Current.items() if Key not in Locked]
            def _Install(Answer):
                _Check()
                if Answer!="INSTALL":
                    raise ValueError("Type INSTALL to modify the selected environment.")
                # Pass only reviewed pins. Never forward pip directives or a mutable file.
                self._Job([Python,"-I","-B","-m","pip","install","--only-binary=:all:","--no-deps",*Changed],Temporary_Root)
            if Changed:
                Rows.insert(0,("Install reviewed pins",Python,lambda:self._Ask("Install "+str(len(Changed))+" pinned wheels","",_Install,
                               "Type INSTALL to use configured package indexes. Extra packages stay installed.","Install")))
            self._Menu("Dependency lock   /   "+str(len(Changed))+" mismatches",Rows or [("All pins match",Python,None)],"","Report")
        Background(self._Root,lambda:Pins(Python),_Finish)

    def _Python_Health(self):
        Python,Project = self._Interpreter(),self._Path
        def _Pip(Arguments):
            self._Require_Tool_Host()
            self._Job([Python,"-I","-B","-m","pip","--disable-pip-version-check",*Arguments],Temporary_Root)
        def _Freeze():
            self._Require_Tool_Host()
            Task = self._Activities.Start("Read environment","Installed distributions")
            def _Finish(Items,Error):
                Task.Finish(Error)
                if Error:
                    return self._Log(Error)
                if Project!=self._Path:
                    return self._Log("Project changed. Refresh package versions.")
                def _Write():
                    if not Project or Project!=self._Path:
                        raise ValueError("Save the project first.")
                    Target = Project.parent/"requirements.txt"
                    with Target.open("x",encoding="utf8") as Stream:
                        Stream.write("\n".join(Items)+"\n")
                    self._Log("Created "+str(Target))
                Rows = [("Create requirements.txt","All listed packages. Existing files are protected.",_Write),
                        ("Copy list","Installed versions",lambda:self._Git_Copy("\n".join(Items)))]
                self._Menu("Environment snapshot   /   "+Python,Rows+[(Item,"",None) for Item in Items],"","Review")
            Background(self._Root,lambda:Pins(Python),_Finish)
        self._Menu("Environment   /   "+Python,[("Check dependencies","Local pip check",lambda:_Pip(["check"])),
                   ("Review installed versions","Preview requirements file",_Freeze),
                   ("List outdated packages","Contact configured package indexes",lambda:_Pip(["list","--outdated"])),
                   ("Select interpreter",Python,self._Environment),("Resolve imports","Project sources",self._Missing_Imports)],"","Cards")

    def _Extensions(self):
        self._Require_Tool_Host()
        Folder = Temporary_Root/"Extensions"
        Folder.mkdir(exist_ok=True)
        if Folder.is_symlink():
            raise ValueError("Use a local extensions folder.")
        def _Review(File,Isolated):
            self._Unfold()
            self._Open_Code()
            Name,History,Text = self._Active_File,self._History,self._Code.Get()
            Digest = Require_Addon(Folder,File)
            def _Run(Answer):
                if Answer!="RUN":
                    raise ValueError("Type RUN only for trusted local code.")
                if History is not self._History or Name!=self._Active_File or not self._Code or self._Code.Get()!=Text:
                    raise ValueError("The file changed. Review it again.")
                Task = self._Activities.Start("Extension","Running "+File.name)
                def _Finish(Value,Error):
                    Task.Finish(Error)
                    if Error:
                        return self._Log("Extension   "+Error)
                    if self._History is not History or self._Snapshot()[0].get(Name)!=Text:
                        return self._Log("Source changed. Extension results discarded.")
                    if Value==Text:
                        return self._Log("Extension returned unchanged code.")
                    self._Guard(lambda:self._Review_Changes(File.name,{Name:Value}))
                Background(self._Root,lambda:Execute(Folder,File,Digest,Name,Text,Isolated),_Finish)
            Hint = "Offline Linux container. Sends unsaved file text. Type RUN." if Isolated else "Full host access. Sends unsaved file text. Type RUN if trusted."
            self._Ask("Run "+File.name+" on "+Name,"",_Run,Hint,"Run once")
        def _Choose(File):
            self._Menu(File.name,[("Run isolated","Local Linux Docker   ·   no network or mounts",lambda:_Review(File,True)),
                                  ("Run on host","Trusted extensions only   ·   full host access",lambda:_Review(File,False))],"","Cards")
        Rows = [("Local Python extensions",str(Folder),None),("Input and output","JSON with file and code on stdin. Return code on stdout.",None)]
        Rows += [(File.name,"Review before executing",lambda Value=File:_Choose(Value)) for File in sorted(Folder.glob("*.py")) if not File.is_symlink()]
        self._Menu("Trusted local extensions",Rows,"Choose an extension to review its permissions. Nothing runs until you confirm.")
