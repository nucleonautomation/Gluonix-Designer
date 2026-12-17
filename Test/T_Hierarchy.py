"""Verify the same nested project, handler dispatch and named UI controls on each backend."""

import sys
import tempfile
import traceback
from pathlib import Path
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
from T_Launches import Client
import UI
from Lib.L_Project import Create_Project, Create_Widget, History, Read_Project, Save_Project
from Lib.L_Runtime import Application

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode, Width=644, Height=364, IP="127.0.0.1", Port=0, HTTPS=False, Error_Log=False)
Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)
Folder = Path(tempfile.mkdtemp(dir=Temporary))
Passed = []

def _Verify():
    Document = Read_Project(Source_Root / "Program/Camera_Panels/Main.py")
    App = Application(Root, Document, Folder, Folder / "main.py")
    First, Second = App.Main.Camera_1, App.Main.Camera_2
    assert App.Main.Parent is App and App.Children["Main"] is App.Main
    assert First.Start.Parent is First and First.Start.Root is App
    assert First.Start.Name == "Start" and First.Start.Path == "Root.Main.Camera_1.Start"
    assert Second.Status is Second.Children["Status"] and Second.Status is not First.Status
    assert "Status" not in App.Widgets
    Second.Start.Control._Bind_Input["On_Click"](None)
    assert First.Status.Get() == "Stopped" and Second.Status.Get() == "Running"
    Second.Stop.Control._Bind_Input["On_Click"](None)
    assert Second.Status.Get() == "Stopped"
    First.Start.Control._Bind_Input["On_Click"](None)
    assert First.Status.Get() == "Running" and Second.Status.Get() == "Stopped"
    Received = []
    Second.Stop.Bind(On_Click=lambda Root, Widget, Event: Received.append((Root, Widget, Event)))
    Second.Stop.Control._Bind_Input["On_Click"]("event")
    assert Received == [(App, Second.Stop, "event")]
    Second.Stop.Bind(On_Click=lambda Event: Received.append(Event))
    Second.Stop.Control._Bind_Input["On_Click"]("direct")
    assert Received[-1] == "direct"
    Second.Config(Name="East")
    assert App.Main.East.Status.Path == "Root.Main.East.Status"
    assert not hasattr(App.Main, "Camera_2")
    assert App.After and App.Close
    for Page in App.Pages.values():
        Page.Delete()
    Old = Create_Project()
    Page = Old["screens"][0]
    Page["nodes"] = [Create_Widget("Frame", "Group", 0, 0), Create_Widget("Button", "Press", 4, 4, Parent="Group")]
    for Node in [Page, *Page["nodes"]]:
        Node.pop("id")
    Page["nodes"][1]["events"]["On_Click"] = "press"
    Old["code"] = "def press(app, event):\n    app.state['value'] = app.Press.Get()[0]\n"
    Model = History(Old)
    Model.Paste(Page, Model.Branch(Page, [Page["nodes"][0]["id"]]))
    Save_Project(Old, Folder / "legacy.gluonix")
    App = Application(Root, Read_Project(Folder / "legacy.gluonix"), Folder, Folder / "main.py")
    App.Main.Group_1.Press.Control._Bind_Input["On_Click"](None)
    assert App.state["value"] == "Button" and App.Press is App.Main.Group.Press.Control
    App.Main.Control.Delete()
    Left = UI.Frame(Root, Name="Left_Panel").Create()
    Right = UI.Frame(Root, Name="Right_Panel").Create()
    for Panel in (Left, Right):
        UI.Entry(Panel, Name="Search").Create()
    assert Left.Search.Parent is Left and Right.Search.Parent is Right
    assert Left.Search.Root is Root and Left.Children["Search"] is Left.Search
    Left.Search.Config(Name="Query")
    assert Left.Query.Path == "Root.Left_Panel.Query" and not hasattr(Left, "Search")
    assert Right.Search.Path == "Root.Right_Panel.Search"
    Other = UI.Entry(Right, Name="Other").Create()
    with patch.object(Other._GUI, "Error") as Error:
        Other.Config(Name="Search")
        Error.assert_called_once()
    assert Right.Other is Other and Other.Name == "Other" and Right.Search is not Other
    Left.Delete()
    Right.Delete()
    assert not Root._Error, Root._Error[-3:]
    Passed.append(True)
    print("PASS", Mode, "hierarchy, shared handlers, legacy aliases and direct UI")

def _Run():
    try:
        _Verify()
    except Exception:
        traceback.print_exc()
    finally:
        if Mode == "TK":
            Root.After(100, Root.Close)

Root.Page(_Run)
if Mode == "WB":
    Server = Root.Serve()
    try:
        with Client(Server.url):
            pass
    finally:
        Server.stop()
else:
    Root.Start()
assert Passed

