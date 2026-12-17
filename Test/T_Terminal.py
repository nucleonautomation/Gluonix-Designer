"""Exercise actual terminal views, host permission, project isolation and Git fallback."""

from contextlib import redirect_stderr
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback
from types import SimpleNamespace
from unittest.mock import patch

from T_Launches import Client, Source_Root
import Designer
import UI
from Lib.L_Project import Create_Project

Mode = sys.argv[1]
Done = threading.Event()
Passed = []

def _Exercise(View):
    Root = View._Root
    Deadline = time.monotonic()+65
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
    def _Click(Tip):
        Panel = View._Output
        for Box,Action,Drag in reversed(Panel._Hits):
            if Panel._Tips.get(Box)==Tip:
                Event = SimpleNamespace(x=Box[0]+Box[2]//2,y=Box[1]+Box[3]//2)
                Panel._Down(Event)
                Panel._Up(Event)
                return
        raise AssertionError((Tip,Panel._Tips))
    def _Choose(Label):
        Menu = View._Dialog
        assert Menu.Choose(Menu.Results().index(Label))
    def _Check_Error(Action, Message):
        Console = StringIO()
        with redirect_stderr(Console):
            assert View._Guard(Action) is False
        assert not Console.getvalue(),Console.getvalue()
        assert View._Console_Tab=="Output" and View._Output_Height
        assert View._Messages[-1].startswith("Error") and Message in View._Messages[-1],View._Messages[-1]
    def _Steps():
        assert View._Path is None
        View._Panel_Tab("Tests")
        _Check_Error(View._Project_Tests,"Save this project first")
        View._Panel_Size("Toggle")
        _Check_Error(View._New_Checkpoint,"Save this project first")
        _Check_Error(View._Environment,"Save this project first")
        # Some panel actions are direct callbacks outside the command palette guard.
        View._Output.Action(0,0,5,5,View._Environment)
        Event = SimpleNamespace(x=2,y=2)
        Console = StringIO()
        View._Clear_Log()
        with redirect_stderr(Console):
            View._Output._Down(Event)
            View._Output._Up(Event)
        assert not Console.getvalue() and "Save this project first" in View._Messages[-1]
        if Mode=="WB":
            with patch.dict(os.environ,GLUONIX_ALLOW_TERMINAL="0"):
                View._Terminal()
                assert not View._Dialog
                _Check_Error(View._Start_Terminal,"GLUONIX_ALLOW_TERMINAL=1")
                assert not View._Sessions and not Folder.exists()
                try:
                    View._Start_Terminal()
                except PermissionError:
                    pass
                else:
                    raise AssertionError("Web shell started without permission")
        with patch.dict(os.environ,GLUONIX_ALLOW_TERMINAL="1"):
            View._Panel_Tab("Terminal")
            with patch.dict(sys.modules,pyte=None):
                _Check_Error(View._Start_Terminal,"Install the terminal dependencies")
            yield
            _Click("Error details")
            assert "requirements.txt" in View._Dialog._Details.Get()
            View._Close_Dialog()
            _Check_Error(lambda:View._Start_Terminal("Missing shell"),"Choose an installed shell")
            assert not View._Sessions
            print("PASS",Mode,"Designer Output, error details and silent launch console")
            View._Terminal()
            _Choose("Python")
            Draft = View._Active_Shell()
            assert Draft and Draft._Shell._Directory==Folder.resolve()
            while ">>>" not in " ".join(Draft._Shell.Lines()):
                yield
            View._Terminal_Send("print(917+11)")
            while "928" not in Draft._Shell.Lines():
                yield
            _Click("Split terminal")
            Split = View._Active_Shell()
            assert Split._Partner is Draft and len(View._Terminal_Views)==2
            View._Add_Project(Create_Project(True))
            assert not View._Active_Shell() and not View._Terminal_Views
            yield
            _Click("New terminal")
            Other = View._Active_Shell()
            assert Other and Other._Shell._Directory==Folder.resolve()
            View._Activate_Project(0)
            assert View._Active_Shell() is Split and len(View._Terminal_Views)==2
            View._Activate_Project(1)
            View._Close_Project(0)
            assert not Draft._Shell.Running() and not Split._Shell.Running()
            assert View._Active_Shell() is Other and Other._Shell.Running()
            with patch.object(View,"_Location") as Location:
                View._Save()
                Location.call_args.args[4](Folder/"Console")
            assert View._Path==File and File.is_file()
            assert View._Active_Shell() is Other and Other._Shell.Running()
            with patch.object(View,"_Location") as Location:
                View._Save(As_Copy=True)
                Location.call_args.args[4](Folder/"Copy")
            assert View._Path==Folder/"Copy/Main.py" and View._Active_Shell() is Other
            View._Open_File(File)
            assert not View._Active_Shell() and not View._Terminal_Views
            View._Activate_Project(0)
            assert View._Active_Shell() is Other and Other._Shell.Running()
            View._Show_Output()
            View._Session_Menu()
            _Choose("Clear screen")
            assert View._Terminal_Views and View._Console_Tab=="Terminal"
            View._Close_Project()
            assert not Other._Shell.Running() and View._Path==File
            print("PASS",Mode,"unsaved profile, split, new terminal, tab isolation, close, first save, Save As and clear")
            View._Start_Terminal()
            First = View._Active_Shell()
            assert First._Shell._Directory==File.parent.resolve()
            View._Terminal_Send("echo FIRST_SHELL")
            while "FIRST_SHELL" not in First._Shell.Lines():
                yield
            View._Start_Terminal("Python",Split=True)
            Second = View._Active_Shell()
            assert len(View._Terminal_Views)==2 and First is not Second
            while ">>>" not in " ".join(Second._Shell.Lines()):
                yield
            View._Terminal_Views[0].Send("print(31337+5)")
            while "31342" not in Second._Shell.Lines():
                yield
            View._Terminal_Views[0].Send("print(chr(27)+'[31mCOLOR'+chr(27)+'[0m')")
            while "COLOR" not in Second._Shell.Lines():
                yield
            Screen = Second._Shell._Screen
            assert Screen.buffer[Second._Shell.Lines().index("COLOR")][0].fg=="red"
            View._Panel_Size("Maximize")
            yield
            assert View._Panel_Maximum and len(View._Terminal_Views)==2
            View._Panel_Size("Maximize")
            View._Panel_Size("Toggle")
            assert View._Output_Height==0 and First._Shell.Running()
            View._Panel_Size("Toggle")
            View._Select_Shell(First)
            # Allow the interactive shell to redraw its prompt after the resize.
            for Frame in range(4):
                yield
            View._Terminal_Send("echo STILL_RUNNING")
            while "STILL_RUNNING" not in First._Shell.Lines():
                yield
            View._Add_Project(Create_Project())
            assert not View._Active_Shell() and not View._Terminal_Views
            View._Activate_Project(0)
            assert View._Active_Shell() is First
            View._Stop_Terminal()
            assert not First._Shell.Running() and Second._Shell.Running()
            View._Stop_Terminal()
            assert not Second._Shell.Running()
            View._Show_Output()
            Console = UI.Terminal(View._Host,Directory=View._Path.parent,Left=15,Top=150,Width=440,Height=190).Create()
            assert not Console.Running()
            Console.Start()
            Console.Send("echo WIDGET_OK")
            while "WIDGET_OK" not in Console._Session.Lines():
                yield
            Console.Delete()
            assert not Console.Running()
        with patch("shutil.which",return_value=None):
            View._Git()
            assert "unavailable" in View._Git_Message
        View._Git()
        while View._Git_Busy:
            yield
        assert View._Git_State or View._Git_Message.startswith(("No repository","Git unavailable")),View._Git_Message
        with patch.object(View,"_Menu") as Menu,patch.object(View,"_Ask") as Ask:
            View._New_Checkpoint()
            Menu.call_args.args[1][1][2]()
            Ask.call_args.args[2]("Saved milestone")
        Revision = next(View._History_Directory().glob("Named/*/Source/Main.py"))
        with patch.object(View,"_Menu") as Menu:
            View._Revision(Revision)
            Menu.call_args.args[1][0][2]()
        yield
        assert View._Comparing and View._Side(0)[0]==View._Document
        View._Compare_Mode(True)
        View._End_Compare()
        assert not Root._Error,Root._Error
        print("PASS",Mode,"independent shells, splits, resize, tabs, widget lifecycle, Git detection, checkpoint comparison")
    Steps = _Steps()
    Root.After(600,_Tick)

Temporary = Source_Root/"Temp"
Temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=Temporary) as Work:
    Folder = Path(Work)/"Projects"
    File = Folder/"Console/Main.py"
    if Mode=="TK":
        Designer.Launch(Mode,Folder,Browser=False,On_Build=_Exercise)
    else:
        Root = UI.GUI(Base="WB",Width="100%",Height="100%",Use_Client_Area=True,IP="127.0.0.1",Port=0,HTTPS=False)
        from App.A_Workspace import Workspace
        Root.Page(lambda:_Exercise(Workspace(Root,Mode,Folder,Browser=False)))
        Server = Root.Serve()
        try:
            with Client(Server.url,Drain=True):
                assert Done.wait(90)
        finally:
            Server.stop()
    assert Passed
