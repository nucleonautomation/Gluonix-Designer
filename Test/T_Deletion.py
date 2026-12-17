"""Exercise real Designer deletion, code buffers, review choices and history."""
from copy import deepcopy
import sys
from types import SimpleNamespace
from T_Designer_Motion import Main
from Lib.L_Project import Create_Project, Project_Sources

def Exercise(View, Mode):
    def _Choose(Label):
        Menu = View._Dialog
        assert Menu,View._Messages
        Menu._Widget.Update()
        Box = next(Box for Box,Tip in Menu._Tips.items() if Tip==Label)
        Event = SimpleNamespace(x=Box[0]+Box[2]//2,y=Box[1]+Box[3]//2)
        Menu._Down(Event)
        Menu._Up(Event)
    View._Reset(Create_Project(True))
    Add = View._Page["nodes"][-2]["id"]
    View._Select(Add)
    View._Delete()
    assert not View._Dialog and "def Add_Glass" not in View._Page["code"]
    assert "def Reset_Goal" in View._Page["code"]
    View._Step()
    View._Select(Add)
    View._Duplicate()
    View._Delete()
    assert "def Add_Glass" in View._Page["code"]
    View._Select(View._Page["nodes"][3]["id"])
    View._Delete()
    _Choose("Cancel")
    assert len(View._Page["nodes"])==9
    print("PASS",Mode,"starter, duplicate and remaining references")
    View._Reset(Create_Project())
    View._Insert("Frame")
    Parent = View._Node["id"]
    View._Insert("Button")
    Child = View._Node["id"]
    View._Handler("On_Click")
    View._Navigate(0,"Split",Parent)
    yield 200
    Before = deepcopy(View._Document)
    View._Delete()
    assert not View._Dialog and not View._Page["nodes"] and not View._Code.Get()
    View._Step()
    assert View._Document==Before and "def Button_1_On_Click" in View._Code.Get()
    View._Step(True)
    assert not View._Page["nodes"] and not View._Code.Get()
    View._Step()
    View._Select(Parent)
    Text = View._Code.Get().replace("pass","print('my work')")+"\ndef Keep(): return 42\n"
    View._Code.Set(Text)
    View._Delete()
    _Choose("Cancel")
    assert View._Code.Get()==Text and len(View._Page["nodes"])==2
    View._Delete()
    _Choose("Delete controls only")
    assert View._Code.Get()==Text and not View._Page["nodes"]
    View._Step()
    View._Select(Parent)
    View._Delete()
    View._Code.Set(Text+"# new edit\n")
    _Choose("Delete controls and code")
    assert len(View._Page["nodes"])==2
    View._Delete()
    _Choose("Delete controls and code")
    assert not View._Page["nodes"] and "print(" not in View._Code.Get()
    assert "def Keep(): return 42\n# new edit" in View._Code.Get()
    View._Step()
    assert View._Code.Get()==Text+"# new edit\n" and View._Page["nodes"][1]["id"]==Child
    View._Navigate(0,"Design",Parent)
    View._Cut()
    assert not View._Page["nodes"] and "print(" in View._Page["code"]
    View._Paste()
    assert View._Page["nodes"][1]["events"]["On_Click"]=="Button_1_On_Click"
    print("PASS",Mode,"nested deletion, split, cancel, keep, stale edit, cleanup, undo, redo and cut")
    View._Reset(Create_Project())
    View._Insert(("Loading_Panel",False,"insert"))
    File = View._Node["template"]["file"]
    View._Cut()
    View._Paste()
    assert [Item["name"] for Item in View._Document["scripts"]]==[File]
    View._Duplicate()
    Copy = View._Node["template"]["file"]
    assert Copy!=File
    View._Delete()
    assert File in Project_Sources(View._Document) and Copy not in Project_Sources(View._Document)
    View._Navigate(0,"Split",View._Page["nodes"][0]["id"])
    View._Choose_File(File)
    yield 200
    Original = View._Code.Get()
    View._Delete()
    assert not View._Page["nodes"] and File not in Project_Sources(View._Document)
    assert View._Active_File=="Screens/Main.py"
    View._Step()
    assert View._Active_File==File and View._Code.Get()==Original
    View._Select(View._Page["nodes"][0]["id"])
    View._Code.Set(Original+"\ndef Preserve(): return 42\n")
    View._Delete()
    _Choose("Delete controls and code")
    assert "def Preserve" in View._Code.Get() and "class Loading_Panel" not in View._Code.Get()
    print("PASS",Mode,"independent template copies, cut, open script removal and mixed script preservation")
    View._Reset(Create_Project())
    View._Insert(("Login_Form",True,"insert"))
    View._Set_Selection([])
    View._Insert(("Login_Form",True,"insert"))
    Before = deepcopy(View._Document)
    View._Delete()
    assert len(View._Document["scripts"])==1 and not View._Dialog
    View._Select(View._Page["nodes"][0]["id"])
    View._Delete()
    assert "scripts" not in View._Document and not View._Page["nodes"]
    View._Step()
    View._Step()
    assert View._Document==Before
    print("PASS",Mode,"linked template file protected until last instance and restored on undo")

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
