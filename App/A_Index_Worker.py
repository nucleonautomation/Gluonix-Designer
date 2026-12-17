"""Process-isolated parsing and bounded, disposable JSON symbol summaries."""
import hashlib
import json
import sqlite3
from pathlib import Path
import subprocess
import sys
import tempfile

def _Digest(Name, Text):
    return hashlib.sha256(json.dumps([2,sys.version,Name,Text]).encode()).hexdigest()

class _Cache:
    def __init__(self, Folder):
        self._Database = None
        self._Queue = []
        self._Bytes = 0
        try:
            Database = self._Database = sqlite3.connect(Folder/"Symbols.sqlite",timeout=1.25)
            Database.execute("PRAGMA trusted_schema=OFF")
            Database.execute("CREATE TABLE IF NOT EXISTS Symbols (Digest TEXT PRIMARY KEY, Payload TEXT, Checksum TEXT)")
        except sqlite3.Error:
            self.Close()

    def Read(self, Digest):
        if self._Database:
            try:
                Row = self._Database.execute("SELECT Payload,Checksum FROM Symbols WHERE Digest=?",(Digest,)).fetchone()
                if Row and isinstance(Row[0],str) and Row[0].isascii() and hashlib.sha256(Row[0].encode()).hexdigest()==Row[1]:
                    return Row[0]
            except sqlite3.Error:
                self.Close()
        return None

    def Store(self, Digest, Payload):
        if self._Database and len(Payload)<8000000:
            try:
                Checksum = hashlib.sha256(Payload.encode()).hexdigest()
                self._Queue.append((Digest,Payload,Checksum))
                self._Bytes += len(Payload)
                if len(self._Queue)>=64 or self._Bytes>=2000000:
                    self._Trim()
            except sqlite3.Error:
                self.Close()

    def _Trim(self):
        Database = self._Database
        # Never hold a cross-process writer lock while parsing or waiting on a pipe.
        Database.executemany("INSERT OR REPLACE INTO Symbols VALUES(?,?,?)",self._Queue)
        self._Queue.clear()
        self._Bytes = 0
        # Reuse freed pages on the next batch. Keep editing even if a second Designer has the writer lock.
        Size = Database.execute("SELECT sum(length(Payload)) FROM Symbols").fetchone()[0] or 0
        if Size>64000000:
            for Row,Length in Database.execute("SELECT rowid,length(Payload) FROM Symbols ORDER BY rowid").fetchall():
                Database.execute("DELETE FROM Symbols WHERE rowid=?",(Row,))
                Size -= Length
                if Size<=56000000:
                    break
        Database.commit()

    def Close(self):
        if self._Database:
            try:
                if self._Queue:
                    self._Trim()
            except sqlite3.Error:
                pass
            finally:
                self._Database.close()
                self._Database = None

def _Batch(Folder, Pending):
    from A_Symbols import File_Index
    Cache = _Cache(Folder)
    try:
        for Name,Text in Pending.items():
            Digest = _Digest(Name,Text)
            Payload = Cache.Read(Digest)
            Hit = Payload is not None
            if not Hit:
                Payload = json.dumps(File_Index(Name,Text).Summary(),separators=(",",":"))
                Cache.Store(Digest,Payload)
            # Only the receiving thread needs to materialize the cached summary.
            print("["+json.dumps(Name)+","+json.dumps(Hit)+","+Payload+"]",flush=True)
    finally:
        Cache.Close()

def Parallel(Pool, Folder, Ordered, Count, Total, Report):
    from concurrent.futures import wait, FIRST_COMPLETED
    from threading import Lock
    from App.A_Pool import Capacity
    # Bound serialization and result decoding so typing can interrupt between batches.
    Batches = []
    Batch,Size = {},0
    for Name,Text in Ordered.items():
        Batch[Name] = Text
        Size += len(Text)
        if Size>=512000 or len(Batch)>=64:
            Batches.append(Batch)
            Batch,Size = {},0
    if Batch:
        Batches.append(Batch)
    Slots = min(4,Capacity(Pool._Settings))
    Done,Cached = Count,Count
    Guard = Lock()
    def _Progress():
        Prior = 0
        def _Report(Stage,File,Number,Length,Hits):
            nonlocal Prior,Done,Cached
            with Guard:
                Done += 1
                Cached += Hits-Prior
                Prior = Hits
                Report(Stage,File,Done,Total,Cached)
        return _Report
    Tasks,Rows = set(),{}
    Position = 0
    while Position<len(Batches) or Tasks:
        while len(Tasks)<Slots and Position<len(Batches):
            Batch = Batches[Position]
            Tasks.add(Pool.Submit("Index",(str(Folder),Batch,0,len(Batch)),1 if Position==0 else 2,_Progress()))
            Position += 1
        Completed,Tasks = wait(Tasks,return_when=FIRST_COMPLETED,timeout=.25)
        if Pool._Done.is_set():
            return {}
        for Job in Completed:
            Rows.update(Job.result())
    return Rows

def Prepare(Pending, Priority, Report, Total, Pool=None):
    from App.A_Symbols import File_Index
    from Lib.L_Preview import Temporary_Root
    Folder = Temporary_Root/"SymbolCache"
    Results = {}
    Count = Cached = Total-len(Pending)
    Ordered = dict(sorted(Pending.items(),key=lambda Pair:Pair[0]!=Priority))
    try:
        Folder.mkdir(exist_ok=True,parents=True)
        if Pool:
            try:
                Rows = Parallel(Pool,Folder,Ordered,Count,Total,Report)
                return {Name:(File_Index(Name,Pending[Name],Summary),Hit) for Name,(Summary,Hit) in Rows.items()}
            except (RuntimeError,ValueError,OSError):
                pass
        # A temporary input stream lets the worker return each result without a pipe deadlock.
        with tempfile.TemporaryFile(dir=Folder) as Input:
            Input.write(json.dumps(Ordered).encode())
            Input.seek(0)
            with subprocess.Popen([sys.executable,"-I","-B",str(Path(__file__).resolve()),str(Folder)],
                    stdin=Input,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as Worker:
                for Line in Worker.stdout:
                    Name,Hit,Summary = json.loads(Line)
                    Results[Name] = File_Index(Name,Pending[Name],Summary),Hit
                    Cached += Hit
                    Count += 1
                    Report("Reading Python",Name,Count,Total,Cached)
    except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError,RecursionError):
        pass
    # Missing or damaged summaries are harmless. The caller parses remaining sources.
    return Results

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    _Batch(Path(sys.argv[1]),json.load(sys.stdin))
