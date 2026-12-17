"""Review build dependencies without running code in the project or the selected Python."""

from importlib import metadata
import os
from pathlib import Path
import re
import shutil
import sys

from App.A_Dependencies import Groups, Package_Name, Satisfies
from Lib.L_Imports import Requirements, Search_Paths
from Lib.L_Preview import Installed, Runtime_Requirements, Temporary_Root
from Lib.L_Version import Version

def Environment_Python():
    return Temporary_Root/"BuildPython"/("Scripts/python.exe" if os.name=="nt" else "bin/python")

def Build_Requirements(Profile, Document, Folder):
    if Profile["analyze"]:
        return Groups["PyCeler"]
    Modes = set(Profile["files"].values())
    Tool = Profile["packager"]
    Values = ["Gluonix=="+Version] if Installed or not Profile.get("embed",True) else []
    if "PyCeler" in Modes:
        Values.extend(Groups["PyCeler"])
    if Modes.intersection(("Individual","Grouped","Combined")):
        Values.extend(Groups["Cython"])
    if Tool!="Folder":
        Values.extend(Groups["cx_Freeze" if Tool=="cx_Freeze" else "PyInstaller"])
    if Tool!="Folder" or Profile.get("run"):
        for Requirement in Runtime_Requirements():
            Package = Requirement.split(";")[0].strip()
            if Package.startswith(("ruff","basedpyright","backports.zstd")):
                continue
            if Package.startswith("pywinpty") and os.name!="nt" or Package.startswith("ptyprocess") and os.name=="nt":
                continue
            if Package:
                Values.append(Package)
        if any(Node["kind"]=="Scene" for Page in Document["screens"]+Document.get("components",[]) for Node in Page["nodes"]):
            Values.extend(Groups["Native Scene"])
        Values.extend(Requirements(Document,Folder))
    return tuple(dict.fromkeys(Values))

def _Normalized(Name):
    return re.sub(r"[-_.]+","-",Name).lower()

def Missing(Values, Interpreter):
    if not Values:
        return []
    if Interpreter==sys.executable:
        from App.A_Dependencies import Ready
        return [Item for Item in Values if not Ready(Item) and not (Item.startswith("opencv-python") and Ready("opencv-python-headless"))]
    Paths = [Path_Name for Path_Name in Search_Paths(Temporary_Root,Interpreter) if Path(Path_Name).name in ("site-packages","dist-packages")]
    Names = {_Normalized(Dist.name):Dist.version for Dist in metadata.distributions(path=Paths) if Dist.name}
    return [Value for Value in Values if not Satisfies(Value,Names.get(_Normalized(Package_Name(Value))))]

class Environment_Mixin:
    def _Build_Python(self):
        return str(Environment_Python()) if self._Build_Profile().get("managed") else self._Interpreter()

    def _Build_Environment(self):
        self._Build_Menu("Environment")

    def _Create_Build_Python(self):
        from App.A_Delivery import Sheet
        from App.A_Panel import Pale, White, Violet, Muted
        Profile = self._Build_Profile()
        Python = Environment_Python()
        def _Choose():
            Profile["managed"] = True
            self._Remember_Workspace()
            self._Build_Environment()
        def _Create():
            self._Require_Tool_Host()
            if Python.exists() or Python.parent.parent.is_symlink():
                raise ValueError("Managed environment already exists or is linked.")
            self._Close_Dialog()
            self._Job([sys.executable,"-I","-m","venv",str(Python.parent.parent)],Temporary_Root,_Choose)
        def _Draw(View):
            View.Text(24,83,"Create a separate build interpreter in this folder?",Muted)
            View.Text(24,112,str(Python.parent.parent),Limit=546)
            View.Button(24,152,104,34,"Cancel",self._Build_Environment,Pale)
            View.Button(417,152,159,34,"Create",_Create,Violet,White,True)
        Sheet(self,"Create build environment",600,200,_Draw)

    def _Preflight(self, Profile, Document, Folder, Python):
        Items = Build_Requirements(Profile,Document,Folder)
        Missing_Items = Missing(Items,Python)
        Rows = []
        if Missing_Items:
            def _Choose_Packages():
                self._Pip(Missing_Items,Python)
            Rows.append(("Review missing packages  ·  "+str(len(Missing_Items)),", ".join(Missing_Items),_Choose_Packages))
        if set(Profile["files"].values()).intersection(("Combined","Grouped","Individual","PyCeler")):
            Compiler = shutil.which("cl" if os.name=="nt" else "cc")
            Rows.append(("Native compiler",Compiler or "Check system setup and Python headers",self._System_Setup))
        return Rows
