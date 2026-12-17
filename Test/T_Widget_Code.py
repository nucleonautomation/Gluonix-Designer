"""Screen and app source ownership, tab layout and two-way navigation."""
from copy import deepcopy
import sys
from types import SimpleNamespace
from T_Designer_Motion import Main
from T_Workspace_Tools import _Wait
from Lib.L_Project import Create_Project, Create_Screen, Create_Widget, Save_Project

def _Click(Panel, Tip):
    Box = next(Box for Box,Label in Panel._Tips.items() if Label==Tip)
    Event = SimpleNamespace(x=Box[0]+Box[2]//2,y=Box[1]+Box[3]//2)
    Panel._Down(Event)
    Panel._Up(Event)

def Exercise(View, Mode):
    from App.A_Code_Picker import Focus_Code
    Document = Create_Project(True)
    Page = Document["screens"][0]
    assert "def Add_Glass" in Page["code"] and "def Add_Glass" not in Document["code"]
    Keys = {Item["name"]:Item["id"] for Item in Page["nodes"]}
    Other = Create_Screen("Other")
    Shared = Create_Widget("Button","Add",10,10)
    Other["nodes"].append(Shared)
    Document["screens"].append(Other)
    Document["scripts"] = [dict(name="Shared.py",code="raise AssertionError('inert')\ndef Run_Shared(Root, Widget, Event):\n    pass\n")]
    Document["scripts"].append(dict(name="Isolated.py",code="# Gluonix template class\ndef On_Start(Root): pass\ndef Existing(Root): pass\n"))
    File = View._Folder/"Navigation/Main.py"
    Save_Project(Document,File)
    View._Add_Project(Document,File)
    View._Select(Keys["Add"])
    Before = deepcopy(View._Document)
    yield 200
    _Click(View._Tabs,"Code")
    yield 250
    assert View._Active_File=="Screens/Main.py" and not View._Screen_Tabs._Display
    assert View._File_Tabs.Parent is View._Tabs and View._Code._Top==0
    assert View._Code._Height==View._Stage._Canvas_Height
    def _Selected():
        return View._Code.Get()[slice(*View._Code._Editor.GetSelection())]
    _Click(View._Toolbar,"Go to selected widget code")
    yield from _Wait(lambda:_Selected()=="Add_Glass","handler")
    _Click(View._Toolbar,"Show widget in Design")
    assert View._Board and View._Node["id"]==Keys["Add"] and not View._Code
    View._Select(Keys["Count"])
    View._Widget_Code()
    yield from _Wait(lambda:View._Code and _Selected()=="Main.Summary.Count","reference")
    Position = View._Code.Get().index("Count.Set")+7
    Focus_Code(View._Code._Editor,Position,Position)
    View._Show_Widget_At_Caret()
    assert View._Board and View._Node["id"]==Keys["Count"]
    assert View._Document==Before
    print("PASS",Mode,"one tab row, handler and reference round trips without changes")
    View._Select(Keys["Hint"])
    View._Widget_Code()
    yield from _Wait(lambda:View._Dialog,"unbound event options")
    assert View._Document==Before
    View._Dialog.Choose(View._Dialog.Results().index("Create On_Click"))
    assert View._Active_File=="Screens/Main.py" and _Selected()=="pass"
    View._Startup()
    assert View._Active_File=="main.py" and "def On_Start" in View._Code.Get()
    View._Navigate(0,"Split",Keys["Add"])
    yield 200
    assert View._Screen_Tabs._Display and View._File_Tabs.Parent is View._Tabs
    assert View._File_Tabs._Left>=View._Screen_Tabs._Left+View._Screen_Tabs._Width
    Position = View._Code.Get().index("Reset_Goal")
    Focus_Code(View._Code._Editor,Position,Position)
    View._Show_Widget_At_Caret()
    assert View._Code_Host and View._Node["id"]==Keys["Reset"],(View._Node["name"],View._Code._Editor.GetSelection(),Position)
    View._Navigate(0,"Design",Keys["Add"])
    View._Node["events"]["On_Release"] = "Run_Shared"
    View._Document["screens"][1]["nodes"][0]["events"]["On_Click"] = "Run_Shared"
    View._Widget_Code()
    yield from _Wait(lambda:View._Dialog,"multiple handlers")
    Menu = View._Dialog
    Menu.Choose(next(Index for Index,Label in enumerate(Menu.Results()) if "Run_Shared" in Label))
    assert View._Active_File=="Shared.py" and _Selected()=="Run_Shared"
    View._Code.Set(View._Code.Get()+"# unsaved\n")
    Position = View._Code.Get().index("pass")
    Focus_Code(View._Code._Editor,Position,Position)
    View._Show_Widget_At_Caret()
    assert set(View._Dialog.Results())=={"Main.Add","Other.Add"}
    View._Dialog.Choose(View._Dialog.Results().index("Other.Add"))
    assert View._Node["id"]==Shared["id"] and View._Screen_Index==1
    assert View._Document["scripts"][0]["code"].endswith("# unsaved\n")
    View._Document["code"] += "\ndef Existing(Root, Widget, Event):\n    pass\n"
    View._Node["events"]["On_Click"] = "Existing"
    View._Widget_Code()
    yield from _Wait(lambda:View._Code and _Selected()=="Existing","existing app handler")
    assert View._Active_File=="main.py"
    print("PASS",Mode,"unbound widget, startup, split, shared callbacks, unsaved edits and existing app code")
    View._Code.Set(View._Code.Get()+"\ndef Old_Helper(App):\n    App.Widgets['Title'].Get()\n")
    View._Navigate(0,"Design",Keys["Title"])
    View._Widget_Code()
    yield from _Wait(lambda:View._Code and View._Active_File=="main.py","legacy widget lookup")
    View._Show_Widget_At_Caret()
    assert View._Board and View._Node["id"]==Keys["Title"]
    print("PASS",Mode,"legacy widget lookup round trip")
    View._Show_File("Shared.py")
    View._Handler("On_Release",View._Document["screens"][1]["nodes"][0])
    assert View._Active_File=="Screens/Other.py" and "def Add_On_Release(" in View._Code.Get()
    assert _Selected()=="pass"
    print("PASS",Mode,"new handler targets the widget's screen from a shared file")

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
