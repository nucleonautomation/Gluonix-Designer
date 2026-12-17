"""Bounded Designer-only worker channels. No project imports, toolkit objects or pickle."""
from collections import deque
from concurrent.futures import Future, CancelledError
from itertools import count
import json
import os
from pathlib import Path
from queue import PriorityQueue, Empty, Full
import subprocess
import sys
from threading import Event, Lock, Thread
from time import monotonic

def Capacity(Preferences):
    Cores = os.cpu_count() or 1
    Limit = max(1,Cores-1)
    Mode = Preferences.get("performance","Balanced")
    Default = max(1,min(16,2*Cores//3))
    return max(1,min(Limit,{"Battery saver":1,"Balanced":Default,"Performance":Limit,
        "Maximum build":max(1,Cores-1),"Custom":int(Preferences.get("worker_count",Default))}.get(Mode,Default)))

class Workers:
    def __init__(self, Preferences):
        self._Settings = Preferences
        self._Jobs = PriorityQueue(32)
        self._Channels = {}
        self._Lock = Lock()
        self._Done = Event()
        self._Serial = count()
        self._Records = deque(maxlen=200)
        self._Lag = deque(maxlen=600)
        self._Memory = {}
        self._Peak = 0
        self._Last_Input = 0
        self._Paused = False
        self._Build = False
        self._Processes = {}
        self._Counters = {}
        self._Started = monotonic()

    def Submit(self, Kind, Payload, Priority=2, Report=None, Cancel=None):
        Future_Job = Future()
        with self._Lock:
            if self._Done.is_set():
                Future_Job.cancel()
                return Future_Job
            try:
                self._Jobs.put_nowait((Priority,next(self._Serial),monotonic(),Kind,Payload,Report,Cancel,Future_Job))
            except Full:
                Future_Job.set_exception(RuntimeError("Worker queue full. Retry after the current tasks finish."))
                return Future_Job
            Limit = min(4,Capacity(self._Settings))
            if len(self._Channels)<Limit and self._Jobs.qsize()>sum(not Entry[1] for Entry in self._Channels.values()):
                Key = next(self._Serial)
                self._Channels[Key] = [None,""]
                Thread(target=self._Serve,args=(Key,),daemon=True,name="Designer worker").start()
        self.Monitor()
        return Future_Job

    def Monitor(self):
        if self._Processes:
            return
        with self._Lock:
            if not self._Processes and not self._Done.is_set():
                self._Processes["monitor"] = True
                Thread(target=self._Monitor,daemon=True,name="Designer monitor").start()

    def _Monitor(self):
        try:
            import psutil
        except ImportError:
            psutil = None
        self._Can_Sample = psutil is not None
        Stats = {}
        while not self._Done.wait(.15):
            Active = [Entry[:] for Entry in self._Channels.copy().values() if Entry[0]]
            Now = monotonic()
            for Process,Kind in Active:
                Detail = self._Counters.get(Process.pid)
                if Detail and (Now-Detail[0]>120 or Detail[1] and Detail[1].is_set()):
                    self._Kill(Process)
            if psutil and Now-getattr(self,"_Sample",0)>1:
                self._Sample = Now
                Memory = {}
                for Pid in [os.getpid(),*[Process.pid for Process,Kind in Active]]:
                    try:
                        if Pid not in Stats:
                            Stats[Pid] = psutil.Process(Pid)
                        Record = Stats[Pid]
                        Memory[Pid] = round(Record.memory_info().rss/1048576,1),Record.cpu_percent()
                    except psutil.Error:
                        pass
                self._Memory = Memory
                self._Peak = max(self._Peak,sum(Value[0] for Value in Memory.values()))
                Stats = {Pid:Stats[Pid] for Pid in Memory}

    def _Kill(self, Process):
        try:
            if Process and Process.poll() is None:
                Process.kill()
        except OSError:
            pass

    def _Retire(self, Process):
        if Process:
            self._Kill(Process)
            for Stream in (Process.stdin,Process.stdout):
                try:
                    Stream.close()
                except OSError:
                    pass
            Process.wait()

    def _Serve(self, Key):
        Channel = self._Channels[Key]
        Process = None
        Idle = monotonic()
        try:
            while not self._Done.is_set():
                Limit = min(4,Capacity(self._Settings))
                if self._Build or self._Paused or monotonic()-self._Last_Input<.18:
                    Limit = 1
                if Key not in sorted(self._Channels.copy())[:Limit]:
                    if Process and monotonic()-Idle>10:
                        self._Retire(Process)
                        Process = Channel[0] = None
                    self._Done.wait(.1)
                    continue
                try:
                    Request = self._Jobs.get(timeout=.25)
                except Empty:
                    if Process and monotonic()-Idle>60:
                        self._Retire(Process)
                        Process = Channel[0] = None
                    continue
                Priority,Serial,Queued,Kind,Payload,Report,Cancel,Job = Request
                if self._Paused and Priority>=3:
                    try:
                        self._Jobs.put_nowait(Request)
                    except Full:
                        Job.cancel()
                    self._Done.wait(.2)
                    continue
                if not Job.set_running_or_notify_cancel():
                    continue
                Start = monotonic()
                Channel[1] = Kind
                try:
                    if self._Done.is_set() or Cancel and Cancel.is_set():
                        Job.set_exception(CancelledError())
                        continue
                    if not Process or Process.poll() is not None:
                        Process = Channel[0] = subprocess.Popen([sys.executable,"-I","-B","-u",str(Path(__file__).resolve())],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)|getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0))
                    self._Counters[Process.pid] = Start,Cancel
                    Data = json.dumps([Kind,Payload],separators=(",",":")).encode()+b"\n"
                    Process.stdin.write(Data)
                    Process.stdin.flush()
                    while True:
                        Line = Process.stdout.readline()
                        if not Line:
                            raise RuntimeError("Worker stopped. The next operation will restart it.")
                        if Cancel and Cancel.is_set():
                            raise CancelledError()
                        Status,Value = json.loads(Line)
                        if Status=="progress":
                            if Report:
                                Report(*Value)
                        elif Status=="done":
                            Job.set_result(Value)
                            break
                        else:
                            raise ValueError(Value)
                except Exception as Error:
                    self._Retire(Process)
                    Job.set_exception(CancelledError() if Cancel and Cancel.is_set() else Error)
                finally:
                    Idle = monotonic()
                    self._Records.append((Kind,round(1000*(Start-Queued),1),round(1000*(Idle-Start),1)))
                    Channel[1] = ""
                    if Process:
                        self._Counters.pop(Process.pid,None)
                        if self._Memory.get(Process.pid,(0,))[0]>self._Settings.get("worker_memory",384):
                            self._Retire(Process)
                    Data,Line,Value = None,None,None
                    del Request,Payload,Job,Report,Cancel
        finally:
            self._Retire(Process)
            self._Channels.pop(Key,None)

    def Close(self):
        self._Done.set()
        for Process,Kind in list(self._Channels.values()):
            self._Kill(Process)
        while True:
            try:
                self._Jobs.get_nowait()[-1].cancel()
            except Empty:
                return

def _Send(Kind, Value):
    print(json.dumps([Kind,Value],separators=(",",":")),flush=True)

def _Work(Kind, Data):
    def _Report(*Values):
        _Send("progress",Values)
    if Kind in ("Design references","Screen navigation","Responsive layouts"):
        from App.A_Design_Audit import Design_Index, Layout_Issues
        return Layout_Issues(Data) if Kind=="Responsive layouts" else Design_Index(Data)
    if Kind=="Compare file history":
        from difflib import unified_diff
        from Lib.L_Project import Project_Sources, Read_Project
        File,Name,Current = Data
        Earlier = Project_Sources(Read_Project(Path(File)))[Name]["code"]
        Lines = unified_diff(Current.splitlines(keepends=True),Earlier.splitlines(keepends=True),n=2)
        return Earlier,list(Lines)
    if Kind=="Search open projects":
        from App.A_Workspace_Tools import Search_Open
        return Search_Open(*Data)
    if Kind=="Index":
        from App.A_Index_Worker import _Cache,_Digest
        from App.A_Symbols import File_Index
        Folder,Files,Count,Total = Data
        Cache = _Cache(Path(Folder))
        Rows = {}
        Hits = Count
        try:
            for Name,Text in Files.items():
                Digest = _Digest(Name,Text)
                Stored = Cache.Read(Digest)
                if Stored:
                    Summary = json.loads(Stored)
                    Hits += 1
                else:
                    Summary = File_Index(Name,Text).Summary()
                    Cache.Store(Digest,json.dumps(Summary,separators=(",",":")))
                Rows[Name] = Summary,bool(Stored)
                _Report("Reading Python",Name,Count+len(Rows),Total,Hits)
            return Rows
        finally:
            Cache.Close()
    if Kind=="Search":
        from App.A_Matches import Search,Options
        Sources,Settings,Bounds = Data
        return Search(Sources,Options(*Settings),Bounds,Report=_Report)
    if Kind=="Replace":
        from App.A_Matches import Hit,Replace_Text
        Sources,Rows = Data
        return Replace_Text(Sources,[Hit(*Row) for Row in Rows])
    if Kind=="Imports":
        from Lib.L_Imports import Import_Marks
        Text,Folder,Interpreter,Ignored,Local = Data
        return Import_Marks(Text,Path(Folder),Interpreter,Ignored=Ignored,Local=Local)
    if Kind=="Editor":
        from UI.X_Code_Tools import Analyze
        Pairs,Guides,Changes,Error = Analyze(*Data)
        return Pairs,Guides,Changes,Changes._Added,Error
    if Kind=="Tests":
        from App.A_Test_Tree import Discover
        return Discover(Path(Data))
    if Kind=="Diagnostics":
        from App.A_Symbols import Project_Index
        from App.A_Issues import Inspect
        Sources,Templates = Data
        Index = Project_Index().Update(Sources,Templates)
        Rows = []
        for Count,(Name,Source) in enumerate(Index._Files.items(),1):
            Rows.extend((Message,Name,Line) for Line,Message in Source._Errors)
            Rows.extend((Item[1],Name,Item[0]) for Item in Inspect(Index,Name))
            _Report("Checking files",Name,Count,len(Sources))
        return Rows
    raise ValueError("Unknown worker operation "+Kind)

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    for Line in sys.stdin.buffer:
        try:
            _Send("done",_Work(*json.loads(Line)))
        except Exception as Problem:
            _Send("error",str(Problem))
        finally:
            del Line
