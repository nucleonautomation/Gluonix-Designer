"""Exercise registered callback reload and debugger attachment in both preview processes."""
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import time
from T_Launches import Client
from Lib.L_Project import Create_Project, Save_Project, Project_Sources
from Lib.L_Preview import Preview, Temporary_Root

def _Exercise(Folder, Mode):
    Document = Create_Project(True)
    Button = next(Node for Node in Document["screens"][0]["nodes"] if Node["name"]=="Add")
    Page = Document["screens"][0]
    Page["code"] = Page["code"].replace("    Update(Root, min","    print('CALL', 'old')\n    Update(Root, min")
    Document["code"] += """
import os
import sys
import threading
def On_Ready(Root):
    print("Preview PID",os.getpid())
    Root.State["Sentinel"] = "preserved"
    def Check():
        if sys.gettrace() is None:
            Root.Timer(200, Check)
            return
        Root.Main.Add.Control._Click(None)
        threading.Thread(target=Worker, name="Worker A").start()
    Root.Timer(200, Check)

def Worker():
    print("WORKER")
"""
    File = Folder/Mode/"Main.py"
    Save_Project(Document,File)
    Sources = {Name:Item["code"] for Name,Item in Project_Sources(Document).items()}
    Sources["Screens/Main.py"] = Sources["Screens/Main.py"].replace("'old'","'updated'")
    Runner = Preview(False)
    Preview_PID = None
    Seen = set()
    with ExitStack() as Stack:
        Runner.Start(Document,File,Folder,Mode)
        Stack.callback(Runner.Stop)
        Runner.Configure_Preview(dict(enabled=True,widget=Button["id"]))
        Runner.Reload(dict(Sources,**{"main.py":Sources["main.py"]+"\nExtra = 1\n"}))
        End = time.monotonic()+40
        while time.monotonic()<End:
            for Line in Runner.Drain():
                if Line.startswith("Listening at "):
                    Stack.enter_context(Client(Line.split()[-1]))
                elif Line.startswith("Preview PID "):
                    # A Windows virtual environment may launch Python through a redirector.
                    Preview_PID = int(Line.split()[-1])
                elif Line.startswith("@GluonixMonitor "):
                    Data = json.loads(Line.partition(" ")[2])
                    if Data["properties"] and Data["widget"]==Button["id"] and "preserved" in Data["state"].get("Sentinel",""):
                        Seen.add("live")
                elif Line.startswith("Preview update skipped") and "outside" in Line:
                    Seen.add("reject")
                    Runner.Reload(Sources)
                elif Line.startswith("Reloaded functions 1"):
                    Seen.add("reload")
                    Runner.Configure_Preview(dict(points={},functions=["Worker"]),True)
                elif Line=="Debugger attached":
                    Seen.add("attach")
                elif Line=="CALL updated":
                    Seen.add("callback")
                elif Line.startswith("@Gluonix "):
                    Data = json.loads(Line[9:])
                    assert Data["thread"]=="Worker A" and Data["pid"]==Preview_PID,(Data["thread"],Data["pid"],Preview_PID)
                    Seen.add("thread")
                    Runner.Send("continue")
                elif Line=="WORKER":
                    Seen.add("resume")
                else:
                    print(Mode,Line[:180])
            if len(Seen)==7:
                print("PASS",Mode,sorted(Seen))
                return
            time.sleep(.03)
        raise AssertionError(Seen)

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=Temporary_Root) as Work:
        for Mode in ("TK","WB"):
            _Exercise(Path(Work),Mode)
