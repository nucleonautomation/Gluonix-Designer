"""This file becomes Main.py in compiled distributions. Run only on explicit launch."""

import argparse
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import sys

class Native_Modules:
    def __init__(self, Folder, Index):
        self._Folder = Folder
        self._Index = Index

    def find_spec(self, fullname, path=None, target=None):
        if fullname not in self._Index:
            return None
        Relative,Package = self._Index[fullname]
        Binary = self._Folder/Relative
        Locations = [str(self._Folder/"Runtime"/fullname.replace(".","/"))] if Package else None
        Loader = importlib.machinery.ExtensionFileLoader(fullname,str(Binary))
        return importlib.util.spec_from_file_location(fullname,Binary,loader=Loader,submodule_search_locations=Locations)

def Start():
    Folder = Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))
    if getattr(sys,"frozen",False) and not hasattr(sys,"_MEIPASS"):
        Folder = Path(sys.executable).resolve().parent
    Data = json.loads((Folder/"Application.json").read_text(encoding="utf8"))
    Parser = argparse.ArgumentParser()
    Parser.add_argument("--base",choices=("TK","WB"),default=Data["backend"])
    Parser.add_argument("--port",type=int,default=0)
    Parser.add_argument("--no-browser",action="store_true")
    Args = Parser.parse_args()
    if Data.get("embed",True):
        sys.path.insert(0,str(Folder/"Runtime"))
    else:
        try:
            import Gluonix
        except ModuleNotFoundError as Error:
            if Error.name!="Gluonix":
                raise
            raise SystemExit("Install the application's requirements.txt with this Python interpreter.") from None
        if Gluonix.Version!=Data["runtime_version"]:
            raise SystemExit("Install Gluonix=="+Data["runtime_version"]+" for this build.")
    Finder = Native_Modules(Folder,Data["native"])
    sys.meta_path.insert(0,Finder)
    from Lib.L_Runtime import Run
    from Lib.L_Project import Project_Sources
    Document = Data["project"]
    Programs = {}
    for Name,Source in Project_Sources(Document).items():
        Mode,Value = Data["scripts"][Name]
        if Mode=="Bytecode":
            Programs[Name] = importlib.machinery.SourcelessFileLoader(Name,str(Folder/Value)).get_code(Name)
        elif Mode=="Source":
            Programs[Name] = compile((Folder/Value).read_text(encoding="utf8"),str(Folder/Value),"exec")
        else:
            Programs[Name] = Finder.find_spec(Value)
    Run(Document,Args.base,Folder,Args.port,not Args.no_browser,Programs=Programs)

if __name__=="__main__":
    Start()
