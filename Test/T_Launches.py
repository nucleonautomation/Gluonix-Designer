"""Run the full designer-to-runtime backend matrix with throwaway projects."""

import json
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from contextlib import ExitStack, contextmanager
from pathlib import Path

from websockets.sync.client import connect

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import Designer
from Lib.L_Preview import Export_Project, Preview
from Lib.L_Project import Create_Project, History

@contextmanager
def Client(URL, Drain=False, Wait_For_Frame=True):
    with urllib.request.urlopen(URL, timeout=10) as R:
        Cookie = R.headers["Set-Cookie"].split(";")[0]
    Host = URL.split("/")[2]
    with connect(
        "ws://" + Host + "/_socket",
        origin="http://" + Host,
        additional_headers={"Cookie": Cookie},
        proxy=None,
        close_timeout=1,
    ) as Socket:
        Socket.send(json.dumps(dict(width=1360, height=840)))
        # A breakpoint in On_Start can pause the app before it sends the first frame.
        if Wait_For_Frame:
            Socket.recv(timeout=25)
        # The Designer streams frames while the test drives controls on the server.
        # Unread frames can fill the socket queue and delay pong processing on emulated CPUs.
        if Drain:
            def _Drain():
                for Frame in Socket:
                    pass
            threading.Thread(target=_Drain,daemon=True).start()
        yield Socket

def _Verify(Preview_Process, Mode):
    Limit = time.monotonic() + 35
    Ready = 0
    with ExitStack() as Stack:
        while time.monotonic() < Limit:
            for Message in Preview_Process.Drain():
                print(Message, flush=True)
                if Message.startswith("Listening at "):
                    Stack.enter_context(Client(Message.split()[-1]))
                    Stack.enter_context(Client(Message.split()[-1]))
                if Message == "Application ready (" + Mode + ")":
                    Ready += 1
                    if Mode == "WB" and Ready < 2:
                        continue
                    return
                if "Traceback" in Message or "Error:" in Message:
                    raise AssertionError(Message)
            if not Preview_Process.Running():
                raise AssertionError("Early exit")
            time.sleep(0.1)
        raise TimeoutError(Mode)

def _Repeat_Summary(Document):
    Model = History(Document)
    Page = Document["screens"][0]
    Frame = next(Item for Item in Page["nodes"] if Item["name"] == "Summary")
    Model.Paste(Page, Model.Branch(Page, [Frame["id"]]))

def _Matrix(Backend, Folder):
    Success = []
    def _Check(Workspace_View):
        def _Execute():
            try:
                _Repeat_Summary(Workspace_View._Document)
                Workspace_View._Document["scripts"] = [dict(name="Checks.py",code="def Check():\n    return 50\n")]
                Workspace_View._Document["code"] += """
def on_start(app):
    assert not app.state
    assert app.Main.Summary_1.Count is not app.Main.Summary.Count
    Add_Glass(app, app.Main.Add, None)
    assert app.Main.Summary.Count.Get() == '4 of 8 glasses'
    assert app.Main.Summary.Meter.Get() == Check()
    assert app.Main.Summary_1.Count.Get() == '3 of 8 glasses'
    Reset_Goal(app, app.Main.Reset, None)
    assert app.Main.Summary.Count.Get() == '0 of 8 glasses'
    size = app.root.Body().GetClientSize()
    assert size.width >= 520 and size.height >= 388, size
    assert not app.root._Error, app.root._Error
"""
                for Target in ["TK", "WB"]:
                    Workspace_View._Change_Target(Target)
                    Workspace_View._Run()
                    _Verify(Workspace_View._Runner, Target)
                    Workspace_View._Run()
                    assert not Workspace_View._Runner.Running()
                    print("PASS", Backend, "designer ->", Target, "preview and stop", flush=True)
                if Backend == "WB":
                    from Lib.L_Project import Widget_Kinds
                    for Kind in Widget_Kinds:
                        Workspace_View._Reset(Create_Project())
                        Workspace_View._Insert(Kind)
                        assert Workspace_View._Node["id"] in Workspace_View._Items, f"Toolbox did not insert {Kind}. Check optional dependencies."
                        assert Workspace_View._Items[Workspace_View._Node["id"]]._Widget is not None, Kind
                    assert not Workspace_View._Root._Error, Workspace_View._Root._Error[-3:]
                    print("PASS browser toolbox creation")
                Success.append(True)
            except Exception:
                traceback.print_exc()
            finally:
                Workspace_View._Runner.Stop()
                if Backend == "TK":
                    Workspace_View._Root.Close()
                else:
                    Done.set()
        Workspace_View._Root.After(450, _Execute)
    Done = threading.Event()
    if Backend == "WB":
        import UI
        Root = UI.GUI(
            Base="WB",
            Port=0,
            IP="127.0.0.1",
            HTTPS=False,
            Use_Client_Area=True,
            Width="100%",
            Height="100%",
        )
        from App.A_Workspace import Workspace
        Root.Page(lambda: _Check(Workspace(Root, Backend, Folder, Browser=False)))
        Server = Root.Serve()
        try:
            with Client(Server.url,Drain=True):
                assert Done.wait(95)
        finally:
            Server.stop()
    else:
        Designer.Launch("TK", Folder, Browser=False, On_Build=_Check)
    assert Success

def _Exports(Folder):
    Document = Create_Project(True)
    _Repeat_Summary(Document)
    Document["scripts"] = [dict(name="Checks.py",code="def Check():\n    return 50\n")]
    Document["screens"][0]["code"] += (
        "\ndef on_start(app):\n    Add_Glass(app,app.Main.Add,None)\n    assert app.Main.Summary.Meter.Get()==Check()\n    assert app.Main.Summary_1.Count.Get()=='3 of 8 glasses'\n    assert not app.root._Error\n"
    )
    Document["code"] += """
from pathlib import Path
import Lib.L_Runtime
import UI
Runtime_Folder = Path(__file__).resolve().parent / "Runtime"
assert Path(Lib.L_Runtime.__file__).resolve() == Runtime_Folder / "Lib/L_Runtime.py"
assert Path(UI.__file__).resolve() == Runtime_Folder / "UI/__init__.py"
"""
    Destination = Export_Project(Document, None, Folder)
    for Mode in ["TK", "WB"]:
        Preview_Process = Preview(False)
        Preview_Process._Process = subprocess.Popen(
            [sys.executable, "-Bu", str(Destination / "Main.py"), "--base", Mode, "--no-browser"],
            cwd=Folder,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        threading.Thread(target=Preview_Process._Reader, args=(Preview_Process._Process,), daemon=True).start()
        try:
            _Verify(Preview_Process, Mode)
            print("PASS exported app", Mode, flush=True)
        finally:
            Preview_Process.Stop()

if __name__ == "__main__":
    Temporary = Source_Root / "Temp"
    Temporary.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Temporary) as Tmp:
        if len(sys.argv) == 1:
            for Mode in ["TK", "WB", "exports"]:
                subprocess.run([sys.executable, "-Bu", __file__, Mode], check=True, timeout=130)
        elif sys.argv[1] == "exports":
            _Exports(Path(Tmp))
        else:
            _Matrix(sys.argv[1], Path(Tmp))
