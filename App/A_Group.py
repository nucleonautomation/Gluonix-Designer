"""An additional view owns its selection and viewport, never a second project copy."""

from copy import deepcopy
import UI
from UI.X_Platform import Toolkit
from App import Designer_Title
from Lib.L_Project import Project_Sources
from App.A_Canvas import Canvas_Mixin
from App.A_Layout import Layout_Mixin
from App.A_Panel import Panel, Pale, Ink, Violet, Tint
from App.A_Theme import Canvas
from App.A_Geometry import Place_Box
from App.A_Panel_Size import Resize_Tool
from App.A_Design_Tools import Design_Tools_Mixin

from App.A_Linked_Editor import Linked_Editor
from App.A_Window_Tools import Window_Tools
from App.A_Commands import Commands_Mixin

class Document_Group(Design_Tools_Mixin, Layout_Mixin, Canvas_Mixin, Window_Tools, Linked_Editor):
    def __init__(self, Owner, Kind, Name="", Device=None):
        self._Owner = Owner
        self._Editor_State()
        self._Peer = self._Parent_Group = None
        self._Back,self._Forward = [],[]
        self._Root, self._Backend, self._Folder = Owner._Root,Owner._Backend,Owner._Folder
        self._History = Owner._History
        self._Theme = Owner._Theme
        self._Kind, self._Name, self._Device = Kind,Name,Device
        self._Hidden,self._Locked = Owner._Hidden,Owner._Locked
        self._Selected = Owner._Selected[:] if not Device and Kind=="Design" and Name==Owner._Page["id"] else []
        self._Zoom, self._Pan_X, self._Pan_Y = 1,0,0
        self._Font_Size = Owner._Code_Size
        self._Gesture = self._Board = self._Code = self._Surface = self._Frame = None
        self._Code_Host = self._Dialog = self._File_Tabs = None
        self._Auto_Hide = False
        self._Floating = self._Pinned = self._Coding = self._Updating = False
        self._Position = None
        self._Window_Size = (780,580)
        self._Offsets = {}
        self._Shape = None
        self._Messages = Owner._Messages
        self._Snap = Owner._Snap

    @property
    def _Document(self):
        return self._History._Document

    @property
    def _Screen_Index(self):
        return next((Index for Index,Page in enumerate(self._Document["screens"]) if Page["id"]==self._Name),0)

    @property
    def _Page(self):
        return self._Document["screens"][self._Screen_Index]

    @property
    def _Path(self):
        return self._Tab()._Path

    def _Tab(self):
        for Index in range(len(self._Owner._Projects)):
            Tab = self._Owner._Project(Index)
            if Tab and Tab._History is self._History:
                return Tab
        return None

    def _Log(self, Message):
        self._Owner._Log(Message)

    def _Choices(self):
        Items = {"Design / "+Page["name"]:("Design",Page["id"]) for Page in self._Document["screens"]}
        Items.update({Name:("Code",Name) for Name in Project_Sources(self._Document)})
        return Items

    def _Remember(self):
        if self._Code and self._Code._Widget:
            self._Offsets[self._Name] = self._Code._Editor.GetSelection()
            self._Font_Size = self._Code._Font_Size

    def _Unmount(self):
        if self._Peer:
            self._Peer._Unmount()
            self._Peer = None
        self._End_Editor()
        self._Remember()
        self._Cancel_Box()
        if self._Gesture:
            self._End_Capture()
        if self._Frame:
            Window = getattr(self._Frame,"_Window",None)
            if Window:
                self._Position = tuple(Window.GetPosition())
            self._Frame.Delete()
        self._Frame = self._Code = self._Surface = self._Board = None

    def _Mount(self, Host=None):
        self._Theme = self._Owner._Theme
        if self._Floating:
            Width,Height = self._Window_Size
            self._Frame = UI.Dock_Manager(self._Root,Width=Width,Height=Height,Left=0,Top=0)
            self._Frame.Float(Designer_Title(self._Document),
                              lambda:self._Owner._Move_Group(self,"Dock"),self._Resize,self._Pinned,self._Position)
        else:
            self._Frame = UI.Dock_Manager(Host,Left=0,Top=0,Width=100,Height=100).Create()
        self._Frame._Designer_Theme = self._Theme
        if self._Floating:
            self._Build()
            Peer = getattr(self,"_Restore_Peer",None)
            if Peer and tuple(Peer) in self._Choices().values():
                self._Split_Window(*Peer)
                self._Restore_Peer = None

    def _Sync_Window_Title(self):
        Title = Designer_Title(self._Document)
        Window = self._Frame._Window
        if Window:
            if Window.GetTitle()!=Title:
                Window.SetTitle(Title)
        elif self._Frame._Widget.extra.get("portal")!=Title:
            self._Frame._Widget.extra["portal"] = Title
            self._Frame._Widget.Refresh(False)

    def _Resize(self, Width, Height):
        self._Window_Size = Width,Height
        if self._Frame:
            self._Resize_Surface(Width,Height)

    def _Resize_Surface(self, Width, Height):
        if not self._Surface:
            return self._Build()
        Width = self._Pane_Width(Width,Height)
        if not Place_Box(self._Surface,0,0,Width,Height):
            return
        Place_Box(self._Header,0,0,Width,34)
        if self._Kind not in ("Design","Code"):
            return Resize_Tool(self._Tool,self._Kind,Width,max(1,Height-34))
        Place_Box(self._Tabs,0,34,Width,32)
        Place_Box(self._Code or self._Stage,0,66,Width,max(1,Height-66))
        if self._Code and self._Output_Height:
            self._Show_Results()
        if self._Board:
            self._Design()

    def _Build(self):
        self._End_Editor()
        self._Remember()
        self._Dialog = None
        if self._Surface:
            self._Cancel_Box()
            self._Surface.Delete()
        self._Code = self._Board = None
        Width, Height = int(self._Frame._Width),int(self._Frame._Height)
        Width = self._Pane_Width(Width,Height)
        self._Surface = UI.Frame(self._Frame,Left=0,Top=0,Width=Width,Height=Height,Background=self._Theme.Surface(Pale)).Create()
        self._Surface._Designer_Theme = self._Theme
        self._Header = Panel(self._Surface,0,0,Width,34,self._Draw_Header,Pale)
        self._Status = self._Toolbar = self._Header
        if self._Kind not in ("Design","Code"):
            return self._Owner._Build_Tool(self,Width,max(1,Height-34))
        Items = self._Choices()
        Active = next((Key for Key,Pair in Items.items() if Pair==(self._Kind,self._Name)),next(iter(Items)))
        self._Kind,self._Name = Items[Active]
        self._Tabs = UI.Document_Tabs(self._Surface,Left=0,Top=34,Width=Width,Height=32,Choices=list(Items),
                    Active=Active,Header_Only=True,Header_Size=32,Closable=False,Reorderable=False,
                    **self._Theme.Workbench_Colors()).Create()
        def _Change(Event):
            if Event.value not in Items:
                return
            if Event.action=="Drop" and self._Owner._Receive_Tab(self,Event.x_root,Event.y_root,*Items[Event.value]):
                return
            self._Remember()
            self._End_Editor()
            self._Code = None
            self._Kind,self._Name = Items[Event.value]
            self._Selected = []
            self._Zoom,self._Pan_X,self._Pan_Y = 1,0,0
            if Event.action=="Drop" and not self._Parent_Group:
                self._Owner._Drop_Group(self,Event.x_root,Event.y_root)
            else:
                self._Build()
        self._Tabs.Bind(On_Change=_Change)
        Height = max(1,Height-66)
        if self._Kind=="Code":
            Text = Project_Sources(self._Document)[self._Name]["code"]
            self._Code = UI.Code(self._Surface,Left=0,Top=66,Width=Width,Height=Height,Editing_Aids=True,
                               Language="Python",Value=Text,Font_Size=self._Font_Size,Line_Number_Width=44,
                               **self._Theme.Editor_Colors()).Create()
            if self._Backend=="WB":
                self._Code._Editor.extra["editor_zoom"] = True
            self._Code._Editor.SetSelection(*self._Offsets.get(self._Name,(0,0)))
            self._Code._Editor.Bind(Toolkit.EVT_KEY_DOWN,self._Code_Key)
            self._Code.Bind(On_Change=self._Edit)
            self._Bind_Editor()
        else:
            self._Stage = Panel(self._Surface,0,66,Width,Height,self._Background,Canvas)
            self._Stage.Bind(On_Key=self._Key_Press,On_Click=self._Pan_Start,On_Drag=self._Pan_Move,On_Release=self._Pan_End)
            self._Stage._Widget.Bind(Toolkit.EVT_MOUSEWHEEL,self._Canvas_Wheel)
            self._Design()
            self._Shape = deepcopy(self._Page)

    def _Draw_Header(self, View):
        Width = View._Canvas_Width
        Title = self._Kind
        if self._Device:
            Title = "%d × %d"%self._Device
        elif self._Kind=="Design" and self._Board:
            Title += f"  {self._Scale:.0%}"
        Wide = Width>=465
        Step = 79 if Wide else min(41,max(25,Width//5))
        Space = Width-Step*4-5
        View.Action(0,0,max(1,Space),34,None,self._Drag)
        Task = getattr(self,"_Index_Task",None)
        if self._Kind=="Code" and Task and Task.Visible() and not Task._Ended and Space>68:
            from App.A_Progress import Elapsed
            Data = Task._Progress
            Count = f"   {Data.Done}/{Data.Total}" if Data.Total else ""
            View.Text(9,14,"Indexing"+Count+"   "+Elapsed(Task.Duration()),Violet,12,True,Limit=Space-14)
            Task.Bar(View,9,25,Space-17,3)
        else:
            View.Text(9,17,Title+"   /   "+self._Document["title"],Ink,12,True,Limit=max(1,Space-14))
        Actions = [("Dock","Dock","Attach") if self._Floating else ("Float","Float","Float"),
                   ("Unpin" if self._Pinned else "Pin","Pin","Pin") if self._Floating else
                   ("Restore" if self._Owner._Maximized_Group is self else "Max","Max","Maximize"),
                   ("Options" if Wide else "···","Options","Options"),("Close" if Wide else "×","Close","Close")]
        for Index,(Text,Action,Icon) in enumerate(Actions):
            View.Button(Space+Index*Step,3,Step-3,28,Text,lambda A=Action:self._Header_Action(A),
                        Tint,Violet,True,Size=12,Icon=Icon if Wide else None)

    def _Drag(self, Mode, Event):
        if Mode=="end":
            self._Owner._Drop_Group(self,Event.x_root,Event.y_root)

    def _Key_Press(self, Event):
        if self._Device:
            if Event.event.ControlDown() and Event.event.GetKeyCode()==48:
                self._Zoom_By(0)
            return
        super()._Key_Press(Event)

    def _Edit(self, Event=None):
        if self._Updating or not self._Code:
            return
        Source = Project_Sources(self._Document).get(self._Name)
        if Source is None or self._Code.Get()==Source["code"]:
            return
        self._History.Edit_Code({self._Name:self._Code.Get()})
        self._Owner._Broadcast(self._History,self)
        self._Linked_Changed()

    def _Linked_Changed(self):
        self._Queue_Index()
        self._Queue_Marks()
        if self._Find_Bar:
            self._Find_Bar.Refresh()
        elif self._Results:
            self._Results.Mark()

    def _Code_Key(self, Event):
        if Event.ControlDown() and Event.GetKeyCode() in (83,90,89):
            if Event.GetKeyCode()==83:
                self._Save()
            else:
                self._Step(Event.GetKeyCode()==89 or Event.ShiftDown())
        else:
            Linked_Editor._Code_Key(self,Event)

    def _Save(self):
        self._Owner._Activate_History(self._History)
        self._Owner._Save()

    def _Step(self, Redo=False):
        if self._History.Step(Redo):
            self._Owner._Broadcast(self._History,None,True)

    def _Refresh(self, Geometry=False):
        if self._Board or self._Kind=="Design":
            self._Selected = [Name for Name in self._Selected if any(N["id"]==Name for N in self._Page["nodes"])]
            self._Design()
            self._Header.Redraw()
            self._Shape = deepcopy(self._Page)
        self._Owner._Broadcast(self._History,self,True)

    def _Receive(self):
        if not self._Surface or self._Kind not in ("Code","Design"):
            return
        Items = self._Choices()
        if (self._Kind,self._Name) not in Items.values() or list(Items)!=list(self._Tabs._Choices):
            self._Build()
        elif self._Code:
            Text = Project_Sources(self._Document)[self._Name]["code"]
            if self._Code.Get()!=Text:
                Start,End = self._Code._Editor.GetSelection()
                self._Updating = True
                try:
                    self._Code.Set(Text)
                    self._Code._Editor.SetSelection(min(Start,len(Text)),min(End,len(Text)))
                finally:
                    self._Updating = False
                self._Linked_Changed()
        elif not self._Gesture and self._Shape!=self._Page:
            self._Refresh()

    def _Set_Selection(self, Names):
        self._Selected = Names
        self._Outline()
        self._Header.Redraw()
        Owner = self._Owner
        if Owner._History is self._History and Owner._Page["id"]==self._Name and Owner._Board:
            Owner._Set_Selection(Names[:])

    def _Apply(self):
        return not self._Device

    @property
    def _Node(self):
        return next((N for N in self._Page["nodes"] if self._Selected and N["id"]==self._Selected[-1]),self._Page)

    def _Menu(self, *Arguments):
        if self._Floating or self._Parent_Group:
            return Commands_Mixin._Menu(self,*Arguments)
        self._Owner._Menu(*Arguments)

    def _Context_Help(self):
        self._Owner._Context_Help()

    def _Open_Help(self):
        self._Owner._Open_Help()

    def _Selection_Scroll(self):
        return 0

    def _Copy(self):
        self._Owner._Inspect_Group(self)
        return self._Owner._Copy()

    def _Paste(self, Duplicate=False):
        self._Owner._Inspect_Group(self)
        self._Owner._Paste(Duplicate)

    def _Delete(self, Cut=False):
        if self._Selected and not self._Device:
            super()._Delete(Cut)
