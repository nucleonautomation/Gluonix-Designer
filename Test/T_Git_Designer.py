"""Full Designer Git integration in an isolated Docker fixture."""

import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback
from unittest.mock import patch

from T_Launches import Client, Source_Root
import Designer
import UI
from UI.X_Platform import Select

Select(sys.argv[1])
from T_Git_Sandbox import Fixture, Require_Sandbox

Require_Sandbox()

Mode = sys.argv[1]
if Mode=="TK" and sys.platform=="win32" and os.environ.get("GLUONIX_TEST_MTA")=="1":
    # Tk 9 on Server Core otherwise tries to use the missing taskbar COM object.
    import ctypes
    ctypes.windll.ole32.CoInitializeEx(None,0)
Done = threading.Event()
Passed = []

def _Exercise(View):
    Root = View._Root
    Deadline = time.monotonic()+340
    def _Finish():
        View._Close_Shells()
        Done.set()
        if Mode=="TK":
            Root.Close()
            Root._App.ExitMainLoop()
    def _Tick():
        try:
            next(Steps)
            assert time.monotonic()<Deadline,(Steps.gi_frame.f_lineno,View._Messages[-3:],View._Terminal_Lines)
            Root.After(125,_Tick)
        except StopIteration:
            Passed.append(True)
            _Finish()
        except Exception:
            traceback.print_exc()
            _Finish()
    def _Idle():
        while View._Git_Busy:
            yield
        assert not View._Git_Message,View._Git_Message
        yield
    def _Steps():
        View._Git_Tab("Graph")
        yield from _Idle()
        assert len(View._Git_Graph)==7
        Row = View._Git_Graph[1]
        View._Git_Details(Row)
        yield from _Idle()
        Record,Files,Before = View._Git_Selected[1]
        assert Files[0][:2]==["1","1"]
        View._Git_Patch(Files[0][2],"Commit",Row["commit"],Before)
        yield from _Idle()
        assert len([Line for Line in View._Git_Diff[1] if Line[0]=="-"])==1
        View._Git_Tab("Stashes")
        yield from _Idle()
        assert len(View._Git_Stashes)==1
        View._Git_Tab("Changes")
        yield from _Idle()
        Note = File.parent/"Workspace notes.txt"
        Note.write_text("Changed by Designer test",encoding="utf-8")
        View._Git()
        yield from _Idle()
        assert View._Git_State["files"]==[(" M",Note.name)]
        View._Git_Stage(Note.name,"Changes")
        yield from _Idle()
        assert View._Git_State["files"]==[("M ",Note.name)]
        View._Git_Stage(Note.name,"Staged")
        yield from _Idle()
        View._Git_Stage(Note.name,"Changes")
        yield from _Idle()
        View._Git_Drafts[File] = "Save the layout\\n\\nTwo lines"
        View._Git_Commit()
        for Index in range(4):
            yield
        assert View._Dialog and View._Dialog._Hits
        View._Dialog._Hits[-1][1]()
        yield from _Idle()
        assert View._Repository.Run("log","-1","--format=%B").strip()=="Save the layout\\n\\nTwo lines"
        assert not View._Git_State["files"]
        View._Git_Write(["switch","-c","test-branch"])
        yield from _Idle()
        assert "test-branch" in View._Git_State["branch"]
        View._Git_Write(["switch","--","main"])
        yield from _Idle()
        Run = Repo.Run
        Run("switch","-c","resolve-test")
        Note.write_text("Incoming\n",encoding="utf-8")
        Run("commit","-am","Incoming edit")
        Run("switch","main")
        Note.write_text("Local\n",encoding="utf-8")
        Run("commit","-am","Local edit")
        View._Git_Write(["merge","--no-edit","resolve-test"])
        while View._Git_Busy:
            yield
        assert View._Git_State["files"]==[("UU",Note.name)],View._Git_State
        View._Git_Message = ""
        View._Git_Resolve(Note.name)
        yield from _Idle()
        for Index in range(4):
            yield
        Buttons = View._Dialog._Hits
        Buttons[2][1]()
        yield
        Buttons[-1][1]()
        yield from _Idle()
        assert Note.read_text()=="Local\nIncoming\n",Note.read_text()
        View._Git_Write(["merge","--continue"])
        yield from _Idle()
        with patch.dict(os.environ,GLUONIX_ALLOW_TERMINAL="1"):
            with patch.object(View,"_Menu") as Menu:
                View._Git_Suggest()
                Menu.call_args.args[1][0][2]()
            yield
            View._Terminal_Send("")
            View._Terminal_Send("git branch --show-current")
            while "main" not in [Line.strip() for Line in View._Active_Shell()._Shell.Lines()]:
                yield
            View._Stop_Terminal()
        View._Git_Tab("Output")
        assert View._Repository._Output
        View._Git_Actions()
        yield
        View._Close_Dialog()
        View._Studio()
        yield
        View._Close_Dialog()
        with patch("shutil.which",return_value=None):
            View._Git()
            assert "unavailable" in View._Git_Message and View._Git_State is None
        assert not Root._Error,Root._Error
        print("PASS",Mode,"graph, details, diff, stashes, index, multiline commit, branch switching, conflict editor, terminal Git, output, missing Git")
    Steps = _Steps()
    Root.After(600,_Tick)

Temporary = Source_Root/"Temp"
Temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=Temporary) as Work:
    Folder = Path(Work)
    File,Repo = Fixture(Folder)
    if Mode=="TK":
        Designer.Launch(Mode,Folder,File_Path=File,Browser=False,On_Build=_Exercise)
    else:
        Root = UI.GUI(Base="WB",Width="100%",Height="100%",Use_Client_Area=True,IP="127.0.0.1",Port=0,HTTPS=False)
        from App.A_Workspace import Workspace
        Root.Page(lambda:_Exercise(Workspace(Root,Mode,Folder,File,Browser=False)))
        Server = Root.Serve()
        try:
            with Client(Server.url,Drain=True):
                assert Done.wait(385)
        finally:
            Server.stop()
    assert Passed
