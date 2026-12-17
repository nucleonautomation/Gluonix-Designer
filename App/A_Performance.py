"""Workspace progress, profiles and event-loop delay measurements."""
import os
from threading import Event
from App.A_Pool import Capacity

def _Percentile(Values, Fraction):
    if not Values:
        return 0
    return sorted(Values)[round((len(Values)-1)*Fraction)]

class Performance:
    def _Dispatch_Work(self, Kind, Payload, Finish, Priority=2):
        Cancel = Event()
        Task = self._Activities.Start(Kind,"Queued",True,Cancel.set)
        Job = self._Workers.Submit(Kind,Payload,Priority,Task.Report,Cancel)
        def _Poll():
            if not Job.done():
                self._Root.After(24,_Poll)
                return
            if Cancel.is_set() or Job.cancelled():
                Task.Finish(Cancelled=True)
                return
            try:
                Value = Job.result()
                Finish(Value)
                Task.Finish()
            except Exception as Error:
                Task.Finish(Error)
                self._Log(Kind+"   "+str(Error))
        self._Root.After(16,_Poll)
        return Task

    def _Performance_Rows(self):
        Pool = self._Workers
        Pool.Monitor()
        Delays = list(Pool._Lag)
        Values = list(Pool._Records)
        Mode = self._Preferences.get("performance","Balanced")
        Limit = Capacity(self._Preferences)
        Rows = [("Performance settings   ·   "+Mode,f"{min(Limit,4)} workers   ·   {Limit} build slots",self._Performance_Settings),
                ("UI timer delay   ·   last "+str(len(Delays))+" samples",f"p95 {_Percentile(Delays,.95)} ms    p99 {_Percentile(Delays,.99)} ms",None),
                ("Jobs in queue   "+str(Pool._Jobs.qsize()),"Resume low priority work" if Pool._Paused else "Pause low priority work",self._Pause_Work)]
        Editor = getattr(getattr(self,"_Code",None),"_Editor",None)
        Frames = list(getattr(Editor,"_Edit_Delays",()))
        if Frames:
            Kind = "Key to idle" if self._Backend=="TK" else "Input to frame callback"
            Rows.append((Kind+"   ·   last "+str(len(Frames))+" edits",f"p95 {_Percentile(Frames,.95)} ms    p99 {_Percentile(Frames,.99)} ms",None))
        if Pool._Memory:
            Rows.append(("Designer and pool   ·   peak sampled memory",str(round(Pool._Peak,1))+" MiB",None))
        Pending = "Sampling" if getattr(Pool,"_Can_Sample",True) else "Optional psutil unavailable"
        for Pid,Name in [(os.getpid(),"Designer")]+[(Process.pid,Kind or "Idle") for Process,Kind in list(Pool._Channels.values()) if Process and Process.poll() is None]:
            Stats = Pool._Memory.get(Pid)
            Rows.append((Name+"    ·    PID "+str(Pid),f"{Stats[0]} MiB   ·   CPU {Stats[1]}%" if Stats else Pending,None))
        for Kind,Queue,Elapsed in reversed(Values[-40:]):
            Rows.append((Kind,f"Queued {Queue} ms    Total {Elapsed} ms",None))
        return Rows

    def _Pause_Work(self):
        self._Workers._Paused = not self._Workers._Paused
        self._Output.Redraw()

    def _Performance_Settings(self, Section=None):
        from App.A_Forms import Settings, Require_Number
        Limit = max(1,(os.cpu_count() or 1)-1)
        Modes = ("Battery saver","Balanced","Performance","Maximum build","Custom")
        def _Save(Draft):
            Draft["worker_count"] = Require_Number(Draft["worker_count"],"Custom CPU jobs",1,Limit)
            Draft["worker_memory"] = Require_Number(Draft["worker_memory"],"Worker memory",64,8192)
            self._Preferences.update(Draft)
            self._Remember_Workspace()
            self._Open_Panel("Performance")
        Settings(self,"Performance settings",f"Choose Custom to use your CPU limit (1–{Limit}). Workers recycle after a task above the memory threshold.",
            [("performance","Profile",self._Preferences.get("performance","Balanced"),Modes),
             ("worker_count","Custom CPU jobs",min(self._Preferences.get("worker_count",Capacity(self._Preferences)),Limit),"Concurrent jobs"),
             ("worker_memory","Memory per job (MiB)",self._Preferences.get("worker_memory",384),"64–8192")],_Save,Section=Section)

    def _Check_All(self):
        self._Open_Code()
        History = self._History
        Sources,Templates = self._Snapshot()
        def _Finish(Rows):
            if History is not self._History or (Sources,Templates)!=self._Snapshot():
                return self._Log("Sources changed during analysis. Run the checks again.")
            History._All_Checks = Sources,Rows
            self._Open_Panel("Problems")
        self._Dispatch_Work("Diagnostics",(Sources,list(Templates)),_Finish,3)
