"""Static project import diagnostics. Never import the modules being checked."""

import ast
from functools import lru_cache
from importlib import metadata
from importlib.machinery import PathFinder
from pathlib import Path
import sys

Packages = {"cv2":"opencv-python","PIL":"Pillow","yaml":"PyYAML","OpenGL":"PyOpenGL","sklearn":"scikit-learn",
            "bs4":"beautifulsoup4","Crypto":"pycryptodome","winpty":"pywinpty","serial":"pyserial",
            "numpy":"numpy","scipy":"scipy","requests":"requests","trimesh":"trimesh","pyte":"pyte",
            "websockets":"websockets","PyCeler":"PyCeler","Cython":"Cython","pandas":"pandas"}

@lru_cache(maxsize=1)
def Distributions():
    return metadata.packages_distributions()

def Search_Paths(Folder, Interpreter, Extra=()):
    Folder = Path(Folder).absolute()
    Paths = [Folder,Folder/"Scripts",Folder/"Runtime",*Extra]
    if str(Interpreter)==sys.executable:
        Paths.extend(Path(Value) for Value in sys.path if Value)
    else:
        # Look inside the chosen environment without launching its interpreter or processing .pth code.
        Binary = Path(Interpreter).absolute()
        Home = Binary.parent.parent if Binary.parent.name.lower() in ("scripts","bin") else Binary.parent
        Paths.extend([Home/"Lib",Home/"Lib/site-packages",Home/"DLLs"])
        for Base in (Home/"lib",Home/"lib64"):
            for Version in Base.glob("python3.*"):
                Paths.extend([Version,Version/"site-packages",Version/"dist-packages",Version/"lib-dynload"])
        Config = Home/"pyvenv.cfg"
        if Config.is_file() and "include-system-site-packages = true" in Config.read_text(errors="replace").lower():
            Paths.extend(Path(Value) for Value in sys.path if "site-packages" in Value or "dist-packages" in Value)
    return list(dict.fromkeys(str(Path(Value).absolute()) for Value in Paths if Path(Value).exists()))

def _Available(Name, Paths):
    Root = Name.split(".")[0]
    if Root in sys.stdlib_module_names or Root in sys.builtin_module_names or Root in ("UI","Lib","Gluonix"):
        return True
    # PathFinder bypasses parent imports performed by importlib.util.find_spec on dotted names.
    Prefix = ""
    for Part in Name.split("."):
        Prefix = Prefix+"."+Part if Prefix else Part
        try:
            Spec = PathFinder.find_spec(Prefix,Paths)
        except (KeyError,ValueError,ImportError,OSError):
            return None
        if Spec is None:
            return False
        if Prefix!=Name:
            if Spec.submodule_search_locations is None:
                return None
            Paths = list(Spec.submodule_search_locations)
    return True

def Imports(Text):
    try:
        Tree = ast.parse(Text)
    except (SyntaxError,ValueError,RecursionError):
        return
    Lines = Text.splitlines(keepends=True)
    Starts = [0]
    for Line in Lines:
        Starts.append(Starts[-1]+len(Line))
    Optional = set()
    for Block in ast.walk(Tree):
        if isinstance(Block,(ast.Try,ast.If)) or type(Block).__name__=="TryStar":
            Optional.update(ast.walk(Block))
    for Node in ast.walk(Tree):
        if isinstance(Node,ast.Import):
            Items = [(Alias,Alias.name) for Alias in Node.names]
        elif isinstance(Node,ast.ImportFrom) and Node.module and not Node.level:
            Items = [(Node,Node.module)]
        else:
            continue
        for Item,Name in Items:
            Row = Item.lineno
            Column = len(Lines[Row-1].encode()[:Item.col_offset].decode())
            Start = Starts[Row-1]+Column
            if isinstance(Item,ast.ImportFrom):
                Start = Text.find(Name,Start,Starts[Node.end_lineno])
                if Start<0:
                    continue
            yield Name,Row,Start,Start+len(Name),Node in Optional

def Import_Marks(Text, Folder, Interpreter=sys.executable, Extra=(), Ignored=(), Local=()):
    Paths = Search_Paths(Folder,Interpreter,Extra)
    Marks = []
    for Name,Row,Start,End,Optional in Imports(Text):
        if Name in Ignored or Name.split(".")[0] in Local:
            continue
        Available = _Available(Name,Paths)
        if Available:
            continue
        Warning = Optional or Available is None
        Message = ("Check conditional or dynamic import " if Warning else "Cannot resolve import ")+Name
        Marks.append((Row,Message,Start,End,"warning" if Warning else "error",Name))
    return sorted(Marks)

def Project_Imports(Document):
    from Lib.L_Project import Project_Sources
    return sorted({Name.split(".")[0] for Source in Project_Sources(Document).values()
                   for Name,Row,Start,End,Optional in Imports(Source["code"]) if not Optional})

def Requirements(Document, Folder):
    Names = set()
    Local = {Path(Item["name"]).stem for Item in Document.get("scripts",[])}
    for Name in Project_Imports(Document):
        if Name in Local or _Available(Name,[str(Folder),str(Path(Folder)/"Scripts")]):
            continue
        if Name in Packages:
            Names.add(Packages[Name])
        else:
            Choices = Distributions().get(Name,[])
            if len(Choices)==1:
                Names.add(Choices[0])
    return sorted(Names,key=str.lower)
