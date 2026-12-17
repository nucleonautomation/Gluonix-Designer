"""Optional Pyright diagnostics on a private snapshot of the shared project scope."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from Lib.L_Preview import Temporary_Root

def Check(Sources, Templates, Report):
    Tool = shutil.which("pyright") or shutil.which("basedpyright")
    if not Tool:
        raise ValueError("Install Pyright or basedpyright on the Designer PATH to enable type checks.")
    with tempfile.TemporaryDirectory(dir=Temporary_Root,prefix="TypeCheck-") as Folder:
        Root = Path(Folder)
        Units,Offsets = {},{}
        for Number,(Name,Text) in enumerate(Sources.items()):
            File = "Template"+str(Number)+".py" if Name in Templates else "Project.py"
            Parts = Units.setdefault(File,[])
            First = Offsets.get(File,0)
            Parts.append((Name,Text,First))
            Offsets[File] = First+Text.count("\n")+1
            Report("Preparing type check",Name,Number+1,len(Sources))
        for File,Parts in Units.items():
            (Root/File).write_text("\n".join(Text for Name,Text,First in Parts),encoding="utf8")
        Config = dict(typeCheckingMode="basic",include=list(Units),reportMissingTypeStubs=False)
        (Root/"pyrightconfig.json").write_text(json.dumps(Config),encoding="utf8")
        Report("Checking types","",len(Sources),len(Sources))
        Result = subprocess.run([Tool,"--outputjson","--project","pyrightconfig.json"],cwd=Folder,
                stdin=subprocess.DEVNULL,capture_output=True,encoding="utf8",timeout=90,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if Result.returncode not in (0,1) or not Result.stdout.strip():
            raise ValueError(Result.stderr[:300] or "Type checker failed.")
        Issues = []
        for Item in json.loads(Result.stdout)["generalDiagnostics"]:
            Row = Item["range"]["start"]["line"]
            for Name,Text,First in reversed(Units.get(Path(Item["file"]).name,[])):
                if Row>=First:
                    Issues.append(("Pyright   "+Item["message"].replace("\n"," "),Name,Row-First+1))
                    break
        return Issues
