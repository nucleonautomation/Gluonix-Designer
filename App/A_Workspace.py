"""Single-window Gluonix Designer workspace. One instance per native window or WB session."""

import hashlib
import traceback
import time
import uuid
from copy import deepcopy

import UI
from App.A_Theme import Canvas, Designer_Theme
from App.A_Canvas import Canvas_Mixin
from App.A_Editor import Editor_Mixin
from App.A_Files import Files_Mixin
from App.A_Inspector import Inspector_Mixin
from App.A_Layout import Command_Error, Layout_Mixin
from App.A_Projects import Projects_Mixin
from App.A_Compare import Compare_Mixin
from App.A_Panel import (
    Create_Entry,
    Create_Frame,
    Navy,
    Pale,
    Panel,
    Stroke,
)
from Lib.L_Preview import Preview, Temporary_Root
from Lib.L_Project import (
    Create_Project,
    History,
    Project_Sources,
    Read_Project,
    Save_Project,
)
from UI.X_Platform import Toolkit

from App.A_Commands import Commands_Mixin
from App.A_Docking import Docking_Mixin
from App.A_Panel_Size import Panel_Size_Mixin
from App.A_Development import Development_Mixin
from App.A_Library import Library_Mixin
from App.A_Design_Tools import Design_Tools_Mixin

from App.A_Groups import Groups_Mixin
from App.A_Tools import Tools_Mixin

from App.A_Templates import Templates_Mixin

from App.A_Documents import Documents_Mixin

from App.A_Explorer import Explorer_Mixin

from App.A_Manager import Manager_Mixin
from App.A_Application import Application_Mixin
from App.A_Builder import Builder_Mixin
from App.A_Progress import Activities

from App.A_Recovery import Recovery

class Workspace(Recovery,Manager_Mixin, Application_Mixin, Builder_Mixin, Panel_Size_Mixin, Explorer_Mixin, Documents_Mixin, Templates_Mixin, Groups_Mixin, Tools_Mixin, Commands_Mixin, Docking_Mixin, Development_Mixin, Library_Mixin, Design_Tools_Mixin, Projects_Mixin, Compare_Mixin, Layout_Mixin, Canvas_Mixin, Editor_Mixin, Inspector_Mixin, Files_Mixin):
    def __init__(self, Root, Backend, Folder, File_Path=None, Browser=True):
        self._Root, self._Backend, self._Folder = Root, Backend, Folder
        self._Backend_Name = "Native" if Backend == "TK" else "Web"
        self._Agent = None
        self._Runner = Preview(Browser)
        self._Extras = []
        self._Activities = Activities(self)
        self._Template_Mode = False
        self._Template_Filter = "All"
        self._Template_Variant = "Studio"
        self._Installed = {}
        self._Recovery_Dir = Temporary_Root / "Recovery" / hashlib.sha256(str(Folder).encode()).hexdigest()[:12]
        self._Theme = Designer_Theme(Temporary_Root / "Preferences" / self._Recovery_Dir.name / "Theme.txt")
        self._Initialize_Groups()
        self._Prepare_Workspace()
        from App.A_Pool import Workers
        self._Workers = Workers(self._Preferences)
        self._Root.After(100,self._Heartbeat)
        self._Recovery = self._Recovery_Dir / (uuid.uuid4().hex + ".gluonix")
        self._Last_Backup = None
        self._Root.After(4000, self._Backup)
        self._Root.Widget().Bind(Toolkit.EVT_WINDOW_DESTROY, self._Dispose)
        self._Host = self._Board = self._Code = self._Dialog = None
        self._Projects, self._Project_Index = [None], 0
        self._Screen_Views = {}
        self._Comparing = False
        self._Clipboard = []
        self._Tool_Scroll = self._Layer_Scroll = self._Property_Scroll = 0
        self._Screen_Index = self._Pan_X = self._Pan_Y = 0
        self._Zoom = 1
        self._Snap = True
        self._Events = self._Coding = False
        self._Reset_Editor()
        self._Gesture = self._Timer = None
        self._Messages = ["Ready. Drag a control onto the screen or click to insert."]
        self._Fields = {}
        self._Path = File_Path
        Initial = Read_Project(File_Path) if File_Path else Create_Project(True)
        if Initial.get("external_code") or File_Path and File_Path.parent.parent == Folder / "Exports":
            Initial = self._Import_Export(Initial, File_Path)
            self._Origin_File = File_Path.resolve()
            self._Path = None
        self._Load_Preview_Target(self._Path)
        self._History = History(Initial)
        self._Saved = deepcopy(self._Document) if self._Path or not File_Path else None
        self._Selected = [] if File_Path else [Node["id"] for Node in self._Page["nodes"] if Node["name"] == "Add"]
        self._Layer_Scroll = 0
        self._Size = (0, 0)
        self._Root.Body().Bind(Toolkit.EVT_SIZE, self._Resize)
        self._Root.Bind(On_Close=self._On_Close)
        self._Storage_Start()
        self._Layout()
        self._Root.After(150, self._Layout)
        if self._Preferences.get("updates"):
            self._Root.After(1500,lambda:self._Check_Updates(Automatic=True))
        Root._Workspace = self

    @property
    def _Document(self):
        return self._History._Document

    @property
    def _Page(self):
        return self._Document["screens"][self._Screen_Index]

    @property
    def _Node(self):
        return next(
            (Node for Node in self._Page["nodes"] if self._Selected and Node["id"] == self._Selected[-1]),
            self._Page,
        )

    def _Log(self, Text):
        if isinstance(Text,Command_Error):
            self._Messages.append(Text)
        else:
            self._Messages.extend(str(Text).splitlines())
        self._Messages = self._Messages[-100:]
        if self._Host:
            self._Output.Redraw()
            self._Refresh_Tools()
            self._Status.Redraw()

    def _Guard(self, Function):
        try:
            return Function()
        except Exception as Error:
            self._Command_Failed(Error)
            return False

    def _Command_Failed(self, Error):
        Message = str(Error).strip() or type(Error).__name__
        Details = Message if isinstance(Error,(ValueError,OSError)) else Message+"\n\n"+"".join(traceback.format_exception(Error))
        Summary = Command_Error(Message,Details)
        self._Log(Summary)
        if self._Console_Tab!="Output" or not self._Output_Height:
            self._Show_Output()
        if not self._Output_Height:
            self._Error_Details(Summary)

    def _Agent_Menu(self):
        Rows = []
        if self._Agent:
            Rows.append(("Disconnect agent", "Stop local MCP access immediately", self._Stop_Agent))
        Rows.extend([
            ("Inspect and navigate", "Local clients can read this project including unsaved Python", lambda:self._Start_Agent("Inspect")),
            ("Edit", "Also change Python and designs and create tabs. Normal autosave applies.", lambda:self._Start_Agent("Edit")),
            ("Edit and save", "Also allow saving project files on disk", lambda:self._Start_Agent("Save")),
        ])
        self._Menu("Agent access",Rows,"Only grant access to trusted local clients on this account.","Review")

    def _Start_Agent(self, Mode, Location=None):
        from App.A_Agent_Link import Agent_Link
        self._Stop_Agent()
        self._Agent = Agent_Link(Mode, self._History, Location)
        self._Log("MCP enabled   /   " + Mode + "   /   python -B -m App.A_MCP")

    def _Stop_Agent(self):
        if self._Agent:
            self._Agent.Close()
            self._Agent = None
            self._Log("MCP disconnected")

    def _On_Close(self):
        self._Stop_Agent()
        self._Remember_Workspace(True)
        self._Backup(Reschedule=False)
        self._Runner.Stop()
        self._Close_Groups(False)
        self._Close_Shells()

    def _Heartbeat(self):
        if self._Workers._Done.is_set():
            return
        if self._Agent:
            self._Agent.Poll(self)
        Now = time.monotonic()
        if hasattr(self,"_Heartbeat_Due"):
            self._Workers._Lag.append(round(1000*max(0,Now-self._Heartbeat_Due),2))
        if Now-getattr(self,"_Dashboard_Last",0)>=1:
            self._Dashboard_Last = Now
            self._Language_Diagnostics()
            if self._Console_Tab=="Performance" and self._Output_Height:
                self._Output.Redraw()
            for Group in self._Groups:
                if Group._Kind=="Performance" and getattr(Group,"_Tool",None):
                    Group._Tool.Redraw()
        self._Heartbeat_Due = Now+.02
        self._Root.After(20,self._Heartbeat)

    def _Dispose(self, Event):
        self._Stop_Agent()
        self._Workers.Close()
        self._Storage.shutdown(wait=False)
        if getattr(self,"_Language_Service",None):
            self._Language_Service.Close()
        self._Close_Shells()
        for Name,Runner,Lines in self._Extras:
            Runner.Dispose()
        self._Runner.Dispose()
        Event.Skip()

    def _Backup(self, Reschedule=True):
        try:
            if Reschedule:
                self._Check_External()
                self._Git_Poll()
            self._Check_Storage()
            self._Recovery_Checkpoint(Wait=not Reschedule)
            Interval = self._Preferences.get("autosave_seconds",0)
            if Reschedule and self._Path and type(Interval) is int and Interval>=10 and not self._Dialog:
                Now = time.monotonic()
                if not hasattr(self._History,"_Last_Auto") or self._Last_Backup is None:
                    self._History._Last_Auto = Now
                elif Now-self._History._Last_Auto>=Interval:
                    self._History._Last_Auto = Now
                    self._Automatic_Save()
        except Exception as Error:
            self._Log("Recovery save failed. " + str(Error))
        finally:
            if Reschedule:
                self._Root.After(4000, self._Backup)

    def _Resize(self, Event):
        Event.Skip()
        if self._Timer:
            self._Root.After_Cancel(self._Timer)
        self._Timer = self._Root.After(100,lambda:self._Layout(Resize=True))

    def _Measure_Workspace(self, Width, Height):
        self._Width, self._Height = Width, Height
        self._Compact = Width < 1100
        if Width < 722:
            self._Split_Code = False
        def _Dimension(Key, Default, Minimum, Maximum):
            Value = self._Docks.get(Key, Default)
            return min(Maximum, max(Minimum, Value)) if Value else 0
        Left = _Dimension("left", 164 if self._Compact else 200, 154, Width//3)
        Right = _Dimension("right", 248 if self._Compact else 286, 235, min(Width//2, Width-Left-355))
        Extra = any(not Group._Floating and not Group._Auto_Hide for Group in self._Groups)
        Minimum = (1320 if Extra else 720) if self._Coding and self._Split_Code else (850 if Extra else 355)
        self._Side_Space = Width-Minimum
        self._Column_Space = self._Side_Space-Left-5
        self._Columns = bool(self._Docks.get("columns") and Right and self._Column_Space>=430)
        if self._Columns:
            self._Properties_Width = min(Right,self._Column_Space-195)
            self._Explorer_Width = _Dimension("explorer",238,195,self._Column_Space-self._Properties_Width)
            Right = self._Explorer_Width+5+self._Properties_Width
        if self._Coding and self._Split_Code and Width-Left-Right < 720:
            Left = Right = 0
        if Extra and Width-Left-Right<(1320 if self._Coding and self._Split_Code else 850):
            Left = Right = 0
        self._Left = Left
        self._Canvas_X = Left + 1
        self._Canvas_Width = Width - Left - Right - 2
        self._Inspector_X = Width - Right
        self._Right = Right
        self._Canvas_Height = Height - 94 - 26
        self._Main_Offset = 0
        self._Full_Height = self._Canvas_Height
        self._Reserve_Groups()
        self._Output_Height = _Dimension("bottom", 76 if Height >= 730 else 53, 53, Height//2)
        if self._Panel_Maximum:
            self._Output_Height = max(0,self._Canvas_Height-140)
        elif self._Console_Tab in ("Git","Terminal","Search") and self._Output_Height:
            self._Output_Height = min(max(144,self._Output_Height),max(0,self._Canvas_Height-180))
        if self._Canvas_Height<340 and not self._Panel_Maximum:
            self._Output_Height = 0
        self._Split = min(self._Full_Height-200, max(134, self._Docks.get("tree", min(296, int(self._Canvas_Height*0.41)))))

    def _Layout(self, Resize=False):
        self._Timer = None
        Dimensions = self._Root.Body().GetClientSize()
        Width, Height = Dimensions.width, Dimensions.height
        if min(Width, Height) < 80 or self._Size == (Width, Height):
            return
        self._Size = Width, Height
        Reuse = Resize and self._Host and not self._Comparing and not self._Dialog and not self._Gesture
        Previous = self._Layout_Structure() if Reuse else None
        self._Measure_Workspace(Width,Height)
        if Reuse and Previous==self._Layout_Structure() and bool(self._Code_Host)==bool(self._Coding and self._Split_Code):
            self._Resize_Panels()
            return
        Pending = {Key_Name: Field.Get() for Key_Name, (Field, Old) in self._Fields.items() if Field.Get() != Old}
        Search_Mode = self._Find_Bar._Mode if self._Find_Bar else None
        if self._Host:
            self._Sync_Code()
            self._Hints = self._Find_Bar = self._File_Tabs = None
            for Group in self._Groups[:]:
                if not Group._Tab():
                    Group._Unmount()
                    self._Groups.remove(Group)
                elif not Group._Floating:
                    Group._Unmount()
            self._Inline = None
            self._Host.Delete()
        self._Dialog = self._Code = self._Board = self._Code_Host = None
        self._Host = Create_Frame(self._Root, 0, 0, Width, Height, self._Theme.Surface(Stroke))
        self._Host._Designer_Theme = self._Theme
        Left,Right = self._Left,self._Right
        self._Group_Pane = None
        self._Top = Panel(self._Host, 0, 0, Width, 52, self._Header, Navy)
        self._Toolbar = Panel(self._Host, 0, 52, Width, 41, self._Draw_Tools)
        self._Palette = Panel(self._Host, 0 if Left else -500, 94, Left or 200, self._Full_Height, self._Toolbox)
        Term = getattr(self, "_Term", "")
        self._Search = Create_Entry(self._Palette, 12, 40, (Left or 200) - 42, 31, Term, "Search templates" if self._Template_Mode else "Search widgets")
        self._Search.Bind(On_Change=self._Filter_Tools)
        self._Build_Toolbox(self._Palette,self._Search)
        self._Tabs = Panel(self._Host, self._Canvas_X, 94+self._Main_Offset, self._Canvas_Width, 39, self._Tab_Bar, Pale)
        self._Empty_View = None
        self._Screen_Tabs = UI.Document_Tabs(self._Tabs,Left=5,Top=0,Width=112,Height=39,
                                    Header_Size=39,Tab_Width=112,Header_Only=True,Closable=True,
                                    **self._Theme.Workbench_Colors()).Create()
        self._Screen_Tabs.Bind(On_Change=self._Screen_Action,On_Right_Click=self._Screen_Context)
        self._Arrange_Tabs()
        self._Stage = Panel(
            self._Host,
            self._Canvas_X,
            134+self._Main_Offset,
            self._Canvas_Width,
            self._Canvas_Height - 41 - self._Output_Height,
            self._Background,
            Canvas,
        )
        self._Output = Panel(
            self._Host,
            self._Canvas_X,
            94+self._Main_Offset+self._Canvas_Height-self._Output_Height,
            self._Canvas_Width,
            self._Output_Height or 53,
            self._Console,
        )
        self._Output._Widget.Bind(Toolkit.EVT_MOUSEWHEEL,self._Git_Wheel)
        self._Output._Widget.Bind(Toolkit.EVT_KEY_DOWN,self._Git_Key)
        self._Inspector_Dock(Right)
        self._Dock_Inspector = self._Inspector
        self._Build_Properties(self._Inspector)
        self._Status = Panel(self._Host, 0, Height - 26, Width, 26, self._Footer, Navy)
        self._Stage._Widget.Bind(Toolkit.EVT_MOUSEWHEEL,self._Canvas_Wheel)
        self._Stage.Bind(
            On_Key=self._Key_Press, On_Click=self._Pan_Start, On_Drag=self._Pan_Move, On_Release=self._Pan_End
        )
        if not Left:
            self._Palette.Hide()
        if not Right:
            self._Tree.Hide()
            self._Inspector.Hide()
        if not self._Output_Height:
            self._Output.Hide()
        self._Dividers()
        self._Mount_Groups()
        self._Mount_Console()
        self._Layer_Scroll = self._Selection_Scroll(Reveal=False)
        self._Refresh()
        for Key_Name, Value in Pending.items():
            if Key_Name in self._Fields:
                self._Fields[Key_Name][0].Set(Value)
        if self._Coding:
            self._Open_Code()
            if Search_Mode:
                self._Search_Code(Search_Mode, False)
        if self._Comparing:
            self._Show_Compare()

