"""Browse project widgets and insert calls without importing the user's Python."""

import inspect
import json
import re
import textwrap
from collections import Counter
from functools import lru_cache
from pathlib import Path

import UI
from App.A_Panel import Create_Entry, Ink, Muted, Navy, Pale, Panel, Stroke, Tint, Violet, White
from Lib.L_Project import Container_Kinds
from Lib.L_Project import Tree_Rows, Widget_Events, Widget_Paths
from Lib.L_Widget_API import Describe_Widget
from UI.X_Custom import Event_Map
from UI.X_Platform import Toolkit

_Tabs = ("Methods", "Bind", "Options")
_Priority = ("Get", "Set", "Show", "Hide", "Enable", "Disable", "Focus", "Add", "Clear", "Move", "Size")
_Event_Notes = {
    "On_Click": "Run when the primary mouse button is pressed.",
    "On_Release": "Run when the primary mouse button is released.",
    "On_Double_Click": "Respond to two quick clicks.",
    "On_Change": "Read the updated value with Get(). Some widgets also report changes made in code.",
    "On_Right_Click": "Open a context menu or show extra actions.",
    "On_Key": "Handle a key press while this widget has focus.",
    "On_Hover_In": "Respond when the pointer enters this widget.",
    "On_Hover_Out": "Respond when the pointer leaves this widget.",
    "On_Focus_In": "Run when this widget receives keyboard focus.",
    "On_Focus_Out": "Run when keyboard focus leaves this widget.",
}

@lru_cache(maxsize=1)
def _Notes():
    try:
        return json.loads((Path(__file__).resolve().parents[1] / "Docs/Notes.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}

@lru_cache(maxsize=None)
def _Members(Kind):
    try:
        Widget_Class = getattr(UI, Kind)
    except ImportError:
        if Kind!="Scene":
            raise
        from UI.X_Scene_Defaults import Defaults
        return {"Methods":[], "Bind":[], "Options":[(Name,repr(Value)) for Name,Value in Defaults.items()]}
    Reference = Describe_Widget(Widget_Class)
    Methods = Reference["methods"]
    # Bind implementations add per-widget callbacks to the common pointer and key events.
    Events = set(Event_Map)
    for Base in Widget_Class.__mro__:
        if "Bind" not in vars(Base) or not Base.__module__.startswith("UI."):
            continue
        Source = inspect.getsource(Base.Bind)
        Events.update(re.findall(r"""['"](On_\w+)['"]""", Source))
        if "'On_' + Name" in Source:
            Events.update("On_" + Name for Name in re.findall(r"""['"]([A-Z]\w*)['"]""", Source) if not Name.startswith("On_"))
    Calls = [Name for Name in Methods if Name not in ("Bind", "Config")]
    return {
        "Methods": [(Name, Methods[Name][0]) for Name in _Ordered(Calls, _Priority)],
        "Bind": [(Name, "") for Name in _Ordered(Events, Widget_Events)],
        "Options": [(Name, Value) for Name, Value in sorted(Reference["config"].items()) if Name.isidentifier()],
    }

def _Ordered(Names, Priority):
    return [Name for Name in Priority if Name in Names] + sorted(set(Names).difference(Priority))

def _Argument(Node, Key):
    Value = Node["props"][Key]
    if isinstance(Value, str) and len(Value) > 70:
        Value = ""
    return repr(Value)

def _Call(Node, Name):
    Method = getattr(getattr(UI, Node["kind"]), Name)
    Parameters = list(inspect.signature(Method).parameters.values())[1:]
    Defaults = dict(_Members(Node["kind"])["Options"])
    Arguments = []
    First_Value = ""
    for Parameter in Parameters:
        if Parameter.kind in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD):
            continue
        Key = Parameter.name
        Required = Parameter.default is Parameter.empty
        if not Required and Name != "Set" and Key not in Node["props"]:
            continue
        Property = "Progress" if Node["kind"] == "Bar" and Key == "Value" else Key
        Default = "None" if Required else repr(Parameter.default)
        Value = Defaults.get(Property, Default) if Name in ("Set", "Add") else Default
        if Property in Node["props"]:
            Value = _Argument(Node, Property)
        elif Key == "Name" and Required:
            Value = "'Item'"
        elif Key == "Path" and Required:
            Value = "''"
        if not Arguments:
            First_Value = Value
        Use_Keyword = Parameter.kind == Parameter.KEYWORD_ONLY or not Required and Name != "Set"
        Arguments.append((Key + "=" if Use_Keyword else "") + Value)
        if not Required:
            break
    return Name + "(" + ", ".join(Arguments) + ")", First_Value

class Template_Signature(str):
    pass

def Members(Document, Node, Tab):
    from Lib.L_Template import Contract
    Defaults,Events,Methods = Contract(Document,Node)
    Fields = {"Methods":[(Key,Template_Signature(Value[0])) for Key,Value in Methods.items()],
              "Bind":[(Key,"") for Key in Events],"Options":[(Key,repr(Value)) for Key,Value in Defaults.items()]}[Tab]
    Keys = {Name for Name,Value in Fields}
    return Fields+[Item for Item in _Members(Node["kind"])[Tab] if Item[0] not in Keys]

def _Suggestion(Node, Tab, Name, Signature, Reference):
    Kind = Node["kind"]
    Notes = _Notes().get("config" if Tab == "Options" else "methods", {})
    Description = Notes.get(Kind + "." + Name, Notes.get(Name, ""))
    if Tab == "Bind":
        Arguments = "Event" if Name in Event_Map or "template" in Node else "*Args"
        Value = "None"
        Call = f"Bind({Name}=lambda {Arguments}: None)"
        Description = _Event_Notes.get(Name, "Replace None with the expression to run when this event fires.")
        if Name in Node["events"]:
            Description = "Connected to " + Node["events"][Name] + ". Open the handler to edit it."
    elif Tab == "Options":
        Value = _Argument(Node, Name) if Name in Node["props"] else Signature
        if Name == "Name":
            Value = repr(Node["name"])
            Description = "Rename this widget for the current run. Use Properties to update the saved project."
        Call = f"Config({Name}={Value})"
        Description = Description or f"Set {Name} on this {Kind}. The default is {Signature}."
    else:
        if isinstance(Signature,Template_Signature):
            import ast
            Spec = ast.parse("def Example"+Signature+": pass").body[0].args
            Arguments = ["None"]*(len(Spec.posonlyargs)+len(Spec.args)-len(Spec.defaults))
            Arguments.extend(Key.arg+"=None" for Key,Default in zip(Spec.kwonlyargs,Spec.kw_defaults) if Default is None)
            Call,Value = Name+"("+", ".join(Arguments)+")","None" if Arguments else ""
        else:
            Call, Value = _Call(Node, Name)
        Description = Description or f"Call {Name} on this {Kind}. Edit the arguments after insertion."
    if Tab == "Methods" and Name in ("Parent", "Path", "Children", "Root", "Name", "Control"):
        Reference += ".Control"
    Code = Reference + "." + Call
    Start = Code.find(Value, Code.index("(") + 1) if Value else len(Code)
    return Code, Start, Start + len(Value), Description

def Focus_Code(Editor, Start, End):
    Editor.SetFocus()
    Editor.SetInsertionPoint(Start)
    Editor.SetSelection(Start, End)
    Editor.ShowPosition(Start)

def Catalog(Document):
    Paths = Widget_Paths(Document)
    Nodes = {}
    for Page in Document["screens"]:
        Nodes[Page["name"]] = dict(Page, kind="Frame", events={})
        for Node in Tree_Rows(Page):
            Nodes[Paths[Node["id"]]] = Node
    return Nodes

def Code_Prefix(Text):
    return re.search(r"(?<![\w.])(Root|App|app|Widget|self)\.((?:\w+\.)*)(\w*)\Z", Text)

class Code_Picker:
    def __init__(self, Workspace, Name=""):
        self._Workspace = Workspace
        self._Source = Workspace._Code.Get()
        self._Selection = tuple(sorted(Workspace._Code._Editor.GetSelection()))
        self._Start, self._End = self._Selection
        self._Tab = "Methods"
        self._Index = 0
        self._Catalog = Catalog(Workspace._Document)
        self._Paths = {Node["id"]: Path for Path, Node in self._Catalog.items()}
        self._All = [(Path.rpartition(".")[0], Node) for Path, Node in self._Catalog.items() if "nodes" not in Node]
        self._Counts = Counter(Node["name"] for Screen, Node in self._All)
        Before = self._Source[:self._Start]
        Names = re.findall(r"(?m)^def\s+\w+\s*\(\s*(Root|App|app)\b", Before)
        self._App = Names[-1] if Names else "Root"
        self._Relative = None
        Prefix = Code_Prefix(Before)
        Term = ""
        if Prefix and self._Start == self._End:
            Receiver, Chain, Partial = Prefix.groups()
            Path = Chain.rstrip(".")
            if Receiver=="self":
                Path = Workspace._Class_Path(Path)
                self._Relative = (Path,"self"+("."+Chain.rstrip(".") if Chain else ""))
            if Receiver == "Widget":
                Path = Workspace._Relative_Path(Before, Path)
                self._Relative = (Path, "Widget" + ("." + Chain.rstrip(".") if Chain else ""))
            Target = self._Catalog.get(Path)
            if Target or not Chain and Receiver!="self" or Receiver in ("App", "app") and self._Counts[Path] == 1:
                self._Start = Prefix.start()
                self._App = Receiver if Receiver not in ("Widget","self") else "Root"
                if Target and "nodes" in Target:
                    self._All.insert(0, ("", Target))
                Name = Name or (Target["id"] if Target else Path)
                Term = Partial if Path else ""
                if Term.lower() in ("bind", "config"):
                    self._Tab = "Bind" if Term.lower() == "bind" else "Options"
                    Term = ""
                elif Term.lower().startswith("on_"):
                    self._Tab = "Bind"
                if not Path and Partial and not Name:
                    Name = next((Node["id"] for Screen, Node in self._All if Node["name"].lower().startswith(Partial.lower())), "")
        self._Widgets = self._All
        # Match the primary widget shown in Properties unless the code names a target.
        Name = Name or (Workspace._Selected[-1] if Workspace._Selected else "")
        self._Widget_Index = next((Index for Index, (Screen, Node) in enumerate(self._Widgets)
                                   if Name in (Node["id"], Node["name"], self._Paths[Node["id"]])), 0)
        self._Term = Term
        self._Filter()
        self._Panel = Panel(Workspace._Host, (Workspace._Width - 812) // 2, (Workspace._Height - 510) // 2, 812, 510, self._Draw)
        self._Widget_Search = Create_Entry(self._Panel, 18, 92, 214, 32, "", "Find a widget or screen")
        self._Search = Create_Entry(self._Panel, 266, 92, 528, 32, Term, "Filter by name")
        self._Widget_Search.Bind(On_Change=self._Find_Widget)
        self._Search.Bind(On_Change=self._Find_Member)
        for Field in (self._Widget_Search, self._Search):
            Field._Input.Bind(Toolkit.EVT_KEY_DOWN, lambda Event, Entry=Field: self._Key(Event, Entry))
        def _Double(Event):
            if 266<=Event.x<794 and 132<=Event.y<328 and self._Rows and (Event.y-132)//28==self._Index%7:
                self._Insert()
        self._Panel.Bind(On_Mouse_Wheel=self._Wheel,On_Double_Click=_Double)
        self._Search.Focus()

    def Delete(self):
        self._Panel.Delete()

    def _Filter(self):
        self._Index = 0
        self._Node = self._Widgets[self._Widget_Index][1] if self._Widgets else None
        Options = Members(self._Workspace._Document,self._Node,self._Tab) if self._Node else []
        if self._Node and self._Tab == "Options" and "nodes" in self._Node:
            Options = [Row for Row in Options if Row[0] != "Name"]
        if self._Node and self._Tab == "Methods" and self._Node["kind"] in Container_Kinds:
            Path = self._Paths[self._Node["id"]]
            Options = [(Child["name"], "Child · " + Child["kind"]) for Parent, Child in self._All if Parent == Path] + Options
        Term = self._Term.strip().lower().replace("_", "").replace(" ", "")
        self._Rows = [Row for Row in Options if Term in Row[0].lower().replace("_", "")]
        if Term:
            self._Rows.sort(key=lambda Row: not Row[0].lower().replace("_", "").startswith(Term))

    def _Find_Widget(self, Event=None):
        Term = self._Widget_Search.Get().strip().lower()
        self._Widgets = [(Screen, Node) for Screen, Node in self._All if Term in (Screen + " " + Node["name"] + " " + Node["kind"]).lower()]
        self._Choose(True, 0)

    def _Find_Member(self, Event=None):
        self._Term = self._Search.Get()
        self._Filter()
        self._Panel.Redraw()

    def _Choose(self, Widgets, Index):
        if Widgets:
            self._Widget_Index = max(0, min(Index, len(self._Widgets) - 1))
            self._Filter()
        else:
            self._Index = max(0, min(Index, len(self._Rows) - 1))
        self._Panel.Redraw()

    def _Change_Tab(self, Tab):
        self._Tab = Tab
        self._Search.Set("")
        self._Find_Member()
        self._Search.Focus()

    def _Move(self, Widgets, Delta):
        self._Choose(Widgets, (self._Widget_Index if Widgets else self._Index) + Delta)

    def _Wheel(self, Input_Event):
        self._Move(Input_Event.x < 249, -1 if Input_Event.event.GetWheelRotation() > 0 else 1)

    def _Key(self, Event, Field):
        Key = Event.GetKeyCode()
        Widgets = Field is self._Widget_Search
        if Key == Toolkit.WXK_ESCAPE:
            self._Cancel()
        elif Key == Toolkit.WXK_RETURN:
            if Widgets:
                self._Search.Focus()
            else:
                self._Insert()
        elif Key in (Toolkit.WXK_UP, Toolkit.WXK_DOWN):
            self._Move(Widgets, 1 if Key == Toolkit.WXK_DOWN else -1)
        else:
            Event.Skip()

    def _Cancel(self):
        Workspace = self._Workspace
        Workspace._Close_Dialog()
        if Workspace._Code and Workspace._Code.Get() == self._Source:
            Focus_Code(Workspace._Code._Editor, *self._Selection)

    def _Current(self):
        Workspace = self._Workspace
        Workspace._Close_Dialog()
        if Workspace._Code and Workspace._Code.Get() == self._Source and any(
            Node["id"] == self._Node["id"] for Screen in Workspace._Document["screens"] for Node in [Screen, *Screen["nodes"]]
        ):
            return True
        Workspace._Log("The project changed. Reopen Insert code at the desired position.")
        return False

    def _Handler(self):
        if self._Rows and self._Current():
            self._Workspace._Handler(self._Rows[self._Index][0], self._Node)

    def _Reference(self):
        Path = self._Paths[self._Node["id"]]
        if self._Relative and Path == self._Relative[0]:
            return self._Relative[1]
        Owner = self._Workspace._Class_Path()
        if Owner:
            if Path==Owner or Path.startswith(Owner+"."):
                return "self"+Path[len(Owner):]
            return "self.Root."+Path
        if self._App in ("App", "app") and self._Counts[self._Node["name"]] == 1 and "nodes" not in self._Node:
            Path = self._Node["name"]
        return self._App + "." + Path

    def _Preview(self):
        Name, Detail = self._Rows[self._Index]
        if Detail.startswith("Child · "):
            Code = self._Reference() + "." + Name
            return Code, len(Code), len(Code), "Insert this child, then type a dot to see its methods."
        return _Suggestion(self._Node, self._Tab, Name, Detail, self._Reference())

    def _Insert(self, Name_Only=False):
        if not self._Node or not (self._Rows or Name_Only) or not self._Current():
            return
        Workspace = self._Workspace
        Workspace._Sync_Code()
        Editor = Workspace._Code._Editor
        if Name_Only:
            Code = self._Reference()
            Start = End = len(Code)
        else:
            Code, Start, End, Description = self._Preview()
        Editor.BeginUndoAction()
        try:
            Editor.Replace(self._Start, self._End, Code)
        finally:
            Editor.EndUndoAction()
        Focus_Code(Editor, self._Start + Start, self._Start + End)
        Workspace._Sync_Code()
        Workspace._Log("Inserted " + Code)


    def _Pages(self, View, Widgets, Right):
        Count = len(self._Widgets if Widgets else self._Rows)
        Size = 7
        Index = self._Widget_Index if Widgets else self._Index
        Page = Index // Size
        Pages = max(1, (Count + Size - 1) // Size)
        View.Text(Right - 53, 68, f"{Page + 1} / {Pages}", Muted, 12, Anchor="rm")
        for Delta, Label in ((-1, "‹"), (1, "›")):
            Target = (Page + Delta) * Size
            Action = (lambda Position=Target: self._Choose(Widgets, Position)) if 0 <= Target < Count else None
            View.Button(Right - (48 if Delta < 0 else 23), 55, 23, 26, Label, Action, Pale, Size=18)
        return range(Page * Size, min(Count, (Page + 1) * Size))

    def _Draw(self, View):
        View.Draw_Box(0, 0, 812, 510, White, Edge="#A6AEC8")
        View.Draw_Box(1, 1, 810, 42, Navy)
        View.Text(19, 22, "Insert Python", White, 16, True)
        if self._Node:
            View.Text(151, 23, self._Reference(), "#C5C4FF", 14, Mono=True, Limit=580)
        View.Button(768, 6, 32, 31, "×", self._Cancel, "#36405A", White, Size=18)
        View.Line(249, 44, 249, 446)
        View.Text(18, 68, "Widgets", Ink, 14, True)
        for Index in self._Pages(View, True, 232):
            Screen, Node = self._Widgets[Index]
            Y = 134 + Index % 7 * 44
            Chosen = Index == self._Widget_Index
            Hover = View.Action(12, Y, 226, 42, lambda Row=Index: self._Choose(True, Row))
            if Chosen or Hover:
                View.Draw_Box(12, Y, 226, 42, Tint if Chosen else Pale, 6)
            View.Icon(22, Y + 13, Node["kind"], Violet if Chosen else Muted)
            View.Text(48, Y + 13, Node["name"], Violet if Chosen else Ink, 13, True, Limit=182)
            View.Text(48, Y + 30, Node["kind"] + "  ·  " + (Screen if len(Screen) <= 24 else "…" + Screen[-23:]), Muted, 11, Limit=182)
        if not self._Widgets:
            View.Text(19, 158, "No matching widgets" if self._All else "Add a widget in Design first.", Muted)
        for Index, Tab in enumerate(_Tabs):
            Chosen = Tab == self._Tab
            View.Button(266 + Index * 91, 53, 87, 30, Tab, lambda Item=Tab: self._Change_Tab(Item),
                        Tint if Chosen else None, Violet if Chosen else Muted, True)
        for Index in self._Pages(View, False, 794):
            Name, Detail = self._Rows[Index]
            Y = 132 + Index % 7 * 28
            Chosen = Index == self._Index
            Hover = View.Action(266, Y, 528, 27, lambda Row=Index: self._Choose(False, Row))
            if Chosen or Hover:
                View.Draw_Box(266, Y, 528, 27, Tint if Chosen else Pale, 5)
            if self._Tab == "Bind":
                Detail = self._Node["events"].get(Name, "")
            View.Text(276, Y + 14, Name, Violet if Chosen else Ink, 13, True, Limit=183)
            View.Text(468, Y + 14, Detail, Muted, 13, Mono=True, Limit=315)
        View.Line(1, 447, 810, 447)
        if self._Rows:
            Code, Start, End, Note = self._Preview()
            View.Draw_Box(266, 337, 528, 96, Pale, 7, Stroke)
            View.Text(280, 353, "PREVIEW", Violet, 10, True)
            View.Text(280, 376, Code, Ink, 14, Mono=True, Limit=499)
            for Index, Line in enumerate(textwrap.wrap(Note, 76, max_lines=2)):
                View.Text(280, 400 + 17 * Index, Line, Muted, 12, Limit=499)
            Name = self._Rows[self._Index][0]
            if self._Tab == "Bind" and (Name in Widget_Events or "template" in self._Node) and "nodes" not in self._Node:
                Label = "Open handler" if Name in self._Node["events"] else "Create handler"
                View.Button(266, 461, 142, 34, Label, self._Handler, Tint, Violet, True)
            else:
                View.Text(266, 478, "↑ ↓   Choose      Enter   Insert      Esc   Close", Muted, 12)
        elif self._Node:
            View.Text(276, 157, "No matches. Try a shorter search.", Muted)
        View.Button(18, 461, 130, 34, "Insert name", (lambda: self._Insert(True)) if self._Node else None, Pale, Ink, True)
        View.Button(576, 461, 94, 34, "Cancel", self._Cancel, Pale)
        View.Button(680, 461, 114, 34, "Insert", self._Insert if self._Rows else None, Violet if self._Rows else Pale, White, True)

