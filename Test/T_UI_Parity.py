"""Run once per backend. Exercise the shared controls with the actual event adapters."""

import os
from pathlib import Path
import sys
import threading
import time
import tempfile
import traceback
from unittest.mock import Mock, patch

from T_Launches import Client
import UI

Mode = sys.argv[1]
Ready = []
Themes = []
Root = UI.GUI(Base=Mode,Width=850,Height=580,IP="127.0.0.1",Port=0,HTTPS=False,Theme_Mode="Light",
              On_Ready=lambda Window:Ready.append(Window),On_Theme_Change=lambda Window:Themes.append(Window.Inspect()["Theme"]))
from UI.X_Platform import Toolkit
from UI.X_Shell import Session, Require_Shell
from UI.X_Table_Model import _Fit_Text

Done = threading.Event()
Passed = []

def _Boundaries():
    from UI.X_Explorer import Explorer
    from UI.X_Network import Network
    from UI.X_Properties import _Initial
    assert _Initial("1.5")==1.5 and _Initial("inf")=="inf" and _Initial("12mm")=="12mm"
    from types import SimpleNamespace
    Device = object.__new__(Network)
    Device._GUI = SimpleNamespace(_Network_Control=False)
    Device._Dry_Run = False
    Device._Allow_Apply = True
    Device._Persistent = lambda:True
    Device._Command_Available = lambda Name:True
    Device._Run_Read = Mock(return_value={"Return_Code":0})
    Windows = Device._Windows_Static_Commands({"Name":"Test Adapter"}, "192.0.2.1","255.255.255.0","",["192.0.2.2"])
    Linux = Device._Linux_DHCP_Commands({"Name":"test0","Connection":"Local test"})
    assert Windows[1]["Command"][0]=="netsh" and Linux[0]["Command"][0]=="nmcli"
    if Mode=="WB":
        try:
            Device._Execute_Commands(Windows)
        except PermissionError:
            pass
        else:
            raise AssertionError("Browser writes must require Network_Control")
        Device._Run_Read.assert_not_called()
    Device._GUI._Network_Control = True
    assert Device._Execute_Commands(Linux)["Success"] and Device._Run_Read.call_count==2
    Device._Dry_Run = True
    try:
        Device._Execute_Commands(Windows)
    except PermissionError:
        pass
    else:
        raise AssertionError("Dry runs must never execute")
    assert Device._Run_Read.call_count==2
    Handler = Mock()
    Worker = object.__new__(Network)
    for Window in (None,object()):
        Worker._Widget = Window
        assert not Worker._Thread_Done({"Widget":object()},Handler)
    Handler.assert_not_called()
    with tempfile.TemporaryDirectory(dir="Temp") as Folder:
        Base = Path(Folder).resolve()
        Inside,Outside = Base/"inside",Base/"outside"
        Inside.mkdir()
        Outside.mkdir()
        if Mode=="TK":
            Root.Storage_Path(str(Base))
            Root.Session_Set("Example",1)
            assert Root.Storage_Clear() and not Root.Session_Has("Example") and Outside.is_dir()
        Files = object.__new__(Explorer)
        Files._Root_Path = str(Inside)
        Files._Root_Locked = True
        assert Files._Path_Allowed(Inside) and not Files._Can_Change(Inside)
        assert not Files._Can_Paste_Source(Outside,Inside/"copy")
        assert not Files._Can_Paste_Source(Inside/"file",Outside/"copy")
        if os.name!="nt":
            Link = Inside/"link"
            Link.symlink_to(Outside,target_is_directory=True)
            assert not Files._Path_Allowed(Link/"test")
            assert not Files._Can_Paste_Source(Link,Inside/"copy")
            assert not Files._Can_Paste_Source(Inside/"file",Link/"copy")

def _Spawn_Failure():
    Require_Shell(Path(sys.executable))
    Target = "winpty.PtyProcess.spawn" if os.name=="nt" else "ptyprocess.PtyProcessUnicode.spawn"
    with patch(Target) as Spawn, patch("UI.X_Shell.Thread.start",side_effect=RuntimeError("reader failed")):
        try:
            Session("Python").Start()
        except RuntimeError as Error:
            assert str(Error)=="reader failed"
        else:
            raise AssertionError("Reader failure was suppressed")
        Spawn.return_value.close.assert_called_once_with(force=True)

def _Input(View):
    Calls = []
    def _Record(Event):
        Calls.append(Event.event.kind)
    View.Bind(On_Key=_Record,On_Click=_Record,On_Drag=_Record,On_Mouse_Wheel=_Record)
    Widget = View.Widget()
    Connection = Mock()
    Connection._Screen.history.top = range(20)
    Connection._Screen.lines = 8
    Connection._Screen.columns = 32
    View._Attach(Connection)
    for Number in range(1,13):
        Widget._emit(Toolkit.EVT_KEY_DOWN,key=Toolkit._keys["F"+str(Number)])
    Widget._emit(Toolkit.EVT_KEY_DOWN,key=Toolkit.WXK_NUMPAD_ENTER)
    Widget._emit(Toolkit.EVT_KEY_DOWN,key=65,char="a")
    Writes = [Call.args[0] for Call in Connection.Write.call_args_list]
    assert Writes[0]=="\x1bOP" and Writes[-3:]==["\x1b[24~","\r","a"],Writes
    assert Calls.count(Toolkit.EVT_KEY_DOWN)==14
    Widget._emit(Toolkit.EVT_MOTION,state=256,x=20,y=15)
    assert View._Selection is None
    Widget._emit(Toolkit.EVT_LEFT_DOWN,state=256,x=9,y=6)
    Widget._emit(Toolkit.EVT_MOTION,state=256,x=60,y=15)
    assert View._Selection and View._Selection[0]==0
    for Delta in (0,30,30,30,30):
        Widget._emit(Toolkit.EVT_MOUSEWHEEL,delta=Delta)
    assert View._Scroll_Offset==3 and Calls.count(Toolkit.EVT_MOUSEWHEEL)==5,Calls
    assert Toolkit.EVT_LEFT_DOWN in Calls and Toolkit.EVT_MOTION in Calls
    for Command in ("x\ny","x\ry"):
        try:
            View.Send(Command)
        except ValueError:
            continue
        raise AssertionError("A multi-line command was accepted")
    View.Send("test")
    assert Connection.Write.call_count==15 and Connection.Write.call_args.args==("test\r",)
    assert View._Origin is None and View._Scroll_Offset==0
    View._Owned = True
    Generation = View._Generation
    Replacement = Mock()
    View._Attach(Replacement)
    View._Poll(Generation)
    Connection.Stop.assert_called_once()
    Replacement.Poll.assert_not_called()
    View.Delete()
    Replacement.Stop.assert_not_called()

def _Resize_Log():
    Log = UI.Log(Root,Left=430,Top=65,Width=380,Height=205).Create()
    Event = Mock()
    Event.GetX.return_value = 100
    assert Log._Column_Resize_Start(0,Event)
    Initial = Log._Column_Resize_Start_Width
    for Position in (106,122,136):
        Event.GetX.return_value = Position
        assert Log._Column_Resize_Motion(Event)
    Event.GetX.return_value = 145
    if Mode=="TK":
        Log._Column_Resize_Motion(Event)
    Log._Canvas_Release(Event)
    assert not Log._Column_Resize_Active and not getattr(Log,"_Resize_Paint",None)
    assert Log._Column_Data(0)["Width"]==str(Initial+45)+"px"

def _Check_Controls():
    assert Ready and Ready[0] is UI.GUI._Instance
    Plain = UI.Entry(Root,Left=10,Top=10,Width=180,Value="Olá 🌳").Create()
    Fixed = UI.Entry(Root,Left=200,Top=10,Width=180,Background="#FFFFFF",Value="fixed").Create()
    Token = UI.Label(Root,Left=400,Top=10,Width=140,Theme_Tokens={"Foreground":"Primary"}).Create()
    Root.Set_Theme("Dark")
    assert Plain.Get()=="Olá 🌳" and Fixed._Background=="#FFFFFF" and Token._Foreground==Root.Theme.Primary
    Root.Set_Theme("Light")
    assert Plain.Get()=="Olá 🌳" and Themes[-2:]==["Dark","Light"],Themes
    Received = []
    Plain._Frame.Bind(Toolkit.EVT_TEXT_ENTER,lambda Event:Received.append(Event.GetEventObject()))
    for Key in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
        Toolkit.Dispatch_Text_Enter(Plain._Input,Key)
    assert Received==[Plain._Input,Plain._Input],Received
    yield
    Plain._Input._emit(Toolkit.EVT_SET_FOCUS)
    assert Root._Last_Editor() is Plain
    Plain.Config(Keyboard="Full")
    Plain._Input._emit(Toolkit.EVT_LEFT_UP)
    Plain.Delete()
    Sheet = UI.Table(Root,Left=10,Top=65,Width=410,Height=210,Rows=6,Columns=5).Create()
    _Resize_Log()
    Sheet.Merge(0,0,0,2)
    Sheet.Select_Range(0,1)
    assert Sheet.Selected_Ranges()==[(0,0,0,2)]
    Sheet._Pointer_Begin(-1,1)
    Sheet._Pointer_Begin(-1,3,Control=True)
    assert Sheet.Selected_Ranges()==[(0,1,5,1),(0,3,5,3)],Sheet.Selected_Ranges()
    Sheet.Clear_Selection()
    assert not Sheet.Selected() and Sheet._Pointer is None and Sheet._Select_Start is None
    Sheet._Pointer_Begin(2,2)
    Sheet._Pointer_Begin(4,3,Shift=True)
    assert Sheet.Selected_Ranges()==[(2,2,4,3)]
    assert _Fit_Text("12345","Ellipsis",4,len)=="123…" and _Fit_Text("12345","Indicator",4,len)=="###"
    Sheet.Set("keep",2,2)
    Sheet.Select_Range(2,2)
    Sheet._On_Copy = lambda Event:Sheet.Clear_Selection()
    with patch.object(Sheet,"_Write_Clipboard",return_value=True):
        assert Sheet.Copy_Selected()=="keep" and not Sheet.Selected()
    Sheet.Config(Cell_Text_Mode="Ellipsis")
    Result = Sheet.Set_Range_Async([["ready"]],Row=3,Column=1)
    Terminal = UI.Terminal(Root,Left=10,Top=290,Width=720,Height=240,Shell="Python")
    Terminal.Create()
    _Input(Terminal)
    Terminal = UI.Terminal(Root,Left=10,Top=290,Width=720,Height=240,Shell="Python")
    Terminal.Create()
    with patch.dict(os.environ,GLUONIX_ALLOW_TERMINAL="1"):
        Terminal.Start()
    Session_View = Terminal._Session
    Child = Session_View._Process
    Terminal.Send("print(13829+7,flush=True);exit()")
    while not Result.done() or Session_View._Process is not None:
        yield
    assert Result.result() and Sheet.Get(3,1)=="ready"
    assert "13836" in Session_View.Lines(),Session_View.Lines()
    assert not Child.isalive()
    Columns = Session_View._Screen.columns
    First = Columns*Session_View.Lines().index("13836")
    Terminal._Selection = First+4,First
    with patch.object(Toolkit,"TheClipboard") as Clipboard:
        Clipboard.Open.return_value = False
        assert Terminal.Copy()=="13836"
    if Mode=="WB":
        assert not Toolkit.GetApp().errors,Toolkit.GetApp().errors
    Terminal.Stop()
    Terminal.Stop()
    assert not getattr(Root,"_Last_Editor",None) or Root._Last_Editor() is not Plain
    assert not Root._Error,Root._Error

def _Page():
    Steps = _Check_Controls()
    Deadline = time.monotonic()+30
    def _Continue():
        try:
            next(Steps)
            assert time.monotonic()<Deadline,"Completion timed out"
            Root.After(45,_Continue)
            return
        except StopIteration:
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        Done.set()
        if Mode=="TK":
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(250,_Continue)

_Boundaries()
_Spawn_Failure()
Root.Page(_Page)
if Mode=="TK":
    Root.Start()
else:
    Server = Root.Serve()
    try:
        with Client(Server.url,Drain=True):
            assert Done.wait(45)
    finally:
        Server.stop()
assert Passed
print("PASS",Mode,"themes, input, table, shell ownership and final PTY output")
