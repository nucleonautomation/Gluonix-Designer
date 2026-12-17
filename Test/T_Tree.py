"""Exercise tree state and native hover. WB runs with T_Tree.cjs."""

import sys
import traceback
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import UI

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode, Width=520, Height=300, Use_Client_Area=True, Port=0, IP="127.0.0.1",
              HTTPS=False, Error_Log=False, Background="#F1F4FA", Title="Tree checks")
Passed = []

def _Empty(Tree):
    Data = Tree.Export(Fire=False)
    assert not any(Data[Key] for Key in ("Root","Nodes","Selected","Expanded","Focused"))
    assert not Tree.Current() and not Tree.Selected() and not Tree.Get_Selected()
    assert not Tree._Canvas_Row_Map and Tree._Hover_ID is None
    assert Tree._Scroll_X==Tree._Scroll_Y==0 and Tree._Scroll_Drag is None
    assert not Tree._Image_Refs and not Tree._Canvas_Node_List()
    assert Tree._Canvas_Row_At_Position(80,20) is None

def _Check(Tree):
    Tree.Tag("Folder", Foreground="#3460AB")
    for Method in (Tree.RemoveAll, Tree.Remove_All, Tree.Clear):
        for Index in range(12):
            Parent = Tree.Add("Folder", ID=str(Index), Tag="Folder", Push=False)
            Leaf = Tree.Add("Page", Parent=Parent, Tooltip="Open page", Push=False)
            Tree.Add("Text", Parent=Leaf, Push=False)
        Tree.Expand_All()
        Tree.Select(["0","1",Leaf])
        Tree.Collapse("1")
        Tree._Ensure_Layout()
        Tree._Scroll_To(Y=65)
        assert Tree._Scroll_Y>0
        Tree._Hover_ID = Leaf
        Before = Tree.Export(Fire=False)
        Tree.History_Clear()
        Method()
        _Empty(Tree)
        Method()
        assert Tree.Undo()
        After = Tree.Export(Fire=False)
        assert set(Before.pop("Expanded"))==set(After.pop("Expanded"))
        assert Before==After
        assert Tree.Get_All(Leaf)["tooltip"]=="Open page"
        assert Tree.Redo()
        _Empty(Tree)
        assert "Folder" in Tree.Export(Fire=False)["Tags"]
    Tree.History_Clear()
    Tree.Add("Temporary", Push=False)
    Tree.RemoveAll(Push=False)
    assert not Tree.Undo()
    assert Tree.Import({"Data":{"p":{"Name":"Old","Tooltip":"Legacy hint"},"c":{"Name":"Nested","Parent":"p"}},
                        "Children":{"":["p"],"p":["c"]}})
    assert Tree.Get_All("p")["tooltip"]=="Legacy hint"
    Tree.Edit(ID="p",Tooltip="New hint")
    assert Tree.Get_All("p")["tooltip"]=="New hint"
    Tree.Edit(ID="p",Tooltip=False)
    assert "tooltip" not in Tree.Get_All("p")
    Tree.RemoveAll()
    _Empty(Tree)

def _Build():
    from UI.X_Platform import Toolkit
    Tree = UI.Tree(Root, Left=16, Top=16, Width=488, Height=204, Multi_Select=True, Row_Padding=5,
                   Node_Tooltip=True, Tooltip_Delay=0.12, Tooltip_Max_Width=230).Create()
    def _Finish():
        Root.Close()
        Root._App.ExitMainLoop()
    def _Fill(Event=None):
        Parent = Tree.Add("Documents", ID="0", Tooltip="Browse project files")
        Tree.Add("Notes", ID="child", Parent=Parent, Description="Today")
        Tree.Add("Archive", ID="other", Tooltip="")
        Tree.Add("Release notes", ID="long", Tooltip="Details\n"*500)
        Tree.Expand(Parent)
        Area = Tree._Ensure_Layout()
        Centers = [16+Area["Y"]+Row["Top"]+Row["Height"]//2 for Row in Tree._Canvas_Row_Map.values()]
        print("ROWS", *Centers, flush=True)
    def _Clear(Event=None):
        Tree.RemoveAll()
        _Empty(Tree)
        print("EMPTY", flush=True)
    def _Monitor():
        Manager = Root._Tooltip_Manager
        Text = Manager._Label.GetLabel() if Manager._Label else "-"
        if Text.endswith("…"):
            Box = Manager._Window.GetScreenRect()
            assert 0<=Box.x and Box.x+Box.width<=520 and 0<=Box.y and Box.y+Box.height<=300
            Text = "Wrapped"
        if not Last or Text!=Last[-1]:
            print("TIP",repr(Text),flush=True)
            Last.append(Text)
        if Root._Error:
            print("ERROR",Root._Error,flush=True)
            return
        Root.After(35,_Monitor)
    def _Native():
        Widget = Tree.Widget()
        Native = Widget.native
        Manager = Root._Tooltip_Manager
        Position = [Toolkit.Point(0,0)]
        def _Move(ID):
            Item = Tree._Canvas_Row_Map[ID]
            Y = Tree._Ensure_Layout()["Y"]+Item["Top"]+Item["Height"]//2
            Position[0] = Widget.ClientToScreen(120,Y)
            Native.event_generate("<Motion>", x=120, y=Y)
        def _Steps():
            _Move("0")
            yield
            assert Manager._Label.GetLabel()=="Browse project files"
            assert Manager._Window.IsShownOnScreen()
            _Move("child")
            yield
            assert Manager._Label.GetLabel()=="Notes\nToday"
            _Move("other")
            yield
            assert Manager._Window is None
            _Move("long")
            yield
            assert Manager._Label.GetLabel().endswith("…"), (Manager._Label.GetBestSize(), Manager._Window.GetSize())
            _Move("child")
            assert Manager._Timer
            _Clear()
            yield
            assert Manager._Window is None and Manager._Timer is None
            _Fill()
            _Move("0")
            yield
            assert Manager._Window
            _Clear()
            assert Manager._Window is None
            assert not Root._Error, Root._Error
        Steps = _Steps()
        def _Next():
            try:
                next(Steps)
                Root.After(240,_Next)
            except StopIteration:
                Pointer.stop()
                Active.stop()
                Passed.append(True)
                print("PASS Tree native")
                _Finish()
            except Exception:
                Pointer.stop()
                Active.stop()
                traceback.print_exc()
                _Finish()
        Pointer = patch.object(Toolkit,"GetMousePosition",lambda:Position[0])
        Active = patch.object(Widget.GetTopLevelParent(),"IsActive",return_value=True)
        Pointer.start()
        Active.start()
        _Next()
    Last = []
    UI.Button(Root,Left=16,Top=236,Width=140,Height=42,Value="Clear").Create().Bind(On_Click=_Clear)
    UI.Button(Root,Left=172,Top=236,Width=140,Height=42,Value="Refill").Create().Bind(On_Click=_Fill)
    UI.Label(Root,Left=328,Top=236,Width=176,Height=42,Value="Hover over a row",Tooltip="Label hint",Tooltip_Delay=0.12).Create()
    def _Run():
        try:
            _Check(Tree)
            assert not Root._Error,Root._Error
            print("PASS Tree state",flush=True)
            if Mode=="WB":
                _Monitor()
                return
            _Fill()
            _Native()
        except Exception:
            traceback.print_exc()
            if Mode=="TK":
                _Finish()
    Root.After(450,_Run)

Root.Page(_Build)
if Mode=="TK":
    Root.Start()
    assert Passed
else:
    Server = Root.Serve()
    print(Server.url,flush=True)
    Server.join()
