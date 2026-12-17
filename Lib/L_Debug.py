"""Source-only preview debugger. Active solely for an explicit Designer debug launch."""
import os
import ast
import json
import operator
from pathlib import Path
import reprlib
import sys
import time
import threading

_Compare = {ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Lt:operator.lt,ast.LtE:operator.le,
            ast.Gt:operator.gt,ast.GtE:operator.ge,ast.Is:operator.is_,ast.IsNot:operator.is_not}
_Simple = (str,int,float,bool,type(None))

def _Read(Node, Frame):
    if isinstance(Node,ast.Name):
        if Node.id in Frame.f_locals:
            return Frame.f_locals[Node.id]
        return Frame.f_globals[Node.id]
    if isinstance(Node,ast.Subscript):
        Item = _Read(Node.value,Frame)
        Key = ast.literal_eval(Node.slice)
        if type(Item) in (list,tuple,dict,str) and type(Key) in (int,str):
            return Item[Key]
    if isinstance(Node,ast.Attribute) and Node.attr in ("State","Screen_State") and isinstance(Node.value,ast.Name) and Node.value.id=="Root":
        return getattr(_Read(Node.value,Frame),Node.attr)
    if isinstance(Node,ast.Compare) and len(Node.ops)==1:
        Left,Right = _Read(Node.left,Frame),_Read(Node.comparators[0],Frame)
        if type(Left) in _Simple and type(Right) in _Simple:
            return _Compare[type(Node.ops[0])](Left,Right)
    return ast.literal_eval(Node)

def Inspect_Value(Expression, Frame):
    if not Expression or len(Expression)>512:
        raise ValueError("Use a name, index, literal or comparison.")
    return _Read(ast.parse(Expression,mode="eval").body,Frame)

def _Edit(Frame, Name, Value):
    if not Name.isidentifier() or Name.startswith("__") or Name not in Frame.f_locals:
        raise ValueError("Choose an existing local variable.")
    if len(Value)>4096:
        raise ValueError("Use a short Python literal.")
    Updated = ast.literal_eval(Value)
    Values = Frame.f_locals
    Values[Name] = Updated
    if sys.version_info<(3,13) and Frame.f_code.co_flags & 1:
        if sys.implementation.name!="cpython":
            raise ValueError("This interpreter cannot update frame locals.")
        import ctypes
        ctypes.pythonapi.PyFrame_LocalsToFast(ctypes.py_object(Frame),ctypes.c_int(0))
    if Frame.f_locals[Name] is not Updated:
        raise ValueError("The interpreter rejected this edit.")

def _Children(Item):
    from itertools import islice
    if type(Item) in (list,tuple,dict):
        Pairs = Item.items() if type(Item) is dict else enumerate(Item)
        return [(repr(Key),Value) for Key,Value in islice(Pairs,80) if type(Key) in (str,int)]
    return []

def _Stack(Frame, Sources):
    Frames = []
    while Frame and len(Frames)<40:
        if Frame.f_code.co_filename in Sources:
            Frames.append(Frame)
        Frame = Frame.f_back
    return Frames

def _Pause(Frame, Sources, Inspect, Settings, Reason):
    Frames = _Stack(Frame,Sources)
    Selected,Message,Path = 0,"",""
    while True:
        Target = Frames[Selected]
        Values = {Key:reprlib.repr(Item) for Key,Item in list(Target.f_locals.items())[:120] if not Key.startswith("__")}
        for Key in Settings.get("watch",[])[:40]:
            try:
                Values[Key] = reprlib.repr(Inspect_Value(Key,Target))
            except Exception:
                Values[Key] = "<unavailable>"
        Children = {}
        if Path:
            try:
                Item = Inspect_Value(Path,Target)
                Message = Path+" = "+reprlib.repr(Item)
                Children = {Path+"["+Key+"]":reprlib.repr(Value) for Key,Value in _Children(Item) if len(Key)<120}
            except Exception as Error:
                Message = str(Error)
                Path = ""
        Stack = [[Sources[Entry.f_code.co_filename],Entry.f_lineno,Entry.f_code.co_name] for Entry in Frames]
        Names = {Item.ident:Item.name for Item in threading.enumerate()}
        Threads = [[Names.get(Key,str(Key)),Item.f_code.co_name,Item.f_lineno] for Key,Item in sys._current_frames().items()][:60]
        Stacks = []
        for Key,Entry in list(sys._current_frames().items())[:60]:
            if Key!=threading.get_ident():
                Stacks.extend([Names.get(Key,str(Key)),Sources[Item.f_code.co_filename],Item.f_lineno,Item.f_code.co_name] for Item in _Stack(Entry,Sources)[:12])
        Data = dict(threads=Threads,thread_stacks=Stacks,pid=os.getpid(),thread=threading.current_thread().name,thread_id=threading.get_ident(),file=Stack[Selected][0],line=Target.f_lineno,values=Values,application=Inspect(),stack=Stack,
                    frame=Selected,reason=Reason,message=Message,children=Children)
        print("@Gluonix "+json.dumps(Data),flush=True)
        Command = sys.stdin.readline().strip()
        if Command in ("continue","step","next","out",""):
            return Command or "continue"
        Message,Path = "",""
        try:
            Request = json.loads(Command)
            if "until" in Request:
                Settings["_until"] = Request["until"]
                return "continue"
            if "frame" in Request:
                Selected = max(0,min(len(Frames)-1,int(Request["frame"])))
            if "settings" in Request:
                Settings.update(Request["settings"])
            if "set" in Request:
                _Edit(Target,Request["set"],Request["value"])
            Path = Request.get("inspect","")
        except Exception as Error:
            Message = str(Error)

def Trace_Project(Programs, Names, Inspect, Settings=None):
    if getattr(Trace_Project,"_Attached",False):
        return
    if Settings is None:
        Settings = json.loads(sys.stdin.readline())
    Sources = {getattr(Program,"co_filename",Program):Name for Program,Name in zip(Programs,Names)}
    Trace_Project._Attached = True
    Control = Path(Settings["control"]) if Settings.get("control") else None
    Stamp,Next_Check = None,0
    Hits,Local,Console = {},threading.local(),threading.Lock()
    def _Trace(Frame, Event, Value):
        nonlocal Stamp,Next_Check
        Name = Sources.get(Frame.f_code.co_filename)
        if not Name:
            return None
        if not hasattr(Local,"Entering"):
            Local.Entering,Local.Command,Local.Origin = set(),"continue",None
        Entering,Command,Origin = Local.Entering,Local.Command,Local.Origin
        if Event=="call" and Frame.f_code.co_name in Settings.get("functions",[]):
            Entering.add(id(Frame))
        if Event=="return":
            Entering.discard(id(Frame))
        if Event=="return" and Frame is Origin:
            Local.Origin = Frame.f_back
        if Event not in ("line","exception"):
            return _Trace
        if Control and time.monotonic()>=Next_Check:
            Next_Check = time.monotonic()+.15
            try:
                Modified = Control.stat().st_mtime_ns
                if Stamp!=Modified:
                    Settings.update(json.loads(Control.read_text(encoding="utf8")))
                    Stamp = Modified
            except (OSError,ValueError):
                pass
        Row = Frame.f_lineno
        Reason = ""
        if Event=="exception":
            if not Settings.get("exceptions") or Value[0] in (StopIteration,StopAsyncIteration,GeneratorExit):
                return _Trace
            Filters = Settings.get("exception_names",[])
            if Filters and Value[0].__name__ not in Filters:
                return _Trace
            Reason = Value[0].__name__+"   "+reprlib.repr(Value[1])
        elif id(Frame) in Entering:
            Entering.discard(id(Frame))
            Reason = "Function   "+Frame.f_code.co_name
        elif Settings.get("_until")==[Name,Row]:
            Reason = "Run to cursor"
        elif Command=="step" or Command in ("next","out") and Frame is Origin:
            Reason = "Step"
        if Event=="line" and Row in Settings.get("points",{}).get(Name,[]):
            Key = Name+"#"+str(Row)
            Rule = Settings.get("rules",{}).get(Key,{})
            Hits[Key] = Hits.get(Key,0)+1
            Condition = Rule.get("if","")
            try:
                Match = Hits[Key]>=Rule.get("hit",1) and (not Condition or bool(Inspect_Value(Condition,Frame)))
                if Match and Rule.get("log"):
                    print(f"{Name} · {Row}   "+Rule["log"]+"   "+str(Hits[Key]),flush=True)
                elif Match:
                    Reason = "Breakpoint   ·   hit "+str(Hits[Key])
            except Exception as Error:
                Reason = "Condition error   "+str(Error)
        if Reason:
            Settings.pop("_until",None)
            # Only one thread may own the Designer command stream at a time.
            with Console:
                Local.Command = _Pause(Frame,Sources,Inspect,Settings,Reason)
                Local.Origin = Frame if Local.Command=="next" else Frame.f_back if Local.Command=="out" else None
        return _Trace
    threading.settrace(_Trace)
    sys.settrace(_Trace)
