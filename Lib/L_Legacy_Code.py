"""Translate common 7.x startup patterns. Source is parsed as data, never imported."""

import ast
import re
from pathlib import Path

from Lib.L_Project import Widget_Paths
from Lib.L_Legacy_Startup import Expand_Program, Surfaces, Thread_Target

_Flow_Menu = """
def _Legacy_Flow_Command(Root, Chart, Label, Callback, Type=""):
    if not hasattr(Chart, "_Legacy_Commands"):
        Chart._Legacy_Commands = []
        Chart._Legacy_Menu = Gluonix.Menu(Root.Root).Create()
        def _Open(Event):
            Commands = {}
            for Name, Function, Kinds in Chart._Legacy_Commands:
                if not Kinds or Event.Node.get("Type") in Kinds:
                    Info = dict(Event.args, Event="Context_Menu", Command=Name)
                    Commands[Name] = lambda *Args, Action=Function, Data=Info: Action(Data)
            if Commands:
                Chart._Legacy_Menu.Set(Commands)
                Chart._Legacy_Menu.Open()
        Chart.Bind(On_Node_Right_Click=_Open)
    Kinds = [Type] if isinstance(Type, str) and Type else Type
    Chart._Legacy_Commands.append((Label, Callback, Kinds))
"""

_Flow_Data = """
def _Legacy_Flow_Data(Chart):
    Data = Chart.Export(Fire=False)
    for Edge in Data['Edges'].values():
        for Side in ('From', 'To'):
            Edge[Side + 'ID'] = Edge.get(Side + '_Node')
            for Key in ('Index', 'Side'):
                Edge[Side + Key] = Edge.get(Side + '_' + Key)
    return Data
"""

_Timer = """
def _Legacy_Timer(Root, Steps):
    def _Next():
        Delay = next(Steps, None)
        if Delay is not None:
            Root.After(max(1, int(1000 * Delay)), _Next)
    _Next()
"""

_Animation = """
def _Legacy_Animate(Root, Item, Hide=False):
    Keys = ('Left', 'Top', 'Width', 'Height')
    Final = Item.Position()[:2] + Item.Size()
    Start = [getattr(Item, '_Legacy_' + Key, Value) for Key, Value in zip(Keys, Final)]
    Duration = max(1, int(1000 * getattr(Item, '_Legacy_Time', 0.25)))
    Token = object()
    Item._Legacy_Token = Token
    def _Step(Time):
        if Item._Legacy_Token is not Token:
            return
        Progress = min(1, Time / Duration)
        Item.Config(**{Key: round(A + (B - A) * Progress) for Key, A, B in zip(Keys, Start, Final)})
        if Time < Duration:
            Root.After(16, lambda: _Step(Time + 16))
        else:
            Item.Animate(Hide=Hide)
    _Step(0)
    Item.Show()

def _Legacy_Config(Item, **Options):
    for Key in list(Options):
        if Key.startswith('Animate_'):
            setattr(Item, '_Legacy_' + Key[8:], Options.pop(Key))
    return Item.Config(**Options)
"""

def _Path(Node):
    if isinstance(Node, ast.Name):
        return Node.id
    if isinstance(Node, ast.Attribute):
        return _Path(Node.value) + "." + Node.attr
    return ""

def _Expression(Text):
    return ast.parse(Text, mode="eval").body

def _Number(Node):
    return isinstance(Node, ast.Constant) and type(Node.value) in (int, float) or (
        isinstance(Node, ast.UnaryOp) and isinstance(Node.op, ast.USub) and _Number(Node.operand))

class _Translate(ast.NodeTransformer):
    def __init__(self, Paths, Scale, Folder, Image, Warn, Tools, Video):
        self._Tools, self._Video, self._Aliases = Tools, Video, {}
        self._Paths, self._Scale, self._Folder = Paths, Scale, Folder
        self._Image, self._Warn = Image, Warn
        self._Helpers, self._Assets, self._Timers = set(), set(), set()
        self._Timer = False
        self._Charts = {}

    def visit_Attribute(self, Node):
        Path_Name = _Path(Node)
        Prefix, Separator, Tail = Path_Name.partition(".")
        if Prefix in self._Aliases and Separator:
            Original = self._Aliases[Prefix] + "." + Tail
            if Original in self._Paths and self._Paths[Original] != self._Paths[self._Aliases[Prefix]] + "." + Tail:
                return _Expression(self._Paths[Original])
        if Path_Name in self._Paths and isinstance(Node.ctx, ast.Load):
            return _Expression(self._Paths[Path_Name])
        if Path_Name in ("Root.Config", "Root.Widget", "Root.Size", "Root.Position", "Root.Title", "Root.Config_Get", "Root.Maximize", "Root.Minimize"):
            return _Expression("Root.Root." + Node.attr)
        if Path_Name.startswith("Root.") and Path_Name.count(".") == 1 and Node.attr not in ("After", "Close", "Bind", "Show", "Root"):
            raise ValueError("Unresolved legacy reference " + Path_Name)
        return self.generic_visit(Node)

    def Alias(self, Node):
        if len(Node.targets) == 1 and isinstance(Node.targets[0], ast.Name):
            Name = Node.targets[0].id
            self._Aliases.pop(Name, None)
            if _Path(Node.value) in self._Paths:
                self._Aliases[Name] = _Path(Node.value)

    def visit_FunctionDef(self, Node):
        if Node.name == "Try_Color_Picker" and [Item.arg for Item in Node.args.args] == ["Event", "Current_Text", "Widget"] and "colorchooser.askcolor" in ast.unparse(Node):
            Node.body = ast.parse("return Root.Root.Color(Value=Current_Text) or None").body
            self._Warn("Check the shared color picker on both targets.")
            return Node
        Previous, self._Timer = self._Timer, Node.name in self._Timers
        self.generic_visit(Node)
        self._Timer = Previous
        return Node

    def Chart(self, Node, Document):
        if not isinstance(Node, ast.Assign) or not isinstance(Node.value, ast.Call) or len(Node.targets) != 1:
            return
        Call = Node.value
        if not _Path(Call.func).endswith(".Flowchart") or Call.args or Call.keywords:
            return
        Target = self._Paths.get(_Path(Call.func.value))
        Paths = Widget_Paths(Document)
        for Page in Document["screens"]:
            for Item in Page["nodes"]:
                if Item["kind"] == "Frame" and "Root." + Paths[Item["id"]] == Target:
                    if any(Child["parent_id"] == Item["id"] for Child in Page["nodes"]):
                        raise ValueError("A shared flowchart canvas requires manual conversion.")
                    self._Charts[_Path(Node.targets[0])] = Item
                    Node.value = Call.func.value
                    self._Warn("Check the Flowchart change callback, styling and node layout.")
                    return

    def _Chart_Call(self, Node, Chart, Method):
        if Method in ("Canvas_Width", "Canvas_Height"):
            return _Expression(f"{Chart}.View_Size()[{int(Method == 'Canvas_Height')}]")
        if Method == "Thickness":
            Value = next((Item.value for Item in Node.keywords if Item.arg == "Value"), None)
            Value = Value or (Node.args[0] if Node.args else ast.Constant(2))
            return ast.Call(_Expression(Chart + ".Config"), [], [ast.keyword("Edge_Thickness", Value)])
        if Method == "To_Dict":
            self._Helpers.add(_Flow_Data)
            return _Expression(f"_Legacy_Flow_Data({Chart})")
        if Method == "Callback":
            Function = ast.unparse(Node.args[0])
            return _Expression(f"{Chart}.Bind(On_Change=lambda Event: {Function}(dict(Event.args, Event=Event.name)))")
        if Method == "Context_Menu_Add":
            if len(Node.args) not in (2, 3) or any(Option.arg != "Type" for Option in Node.keywords):
                raise ValueError("Unsupported custom flowchart menu command.")
            self._Warn("Check the custom flowchart menu command " + ast.unparse(Node.args[0]) + " and its callback data.")
            self._Helpers.add(_Flow_Menu)
            Node.func = _Expression("_Legacy_Flow_Command")
            self.generic_visit(Node)
            Node.args[:0] = [_Expression("Root"), _Expression(Chart)]
            return Node
        if Method == "Add_Node":
            for Option in Node.keywords:
                if Option.arg in ("X", "Y", "Width", "Height") and _Number(Option.value):
                    Option.value = ast.Constant(round(ast.literal_eval(Option.value) * self._Scale[Option.arg in ("Y", "Height")]))
        return self.generic_visit(Node)

    def visit_If(self, Node):
        # A missing clip should leave the Play button usable, with its original icon.
        if isinstance(Node.test, ast.Call) and isinstance(Node.test.func, ast.Attribute) and Node.test.func.attr == "Playing":
            Name = _Path(Node.test.func.value)
            if self._Tools.Player(Name) and len(Node.orelse) >= 3:
                Load, Play = Node.orelse[:2]
                if (isinstance(Load, ast.Expr) and isinstance(Load.value, ast.Call) and _Path(Load.value.func) == Name + ".Set"
                        and ast.unparse(Play) == Name + ".Play()"):
                    Node.orelse = [ast.If(ast.BoolOp(ast.And(), [Load.value, Play.value]), Node.orelse[2:], [])]
        return self.generic_visit(Node)

    def visit_Call(self, Node):
        Path_Name = _Path(Node.func)
        Owner, Separator, Method = Path_Name.rpartition(".")
        Adapted = self._Tools.Convert(Node, Path_Name, self.visit)
        if Adapted is not None:
            return Adapted
        Target = Thread_Target(Node)
        if Target and Target in self._Timers:
            self._Helpers.add(_Timer)
            self._Warn("Converted a sleeping thread to window timers. Check timing and responsiveness.")
            return _Expression(f"_Legacy_Timer(Root, {Target}())")
        if Method == "geometry" and isinstance(Node.func.value, ast.Call) and _Path(Node.func.value.func) == "Root.Widget":
            if len(Node.args) == 1 and isinstance(Node.args[0], ast.JoinedStr):
                Parts = Node.args[0].values
                if len(Parts) == 4 and all(isinstance(Parts[Key], ast.FormattedValue) for Key in (1, 3)) and all(isinstance(Parts[Key], ast.Constant) and Parts[Key].value == "+" for Key in (0, 2)):
                    return ast.Call(_Expression("Root.Root.Config"), [], [ast.keyword(Key, self.visit(Part.value))
                                    for Key, Part in zip(("Left", "Top"), Parts[1::2])])
        if Owner and Owner in self._Charts:
            return self._Chart_Call(Node, Owner, Method)
        if Path_Name == "Root.Menu" and not Node.args and not Node.keywords:
            return _Expression("Gluonix.Menu(Root.Root).Create()")
        if Path_Name == "_thread.start_new_thread":
            if len(Node.args) != 2 or _Path(Node.args[0]) not in self._Timers:
                raise ValueError("Review background worker and UI thread access.")
            self._Helpers.add(_Timer)
            self._Warn("Converted a sleeping worker to window timers. Check timing and responsiveness.")
            return _Expression(f"_Legacy_Timer(Root, {_Path(Node.args[0])}())")
        if self._Timer and Path_Name == "time.sleep":
            return ast.Yield(self.visit(Node.args[0]))
        if Path_Name.endswith((".Editor", ".Viewport", ".Player", ".Flowchart")):
            raise ValueError("Custom " + Path_Name.split(".")[-1] + " API requires a manual port.")
        if isinstance(Node.func, ast.Attribute) and Node.func.attr == "event_generate":
            Owner = Node.func.value
            if isinstance(Owner, ast.Call) and _Path(Owner.func).endswith(".Widget") and ast.unparse(Node.args[0]) == "'<Button-1>'":
                Node.func.value, Node.func.attr, Node.args = Owner.func.value, "Open", []
                self._Warn("Check the replacement for the Tk click event.")
        self.generic_visit(Node)
        if not isinstance(Node.func, ast.Attribute):
            return Node
        Method = Node.func.attr
        if Method == "Position" and not Node.args and not Node.keywords:
            return ast.Subscript(Node, ast.Slice(upper=ast.Constant(2)), ast.Load())
        if Method in ("Position", "Size", "Place"):
            for Index, Argument in enumerate(Node.args[:2]):
                if _Number(Argument):
                    Node.args[Index] = ast.Constant(round(ast.literal_eval(Argument) * self._Scale[Index]))
        if Method in ("Config", "Position", "Size", "Place"):
            for Option in Node.keywords:
                if Option.arg is None:
                    continue
                Option.arg = {"Outline": "Border_Color", "Radius": "Border_Radius", "Disabled": "Disable"}.get(Option.arg, Option.arg)
                Key = Option.arg.removeprefix("Animate_")
                if Key in ("Left", "Width", "Height", "Top") and _Number(Option.value):
                    Option.value = ast.Constant(round(ast.literal_eval(Option.value) * self._Scale[Key in ("Height", "Top")]))
        if Method == "Animate" or Method == "Config" and any((Item.arg or "").startswith("Animate_") for Item in Node.keywords):
            self._Helpers.add(_Animation)
            Node.args.insert(0, Node.func.value)
            if Method == "Animate":
                Node.args.insert(0, _Expression("Root"))
            Node.func = _Expression("_Legacy_" + Method)
        if Method == "Open":
            for Option in Node.keywords:
                if Option.arg == "Widget" and isinstance(Option.value, ast.Attribute):
                    Option.value = ast.Attribute(Option.value, "Control", ast.Load())
        return Node

    def visit_Constant(self, Node):
        if self._Video and self._Tools.Has_Player() and isinstance(Node.value, str) and re.fullmatch(r"[\w /\\.-]+\.mp4", Node.value, re.I):
            File = Path(Node.value)
            if not File.anchor and ".." not in File.parts:
                Key = self._Video(self._Folder / File)
                if Key:
                    self._Assets.add(Key)
                    return _Expression(f"str(_Legacy_Path(__file__).parent / {Key!r})")
                self._Warn("Missing or unsupported local MP4 (64 MiB limit). Include " + Node.value + " before importing.")
        if isinstance(Node.value, str) and re.fullmatch(r"(?:\.[/\\])?[\w /\\.-]+\.(?:png|jpg|jpeg|gif|webp|bmp)", Node.value, re.I):
            File = Path(Node.value)
            Key = None if File.anchor or ".." in File.parts else self._Image(self._Folder / File)
            if Key:
                self._Assets.add(Key)
                return _Expression(f"str(_Legacy_Path(__file__).parent / {Key!r})")
            self._Warn("Check missing image " + Node.value)
        return Node

def _Startup(Tree):
    for Node in Tree.body:
        if isinstance(Node, ast.If) and ast.unparse(Node.test) in ("__name__ == '__main__'", "'__main__' == __name__"):
            yield from Node.body
        else:
            yield Node

def Convert_Code(Document, Script, Paths, Scale, Warn, Image, Video=None):
    Source = Script.read_text(encoding="utf-8-sig", errors="replace")
    try:
        Tree = ast.parse(Source)
        Expand_Program(Tree, Script.parent, Warn)
        Tools = Surfaces(Document, Paths, Tree, Warn)
        Translate = _Translate(Paths, Scale, Script.parent, Image, Warn, Tools, Video)
        Statements, Modules, Globals = [], list(Tools.Modules()), set()
        Functions = {Item.name: Item for Item in _Startup(Tree) if isinstance(Item, ast.FunctionDef)}
        for Node in ast.walk(Tree):
            if isinstance(Node, ast.Import):
                for Alias in Node.names:
                    if Alias.name.split(".")[0] in ("Program", "Widget", "Nucleon"):
                        raise ValueError("Local Python package " + Alias.name + " requires a manual port.")
            Target = Thread_Target(Node)
            if Target in Functions and any(isinstance(Item, ast.Call) and _Path(Item.func) == "time.sleep"
                                           for Item in ast.walk(Functions[Target])):
                Translate._Timers.add(Target)
            if not isinstance(Node, ast.Call) or _Path(Node.func) != "_thread.start_new_thread":
                continue
            if len(Node.args) == 2 and ast.unparse(Node.args[1]) == "()":
                Name = _Path(Node.args[0])
                if Name in Functions and any(isinstance(Item, ast.Call) and _Path(Item.func) == "time.sleep"
                                             for Item in ast.walk(Functions[Name])):
                    Translate._Timers.add(Name)
        for Node in _Startup(Tree):
            if isinstance(Node, ast.ImportFrom):
                if Node.module == "Nucleon.Runner":
                    continue
                if Node.module == "Widget.Slider" and ast.unparse(Node) == "from Widget.Slider import Slider":
                    File = Script.parent / "Widget/Slider.py"
                    if File.is_file() and File.resolve().is_relative_to(Script.parent):
                        Modules.append(dict(name="Slider.py", code=File.read_text(encoding="utf-8-sig")))
                        Warn("Check the imported Slider.py helper and drag events.")
                        continue
                if (Node.module or "").split(".")[0] in ("Program", "Widget", "Nucleon"):
                    raise ValueError("Local Python package " + str(Node.module) + " requires a manual port.")
            if isinstance(Node, ast.Expr) and isinstance(Node.value, ast.Call) and _Path(Node.value.func) == "Root.Start":
                continue
            if isinstance(Node, ast.Assign):
                Translate.Alias(Node)
                Globals.update(Item.id for Item in ast.walk(Node) if isinstance(Item, ast.Name) and isinstance(Item.ctx, ast.Store))
            Translate.Chart(Node, Document)
            Statements.append(Translate.visit(Node))
        Body = ([ast.Global(sorted(Globals))] if Globals else []) + Statements
        Start = ast.parse("def On_Start(Root): pass").body[0]
        Start.body = Body or [ast.Pass()]
        Code = "import UI as Gluonix\nfrom PIL import Image as _Legacy_Image\nfrom pathlib import Path as _Legacy_Path\n\n"
        Code += ast.unparse(ast.fix_missing_locations(Start)) + "\n" + "".join(sorted(Translate._Helpers))
        for Module in Modules + [dict(name="main.py", code=Code)]:
            compile(Module["code"], Module["name"], "exec")
        Tools.Apply()
        for Chart in Translate._Charts.values():
            Chart["kind"] = "Flowchart"
        Document["code"] = Code
        Document["scripts"] = Modules
        if Translate._Assets:
            Document["code_assets"] = sorted(Translate._Assets)
        Warn("Startup Python was translated to On_Start. Review bindings, imports, pixel constants and external files before Run.")
    except (SyntaxError, ValueError, TypeError, IndexError, RecursionError, OverflowError, OSError) as Error:
        Warn(f"{Error} Original startup code is inactive in Legacy_Source.py.")
        Document["scripts"] = [dict(name="Legacy_Source.py", code="".join("# " + Line + "\n" for Line in Source.replace("\0", "").splitlines()))]
