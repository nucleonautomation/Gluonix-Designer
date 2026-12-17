"""Static recognition of 7.x package bootstraps and dedicated drawing surfaces."""

import ast
from pathlib import Path

from Lib.L_Project import Widget_Paths

def _Program_File(Folder, Name):
    File = (Folder / "Program" / (Name + ".py")).resolve()
    if not File.is_relative_to(Folder.resolve()) or not File.is_file() or File.stat().st_size > 1024 * 1024:
        raise ValueError("Missing or unsupported local Program module " + Name)
    return ast.parse(File.read_text(encoding="utf-8-sig")).body

def Expand_Program(Tree, Folder, Warn):
    # Only inline the side-effect loader. Packages with shared state need a real port.
    Body = Tree.body
    Bootstrap = ["from Program import Variable", "Variable.Root = Root", "Variable.Global = globals()", "from Program import Main"]
    if [ast.unparse(Node) for Node in Body[1:5]] != Bootstrap or ast.unparse(Body[0]) != "from Nucleon.Runner import *":
        return
    Variables = _Program_File(Folder, "Variable")
    if [ast.unparse(Node) for Node in Variables] != ["Root = False", "Global = False"]:
        raise ValueError("Custom Program.Variable state requires a manual port.")
    Expanded, Loaded = [], {"Variable", "Main"}
    def _Expand(Name):
        for Node in _Program_File(Folder, Name):
            if isinstance(Node, ast.ImportFrom) and Node.level:
                if Node.level != 1 or Node.module or any(Alias.asname for Alias in Node.names):
                    raise ValueError("Unsupported relative Program import.")
                for Alias in Node.names:
                    if Alias.name not in Loaded:
                        if len(Loaded) >= 32:
                            raise ValueError("Too many Program modules.")
                        Loaded.add(Alias.name)
                        _Expand(Alias.name)
            elif ast.unparse(Node) not in ("Root = Variable.Root", "Global = Variable.Global"):
                Expanded.append(Node)
    _Expand("Main")
    Assigned = {Node.id for Item in Expanded for Node in ast.walk(Item)
                if isinstance(Node, ast.Name) and isinstance(Node.ctx, ast.Store)}
    if any(isinstance(Node, ast.Name) and Node.id in (Loaded - Assigned) | {"Global"} and isinstance(Node.ctx, ast.Load)
           for Item in Expanded for Node in ast.walk(Item)):
        raise ValueError("Program module references require a manual port.")
    Body[1:5] = Expanded
    Warn("Combined local Program startup modules in On_Start. Check window controls and menu layering.")

def Thread_Target(Node):
    if not isinstance(Node, ast.Call) or not isinstance(Node.func, ast.Attribute) or Node.func.attr != "start":
        return None
    Call = Node.func.value
    if not isinstance(Call, ast.Call) or not isinstance(Call.func, ast.Name) or Call.func.id != "Thread":
        return None
    Options = {Option.arg: Option.value for Option in Call.keywords}
    if Node.args or Node.keywords or Call.args or set(Options) - {"target", "daemon"}:
        return None
    Target = Options.get("target")
    return Target.id if isinstance(Target, ast.Name) else None

class Surfaces:
    def __init__(self, Document, Paths, Tree, Warn):
        self._Changes, self._Adapters, self._Warn = {}, {}, Warn
        Names = Widget_Paths(Document)
        Items = [Node for Page in Document["screens"] for Node in Page["nodes"]]
        Frames = {"Root." + Names[Item["id"]]: Item for Item in Items if Item["kind"] == "Frame"}
        self._Templates = set()
        self._Players = set()
        for Node in ast.walk(Tree):
            if not isinstance(Node, ast.Assign) or len(Node.targets) != 1 or not isinstance(Node.targets[0], ast.Name):
                continue
            Name, Call = Node.targets[0].id, Node.value
            if isinstance(Call, ast.Attribute) and Paths.get(ast.unparse(Call)) in Frames:
                self._Templates.add(Name)
            if not isinstance(Call, ast.Call) or not isinstance(Call.func, ast.Attribute) or Call.args or Call.keywords:
                continue
            Method = Call.func.attr
            if Method not in ("Viewport", "Editor", "Player"):
                continue
            Target = Paths.get(ast.unparse(Call.func.value))
            if Target not in Frames or any(Item["parent_id"] == Frames[Target]["id"] for Item in Items):
                continue
            Kind = "Player" if Method == "Player" else "Editor"
            if Target in self._Changes and self._Changes[Target][1] != Kind:
                raise ValueError("Multiple tools share a single canvas.")
            self._Changes[Target] = (Frames[Target], Kind)
            self._Adapters[Call] = Kind
            if Kind == "Player":
                self._Players.add(Name)
        self._Kinds = set(self._Adapters.values())
        if "Editor" in self._Kinds:
            Warn("Converted the shape canvas to Editor. Check shape positions and copied option rows.")
        if "Player" in self._Kinds:
            Warn("Local video uses OpenCV without audio. Volume and mute controls retain their values only.")

    def Modules(self):
        for Kind in sorted(self._Kinds):
            File = Path(__file__).with_name("L_Legacy_" + Kind + ".py")
            yield dict(name="Legacy_" + Kind + ".py", code=File.read_text(encoding="utf-8-sig"))

    def Apply(self):
        for Item, Kind in self._Changes.values():
            Item["kind"] = "Image" if Kind == "Player" else "Editor"

    def Convert(self, Node, Path_Name, Visit):
        if Node in self._Adapters:
            Kind = self._Adapters[Node]
            Arguments = [Visit(Node.func.value)]
            if Kind == "Player":
                Arguments.insert(0, ast.Name("Root", ast.Load()))
            return ast.Call(ast.Name("_Legacy_" + Kind, ast.Load()), Arguments, [])
        if "Editor" in self._Kinds and not Node.args and not Node.keywords and Path_Name.endswith(".Copy"):
            if Path_Name[:-5] in self._Templates:
                return ast.Call(ast.Name("_Legacy_Copy", ast.Load()), [Visit(Node.func.value)], [])
        if Path_Name.endswith(".Grab") and Path_Name.startswith("Root.") and not Node.args and not Node.keywords:
            self._Warn("A neutral overlay replaces the desktop screenshot behind menus.")
            Owner = ast.unparse(Visit(Node.func.value))
            return ast.parse(f"_Legacy_Image.new('RGB', tuple({Owner}.Size()), '#E5E7EB')", mode="eval").body
        return None

    def Has_Player(self):
        return bool(self._Players)

    def Player(self, Name):
        return Name in self._Players
