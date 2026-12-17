"""Run the trusted local 7.7 examples from Temp. Never execute user imports on discovery."""

import hashlib
import sqlite3
import subprocess
import shutil
import sys
import tempfile
import time
import threading
import traceback
from types import SimpleNamespace
from contextlib import ExitStack, closing, contextmanager
from pathlib import Path

from T_Launches import Source_Root
from Lib.L_Legacy import Convert_Legacy, Inspect_Legacy
from Lib.L_Preview import Preview
from Lib.L_Project import Read_Project

Examples = Source_Root / "Temp/archive-7.7/Examples"
Counts = dict(Animation=4, Covision=56, Editor=5, Flowchart=3, Game=17, Github=96, Login=13, Menu=1, Player=10, Slider=4)
Probe = """
def On_Ready(Root):
    from types import SimpleNamespace
    Name = EXAMPLE_NAME
    Main = Root.Main
    def _Fire(Item, Key="On_Click", Event=None):
        return Item.Control._Bind_Input[Key](Event)
    def _Check():
        if Name == "Login":
            _Fire(Main.Login.Trigger)
            _Fire(Main.Login.User.Value, "On_Focus_In")
        if Name == "Covision":
            assert Main.Panel.Language.Select1.Get() == "English"
            _Fire(Main.Panel.Language.Image_Lite1)
        if Name == "Game":
            _Fire(Main.Setup.Run)
        if Name == "Menu":
            _Fire(Main.L)
        if Name == "Flowchart":
            assert len(Main.Canvas.Nodes()) == len(Main.Canvas.Edges()) == 3
            for ID, Node in Main.Canvas.Nodes().items():
                Main.Canvas.Control._Fire("Node_Right_Click", ID=int(ID), Node=Node)
                Menu = Main.Canvas._Legacy_Menu
                assert len(Menu._Layout) == 3, Menu._Layout
                assert ("Source only" in Menu._Layout) == (Node["Type"] == "Source")
                Menu.Close()
            _Fire(Main.Add)
            assert len(Main.Canvas.Nodes()) == 4
        if Name == "Slider":
            Main.Main.Entry.Set("42")
            _Fire(Main.Main.Entry, "On_Key_Release")
            assert int(Scale.Get()) == 42
            _Fire(Main.Main.Bar, Event=SimpleNamespace(x=160))
            assert int(Main.Main.Entry.Get()) == 50
            _Fire(Main.Main.Frame, Event=SimpleNamespace(x=10))
            _Fire(Main.Main.Frame, "On_Drag", SimpleNamespace(x=38))
            assert int(Main.Main.Entry.Get()) == 60
        if Name == "Github":
            _Fire(Main.Header.File_Menu)
            assert Main.File_Menu.Config_Get("Display")["Display"]
            _Fire(Main.Header.Edit_Menu, "On_Hover_In")
            assert Main.Edit_Menu.Config_Get("Display")["Display"]
            _Fire(Main.Main.Cover)
            assert not Main.Edit_Menu.Config_Get("Display")["Display"]
        if Name == "Editor":
            assert Main.Canvas.Shapes()[0]["Type"] == "Rectangle"
            for Kind in Shapes:
                Main.Choice.Control._Handle_Change(Kind)
                assert Main.Canvas.Shapes()[0]["Type"] == Kind
                Field = next(Item.Value for Item in Options if Item.Label.Get() == "Thickness")
                Field.Set("5")
                Field._Bind_Input["On_Key_Release"](SimpleNamespace(key="5"))
                assert Main.Canvas.Shapes()[0]["Thickness"] == 5
        if Name in ("Player", "Video"):
            _Fire(Control.Volume)
            assert Player.Mute()
            _Fire(Control.Volume_Bar, Event=SimpleNamespace(x=10))
            assert Control.Volume_Bar.Get() < 80
            _Fire(Control.Play)
            if Name == "Video":
                assert Player.Playing() and Player.Length() > 1500
                _Fire(Control.Progress_Bar, Event=SimpleNamespace(x=150))
                assert 1200 <= Player.Time_Get() <= 1300
                _Fire(Control.Progress_Bar, "On_Drag", SimpleNamespace(x=300))
                assert 2450 <= Player.Time_Get() <= 2550
            else:
                assert not Player.Playing() and Player._Notice.Config_Get("Display")["Display"]
        Root.After(4500 if Name == "Animation" else 1400 if Name == "Game" else 750, _Finish)
    def _Finish():
        if Name == "Animation":
            assert all(Item.Config_Get("Display")["Display"] for Item in Main.Children.values())
        if Name == "Login":
            assert Main.Login.Position()[1] == -50, Main.Login.Position()
        if Name == "Game":
            assert Time >= 1
        if Name == "Video":
            assert Player.Time_Get() > 2550 and not Seeking_Event.is_set()
            _Fire(Control.Play)
            assert not Player.Playing()
            _Fire(Control.Play)
            assert Player.Playing()
            Player.Stop()
        assert not Root.Root._Error, Root.Root._Error[-5:]
        print("VERIFIED", flush=True)
    Root.After(400, _Check)
"""

@contextmanager
def _Browser(URL):
    with subprocess.Popen(["node", str(Path(__file__).with_suffix(".cjs")), URL], stdin=subprocess.PIPE) as Browser:
        try:
            yield
        finally:
            Browser.stdin.close()
            try:
                assert Browser.wait(timeout=20) == 0
            except subprocess.TimeoutExpired:
                Browser.kill()
                raise

def _Video(Work):
    import cv2
    import numpy
    Source = Path(Work) / "Video_Source"
    shutil.copytree(Examples / "Player", Source)
    Writer = cv2.VideoWriter(str(Source / "Video.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 20, (320, 180))
    assert Writer.isOpened()
    try:
        for Index in range(100):
            Frame = numpy.full((180, 320, 3), (58, 35, 23), dtype=numpy.uint8)
            cv2.circle(Frame, (12 + Index * 3, 90), 10, (174, 223, 74), -1)
            Writer.write(Frame)
    finally:
        Writer.release()
    return Source

def _Verify(File, Name, Mode):
    Document = Read_Project(File)
    assert len(Document["screens"][0]["nodes"]) == Counts.get(Name, 10)
    assert "def On_Start(" in Document["code"], Document["migration"]
    assert not any(Item["name"] == "Legacy_Source.py" for Item in Document["scripts"])
    Document["code"] += Probe.replace("EXAMPLE_NAME", repr(Name))
    Runner = Preview(False)
    try:
        Runner.Start(Document, File, File.parent, Mode)
        Ready = False
        with ExitStack() as Stack:
            Limit = time.monotonic() + 21
            while time.monotonic() < Limit:
                for Line in Runner.Drain():
                    if Line.startswith("Listening at "):
                        Stack.enter_context(_Browser(Line.split()[-1]))
                    elif Line == "Application ready (" + Mode + ")":
                        Ready = True
                    elif Line == "VERIFIED":
                        assert Ready
                        return
                    else:
                        print(Line, flush=True)
                        if "Traceback" in Line or "Error:" in Line:
                            time.sleep(0.3)
                            raise AssertionError(list(Runner.Drain())[-12:])
                assert Runner.Running()
                time.sleep(0.05)
            raise TimeoutError(Name)
    finally:
        Runner.Dispose()

def _Hashes():
    return {File:hashlib.sha256(File.read_bytes()).digest() for File in Examples.rglob("*") if File.is_file()}

def _Designer(Mode, Folder):
    import Designer
    import UI
    Done, Results = threading.Event(), []
    def _Build(View):
        Names = iter(Counts)
        def _Next():
            try:
                Name = next(Names, None)
                if Name:
                    View._Import_Legacy(Inspect_Legacy(Examples / Name))
                    View._Root.After(200, lambda: _Import(Name))
                    return
                assert not View._Root._Error, View._Root._Error[-5:]
                Results.append(True)
            except Exception:
                traceback.print_exc()
            _Finish()
        def _Finish():
            Done.set()
            if Mode == "TK":
                View._Root.Close()
                View._Root._App.ExitMainLoop()
        def _Import(Name):
            try:
                View._Dialog._Hit(SimpleNamespace(x=356, y=288))[1]()
                assert View._Path.is_file() and View._Path.parent.parent == Folder
                assert len(View._Items) == Counts[Name], (Name, len(View._Items))
                assert Read_Project(View._Path) == View._Document
                assert "def On_Start(" in View._Document["code"]
                print("OPEN", Name, Mode, len(View._Items), flush=True)
                View._Root.After(200, _Next)
            except Exception:
                traceback.print_exc()
                _Finish()
        View._Root.After(450, _Next)
    if Mode == "WB":
        Root = UI.GUI(Base=Mode, Width="100%", Height="100%", IP="127.0.0.1", Port=0, HTTPS=False, Use_Client_Area=True)
        from App.A_Workspace import Workspace
        Root.Page(lambda: _Build(Workspace(Root, Mode, Folder, Browser=False)))
        Server = Root.Serve()
        try:
            with _Browser(Server.url):
                assert Done.wait(100)
        finally:
            Server.stop()
    else:
        Designer.Launch("TK", Folder, Browser=False, On_Build=_Build)
    assert Results

def _Run(Mode, Names):
    Errors = []
    Before = _Hashes()
    with tempfile.TemporaryDirectory(dir=Source_Root / "Temp") as Work:
        if "Designer" in Names:
            _Designer(Mode, Path(Work))
        for Name in Names:
            if Name == "Designer":
                continue
            print("Checking", Name, Mode, flush=True)
            Source = _Video(Work) if Name == 'Video' else Examples / Name
            Database = Source / "Nucleon/Data/NGD.dll"
            with closing(sqlite3.connect(Database.as_uri() + "?mode=ro&immutable=1", uri=True)) as Connection:
                assert Connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            File = Convert_Legacy(Source, Path(Work) / Name)
            try:
                _Verify(File, Name, Mode)
                print("PASS", Name, Mode, flush=True)
            except Exception as Error:
                print("FAIL", Name, Mode, repr(Error), flush=True)
                Errors.append(Name)
    assert Before == _Hashes()
    assert not Errors, Errors

if __name__ == "__main__":
    _Run(sys.argv[1], sys.argv[2:] or ['Designer', *Counts, 'Video'])
