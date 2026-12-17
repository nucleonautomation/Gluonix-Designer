"""Exercise the new Python examples from isolated previews and source exports."""

import sys
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from contextlib import ExitStack

from T_Archive import _Browser
from T_Launches import Source_Root
from Lib.L_Project import Read_Project, Save_Project
from Lib.L_Preview import Preview, Export_Project

Probe = """
def On_Ready(Root):
    Main = Root.Main
    def _Click(Item):
        Item.Control._Bind_Input["On_Click"](None)
    def _Check():
        if hasattr(Main,"Customer"):
            Main.Customer.Set("Casey")
            Main.Phone.Set("5551234567")
            Main.Tools.Invoke(0)
            assert Main.Indicator.Get()=="Ready", (Main.Indicator.Get(), "Indicator")
            Main.Digits.Attach(Main.Hours)
            Main.Digits.Take_Focus()
            for Key in ("Clear","5","Done"):
                assert Main.Digits.Press(Key), ("Keypad target unavailable",Key)
            assert Main.Hours.Get()==5, (Main.Hours.Get(), "Hours")
            Main.Letters.Attach(Main.Notes)
            Main.Letters.Take_Focus()
            assert Main.Letters.Press("a")
            assert Main.Letters.Press("Done")
            assert Main.Notes.Get()=="a", (Main.Notes.Get(), "Notes")
            Main.Typeface.Open()._Panel._Choose("Apply")
            Main.Details.Edit("Work.Bay",8)
            assert Main.Details.Get("Work.Bay")==8, (Main.Details.Get("Work.Bay"), "Details")
            assert Main.Indicator.Get()=="Draft", (Main.Indicator.Get(), "Indicator")
        elif hasattr(Main, "Photo"):
            Size = Root.State["Image"].size
            _Click(Main.Rotate)
            assert Root.State["Image"].size == Size[::-1]
            for Item in (Main.Mirror,Main.Mono,Main.Bright,Main.Restore):
                _Click(Item)
            assert Root.State["Image"] is Root.State["Original"]
            if Base=="TK":
                from unittest.mock import patch
                with patch.object(Root.Root, "Folder", return_value=WORK_PATH):
                    _Click(Main.Export)
                    with Image.open(Path(WORK_PATH)/"Photo-1.png") as Picture:
                        assert Picture.size == Size
        elif hasattr(Main, "Video"):
            _Click(Main.Play)
        else:
            Main.Title.Set("Art Meetup")
            assert Main.Card.Headline.Get()=="Art Meetup"
            Main.Accent.Open().Commit("#FFD411")
            assert Main.Card.Config_Get("Background")["Background"]=="#FFD411"
            Main.When.Open().Commit("2028-02-29 16:15")
            assert Main.Card.Hour.Get()=="04:15 PM"
        Root.After(500,_Finish)
    def _Finish():
        if hasattr(Main,"Video"):
            from types import SimpleNamespace
            _Click(Main.Play)
            assert Root.State["Frame"]>0 and not Root.State["Playing"]
            Main.Progress.Control._Bind_Input["On_Click"](SimpleNamespace(x=336))
            assert Root.State["Frame"]==120
            _Click(Main.Restart)
            assert Root.State["Frame"]==0
        assert not Root.Root._Error, Root.Root._Error
        print("VERIFIED",flush=True)
    Root.After(300,_Check)
"""

def _Run(Mode, Folder, Example, Export):
    Runner = Preview(False)
    File = Source_Root / "Program" / Example / "Main.py"
    Document = Read_Project(File)
    Work = Folder / (Example + str(Export))
    Work.mkdir()
    Copy = Work / "Project/Main.py"
    Save_Project(Document,Copy,Resources=File.parent)
    assert Read_Project(Copy)==Document
    Document["code"] += Probe.replace("WORK_PATH",repr(str(Work)))
    try:
        if Export:
            Package = Export_Project(Document,Copy,Work)
            Runner._Process = subprocess.Popen([sys.executable,"-Bu","Main.py","--base",Mode,"--no-browser"],
                cwd=Package,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            threading.Thread(target=Runner._Reader,args=(Runner._Process,),daemon=True).start()
        else:
            Runner.Start(Document,Copy,Work,Mode)
        with ExitStack() as Stack:
            Limit = time.monotonic()+25
            while time.monotonic()<Limit:
                for Line in Runner.Drain():
                    print(Line,flush=True)
                    if Line.startswith("Listening at "):
                        Stack.enter_context(_Browser(Line.split()[-1]))
                    if Line=="VERIFIED":
                        print("PASS",Mode,Example,"export" if Export else "preview",flush=True)
                        return
                    if "Traceback" in Line or "Error:" in Line:
                        time.sleep(0.25)
                        raise AssertionError(list(Runner.Drain())[-10:])
                assert Runner.Running()
                time.sleep(0.05)
            raise TimeoutError(Example)
    finally:
        Runner.Dispose()

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=Source_Root/"Temp") as Directory:
        for Export in (False,True):
            for Example in ("Touch_Desk","Event_Card","Photo_Studio","Video_Player"):
                _Run(sys.argv[1],Path(Directory),Example,Export)
