"""Shared renderer and application host. No dependency on the design workspace."""

import argparse
import inspect
import os
from types import MappingProxyType
import sys
import traceback
import webbrowser
from weakref import WeakKeyDictionary
from pathlib import Path

import UI
from Lib.L_Services import Services
from Lib.L_Window import Window_Options, Set_Icon, Apply_Window
from Lib.L_Design import Theme_Page
from UI.X_Control_Values import Defaults
from UI.X_Picker_Values import Pickers
from UI.X_Regions import Containers as Pane_Containers, Regions
from Lib.L_Project import Geometry_Keys, Project_Sources, Read_Project, Require_Identifier, Require_Project

def Layout_Geometry(Page):
    """Resolve local origins and visibility, including named panes nested under other panes."""
    Cursors, Boxes, Parents, Hidden, Areas = {}, {}, {}, set(), {}
    for Node in Page["nodes"]:
        Key, Item, Parent = Node["id"],Node["props"],Node["parent_id"]
        X,Y,Width,Height = (Item[Name] for Name in Geometry_Keys)
        Pane = Item.get("Pane")
        if Item.get("Mode")=="Flow":
            X,Y = 12,Cursors.get((Parent,Pane),12)
            Cursors[Parent,Pane] = Y+Height+8
        Owner = Boxes.get(Parent,(0,0,Page["props"]["Width"],Page["props"]["Height"]))
        if Parent in Areas:
            Regions_By_Name,Visible,Headers = Areas[Parent]
            A,B,W,H = Regions_By_Name[Pane]
            Owner = (Owner[0]+A,Owner[1]+B,W,H)
            if Pane not in Visible:
                Hidden.add(Key)
        if Parent in Hidden:
            Hidden.add(Key)
        Parents[Key] = Owner
        Boxes[Key] = (Owner[0]+X,Owner[1]+Y,Width,Height)
        if Node["kind"] in Pane_Containers:
            Areas[Key] = Regions(Node["kind"],Item,Width,Height)
    return Boxes,Parents,Hidden

def Layout_Bounds(Page):
    return Layout_Geometry(Page)[0]

def Scaled_Properties(Kind, Properties, Scale):
    Values = {}
    Keys = (*Geometry_Keys, "Font_Size", "Border_Radius", "Padding", "Size", "Border_Size")
    for Key in Keys:
        if type(Properties.get(Key)) in (int, float):
            Values[Key] = (round(Properties[Key]*Scale) or 1) if Properties[Key] else 0
    if Kind in (*Pane_Containers,*Pickers) or Kind=="Command_Palette":
        for Key in ("Header_Size","Divider_Size","Tab_Width","Row_Height","Minimum","Other_Minimum","Split"):
            if Key in Properties and str(Properties[Key]).isdigit():
                Values[Key] = max(1,round(int(Properties[Key])*Scale))
    return Values

def _Scene_Installed(Backend="TK"):
    from importlib.util import find_spec
    Names = ("OpenGL","scipy","trimesh") if Backend=="TK" else ("scipy","trimesh")
    return all(find_spec(Name) is not None for Name in Names)

def Render_Screen(Page, Host, Scale=1, Design=False, Resources=None):
    Widgets = {}
    Boxes, Origins, Hidden = Layout_Geometry(Page)
    for Node in Page["nodes"]:
        Name, Parent = Node["id"], Node["parent_id"]
        Properties = Node["props"].copy()
        X, Y, Width, Height = Boxes[Name]
        Parent_X, Parent_Y = Origins[Name][:2]
        Properties.update(Mode="Place", Left=X - Parent_X, Top=Y - Parent_Y)
        if Design:
            Properties.update(Display=True, Disable=False)
        Properties.update(Scaled_Properties(Node["kind"], Properties, Scale))
        Pane = Properties.pop("Pane",None)
        Custom = Node["kind"] in Defaults
        if Custom:
            Properties["Design_Mode"] = Design
        if Design and "Keyboard" in Properties:
            Properties["Keyboard"] = "Off"
        Workspace = Node["kind"] in (*Pane_Containers,*Pickers) or Node["kind"]=="Command_Palette"
        if Workspace:
            Properties["Design_Mode"] = Design
        Choices = "" if Workspace or Custom else Properties.pop("Choices","")
        if Properties.get("Path") and Resources:
            File_Path = Path(Properties["Path"])
            if not File_Path.is_absolute():
                Properties["Path"] = str(Resources / File_Path)
        Widget_Class = None
        if Node["kind"]=="Terminal" and Design:
            Widget_Class = UI.Label
            Properties.update(Background="#111827",Foreground="#e2e8f0",Value="Terminal   /   Start from application code")
        if Node["kind"] == "Scene":
            # An interactive GL context would capture editor gestures. Instantiate it only on Run.
            Reason = "3D Scene   /   Run to interact" if Design else None
            from UI.X_Platform import Base
            if not Design and not _Scene_Installed(Base):
                Reason = "3D unavailable   /   Install "+("OpenGL and " if Base=="TK" else "")+"Scene dependencies"
                _Report(Reason)
            elif not Design and Base == "TK":
                from UI.X_GL import _check_system_graphics
                try:
                    _check_system_graphics()
                except RuntimeError as Error:
                    Reason = "3D unavailable   /   OpenGL 3.3 required"
                    _Report(str(Error))
            if Reason:
                Widget_Class = UI.Label
                Properties.update(Background="#1D2841", Foreground="#C4CFFB", Value=Reason)
        if Widget_Class is None:
            Widget_Class = getattr(UI, Node["kind"])
        Owner = Widgets[Parent] if Parent else Host
        if Pane:
            Owner = Owner.Pane(Pane)
        Item = Widget_Class(Owner, **Properties).Create()
        if Choices:
            for Choice in Choices.split(","):
                if Choice.strip():
                    Item.Add(Choice.strip())
        Widgets[Name] = Item
    return Widgets

def _Report(Message):
    print(Message, file=sys.stderr, flush=True)

class Widget:
    """A named designer control. The original UI object remains available as Control."""

    def __init__(self, Root, Parent, Name, Control):
        self._Controller = None
        self._Root, self._Parent, self._Name, self._Control = Root, Parent, Name, Control
        self._Children = {}
        Parent._Children[Name] = self

    @property
    def Parent(self):
        return self._Parent

    @property
    def Name(self):
        return self._Name

    @property
    def Children(self):
        return MappingProxyType(self._Children)

    @property
    def Root(self):
        return self._Root

    @property
    def Path(self):
        return self._Parent.Path + "." + self._Name

    @property
    def Control(self):
        return self._Control

    def __getattr__(self, Key):
        if Key in self._Children:
            return self._Children[Key]
        Controller = self._Controller
        if Controller and not Key.startswith("_"):
            if Key in Controller._Values:
                return Controller._Values[Key]
            if hasattr(type(Controller),Key):
                return getattr(Controller,Key)
        return getattr(self._Control, Key)

    def Bind(self, **Events):
        for Key, Function in Events.items():
            if self._Controller and Key in getattr(type(self._Controller),"Events",()):
                if callable(Function) and self._Root._Extended(Function):
                    self._Root._Bind(self,Key,Function)
                else:
                    self._Controller._Listeners[Key] = Function
            elif callable(Function) and self._Root._Extended(Function):
                self._Root._Bind(self, Key, Function)
            else:
                self._Control.Bind(**{Key: Function})
        return self

    def Config(self, **Options):
        if "Name" in Options:
            Name = Require_Identifier(Options.pop("Name"))
            if Name != self._Name:
                if Name in self._Parent._Children or hasattr(type(self), Name):
                    raise ValueError("This name is already in use under the parent.")
                if self._Parent is self._Root:
                    raise ValueError("Rename screens in Designer.")
                del self._Parent._Children[self._Name]
                self._Parent._Children[Name] = self
                self._Name = Name
                self._Root._Index_Aliases()
        if self._Controller:
            for Key in list(Options):
                if Key in self._Controller._Values:
                    Value = Options.pop(Key)
                    self._Controller._Values[Key] = Value
                    if hasattr(type(self._Controller),"On_Property"):
                        self._Controller.On_Property(Key,Value)
        if Options:
            self._Control.Config(**Options)
        return self

class Application(Services):
    def __init__(self, Root, Document, Resources, Source, Debug=False, Built=None):
        Require_Project(Document)
        self._Root, self._State, self._Widgets, self._Pages = Root, {}, {}, {}
        self._Children, self._Links = {}, {}
        self._Legacy = set()
        self._Signatures = WeakKeyDictionary()
        self._Active = None
        self._Monitor = None
        Scope = {"__name__": "gluonix_app", "__file__": str(Source)}
        self._Prepare(Document, Scope)
        Scope["Theme"] = self._Theme
        # Compile all tabs before executing any top-level statements.
        Programs = []
        for Name, Item in Project_Sources(Document).items():
            Filename = Source if Name == "main.py" else Resources / Name if Name.startswith(("Screens/", "Components/")) else Resources / "Scripts" / Name
            Programs.append(Built[Name] if Built is not None else compile(Item["code"], str(Filename), "exec"))
        if Debug:
            from Lib.L_Debug import Trace_Project
            Trace_Project(Programs, Project_Sources(Document), self._Inspect)
        from Lib.L_Template import Template, Attach
        Classes = {}
        Template_Files = {Node["template"]["file"] for Page in Document["screens"] for Node in Page["nodes"] if "template" in Node}
        Sources = Project_Sources(Document)
        Native = []
        for Name,Program in zip(Sources,Programs):
            Namespace = Scope
            if Name in Template_Files:
                Namespace = Classes[Name] = dict(Scope,Template=Template,__file__=getattr(Program,"co_filename",Name))
            elif Sources[Name]["code"].startswith("# Gluonix template class"):
                continue
            if Built is not None and hasattr(Program,"loader"):
                import importlib.util
                Extension = importlib.util.module_from_spec(Program)
                sys.modules[Program.name] = Extension
                Extension.__dict__.update({Key:Value for Key,Value in Namespace.items() if not Key.startswith("__")})
                Program.loader.exec_module(Extension)
                Namespace.update({Key:Value for Key,Value in vars(Extension).items() if not Key.startswith("__")})
                if Namespace is Scope:
                    Native.append(Extension)
            else:
                exec(Program, Namespace)
        # Native callbacks also need names declared by subsequent screens and scripts.
        for Extension in Native:
            Extension.__dict__.update({Key:Value for Key,Value in Scope.items() if not Key.startswith("__")})
        Targets = self._Targets
        for Original in Document["screens"]:
            Page = Theme_Page(Document, Original, self._Theme_Name)
            Host = UI.Frame(Root, Left=0, Top=0, Display=False, **Page["props"]).Create()
            self._Pages[Page["name"]] = Host
            Screen = Widget(self, self, Page["name"], Host)
            Targets[Page["id"]] = Screen
            Controls = Render_Screen(Page, Host, Resources=Resources)
            for Node in Page["nodes"]:
                Parent = Targets[Node["parent_id"]] if Node["parent_id"] else Screen
                Control = Controls[Node["id"]]
                Link = Widget(self, Parent, Node["name"], Control)
                Targets[Node["id"]] = Link
                self._Links[Control] = Link
                if Node.get("legacy_alias"):
                    self._Legacy.add(Link)
        self._Index_Aliases()
        Instances = Attach(Document,Classes,Targets)
        for Instance in reversed(Instances):
            Instance.On_Create()
        for Page in Document["screens"]:
            for Node in Page["nodes"]:
                for Key, Func in Node["events"].items():
                    if not callable(Scope.get(Func)):
                        raise ValueError("Missing handler " + Func + " for " + Targets[Node["id"]].Path)
                    self._Bind(Targets[Node["id"]], Key, Scope[Func])
        self._Show(Document["screens"][0]["name"])
        Startup = Scope.get("On_Start", Scope.get("on_start"))
        if callable(Startup):
            Startup(self)
        self._Ready()

    @property
    def Path(self):
        return "Root"

    @property
    def Children(self):
        return MappingProxyType(self._Children)

    def _Index_Aliases(self):
        # Legacy flat references resolve only unique names or an original pre-ID control.
        Aliases = {}
        for Control, Link in self._Links.items():
            if Link.Name not in Aliases or Link in self._Legacy:
                Aliases[Link.Name] = Link
            elif Aliases[Link.Name] not in self._Legacy:
                Aliases[Link.Name] = None
        self._Widgets = {Name: Link.Control for Name, Link in Aliases.items() if Link is not None}

    def __getattr__(self, Key):
        if Key in self.__dict__.get("_Children", {}):
            return self._Children[Key]
        Widgets = self.__dict__.get("_Widgets", {})
        if Key in Widgets and Key not in ("After", "Close", "Shortcut", "Timer", "Inspect", "Dispatch_UI",
                                           "Task", "Theme", "Set_Theme", "Screen_State"):
            return Widgets[Key]
        if Key in ("Root", "State", "Widgets", "Pages", "Active", "root", "state", "widgets", "pages", "active"):
            return object.__getattribute__(self, "_" + Key.title())
        if Key in ("Show", "Bind", "Shortcut", "Set_Theme", "Theme", "Screen_State", "Timer", "Task", "Dispatch_UI", "Inspect", "Close"):
            return getattr(self, "_" + Key)
        if Key in ("After", "Close"):
            return getattr(self._Root, Key)
        if Key == "show":
            return self._Legacy_Show
        if Key == "bind":
            return self._Legacy_Bind
        raise AttributeError(Key)

    def _Legacy_Show(self, *Arguments, **Options):
        return self._Show(Arguments[0] if Arguments else Options["name"])

    def _Legacy_Bind(self, *Arguments, **Options):
        return self._Bind(*Arguments, **{Key.title(): Value for Key, Value in Options.items()})

    def _Invoke_Handler(self, Handler, Widget, Event):
        return Handler(self,Widget,Event) if self._Extended(Handler) else Handler(self,Event)

    def _Bind(self, Widget, Key, Function):
        Target = self._Links.get(Widget, Widget)
        Control = getattr(Target, "Control", Widget)
        Extended = self._Extended(Function)
        def _Dispatch(Event=None, *Arguments):
            Monitor = self._Monitor
            if Monitor:
                import time
                Started = time.perf_counter()
            try:
                return Function(self, Target, Event) if Extended else Function(self, Event)
            except Exception:
                self._Failure(sys.exc_info()[1])
            finally:
                if Monitor:
                    Monitor.Event(Target.Path,Key,(time.perf_counter()-Started)*1000)
        if getattr(Target,"_Controller",None) and Key in getattr(type(Target._Controller),"Events",()):
            Target._Controller._Listeners[Key] = _Dispatch
        else:
            Control.Bind(**{Key: _Dispatch})

    def _Extended(self, Function):
        # Inspect shared project handlers once. Never retry a callback if its body raises TypeError.
        if inspect.isfunction(Function) and Function in self._Signatures:
            return self._Signatures[Function]
        try:
            Signature = inspect.signature(Function)
            Parameters = list(Signature.parameters.values())
            Signature.bind(self, None, None)
            Extended = len(Parameters) >= 3 and (
                Parameters[2].default is inspect.Parameter.empty or Parameters[1].name.lower() == "widget"
            )
        except (TypeError, ValueError):
            Extended = False
        if inspect.isfunction(Function):
            self._Signatures[Function] = Extended
        return Extended

    def _Show(self, Name):
        if Name not in self._Pages:
            raise KeyError(Name)
        Previous = self._Active
        if Previous:
            self._Notify("On_Hide")
            self._Pages[Previous].Hide()
        self._Pages[Name].Show()
        self._Active = Name
        self._Page_Color()
        if Previous:
            self._Notify("On_Show")

def Start(Root, Backend, Browser, Route="/", Ready=None):
    if Backend == "WB":
        Root._Page_Route = Route
        Server = Root.Serve()
        print("Listening at " + Server.url, flush=True)
        if Browser:
            webbrowser.open(Server.url)
        try:
            Server.join()
        except KeyboardInterrupt:
            pass
        finally:
            Server.stop()
    else:
        if Ready:
            Root.Ready(Ready)
        Root.Start()

def Run(Document, Backend, Folder, Port=0, Browser=True, On_Build=None, Debug=False, Programs=None):
    # A contributor checkout supplies the same public import during explicit app execution.
    # Relative file access in project Python follows Main.py for the lifetime of the app.
    Folder = Path(Folder).resolve()
    Previous = Path.cwd()
    Checkout = "Gluonix" not in sys.modules and Path(__file__).with_name("L_Package.py").is_file()
    if Checkout:
        from Lib import L_Package
        sys.modules["Gluonix"] = L_Package
    try:
        os.chdir(Folder)
        return _Run_Application(Document, Backend, Folder, Port, Browser, On_Build, Debug, Programs)
    finally:
        if Checkout and sys.modules.get("Gluonix") is L_Package:
            del sys.modules["Gluonix"]
        os.chdir(Previous)

def _Run_Application(Document, Backend, Folder, Port, Browser, On_Build, Debug, Programs=None):
    Width = max(Item["props"]["Width"] for Item in Document["screens"])
    Height = max(Item["props"]["Height"] for Item in Document["screens"])
    Flexible = any(Node.get("layout") for Page in Document["screens"] for Node in Page["nodes"])
    Fill = Flexible and Backend == "WB"
    Window_Settings = Window_Options(Document)
    Root = UI.GUI(
        Base=Backend,
        Title=Window_Settings["title"] or Document["title"],
        Persistent=Window_Settings["persistent"],
        Closable=Window_Settings["closable"],
        Resizable=Window_Settings["resizable"],
        Always_On_Top=Window_Settings["topmost"],
        Width="100%" if Fill else Width,
        Height="100%" if Fill else Height,
        Background=Document["screens"][0]["props"]["Background"],
        IP="127.0.0.1",
        Port=Port,
        HTTPS=False,
        Scroll=not Flexible,
        Error_Log=False,
        Use_Client_Area=True,
    )
    Root._Resource_Folder = str(Folder)
    Set_Icon(Root,Folder,Window_Settings,Backend)
    def _Build():
        try:
            if Fill:
                # A full-size browser frame needs to keep following viewport changes.
                Root.Maximize(Auto=False)
            if Backend == "TK":
                Window = Root.Widget()
                Outer, Inner = Window.GetSize(), Window.GetClientSize()
                Window.SetSize((Width + Outer.width - Inner.width, Height + Outer.height - Inner.height))
            if Document.get("options",{}).get("window"):
                Apply_Window(Root,Backend,Folder,Window_Settings)
            App = Application(Root, Document, Folder, Folder / "Main.py", Debug, Programs)
            Root._Application = App
            print("Application ready (" + Backend + ")", flush=True)
            if On_Build:
                On_Build(App)
        except Exception:
            _Report(traceback.format_exc())
            UI.Label(
                Root,
                Left=10,
                Top=10,
                Width=Width - 20,
                Height=48,
                Value="Application error. See output.",
                Foreground="#C12244",
            ).Create()
    Pages = Document["screens"] + Document.get("components", [])
    if Backend == "TK" and any(Node["kind"] == "Scene" for Page in Pages for Node in Page["nodes"]) and _Scene_Installed():
        from Lib.L_Graphics import Start_Graphics
        Root.Page(lambda: Start_Graphics(Root, Folder, Width, Height, _Build, _Report, On_Build is None))
    else:
        Root.Page(_Build)
    Start(Root, Backend, Browser)

def Main(Default=None, *, Program=None):
    from Lib.L_Version import Version
    Parser = argparse.ArgumentParser(prog=Program)
    Parser.add_argument("--version", action="version", version="Gluonix " + Version)
    Project = Path(Default) if Default else Path(__file__).resolve().parents[1] / "Main.py"
    Parser.add_argument("project", nargs="?", type=Path, default=Project if Default or Project.is_file() else None)
    Parser.add_argument("--base", choices=["TK", "WB"], default=None, type=str.upper)
    Parser.add_argument("--port", type=int, default=0)
    Parser.add_argument("--no-browser", action="store_true")
    Parser.add_argument("--live-preview", action="store_true", help=argparse.SUPPRESS)
    Parser.add_argument("--debug-preview", action="store_true", help=argparse.SUPPRESS)
    Parser.add_argument("--preview-arguments",help=argparse.SUPPRESS)
    Arguments = Parser.parse_args()
    if Arguments.live_preview and Arguments.preview_arguments:
        import json
        Values = json.loads(Arguments.preview_arguments)
        if not isinstance(Values,list) or not all(isinstance(Value,str) for Value in Values):
            Parser.error("Preview arguments must be a list of strings.")
        sys.argv = [str(Arguments.project),*Values]
    if Arguments.project is None:
        Parser.error("Specify a project folder or Main.py.")
    Arguments.project = Arguments.project.expanduser().resolve()
    if Arguments.project.is_dir():
        Arguments.project /= "Main.py"
    Document = Read_Project(Arguments.project)
    Folder = Arguments.project.resolve().parent
    def _Watch(App):
        from Lib.L_Live import Watch
        Watch(App,Folder)
    Run(Document, Arguments.base or Window_Options(Document)["backend"], Folder, Arguments.port, not Arguments.no_browser,
        On_Build=_Watch if Arguments.live_preview else None,Debug=Arguments.debug_preview)

if __name__ == "__main__":
    Main()
