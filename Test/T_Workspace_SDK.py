"""Exercise the documented workspace as one live nested layout on each backend."""

import sys
import threading
import traceback
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
from Program.Workspace import Build
from T_Launches import Client
import UI

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode,Title="Workspace",Width=980,Height=560,IP="127.0.0.1",Port=0,HTTPS=False)
Done = threading.Event()
Passed = []

def _Run():
    Dock, Sections, Split, Tabs, Commands = Build(Root)
    def _Verify():
        try:
            assert Dock.Get()==220
            assert Commands.Search("Open notes")==["Open notes"]
            Commands.Choose()
            assert Tabs.Get()=="Notes"
            Sections.Toggle("Preferences")
            assert Sections.Expanded()==["Preferences"]
            Commands.Search("Toggle tools")
            Commands.Choose()
            assert Dock.Is_Collapsed()
            Commands.Choose()
            assert not Dock.Is_Collapsed()
            Commands.Search("Equal widths")
            Commands.Choose()
            assert abs(Split.Pane("First")._Width-Split.Pane("Second")._Width)<=1
            assert Split.Get()>200
            assert not Root._Error,Root._Error
            Passed.append(True)
            print("PASS",Mode,"nested SDK demo",flush=True)
        except Exception:
            traceback.print_exc()
        finally:
            if Mode=="TK":
                Root.Close()
                Root._App.ExitMainLoop()
            Done.set()
    Root.After(550,_Verify)

Root.Page(_Run)
if Mode=="TK":
    Root.Start()
else:
    Server = Root.Serve()
    try:
        with Client(Server.url):
            assert Done.wait(15)
    finally:
        Server.stop()
assert Passed
