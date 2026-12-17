"""Exercise task reporting, a source-only worker and explicit cancellation under Temp."""

from pathlib import Path
import sys
import tempfile
import threading
import traceback
import time
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
import UI
from T_Archive import _Browser
from T_Launches import Client

from T_Async import Run_Steps
from App.A_Builder import Build_Files
from App.A_Matches import Search
from App.A_Symbols import Project_Index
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
    Capture = Source_Root/"Temp"/"EditorQA"
    Capture.mkdir(exist_ok=True)
    Center = View._Activities
    Root = View._Root
    View._Path = Folder/"Example"/"Main.py"
    View._Document["scripts"] = [{"name":"Helper.py","code":"# Task sample\n"}]
    Save_Project(View._Document,View._Path)
    Actions = []
    with patch.object(View,"_Build_Review",lambda *Arguments:Actions.append(Arguments[-1])):
        View._Review_Build()
    # Only the disposable source profile runs. Compiler programs are never invoked.
    assert View._Build_Profile()["mode"]=="Source"
    with patch.object(View,"_Require_Tool_Host",return_value=None):
        Actions[0]()
        Task = View._Tool_Task
        yield from _Wait(lambda:Task._Ended,"Source worker")
        assert Task._State=="Completed",(Task._Progress,View._Messages)
        assert Task._Progress.Total==len(Build_Files(View._Document)) and Task._Progress.Percent()==100
        assert not any("GLUONIX_BUILD_PROGRESS" in Line for Line in View._Messages)
        assert len(View._Rows_For("Build times"))==Task._Progress.Total
        print("PASS",Mode,"source snapshot, worker protocol, aggregate file counts",Task._Progress)
        View._Job([sys.executable,"-B","-c","raise SystemExit(7)"],Folder)
        Failure = View._Tool_Task
        yield from _Wait(lambda:Failure._Ended,"failed tool")
        assert Failure._State=="Failed" and "7" in Failure._Progress.Stage
        View._Job([sys.executable,"-B","-c","import time;time.sleep(10)"],Folder)
        Cancelled = View._Tool_Task
        yield 200
        View._Cancel_Job()
        yield from _Wait(lambda:Cancelled._Ended,"cancelled tool")
        assert Cancelled._State=="Cancelled"
    print("PASS",Mode,"command failure and cancellation")
    View._Open_Code()
    def _Slow_Search(Sources, Settings, Bounds=None, Cancel=None, Report=None):
        Report("Searching","Helper.py",1,len(Sources))
        Cancel.wait(3)
        return Search(Sources,Settings,Bounds,Cancel,Report)
    with patch("App.A_Results.Search",_Slow_Search):
        View._Find_Project("sample")
        Panel = View._Results
        yield from _Wait(lambda:Panel._Search_Task and Panel._Search_Task.Visible(),"search indicator")
        Task = Panel._Search_Task
        assert Task._Progress.Done==1
        Center.Open()
        yield from _Wait(lambda:Center._Popup._Hits and Center._Popup._Bitmap,"search panel controls")
        Center._Popup._Bitmap.save(Capture/("SearchTasks"+Mode+".png"))
        Cancel = next(Action for (Left,Top,Width,Height),Action,Drag in Center._Popup._Hits if Width==70 and Top==118)
        Cancel()
        View._Close_Dialog()
        assert Task._State=="Cancelled" and not Panel._Hits
    Panel.Refresh(True)
    yield from _Wait(lambda:Panel._Hits,"fresh result")
    assert Panel._Hits[0].File=="Helper.py"
    Panel.Close()
    print("PASS",Mode,"slow search, cancel and fresh result")
    Original = Project_Index.Update
    def _Slow_Update(Index, Sources, Templates=(), Report=None):
        if Report:
            Report("Reading Python","main.py",0,len(Sources))
            time.sleep(1.4)
        return Original(Index,Sources,Templates,Report)
    with patch.object(Project_Index,"Update",_Slow_Update):
        View._Code.Set("# Index\n"*12000)
        View._Queue_Index()
        yield from _Wait(lambda:any(Item._Title=="Python index" and not Item._Ended and Item.Visible() for Item in Center._Items),"index indicator")
        Work = next(Item for Item in Center._Items if Item._Title=="Python index" and not Item._Ended)
        assert Work._Progress.Total>=2
        Center.Open()
        yield from _Wait(lambda:Center._Popup._Widget and Center._Popup._Hits,"index panel controls")
        View._Close_Dialog()
        yield from _Wait(lambda:Work._Ended,"index finished")
        assert Work._Progress.Percent()==100 and Work._State=="Completed",Work._Progress
    print("PASS",Mode,"background Python index")
    View._Show_Output()
    Task = Center.Start("Build","Preparing",True,lambda:None)
    Task.Report("Compiling","Scripts/Invoices.py",37,60,8)
    Task._Started -= 73
    yield 450
    Open = next(Action for (Left,Top,Width,Height),Action,Drag in View._Status._Hits if Top==0 and Height==26)
    Open()
    yield from _Wait(lambda:Center._Popup._Widget and Center._Popup._Hits,"task panel controls")
    for Name,Panel in (("Tasks",Center._Popup),("Status",View._Status),("Progress",View._Output)):
        Panel._Bitmap.save(Capture/(Name+Mode+".png"))
    View._Toggle_Theme()
    yield 350
    Center._Popup._Bitmap.save(Capture/("Alternate"+Mode+".png"))
    View._Toggle_Theme()
    Task.Finish()
    View._Close_Dialog()
    assert not Root._Error,Root._Error
    print("PASS",Mode,"running task panel, status and output")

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
            with (Client(Server.url,Drain=True) if "--headless" in sys.argv else _Browser(Server.url)):
                assert Done.wait(60)
        finally:
            Server.stop()
    else:
        Designer.Launch("TK",Folder,Browser=False,On_Build=_Build)
    assert Passed
