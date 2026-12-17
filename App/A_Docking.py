"""Dock positions and private, per-workspace preferences."""

import json
import os
import uuid
from pathlib import Path

import UI
from App.A_Geometry import Place_Box
from App.A_Panel import Panel, Create_Frame, Stroke, Ink, Pale, Violet, White
from Lib.L_Source import Is_Source
from Lib.L_Project import Read_Project
from UI.X_Platform import Toolkit

class Docking_Mixin:
    def _Prepare_Workspace(self):
        self._Settings = self._Theme._Preference.with_name("Workspace.json")
        try:
            self._Preferences = json.loads(self._Settings.read_text(encoding="utf-8"))
            if not isinstance(self._Preferences, dict):
                self._Preferences = {}
        except (OSError, ValueError):
            self._Preferences = {}
        self._Docks = self._Preferences.get("layout", {})
        self._Split_Code = self._Preferences.get("split", False)
        self._Code_Host = None
        self._Device = None
        self._Hidden, self._Locked = set(), set()
        self._Breakpoints = {}
        self._Warnings = []
        self._Console_Tab = "Output"
        self._Prepare_Console()
        self._Debug_Lines = []
        self._Watch = []
        self._Live = False
        self._Pending_Marks = None
        self._Last_External = None
        self._Trusted = set()
        if self._Backend=="WB":
            self._Root.Body().extra["designer_debug_keys"] = True
            self._Root.Body().dirty()
        self._Root.Widget().Bind(Toolkit.EVT_CHAR_HOOK, self._Global_Key)

    def _Global_Key(self, Event):
        Key = Event.GetKeyCode()
        Source = getattr(self,"_Ghost_Source",None)
        if Key==Toolkit.WXK_ESCAPE and getattr(getattr(self,"_Dialog",None),"_Cancel_Git",None):
            self._Dialog._Cancel_Git()
        elif Key==Toolkit.WXK_ESCAPE and getattr(Source,"_Cancel_Preview",None):
            Source._Cancel_Preview(Event)
        elif Event.ControlDown() and (Key in (96,192) or getattr(Event,"char","") in ('`',"~")):
            Action = self._Start_Terminal if Event.ShiftDown() else self._Terminal
            if self._Console_Tab=="Terminal" and self._Output_Height and not Event.ShiftDown():
                Action = lambda:self._Panel_Size("Toggle")
            self._Root.After(1,lambda:self._Guard(Action))
        elif Event.ControlDown() and Key==71 and not self._Dialog and (Event.ShiftDown() or Event.AltDown()):
            Name = "Graph" if Event.AltDown() else "Changes"
            self._Root.After(1,lambda:self._Guard(lambda:self._Git_Tab(Name)))
        elif self._Console_Tab=="Git" and not self._Dialog and self._Output_Height and self._Git_State and self._Git_Path==self._Path and not self._Coding and Event.ControlDown() and not Event.ShiftDown() and Key==70:
            self._Root.After(1,self._Git_Find)
        elif Event.ControlDown() and Key==74:
            self._Root.After(1,lambda:self._Panel_Size("Toggle"))
        elif Event.ControlDown() and Event.ShiftDown() and Key in (53,37):
            self._Root.After(1,lambda:self._Guard(lambda:self._Start_Terminal(Split=True)))
        elif Event.ControlDown() and Key == 80:
            self._Root.After(1, self._Studio if Event.ShiftDown() else self._Explorer)
        elif Event.ControlDown() and Event.ShiftDown() and Key == 72:
            self._Root.After(1,lambda:self._Find_Project(Replace=True))
        elif Event.ControlDown() and Event.ShiftDown() and Key == 70:
            self._Root.After(1, self._Find_Project)
        elif Key in (344,349,350) and (self._Dialog or Event.ControlDown() or Event.AltDown() or Key==344 and Event.ShiftDown()):
            Event.Skip()
        elif Key in (344, 349, 350):
            Command = "out" if Key==350 and Event.ShiftDown() else {344:"continue",349:"next",350:"step"}[Key]
            self._Root.After(1,lambda:self._Guard(lambda:self._Debug_Send(Command)))
        else:
            Event.Skip()

    def _Remember_Workspace(self, Closing=False):
        Data = self._Preferences
        Data["layout"], Data["split"] = self._Docks, self._Split_Code
        if Closing:
            self._Remember_Position()
            Open = []
            for Index in range(len(self._Projects)):
                Tab = self._Project(Index)
                if Tab._Path and Is_Source(Tab._Path):
                    Open.append(dict(path=str(Tab._Path), screen=Tab._Screen_Index, active=Index==self._Project_Index,
                                     file=Tab._Active_File, positions=Tab._Positions, coding=Tab._Coding,
                                     zoom=Tab._Zoom, size=Tab._Code_Size, bookmarks=sorted(Tab._Bookmarks), points=Tab._Breakpoints,
                                     watch=Tab._Watch,rules=Tab._Rules,exceptions=Tab._Exceptions,pins=Tab._Pins,hidden=sorted(Tab._Hidden_Files),scroll=Tab._File_Scroll))
            Data["open"] = Open
            Data["editors"] = self._Layout_Record()
        if self._Path and Is_Source(self._Path):
            Recent = [str(self._Path), *Data.get("recent", [])]
            Data["recent"] = [str(Path(Name)) for Name in dict.fromkeys(Path(Name).resolve() for Name in Recent)][:12]
        Temporary = self._Settings.with_suffix("." + uuid.uuid4().hex)
        try:
            self._Settings.parent.mkdir(parents=True, exist_ok=True)
            Temporary.write_text(json.dumps(Data, indent=2), encoding="utf-8")
            os.replace(Temporary, self._Settings)
        except OSError as Error:
            self._Log("Could not save workspace. " + str(Error))

    def _Restore_Workspace(self):
        Restore = list(self._Preferences.get("open", []))
        for Item in sorted(Restore, key=lambda Row: Row.get("active", False)):
            File = Path(Item["path"])
            if not Is_Source(File):
                continue
            self._Open_File(File)
            if self._Path != File or self._Project_Dirty(self._Project_Index):
                continue
            self._Switch(min(Item["screen"], len(self._Document["screens"])-1))
            self._Zoom = Item["zoom"]
            self._Code_Size = Item["size"]
            self._Active_File = Item["file"]
            self._Positions = Item["positions"]
            self._Bookmarks = {tuple(Value) for Value in Item.get("bookmarks", [])}
            self._Breakpoints = Item.get("points", {})
            self._Watch = Item.get("watch",[])
            self._Rules = Item.get("rules",{})
            self._Exceptions = Item.get("exceptions",False)
            self._Pins = Item.get("pins",[])
            self._File_Scroll = Item.get("scroll",{})
            self._Hidden_Files = set(Item.get("hidden",[]))-{self._Active_File}
            self._Refresh()
            if Item["coding"]:
                self._Open_Code()
        if self._Preferences.get("editors",{}).get("items"):
            self._Restore_Layout(self._Preferences["editors"])

    def _Reflow(self, Resize=False):
        self._Close_Dialog()
        self._Size = None
        self._Layout(Resize=Resize)
        self._Remember_Workspace()

    def _Dock(self, Name, Value):
        if Name=="bottom":
            self._Panel_Maximum = False
        if Value is None:
            self._Docks.pop(Name, None)
        else:
            self._Docks[Name] = Value
        self._Reflow(Resize=True)

    def _Toggle_Columns(self):
        if not self._Columns and self._Column_Space<430:
            return self._Log("Widen the window or collapse Toolbox to split Explorer and Properties.")
        if not self._Right:
            self._Docks.pop("right",None)
        self._Dock("columns",not self._Columns)

    def _Layout_Tools(self):
        Rows = [("Stack Explorer and Properties" if self._Columns else "Split Explorer and Properties",
                 "Panel layout",self._Toggle_Columns),("Panel settings", "Choose sizes and visible panels", self._Panel_Settings),
                ("Restore saved workspace", "Reopen saved projects and positions", self._Restore_Workspace),
                ("Reset panel sizes", "Restore defaults", self._Reset_Docks),
                ("Split design and code", "Toggle", self._Toggle_Split)]
        for Key, Name in (("left","Toolbox"), ("right","Inspector"), ("bottom","Output")):
            Closed = self._Docks.get(Key) == 0
            Rows.append((("Show " if Closed else "Collapse ")+Name, "Panel", lambda K=Key, C=Closed: self._Dock(K, None if C else 0)))
        Tabs = [("Panels",Rows),("Folders",self._Folder_Actions()),("Editor groups",self._Group_Commands())]
        self._Menu("Workspace layout",Rows,"Drag the dividers to resize panels.","Cards",None,Tabs)

    def _Reset_Docks(self):
        self._Docks = {}
        self._Reflow()

    def _Toggle_Split(self):
        if not self._Coding:
            return self._Navigate(self._Screen_Index,"Split")
        self._Split_Code = not (self._Split_Code and self._Coding)
        self._Coding = True
        self._Reflow()

    def _Panel_Settings(self):
        self._Close_Dialog()
        def _Draw(View):
            View.Draw_Box(0,0,446,372,White,8,Stroke)
            View.Text(18,26,"Workspace panels",Ink,17,True)
            View.Button(354,10,72,31,"Done",self._Close_Dialog,Pale)
        self._Dialog = Panel(self._Host,(self._Width-446)//2,(self._Height-372)//2,446,372,_Draw)
        Sections = ("Toolbox","Inspector","Output")
        Settings = UI.Accordion(self._Dialog,Left=14,Top=55,Width=418,Height=298,
                                Choices=Sections,**self._Theme.Workbench_Colors()).Create()
        for Name, Key, Sizes in zip(Sections,("left","right","bottom"),((160,200,260),(248,286,360),(60,110,180))):
            Frame = Settings.Pane(Name)
            Frame._Designer_Theme = self._Theme
            def _Sizes(View, Panel_Key=Key, Values=Sizes):
                View.Text(14,23,"Choose a size in pixels",Ink,13,True)
                for Index, Value in enumerate(Values):
                    View.Button(14+Index*123,45,114,33,str(Value),lambda V=Value:self._Dock(Panel_Key,V),Pale,Violet,True)
                View.Button(14,97,172,32,"Collapse",lambda:self._Dock(Panel_Key,0),Pale)
                View.Button(199,97,175,32,"Restore default",lambda:self._Dock(Panel_Key,None),Pale)
            Panel(Frame,0,0,418,180,_Sizes)

    def _Track_Divider(self, Bar, Low, High):
        Bar._Preview_Limits = Low,High
        def _Preview(Value):
            Low,High = Bar._Preview_Limits
            Line = getattr(Bar,"_Guide",None)
            if Value is None:
                if Line:
                    Line.Delete()
                Bar._Guide = None
                return
            Value = max(Low,min(High,Value))
            X,Y,W,H = Bar._Left,Bar._Top,Bar._Width,Bar._Height
            Offset = (Value-Bar._Initial)*(-1 if Bar._Reversed() else 1)
            if Bar is self._Inspector_Host:
                Box = (X,Y+Value+2,W,3)
            elif Bar._Horizontal():
                Box = (X+W//2+Offset-1,Y,3,H)
            else:
                Box = (X,Y+H//2+Offset-1,W,3)
            if Line:
                Line._Widget.SetPosition(Box[:2])
            else:
                Bar._Guide = Create_Frame(self._Host,*Box,self._Theme.Foreground(Violet))
                Bar._Guide._Widget.Raise()
            return Value
        Bar._Preview_Line = _Preview
        Bar._Widget.Bind(Toolkit.EVT_MOUSE_CAPTURE_LOST,Bar._Cancel_Line)
        return Bar

    def _Dividers(self, Reuse=False):
        def _Bar(Name, X, Y, W, H, Value, Reverse=False):
            # Dragging a side panel should never collapse the other panels in a split workspace.
            Limits = {"left":(154,min(self._Width//3,self._Side_Space-self._Right)),
                      "right":(235,min(self._Width//2,self._Side_Space-self._Left)),
                      "bottom":(53,self._Height//2)}
            if self._Columns:
                Limits["explorer"] = (195,self._Column_Space-self._Properties_Width)
                Limits["right"] = (235,self._Column_Space-self._Explorer_Width)
            if Reuse:
                Bar = self._Workspace_Bars[Name]
                Bar._Preview_Limits = Limits[Name]
                Bar._Split = Value
                Place_Box(Bar,X,Y,W,H)
                return
            Bar = UI.Splitter(self._Host,Left=X,Top=Y,Width=W,Height=H,Split=Value,Minimum=1,Divider_Only=True,
                              Orientation="Vertical" if H<W else "Horizontal",Reverse=Reverse,
                              **self._Theme.Workbench_Colors()).Create()
            self._Workspace_Bars[Name] = self._Track_Divider(Bar,*Limits[Name])
            Bar.Bind(On_Change=lambda Event:self._Root.After(1,lambda:self._Dock(Name,Event.value)))
        if not Reuse:
            self._Workspace_Bars = {}
        if self._Left:
            _Bar("left",self._Left-2,94,5,self._Full_Height,self._Left)
        if self._Columns:
            _Bar("explorer",self._Inspector_X-3,94,5,self._Full_Height,self._Explorer_Width,True)
            _Bar("right",self._Width-self._Properties_Width-5,94,5,self._Full_Height,self._Properties_Width,True)
        elif self._Right:
            _Bar("right",self._Inspector_X-3,94,5,self._Full_Height,self._Right,True)
        if self._Output_Height:
            _Bar("bottom",self._Canvas_X,92+self._Main_Offset+self._Canvas_Height-self._Output_Height,self._Canvas_Width,5,self._Output_Height,True)

    def _Inspector_Dock(self, Right):
        if self._Columns:
            self._Inspector_Host = None
            self._Tree = Panel(self._Host,self._Inspector_X,94,self._Explorer_Width,self._Full_Height,self._Layers)
            self._Build_Explorer(self._Tree,self._Explorer_Width)
            self._Inspector = Panel(self._Host,self._Width-self._Properties_Width,94,self._Properties_Width,
                                    self._Full_Height,self._Properties)
            return
        self._Inspector_Host = UI.Dock(
            self._Host,Left=self._Inspector_X,Top=94,Width=Right or 286,Height=self._Full_Height,
            Side="Top",Divider_Size=7,Split=self._Split-3,Minimum=130,Other_Minimum=190,
            Collapsed=bool(self._Docks.get("collapsed_tree")),**self._Theme.Workbench_Colors()).Create()
        def _Changed(Event):
            if Event.action=="Resize":
                self._Docks.pop("collapsed_tree",None)
                self._Root.After(1,lambda:self._Dock("tree",Event.value+3))
            else:
                self._Root.After(1,lambda:self._Dock("collapsed_tree",Event.collapsed))
        self._Track_Divider(self._Inspector_Host,131,self._Full_Height-203)
        self._Inspector_Host.Bind(On_Change=_Changed)
        Tree, Properties = self._Inspector_Host.Pane("Panel"),self._Inspector_Host.Pane("Main")
        Tree._Designer_Theme = Properties._Designer_Theme = self._Theme
        self._Tree = Panel(Tree,0,0,Right or 286,self._Split-3,self._Layers)
        self._Build_Explorer(self._Tree,Right or 286)
        Height = self._Full_Height-7-self._Inspector_Host.Get()
        self._Inspector = Panel(Properties,0,0,Right or 286,Height,self._Properties)
        if not Right:
            self._Inspector_Host.Hide()

    def _Check_External(self):
        if not self._Path or not self._Saved or not self._Host or self._Path in self._Auto_Jobs or getattr(self,"_Reading_External",False):
            return
        Path_Name,Saved = self._Path,self._Saved
        self._Reading_External = True
        Job = self._Storage.submit(Read_Project,Path_Name)
        def _Finish():
            if not Job.done():
                return self._Root.After(80,_Finish)
            self._Reading_External = False
            if Path_Name!=self._Path or Saved is not self._Saved or Path_Name in self._Auto_Jobs:
                return
            Error = Job.exception()
            Disk = str(Error) if Error else Job.result()
            if Disk!=Saved and self._Last_External!=Disk:
                self._Last_External = Disk
                self._Log(str(Error) if Error else "Files changed on disk. Reopen the project or Save as to keep your edits.")
            elif Disk==Saved:
                self._Last_External = None
        self._Root.After(80,_Finish)
