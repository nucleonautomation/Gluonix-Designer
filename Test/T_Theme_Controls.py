"""Switch palettes on the project controls, with the graphics-only Scene excluded."""

import sys
import threading
import traceback
from pathlib import Path
from tempfile import TemporaryDirectory
from T_Launches import Client, Source_Root
from Lib.L_Project import Create_Project, Create_Widget, Widget_Kinds, Require_Project
from Lib.L_Runtime import Application
import UI

Mode = sys.argv[1]
Done, Passed = threading.Event(), []
Root = UI.GUI(Base=Mode,Width=580,Height=430,Use_Client_Area=True,Port=0,IP="127.0.0.1",HTTPS=False,Error_Log=False)

def _Build():
    def _Run():
        try:
            Document = Create_Project()
            Page = Document["screens"][0]
            for Index,Kind in enumerate(sorted(set(Widget_Kinds)-{"Scene"})):
                Page["nodes"].append(Create_Widget(Kind,"Field_"+Kind,10+Index%5*35,10+Index//5*12))
            Require_Project(Document)
            Window = Application(Root,Document,Folder,Folder/"Main.py")
            for Name in ("Dark","Light","Auto"):
                Window.Set_Theme(Name)
                assert Window.Inspect()["Theme_Mode"]==Name
                assert not Root._Error,Root._Error[-4:]
            Passed.append(True)
            print("PASS",Mode,len(Page["nodes"]),"controls")
        except Exception:
            traceback.print_exc()
        finally:
            Done.set()
            if Mode=="TK":
                Root.Close()
                Root._App.ExitMainLoop()
    Root.After(400,_Run)

Root.Page(_Build)
with TemporaryDirectory(dir=Source_Root/"Temp") as Directory:
    Folder = Path(Directory)
    if Mode=="TK":
        Root.Start()
    else:
        Server = Root.Serve()
        try:
            with Client(Server.url):
                assert Done.wait(25)
        finally:
            Server.stop()
assert Passed
