"""Keep preview state while updating and reverting a visual property."""

from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
import time

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
from T_Launches import Client
from Lib.L_Project import Create_Project
from Lib.L_Preview import Preview

def _Exercise(Backend, Folder):
    Preview_Process = Preview(False)
    Document = Create_Project(True)
    Document["code"] += """
def On_Ready(Root):
    Root.State['ticks'] = 0
    def _Check():
        Root.State['ticks'] += 1
        print('Value',Root.Main.Title.Get(),Root.State['ticks'],flush=True)
        Root.After(90,_Check)
    _Check()
"""
    Props = Document["screens"][0]["nodes"][1]["props"]
    Preview_Process.Start(Document,None,Folder,Backend)
    try:
        End = time.monotonic()+35
        Phase = 0
        with ExitStack() as Stack:
            while Preview_Process.Running() and time.monotonic()<End:
                for Message in Preview_Process.Drain():
                    if Message.startswith("Listening at "):
                        Stack.enter_context(Client(Message.split()[-1]))
                    if "Error" in Message or "Traceback" in Message:
                        raise AssertionError(Message)
                    if Phase==0 and Message.startswith("Value Water tracker"):
                        Props["Value"] = "Updated"
                        Preview_Process.Update_Properties(Document)
                        Phase = 1
                    elif Phase==1 and Message.startswith("Value Updated"):
                        Count = int(Message.split()[-1])
                        Props["Value"] = "Water tracker"
                        Preview_Process.Update_Properties(Document)
                        Phase = 2
                    elif Phase==2 and Message.startswith("Value Water tracker"):
                        assert int(Message.split()[-1])>Count
                        print("PASS",Backend,"live properties and revert with state")
                        return
                time.sleep(0.06)
        raise AssertionError((Backend,Phase))
    finally:
        Preview_Process.Dispose()

if __name__=="__main__":
    Temporary = Source_Root/"Temp"
    Temporary.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Temporary) as Folder:
        for Backend in ("TK","WB"):
            _Exercise(Backend,Path(Folder))
