"""Exercise Designer-generated source, packaged source and debugger on both runtimes."""

import json
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import ExitStack
from pathlib import Path

from T_Launches import Client
from test_Studio import Example
from Lib.L_Project import Read_Project, Save_Project
from Lib.L_Preview import Export_Project, Preview, Temporary_Root

def _Verify(Runner, Debug):
    Seen = set()
    Limit = time.monotonic()+32
    Stops = []
    Browser = False
    with ExitStack() as Stack:
        while time.monotonic()<Limit:
            for Line in Runner.Drain():
                print(Line[:220], flush=True)
                if Line.startswith("Listening at "):
                    Browser = True
                    Stack.enter_context(Client(Line.split()[-1]))
                if Line.startswith("@Gluonix "):
                    Data = json.loads(Line[9:])
                    Stops.append(Data["line"])
                    if Browser:
                        assert Data["application"]["Size"]==[1360,840]
                    assert Data["values"]["Local"] in ("42","43")
                    Runner.Send("next" if len(Stops)==1 else "continue")
                if Line.startswith("PASS "):
                    Seen.add(Line)
                if "Traceback" in Line or "Error:" in Line:
                    raise AssertionError(Line)
            if Seen == {"PASS timer", "PASS dispatch", "PASS task", "PASS widgets"}:
                assert len(Stops) == (2 if Debug else 0), Stops
                return
            if not Runner.Running():
                raise AssertionError("Unexpected exit")
            time.sleep(0.08)
        raise TimeoutError(Seen)

def _Exercise(Folder):
    Document = Example()
    Document["code"] += """
def On_Start(Root):
    assert Root.Main.Summary.Count is not Root.Main.Card_1.Count
    assert Shared_Value() == 42
    Root.Set_Theme("Dark")
    assert Root.Theme.Primary == "#9387FF"
    Add_Glass(Root, Root.Main.Add, None)
    assert Root.Main.Summary.Count.Get() == "4 of 8 glasses"
    assert Root.Main.Card_1.Count.Get() == "3 of 8 glasses"
    Root.Screen_State["Main"]["Ready"] = True
    print("PASS widgets")

def On_Ready(Root):
    assert Root.Screen_State["Main"]["Ready"]
    Root.Dispatch_UI(lambda: print("PASS dispatch"))
    Root.Task(Shared_Value, lambda Value: print("PASS task") if Value == 42 else None)
    Root.Timer(450, Check_Timer)

def Check_Timer():
    Local = 42
    Local += 1
    print("PASS timer")
"""
    Number = Document["code"].splitlines().index("    Local += 1")+1
    File = Folder/"Project/Main.py"
    Save_Project(Document,File)
    Saved = Read_Project(File)
    assert Document == Saved
    Output = Export_Project(Saved,File,Folder)
    for Mode in ("TK","WB"):
        for Source in (File.parent, Output, None):
            Runner = Preview(False)
            try:
                print("Testing",Mode,Source or "debug preview",flush=True)
                if Source:
                    Runner._Process = subprocess.Popen([sys.executable,"-Bu","Main.py","--base",Mode,"--no-browser"],
                        cwd=Source, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                    threading.Thread(target=Runner._Reader,args=(Runner._Process,),daemon=True).start()
                else:
                    Runner.Start(Saved,File,Folder,Mode,dict(points={"main.py":[Number]}, watch=["Local"]))
                _Verify(Runner, Source is None)
            finally:
                Runner.Stop()

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
        _Exercise(Path(Folder))
