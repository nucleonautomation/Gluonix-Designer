"""Drive the preview protocol over real TK and WB sessions in a disposable folder."""
import json
from pathlib import Path
import tempfile
import time
from contextlib import ExitStack
from T_Launches import Client
from test_Studio import Example
from Lib.L_Preview import Preview, Temporary_Root
from Lib.L_Project import Save_Project

def _Exercise(Folder, Mode):
    Document = Example()
    Document["code"] += """
def On_Ready(Root):
    Root.State["Checking"] = True
    Root.Timer(500, lambda: Root.Main.Add.Control._Click(None))
    Root.Timer(700, Probe)

def Probe():
    Result = Calculate()
    print("RESULT",Result)
    try:
        raise ValueError("caught probe")
    except ValueError:
        print("HANDLED")

def Calculate():
    Items = {"count":[1,2]}
    for Local in range(3):
        Value = Local
    return Value
"""
    File = Folder/Mode/"Main.py"
    Save_Project(Document,File)
    Lines = Document["code"].splitlines()
    Row = Lines.index("        Value = Local")+1
    Log = Row+1
    Settings = dict(points={"main.py":[Row,Log]},watch=["Items['count'][1]"],exceptions=True,functions=["Calculate"],exception_names=["ValueError"],
                    rules={"main.py#"+str(Row):{"if":"Local == 2","hit":2},"main.py#"+str(Log):{"log":"Reached"}})
    Runner = Preview(False)
    Replies = [{"until":["main.py",Row-1]},"continue",{"inspect":"Items['count']"},{"frame":1},{"frame":0},{"set":"Local","value":"87"},"out","continue","continue"]
    Stops = []
    Report = set()
    with ExitStack() as Stack:
        Runner.Start(Document,File,Folder,Mode,dict(points={}))
        Stack.callback(Runner.Stop)
        Runner.Configure_Preview(dict(enabled=True))
        Runner.Configure_Preview(Settings,True)
        End = time.monotonic()+22
        while time.monotonic()<End:
            for Line in Runner.Drain():
                print(Mode,Line[:160],flush=True)
                if Line.startswith("Listening at "):
                    Stack.enter_context(Client(Line.split()[-1]))
                elif Line.startswith("@GluonixMonitor "):
                    Sample = json.loads(Line.partition(" ")[2])
                    if Sample["state"].get("Checking")=="True" and any(Call[1]=="Calculate" for Call in Sample["calls"]):
                        Report.add("sample")
                    if Sample["events"] and Sample["widget"] and Sample["properties"] and Sample["handlers"]:
                        Report.add("event")
                elif Line.startswith("@Gluonix "):
                    Data = json.loads(Line[9:])
                    Stops.append(Data)
                    Reply = Replies.pop(0)
                    Runner.Send(Reply if isinstance(Reply,str) else json.dumps(Reply))
                elif "Reached" in Line:
                    Report.add("log")
                elif "RESULT 87" in Line:
                    Report.add("edit")
                elif "HANDLED" in Line:
                    Report.add("exception")
                elif "Traceback" in Line or "Monitor skipped" in Line:
                    raise AssertionError(Line)
            if not Replies and len(Report)==5:
                assert Stops[0]["threads"] and Stops[0]["reason"]=="Function   Calculate"
                assert Stops[1]["reason"]=="Run to cursor"
                Stops = Stops[2:]
                assert "hit 3" in Stops[0]["reason"] and Stops[0]["values"]["Items['count'][1]"]=="2"
                assert len(Stops[1]["children"])==2 and Stops[2]["frame"]==1
                assert Stops[4]["values"]["Local"]=="87" and Stops[5]["stack"][0][2]=="Probe"
                assert "ValueError" in Stops[6]["reason"]
                Runner.Configure_Preview(dict(enabled=False))
                print("PASS",Mode,"live settings, conditional hits, watches, frame selection, local edit, step out, logpoint, exception, widget details, events and profiler")
                return
            time.sleep(.05)
        raise AssertionError((Report,len(Stops)))

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=Temporary_Root) as Work:
        for Mode in ("TK","WB"):
            _Exercise(Path(Work),Mode)
