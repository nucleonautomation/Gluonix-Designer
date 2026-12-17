"""Command-line worker. Read a Designer-owned snapshot and publish only a finished build."""

import ast
import hashlib
from importlib.metadata import version
import sysconfig
import json
import os
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
import tempfile

Source = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source))
from App.A_Native import Native_Build, Optimize
from App.A_Build_Progress import Build_Progress
from Lib.L_Imports import Project_Imports
from Lib.L_Project import Project_Sources, Read_Project
from Lib.L_Window import Window_Options
from Lib.L_Version import Version

def _Bytecode(File):
    Target = File.with_suffix(".pyc")
    py_compile.compile(str(File),cfile=str(Target),dfile=File.name,doraise=True,
                       invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    File.unlink()
    return Target

def _Incremental(File, Key, Profile, Stage, Work, Progress, Module=None):
    def _Produce():
        if not Module:
            return _Bytecode(File)
        Binary = Stage/Optimize(File,Module,Stage,Work)
        File.unlink()
        return Binary
    if not Profile.get("cache"):
        Target = _Produce()
        Progress.Done(Key)
        return Target
    Mode = "PyCeler" if Module else "Bytecode"
    Identity = [Mode,Key,Module,sys.version,sys.flags.optimize,sysconfig.get_platform(),sys.executable]
    if Module:
        Identity += [version("pyceler"),version("cython"),version("setuptools"),sysconfig.get_config_var("EXT_SUFFIX")]
        Identity.extend(os.getenv(Name) for Name in ("CC","CFLAGS","LDFLAGS","CL","_CL_","LINK","_LINK_","INCLUDE","LIB","PATH"))
    Digest = hashlib.sha256(json.dumps(Identity).encode()+File.read_bytes()).hexdigest()
    Folder = Path(Profile["cache"])/Mode/Digest
    Candidates = list(Folder.glob(Module+".*")) if Module else [Folder/(File.stem+".pyc")]
    for Cached in Candidates:
        if Profile.get("clean") or not Cached.is_file() or Cached.is_symlink():
            continue
        if Module and Cached.suffix not in (".so",".pyd"):
            continue
        Target = Stage/"Binary"/Cached.name if Module else File.with_suffix(".pyc")
        Target.parent.mkdir(exist_ok=True)
        shutil.copyfile(Cached,Target)
        File.unlink()
        Progress.Done(Key,True)
        print("Cache hit",Key)
        return Target
    Target = _Produce()
    Folder.mkdir(parents=True,exist_ok=True)
    Temporary = Folder/(str(os.getpid())+".tmp")
    shutil.copyfile(Target,Temporary)
    Temporary.replace(Folder/Target.name)
    Progress.Done(Key)
    return Target

def _Analyze(Document, Work, Progress):
    import PyCeler
    for Index,(Name,Item) in enumerate(Project_Sources(Document).items()):
        Progress.Stage("Analyzing loops",Name)
        Source_File = Work/f"Analyze_{Index}.py"
        Source_File.write_text(Item["code"],encoding="utf8")
        Findings = list(PyCeler.Analyze(str(Source_File)))
        print(Name,len(Findings),"loop candidates")
        for Loop in Findings:
            print(Loop.Function,Loop.Line,Loop.Reason)
        Progress.Done(Name)
    Progress.Check()

def _Transform(Document, Stage, Work, Profile, Progress):
    Native,Tasks,Scripts = {},[],{}
    Compiled = any(Mode!="Source" for Mode in Profile["files"].values())
    if not Compiled:
        for Name in Profile["files"]:
            Progress.Stage("Checking sources",Name)
            if not (Stage/("Main.py" if Name=="main.py" else Name)).is_file():
                raise FileNotFoundError(Name)
            Progress.Done(Name)
        if Profile["packager"]=="Folder":
            return
    for Index,(Name,Item) in enumerate(Project_Sources(Document).items()):
        Relative = Name if Name=="main.py" or Name.startswith(("Screens/","Components/")) else "Scripts/"+Name
        Mode = Profile["files"].get(Relative,"Source")
        if Mode!="Source":
            Progress.Stage("Optimizing with PyCeler" if Mode=="PyCeler" else "Preparing "+Mode,Relative)
        Original = Stage/("Main.py" if Name=="main.py" else Relative)
        Original.unlink()
        File = Stage/"Code"/Relative
        File.parent.mkdir(parents=True,exist_ok=True)
        Text = Item["code"]
        Item["code"] = "# Gluonix template class" if Text.startswith("# Gluonix template class") else ""
        File.write_text(Text,encoding="utf8")
        if Mode=="Bytecode":
            File = _Incremental(File,Relative,Profile,Stage,Work,Progress)
        if Mode in ("Source","Bytecode"):
            Scripts[Name] = [Mode,File.relative_to(Stage).as_posix()]
        else:
            Module = "Gluonix_Script_"+str(Index)
            Scripts[Name] = [Mode,Module]
            if Mode=="PyCeler":
                Binary = _Incremental(File,Relative,Profile,Stage,Work,Progress,Module)
                Native[Module] = [Binary.relative_to(Stage).as_posix(),False]
            else:
                Tasks.append((Module,File,Mode,False,True))
    for File in sorted((Stage/"Runtime").rglob("*.py")):
        Key = File.relative_to(Stage).as_posix()
        Mode = Profile["files"].get(Key,"Source")
        if Mode=="Source":
            continue
        if Mode=="Bytecode":
            Progress.Stage("Bytecode",Key)
            _Incremental(File,Key,Profile,Stage,Work,Progress)
            continue
        Package = File.name=="__init__.py"
        Module = ".".join((File.parent if Package else File.with_suffix("")).relative_to(Stage/"Runtime").parts)
        Tasks.append((Module,File,Mode,Package,False))
    if Tasks:
        Native.update(Native_Build(Tasks,Stage,Work,Profile,Progress))
        for Module,File,Mode,Package,User in Tasks:
            File.unlink()
    Data = dict(project=Document,scripts=Scripts,native=Native,backend=Window_Options(Document)["backend"],
                embed=Profile.get("embed",True),runtime_version=Version)
    (Stage/"Application.json").write_text(json.dumps(Data,ensure_ascii=False),encoding="utf8")
    shutil.copyfile(Source/"App/A_Bootstrap.py",Stage/"Main.py")

def _Runtime_Imports(Folder, Scene):
    Modules = set()
    for File in (Folder/"Runtime").rglob("*.py"):
        if not Scene and File.name.startswith(("X_Scene","X_TK_Surface","X_TK_Canvas","X_GL","X_WebGL")):
            continue
        for Statement in ast.walk(ast.parse(File.read_text(encoding="utf8"))):
            if isinstance(Statement,ast.Import):
                Modules.update(Alias.name for Alias in Statement.names)
            elif isinstance(Statement,ast.ImportFrom) and not Statement.level and Statement.module:
                Modules.add(Statement.module)
    return {Value for Value in Modules if Value.split(".")[0] in sys.stdlib_module_names and not Value.startswith(("_","winreg","msvcrt"))}

def _Package(Stage, Work, Profile, Values, Imports, Scene):
    Tool = Profile["packager"]
    Icon = None
    if Values["icon"]:
        from PIL import Image
        with Image.open(Stage/Values["icon"]) as Image_File:
            Icon = Stage/"Application.ico"
            Image_File.save(Icon,format="ICO",sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
    if Tool=="Folder":
        return Stage
    Name = Values["executable"] or "Application"
    Required = sorted(set(Imports+["tkinter","websockets","PIL.Image","numpy","cv2","pyte",
                     "winpty" if os.name=="nt" else "ptyprocess"]+ (["OpenGL","trimesh","scipy"] if Scene else []))
                     -{"UI","Lib","Gluonix"})
    Folders = [Item for Item in Stage.iterdir() if Item.name!="Main.py"]
    Output = Work/"Dist"
    if Tool=="cx_Freeze":
        from cx_Freeze import Executable, setup
        Settings = {"build_exe":str(Output),"packages":Required,"excludes":["Gluonix","GluonixDesigner"],
                    "include_files":[(str(Item),Item.name) for Item in Folders]}
        setup(name=Name,version=Values["version"],description=Values["description"],author=Values["publisher"],
              options={"build_exe":Settings},script_args=["build_exe"],executables=[Executable(str(Stage/"Main.py"),
              target_name=Name,icon=str(Icon) if Icon else None,base="console" if Profile.get("console") else "gui")])
        return Output
    Command = [sys.executable,"-I","-m","PyInstaller","--exclude-module","Gluonix","--exclude-module","GluonixDesigner","--name",Name,"--distpath",str(Output),
               "--workpath",str(Work/"Freeze"),"--specpath",str(Work),"--onefile" if Tool=="One file" else "--onedir"]
    if not Profile.get("console"):
        Command.append("--windowed")
    if Icon:
        Command.extend(["--icon",str(Icon)])
    for Package in ("tkinter","websockets","PIL"):
        Command.extend(["--collect-submodules",Package])
    for Module in sorted(set(Required)|set(Profile["standard"])):
        Command.extend(["--hidden-import",Module])
    for Item in Folders:
        Command.extend(["--add-data",str(Item)+os.pathsep+(Item.name if Item.is_dir() else ".")])
    subprocess.run(Command+[str(Stage/"Main.py")],check=True,cwd=Work)
    return Output if Tool=="One file" else Output/Name

def Build(Work):
    Work = Work.resolve()
    Profile = json.loads((Work/"Profile.json").read_text(encoding="utf8"))
    Stage = Work/"Project"
    if not Profile.get("embed",True) and (Profile["packager"]!="Folder" or (Stage/"Runtime").exists()):
        raise ValueError("Installed runtimes require a folder build without an embedded Runtime.")
    Document = Read_Project(Stage/"Main.py")
    Enabled = Profile.get("progress",False)
    if Profile["analyze"]:
        return _Analyze(Document,Work,Build_Progress(Project_Sources(Document),Enabled))
    # Count the files selected for processing, never inflate progress with untouched source.
    Selected = [Name for Name,Mode in Profile["files"].items() if Mode!="Source"]
    Progress = Build_Progress(Selected or Profile["files"],Enabled)
    Progress.Stage("Checking dependencies")
    Values = Window_Options(Document)
    Output = Path(Profile["output"]).resolve()
    if Output.is_relative_to(Work):
        raise ValueError("Build directory must be outside staging.")
    Output.mkdir(parents=True,exist_ok=True)
    Name = Values["executable"] or "Application"
    Destination = Output/Name
    Number = 1
    while Destination.exists() or Destination.is_symlink():
        Number += 1
        Destination = Output/(Name+" "+str(Number))
    Scene = any(Node["kind"]=="Scene" for Page in Document["screens"]+Document.get("components",[]) for Node in Page["nodes"])
    Imports = Project_Imports(Document)+Profile.get("imports",[])
    Profile["standard"] = sorted(_Runtime_Imports(Stage,Scene)) if Profile["packager"]!="Folder" else []
    print("Preparing",Destination)
    _Transform(Document,Stage,Work,Profile,Progress)
    Progress.Check()
    Progress.Stage("Writing manifest")
    (Stage/"Build.json").write_text(json.dumps(dict(application=Values,files=Profile["files"],python=sys.version,
                  packaging=Profile["packager"],embed=Profile.get("embed",True),runtime_version=Version),indent=2),encoding="utf8")
    if Profile["packager"]!="Folder":
        Progress.Stage("Packaging",Profile["packager"])
    Result = _Package(Stage,Work,Profile,Values,Imports,Scene)
    Progress.Stage("Copying output",Name)
    with tempfile.TemporaryDirectory(dir=Output,prefix=".building-") as Temporary:
        Ready = Path(Temporary)/"Result"
        shutil.copytree(Result,Ready)
        if Destination.exists() or Destination.is_symlink():
            raise FileExistsError(Destination)
        Ready.rename(Destination)
    Progress.Stage("Build ready",Destination.name)
    print("Build completed",Destination)
    if Profile["run"]:
        Progress.Stage("Running application",Destination.name)
        Command = [sys.executable,"-B",str(Destination/"Main.py")] if Profile["packager"]=="Folder" else [
                  str(Destination/(Name+(".exe" if os.name=="nt" else "")))]
        subprocess.run(Command,cwd=Destination,check=True,creationflags=getattr(subprocess,"NORMAL_PRIORITY_CLASS",0))
    return Destination

if __name__=="__main__":
    Build(Path(sys.argv[1]))
