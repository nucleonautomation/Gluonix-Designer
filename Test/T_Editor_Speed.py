"""Measure the shared analysis engine on generated text, without launching user programs."""
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
from App.A_Matches import Options, Search
from App.A_Symbols import Project_Index, Ranked

def _Measure(Action, Count=5):
    Samples = []
    for Step in range(Count):
        Start = perf_counter()
        Result = Action()
        Samples.append((perf_counter()-Start)*1000)
    return Result,round(median(Samples),2)

def _Check(Size):
    Files = {f"Script_{Number}.py":"".join(f"def Calculate_{Number}_{Index}(Price):\n    Total = Price * 2\n    return Total\n# End\n" for Index in range(250))
             for Number in range(Size//1000)}
    Index,Cold = _Measure(lambda:Project_Index().Update(Files),1)
    Original = Index._Files["Script_1.py"]
    def _Edit():
        Files["Script_0.py"] += "# change\n"
        return Index.Update(Files)
    Updated,Edit = _Measure(_Edit)
    assert Original is Updated._Files["Script_1.py"]
    Values,Names = _Measure(lambda:Ranked(Index.Visible("Script_0.py",2,"Calculate_1_1"),"Calculate_1_1"))
    assert Values[0].Name=="Calculate_1_1"
    Hits,Elapsed = _Measure(lambda:Search(Files,Options("Calculate_1_1")))
    assert len(Hits)==111
    print(f"{Size} lines   cold {Cold} ms   one-file update {Edit} ms   cached names {Names} ms   search {Elapsed} ms",flush=True)

if __name__=="__main__":
    for Size in (10000,100000,500000):
        _Check(Size)
