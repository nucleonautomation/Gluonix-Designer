"""Verify real Play, Pause, Resume and Stop against timed TK and WB previews."""

import json
import sys
import time
from contextlib import ExitStack
from types import SimpleNamespace
from T_Designer_Motion import Main
from T_Launches import Client
from Lib.L_Project import Create_Project

def Exercise(Editor, Mode):
    def _Click(Panel, Tip):
        for Box,Action,Drag in Panel._Hits:
            if Panel._Tips.get(Box)==Tip:
                X,Y,Width,Height = Box
                Event = SimpleNamespace(x=X+Width//2,y=Y+Height//2)
                Panel._Down(Event)
                Panel._Up(Event)
                return
        raise AssertionError((Tip,Panel._Tips))
    def _Wait(Check):
        Start = time.monotonic()
        while not Check():
            assert time.monotonic()-Start<24,Editor._Messages[-12:]
            yield 80
    def _Pulses():
        return Signal.stat().st_size if Signal.is_file() else 0
    def _Select(Label):
        yield from _Wait(lambda:"Settings" in Editor._Top._Tips.values())
        _Click(Editor._Top,"Settings")
        yield 200
        _Click(Editor._Dialog,"Run & Debug")
        yield 200
        _Click(Editor._Dialog._Content,Label)
        _Click(Editor._Dialog._Content,"Save")
        yield 200
        assert Editor._Dialog is None
    Runner = Editor._Runner
    try:
        for Label,Target in (("Native","TK"),("Web app","WB")):
            Signal = Editor._Path.parent/(Target+".txt")
            Editor._Document["code"] = f"""
def On_Start(Root):
    def Pulse():
        with open({str(Signal)!r},"a") as Stream:
            Stream.write("x")
        Root.After(80,Pulse)
    Pulse()
"""
            Original = json.dumps(Editor._Document)
            yield from _Select(Label)
            assert json.dumps(Editor._Document)==Original
            assert json.loads(Editor._Settings.read_text(encoding="utf-8"))["preview_targets"][str(Editor._Path.resolve())]==Target
            Editor._Load_Preview_Target(None)
            assert Editor._Preview_Target is None
            Editor._Load_Preview_Target(Editor._Path)
            assert Editor._Target==Target
            assert not any(Name in Editor._Top._Tips.values() for Name in ("Native","Web app","Stop preview"))
            Play_Box = next(Box for Box,Tip in Editor._Top._Tips.items() if Tip=="Play · "+Label)
            _Click(Editor._Top,"Play · "+Label)
            with ExitStack() as Sessions:
                if Target=="WB":
                    def _URL():
                        return next((Line.split()[-1] for Line in Editor._Messages if Line.startswith("Listening at ")),None)
                    yield from _Wait(_URL)
                    Sessions.enter_context(Client(_URL()))
                yield from _Wait(lambda:_Pulses()>=3 and "Pause preview" in Editor._Top._Tips.values())
                assert Editor._Top._Tips[Play_Box]=="Pause preview"
                Process = Runner._Process
                _Click(Editor._Top,"Pause preview")
                assert Runner.Suspended() and Process.poll() is None
                yield 180
                Before = _Pulses()
                yield 460
                assert _Pulses()==Before
                _Click(Editor._Top,"Resume preview")
                yield from _Wait(lambda:_Pulses()>Before+1)
                assert Runner._Process is Process and not Runner.Suspended()
                _Click(Editor._Top,"Pause preview")
                yield 220
                _Click(Editor._Top,"Stop preview")
                assert not Runner.Running() and not Runner.Suspended()
                yield 260
                assert "Play · "+Label in Editor._Top._Tips.values()
            print("PASS",Mode,"Designer to",Target,"preview, settings persistence, timer pause, same process resume and stop while paused")
        First = Editor._Project_Index
        Editor._Add_Project(dict(Create_Project(),title="Second"))
        assert Editor._Path is None and Editor._Preview_Target is None
        yield from _Select("Native")
        Second = Editor._Project_Index
        assert Editor._Target=="TK"
        assert Editor._Activate_Project(First) and Editor._Target=="WB"
        assert Editor._Activate_Project(Second) and Editor._Target=="TK"
        assert Editor._Save(Agent=True)
        Targets = json.loads(Editor._Settings.read_text(encoding="utf-8"))["preview_targets"]
        assert Targets[str(Editor._Path.resolve())]=="TK"
        assert Targets[str(Editor._Project(First)._Path.resolve())]=="WB"
        print("PASS",Mode,"independent project tabs and first save")
    finally:
        Runner.Stop()

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
