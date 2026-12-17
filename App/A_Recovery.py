"""Ordered, local recovery checkpoints and per-document edits."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
from Lib.L_Project import Project_Sources, Read_Project, Save_Project, Require_Project

def _Write(File, Data):
    Temporary = File.with_suffix(File.suffix+".tmp")
    Temporary.write_text(json.dumps(Data,separators=(",",":")),encoding="utf8")
    Temporary.replace(File)

def _Hash(Text):
    return hashlib.sha256(Text.encode()).hexdigest()

def Clear(File):
    for Target in (File,File.with_suffix(".session"),File.with_suffix(".edits")):
        Target.unlink(missing_ok=True)

def Restore(File, Document):
    State = {}
    try:
        Side = json.loads(File.with_suffix(".session").read_bytes())
        if _Hash(json.dumps(Document,sort_keys=True))!=Side["digest"]:
            return State
        Saved = Side["state"]
        if not isinstance(Saved,dict) or not isinstance(Saved.get("positions"),dict):
            return {}
        State = Saved
        Sources = Project_Sources(Document)
        with File.with_suffix(".edits").open("rb") as Stream:
            for Line in Stream:
                Name,Prior,First,End,Value,Check,Caret = json.loads(Line)
                if not isinstance(Caret,list) or len(Caret)!=2 or not all(type(Item) is int and Item>=0 for Item in Caret):
                    break
                Text = Sources[Name]["code"]
                if not 0<=First<=End<=len(Text):
                    break
                Updated = Text[:First]+Value+Text[End:]
                if _Hash(Text)!=Prior or _Hash(Updated)!=Check:
                    break
                Sources[Name]["code"] = Updated
                State["file"] = Name
                State["positions"][Name] = Caret
        Require_Project(Document)
    except (OSError,KeyError,ValueError,TypeError,IndexError):
        pass
    return State

def _Delta(File, Name, Old, Text, Caret):
    First = 0
    while First+512<=min(len(Old),len(Text)) and Old[First:First+512]==Text[First:First+512]:
        First += 512
    End,Last = len(Old),len(Text)
    while min(End,Last)-First>=512 and Old[End-512:End]==Text[Last-512:Last]:
        End -= 512
        Last -= 512
    Row = [Name,_Hash(Old),First,End,Text[First:Last],_Hash(Text),Caret]
    with File.with_suffix(".edits").open("ab") as Stream:
        Stream.write(json.dumps(Row).encode()+b"\n")
        Stream.flush()
        os.fsync(Stream.fileno())

def _Snapshot(File, Draft, State):
    Save_Project(Draft,File,True)
    Saved = Read_Project(File)
    File.with_suffix(".edits").unlink(missing_ok=True)
    _Write(File.with_suffix(".session"),dict(digest=_Hash(json.dumps(Saved,sort_keys=True)),state=State))

def _Store(File, Saved, Draft, Directory):
    if Read_Project(File)!=Saved:
        raise ValueError("Project changed on disk. Reopen it before saving.")
    Checkpoint = Directory/(datetime.now().strftime("%Y-%m-%d %H-%M-%S.%f")+".gluonix")
    Save_Project(Saved,Checkpoint)
    for Old in sorted(Directory.glob("*.gluonix"))[:-30]:
        Old.unlink()
    if Read_Project(File)!=Saved:
        raise ValueError("Project changed during autosave. Review the disk changes.")
    Save_Project(Draft,File,True)

class Recovery:
    def _Storage_Start(self):
        self._Storage = ThreadPoolExecutor(max_workers=1,thread_name_prefix="Designer storage")
        self._Storage_Jobs = []
        self._Auto_Jobs = {}
        if self._Recovery_Dir.exists() and any(self._Recovery_Dir.glob("*.gluonix")):
            self._Log("Recovery drafts available. Choose Recovery drafts in Studio to inspect them.")

    def _Store_Job(self, Action, *Arguments, Wait=False):
        Job = self._Storage.submit(Action,*Arguments)
        if Wait:
            return Job.result()
        self._Storage_Jobs.append(Job)

    def _Journal_Edit(self):
        Ticket = self._Journal_Ticket = object()
        History,File = self._History,self._Recovery
        def _Flush():
            if self._Journal_Ticket is not Ticket or not self._Code or self._History is not History or self._Workers._Done.is_set():
                return
            Name,Text = self._Active_File,self._Code.Get()
            Prior = getattr(History,"_Journal_Text",{}).get(Name)
            if Prior is None:
                self._Recovery_Checkpoint()
            elif Prior!=Text:
                self._Store_Job(_Delta,File,Name,Prior,Text,self._Code._Editor.GetSelection())
                History._Journal_Text[Name] = Text
        self._Root.After(700,_Flush)

    def _Recovery_Checkpoint(self, Wait=False):
        if not self._Code and self._Document==self._Saved and self._Last_Backup is None:
            return
        Draft = deepcopy(self._Document)
        if self._Code:
            self._Remember_Position()
            Project_Sources(Draft)[self._Active_File]["code"] = self._Code.Get()
        if Draft==self._Saved:
            if self._Last_Backup is not None:
                self._Clear_Recovery(self._Recovery)
            return
        if Draft==self._Last_Backup and not Wait and getattr(self._History,"_Journal_Text",{})=={Key:Item["code"] for Key,Item in Project_Sources(Draft).items()}:
            return
        Layout = self._Layout_Record()
        Layout["items"] = [Item for Item in Layout["items"] if Item["kind"] in ("Design","Code") and Item["path"]==str(self._Path or "")]
        State = dict(file=self._Active_File,positions=dict(self._Positions),scroll=dict(self._File_Scroll),pins=list(self._Pins),
                hidden=sorted(self._Hidden_Files),screen=self._Screen_Index,points=deepcopy(self._Breakpoints),bookmarks=sorted(self._Bookmarks),
                rules=deepcopy(self._Rules),watch=list(self._Watch),layout=Layout)
        Snapshot = dict(Draft,recovery_source=str(self._Path)) if self._Path else Draft
        self._Store_Job(_Snapshot,self._Recovery,Snapshot,State,Wait=Wait)
        self._Last_Backup = Draft
        self._History._Journal_Text = {Key:Item["code"] for Key,Item in Project_Sources(Draft).items()}

    def _Clear_Recovery(self, File):
        self._Store_Job(Clear,File,Wait=True)
        if File==self._Recovery:
            self._History._Journal_Text = {}
            self._Last_Backup = None

    def _Recovered_State(self, State):
        if not State:
            return
        try:
            for Field in ("scroll","rules","points","layout","positions"):
                if not isinstance(State[Field],dict):
                    raise ValueError()
            if not isinstance(State["file"],str) or type(State["screen"]) is not int:
                raise ValueError()
            for Field in ("pins","hidden","watch"):
                if not isinstance(State[Field],list) or not all(isinstance(Name,str) for Name in State[Field]):
                    raise ValueError()
            for Value in State["positions"].values():
                if len(Value)!=2 or not all(type(Item) is int and Item>=0 for Item in Value):
                    raise ValueError()
            for Name,Line in State["bookmarks"]:
                if not isinstance(Name,str) or type(Line) is not int:
                    raise ValueError()
            if any(Item.get("kind") not in ("Design","Code") for Item in State["layout"].get("items",[])):
                raise ValueError()
        except (KeyError,TypeError,ValueError,AttributeError):
            return self._Log("Recovered source. Skipped invalid layout information.")
        Names = Project_Sources(self._Document)
        Name = State["file"]
        self._Active_File = Name if Name in Names else "main.py"
        self._Positions = {Key:tuple(Pair) for Key,Pair in State["positions"].items()}
        self._File_Scroll = State["scroll"]
        self._Pins,self._Watch,self._Rules = State["pins"],State["watch"],State["rules"]
        self._Hidden_Files = set(State["hidden"])-{self._Active_File}
        self._Breakpoints,self._Bookmarks = State["points"],set(map(tuple,State["bookmarks"]))
        self._Screen_Index = min(State["screen"],len(self._Document["screens"])-1)
        self._Selected = []
        self._Restore_Layout(State["layout"])

    def _Automatic_Save(self):
        History,File = self._History,self._Path
        if File in self._Auto_Jobs or not self._Apply():
            return
        if self._Document.get("options",{}).get("template_editor"):
            return self._Save(Automatic=True)
        Name = self._Active_File
        Document = deepcopy(self._Document)
        Saved = self._Saved
        Format = self._Preferences.get("format_save") and self._Code
        Trim_Spaces = self._Preferences.get("trim_save") and self._Code
        Directory = self._History_Directory()
        Task = self._Activities.Start("Automatic save","Writing",Project=Document["title"])
        def _Write_Project():
            from App.A_Development import Format_Code
            from App.A_Transforms import Trim
            Draft = deepcopy(Document)
            Source = Project_Sources(Draft)[Name]
            Warning = ""
            if Format:
                try:
                    Source["code"] = Format_Code(Source["code"])
                except Exception as Problem:
                    Warning = "Format skipped   "+str(Problem)
            if Trim_Spaces:
                Source["code"] = Trim(Source["code"])
            _Store(File,Saved,Draft,Directory)
            return Draft,Warning
        Job = self._Auto_Jobs[File] = self._Storage.submit(_Write_Project)
        def _Finish():
            if not Job.done():
                return self._Root.After(40,_Finish)
            self._Auto_Jobs.pop(File,None)
            try:
                Draft,Warning = Job.result()
                if Warning:
                    self._Log(Warning)
                for Number in range(len(self._Projects)):
                    Tab = self._Project(Number)
                    if Tab._History is History and Tab._Path==File:
                        Tab._Saved = Draft
                        if Tab is self:
                            self._Sync_Code()
                            if self._Document==Document:
                                if Draft!=Document:
                                    self._Apply_Buffers({Name:Project_Sources(Draft)[Name]["code"]})
                                self._Clear_Recovery(self._Recovery)
                            self._Sync_Title()
                            self._Top.Redraw()
                            if self._File_Tabs:
                                self._File_Tabs.Redraw()
                Task.Finish()
            except Exception as Error:
                Task.Finish(Error)
                self._Log(str(Error))
        self._Root.After(40,_Finish)

    def _Check_Storage(self):
        Pending = []
        for Job in self._Storage_Jobs:
            if not Job.done():
                Pending.append(Job)
            elif Job.exception():
                self._Log("Recovery save failed. "+str(Job.exception()))
                self._Last_Backup = None
        self._Storage_Jobs = Pending
