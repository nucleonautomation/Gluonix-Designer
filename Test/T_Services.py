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
    from App.A_Recovery import Restore
    from Lib.L_Project import Read_Project
    from App.A_Performance import _Percentile
    from App.A_Profiles import Require_Profile
    View._Preferences.update(editor_map=True)
    View._Path = Folder/"Example"/"Main.py"
    Text = "def Total():\n    return 7\n\nValue = Total()\n"+View._Document["code"]
    View._Document["code"] = Text
    Save_Project(View._Document,View._Path)
    View._Saved = Read_Project(View._Path)
    View._Open_Code()
    View._Open_Panel("Performance")
    View._Performance_Rows()
    yield from _Wait(lambda:os.getpid() in View._Workers._Memory or getattr(View._Workers,"_Can_Sample",None) is False,"idle process monitoring")
    assert not View._Workers._Channels
    print("PASS",Mode,"idle Performance panel before the first background job")
    View._Jump("main.py",1)
    View._Inline_Fold()
    yield 90
    Editor = View._Inline._Folded
    assert "return 7" not in Editor.Get()
    Edited = Editor.Get().replace("Value","New_Value")
    Editor.Set(Edited)
    yield 180
    assert View._Code.Get()==Text.replace("Value","New_Value"),View._Code.Get()
    Editor.Set(Edited.replace("folded","edited"))
    yield 180
    assert Editor.Get()==Edited
    View._Jump("main.py",2)
    assert not View._Inline and "return 7" in View._Code.Get()
    View._Inline_Fold(True)
    View._Unfold()
    View._Recovery_Checkpoint(True)
    View._Code.Set(Text+"Number = 2\n")
    View._Text_Changed()
    yield from _Wait(lambda:View._Recovery.with_suffix(".edits").exists(),"journal")
    View._Store_Job(lambda:None,Wait=True)
    Copy = Read_Project(View._Recovery)
    State = Restore(View._Recovery,Copy)
    assert State["file"]=="main.py" and Copy["code"]==Text+"Number = 2\n",(State,Copy["code"])
    View._Code.Set(Text)
    View._Sync_Code()
    print("PASS",Mode,"inline edits, guarded markers, source navigation and journal replay")
    Local,Base,Other = "Value = 1\n","Value = 0\n","Value = 2\n"
    Conflict = "<<<<<<< ours\n"+Local+"||||||| base\n"+Base+"=======\n"+Other+">>>>>>> other\n"
    View._Git_Text("Merge.py",Conflict+Conflict,"Test","Done",lambda Value:None,Sides=(Local,Other),Base=Base)
    Panel = View._Dialog
    Panel._Move_Section(1)
    Panel._Use_Section("Base")
    Panel._Use_Section("Both")
    assert Panel._Result.Get()==Local+Other+Base
    Panel._Cancel_Git()
    View._Debug_Values = {}
    View._Debugging = True
    View._Running_Tab = View._Recovery
    import json
    for Number in [8,10]:
        View._Debug_Message("@Gluonix "+json.dumps(dict(file="main.py",line=2,values=dict(Price=str(Number)),stack=[["main.py",2,"Total"]],frame=0,application={})))
        yield 120
    assert View._Pause_Data["changed"]==["Price"]
    Editor = View._Code._Editor
    assert (Editor._Debug_Note if Mode=="TK" else Editor.extra["debug_note"])[1]=="*Price=10"
    View._Paused = View._Debugging = False
    View._Debug_Note()
    print("PASS",Mode,"conflict panes and inline changed values")
    View._Open_Panel("Performance")
    View._Pause_Work()
    assert View._Workers._Paused
    View._Pause_Work()
    View._Check_All()
    yield from _Wait(lambda:hasattr(View._History,"_All_Checks"),"project analysis")
    Directory = View._Directory()/"Tests"
    Directory.mkdir(exist_ok=True)
    (Directory/"__init__.py").write_text("")
    (Directory/"test_saved.py").write_text("import unittest\nclass Example(unittest.TestCase):\n    def test_simple(self):\n        self.assertEqual(1,1)\n")
    View._Discover_Cases()
    yield from _Wait(lambda:hasattr(View._History,"_Cases"),"case discovery")
    assert View._History._Cases[0][2]=="test_simple"
    Original = View._Menu
    Choices = []
    View._Menu = lambda Title,Rows,*Args:Choices.append(Rows)
    View._Case_Menu(0)
    Choices[-1][1][2]()
    assert View._History._Selected_Cases=={0}
    View._Case_Review(View._History._Cases)
    with patch.dict(os.environ,{"GLUONIX_ALLOW_TERMINAL":"1"}):
        Choices[-1][1][2]()
    yield from _Wait(lambda:hasattr(View._History,"_Test_History"),"unittest")
    assert View._History._Test_Results[0][1]=="ok",View._History._Test_Results
    from App.A_Test_Tree import Debug_Test
    with patch.dict(os.environ,{"GLUONIX_ALLOW_TERMINAL":"1"}):
        View._Start_Terminal("Python",Directory=View._Directory(),Debug_Test=Debug_Test(View._Directory(),View._History._Cases[0]))
        Terminal = View._Active_Shell()._Shell
        yield from _Wait(lambda:"(Pdb)" in " ".join(Terminal.Lines()),"test debugger")
        assert "test_simple" in " ".join(Terminal.Lines()),Terminal.Lines()
        View._Terminal_Send("continue")
        yield from _Wait(lambda:"Ran 1 test" in " ".join(Terminal.Lines()),"resume test")
        View._Stop_Terminal()
        View._Python_Health()
        assert "Check dependencies" in Choices[-1][0]
        View._Extensions()
        assert "Local Python extensions" in Choices[-1][0]
    print("PASS",Mode,"live test debugger and environment controls")
    import importlib.util
    if importlib.util.find_spec("xdist"):
        from App.A_Test_Tree import Discover
        Value = "def test_rate():\n    assert True\ndef test_rate_second():\n    assert False\n"
        File = Directory/"test_rates.py"
        File.write_text(Value)
        Cases = View._History._Cases = [Case for Case in Discover(View._Directory()) if Case[4]=="pytest"]
        View._Case_Review(Cases)
        with patch.dict(os.environ,{"GLUONIX_ALLOW_TERMINAL":"1"}):
            Choices[-1][2][2]()
            yield from _Wait(lambda:len(View._History._Test_History)>=2,"parallel tests")
            assert {Row[1] for Row in View._History._Test_Results}=={"PASSED","FAILED"},(View._History._Test_Results,View._Messages[-12:])
            File.write_text(Value.replace("False","True"))
            View._Failed_Cases()
            assert "1   ·   pytest"==Choices[-1][1][1],Choices[-1]
            Choices[-1][1][2]()
            yield from _Wait(lambda:len(View._History._Test_History)>=3,"failed test rerun")
            assert View._History._Test_Results[0][1]=="PASSED",View._History._Test_Results
        print("PASS",Mode,"parallel pytest and failed-only rerun")
    Profile = Require_Profile(dict(backend=Mode,arguments=["hello"],save=False))
    View._Preferences.setdefault("launch_profiles",{})[str(View._Directory())] = dict(Example=Profile)
    View._Profiles()
    Choices[-1][-1][2]()
    View._Menu = Original
    with patch.dict(os.environ,{"GLUONIX_ALLOW_TERMINAL":"1"}):
        Choices[-1][2][2]()
    yield from _Wait(lambda:any(Line.startswith("Application ready") or Line.startswith("Listening at") for Line in View._Extras[-1][2]),"secondary launch")
    from contextlib import ExitStack
    from T_Launches import Client
    Messages = View._Extras[-1][2]
    with ExitStack() as Stack:
        if Mode=="WB":
            Stack.enter_context(Client(next(Text for Text in Messages if Text.startswith("Listening at")).split()[-1]))
        yield from _Wait(lambda:any(Line.startswith("Application ready") for Line in Messages),"secondary readiness")
        assert not any("Traceback" in Line for Line in Messages),Messages
        Runner = View._Extras[-1][1]
        View._Adopt_Preview(Runner)
        assert View._Runner is Runner and View._Debugging
        assert all(Item[1] is not Runner for Item in View._Extras)
        yield from _Wait(lambda:"Debugger attached" in View._Messages,"secondary attach")
        if View._Page["nodes"]:
            Widget = View._Page["nodes"][0]["id"]
            View._Selected = [Widget]
            View._Inspect_Selected()
            yield from _Wait(lambda:View._Monitor_Data.get("widget")==Widget,"inspect selected")
            assert View._Console_Tab=="State"
        Runner.Stop()
        yield from _Wait(lambda:not Runner.Running(),"secondary shutdown")
        print("PASS",Mode,"adopt running process and attach debugger")
    print("PASS",Mode,"discovery, selected case, execution, history, profiles and second preview")
    View._Edit_File(None,"Rates.py")
    View._Code.Set("def Join(Left, Right):\n    return Left+Right\n")
    View._Sync_Code()
    View._Jump("main.py",1)
    View._Code.Set("from Rates import Join\n"+Text)
    View._Sync_Code()
    Choices.clear()
    View._Menu = lambda Title,Rows,*Args:Choices.append(Rows)
    View._Edit_File("Rates.py","Prices.py")
    assert Choices[-1][0][0]=="Rename and update imports"
    Choices[-1][0][2]()
    assert "from Prices import Join" in View._Document["code"]
    View._Jump("main.py",1)
    View._Code.Set(Text)
    View._Sync_Code()
    View._Jump("Prices.py",1)
    View._Code.Set("def Join(Left, Right):\n    return Left+Right\nSum = Join(1,2)\n")
    View._Sync_Code()
    View._Jump("Prices.py",1)
    with patch.object(View,"_Ask",side_effect=lambda Title,Initial,Action,*Args:Action("Right, Left")):
        View._Transform("Change signature")
    Choices[-1][0][2]()
    assert "Join(Left=1,Right=2)" in View._Code.Get()
    View._Menu = Original
    print("PASS",Mode,"reviewed file imports and parameter reordering")
    Delays = View._Workers._Lag
    print("PASS",Mode,"pool jobs",list(View._Workers._Records),"UI timer delay ms",len(Delays),_Percentile(Delays,.95),_Percentile(Delays,.99))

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
