"""Exercise the Designer workbench in separate TK and WB processes."""

from pathlib import Path
import sys
import tempfile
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
    from App.A_Performance import _Percentile
    from App.A_Index_Worker import Parallel
    from concurrent.futures import ThreadPoolExecutor
    from Lib.L_Project import Read_Project
    import json
    from App.A_Language import Server_Command
    Text = "def Price(Units):\n    return Units * 3\n"
    View._Path = Folder/"Example"/"Main.py"
    View._Document["code"] = Text
    Save_Project(View._Document,View._Path)
    View._Saved = Read_Project(View._Path)
    View._Docks["bottom"] = 208
    View._Reflow()
    View._Open_Code()
    View._Open_Panel("Problems")
    View._History._Coverage_Lines = {"main.py":(Text,[2])}
    View._Last_Mark = None
    View._Mark_Editor()
    Editor = View._Code._Editor
    assert (Editor._Uncovered if Mode=="TK" else set(Editor.extra["uncovered"]))=={2}
    View._Code.Set("Value: int = 'bad'\n")
    View._Text_Changed()
    assert View._Language_Enabled()
    View._Language_Commands()
    try:
        Server_Command(Allow_Path=Mode=="TK")
    except FileNotFoundError:
        yield from _Wait(lambda:getattr(View,"_Language_Retry",0),"unavailable server fallback")
        assert View._Code.Get()=="Value: int = 'bad'\n"
        print("PASS",Mode,"no language server installed, editor fallback")
    else:
        yield from _Wait(lambda:bool(getattr(View._History,"_Semantic",(None,[]))[1]),"automatic semantic rows")
        Service = View._Language_Service
        Process = Service._Process
        assert Process.poll() is None and any("main.py" in Entry[1] for Entry in View._Rows_For("Problems"))
        assert "Running" in View._Language_Commands()[0][1]
        View._Code.Set("Value: int = 'again'\n")
        View._Text_Changed()
        yield from _Wait(lambda:Service._Version>1 and "again" in Service._Source,"incremental refresh")
        assert Service._Process is Process
        Process.terminate()
        yield from _Wait(lambda:View._Language_Service is not None and View._Language_Service is not Service and View._Language_Service._Source is not None,"server recovery")
        View._Toggle_Language()
        assert not View._Language_Service and json.loads(View._Settings.read_text(encoding="utf8"))["python_language_server"] is False
        View._Text_Changed()
        yield 700
        assert View._Language_Service is None
        try:
            View._Start_Language()
        except ValueError:
            pass
        else:
            raise AssertionError("An explicit request bypassed the saved off switch.")
        View._Toggle_Language()
        assert json.loads(View._Settings.read_text(encoding="utf8"))["python_language_server"] is True
        yield from _Wait(lambda:View._Language_Service._Source is not None,"server enabled again")
        print("PASS",Mode,"default language server, diagnostics, process reuse, restart, persistent on/off and coverage",flush=True)
    View._Code.Set(Text)
    View._Text_Changed()
    yield 750
    Files = {f"File_{Number}.py":"".join(f"def Item_{Number}_{Index}(Price):\n    Total = Price * 2\n    return Total\n# End\n" for Index in range(100)) for Number in range(250)}
    Measurements = []
    Pool = View._Workers
    Pool._Lag.clear()
    with ThreadPoolExecutor(max_workers=1) as Executor:
        Job = Executor.submit(Parallel,Pool,Folder,Files,0,len(Files),lambda *Values:None)
        for Index in range(100):
            Before = time.perf_counter()
            Updated = Text+"# "+("a"*Index)
            View._Code.Set(Updated)
            View._Text_Changed()
            Measurements.append(round(1000*(time.perf_counter()-Before),2))
            yield 31
        yield from _Wait(Job.done,"parallel parsing")
        assert len(Job.result())==len(Files) and View._Code.Get()==Updated
    Values = list(Pool._Lag)
    print("PASS",Mode,"100 buffer updates during 100k-line index. Handler ms p95 p99",_Percentile(Measurements,.95),_Percentile(Measurements,.99),
          "timer delays p95 p99",_Percentile(Values,.95),_Percentile(Values,.99),"peak sampled MiB",Pool._Peak,"channels",len(Pool._Channels))
    assert not View._Root._Error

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
