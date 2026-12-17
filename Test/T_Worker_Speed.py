"""One million lines of generated Python. Never import the generated sources."""
from pathlib import Path
import sys
import tempfile
from threading import Event
from time import perf_counter
from concurrent.futures import CancelledError

Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Root))
from App.A_Pool import Workers
from App.A_Index_Worker import Parallel
from App.A_Matches import Options

def Run(Folder):
    Files = {f"Module_{Number}.py":f"def Value_{Number}():\n    return {Number}\n"+("# include calculations\n"*397)+"# final line\n" for Number in range(2500)}
    Pool = Workers({"performance":"Balanced"})
    try:
        for Label in ["cold","cached"]:
            Start = perf_counter()
            Progress = []
            Rows = Parallel(Pool,Folder,Files,0,len(Files),lambda *Values:Progress.append(Values))
            assert [Row[2] for Row in Progress]==list(range(1,2501))
            assert len(Rows)==2500 and sum(Item[1] for Item in Rows.values())==(0 if Label=="cold" else 2500),(len(Rows),Progress[-1])
            print(Label,"1000000 lines",round(perf_counter()-Start,3),"seconds",flush=True)
        Start = perf_counter()
        Results = Pool.Submit("Search",[Files,Options("final line","end",Replace=True),None]).result(60)
        assert len(Results)==2500 and Results[-1][3]==400
        Replaced = Pool.Submit("Replace",[Files,Results]).result(60)
        assert len(Replaced)==2500 and all(Value.endswith("# end\n") for Value in Replaced.values())
        print("Search and replace",round(perf_counter()-Start,3),"seconds",flush=True)
        Cancel = Event()
        Pending = Pool.Submit("Search",[Files,Options("include"),None],Cancel=Cancel,Report=lambda *Args:Cancel.set())
        try:
            Pending.result(40)
        except CancelledError:
            pass
        else:
            raise AssertionError("Cancellation was missed.")
        assert len(Pool.Submit("Search",[{"A":"find"},Options("find"),None]).result(10))==1
        print("PASS cancellation and worker restart. Peak sampled Designer process and workers",Pool._Peak,"MiB",len(Pool._Channels),"worker slots")
    finally:
        Pool.Close()

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=Root/"Temp") as Directory:
        Run(Path(Directory))
