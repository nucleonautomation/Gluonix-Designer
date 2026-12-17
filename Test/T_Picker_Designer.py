"""Insert picker fields, edit their properties, then open each new Welcome template."""

import sys
import tempfile
import threading
import traceback
from pathlib import Path
from unittest.mock import patch

from T_Archive import _Browser
from T_Launches import Source_Root
import Designer
import UI
from Lib.L_Project import Read_Project, Save_Project

Mode = sys.argv[1]
Done, Passed = threading.Event(), []

def _Check(View):
    from UI.X_Picker_Values import Pickers
    View._New()
    for Kind, Value in zip(Pickers, ("#229988","2024-02-29","23:59","2024-02-29 10:00")):
        View._Insert(Kind)
        assert View._Node["kind"]==Kind
        assert View._Items[View._Node["id"]]._Design_Mode
        View._Property_Scroll = View._Property_List().index("Value")*34
        View._Rebuild_Fields()
        View._Pick_Value("Value",Kind)
        Anchor = View._Fields["Value"][0].Widget()
        Popup = Anchor.GetTopLevelParent()._Active_Picker
        assert Popup._Kind == Kind
        Popup.Commit(Value)
        assert View._Node["props"]["Value"]==Value, View._Messages
    View._Property_Scroll = View._Property_List().index("Background")*34
    View._Rebuild_Fields()
    View._Pick_Color("Background")
    Anchor = View._Fields["Background"][0].Widget()
    Anchor.GetTopLevelParent()._Active_Picker.Commit("#113322")
    assert View._Node["props"]["Background"]=="#113322"
    View._Insert("Tree")
    assert "Node_Tooltip" in View._Property_List() and "Tooltip_Delay" in View._Fields
    View._Fields["Tooltip_Delay"][0].Set("0.25")
    View._Toggle_Prop("Node_Tooltip")
    assert View._Node["props"]["Node_Tooltip"] and View._Node["props"]["Tooltip_Delay"]==0.25
    Path_Name = View._Folder / "Pickers/Main.py"
    Save_Project(View._Document,Path_Name)
    assert Read_Project(Path_Name)==View._Document
    with patch.object(View,"_Menu") as Menu:
        View._Welcome()
    Actions = {Name:Action for Name, Description, Action in Menu.call_args.args[1]}
    for Name in ("Touch_Desk","Photo_Studio","Video_Player","Event_Card"):
        Actions[Name]()
        assert View._Path is None and View._Document["title"]==Name.replace("_"," ")
        Target = View._Folder/Name/"Main.py"
        Save_Project(View._Document,Target,Resources=View._Folder)
        assert Read_Project(Target)==View._Document
        if Name=="Photo_Studio":
            assert next((Target.parent/"Assets").glob("*.png")).is_file()
    assert not View._Root._Error,View._Root._Error
    print("PASS",Mode,"picker fields and four Welcome templates",flush=True)

def _Build(View):
    def _Run():
        try:
            _Check(View)
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Done.set()
            if Mode=="TK":
                View._Root.Close()
                View._Root._App.ExitMainLoop()
    View._Root.After(500,_Run)

with tempfile.TemporaryDirectory(dir=Source_Root/"Temp") as Work:
    Folder = Path(Work)
    if Mode=="WB":
        Root = UI.GUI(Base="WB",Width="100%",Height="100%",Use_Client_Area=True,IP="127.0.0.1",Port=0,HTTPS=False)
        from App.A_Workspace import Workspace
        Root.Page(lambda:_Build(Workspace(Root,Mode,Folder,Browser=False)))
        Server = Root.Serve()
        try:
            with _Browser(Server.url):
                assert Done.wait(60)
        finally:
            Server.stop()
    else:
        Designer.Launch("TK",Folder,Browser=False,On_Build=_Build)
    assert Passed
