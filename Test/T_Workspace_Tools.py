"""Exercise Studio tools in a disposable pair of real Designer projects."""
from copy import deepcopy
from unittest.mock import patch
import json
import sys
import time
from T_Designer_Motion import Main
from Lib.L_Project import Create_Project, Save_Project, Create_Screen

def _Wait(Ready, Name):
    Start = time.monotonic()
    while not Ready():
        assert time.monotonic()-Start<15,Name
        yield 50

def Exercise(View, Mode):
    from App.A_Design_Audit import Design_Index, Layout_Issues
    from App.A_Workspace_Tools import Search_Open, File_Versions
    from App.A_Addons import Require_Pins
    Document = Create_Project(True)
    Document["screens"].append(Create_Screen("More"))
    Document["code"] += "\ndef Navigate(Root):\n    Root.Show('More')\n"
    File = View._Folder/"Second"/"Main.py"
    Save_Project(Document,File)
    View._Add_Project(Document,File)
    Before = deepcopy(View._Document)
    References,Handlers,Definitions,Routes,Warnings = Design_Index(Document)
    assert References["Main.Summary.Count"] and Handlers["Add_Glass"] and Definitions["Update"]
    assert Routes[0][1]=="More" and not Warnings and Layout_Issues(Document)
    View._Screen_Routes()
    yield from _Wait(lambda:View._Dialog,"routes")
    View._Dialog.Redraw()
    yield 100
    View._Dialog._Hits[-1][1]()
    assert not View._Dialog and View._Active_File=="main.py"
    assert View._Code.Get().count("\n",0,View._Code._Editor.GetSelection()[0])+1==Routes[0][3]
    View._Inspect_Design()
    yield from _Wait(lambda:View._Dialog,"design")
    View._Close_Dialog()
    View._Check_Layouts()
    yield from _Wait(lambda:View._Dialog,"layout")
    View._Close_Dialog()
    print("PASS",Mode,"static design inspection, screen edges, layout checks")
    Menus = []
    def _Menu(Title, Rows, *Other):
        Menus.append((Title,Rows))
    def _Choose(Name):
        Rows = Menus[-1][1]
        return next(Row[2] for Row in Rows if Row[0]==Name)()
    Key = next(Node["id"] for Node in View._Page["nodes"] if Node["name"]=="Count")
    with patch.object(View,"_Menu",_Menu),patch.object(View,"_Ask",lambda Title,Value,Action,*Rest:Action("Tally")):
        View._Rename_Widget(Key)
        yield from _Wait(lambda:Menus,"rename")
        _Choose("Apply rename")
        assert "Root.Main.Summary.Tally" in View._Page["code"]
        View._Step()
        assert View._Document==Before
        View._Workspace_Sets()
        _Choose("Save open projects")
        assert len(json.loads(View._Settings.read_text(encoding="utf8"))["project_sets"]["Tally"])==2
        View._Workspace_Sets()
        _Choose("Tally")
        _Choose("Open projects")
        assert len(View._Projects)==2
        _Choose("Forget workspace")
        assert "Tally" not in View._Preferences["project_sets"]
        assert Search_Open([{"other":"Tally"},{"here":"tally"}],"Tal")[0][1][:3]==(1,"here",1)
        print("PASS",Mode,"widget rename and undo, workspace save, open, forget")
        View._Open_Code()
        View._Apply_Buffers({"main.py":Before["code"]+"# Tally\n"})
        View._Checkpoint(Before)
        assert File_Versions(View._History_Directory(),"main.py",View._Code.Get())[0]
        Menus.clear()
        View._Find_Open()
        yield from _Wait(lambda:Menus,"search")
        _Choose("# Tally")
        assert View._Active_File=="main.py"
        Menus.clear()
        View._File_Versions()
        yield from _Wait(lambda:Menus,"history")
        Menus[-1][1][1][2]()
        yield from _Wait(lambda:Menus[-1][0].startswith("Restore"),"file diff")
        _Choose("Restore this version")
        assert View._Code.Get()==Before["code"]
        View._Step()
        assert "# Tally" in View._Code.Get()
        assert Require_Pins(["Some_Package==1.0"])=={"some-package":"Some_Package==1.0"}
        if Mode=="TK":
            Menus.clear()
            with patch("App.A_Addons.Pins",return_value=["Some_Package==1.0"]):
                View._Dependency_Lock()
                yield from _Wait(lambda:Menus,"pins")
                _Choose("Create requirements.lock")
                assert (File.parent/"requirements.lock").read_text().strip()=="Some_Package==1.0"
                Menus.clear()
                View._Dependency_Lock()
                yield from _Wait(lambda:Menus,"verify")
                assert Menus[-1][1][0][0]=="All pins match"
        print("PASS",Mode,"active search jump, file checkpoint restore and undo")
    View._Jump("main.py",1)
    Saved_Text = View._Saved["code"]
    View._Code.Set(Saved_Text)
    with patch.object(View._Top,"Redraw") as Header,patch.object(View._File_Tabs,"Redraw") as Tabs:
        View._Code.Set(Saved_Text+"# a")
        assert Header.called and Tabs.called
        Header.reset_mock()
        Tabs.reset_mock()
        View._Code.Set(Saved_Text+"# ab")
        assert not Header.called and not Tabs.called
        View._Code.Set(Saved_Text)
        assert Header.called and Tabs.called
    print("PASS",Mode,"tab redraw on modified and saved transitions")
    if Mode=="WB":
        View._Sync_Code()
        View._Code.Set(Saved_Text+"#")
        View._Code.Set(Saved_Text+"#x")
        View._Code.Set("pass\n")
        View._Step()
        assert View._Code.Get()==Saved_Text+"#x"
        View._Step(True)
        assert View._Code.Get()=="pass\n"
        print("PASS WB immediate replacement preserves pending typing on undo and redo")
    Large = "def Local(): return 15\n"*12000
    Editor = View._Code._Editor
    Editor.SetText(Large)
    yield 400
    Samples = []
    for Line in (3500,11000,2800,8300,6000):
        Start = time.perf_counter()
        Editor.SetFirstVisibleLine(Line)
        Samples.append(round((time.perf_counter()-Start)*1000,2))
        yield 120
        if Mode=="TK" and not Editor._Painted_Rows[0]<=Line<Editor._Painted_Rows[1]:
            print("Viewport",Editor.GetFirstVisibleLine(),Editor.native.winfo_ismapped(),Editor.native.winfo_height(),Editor._Painted_Rows)
        yield from _Wait(lambda:Editor._Painted_Rows[0]<=Line<Editor._Painted_Rows[1],"scroll to "+str(Line))
        if Mode=="WB":
            assert 0<len(Editor.extra["styles"])<3000
        else:
            assert any(Name.isdigit() for Name in Editor.native.tag_names(str(Line+1)+".0"))
    print("PASS",Mode,"large buffer scroll calls ms",Samples)
    Editor.SetText(Before["code"])
    yield 150

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
