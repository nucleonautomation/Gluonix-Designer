"""Persistent Python language server with versioned virtual documents."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from queue import Queue, Empty
import shutil
import site
import subprocess
import tempfile
import sys
from threading import Lock, Thread
from time import monotonic
from urllib.parse import unquote
from Lib.L_Preview import Temporary_Root

def Position(Text, Offset):
    Start = Text.rfind("\n",0,Offset)+1
    return dict(line=Text.count("\n",0,Offset),character=len(Text[Start:Offset].encode("utf-16-le"))//2)

def Offset(Text, Point):
    Lines = Text.split("\n")
    Line = Point["line"]
    if not 0<=Line<len(Lines):
        raise ValueError("Position outside the Python snapshot.")
    Prefix = Lines[Line].encode("utf-16-le")[:Point["character"]*2].decode("utf-16-le")
    return sum(len(Value)+1 for Value in Lines[:Line])+len(Prefix)

def Delta(Old, New):
    First = 0
    Limit = min(len(Old),len(New))
    while First+1024<=Limit and Old[First:First+1024]==New[First:First+1024]:
        First += 1024
    while First<Limit and Old[First]==New[First]:
        First += 1
    End,Last = len(Old),len(New)
    while min(End,Last)-First>=1024 and Old[End-1024:End]==New[Last-1024:Last]:
        End -= 1024
        Last -= 1024
    while min(End,Last)>First and Old[End-1]==New[Last-1]:
        End -= 1
        Last -= 1
    return dict(range=dict(start=Position(Old,First),end=Position(Old,End)),text=New[First:Last])

class Unit:
    def __init__(self, Sources, Templates, File, Focus=False):
        self._Parts = {}
        Values = []
        Start = 0
        for Name,Text in Sources.items():
            if Name==File or not Focus and File not in Templates and Name not in Templates:
                self._Parts[Name] = Start,Start+len(Text)
                Values.append(Text)
                Start += len(Text)+1
        self._Text = "\n".join(Values)

    def Locate(self, Point):
        At = Offset(self._Text,Point)
        for Name,(First,Last) in self._Parts.items():
            if First<=At<=Last:
                return Name,At-First
        raise ValueError("Position outside the project.")

    def Apply(self, Sources, Edits):
        Spans,Changes = [],{}
        for Edit in Edits:
            File,First = self.Locate(Edit["range"]["start"])
            Target,Last = self.Locate(Edit["range"]["end"])
            if Target!=File or First>Last:
                raise ValueError("Edit crosses Python tabs.")
            Spans.append((File,First,Last,Edit["newText"]))
        Previous = {}
        for Name,First,Last,New in sorted(Spans,reverse=True):
            if Last>Previous.get(Name,len(Sources[Name])):
                raise ValueError("Overlapping source changes.")
            Text = Changes.get(Name,Sources[Name])
            Changes[Name] = Text[:First]+New+Text[Last:]
            Previous[Name] = First
        return Changes

def Server_Command(Allow_Path=True):
    # Web clients cannot select a program, interpreter or launch directory for static analysis.
    Locations = list(site.getsitepackages())
    if site.ENABLE_USER_SITE:
        Locations.append(site.getusersitepackages())
    Locations.append(Temporary_Root/"LanguageServer")
    for Folder in Locations:
        Library = Path(Folder)
        Script = Library/"basedpyright"/"langserver.index.js"
        Node = Library/"nodejs_wheel"/("node.exe" if os.name=="nt" else "bin/node")
        if Script.is_file() and Node.is_file() and os.access(Node,os.X_OK):
            return [str(Node),str(Script),"--stdio"]
    if Allow_Path:
        Scripts = Path(sys.executable).parent
        # Avoid relative search entries and the project working directory.
        Paths = [str(Scripts),str(Scripts/"Scripts")]
        Paths.extend(Item for Item in os.get_exec_path() if Path(Item).is_absolute())
        for Name in ("basedpyright-langserver","pyright-langserver"):
            for Folder in dict.fromkeys(Paths):
                if Path(Folder).resolve()==Path.cwd().resolve():
                    continue
                Tool = shutil.which(str(Path(Folder)/Name))
                if Tool:
                    return [Tool,"--stdio"]
    raise FileNotFoundError("Python language server unavailable. Install basedpyright in Designer Python. Built-in suggestions remain available.")

class Language:
    def __init__(self, Allow_Path=True):
        self._Allow_Path = Allow_Path
        self._Executor = ThreadPoolExecutor(max_workers=1,thread_name_prefix="Python language")
        self._Process = self._Folder = None
        self._Id = self._Version = 0
        self._Lock = Lock()
        self._Closed = False
        self._Pending = {}
        self._Diagnostics = self._Snapshot = self._Source = None

    def Request(self, Method, Sources, Templates, File, Cursor, Extra=None):
        Old = self._Pending.get(Method)
        if Old and not Old.running():
            Old.cancel()
        Job = self._Executor.submit(self._Query,Method,Sources,Templates,File,Cursor,Extra)
        self._Pending[Method] = Job
        return Job

    def _Read(self, Process, Messages):
        try:
            with Process.stdout as Stream:
                while True:
                    Size = 0
                    while True:
                        Header = Stream.readline()
                        if not Header:
                            return
                        if not Header.strip():
                            break
                        if Header.lower().startswith(b"content-length:"):
                            Size = int(Header.split(b":",1)[1])
                    if not 0<Size<32000000:
                        return
                    Message = json.loads(Stream.read(Size))
                    if Message.get("method")=="textDocument/publishDiagnostics":
                        Params = Message.get("params",{})
                        Snapshot = self._Snapshot
                        if Process is self._Process and Snapshot and unquote(Params.get("uri","")).casefold()==unquote(self._Uri).casefold() and Params.get("version")==Snapshot[0]:
                            self._Diagnostics = Snapshot,Params.get("diagnostics",[])[:1000]
                    else:
                        Messages.put(Message)
        except (OSError,ValueError):
            pass
        finally:
            Messages.put(None)

    def _Send(self, **Message):
        Data = json.dumps(dict(jsonrpc="2.0",**Message)).encode()
        self._Process.stdin.write(f"Content-Length: {len(Data)}\r\n\r\n".encode()+Data)
        self._Process.stdin.flush()

    def _Round(self, Method, Params):
        self._Id += 1
        self._Send(id=self._Id,method=Method,params=Params)
        End = monotonic()+20
        while True:
            try:
                Message = self._Messages.get(timeout=max(.001,End-monotonic()))
            except Empty:
                raise TimeoutError("Python language server did not respond.") from None
            if Message is None:
                raise RuntimeError("Python language server exited.")
            if "method" in Message:
                if "id" in Message:
                    Items = Message.get("params",{}).get("items",[])
                    Reply = [{} for Item in Items] if Message["method"]=="workspace/configuration" else None
                    self._Send(id=Message["id"],result=Reply)
            elif Message.get("id")==self._Id:
                if "error" in Message:
                    raise ValueError(Message["error"]["message"])
                return Message.get("result")

    def _Start(self):
        Command = Server_Command(self._Allow_Path)
        with self._Lock:
            if self._Closed:
                raise RuntimeError("Language server closed.")
            if not self._Folder:
                Temporary_Root.mkdir(parents=True,exist_ok=True)
                self._Folder = tempfile.TemporaryDirectory(dir=Temporary_Root,prefix="Language-")
            Root = Path(self._Folder.name)
            self._Process = subprocess.Popen(Command,cwd=Root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        self._Messages = Queue()
        Thread(target=self._Read,args=(self._Process,self._Messages),daemon=True).start()
        self._Uri = (Root/"Project.py").as_uri()
        self._Snapshot = self._Diagnostics = None
        self._Source = None
        self._Round("initialize",dict(processId=os.getpid(),rootUri=Root.as_uri(),workspaceFolders=[dict(uri=Root.as_uri(),name="Gluonix")],capabilities={"textDocument":{
            "publishDiagnostics":{"versionSupport":True},"hover":{"contentFormat":["plaintext"]},"completion":{"completionItem":{"snippetSupport":False}}}}))
        self._Send(method="initialized",params={})
        self._Send(method="workspace/didChangeConfiguration",params={"settings":{"python":{"analysis":{
            "diagnosticMode":"openFilesOnly","autoImportCompletions":True,"typeCheckingMode":"basic"}}}})

    def _Query(self, Method, Sources, Templates, File, Cursor, Extra):
        try:
            if not self._Process or self._Process.poll() is not None:
                self._Start()
            # Keep automatic diagnostics bounded while retaining the full project for explicit refactors.
            Focus = Method in ("refresh","completion") and sum(map(len,Sources.values()))>=2000000
            Unit_View = Unit(Sources,Templates,File,Focus)
            Text = Unit_View._Text
            Document = dict(uri=self._Uri)
            if Text!=self._Source or self._Snapshot and self._Snapshot[1]._Parts!=Unit_View._Parts:
                self._Version += 1
                self._Snapshot = self._Version,Unit_View,Sources,Templates
                self._Diagnostics = None
                if self._Source is None:
                    self._Send(method="textDocument/didOpen",params={"textDocument":dict(Document,languageId="python",version=self._Version,text=Text)})
                else:
                    self._Send(method="textDocument/didChange",params={"textDocument":dict(Document,version=self._Version),
                        "contentChanges":[Delta(self._Source,Text)]})
                self._Source = Text
            if Method=="refresh":
                return None
            Params = dict(textDocument=Document,position=Position(Text,Unit_View._Parts[File][0]+Cursor))
            Params.update(Extra or {})
            Answer = self._Round("textDocument/"+Method,Params)
            return Answer,Unit_View,self._Uri
        except (OSError,RuntimeError,TimeoutError):
            self._Stop()
            raise

    def _Stop(self):
        with self._Lock:
            Process = self._Process
            if not Process:
                return
            try:
                if Process.poll() is None:
                    Process.stdin.close()
                    Process.wait(timeout=1)
            except (OSError,subprocess.TimeoutExpired):
                Process.kill()
                Process.wait()
            if Process.stdin and not Process.stdin.closed:
                Process.stdin.close()

    def Close(self):
        self._Closed = True
        self._Executor.shutdown(wait=False,cancel_futures=True)
        self._Stop()
        if self._Folder:
            self._Folder.cleanup()
