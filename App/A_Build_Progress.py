"""Structured, line-oriented reports from the build worker. No UI imports."""
import json
import time

_Prefix = "GLUONIX_BUILD_PROGRESS "

def Read_Progress(Line):
    if Line.startswith(_Prefix):
        try:
            Data = json.loads(Line[len(_Prefix):])
            if (isinstance(Data,list) and len(Data)==5 and all(isinstance(Value,str) and len(Value)<=1024 for Value in Data[:2])
                    and all(type(Value) is int for Value in Data[2:]) and 0<=Data[4]<=Data[2]<=Data[3]<=10000000):
                return Data
        except (ValueError,RecursionError):
            pass
    return None

class Build_Progress:
    def __init__(self, Files, Enabled=True):
        self._Pending = set(Files)
        self._Total = len(self._Pending)
        self._Cached = 0
        self._Enabled = Enabled
        self._Starts = {}

    def Stage(self, Stage, File=""):
        if self._Enabled:
            if File in self._Pending:
                self._Starts.setdefault(File,time.perf_counter())
            Data = [Stage,File,self._Total-len(self._Pending),self._Total,self._Cached]
            print(_Prefix+json.dumps(Data),flush=True)

    def Done(self, File, Cached=False, Seconds=None):
        if File in self._Pending:
            self._Pending.remove(File)
            if self._Enabled:
                Now = time.perf_counter()
                Duration = Now-self._Starts.pop(File,Now) if Seconds is None else Seconds
                print("GLUONIX_BUILD_TIME "+json.dumps([File,Duration,Cached]),flush=True)
            self._Cached += int(Cached)
            self.Stage("Using cache" if Cached else "Processed",File)

    def Check(self):
        if self._Pending:
            raise ValueError("Unprocessed build file "+min(self._Pending))
