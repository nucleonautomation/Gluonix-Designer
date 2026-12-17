"""Gluonix Python source folders. Only literal design declarations are parsed."""

import ast
import os
import re
import tempfile
from pathlib import Path

from Lib.L_Project import Container_Kinds
from Lib.L_Project import Require_Identifier, Require_Project, Require_Script_Name, Widget_Kinds
from Lib.L_Version import Version

_Header = "# Gluonix Python project 1"
_Screen = "# Gluonix screen 1"
_Boundary = "# --- Custom Python ---\n"
_Local_Launch = """if __name__ == "__main__":
    import sys
    from pathlib import Path
    for Folder in Path(__file__).resolve().parents:
        if (Folder / "Lib/L_Runtime.py").is_file():
            sys.path.insert(0, str(Folder))
            break
    from Lib.L_Runtime import Main
    Main(__file__)
    raise SystemExit
"""

# Projects saved outside a checkout can use the installed runtime. Keep the original launcher readable.
_Designer_Launch = _Local_Launch.replace("    from Lib.L_Runtime import Main", """    else:
        from gluonix import Run
        Run(__file__)
        raise SystemExit
    from Lib.L_Runtime import Main""")
# Retain the first nested-runtime launcher for existing standalone exports.
_Bundled_Launch = """if __name__ == "__main__":
    import sys
    from pathlib import Path
    Runtime_Folder = Path(__file__).resolve().parent / "Runtime"
    for Module in ("Lib/__init__.py", "Lib/L_Runtime.py", "UI/__init__.py"):
        if not (Runtime_Folder / Module).is_file():
            raise SystemExit(f"Missing Runtime/{Module}. Copy the complete exported folder.")
    sys.path.insert(0, str(Runtime_Folder))
    from Lib.L_Runtime import Main
    Main(__file__)
    raise SystemExit
"""
# Only a missing runtime folder triggers the installed fallback. Broken copies
# must not silently mix local modules with a different Python installation.
_Export_Launch = """if __name__ == "__main__":
    import sys
    from pathlib import Path
    Runtime_Folder = Path(__file__).resolve().parent / "Runtime"
    if Runtime_Folder.exists():
        for Module in ("Lib/__init__.py", "Lib/L_Runtime.py", "UI/__init__.py"):
            if not (Runtime_Folder / Module).is_file():
                raise SystemExit(f"Missing Runtime/{Module}. Copy the complete exported folder.")
        sys.path.insert(0, str(Runtime_Folder))
        from Lib.L_Runtime import Main
    else:
        try:
            from Gluonix import Main
        except ImportError as Error:
            if Error.name != "Gluonix":
                raise
            raise SystemExit(f'Install the runtime with "{sys.executable}" -m pip install Gluonix=={Application.Designer}') from None
    Main(__file__)
    raise SystemExit
"""
# Ordinary source projects can also resolve a development checkout above them.
_Launch = _Export_Launch.replace("    else:\n        try:", """    elif (Folder := next((Path_Item for Path_Item in Runtime_Folder.parents if (Path_Item / "Lib/L_Runtime.py").is_file()), None)) is not None:
        sys.path.insert(0, str(Folder))
        from Lib.L_Runtime import Main
    else:
        try:""")
_Launchers = {ast.dump(ast.parse(Text).body[0]) for Text in
              (_Local_Launch, _Designer_Launch, _Bundled_Launch, _Launch, _Export_Launch)}

def Is_Source(File):
    File = Path(File)
    if File.is_dir():
        File = File / "Main.py"
    if File.name.lower() != "main.py" or not File.is_file():
        return False
    with File.open("rb") as Stream:
        return Stream.readline(100).rstrip().removeprefix(b"\xef\xbb\xbf") == _Header.encode()

def Require_Screen_Name(Name):
    Require_Identifier(Name)
    if re.fullmatch("con|prn|aux|nul|com[1-9]|lpt[1-9]", Name, re.I):
        raise ValueError(f"Choose a portable screen filename instead of {Name}.")
    return Name

def _Require_Path(Folder, Key):
    File = Folder / Key
    if Path(Key).anchor or ".." in Path(Key).parts or File.resolve() != Folder.resolve() / Key or File.is_symlink():
        raise ValueError("Project files must be located inside the project without links.")
    return File

def _Literal(Value):
    try:
        return ast.literal_eval(Value)
    except (TypeError, ValueError, SyntaxError) as Error:
        raise ValueError("Use literal values in screen and project declarations.") from Error

def _Declarations(File, Header):
    Text = File.read_text(encoding="utf-8-sig")
    Prefix, Marker, Code = Text.partition(_Boundary)
    if not Marker or not Prefix.startswith(Header + "\n"):
        raise ValueError(f"{File.name} is missing its Gluonix header or custom Python boundary.")
    Body = ast.parse(Prefix, filename=str(File)).body
    if Header == _Header:
        if len(Body) != 2 or ast.dump(Body[-1]) not in _Launchers:
            raise ValueError("Keep the generated launcher intact. Put user Python below the marker.")
        Body.pop()
    if len(Body) != 1 or not isinstance(Body[0], ast.ClassDef):
        raise ValueError(f"Expected a single design class in {File.name}.")
    Class = Body[0]
    if Class.bases or Class.keywords or Class.decorator_list:
        raise ValueError("Use a plain class for design declarations.")
    Fields, Design = {}, None
    for Item in Class.body:
        if isinstance(Item, ast.FunctionDef) and Item.name == "Design" and Design is None:
            if Item.decorator_list or ast.unparse(Item.args) != "self, UI":
                raise ValueError("Expected def Design(self, UI).")
            Design = Item.body
        elif isinstance(Item, ast.Assign) and len(Item.targets) == 1 and isinstance(Item.targets[0], ast.Name):
            Key = Item.targets[0].id
            if Key in Fields:
                raise ValueError("Duplicate declaration " + Key)
            Fields[Key] = _Literal(Item.value)
        else:
            raise ValueError(f"Unsupported declaration in {File.name} on line {Item.lineno}.")
    return Class.name, Fields, Design, Code

def _Read_Screen(File, Name, Components=None):
    Title, Fields, Design, Code = _Declarations(File, _Screen)
    Settings = Fields.pop("Settings", {})
    if Title != Name or Design is None or set(Fields) != {"ID", "Properties"}:
        raise ValueError(f"Check the screen class, ID and Properties in {File.name}.")
    Nodes, Frames = [], {"self": ("", "")}
    if len(Design) == 1 and isinstance(Design[0], ast.Pass):
        Design = []
    for Item in Design:
        Error = f"Unsupported widget declaration in {File.name} on line {Item.lineno}."
        if not isinstance(Item, ast.Assign) or len(Item.targets) != 1 or not isinstance(Item.targets[0], ast.Attribute):
            raise ValueError(Error)
        Target, Call = Item.targets[0], Item.value
        Owner = ast.unparse(Target.value)
        if not isinstance(Call, ast.Call) or Call.args or Owner not in Frames:
            raise ValueError(Error)
        if not isinstance(Call.func, ast.Attribute) or ast.unparse(Call.func.value) != "UI" or Call.func.attr not in Widget_Kinds:
            raise ValueError(Error)
        Props = {Pair.arg: _Literal(Pair.value) for Pair in Call.keywords}
        if None in Props or len(Props) != len(Call.keywords) or "ID" not in Props:
            raise ValueError(Error)
        Parent, Parent_ID = Frames[Owner]
        Node = dict(id=Props.pop("ID"), name=Target.attr, kind=Call.func.attr, parent=Parent, parent_id=Parent_ID,
                    events=Props.pop("Events", {}), props=Props)
        if Props.pop("Legacy_Alias", False):
            Node["legacy_alias"] = True
        Metadata = Props.pop("Gluonix", {})
        for Key in ("tokens", "layout", "component", "style", "template"):
            if Key in Metadata:
                Node[Key] = Metadata[Key]
        Nodes.append(Node)
        if "component" in Node:
            from Lib.L_Design import Expand_Component
            if not Components or Node["component"] not in Components:
                raise ValueError("Missing component definition.")
            Nodes.extend(Expand_Component(Node, Components[Node["component"]], Metadata.get("members", {})))
        if Node["kind"] in Container_Kinds:
            Frames[ast.unparse(Target)] = (Node["name"], Node["id"])
    if "order" in Settings:
        Order = {Key: I for I, Key in enumerate(Settings["order"])}
        Nodes.sort(key=lambda Node: Order.get(Node["id"], len(Order)))
    Page = dict(id=Fields["ID"], name=Name, props=Fields["Properties"], nodes=Nodes, code=Code)
    if "tokens" in Settings:
        Page["tokens"] = Settings["tokens"]
    return Page

def Read_Source(File):
    Folder = File.parent
    Title, Fields, Design, Code = _Declarations(_Require_Path(Folder, "Main.py"), _Header)
    if Title != "Application" or Design or not {"Name", "Screens", "Scripts", "Designer"} <= Fields.keys():
        raise ValueError("Check Application in Main.py.")
    Document = dict(format=1, title=Fields.pop("Name"), designer=Fields.pop("Designer"), code=Code, screens=[])
    Names = Fields.pop("Screens")
    if not isinstance(Names, (tuple, list)) or not all(isinstance(Name, str) for Name in Names):
        raise ValueError("Screens must be a list of names.")
    if len(set(Name.casefold() for Name in Names)) != len(Names):
        raise ValueError("Screen filenames must be distinct ignoring case.")
    Components = {}
    for Name in Fields.pop("Components", []):
        Target = _Require_Path(Folder, f"Components/{Require_Screen_Name(Name)}.py")
        Components[Name] = _Read_Screen(Target, Name)
    if Components:
        Document["components"] = list(Components.values())
    for Name in Names:
        Path_Name = f"Screens/{Require_Screen_Name(Name)}.py"
        Document["screens"].append(_Read_Screen(_Require_Path(Folder, Path_Name), Name, Components))
    Scripts = Fields.pop("Scripts")
    if not isinstance(Scripts, (tuple, list)):
        raise ValueError("Scripts must be a list of Python filenames.")
    for Name in Scripts:
        Path_Name = "Scripts/" + Require_Script_Name(Name)
        Document.setdefault("scripts", []).append(dict(name=Name, code=_Require_Path(Folder, Path_Name).read_text(encoding="utf-8-sig")))
    for Key, Field in (("migration", "Migration"), ("code_assets", "Code_Assets"), ("options", "Options")):
        if Field in Fields:
            Document[Key] = Fields.pop(Field)
    if Fields:
        raise ValueError("Unknown Application fields in Main.py.")
    return Require_Project(Document)

_Property_Order = ("ID", "Left", "Top", "Width", "Height", "Mode", "Title", "Text", "Value", "Path",
                   "Background", "Foreground", "Font_Family", "Font_Size", "Font_Bold", "Font_Italic",
                   "Border_Size", "Border_Color")
_Property_Rank = {Name: Position for Position, Name in enumerate(_Property_Order)}

def _Property_Key(Name):
    return _Property_Rank.get(Name, len(_Property_Order)), Name

def _Declaration(Value, Depth, Ordered=False):
    # Only schema-owned maps can be reordered. User data and sequences retain their iteration order.
    if not Value or not isinstance(Value, (dict, list)):
        return repr(Value)
    Space = "    " * Depth
    if isinstance(Value, dict):
        Keys = sorted(Value, key=_Property_Key) if Ordered else Value
        Lines = [f"{Key!r}: {_Declaration(Value[Key], Depth+1, Ordered and Key in ('tokens', 'layout', 'members'))}," for Key in Keys]
        Start, End = "{", "}"
    else:
        Lines = [_Declaration(Item, Depth+1) + "," for Item in Value]
        Start, End = "[", "]"
    return Start + "".join("\n" + Space + "    " + Line for Line in Lines) + "\n" + Space + End

def _Screen_Text(Page):
    Lines = [_Screen, "", f"class {Page['name']}:", f"    ID = {Page['id']!r}",
             f"    Properties = {_Declaration(Page['props'], 1, True)}", "", "    def Design(self, UI):"]
    Settings = {}
    if "tokens" in Page:
        Settings["tokens"] = Page["tokens"]
    if any("part" in Item for Item in Page["nodes"]):
        Settings["order"] = [Item["id"] for Item in Page["nodes"]]
    if Settings:
        Lines.insert(5, f"    Settings = {_Declaration(Settings, 1, True)}")
    Paths = {"": "self"}
    for Node in Page["nodes"]:
        if "part" in Node:
            continue
        Path_Name = Paths[Node["parent_id"]] + "." + Node["name"]
        Paths[Node["id"]] = Path_Name
        Lines.append(f"        {Path_Name} = UI.{Node['kind']}(")
        Values = {"ID": Node["id"], **{Key: Node["props"][Key] for Key in sorted(Node["props"], key=_Property_Key)}}
        Metadata = {Key: Node[Key] for Key in ("tokens", "layout", "component", "style", "template") if Key in Node}
        if "component" in Node:
            from Lib.L_Design import Component_Items
            Metadata["members"] = {Item["part"]: Item["id"] for Item in Component_Items(Page, Node)}
        if Metadata:
            Values["Gluonix"] = Metadata
        if Node.get("legacy_alias"):
            Values["Legacy_Alias"] = True
        if Node["events"]:
            Values["Events"] = Node["events"]
        for Key, Value in Values.items():
            Lines.append(f"            {Key}={_Declaration(Value, 3, Key in ('Events', 'Gluonix'))},")
        Lines.append("        )")
    if not Page["nodes"]:
        Lines.append("        pass")
    return "\n".join(Lines) + "\n\n" + _Boundary + Page.get("code", "")

def _Sources(Document, Exported=False):
    Screens = [Require_Screen_Name(Page["name"]) for Page in Document["screens"]]
    Scripts = [Item["name"] for Item in Document.get("scripts", [])]
    Fields = dict(Name=Document["title"], Designer=Document.get("designer", Version), Screens=Screens, Scripts=Scripts)
    for Key, Field in (("migration", "Migration"), ("code_assets", "Code_Assets"), ("options", "Options")):
        if Key in Document:
            Fields[Field] = Document[Key]
    if Document.get("components"):
        Fields["Components"] = [Require_Screen_Name(Item["name"]) for Item in Document["components"]]
    Header = [_Header, "", "class Application:"] + [f"    {Key} = {_Declaration(Value, 1, Key == 'Options')}" for Key, Value in Fields.items()]
    Files = {f"Screens/{Page['name']}.py": _Screen_Text(Page) for Page in Document["screens"]}
    for Item in Document.get("components", []):
        Files["Components/" + Item["name"] + ".py"] = _Screen_Text(Item)
    for Item in Document.get("scripts", []):
        Files["Scripts/" + Require_Script_Name(Item["name"])] = Item["code"]
    Launcher = _Export_Launch if Exported else _Launch
    Files["Main.py"] = "\n".join(Header) + "\n\n" + Launcher + "\n" + _Boundary + Document["code"]
    return Files

def _Stage(Document, Folder, Resources, Images, Exported):
    for Key, Text in _Sources(Document, Exported).items():
        File = Folder / Key
        File.parent.mkdir(parents=True, exist_ok=True)
        File.write_bytes(Text.encode("utf-8"))
    Expected = Document.copy()
    if Expected.get("scripts") == []:
        Expected.pop("scripts")
    if Read_Source(Folder / "Main.py") != Expected:
        raise ValueError("The Python files could not preserve all project fields.")
    for Key, Data in (Images or {}).items():
        File = _Require_Path(Folder, Key)
        File.parent.mkdir(parents=True, exist_ok=True)
        File.write_bytes(Data)
    if Resources:
        Paths = set(Document.get("code_assets", []))
        for Page in Document["screens"] + Document.get("components", []):
            Paths.update(Node["props"]["Path"] for Node in Page["nodes"] if Node["props"].get("Path"))
        for Key in Paths:
            File = (Resources / Key).resolve()
            if not File.is_relative_to(Resources.resolve()) or Path(Key).anchor or ".." in Path(Key).parts:
                raise ValueError("Relink assets inside the source project before saving a copy.")
            Target = _Require_Path(Folder, Key)
            Target.parent.mkdir(parents=True, exist_ok=True)
            with Target.open("xb") as Output:
                Output.write(File.read_bytes())

def Save_Source(Document, File, Replace=False, Resources=None, Images=None):
    Require_Project(Document)
    Folder = File.parent.resolve()
    if not Replace and Folder.exists():
        raise FileExistsError(Folder)
    Folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".gluonix-", dir=Folder.parent) as Work:
        Staging = Path(Work) / "Project"
        # An in-place edit keeps the bundled launcher. Save As creates a regular project.
        Exported = False
        if Replace:
            Header = _Require_Path(Folder, "Main.py").read_text(encoding="utf-8-sig").partition(_Boundary)[0]
            Exported = any(Header.endswith(Launcher + "\n") for Launcher in (_Export_Launch, _Bundled_Launch))
        _Stage(Document, Staging, Resources, Images, Exported)
        if not Replace:
            Staging.rename(Folder)
            return
        Previous = Read_Source(Folder / "Main.py")
        Old, New = _Sources(Previous, Exported), _Sources(Document, Exported)
        # A case-only rename can reference the same file twice on Windows.
        Previous_Paths = {Folder / Key for Key in Old}
        New_Paths = {Folder / Key for Key in New}
        Originals, Written = {}, []
        for Key in dict.fromkeys([*Old, *New]):
            Target = _Require_Path(Folder, Key)
            if Target.exists() and Target not in Previous_Paths:
                raise FileExistsError(f"Refusing to overwrite unrelated file {Key}")
            Originals[Key] = Target.read_bytes() if Target.exists() else None
        try:
            for Key in dict.fromkeys([*New, *Old]):
                Target = Folder / Key
                if Key in New and Key in Old and New[Key].encode("utf-8") == Originals[Key]:
                    continue
                if Key in New:
                    Target.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(Staging / Key, Target)
                elif Target not in New_Paths:
                    Target.unlink()
                else:
                    continue
                Written.append(Key)
        except OSError:
            for Key in reversed(Written):
                if Originals[Key] is None:
                    (Folder / Key).unlink(missing_ok=True)
                else:
                    (Folder / Key).write_bytes(Originals[Key])
            raise

