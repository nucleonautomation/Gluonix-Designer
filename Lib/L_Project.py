"""Versioned project data. Editing, loading and saving never execute project code."""

import ast
import json
import keyword
import os
import re
import uuid
from copy import deepcopy
from pathlib import Path

from Lib.L_Version import Version
from UI.X_Control_Values import Defaults, Sizes, Require_Control
from UI.X_Picker_Values import Pickers, Require_Value
from UI.X_Regions import Containers as Pane_Containers, Pane_Names, Require_Layout

Container_Kinds = ("Frame",*Pane_Containers)

Ink = "#182442"
Accent = "#5146DE"
Widget_Groups = {
    "Layout": "Frame Line",
    "Basics": "Label Button Entry Text Image Compound",
    "Inputs": "Check Switch Radio Select List Scale Knob",
    "Data": "Bar Circular Tree Table Chart Log",
    "Advanced": "Code Dynamic Editor Flowchart Scene Terminal",
    "Workspace": "Splitter Dock Tabs Accordion Command_Palette",
    "Pickers": " ".join(Pickers)+" Font_Picker",
    "Fields": "Number Masked_Entry Combo_Box Tags Property_Grid",
    "Navigation": "Toolbar Status_Bar Breadcrumb LED",
    "Keyboards": "Keyboard Number_Pad",
}
Widget_Sizes = {
    **Sizes,
    "Frame": (256, 160),
    "Line": (180, 2),
    "Command_Palette": (380,290),
    "Terminal": (480,240),
    **{Kind: (244 if Kind=="Date_Time_Picker" else 204,38) for Kind in Pickers},
    **{Name:(340,210) for Name in Pane_Containers},
    "Label": (140, 32),
    "Entry": (190, 38),
    "Text": (210, 90),
    "Image": (120, 100),
    "Switch": (66, 32),
    "List": (190, 144),
    "Scale": (180, 34),
    "Knob": (92, 92),
    "Circular": (92, 92),
    "Bar": (200, 12),
    **{Key_Name: (320, 200) for Key_Name in "Tree Code Table Chart Log Dynamic Editor Flowchart Scene".split()},
}
Widget_Kinds = [Key_Name for G in Widget_Groups.values() for Key_Name in G.split()]
Widget_Events = (
    "On_Click",
    "On_Double_Click",
    "On_Change",
    "On_Release",
    "On_Right_Click",
    "On_Hover_In",
    "On_Hover_Out",
    "On_Key",
    "On_Focus_In",
    "On_Focus_Out",
)
Geometry_Keys = ("Left", "Top", "Width", "Height")

def Create_Widget(Kind, Name, X, Y, Width=None, Height=None, Parent="", **Properties):
    Default_Width, Default_Height = Widget_Sizes.get(Kind, (132, 40))
    Config = dict(Left=X, Top=Y, Width=Width or Default_Width, Height=Height or Default_Height, Mode="Place")
    if Kind in ("Label", "Button", "Compound"):
        Config.update(Value=Kind, Foreground=Ink, Font_Size=11, Font_Family="Segoe UI")
    if Kind in ("Check", "Radio"):
        Config.update(Text=Kind)
    if Kind == "Button":
        Config.update(Background=Accent, Foreground="#FFFFFF", Border_Radius=7)
    if Kind in ("Entry", "Text", "Select", "List", "Frame"):
        Config.update(Background="#FFFFFF", Border_Size=1, Border_Color="#C9D2E2", Border_Radius=5)
    if Kind == "Entry":
        Config.update(Placeholder="Type here", Align="left", Padding=7)
    if Kind in ("Image", "Dynamic", "Editor"):
        Config.update(Background="#DFE7F5")
    if Kind == "Bar":
        Config.update(Progress=60, Background="#E5E9F6", Foreground=Accent)
    if Kind in Pane_Containers or Kind=="Command_Palette":
        Config.update(Background="#FFFFFF",Foreground=Ink,Accent=Accent)
    if Kind=="Splitter":
        Config.update(Orientation="Horizontal",Split="50%",Divider_Size=7)
    if Kind=="Dock":
        Config.update(Side="Left",Split="32%",Collapsed=False,Divider_Size=13)
    if Kind in ("Tabs","Accordion"):
        Config.update(Choices="First, Second", Active="First",Header_Size=34)
    if Kind=="Command_Palette":
        Config.update(Title="Commands",Choices="Open, Save, Close",Placeholder="Filter commands")
    if Kind in Defaults:
        Config.update(Background="#FFFFFF",Foreground=Ink,Accent=Accent,**Defaults[Kind])
    if Kind in Pickers:
        Config.update(Value="", Background="#FFFFFF", Foreground=Ink, Accent=Accent, Border_Color="#CAD1E0")
    if Kind in ("Select", "List"):
        Config["Choices"] = "First, Second, Third"
    Config.update(Properties)
    return dict(id=uuid.uuid4().hex, kind=Kind, name=Name, parent=Parent, props=Config, events={})

def Set_Pane(Node, Parent, Preferred=None):
    if Parent and Parent["kind"] in Pane_Containers:
        Keys = Pane_Names(Parent["kind"],Parent["props"])
        if not Keys:
            raise ValueError("Add at least one named pane.")
        Node["props"]["Pane"] = Preferred if Preferred in Keys else Parent["props"].get("Active") or Keys[0]
    else:
        Node["props"].pop("Pane",None)

def Create_Screen(Name="Main"):
    return dict(id=uuid.uuid4().hex, name=Name, props=dict(Width=520, Height=388, Background="#FFFFFF"), nodes=[], code="")

def Create_Project(Demo=False, Auto_Theme=True):
    Page = Create_Screen()
    Document = dict(
        format=1,
        designer=Version,
        title="Untitled",
        screens=[Page],
        code="# Shared Python and On_Start(Root) go here. Open Screens for screen handlers.\n",
    )
    if Auto_Theme:
        Document["options"] = {"theme":"Auto"}
    if Demo:
        Document["title"] = "Daily goal"
        Page["nodes"] = [
            Create_Widget(
                "Label",
                "Kicker",
                42,
                32,
                220,
                24,
                Value="DAILY GOAL",
                Align="left",
                Foreground=Accent,
                Font_Weight="bold",
                Font_Size=10,
            ),
            Create_Widget(
                "Label",
                "Title",
                42,
                65,
                430,
                50,
                Value="Water tracker",
                Align="left",
                Font_Size=25,
                Font_Weight="bold",
            ),
            Create_Widget(
                "Label",
                "Hint",
                43,
                119,
                430,
                28,
                Value="Keep track of your daily water intake.",
                Align="left",
                Font_Size=12,
                Foreground="#66728A",
            ),
            Create_Widget(
                "Frame",
                "Summary",
                44,
                169,
                432,
                100,
                Background="#F1F3FF",
                Border_Size=0,
                Border_Radius=12,
            ),
            Create_Widget(
                "Label",
                "Count",
                20,
                12,
                220,
                38,
                "Summary",
                Value="3 of 8 glasses",
                Align="left",
                Font_Size=14,
                Font_Weight="bold",
            ),
            Create_Widget(
                "Label",
                "Percent",
                316,
                12,
                96,
                38,
                "Summary",
                Value="38%",
                Align="right",
                Foreground=Accent,
                Font_Weight="bold",
            ),
            Create_Widget(
                "Bar",
                "Meter",
                20,
                62,
                392,
                10,
                "Summary",
                Progress=37.5,
                Background="#D9DDF6",
                Border_Radius=5,
            ),
            Create_Widget("Button", "Add", 44, 298, 298, 48, Value="+   Add a glass", Font_Weight="bold"),
            Create_Widget(
                "Button",
                "Reset",
                356,
                298,
                120,
                48,
                Value="Reset",
                Background="#EEF0F6",
                Foreground=Ink,
            ),
        ]
        Page["nodes"][-2]["events"]["On_Click"] = "Add_Glass"
        Page["nodes"][-1]["events"]["On_Click"] = "Reset_Goal"
        Page["code"] = """# State belongs to this window or browser tab.
def Update(Root, Glasses):
    Root.State['count'] = Glasses
    Root.Main.Summary.Count.Set(f'{Glasses} of 8 glasses')
    Root.Main.Summary.Percent.Set(f'{Glasses / 8:.0%}')
    Root.Main.Summary.Meter.Set(100 * Glasses / 8)

def Add_Glass(Root, Widget, Event):
    Update(Root, min(8, Root.State.get('count', 3) + 1))

def Reset_Goal(Root, Widget, Event):
    Update(Root, 0)
"""
    return Require_Project(Document)

def Require_Identifier(Name):
    if (
        not Name.isidentifier()
        or keyword.iskeyword(Name)
        or Name.startswith("_")
        or Name in ("show", "root", "state", "widgets", "pages", "bind", "active")
    ):
        raise ValueError("Use a unique Python identifier, e.g. Button_1")
    return Name

def Unique_Name(Prefix, Names):
    Index = 1
    while f"{Prefix}_{Index}" in Names:
        Index += 1
    return f"{Prefix}_{Index}"

def Rename_References(Source, Old, New, Is_Screen, Path=None, Unique=True, Relative=None):
    """Update literal app references without rewriting Python comments or arbitrary strings."""
    if Old == New:
        return Source
    try:
        Tree = ast.parse(Source)
    except SyntaxError as Error:
        raise ValueError(f"Fix Python syntax on line {Error.lineno} before renaming.") from Error
    Lines = Source.encode().splitlines(keepends=True)
    Starts = [0]
    for Line in Lines:
        Starts.append(Starts[-1] + len(Line))
    Edits = set()
    def _Is_App_Attribute(Node, Attribute):
        return (
            isinstance(Node, ast.Attribute)
            and isinstance(Node.value, ast.Name)
            and Node.value.id in ("app", "App", "Root")
            and (
                Node.attr == Attribute
                or Attribute in ("pages", "widgets", "show", "active")
                and Node.attr == Attribute.title()
            )
        )
    def _Replace_String(Node):
        if isinstance(Node, ast.Constant) and Node.value == Old:
            A = Starts[Node.lineno - 1] + Node.col_offset
            B = Starts[Node.end_lineno - 1] + Node.end_col_offset
            Edits.add((A, B, repr(New).encode()))
    def _Matches_Path(Node):
        if not Path or not isinstance(Node, ast.Attribute) or Node.attr != Old:
            return False
        Current = Node
        if Relative:
            for Part in reversed(Relative.split(".")):
                if not isinstance(Current,ast.Attribute) or Current.attr!=Part:
                    break
                Current = Current.value
            else:
                if isinstance(Current,ast.Name) and Current.id=="self":
                    return True
        for Part in reversed(Path.split(".")):
            if not isinstance(Node, ast.Attribute) or Node.attr != Part:
                return False
            Node = Node.value
        return isinstance(Node, ast.Name) and Node.id in ("Root", "App", "app")
    for Node in ast.walk(Tree):
        Flat = (not Is_Screen and Unique and _Is_App_Attribute(Node, Old) and Node.value.id != "Root")
        if Flat or _Matches_Path(Node):
            End = Starts[Node.end_lineno - 1] + Node.end_col_offset
            Edits.add((End - len(Old.encode()), End, New.encode()))
        Collection = "pages" if Is_Screen else "widgets"
        if (Unique or Is_Screen) and isinstance(Node, ast.Subscript) and _Is_App_Attribute(Node.value, Collection):
            _Replace_String(Node.slice)
        if isinstance(Node, ast.Call):
            if Is_Screen and _Is_App_Attribute(Node.func, "show"):
                if Node.args:
                    _Replace_String(Node.args[0])
                for Arg in Node.keywords:
                    if Arg.arg in ("name", "Name"):
                        _Replace_String(Arg.value)
            if (
                isinstance(Node.func, ast.Attribute)
                and Node.func.attr == "get"
                and (Unique or Is_Screen)
                and _Is_App_Attribute(Node.func.value, Collection)
                and Node.args
            ):
                _Replace_String(Node.args[0])
        if Is_Screen and isinstance(Node, ast.Compare) and len(Node.comparators) == 1:
            Right = Node.comparators[0]
            if _Is_App_Attribute(Node.left, "active"):
                _Replace_String(Right)
            elif _Is_App_Attribute(Right, "active"):
                _Replace_String(Node.left)
    Result = Source.encode()
    for A, B, Value in sorted(Edits, reverse=True):
        Result = Result[:A] + Value + Result[B:]
    ast.parse(Result.decode())
    return Result.decode()

def Require_Script_Name(Name):
    if isinstance(Name, str) and "/" in Name:
        Parts = Name.split("/")
        if Parts[0].casefold() in ("screens", "components"):
            raise ValueError("Use a different script folder. Screens and Components are reserved.")
        if len(Parts) > 8:
            raise ValueError("Choose a shorter script path.")
        for Part in Parts[:-1]:
            Require_Script_Name(Part + ".py")
        Require_Script_Name(Parts[-1])
        return Name
    if not isinstance(Name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,62}\.py", Name):
        raise ValueError("Use a Python filename such as Helpers.py, starting with a letter.")
    if re.fullmatch(r"main|con|prn|aux|nul|com[1-9]|lpt[1-9]", Name[:-3], re.I):
        raise ValueError("This filename is reserved.")
    return Name

def Project_Sources(Document):
    return {"main.py": Document, **{Item["name"]: Item for Item in Document.get("scripts", [])},
            **{"Screens/" + Page["name"] + ".py": Page for Page in Document["screens"]},
            **{"Components/" + Page["name"] + ".py": Page for Page in Document.get("components", [])}}

def _Identity(Node, Seed, Used):
    # A repeated read of an unsaved legacy file must produce the same IDs for conflict checks.
    if "id" not in Node:
        Node["id"] = uuid.uuid5(uuid.NAMESPACE_URL, "gluonix:" + Seed).hex
    Identity = Node["id"]
    if not isinstance(Identity, str) or not re.fullmatch("[0-9a-f]{32}", Identity) or Identity in Used:
        raise ValueError("Invalid or repeated internal ID.")
    Used.add(Identity)

def Tree_Rows(Page):
    Children = {}
    for Node in Page["nodes"]:
        Children.setdefault(Node["parent_id"], []).append(Node)
    Pending = list(reversed(Children.get("", [])))
    while Pending:
        Node = Pending.pop()
        yield Node
        Pending.extend(reversed(Children.get(Node["id"], [])))

def Widget_Paths(Document):
    Paths = {}
    for Page in Document["screens"]:
        Paths[Page["id"]] = Page["name"]
        for Node in Page["nodes"]:
            Paths[Node["id"]] = Paths[Node["parent_id"] or Page["id"]] + "." + Node["name"]
    return Paths

def Require_Project(Document):
    if Document["format"] != 1 or not Document["screens"] or not isinstance(Document["code"], str):
        raise ValueError("Unsupported Gluonix project")
    Scripts = Document.get("scripts", [])
    if not isinstance(Scripts, list):
        raise ValueError("Expected a list of Python files.")
    Files = set()
    for Script in Scripts:
        if not isinstance(Script, dict) or not isinstance(Script.get("code"), str):
            raise ValueError("Invalid Python file.")
        Name = Require_Script_Name(Script.get("name")).casefold()
        if Name in Files:
            raise ValueError("Duplicate Python filename.")
        Files.add(Name)
    Components = Document.get("components", [])
    if Components:
        from Lib.L_Source import Require_Screen_Name
        if len({Require_Screen_Name(Item["name"]).casefold() for Item in Components}) != len(Components):
            raise ValueError("Duplicate component name.")
        Require_Project(dict(format=1, screens=Components, code="",scripts=Scripts))
    Options = Document.get("options", {})
    if not isinstance(Options, dict):
        raise ValueError("Expected application options.")
    if Options:
        from Lib.L_Window import Require_Window
        Require_Window(Options.get("window",{}))
        from Lib.L_Design import Require_Themes, Themes
        Palettes = Require_Themes(Options.get("themes", Themes))
        from Lib.L_Appearance import Require_Theme
        Require_Theme(Options.get("theme","Light"),Palettes)
        if type(Options.get("theme_defaults",True)) is not bool:
            raise ValueError("Theme defaults must be True or False.")
        if not isinstance(Options.get("shortcuts", {}), dict):
            raise ValueError("Expected shortcuts mapped to handlers.")
        for Key, Handler in Options.get("shortcuts", {}).items():
            if not isinstance(Key, str) or not Key:
                raise ValueError("Enter a keyboard shortcut.")
            Require_Identifier(Handler)
    Pages, Used = set(), set()
    for Page in Document["screens"]:
        if not isinstance(Page.setdefault("code", ""), str):
            raise ValueError("Invalid screen Python.")
        Page_Name = Require_Identifier(Page["name"])
        if Page_Name in Pages:
            raise ValueError("Screen name already in use.")
        Pages.add(Page_Name)
        _Identity(Page, Page_Name, Used)
        Siblings, Containers, Legacy = set(), {"": ""}, {"": ""}
        Parents = {}
        for Node in [Page] + Page["nodes"]:
            Item = Node["props"]
            if "layout" in Node or "tokens" in Node:
                from Lib.L_Design import Require_Design
                Require_Design(Node, Options, "title" in Document)
            for Key in ("Width", "Height"):
                if not isinstance(Item[Key], int) or not 1 <= Item[Key] <= 8192:
                    raise ValueError(Key + " must be between 1 and 8192")
            if Node is Page:
                continue
            if "component" in Node and (Node["kind"] != "Frame" or Node["component"] not in {Item["name"] for Item in Components}):
                raise ValueError("Invalid component link.")
            Name = Require_Identifier(Node["name"])
            Parent = Node["parent"]
            if "parent_id" not in Node:
                Node["parent_id"] = Legacy.get(Parent)
            Owner = Node["parent_id"]
            if Node["kind"] not in Widget_Kinds or Owner not in Containers or Containers[Owner] != Parent:
                raise ValueError(f"Invalid or ambiguous parent for {Name}.")
            if (Owner, Name) in Siblings:
                raise ValueError(f"{Name} already exists under {Parent or Page_Name}.")
            Siblings.add((Owner, Name))
            if "id" not in Node:
                Node["legacy_alias"] = True
            _Identity(Node, Page["id"] + "/" + Owner + "/" + Name, Used)
            if Node["kind"] in Defaults or "Keyboard" in Item:
                Require_Control(Node["kind"],Item)
            if Node["kind"] in Pickers:
                Require_Value(Node["kind"],Item.get("Value",""))
            if Node["kind"] in Pane_Containers:
                Require_Layout(Node["kind"],Item)
                if not Pane_Names(Node["kind"],Item):
                    raise ValueError("Enter at least one page name.")
            Parent_Node = Parents.get(Owner)
            if Item.get("Pane") and (not Parent_Node or Parent_Node["kind"] not in Pane_Containers):
                raise ValueError("Only pane containers accept a Pane property.")
            if Parent_Node and Parent_Node["kind"] in Pane_Containers:
                if "Pane" not in Item:
                    Set_Pane(Node,Parent_Node)
                if Item["Pane"] not in Pane_Names(Parent_Node["kind"],Parent_Node["props"]):
                    raise ValueError("Choose an existing destination pane for "+Name)
            if Node["kind"] in Container_Kinds:
                Parents[Node["id"]] = Node
                Containers[Node["id"]] = Name
                Legacy[Name] = Node["id"] if Name not in Legacy else None
            if "template" in Node:
                from Lib.L_Template import Require_Template
                Require_Template(Node,{Script["name"] for Script in Scripts})
            for Key, Value in Node["events"].items():
                if Key not in Widget_Events and not ("template" in Node and Require_Identifier(Key).startswith("On_")):
                    raise ValueError("Unknown event")
                Require_Identifier(Value)
    return Document

def _Project_Text(Document, File_Path):
    if File_Path.suffix.lower() == ".json":
        # One source line per JSON element makes individual edits visible in a diff.
        Document = Document.copy()
        Document["screens"] = [Page.copy() for Page in Document["screens"]]
        if "components" in Document:
            Document["components"] = [Page.copy() for Page in Document["components"]]
        if "scripts" in Document:
            Document["scripts"] = [Item.copy() for Item in Document["scripts"]]
        for Source in Project_Sources(Document).values():
            Source["code"] = Source["code"].split("\n")
    return json.dumps(Document, indent=2, ensure_ascii=False, allow_nan=False) + "\n"

def _Read_Code_Lines(Document):
    if not isinstance(Document, dict) or not isinstance(Document.get("scripts", []), list):
        raise ValueError("Expected a Gluonix document with a list of Python files.")
    for Source in [Document, *Document.get("scripts", []), *Document.get("screens", []), *Document.get("components", [])]:
        if not isinstance(Source, dict):
            raise ValueError("Invalid Python file.")
        Lines = Source.get("code")
        if isinstance(Lines, list):
            if not all(isinstance(Line, str) and "\n" not in Line for Line in Lines):
                raise ValueError("Each code element must be one Python source line.")
            Source["code"] = "\n".join(Lines)
    return Document

def Save_Project(Document, File_Path, Replace=False, Resources=None):
    Require_Project(Document)
    File_Path = Path(File_Path)
    if File_Path.name.lower() == "main.py":
        from Lib.L_Source import Save_Source
        return Save_Source(Document, File_Path, Replace, Resources)
    File_Path.parent.mkdir(parents=True, exist_ok=True)
    Tmp = File_Path.with_name("." + uuid.uuid4().hex)
    try:
        Tmp.write_bytes(_Project_Text(Document, File_Path).encode("utf-8"))
        if Replace:
            os.replace(Tmp, File_Path)
        else:
            os.link(Tmp, File_Path)
    finally:
        Tmp.unlink(missing_ok=True)

def Read_Project(File_Path):
    File_Path = Path(File_Path)
    if File_Path.is_dir():
        File_Path = File_Path / "Main.py"
    if File_Path.name.lower() == "main.py":
        from Lib.L_Source import Read_Source
        return Read_Source(File_Path)
    Document = Require_Project(_Read_Code_Lines(json.loads(File_Path.read_text(encoding="utf-8-sig"))))
    if File_Path.name == "project.gluonix" and Document.get("external_code") == "main.py":
        for Name, Source in Project_Sources(Document).items():
            if Name.startswith("Screens/"):
                continue
            Folder = File_Path.parent if Name == "main.py" else File_Path.parent / "Scripts"
            Target = (Folder / Name).resolve()
            if not Target.is_relative_to(File_Path.parent.resolve()):
                raise ValueError("Source file is outside the application folder.")
            Source["code"] = Target.read_text(encoding="utf-8-sig")
    return Document

def Project_Filename(Name, JSON=False):
    Name = Name.strip()
    if not re.fullmatch(r"[\w -]{1,72}", Name) or Name.upper() in ("CON", "NUL", "PRN", "AUX"):
        raise ValueError("Use letters, spaces, numbers, - or _")
    return Name + (".gluonix.json" if JSON else ".gluonix")

class History:
    def __init__(self, Document):
        self._Document = Require_Project(Document)
        self._Past = []
        self._Future = []

    def Commit(self, Before):
        if Before == self._Document:
            return
        try:
            if self._Document.get("components"):
                from Lib.L_Design import Synchronize
                Synchronize(self._Document, Before)
            Require_Project(self._Document)
        except Exception:
            self._Document = Before
            raise
        self._Past.append(Before)
        self._Past = self._Past[-100:]
        self._Future.clear()

    def Edit_Code(self, Changes):
        # Text edits cannot alter layout or bindings. Keep only changed buffers for undo.
        Sources = Project_Sources(self._Document)
        if any(Name not in Sources or not isinstance(Value,str) for Name,Value in Changes.items()):
            raise ValueError("Invalid source edit.")
        Previous = {Name:Sources[Name]["code"] for Name,Value in Changes.items() if Sources[Name]["code"]!=Value}
        if not Previous:
            return False
        for Name in Previous:
            Sources[Name]["code"] = Changes[Name]
        self._Past.append((Previous,))
        self._Past = self._Past[-100:]
        self._Future.clear()
        return True

    def Accept_Save(self, Document):
        # Undo and redo change the design inside the newly named project.
        if self._Document["title"]!=Document["title"]:
            for Snapshot in (*self._Past,*self._Future):
                if isinstance(Snapshot,dict):
                    Snapshot["title"] = Document["title"]
        self._Document = Document

    def Step(self, Redo=False):
        Source, Target = (self._Future, self._Past) if Redo else (self._Past, self._Future)
        if Source:
            Snapshot = Source[-1]
            if isinstance(Snapshot,tuple):
                Sources = Project_Sources(self._Document)
                Target.append(({Name:Sources[Name]["code"] for Name in Snapshot[0]},))
                for Name,Text in Snapshot[0].items():
                    Sources[Name]["code"] = Text
            else:
                Target.append(self._Document)
                self._Document = Snapshot
            Source.pop()
            return True

    def Names(self, Page=None, Parent=""):
        if Page is None:
            return {Screen["name"] for Screen in self._Document["screens"]}
        return {Node["name"] for Node in Page["nodes"] if Node["parent_id"] == Parent}

    def Rename(self, Node, Name):
        Old = Node["name"]
        if Name == Old:
            return
        Require_Identifier(Name)
        Screen = "nodes" in Node
        Reserved = ("Root", "State", "Widgets", "Pages", "Active", "Show", "Bind", "Children", "Name", "Parent", "Path", "Control")
        if Name in Reserved or Screen and Name in ("After", "Close", "Shortcut", "Timer", "Inspect", "Task",
                                                   "Dispatch_UI", "Theme", "Set_Theme", "Screen_State"):
            raise ValueError("This name belongs to the application runtime.")
        Page = None if Screen else next(Page for Page in self._Document["screens"] if Node in Page["nodes"])
        if Screen:
            from Lib.L_Source import Require_Screen_Name
            Require_Screen_Name(Name)
            if any(Other is not Node and Name.casefold() == Other["name"].casefold() for Other in self._Document["screens"]):
                raise ValueError("Screen names must have distinct filenames ignoring case.")
        if Name in self.Names(Page, Node.get("parent_id", "")):
            raise ValueError("This name already exists under the same parent.")
        Path = Widget_Paths(self._Document)[Node["id"]]
        Unique = Node.get("legacy_alias", False) or sum(Item["name"] == Old for Screen_Item in self._Document["screens"] for Item in Screen_Item["nodes"]) == 1
        Sources = Project_Sources(self._Document)
        Relative = {}
        if Page:
            Paths = Widget_Paths(self._Document)
            for Owner in Page["nodes"]:
                if "template" in Owner and Path.startswith(Paths[Owner["id"]]+"."):
                    Relative[Owner["template"]["file"]] = Path[len(Paths[Owner["id"]])+1:]
        Updates = {}
        for File, Item in Sources.items():
            try:
                Updates[File] = Rename_References(Item["code"], Old, Name, Screen, Path, Unique, Relative.get(File))
            except ValueError as Error:
                raise ValueError(f"{File} — {Error}") from Error
        for File, Text in Updates.items():
            Sources[File]["code"] = Text
        Node["name"] = Name
        if Page:
            for Other in Page["nodes"]:
                if Other["parent_id"] == Node["id"]:
                    Other["parent"] = Name

    def Branch(self, Page, Selection):
        Selected = set(Selection)
        Result = []
        for Node in Page["nodes"]:
            if Node["id"] in Selected or Node["parent_id"] in Selected:
                Selected.add(Node["id"])
                Result.append(Node)
        return Result

    def Paste(self, Page, Nodes, Destination=None, Offset=True, Parents=None):
        Remap, Frames, Siblings, Top = {}, {}, {}, []
        for Item in Page["nodes"]:
            Siblings.setdefault(Item["parent_id"], set()).add(Item["name"])
            if Item["kind"] in Container_Kinds:
                Frames[Item["id"]] = Item["name"]
        Linked = set()
        for Node in deepcopy(Nodes):
            Original = Node["id"]
            Parent = Node["parent_id"]
            Child = Parent in Remap
            if Parent not in Linked:
                Node.pop("part", None)
            if Parent in Linked or Node.get("component"):
                Linked.add(Original)
            if Child:
                Owner = Remap[Parent]
            elif Parents is not None:
                Owner = Parents.get(Parent, "")
            elif Destination is not None:
                Owner = Destination
            else:
                Owner = Parent if Parent in Frames else ""
            Names = Siblings.setdefault(Owner, set())
            Name = Node["name"]
            if Name in Names:
                Name = Unique_Name(re.sub(r"_\d+$", "", Name), Names)
            Names.add(Name)
            Identity = uuid.uuid4().hex
            Remap[Original] = Identity
            Node.pop("legacy_alias", None)
            Node.update(id=Identity, name=Name, parent_id=Owner, parent=Frames.get(Owner, ""))
            if not Child:
                Target = next((Item for Item in Page["nodes"] if Item["id"]==Owner),None)
                Set_Pane(Node,Target,Node["props"].get("Pane") if Owner==Parent or Parents else None)
            if Node["kind"] in Container_Kinds:
                Frames[Identity] = Name
            if not Child:
                Top.append(Identity)
                if Offset and Owner == Parent:
                    for Key_Name in Geometry_Keys[:2]:
                        Node["props"][Key_Name] += 12
            Page["nodes"].append(Node)
        return Top
