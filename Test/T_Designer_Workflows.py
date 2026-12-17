"""Exercise real Designer controls and disposable project data on TK and WB."""

from copy import deepcopy
from pathlib import Path
import sys
from T_Async import Run_Steps, Wait_Export
import tempfile
import threading
import traceback
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
import UI
from Lib.L_Project import Read_Project, Create_Project
from T_Archive import _Browser

Mode = sys.argv[1]
Passed = []
Done = threading.Event()

def _Native(View):
    def _Send(Item, Action, X, Y, State=0):
        Widget = Item._Widget.native
        Widget.update_idletasks()
        Widget.event_generate(Action,x=X,y=Y,state=State)
        View._Host._Widget.native.update_idletasks()
    def _Move(Handle, Horizontal, Vertical, Motion=True):
        _Send(Handle,"<ButtonPress-1>",4,4)
        assert View._Gesture
        if Motion:
            _Send(Handle,"<Motion>",4+Horizontal,4+Vertical,256)
            assert (View._Handles[-1]._Left,View._Handles[-1]._Top)==list(View._Outline_Parts())[-1][2][:2]
        _Send(Handle,"<ButtonRelease-1>",4 if Motion else 4+Horizontal,4 if Motion else 4+Vertical,256)
        assert not View._Gesture
    Frame = next(Item for Item in View._Page["nodes"] if Item["kind"]=="Frame")
    View._Select(Frame["id"])
    Before = deepcopy(View._Document)
    Left = Frame["props"]["Left"]
    _Send(View._Items[Frame["id"]],"<ButtonPress-1>",5,5)
    assert not View._Gesture
    _Send(View._Items[Frame["id"]],"<Motion>",15,15,256)
    _Send(View._Items[Frame["id"]],"<ButtonRelease-1>",15,15,256)
    assert View._Document==Before
    for Motion in (True,False):
        _Move(View._Handles[-1],16,8,Motion)
        assert View._Node["props"]["Left"]==Left+16,View._Node
        View._Step()
        assert View._Document==Before
    print("PASS frame body, live grip, fast release, undo")
    for Index in range(4,8):
        _Move(View._Handles[Index],8,8)
        assert View._Document!=Before
        View._Step()
        assert View._Document==Before
    print("PASS all four resize corners")
    Frame = View._Node
    Props = Frame["props"]
    Left,Top = Props["Left"],Props["Top"]
    _Send(View._Items[Frame["id"]],"<ButtonPress-1>",3,3,4)
    assert View._Marquee and View._Marquee[1]==Frame["id"]
    Right = round((Left+Props["Width"]-2)*View._Scale)
    Bottom = round((Top+Props["Height"]-2)*View._Scale)
    _Send(View._Board,"<Motion>",Right,Bottom,260)
    _Send(View._Board,"<ButtonRelease-1>",Right,Bottom,4)
    Children = [Child for Child in View._Page["nodes"] if Child["parent_id"]==Frame["id"]]
    assert len(Children)>1 and set(View._Selected)=={Child["id"] for Child in Children},View._Selected
    Positions = [Child["props"]["Left"] for Child in Children]
    _Move(View._Handles[-1],8,0)
    assert [Child["props"]["Left"] for Child in Children]==[Position+8 for Position in Positions]
    View._Step()
    assert View._Document==Before
    View._Select(Frame["id"])
    print("PASS nested Ctrl+drag and sibling translation")
    View._Duplicate()
    Second = View._Node
    View._Select(Frame["id"],True)
    assert len(View._Selected)==2 and Second["kind"]==Frame["kind"]=="Frame"
    Positions = [Item["props"]["Left"] for Item in (View._Node,Second)]
    _Move(View._Handles[-1],-8,0)
    assert [Item["props"]["Left"] for Item in (View._Node,Second)]==[Value-8 for Value in Positions]
    View._Step()
    View._Step()
    View._Select(Frame["id"])
    assert View._Document==Before
    print("PASS move sibling frames as a group")
    View._Host._Widget.native.update_idletasks()
    Field = View._Fields["Name"][0]
    Window = View._Host._Widget.native
    Field._Input.native.focus_force()
    Window.update()
    Popup = Field.Open_Keyboard()
    Window.update()
    assert Popup._Panel.Widget().HasFocus()
    Other = View._Fields["Left"][0]._Input
    Other.native.event_generate("<ButtonPress-1>",x=5,y=5)
    Other.native.event_generate("<ButtonRelease-1>",x=5,y=5)
    Window.update()
    assert Popup._Window is None and Other.HasFocus()
    Previous = Other.GetValue()
    Other.native.event_generate("<KeyPress-7>")
    Window.update()
    assert Previous != Other.GetValue()
    Other.ChangeValue(Previous)
    Field._Input.native.event_generate("<ButtonPress-1>",x=5,y=5)
    Field._Input.native.event_generate("<ButtonRelease-1>",x=5,y=5)
    Window.update()
    assert Field._Input.HasFocus()
    print("PASS typing in Properties after outside keyboard dismissal")
    Field._Input.native.event_generate("<KeyPress-Tab>")
    Window.update()
    assert View._Fields["Left"][0]._Input.HasFocus()
    View._Fields["Left"][0]._Input.native.event_generate("<Shift-KeyPress-Tab>")
    Window.update()
    assert Field._Input.HasFocus()
    Field._Input.native.event_generate("<Shift-KeyPress-Tab>")
    Window.update()
    assert View._Property_Scroll>0
    Window.focus_get().event_generate("<KeyPress-Tab>")
    Window.update()
    assert Field._Input.HasFocus() and View._Property_Scroll<=4
    View._Inspector._List.Move_To(0)
    print("PASS Tab, Shift+Tab, wrapping and scroll into view")
    Field._Input.native.event_generate("<MouseWheel>",delta=-120)
    assert View._Property_Scroll>0,(View._Property_Scroll,View._Inspector._List._Maximum,View._Messages)
    View._Inspector._Widget.native.event_generate("<MouseWheel>",delta=120)
    assert View._Property_Scroll==0
    View._Host._Widget.native.update_idletasks()
    View._Fields["Name"][0]._Frame.native.event_generate("<MouseWheel>",delta=-120)
    assert View._Property_Scroll>0
    View._Inspector._Widget.native.event_generate("<MouseWheel>",delta=120)
    assert View._Property_Scroll==0
    def _Check_List(Panel_View):
        Window.update_idletasks()
        Rows = Panel_View._List
        Track = Rows._Track
        Rows.Move_To(0)
        assert Rows._Maximum>0 and Track.IsShown(),Rows._Attribute
        Rows._Widget.native.event_generate("<MouseWheel>",delta=-120,x=6,y=6)
        assert 0<Rows._Offset<=Rows._Maximum
        Rows.Move_To(0)
        End = Rows._Canvas_Height-3
        for Start,Finish in [(3,End),(End,3)]:
            Track.native.event_generate("<ButtonPress-1>",x=6,y=Start)
            Track.native.event_generate("<Motion>",x=6,y=Finish,state=256)
            Track.native.event_generate("<ButtonRelease-1>",x=6,y=Finish,state=256)
            assert Rows._Offset==(Rows._Maximum if Finish==End else 0),(Rows._Offset,Rows._Maximum)
        print("PASS native wheel and thumb",Rows._Attribute)
    _Check_List(View._Inspector)
    View._Set_Tab(True)
    # At desktop height all events can fit. Shrink the Inspector to exercise its thumb.
    if View._Inspector._List._Maximum==0:
        assert not View._Inspector._List._Track.IsShown()
    View._Dock("tree",View._Full_Height-267)
    _Check_List(View._Inspector)
    View._Set_Tab(False)
    View._Dock("tree",None)
    _Check_List(View._Tree)
    _Check_List(View._Palette)
    View._Toggle_Templates()
    _Check_List(View._Palette)
    View._Toggle_Templates()
    Window.update_idletasks()
    for Bar in [*View._Workspace_Bars.values(),View._Inspector_Host]:
        X,Y,W,H = Bar._Headers["Divider"]
        _Send(Bar,"<ButtonPress-1>",X+2,Y+2)
        _Send(Bar,"<Motion>",X+24,Y+24,256)
        assert Bar._Guide and Bar._Guide._Widget and Bar.Get()==Bar._Initial
        _Send(Bar,"<Motion>",X+2,Y+2,256)
        assert not Bar._Guide and Bar._Proposed==Bar._Initial
        _Send(Bar,"<Motion>",X+24,Y+24,256)
        Bar._Cancel_Line()
        assert Bar._Guide is None and not Bar._Widget.HasCapture()
    print("PASS Properties wheel, four held divider lines and cancellation")
    Palette = View._Palette._List
    _Send(Palette,"<ButtonPress-1>",45,159)
    _Send(Palette,"<Motion>",370,270,256)
    assert Palette._Drag_Preview._Widget.IsShown()
    Palette._Cancel_Preview()
    assert Palette._Drag_Preview is None and View._Document==Before
    print("PASS GUI.Ghost visible during motion and removed on cancel")
    View._Fields["Name"][0].Set("Unapplied")
    View._Toggle_Columns()
    Window.update_idletasks()
    assert View._Columns and View._Tree._Canvas_Height==View._Inspector._Canvas_Height==View._Full_Height
    assert View._Fields["Name"][0].Get()=="Unapplied"
    Original = View._Explorer_Width,View._Properties_Width
    for Name in ("explorer","right"):
        Bar = View._Workspace_Bars[Name]
        _Send(Bar,"<ButtonPress-1>",2,102)
        _Send(Bar,"<Motion>",-22,102,256)
        assert Bar._Guide
        _Send(Bar,"<ButtonRelease-1>",-22,102,256)
        Window.update()
    assert (View._Explorer_Width,View._Properties_Width)==tuple(Value+24 for Value in Original)
    View._Toggle_Columns()
    Window.update_idletasks()
    assert not View._Columns and View._Inspector_Host
    assert View._Fields["Name"][0].Get()=="Unapplied"
    View._Fields["Name"][0].Set(Frame["name"])
    print("PASS split, independent divider drags, stacking and pending edits")

def _Projects(View):
    Folder = View._Folder
    View._Save(True)
    View._Prompt_Entry.Set("Alpha")
    View._Location_Entry.Set(str(Folder/"My Projects"))
    View._Submit_Location()
    File = Folder/"My Projects/Alpha/Main.py"
    assert View._Path==File and File.is_file(),View._Messages
    View._Find_Project("Update")
    assert View._Results._Active()
    View._Results.Close()
    View._Open_File(File.parent)
    View._Open_File(File)
    assert len(View._Projects)==1
    View._New()
    View._Prompt_Entry.Set("Bravo")
    View._Submit_Location()
    assert len(View._Projects)==2 and View._Path.parent.name=="Bravo"
    View._Open_File(File)
    assert View._Project_Index==0 and len(View._Projects)==2
    View._Project_List()
    View._Close_Project(1,True)
    assert View._Dialog and View._Path==File and len(View._Projects)==1
    View._Close_Dialog()
    View._Export()
    View._Location_Entry.Set(str(Folder/"Builds"))
    with patch.object(type(View._Root),"Download"):
        View._Submit_Location()
        yield from Wait_Export(View)
    assert (Folder/"Builds/Alpha/Main.py").is_file(),View._Messages
    View._Save(True)
    View._Prompt_Entry.Set("Alpha")
    View._Location_Entry.Set(str(File.parent.parent))
    View._Submit_Location()
    assert View._Dialog and Read_Project(File)==View._Document
    View._Close_Dialog()
    if Mode=="WB":
        try:
            View._Require_Destination(Folder.parent,"Outside")
        except ValueError:
            pass
        else:
            raise AssertionError("Web save escaped the workspace")
    print("PASS custom save, export, redundant opens, inactive close and collision protection")

def _Navigation(View):
    Original = deepcopy(View._Document)
    Items = View._Page["nodes"]
    View._Set_Selection([Items[-2]["id"],Items[-1]["id"]])
    View._Copy()
    View._Add_Screen()
    View._Paste()
    assert len(View._Selected)==len(View._Page["nodes"])==2
    View._Cut()
    assert not View._Page["nodes"]
    View._Step()
    assert len(View._Page["nodes"])==2
    View._Navigate(0,"Design")
    Frame = next(Item for Item in View._Page["nodes"] if Item["kind"]=="Frame")
    View._Select(Frame["id"])
    Branch = View._History.Branch(View._Page,View._Selected)
    View._Copy()
    View._Navigate(1,"Design")
    View._Set_Selection([])
    View._Paste()
    assert len(View._History.Branch(View._Page,View._Selected))==len(Branch)
    assert len(View._Selected)==1
    View._Manage_Screen(1,"Rename","Settings")
    View._Navigate(1,"Code")
    assert View._Active_File=="Screens/Settings.py"
    View._Code.Set("# screen edits")
    View._Navigate(0,"Split")
    assert View._Active_File=="Screens/Main.py" and View._Code_Host
    View._Navigate(1)
    assert View._Code_Host and View._Code.Get()=="# screen edits"
    View._Navigate(1,"Design")
    View._Close_Screen(1)
    View._Close_Screen(0)
    assert not View._Board and View._Empty_View
    View._Navigate(1,"Design")
    assert View._Board and View._Page["code"]=="# screen edits"
    View._Manage_Screen(1,"Duplicate")
    assert len(View._Document["screens"])==3
    View._Manage_Screen(2,"Move",0)
    assert View._Screen_Index==0
    View._Manage_Screen(0,"Delete")
    assert len(View._Document["screens"])==2
    View._Step()
    assert len(View._Document["screens"])==3
    View._Step(True)
    View._Set_Selection([])
    View._Delete()
    assert len(View._Document["screens"])==2
    View._Explorer_Term = "Count"
    View._Collapsed_Branches.add("Pages")
    Rows,Paths = View._Visible_Explorer_Rows(View._Project_Rows())
    assert any(Paths[Row[0]]=="Pages/Main/Summary/Count" for Row in Rows)
    View._Explorer_Term = ""
    assert "Pages" in View._Collapsed_Branches
    assert Original["screens"][0]["nodes"]==View._Document["screens"][0]["nodes"]
    print("PASS multi clipboard, nested frame, modes, close/reopen, duplicate, startup, delete, history and search")

def _Build(View):
    Root = View._Root
    def _Exercise():
        try:
            if Mode=="TK":
                _Native(View)
            yield from _Projects(View)
            _Navigation(View)
            assert not Root._Error,Root._Error
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Done.set()
            if Mode=="TK":
                Root.Close()
                Root._App.ExitMainLoop()
    Root.After(900,lambda:Run_Steps(Root,_Exercise()))

with tempfile.TemporaryDirectory(dir=Source_Root/"Temp") as Work:
    Folder = Path(Work)
    if Mode=="WB":
        Root = UI.GUI(Base="WB",Width="100%",Height="100%",Use_Client_Area=True,IP="127.0.0.1",Port=0,HTTPS=False)
        from App.A_Workspace import Workspace
        Root.Page(lambda:_Build(Workspace(Root,Mode,Folder,Browser=False)))
        Server = Root.Serve()
        try:
            with _Browser(Server.url):
                assert Done.wait(60)
        finally:
            Server.stop()
    else:
        Designer.Launch("TK",Folder,Browser=False,On_Build=_Build)
    assert Passed
