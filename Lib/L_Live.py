"""Visual-only updates for explicitly launched Designer previews."""

import json
from pathlib import Path
from collections import deque
from itertools import islice
import reprlib
import sys
import time
import tracemalloc

Live_Keys = ("Left","Top","Width","Height","Background","Foreground","Border_Color","Border_Size",
             "Font_Size","Font_Weight","Font_Family","Border_Radius","Padding","Value","Display","Disable")

def Visuals(Document):
    Values = {}
    for Page in Document["screens"]:
        for Node in Page["nodes"]:
            Values[Node["id"]] = {Key:Node["props"][Key] for Key in Live_Keys if Key in Node["props"]}
    return Values

def Publish_Changes(Folder, Original, Document):
    Current = Visuals(Document)
    Changes = {Name:{Key:Value for Key,Value in Fields.items() if Original[Name].get(Key)!=Value}
               for Name,Fields in Current.items() if Name in Original}
    Temporary = Folder/"Live.tmp"
    Temporary.write_text(json.dumps({Name:Fields for Name,Fields in Changes.items() if Fields}),encoding="utf-8")
    Temporary.replace(Folder/"Live.json")

class Monitor:
    def __init__(self, App, Folder):
        self._App = App
        self._File = Path(Folder)/"Monitor.json"
        self._Stamp = self._Picked = None
        self._Enabled = self._Bound = self._Memory = False
        self._Start = self._Next = 0
        self._Calls,self._Frames,self._Handlers = {},{},{}
        self._Events = deque(maxlen=30)
        self._Paths = {Value.Path:Key for Key,Value in App._Targets.items()}
        self._Sources = {File.casefold():Name for File,Name in _Sources(App,Folder).items()}

    def _Profile(self, Frame, Event, Value):
        if Event=="call":
            File = self._Sources.get(Frame.f_code.co_filename.casefold())
            if File:
                self._Frames[id(Frame)] = (time.perf_counter(),(File,Frame.f_code.co_name,Frame.f_code.co_firstlineno))
        elif Event=="return":
            Entry = self._Frames.pop(id(Frame),None)
            if Entry:
                Start,Key = Entry
                Record = self._Calls.setdefault(Key,[0,0.0])
                Record[0] += 1
                Record[1] += (time.perf_counter()-Start)*1000

    def Event(self, Path, Key, Duration):
        Entry = self._Handlers.setdefault((Path,Key),[0,0.0])
        Entry[0] += 1
        Entry[1] += Duration
        self._Events.appendleft((Path,Key,round(Duration,3)))
        self._Picked = self._Paths.get(Path)

    def _Pick(self, Key, Event):
        Event.Skip()
        if self._Enabled:
            self._Picked = Key

    def _Toggle(self, Enable):
        from UI.X_Platform import Toolkit
        if self._Enabled==Enable:
            return
        self._Enabled = Enable
        if Enable:
            if not self._Bound:
                for Key,Widget in self._App._Targets.items():
                    Control = getattr(Widget.Control,"_Widget",None)
                    if Control:
                        Control.Bind(Toolkit.EVT_LEFT_DOWN,lambda Event,Name=Key:self._Pick(Name,Event))
                self._Bound = True
            self._App._Monitor = self
            self._Start,self._CPU = time.monotonic(),time.process_time()
            self._Memory = not tracemalloc.is_tracing()
            if self._Memory:
                tracemalloc.start()
            if sys.getprofile() is None:
                sys.setprofile(self._Profile)
        else:
            self._App._Monitor = None
            if sys.getprofile()==self._Profile:
                sys.setprofile(None)
            if self._Memory:
                tracemalloc.stop()
            self._Frames.clear()

    def Poll(self):
        if self._App._Closed:
            return self._Toggle(False)
        try:
            Stamp = self._File.stat().st_mtime_ns
            if self._Stamp!=Stamp:
                Request = json.loads(self._File.read_text(encoding="utf8"))
                self._Toggle(Request.get("enabled") is True)
                if Request.get("widget") in self._App._Targets:
                    self._Picked = Request["widget"]
                    self._Next = 0
                self._Stamp = Stamp
        except (OSError,ValueError):
            pass
        Now = time.monotonic()
        if not self._Enabled or Now<self._Next:
            return
        self._Next = Now+.8
        CPU = time.process_time()
        Percent = round(100*(CPU-self._CPU)/max(.01,Now-self._Start),1)
        self._Start,self._CPU = Now,CPU
        Widget = self._App._Targets.get(self._Picked)
        Details = {}
        if Widget:
            for Key in Live_Keys:
                try:
                    Value = Widget.Control.Config_Get(Key)
                    if isinstance(Value,dict) and Key in Value:
                        Details[Key] = reprlib.repr(Value[Key])
                except Exception:
                    pass
        Calls = sorted(self._Calls.items(),key=lambda Pair:-Pair[1][1])[:60]
        Data = dict(cpu=Percent,memory=round(tracemalloc.get_traced_memory()[0]/1048576,2),
                    calls=[[*Name,Count,round(Duration,3)] for Name,(Count,Duration) in Calls],
                    events=list(self._Events),handlers=[[*Name,Count,round(Duration,3)] for Name,(Count,Duration) in list(self._Handlers.items())[:100]],
                    state={str(Key):reprlib.repr(Value) for Key,Value in islice(self._App._State.items(),50)},
                    screens={str(Key):reprlib.repr(Value) for Key,Value in islice(self._App._Screen_State.items(),30)},
                    widget=self._Picked,properties=Details)
        print("@GluonixMonitor "+json.dumps(Data),flush=True)

def _Sources(App, Folder):
    from Lib.L_Project import Project_Sources
    return {str(Path(Folder)/("Main.py" if Name=="main.py" else Name if Name.startswith(("Screens/","Components/")) else "Scripts/"+Name)):Name for Name in Project_Sources(App._Model)}

def Reload_Functions(App, Folder, Updated):
    import ast
    from types import CodeType, FunctionType
    from Lib.L_Project import Project_Sources
    Sources = Project_Sources(App._Model)
    if Sources.keys()!=Updated.keys():
        raise ValueError("Files changed. Restart the preview.")
    Changes,Names = [],set()
    def _Shape(Text):
        Tree = ast.parse(Text)
        Bodies = {}
        for Part in Tree.body:
            if type(Part) is ast.FunctionDef and not Part.decorator_list and not getattr(Part,"type_params",[]):
                if Part.name in Bodies:
                    raise ValueError("Repeated definition. Restart the preview.")
                Bodies[Part.name] = ast.dump(ast.Module(body=Part.body,type_ignores=[]))
                Part.body = []
        return ast.dump(Tree),Bodies
    for File,Name in _Sources(App,Folder).items():
        Text,Before = Updated[Name],Sources[Name]["code"]
        if Text==Before:
            continue
        Shape,Old = _Shape(Before)
        New_Shape,New = _Shape(Text)
        if Shape!=New_Shape:
            raise ValueError(Name+" changed outside ordinary function bodies. Restart the preview.")
        # Read code objects only. Never execute the module again.
        Program = compile(Text,File,"exec",dont_inherit=True)
        for Key in New:
            if Old[Key]==New[Key]:
                continue
            Function = App._Scope.get(Key)
            Codes = [Code for Code in Program.co_consts if type(Code) is CodeType and Code.co_name==Key]
            if (Key in Names or len(Codes)!=1 or type(Function) is not FunctionType or Function.__code__.co_filename!=File or
                    Function.__code__.co_name!=Key or Function.__closure__ or Function.__code__.co_flags!=Codes[0].co_flags):
                raise ValueError("Cannot safely reload "+Key+". Restart the preview.")
            Names.add(Key)
            Changes.append((Function,Function.__code__,Codes[0]))
    Applied = []
    try:
        for Function,Old_Code,Code in Changes:
            Function.__code__ = Code
            Applied.append((Function,Old_Code))
    except Exception:
        for Function,Old_Code in Applied:
            Function.__code__ = Old_Code
        raise
    for Name,Text in Updated.items():
        Sources[Name]["code"] = Text
    return len(Changes)

def Watch(App, Folder):
    from Lib.L_Debug import Trace_Project
    Monitor_View = Monitor(App,Folder)
    Debug,Reload = Path(Folder)/"Debug.json",Path(Folder)/"Reload.json"
    File = Path(Folder)/"Live.json"
    Original = Visuals(App._Model)
    Previous = {}
    Stamp = None
    def _Poll():
        nonlocal Stamp, Previous
        try:
            Monitor_View.Poll()
        except Exception as Error:
            print("Monitor skipped",Error,flush=True)
        if App._Closed:
            return
        try:
            if not getattr(Trace_Project,"_Attached",False) and Debug.is_file():
                Sources = _Sources(App,Folder)
                Settings = json.loads(Debug.read_text(encoding="utf8"))
                Trace_Project(Sources,Sources.values(),App._Inspect,dict(Settings,control=str(Debug)))
                print("Debugger attached",flush=True)
            if Reload.is_file():
                Request = Reload.with_suffix(".active")
                Reload.replace(Request)
                try:
                    Count = Reload_Functions(App,Folder,json.loads(Request.read_text(encoding="utf8")))
                    print("Reloaded functions",Count,flush=True)
                finally:
                    Request.unlink(missing_ok=True)
        except Exception as Error:
            print("Preview update skipped",Error,flush=True)
        try:
            Modified = File.stat().st_mtime_ns
            if Modified!=Stamp:
                Stamp = Modified
                Changes = json.loads(File.read_text(encoding="utf-8"))
                for Name in Changes.keys() | Previous.keys():
                    if Name not in App._Targets or Name not in Original:
                        continue
                    Fields,Old = Changes.get(Name,{}),Previous.get(Name,{})
                    Update = {Key:Fields.get(Key,Original[Name][Key]) for Key in Fields.keys() | Old.keys()
                              if Key in Original[Name] and Fields.get(Key)!=Old.get(Key)}
                    if Update:
                        App._Targets[Name].Config(**Update)
                Previous = Changes
        except FileNotFoundError:
            pass
        except Exception as Error:
            print("Live properties skipped",Error,flush=True)
        App._Root.After(200,_Poll)
    _Poll()
