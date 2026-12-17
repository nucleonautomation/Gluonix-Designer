"""Project-local insertion, independent source packages and inert template exchange."""
import ast
import re
import tempfile
import zipfile
from copy import deepcopy
from pathlib import Path
from Lib.L_Design import Create_Component
from Lib.L_Patterns import Build
from Lib.L_Preview import Temporary_Root
from Lib.L_Project import Create_Project, History, Read_Project, Require_Project, Save_Project, Unique_Name, Project_Sources
from Lib.L_Source import _Sources, _Require_Path
from Lib.L_Template import Contract
from Lib.L_Transfer import Transfer

def Require_Panel(Document):
    Require_Project(Document)
    Page = Document["screens"][0]
    Roots = [Item for Item in Page["nodes"] if not Item["parent_id"]]
    if len(Document["screens"])!=1 or len(Roots)!=1 or "template" not in Roots[0]:
        raise ValueError("Keep one top-level template frame on a single screen.")
    Frame = Roots[0]
    for Item in Page["nodes"]:
        if "template" in Item:
            Contract(Document,Item,True)
    for Name,Script in Project_Sources(Document).items():
        ast.parse(Script["code"],filename=Name)
    Info = Frame["template"]
    if not re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,5}){2}",Info["version"]):
        raise ValueError("Use a template version such as 1.0.0.")
    return Frame

def Capture(Source, Index, Node, Folder, Name):
    if Node.get("kind")!="Frame":
        raise ValueError("Select a frame to save its contents as a template.")
    Document,Index,Selected,Warning = Transfer(Source,Index,[Node["id"]],Folder,Create_Project(),0,Folder)
    Page = Document["screens"][0]
    Frame = Page["nodes"][0]
    if "template" not in Frame:
        Starter = Build("Custom_Panel")
        Info = Frame["template"] = Starter["screens"][0]["nodes"][0]["template"]
        Info.update({"class":Name,"file":Name+".py","description":"Saved frame"})
        if Info["file"] in Project_Sources(Document):
            raise ValueError("Choose a class name different from nested scripts.")
        Code = "# Gluonix template class\nclass "+Name+"(Template):\n    Properties = {}\n    Events = []\n\n    def On_Create(self):\n        pass\n"
        Document.setdefault("scripts",[]).append(dict(name=Info["file"],code=Code))
    History(Document).Rename(Frame,Name)
    Frame["props"].update(Left=0,Top=0)
    Page["props"].update({Key:Frame["props"][Key] for Key in ("Width","Height")})
    Document["options"]["template_editor"] = True
    Document["title"] = Name
    Require_Panel(Document)
    return Document,Warning

def Place(Source, Folder, Target, Index, Destination, Parent="", Linked=False, Replace=None):
    """Build the whole change before committing it to the active project's history."""
    Original = Require_Panel(Source)
    Info = Original["template"]
    Document = deepcopy(Target)
    Page = Document["screens"][Index]
    if Replace:
        if Replace.get("component") or Replace.get("part"):
            raise ValueError("Detach the linked component before replacing it.")
        if Replace.get("template",{}).get("class")!=Info["class"]:
            raise ValueError("Select another version of the same template.")
        Parent = Replace["parent_id"]
        Removed = {Item["id"] for Item in History(Document).Branch(Page,[Replace["id"]])}
        Page["nodes"] = [Item for Item in Page["nodes"] if Item["id"] not in Removed]
    Warning = ""
    Key = (Info["class"],Info["version"],Info["variant"],Info.get("author"))
    for Other in Document["screens"] if Linked else ():
        Linked_Frame = next((Item for Item in Other["nodes"] if Item.get("component") and
            tuple(Item.get("template",{}).get(Field) for Field in ("class","version","variant","author"))==Key),None)
        if Linked_Frame:
            Model = History(Document)
            Selected = Model.Paste(Page,Model.Branch(Other,[Linked_Frame["id"]]),Parent,Offset=False)
            break
    else:
        Document,Index,Selected,Warning = Transfer(Source,0,[Original["id"]],Folder,Document,Index,Destination,Parent,Share_Classes=False)
        Page = Document["screens"][Index]
        if Linked:
            Name = Unique_Name(Info["class"],{Item["name"] for Item in Document.get("components",[])})
            Create_Component(Document,Page,next(Item for Item in Page["nodes"] if Item["id"]==Selected[0]),Name)
    Frame = next(Item for Item in Page["nodes"] if Item["id"]==Selected[0])
    if Replace:
        History(Document).Rename(Frame,Replace["name"])
        Frame["props"].update({Key:Replace["props"][Key] for Key in ("Left","Top","Pane") if Key in Replace["props"]})
        Defaults,Events,Methods = Contract(Document,Frame,True)
        Frame["template"]["values"].update({Key:Value for Key,Value in Replace["template"]["values"].items() if Key in Defaults})
        Frame["events"].update(Replace["events"])
    if any(Item.get("template",{}).get("imported") for Item in Page["nodes"]):
        Document.setdefault("options",{})["imported_templates"] = True
    return Require_Project(Document),Frame,Warning

def _Require_Name(Key):
    Parts = Key.split("/")
    if len(Key)>220 or any(not Part or Part in (".","..") or Part.rstrip(". ")!=Part or
        re.search(r'[\\:\x00-\x1f<>|?*"]',Part) or re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]",Part.split(".")[0],re.I) for Part in Parts):
        raise ValueError("Invalid package path.")
    if Path(Key).suffix.lower() not in (".py",".png",".jpg",".jpeg",".gif",".bmp",".webp",".ico"):
        raise ValueError("Packages contain Python files and images only.")
    return Key

def _Files(Document):
    Assets = set(Document.get("code_assets",[]))
    for Page in Document["screens"]+Document.get("components",[]):
        Assets.update(Item["props"]["Path"] for Item in Page["nodes"] if Item["props"].get("Path"))
    for Key in Assets:
        if not _Require_Name(Key).startswith("Assets/") or Key.lower().endswith(".py"):
            raise ValueError("Keep image files under Assets.")
    return set(_Sources(Document))|Assets

def Export_Package(Document, Resources, File):
    Require_Panel(Document)
    Files = _Files(Document)
    Temporary_Root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Temporary_Root) as Work:
        Stage = Path(Work)/"Source"
        Save_Project(Document,Stage/"Main.py",Resources=Resources)
        File.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(File,"x",zipfile.ZIP_DEFLATED) as Package:
            for Key in sorted(Files):
                Package.write(_Require_Path(Stage,_Require_Name(Key)),Key)
    return File

def _Unpack(File, Folder):
    Seen, Size = set(),0
    with zipfile.ZipFile(File) as Package:
        if len(Package.infolist())>256:
            raise ValueError("Too many package entries.")
        for Entry in Package.infolist():
            Key = _Require_Name(Entry.filename)
            Size += Entry.file_size
            if Key.casefold() in Seen or Size>32*1024*1024 or (Entry.external_attr>>16)&0o170000==0o120000:
                raise ValueError("Duplicate file, link or excessive package size.")
            Seen.add(Key.casefold())
            Target = _Require_Path(Folder,Key)
            Target.parent.mkdir(parents=True,exist_ok=True)
            with Target.open("xb") as Output:
                Output.write(Package.read(Entry))
    return Seen

def Install(File, Library):
    """Validate declarations and references before copying anything into the library."""
    Temporary_Root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Temporary_Root) as Work:
        Files = None
        if File.suffix.lower()==".gxt":
            Folder = Path(Work)
            Files = _Unpack(File,Folder)
        elif File.name.casefold()=="main.py" or File.is_dir():
            Folder = File if File.is_dir() else File.parent
        else:
            raise ValueError("Choose a .gxt package or template Main.py.")
        Document = Read_Project(Folder/"Main.py")
        Frame = Require_Panel(Document)
        Expected = _Files(Document)
        if Files is not None and Files!={Key.casefold() for Key in Expected}:
            raise ValueError("The package contents do not match the template.")
        for Key in Expected:
            if not _Require_Path(Folder,_Require_Name(Key)).is_file():
                raise ValueError("Missing file "+Key)
        Info = Frame["template"]
        Info["imported"] = True
        Document.setdefault("options",{}).update(template_editor=True,imported_templates=True)
        Path_Name = Info["class"]+"_"+Info["version"].replace(".","_")
        if (Library/Path_Name).exists():
            Path_Name = Unique_Name(Path_Name,{Item.name for Item in Library.iterdir()})
        Target = Library/Path_Name/"Main.py"
        Save_Project(Document,Target,Resources=Folder)
        return Target

