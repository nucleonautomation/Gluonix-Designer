"""Exercise the template editor and its independent exported application."""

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
    import subprocess
    from Lib.L_Project import Create_Project
    from Lib.L_Preview import Export_Project,Preview
    from Lib.L_Patterns import Build
    from T_Launches import _Verify
    from App.A_Code_Picker import Members,_Suggestion
    View._Reset(Create_Project())
    View._Toggle_Templates()
    View._Template_Detail("Loading_Panel")
    View._Close_Dialog()
    View._Insert(("Loading_Panel",False,"insert"))
    Node = View._Node
    assert Node["name"]=="Loading_Panel",View._Messages
    assert "Message" in View._Fields,View._Fields
    View._Fields["Message"][0].Set("Please wait")
    assert View._Apply()
    assert Node["template"]["values"]["Message"]=="Please wait"
    Methods = dict(Members(View._Document,Node,"Methods"))
    assert "Start" in Methods and "On_Cancel" in dict(Members(View._Document,Node,"Bind"))
    assert _Suggestion(Node,"Methods","Start",Methods["Start"],"Widget")[0]=="Widget.Start()"
    View._Step()
    View._Step(True)
    View._Selected = []
    View._Insert(("Loading_Panel",False,"insert"))
    assert View._Node["name"]=="Loading_Panel_1",View._Messages
    View._Document["code"] += """
def On_Start(Root):
    Left,Right = Root.Main.Loading_Panel,Root.Main.Loading_Panel_1
    assert Left.Message=="Please wait"
    assert Right.Message!=Left.Message
    Results = []
    Left.Bind(On_Cancel=lambda Event:Results.append("done"))
    Left.Start("Working")
    Left.Cancel()
    assert Results==["done"]
    Right.Cancel()
"""
    Destination = Export_Project(View._Document,None,View._Folder)
    Runner = Preview(False)
    Runner._Process = subprocess.Popen([sys.executable,"-Bu","Main.py","--base",Mode,"--no-browser"],cwd=Destination,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    threading.Thread(target=Runner._Reader,args=(Runner._Process,),daemon=True).start()
    try:
        _Verify(Runner,Mode)
    finally:
        Runner.Stop()
    View._Edit_Template(Build("My_View"))
    View._Jump("My_View.py")
    assert View._Class_Path("Title")=="Main.My_View.Title"
    View._Edit_File("My_View.py","Actions.py")
    assert View._Page["nodes"][0]["template"]["file"]=="Actions.py"
    View._Switch(0)
    View._Selected = [View._Page["nodes"][0]["id"]]
    View._Refresh()
    with patch.object(View,"_Prompt",side_effect=lambda Title,Action,Save,Default:Save(Default)):
        View._Save()
    assert View._Path and View._Path.is_file(),View._Messages
    assert "@"+View._Path.parent.name in View._Installed,(View._Path,list(View._Installed),View._Messages)
    View._Template_Menu()
    View._Close_Dialog()
    View._Template_Info()
    View._Close_Dialog()
    with patch.object(type(View._Root),"Download"):
        View._Export_Template()
        View._Location_Entry.Set(str(View._Folder/"Chosen Packages"))
        View._Submit_Location()
    Package = next((View._Folder/"Chosen Packages").glob("*.gxt"))
    with patch.object(type(View._Root),"File",return_value=str(Package)):
        View._Import_Template()
    assert len(View._Installed)==2
    View._Close_Dialog()
    View._Reset(Create_Project())
    View._Insert(("@My_View_1_0_0",False,"insert"))
    assert View._Node["template"]["imported"]
    with patch.object(View,"_Ask") as Confirm:
        View._Run()
        Confirm.assert_called_once()
    assert not View._Runner.Running()
    View._Reset(Create_Project())
    View._Insert(("Loading_Panel",True,"insert"))
    View._Selected = []
    View._Insert(("Loading_Panel",True,"insert"))
    assert View._Node["component"]
    with patch.object(View,"_Menu") as Menu:
        View._Components()
    Menu.call_args.args[1][1][2]()
    assert not View._Node.get("component")
    assert len(View._Document["scripts"])==2
    View._Reset(Create_Project())
    View._Insert("Frame")
    View._Insert("Label")
    View._Selected = [View._Page["nodes"][0]["id"]]
    View._Refresh()
    with patch.object(View,"_Ask",side_effect=lambda Title,Default,Action,*More:Action("New_Group")):
        View._Capture_Template()
    assert View._Document["options"]["template_editor"]
    assert View._Page["nodes"][0]["name"]=="New_Group"
    assert not View._Root._Error,View._Root._Error
    print("PASS",Mode,"palette, properties, completion, undo, exported instances, save, import and trust",flush=True)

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
