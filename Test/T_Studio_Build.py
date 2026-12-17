"""Exercise real Designer commands with the disposable layered project on each backend."""

import os
import sys
from copy import deepcopy

from T_Designer_Motion import Main
from Lib.L_Project import Read_Project, Save_Project
from Lib.L_Preview import Export_Project

def Exercise(View, Mode):
    from types import SimpleNamespace
    from App.A_Panel import Panel
    def _Click(Label):
        Dialog = View._Dialog
        assert isinstance(Dialog,Panel)
        for Box,Action,Drag in Dialog._Hits:
            if Dialog._Tips.get(Box)==Label:
                Event = SimpleNamespace(x=Box[0]+Box[2]//2,y=Box[1]+Box[3]//2)
                Dialog._Down(Event)
                Dialog._Up(Event)
                return
        raise AssertionError((Label,Dialog._Tips))
    View._Build_Menu()
    yield 350
    _Click("Use installed Gluonix")
    assert not View._Build_Profile()["embed"]
    _Click("One file")
    assert View._Build_Profile()["embed"]
    _Click("Use installed Gluonix")
    assert View._Build_Profile()["packager"]=="Folder"
    _Click("Options")
    yield 250
    _Click("Run the completed app")
    assert View._Build_Profile()["run"]
    _Click("Run the completed app")
    _Click("Compilation")
    yield 250
    _Click("Bytecode")
    assert View._Build_Profile()["mode"]=="Bytecode"
    yield 250
    _Click("Development")
    yield 250
    _Click("Output")
    yield 250
    _Click("Embed UI and runtime")
    assert View._Build_Profile()["embed"]
    View._Review_Build()
    yield 250
    assert "Confirm build" in View._Dialog._Tips.values()
    View._Close_Dialog()
    print("PASS",Mode,"build runtime, package, run, compilation and review controls")
    for Method in (View._Studio,View._Manager,View._Feature_Settings,View._Packages,View._Diagnostics,View._System_Setup,
                   View._Shortcuts_Menu,View._Application_Settings,View._Build_Menu,View._Compilation_Menu,View._Missing_Imports):
        Method()
        assert View._Dialog,Method
        View._Close_Dialog()
    if Mode=="WB" and os.environ.get("GLUONIX_ALLOW_TERMINAL")!="1":
        try:
            View._Require_Tool_Host()
            raise AssertionError("Untrusted web build allowed")
        except PermissionError:
            pass
    else:
        View._Review_Build()
        assert View._Dialog
        View._Close_Dialog()
    print("PASS",Mode,"tools, packages, diagnostics, settings, build review, permission boundaries")
    View._Open_Code()
    View._Load_File("main.py")
    Original = View._Code.Get()
    View._Code.Set("import os, nonexistent_qa_import as Other\ntry:\n    import optional_qa\nexcept ImportError:\n    pass\n")
    View._Mark_Editor()
    assert [Mark[4] for Mark in View._Import_Issues]==["error","warning"]
    if Mode=="TK":
        Text = View._Code._Editor.native
        assert Text.get(*Text.tag_ranges("problem"))=="nonexistent_qa_import"
        assert Text.get(*Text.tag_ranges("warning"))=="optional_qa"
    else:
        assert len(View._Code._Editor.extra["marks"][6])==2
    View._Problems()
    assert len(View._Warnings)==2
    View._Close_Dialog()
    View._Code.Set(Original)
    View._Mark_Editor()
    assert not View._Import_Issues
    View._Switch(0)
    print("PASS",Mode,"live import ranges and Problems refresh")
    View._Set_Window("title","Control test")
    View._Set_Window("topmost",True)
    View._Set_Window("startup","Maximized")
    View._Set_Window("backend","WB")
    View._Close_Dialog()
    assert View._Target=="WB"
    assert View._Document["options"]["window"]["topmost"]
    from PIL import Image
    Icon = View._Path.parent/"Sample.png"
    Image.new("RGB",(48,48),"#8453df").save(Icon)
    from unittest.mock import patch
    with patch.object(type(View._Root),"File",return_value=Icon,create=True):
        View._Application_Icon()
        assert View._Dialog
        View._Close_Dialog()
    View._Import_Icon(Icon)
    View._Close_Dialog()
    Target = View._Page["nodes"][-1]
    View._Select(Target["id"])
    View._Set_Tab(True)
    View._Actions("On_Click")
    assert View._Dialog
    View._Close_Dialog()
    Before = deepcopy(View._Document)
    View._Add_Action("On_Click","Root.Root.Full_Screen_Toggle()")
    First = View._Node["events"]["On_Click"]
    View._Add_Action("On_Click","Root.Close()")
    assert First!=View._Node["events"]["On_Click"] and First in View._Page["code"]
    Save_Project(View._Document,View._Path,True)
    assert Read_Project(View._Path)==View._Document
    Output = Export_Project(View._Document,View._Path,View._Folder,View._Folder/"Export")
    assert (Output/View._Document["options"]["window"]["icon"]).is_file()
    assert (Output/"Runtime/Lib/L_Window.py").is_file()
    View._Step()
    View._Step()
    assert View._Document==Before
    print("PASS",Mode,"app settings, icon copy, visual actions, save, export, undo")

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
