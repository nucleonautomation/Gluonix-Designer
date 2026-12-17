"""Exercise the Designer workbench in separate TK and WB processes."""

from pathlib import Path
import sys
import tempfile
import os
from unittest.mock import patch
import threading
import traceback
import time

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
import UI
from T_Archive import _Browser

from T_Async import Run_Steps
from Lib.L_Project import Save_Project

Mode = sys.argv[1]
Passed = []
Done = threading.Event()

def _Wait(Condition, Name):
    Start = time.monotonic()
    while not Condition():
        assert time.monotonic()-Start<20,Name
        yield 50

def _Tasks(View):
    from App.A_Workbench import Panels
    from Lib.L_Project import Read_Project
    from types import SimpleNamespace
    View._Preferences.update(editor_map=True,editor_theme="Dark",editor_font="Consolas")
    View._Path = Folder/"Example"/"Main.py"
    View._Document["scripts"] = [{"name":"Tools.py","code":"def Shared():\n    return 6\n"},
                                 {"name":"Broken.py","code":"def Bad(:\n    pass\n"}]
    Text = "def Total():\n    return Shared()\n\nValue: str = 6\n"
    View._Document["code"] = Text
    Save_Project(View._Document,View._Path)
    View._Saved = Read_Project(View._Path)
    View._Open_Code()
    View._Open_Panel("Problems")
    yield from _Wait(lambda:hasattr(View._History,"_Problems_List"),"first index")
    assert any("Broken.py" in Row[1] for Row in View._Rows_For("Problems"))
    assert any("Shared" in Row[0] for Row in View._Rows_For("Outline"))
    assert any("Shared" in Row[0] for Row in View._Rows_For("Dependencies"))
    if Mode=="TK":
        Native = View._Code._Editor.native
        Native.focus_force()
        yield 80
        Native.event_generate("<KeyPress-F8>")
        yield 160
    else:
        View._Next_Problem()
    assert View._Active_File=="Broken.py",View._Active_File
    View._Apply_Buffers({"Broken.py":"def Fixed():\n    pass\n"})
    View._Pin_File("Tools.py")
    View._Breakpoints["Tools.py"] = [2]
    View._Rules["Tools.py#2"] = {"hit":2}
    View._Edit_File("Tools.py","Methods.py")
    assert View._Pins==["Methods.py"] and View._Rules["Methods.py#2"]["hit"]==2 and View._Breakpoints["Methods.py"]==[2]
    View._Edit_File("Methods.py","Tools.py")
    View._Jump("Broken.py",1)
    assert View._File_Names()[0]=="Tools.py"
    View._Jump("main.py",1)
    View._Switch_Recent()
    assert View._Active_File=="Broken.py"
    View._Jump("main.py",1)
    assert View._Code_Map
    View._Code_Map.Redraw()
    yield from _Wait(lambda:getattr(View._Code_Map,"_Map_Key",None)==("main.py",Text) and len(View._Code_Map._Hits)>1,"map targets")
    View._Code_Map._Hits[-2][1]()
    assert View._Code._Editor.GetSelection()[0]==Text.index("Value"),View._Code._Editor.GetSelection()
    View._Jump("main.py",1)
    View._Edit_Folds(Text.split("\n"),{1},{1:2})
    assert "folded lines" in View._Fold_Editor.Get()
    View._Dialog.Redraw()
    View._Fold_Editor.Set(View._Fold_Editor.Get().replace("Value: str","Edited: str"))
    yield from _Wait(lambda:View._Dialog._Hits,'folded view buttons')
    Apply = next(Action for (Left,Top,Width,Height),Action,Drag in View._Dialog._Hits if Width==70 and Left==View._Dialog._Canvas_Width-78)
    Apply()
    assert View._Code.Get()==Text.replace("Value: str","Edited: str"),View._Messages
    View._Step()
    assert View._Code.Get()==Text
    for Name in Panels:
        View._Open_Panel(Name)
        View._Output.Redraw()
        yield 70
        if Name in ("Problems","Debug","Profiler","Outline"):
            Capture = Source_Root/"Temp"/"EditorQA"
            Capture.mkdir(exist_ok=True)
            View._Output._Bitmap.save(Capture/("Panel"+Name+Mode+".png"))
        assert View._Console_Tab==Name and not View._Root._Error,(Name,View._Root._Error)
    # Trigger the visible panel buttons using the current layout's hit targets.
    View._Open_Panel("Problems")
    yield 200
    Buttons = sorted([(Left,Action) for (Left,Top,Width,Height),Action,Drag in View._Output._Hits if Top==4 and Height==23 and Width>30])
    assert len(Buttons)>=6
    Buttons[2][1]()
    yield 160
    assert View._Console_Tab=="Debug"
    View._Compatibility()
    View._Close_Dialog()
    View._Assign_Key()
    View._Close_Dialog()
    View._Preferences["editor_shortcuts"] = {"L":"View Layout"}
    Event = SimpleNamespace(ControlDown=lambda:True,AltDown=lambda:True)
    assert View._Python_Key(Event,76) and View._Console_Tab=="Layout"
    View._Add_Group("Tasks",Floating=False)
    yield 300
    assert View._Groups[-1]._Tool
    View._Close_Groups()
    yield 300
    print("PASS",Mode,"all panels, F8 navigation, dependencies, outline, pins, recent tabs, code map, folded view, custom shortcuts and docking")
    import shutil
    if shutil.which("basedpyright") or shutil.which("pyright"):
        with patch.dict(os.environ,{"GLUONIX_ALLOW_TERMINAL":"1"}):
            View._Check_Types()
        yield from _Wait(lambda:hasattr(View._History,"_Type_Errors"),"Pyright")
        assert any(Name=="main.py" and Row==4 for Message,Name,Row in View._History._Type_Errors),View._History._Type_Errors
        print("PASS",Mode,"optional type diagnostics")
    Tests = View._Path.parent/"Tests"
    Tests.mkdir(exist_ok=True)
    (Tests/"test_demo.py").write_text("import unittest\nclass Example(unittest.TestCase):\n    def test_total(self):\n        self.assertEqual(3+4,7)\n",encoding="utf8")
    View._Open_Panel("Tests")
    assert any(Name=="test_demo.py" for Name,Info,Action in View._Rows_For("Tests"))
    if Mode=="WB":
        with patch.dict(os.environ,{"GLUONIX_ALLOW_TERMINAL":"0"}):
            for Action in (View._Check_Types,View._Check_Tool):
                try:
                    Action()
                    raise AssertionError("Untrusted host accepted command")
                except PermissionError:
                    pass
    with patch.dict(os.environ,{"GLUONIX_ALLOW_TERMINAL":"1"}):
        View._Job([sys.executable,"-B","-m","unittest","discover","-s",str(Tests),"-v"],Tests.parent)
    yield from _Wait(lambda:View._Tool_Task._Ended,"test run")
    assert any(Name.startswith("test_total") and Status=="ok" for Name,Status,Action in View._Rows_For("Tests")),View._Messages
    print("PASS",Mode,"test discovery and per-test results")
    View._Preferences.update(autosave_seconds=10,format_save=bool(shutil.which("ruff")))
    View._History._Last_Auto = time.monotonic()-30
    View._Code.Set("Count=8\n")
    View._Backup()
    yield from _Wait(lambda:not View._Auto_Jobs,"automatic save")
    assert Read_Project(View._Path)["code"]==("Count = 8\n" if shutil.which("ruff") else "Count=8\n"),View._Messages
    External = Read_Project(View._Path)
    External["code"] = "Count = 91\n"
    Save_Project(External,View._Path,True)
    View._History._Last_Auto = time.monotonic()-30
    View._Code.Set("Count = 7\n")
    View._Backup()
    yield from _Wait(lambda:not View._Auto_Jobs,"automatic conflict check")
    View._Preferences["autosave_seconds"] = 0
    assert Read_Project(View._Path)["code"]==External["code"]
    assert not View._Root._Error,View._Root._Error
    print("PASS",Mode,"automatic save, active file formatting and external edit guard")

def _Build(View):
    Root = View._Root
    def _Exercise():
        try:
            yield from _Tasks(View)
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
