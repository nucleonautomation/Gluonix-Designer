"""Launch a JSON project without SQLite and check persisted WB state across restarts."""

import sys
import tempfile
import traceback
from pathlib import Path

sys.modules["sqlite3"] = None
Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import UI
from T_Launches import Client
from Lib.L_Project import Create_Project, Read_Project, Save_Project
from Lib.L_Runtime import Application

Mode = sys.argv[1]
Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)
Results = []

def _Check(Root, Project):
    try:
        App = Application(Root, Read_Project(Project), Project.parent, Project.parent / "main.py")
        App.Main.Add.Control._Bind_Input["On_Click"](None)
        assert App.Main.Summary.Count.Get() == "4 of 8 glasses"
        if Mode == "WB":
            Root.Session_Set(Count=App.Main.Summary.Count.Get())
        assert not Root._Error, Root._Error
        Results.append(True)
    except Exception:
        traceback.print_exc()
    finally:
        if Mode == "TK":
            Root.After(100, Root.Close)

with tempfile.TemporaryDirectory(dir=Temporary) as Directory:
    Folder = Path(Directory)
    File = Folder / "Demo.gluonix.json"
    Save_Project(Create_Project(True), File)
    Root = UI.GUI(Base=Mode, IP="127.0.0.1", Port=0, HTTPS=False, Storage_Path=str(Folder), Error_Log=False)
    Root.Page(lambda: _Check(Root, File))
    if Mode == "TK":
        Root.Start()
    else:
        Server = Root.Serve()
        try:
            with Client(Server.url):
                pass
        finally:
            Server.stop()
        assert len(list((Folder / "WebappSessions").glob("*.json"))) == 1
        for Clear in (False, True):
            Other = UI.GUI(Base="WB", IP="127.0.0.1", Port=0, HTTPS=False, Storage_Path=str(Folder), Storage_Clear_On_Start=Clear)
            Server = Other.Serve()
            try:
                assert Other.Session_Count() == (0 if Clear else 1)
                if not Clear:
                    assert Other.Session_All()[0]["Data"] == {"Count": "4 of 8 glasses"}
            finally:
                Server.stop()
        assert not list((Folder / "WebappSessions").glob("*.json"))
    assert not list(Folder.rglob("*.sqlite*"))
    assert Results
    print("PASS", Mode, "JSON project and callback without SQLite")

