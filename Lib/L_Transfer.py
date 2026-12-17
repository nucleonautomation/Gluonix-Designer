"""Compare and copy editable project data without importing or executing user modules."""

import ast
import hashlib
from copy import deepcopy
from pathlib import Path

from Lib.L_Preview import Copy_Code_Assets
from Lib.L_Project import Container_Kinds
from Lib.L_Project import Create_Screen, History, Project_Sources, Require_Project, Tree_Rows, Unique_Name, Widget_Paths

def _Rows(Page):
    Paths = {"": ""}
    Items = {}
    for Node in Tree_Rows(Page):
        Path_Name = (Paths[Node["parent_id"]] + "." + Node["name"]).lstrip(".")
        Paths[Node["id"]] = Path_Name
        Items[Path_Name] = Node
    return Items

def Compare_Pages(Left, Right):
    Source, Target = _Rows(Left), _Rows(Right)
    Rows = []
    for Name in ["", *dict.fromkeys([*Source, *Target])]:
        First, Second = (Source.get(Name), Target.get(Name)) if Name else (Left, Right)
        Changes = []
        if First and Second:
            for Group in ("props", "events"):
                A, B = First.get(Group, {}), Second.get(Group, {})
                for Key in sorted(A.keys() | B.keys()):
                    if Key not in A or Key not in B or A[Key] != B[Key] or type(A[Key]) != type(B[Key]):
                        Changes.append((Key, A.get(Key, "—"), B.get(Key, "—")))
            if First.get("kind") != Second.get("kind"):
                Changes.insert(0, ("Type", First["kind"], Second["kind"]))
        Status = "Target only" if not First else "Source only" if not Second else "Changed" if Changes else "Same"
        Rows.append((Name, First, Second, Status, Changes))
    return Rows

def Copy_Python(Source, Document, Name, Folder, Destination):
    Files = Project_Sources(Document)
    Used = {Key.casefold() for Key in Files}
    Stem = Path(Name).stem
    Target = ("Screen_" + Stem[:54] + ".py") if Name.startswith(("Screens/", "Components/")) else Name
    Index = 1
    while Target.casefold() in Used:
        Suffix = "_" + str(Index)
        Target = Stem[:63 - len(Suffix)] + Suffix + ".py"
        Index += 1
    Document.setdefault("scripts", []).append(dict(name=Target, code=Project_Sources(Source)[Name]["code"]))
    _Code_Images(Source, Document, Folder, Destination)
    Require_Project(Document)
    return Target

def _Code_Images(Source, Document, Folder, Destination):
    if Source.get("code_assets"):
        Copy_Code_Assets(Source, Folder, Destination)
        Document["code_assets"] = sorted(set(Document.get("code_assets", [])) | set(Source["code_assets"]))

def _Images(Nodes, Folder, Destination):
    if Folder.resolve() == Destination.resolve():
        return
    Assets = Destination / "Assets"
    if not Assets.resolve().is_relative_to(Destination.resolve()):
        raise ValueError("The asset directory is outside the receiving project.")
    Files = {}
    for Node in Nodes:
        Props = Node["props"]
        if not Props.get("Path"):
            continue
        File = (Folder / Props["Path"]).resolve()
        if not File.is_relative_to(Folder.resolve()) or not File.is_file():
            raise ValueError("Relink this image inside the source project before copying " + Node["name"] + ".")
        if File not in Files:
            Data = File.read_bytes()
            Key = hashlib.sha256(Data).hexdigest()[:24] + File.suffix.lower()
            Target = Assets / Key
            Assets.mkdir(parents=True, exist_ok=True)
            if Target.is_symlink():
                raise ValueError("Invalid destination image.")
            try:
                with Target.open("xb") as Output:
                    Output.write(Data)
            except FileExistsError:
                if Target.read_bytes() != Data:
                    raise ValueError("Another asset already uses " + Key)
            Files[File] = "Assets/" + Key
        Props["Path"] = Files[File]

def Copy_Properties(Page, Selected, Folder, Target, Index, Destination):
    Document = deepcopy(Target)
    Items = _Rows(Document["screens"][Index])
    Updated = []
    for Name, Source in _Rows(Page).items():
        if Source["id"] not in Selected:
            continue
        Node = Items.get(Name)
        if not Node or Node["kind"] != Source["kind"]:
            raise ValueError("Apply requires controls with matching paths and types.")
        Node["props"] = deepcopy(Source["props"])
        Updated.append(Node)
    if not Updated:
        raise ValueError("Select one or more matching controls.")
    _Images(Updated, Folder, Destination)
    Require_Project(Document)
    return Document, Index, [Item["id"] for Item in Updated], "Applied properties. Existing children and events kept."

def _Functions(Document):
    Functions, Used = {}, set()
    for File, Source in Project_Sources(Document).items():
        try:
            Tree = ast.parse(Source["code"])
        except SyntaxError as Error:
            raise ValueError(f"Fix {File} on line {Error.lineno} before copying handlers.") from Error
        for Item in Tree.body:
            if isinstance(Item, ast.FunctionDef):
                Functions[Item.name] = Item
            if isinstance(Item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                Used.add(Item.name)
            elif isinstance(Item, (ast.Import, ast.ImportFrom)):
                Used.update(Alias.asname or Alias.name.split(".")[0] for Alias in Item.names)
            else:
                Used.update(Node.id for Node in ast.walk(Item) if isinstance(Node, ast.Name) and isinstance(Node.ctx, ast.Store))
    return Functions, Used

class _Handler_References(ast.NodeTransformer):
    def __init__(self, Functions, Paths):
        self._Functions = Functions
        self._Paths = Paths

    def visit_Name(self, Node):
        if isinstance(Node.ctx, ast.Load) and Node.id in self._Functions:
            Node.id = self._Functions[Node.id]
        return Node

    def visit_Attribute(self, Node):
        Parts, Owner = [], Node
        while isinstance(Owner, ast.Attribute):
            Parts.append(Owner.attr)
            Owner = Owner.value
        if isinstance(Owner, ast.Name) and Owner.id in ("Root", "App", "app"):
            Path_Name = ".".join(reversed(Parts))
            if Path_Name in self._Paths:
                Result = ast.parse(Owner.id + "." + self._Paths[Path_Name], mode="eval").body
                Result.ctx = Node.ctx
                return Result
        return self.generic_visit(Node)

def _Handlers(Source, Target, Nodes, Paths, Folder, Destination):
    Calls = {Name for Node in Nodes for Name in Node["events"].values()}
    if not Calls:
        return ""
    Functions, Reserved = _Functions(Source)
    Target_Functions, Used = _Functions(Target)
    Pending = sorted(Calls)
    Names = {}
    while Pending:
        Name = Pending.pop(0)
        if Name in Names or Name not in Functions:
            continue
        Function = Functions[Name]
        Names[Name] = Unique_Name(Name, Used | Reserved) if Name in Used else Name
        Used.add(Names[Name])
        Pending.extend(Item.func.id for Item in ast.walk(Function)
                       if isinstance(Item, ast.Call) and isinstance(Item.func, ast.Name) and Item.func.id in Functions)
    Missing = Calls - Names.keys()
    for Node in Nodes:
        Node["events"] = {Key: Names[Name] for Key, Name in Node["events"].items() if Name in Names}
    if Names:
        Translate = _Handler_References(Names, Paths)
        Body = []
        for Name, New_Name in Names.items():
            Function = Translate.visit(Functions[Name])
            Function.name = New_Name
            Body.append(ast.unparse(Function))
        Target["code"] = Target["code"].rstrip("\n") + "\n\n" + "\n\n".join(Body) + "\n"
        _Code_Images(Source, Target, Folder, Destination)
    if Missing:
        return "Unbound missing handlers: " + ", ".join(sorted(Missing))
    return "Review copied handlers in main.py for imports, state and references outside the selection."

def Transfer(Source, Source_Index, Selection, Folder, Target, Target_Index, Destination,
             Parent="", Whole=False, Match=False, Same_Project=False, Share_Classes=True):
    """Build a validated copy first. The caller commits the result as one undo step."""
    Document = deepcopy(Target)
    Model = History(Document)
    Page = Source["screens"][Source_Index]
    Output = Document["screens"][Target_Index]
    Nodes = Page["nodes"] if Whole else History(Source).Branch(Page, Selection)
    if not Whole and not Nodes:
        raise ValueError("Choose at least one source control.")
    if Whole:
        Name = Page["name"]
        Output = Create_Screen(Unique_Name(Name, Model.Names()) if Name in Model.Names() else Name)
        Output["props"] = deepcopy(Page["props"])
        Document["screens"].append(Output)
        Target_Index = len(Document["screens"]) - 1
    Parents = None
    if Match and not Whole:
        Target_Rows = _Rows(Output)
        Parents = {Item["id"]: Target_Rows[Path_Name]["id"] for Path_Name, Item in _Rows(Page).items()
                   if Path_Name in Target_Rows and Target_Rows[Path_Name]["kind"] in Container_Kinds}
    Start = len(Output["nodes"])
    if not Same_Project:
        from Lib.L_Design import Theme_Page
        Resolved = {Item["id"]: Item for Item in Theme_Page(Source, Page)["nodes"]}
        Nodes = [deepcopy(Resolved[Node["id"]]) for Node in Nodes]
        for Node in Nodes:
            for Key in ("part", "component", "tokens"):
                Node.pop(Key, None)
    Selected = Model.Paste(Output, Nodes, Parent, Offset=False, Parents=Parents)
    Added = Output["nodes"][Start:]
    if not Same_Project:
        from Lib.L_Template import Copy_Classes
        Copy_Classes(Source,Document,Added,Share=Share_Classes)
        if any(Node.get("template",{}).get("imported") for Node in Added):
            Document.setdefault("options",{})["imported_templates"] = True
    _Images(Added, Folder, Destination)
    Message = ""
    if not Same_Project:
        Old, New = Widget_Paths(Source), Widget_Paths(Document)
        Paths = {Old[Item["id"]]: New[Copy["id"]] for Item, Copy in zip(Nodes, Added)}
        Paths[Page["name"]] = Output["name"]
        Message = _Handlers(Source, Document, Added, Paths, Folder, Destination)
    Require_Project(Document)
    return Document, Target_Index, Selected, Message
