"""Exercise actual TK editor gestures and linked project search on a disposable project."""
import sys
import tempfile
import traceback
from pathlib import Path
Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
from Lib.L_Project import Project_Sources

Folder = Path(tempfile.mkdtemp(dir=Source_Root/"Temp"))
Passed = []
Class_Text = """class Person:
    def Save(self, Value):
        'Store a value.'
        pass

class Customer(Person):
    def __init__(self):
        self.Balance = 0
    def Send(self):
        pass
Customer_Name = 'Test'
"""

def _Exercise(View):
    Root = View._Root
    def _Run():
        View._Open_Code()
        View._Edit_File(None,"Customers")
        View._Code.Set(Class_Text)
        View._Choose_File("main.py")
        def _Type(Host, Text):
            Host._Code.Set(Text)
            Host._Code._Editor.SetInsertionPoint(len(Text))
            Host._Code._Editor.native.update()
            Host._Code._Editor.native.focus_force()
            Host._Code._Editor.native.event_generate("<KeyRelease-a>")
        for Host in (View,View._Add_Group("Code",Floating=True)):
            _Type(Host,"Cu")
            assert not Host._Hints
            _Type(Host,"Cus")
            Names = [Row[0] for Row in Host._Candidates]
            assert "Customer_Name" in Names and "Customer" in Names,Names
            Host._Move_Hint(1)
            Host._Accept_Hint(Names.index("Customer_Name"))
            assert Host._Code.Get()=="Customer_Name"
            _Type(Host,"Active = Customer()\nActive.")
            Names = [Row[0] for Row in Host._Candidates]
            assert {"Balance","Send","Save"}<=set(Names),Names
            _Type(Host,"Active = Customer()\nActive.Save(")
            assert Host._Call_Info[0].Signature=="(Value)"
            Host._Dismiss_Hints()
            _Type(Host,"# Customer Customer\n# Customer\n")
            Host._Search_Code()
            Host._Find_Bar._Find.Set("Customer")
            Host._Find_Bar.Refresh()
            assert len(Host._Code._Editor.native.tag_ranges("found"))==6
            Host._Close_Search()
            Host._Find_Project("Customer",Replace=True)
            Panel = Host._Results
            Panel._Replace.Set("Client")
            Panel._Changed()
            yield 500
            assert len(Panel._Hits)==5,(Panel._Status,Panel._Hits)
            Panel._Select(1)
            assert Host._Code._Editor.GetSelection()==(11,19),Host._Code._Editor.GetSelection()
            Panel._Select(3)
            assert Host._Active_File=="Customers.py"
            Panel.Next(True)
            assert Host._Active_File=="main.py" and Panel._Current==2
            Panel._Apply(True)
            yield 350
            assert Host._Active_File=="Customers.py" and Panel._Current==2
            assert Project_Sources(View._Document)["main.py"]["code"]=="# Customer Customer\n# Client\n"
            Host._Step()
            Panel.Refresh(True)
            yield 350
            assert len(Panel._Hits)==5
            Panel._Toggle(0)
            Panel._Apply()
            assert Panel._Review and "Client" not in Host._Code.Get()
            Panel._Apply()
            yield 300
            Sources = Project_Sources(View._Document)
            assert "Client" in Host._Code.Get() and Sources["main.py"]["code"].startswith("# Customer Client")
            Host._Step()
            assert Project_Sources(View._Document)["Customers.py"]["code"]==Class_Text
            Panel.Close()
            Host._Jump("main.py")
        View._Close_Groups()
        Text = "# Token\n"+"# row\n"*120+"# Token\n"
        View._Code.Set(Text)
        View._Sync_Code()
        View._Search_Code()
        View._Find_Bar._Find.Set("Token")
        View._Find_Bar.Refresh()
        yield 450
        Editor = View._Code._Editor
        Rail = Editor._Rail
        assert Rail.winfo_ismapped() and len(Rail.find_all())>=2
        Search_Row = max(Row for Row,(Color,Item) in Editor._Targets.items() if Color in ("#ff7929","#dfb022"))
        Rail.event_generate("<Button-1>",x=2,y=Search_Row+1)
        yield 150
        assert Editor.GetSelection()==(Text.rindex("Token"),len(Text)-1),Editor.GetSelection()
        print("PASS TK clickable scrollbar")
        print("PASS TK threshold, cross-file names, inherited members, signature, tags, linked search, selective replacement and undo")
        assert not Root._Error,Root._Error
        Passed.append(True)
    Steps = _Run()
    def _Next():
        try:
            Delay = next(Steps)
        except StopIteration:
            pass
        except BaseException:
            traceback.print_exc()
        else:
            Root.After(Delay,_Next)
            return
        Root.Close()
        Root._App.ExitMainLoop()
    Root.After(350,_Next)

Designer.Launch("TK",Folder,Browser=False,On_Build=_Exercise)
sys.exit(0 if Passed else 1)
