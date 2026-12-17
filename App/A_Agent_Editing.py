"""Bounded, undoable edits to the active Designer document. Called on the UI thread."""

import ast
from copy import deepcopy
from hashlib import sha256
import json
import math

from App.A_Design_Audit import Design_Index, Layout_Issues
from App.A_Inspector import Inspector_Mixin
from Lib.L_Project import (Create_Project, Create_Screen, Create_Widget, Project_Filename,
                           Project_Sources, Require_Identifier, Require_Project, Widget_Events,
                           Widget_Kinds, Widget_Paths)
from Lib.L_Source import Require_Screen_Name

class _Fields(Inspector_Mixin):
    def __init__(self, Document, Page, Node):
        self._Document, self._Page, self._Node = Document, Page, Node
        self._Events = False
        self._Selected = Node is not Page

    def Available(self):
        # Asset imports, credentials and process settings stay in the interactive Designer.
        return sorted(set(self._Property_List()) - {"Name","Path","Shell","Directory","Auto_Start"})

    def Update(self, Properties):
        Available = self.Available()
        for Key, Value in Properties.items():
            if Key not in Available:
                raise ValueError(f"Unsupported property {Key}. Available: " + ", ".join(Available))
            Current = self._Value(Key) if self._Selected else self._Node["props"][Key]
            if type(Value) not in (str, bool, int, float) or len(str(Value)) > 32768:
                raise ValueError("Expected a short scalar property")
            if isinstance(Value, float) and not math.isfinite(Value):
                raise ValueError("Expected a finite number")
            if Key in ("Left","Top","Width","Height","Font_Size","Rows","Columns","Border_Size","Border_Radius","Padding"):
                if type(Value) is not int or not -8192 <= Value <= 8192:
                    raise ValueError("Use integer pixel or count values")
                if Key not in ("Left","Top") and Value < 0:
                    raise ValueError("Negative size")
                if Key in ("Rows","Columns") and not 1 <= Value <= 256:
                    raise ValueError("Use 1 to 256 rows or columns")
            if type(Current) is bool and isinstance(Value, bool):
                Parsed = Value
            elif type(Current) is bool and Key in ("Display","Disable","Secure","Collapsed","Multiple"):
                raise ValueError(f"{Key} expects a boolean")
            elif Key == "Value" and isinstance(Value, bool):
                Parsed = Value
            else:
                Parsed = self._Parse(Key, str(Value))
            self._Node["props"][Key] = Parsed

def _Revision(View, Link):
    Data = json.dumps(View._Document, sort_keys=True, separators=(",", ":")).encode()
    return sha256(Link._Key + Data).hexdigest()[:24]

def _Page(Document, Name):
    for Index, Page in enumerate(Document["screens"]):
        if Page["name"] == Name:
            return Index, Page
    raise ValueError("Unknown screen " + Name)

def _State(View, Link):
    Paths = Widget_Paths(View._Document)
    return dict(revision=_Revision(View, Link), title=View._Document["title"], permission=Link._Mode,
                backend=View._Backend, screen=View._Page["name"], screens=[Page["name"] for Page in View._Document["screens"]],
                selected=[Paths[Key] for Key in View._Selected if Key in Paths], saved=View._Path is not None,
                dirty=View._Project_Dirty(View._Project_Index), sources=list(Project_Sources(View._Document)),
                editor=View._Active_File if View._Code else None)

def _Inspect(View, Link, Screen, Source):
    Result = _State(View, Link)
    Document = View._Document
    Index, Page = _Page(Document, Screen or Result["screen"])
    Paths = Widget_Paths(Document)
    Result.update(inspected=Page["name"], properties=Page["props"], widgets=[
        dict(path=Paths[Node["id"]], kind=Node["kind"], properties=Node["props"], events=Node["events"],
             locked=Node["id"] in View._Locked) for Node in Page["nodes"]])
    if Source:
        if Source not in Result["sources"]:
            raise ValueError("Use an exact source name from sources")
        Result["python"] = Project_Sources(Document)[Source]["code"]
    return deepcopy(Result)

def _Require_Python(Text):
    if not isinstance(Text, str) or len(Text) > 256000:
        raise ValueError("Expected Python source up to 256000 characters")
    try:
        ast.parse(Text)
    except SyntaxError as Error:
        raise ValueError(f"Python line {Error.lineno}: {Error.msg}") from None
    return Text

def _Require_Name(Name):
    if not isinstance(Name, str) or len(Name) > 100:
        raise ValueError("Choose a short Python identifier")
    if Name in {"Root","State","Widgets","Pages","Active","Show","Bind","Children","Name","Parent","Path","Control",
                "After","Close","Shortcut","Timer","Inspect","Task","Dispatch_UI","Theme","Set_Theme","Screen_State"}:
        raise ValueError("Reserved runtime name " + Name)
    return Require_Identifier(Name)

def _Edit_Page(View, Document, Screen, Create, Properties, Widgets, Python, Remove):
    if Create:
        Require_Screen_Name(_Require_Name(Screen))
        if any(Page["name"].casefold() == Screen.casefold() for Page in Document["screens"]):
            raise ValueError("Screen already exists")
        Document["screens"].append(Create_Screen(Screen))
    Index, Page = _Page(Document, Screen)
    _Fields(Document, Page, Page).Update(Properties)
    if Python is not None:
        Page["code"] = _Require_Python(Python)
    Paths = Widget_Paths(Document)
    Nodes = {Paths[Item["id"]]:Item for Item in Page["nodes"]}
    if len(Widgets) + len(Remove) > 100:
        raise ValueError("Use at most 100 edits per call")
    for Path in Remove:
        Target = Nodes.get(Path)
        if not Target or Target["id"] in View._Locked or Target.get("component") or Target.get("template"):
            raise ValueError("Removal requires an unlocked ordinary widget path")
        if any(Child["parent_id"] == Target["id"] for Child in Nodes.values()):
            raise ValueError("Remove children first")
        Page["nodes"].remove(Nodes.pop(Path))
    Selected = None
    for Change in Widgets:
        if not isinstance(Change, dict) or set(Change) - {"path","kind","properties","events"}:
            raise ValueError("Use path, kind, properties and events")
        Path = Change.get("path", "")
        Parent, Separator, Name = Path.rpartition(".")
        if not Separator or Parent != Screen and Parent not in Nodes:
            raise ValueError("Use a full path, for example Main.Panel.Caption. Create parents first.")
        Node = Nodes.get(Path)
        Kind = Change.get("kind")
        if Node is None:
            if Kind not in Widget_Kinds or Kind == "Terminal":
                raise ValueError("New controls require an allowed kind. Use widget_catalog.")
            if Kind == "Scene" and not View._Scene_Available():
                raise ValueError("Install the required Scene dependencies through Designer first")
            Owner = Nodes.get(Parent, {})
            Node = Create_Widget(Kind, _Require_Name(Name), 10, 10, Parent=Owner.get("name",""))
            Node["parent_id"] = Owner.get("id","")
            Page["nodes"].append(Node)
            Nodes[Path] = Node
        elif Kind and Kind != Node["kind"]:
            raise ValueError("Cannot change widget kind")
        if Node["id"] in View._Locked or Node.get("template") or Node["kind"] == "Terminal":
            raise ValueError("Edit this widget in Designer")
        _Fields(Document, Page, Node).Update(Change.get("properties", {}))
        for Event, Handler in Change.get("events", {}).items():
            if Event not in Widget_Events:
                raise ValueError("Unknown event " + Event)
            if Handler == "":
                Node["events"].pop(Event, None)
            else:
                Node["events"][Event] = Require_Identifier(Handler)
        Selected = Node["id"]
    return Index, Selected

def _Commit(View, Link, Document, Index, Selected):
    Before = View._Document
    Require_Project(Document)
    if Document == Before:
        return
    Model = View._History
    Past, Future = Model._Past[:], Model._Future[:]
    Previous = View._Screen_Index, View._Selected[:]
    try:
        Model._Document = Document
        Model.Commit(Before)
        if View._Code:
            View._Restore_File(Before)
        if Index is not None:
            View._Navigate(Index, "Design", Selected)
        else:
            View._Refresh()
    except Exception:
        Model._Document, Model._Past, Model._Future = Before, Past, Future
        View._Screen_Index, View._Selected = Previous
        if View._Code:
            View._Restore_File(Document)
        View._Refresh()
        raise
    Link._Last_Edit = Before

def _Audit(Document):
    References, Handlers, Definitions, Routes, Warnings = Design_Index(Document)
    Paths = Widget_Paths(Document)
    return dict(warnings=Warnings, routes=Routes, undefined_handlers=sorted(set(Handlers)-set(Definitions)),
                outside_parent=[(Device, Paths.get(Key, Key)) for Device, Width, Height, Index, Key in Layout_Issues(Document)])

def Operate(View, Link, Action, Fields):
    if View._History is not Link._History or Link._Closed.is_set():
        raise ValueError("Agent access ended")
    if View._Dialog or View._Gesture or any(Field.Get() != Old for Field, Old in View._Fields.values()):
        raise ValueError("Finish the active Designer dialog or property edit first")
    View._Sync_Code()
    if Action == "inspect":
        return _Inspect(View, Link, Fields.get("screen"), Fields.get("source"))
    if Action == "catalog":
        Kind = Fields.get("kind")
        if not Kind:
            Available = [Name for Name in Widget_Kinds if Name != "Terminal" and (Name != "Scene" or View._Scene_Available())]
            return dict(kinds=Available, events=Widget_Events)
        if Kind not in Widget_Kinds or Kind == "Terminal":
            raise ValueError("Unknown or restricted widget kind")
        Node = Create_Widget(Kind, "Sample", 10, 10)
        Available = _Fields(View._Document, View._Page, Node)
        return dict(kind=Kind, properties=Available.Available(), defaults=Node["props"], events=Widget_Events)
    if Action == "audit":
        return _Audit(View._Document)
    if Action == "navigate":
        Index, Page = _Page(View._Document, Fields["screen"])
        Path = Fields.get("path")
        Paths = Widget_Paths(View._Document)
        Key = next((Node["id"] for Node in Page["nodes"] if Paths[Node["id"]] == Path), None)
        Mode = Fields.get("mode","Design")
        if (Path and not Key) or Mode not in ("Design","Code","Split"):
            raise ValueError("Check the widget path and view mode")
        View._Navigate(Index, Mode, Key)
        return _State(View, Link)
    if Link._Mode not in ("Edit","Save"):
        raise ValueError("Enable editing in Designer first")
    if Fields.get("revision") != _Revision(View, Link):
        raise ValueError("Stale revision. Inspect the live document before editing.")
    if Action == "new":
        Title = Fields["title"].strip()
        Project_Filename(Title)
        View._Add_Project(dict(Create_Project(), title=Title))
        Link._History = View._History
        Link._Last_Edit = None
    elif Action == "save":
        if Link._Mode != "Save":
            raise ValueError("Saving requires explicit Save access")
        if not View._Path:
            Title = View._Document["title"]
            Project_Filename(Title)
            Target = View._Folder / Title
            if Target.exists() or Target.is_symlink() or Target.resolve().parent != View._Folder.resolve():
                raise ValueError("Use Save As in Designer to choose a new project folder")
        if not View._Save(Agent=True):
            raise ValueError("Save failed. Check Designer Output.")
    elif Action == "undo":
        if not View._History._Past or View._History._Past[-1] is not getattr(Link, "_Last_Edit", None):
            raise ValueError("Only the last uninterrupted agent edit can be undone here")
        View._Step()
        Link._Last_Edit = None
    elif Action in ("edit","source"):
        Document = deepcopy(View._Document)
        if Action == "edit":
            Index, Selected = _Edit_Page(View, Document, Fields["screen"], Fields.get("create",False),
                                         Fields.get("properties",{}), Fields.get("widgets",[]), Fields.get("python"), Fields.get("remove",[]))
        else:
            Source = Project_Sources(Document).get(Fields["source"])
            if Source is None:
                raise ValueError("Choose an existing project source")
            Source["code"] = _Require_Python(Fields["python"])
            Index = Selected = None
        _Commit(View, Link, Document, Index, Selected)
    else:
        raise ValueError("Unknown Designer operation")
    return _State(View, Link)
