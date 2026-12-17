"""Drive real preview processes from the Designer editor and inspect the paused session."""

import sys
import time
from types import SimpleNamespace
from contextlib import ExitStack
from T_Designer_Motion import Main
from T_Launches import Client

Source = """def Double(Value):
    Product = Value * 2
    return Product

def On_Start(Root):
    Count = 3
    Total = Double(Count)
    Answer = Total + 1
    print("FINISHED", Answer)
"""

def Exercise(Editor, Mode):
    def _Wait(Check, Description):
        Limit = time.monotonic()+18
        while not Check():
            assert time.monotonic()<Limit,(Description,Editor._Messages[-8:],getattr(Editor,"_Pause_Data",{}),Editor._Root._Error)
            yield 70
    def _URL():
        return next((Line.split()[-1] for Line in Editor._Messages if Line.startswith("Listening at ")),None)
    def _Click(Panel, Label):
        for Box,Action,Drag in Panel._Hits:
            if Panel._Tips.get(Box,"").split("   ")[0]==Label:
                X,Y,Width,Height = Box
                Event = SimpleNamespace(x=X+Width//2,y=Y+Height//2)
                Panel._Down(Event)
                Panel._Up(Event)
                return
        raise AssertionError((Label,Panel._Tips))
    def _Key(Number, Shift=False):
        if Mode=="TK":
            Text = Editor._Code._Editor.native
            Text.focus_force()
            Text.event_generate("<"+("Shift-" if Shift else "")+"KeyPress-F"+str(Number)+">")
        elif Number==9:
            Editor._Breakpoint()
        else:
            Label = "Step out" if Shift else {5:"Continue" if getattr(Editor,"_Paused",False) else "Start debugging",10:"Step over",11:"Step into"}[Number]
            _Click(Editor._Output,Label)
    def _Pause(Line, Name, Value):
        yield from _Wait(lambda:getattr(Editor,"_Paused",False),"stop on "+str(Line))
        Data = Editor._Pause_Data
        assert Data["file"]=="main.py" and Data["line"]==Line,Data
        assert Data["values"][Name]==Value,Data
        assert Editor._Console_Tab=="Debug"
        assert Editor._Launch_Task._State=="Completed",Editor._Launch_Task._State
        yield 260
        Code = Editor._Code._Editor
        Note = Code._Debug_Note if Mode=="TK" else Code.extra["debug_note"]
        assert Note and Note[0]==Line,Note
        assert Code.GetSelection()[0]==sum(map(len,Source.splitlines(True)[:Line-1])),Code.GetSelection()
        assert "Continue debugging" in Editor._Top._Tips.values()
        print("PASS",Mode,Target,"stopped",Line,Data["reason"],Name,Value,flush=True)
    Runner = Editor._Runner
    try:
        Editor._Debug_Send("next")
        assert not Runner.Running()
        Editor._Document["code"] = Source
        Editor._Jump("main.py",7)
        yield 550
        _Key(9)
        yield 320
        assert Editor._Breakpoints.get("main.py")==[7],Editor._Breakpoints
        if Mode=="TK":
            Code = Editor._Code._Editor
            Line = Code.native.dlineinfo("7.0")
            Code.native.mark_set("insert","1.0")
            for Expected in ([],[7]):
                Code.gutter.event_generate("<Button-1>",x=9,y=Line[1]+5)
                yield 250
                assert Editor._Breakpoints["main.py"]==Expected
                assert bool(Code.gutter.find_withtag("breakpoint"))==bool(Expected)
        Editor._Watch = ["Count"]
        for Target in ("TK","WB"):
            Editor._Change_Target(Target)
            Editor._Messages.clear()
            Editor._Panel_Tab("Debug")
            yield 300
            with ExitStack() as Sessions:
                _Key(5)
                yield from _Wait(Runner.Running,"F5 start")
                if Target=="WB":
                    yield from _Wait(_URL,"web listen")
                    Socket = Sessions.enter_context(Client(_URL(),Wait_For_Frame=False))
                yield from _Pause(7,"Count","3")
                _Key(11)
                yield 230
                yield from _Pause(2,"Value","3")
                _Key(10)
                yield 230
                yield from _Pause(3,"Product","6")
                _Key(11,True)
                yield 230
                yield from _Pause(8,"Total","6")
                _Key(5)
                yield from _Wait(lambda:any("FINISHED 7" in Line for Line in Editor._Messages),"continue")
                assert not Editor._Paused
                if Target=="WB":
                    assert Socket.recv(timeout=6)
            Editor._Stop_Preview()
            yield 320
        Editor._Jump("main.py",7)
        yield 200
        _Key(9)
        yield 200
        assert not Editor._Breakpoints["main.py"]
        print("PASS",Mode,"F9 removed breakpoint")
        Screen = "Screens/"+Editor._Page["name"]+".py"
        Editor._Code.Set("def On_Start(Root):\n    Root.Timer(250, Tick, Repeat=True)\n")
        Editor._Document["screens"][0]["code"] = """def Tick():
    Number = 5
    Total = Number + 1
    Result = Total * 2
    return Result
"""
        Editor._Jump(Screen,3)
        yield 250
        _Key(9)
        yield 220
        Editor._Jump("main.py",1)
        Editor._Change_Target(Mode)
        Editor._Messages.clear()
        yield 300
        with ExitStack() as Sessions:
            _Click(Editor._Top,"Play · "+Editor._Target_Label())
            if Mode=="WB":
                yield from _Wait(_URL,"web listen")
                Sessions.enter_context(Client(_URL()))
            yield from _Wait(lambda:"Application ready ("+Mode+")" in Editor._Messages,"ordinary preview")
            Editor._Panel_Tab("Debug")
            yield 250
            Label,Tip,Attach = Editor._Debug_Rows()[0]
            assert Tip=="Attach debugger",Label
            Attach()
            yield from _Wait(lambda:Editor._Paused,"attach breakpoint")
            assert Editor._Active_File==Screen and Editor._Pause_Data["line"]==3,Editor._Pause_Data
            Editor._Jump(Screen,5)
            yield 250
            _Click(Editor._Output,"Run to cursor")
            yield from _Wait(lambda:Editor._Pause_Data["line"]==5,"run to cursor")
            assert Editor._Pause_Data["values"]["Result"]=="12"
            assert Editor._Pause_Data["reason"]=="Run to cursor"
            _Click(Editor._Top,"Stop preview")
            yield 250
            assert not Runner.Running() and not Editor._Paused
            Code = Editor._Code._Editor
            assert not (Code._Debug_Note if Mode=="TK" else Code.extra["debug_note"])
            print("PASS",Mode,"attach to regular preview, screen breakpoint, run to cursor and stop while paused")
    finally:
        Runner.Stop()

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
