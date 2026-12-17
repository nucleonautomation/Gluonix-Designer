"""Create, edit and save a nested workspace in Designer. Run the result in fresh processes."""

import subprocess
import sys
import tempfile
import threading
import traceback
from pathlib import Path

from T_Launches import Client, _Verify
import Designer
import UI
from Lib.L_Project import Create_Project, Read_Project, Save_Project
from Lib.L_Preview import Temporary_Root, Preview, Export_Project

def _Exercise(View):
    Document = Create_Project()
    Document["screens"][0]["props"].update(Width=1050,Height=700)
    File = View._Folder/"Demo/Main.py"
    Save_Project(Document,File)
    View._Reset(Document,File)
    View._Insert("Splitter")
    Split = View._Node
    Split["props"].update(Left=5,Top=5,Width=1000,Height=670)
    View._Refresh()
    View._Insert("Tabs")
    Tabs = View._Node
    assert Tabs["props"]["Pane"]=="First"
    Tabs["props"].update(Left=8,Top=8,Width=425,Height=580)
    View._Refresh()
    View._Insert("Entry")
    Entry = View._Node
    assert Entry["parent_id"]==Tabs["id"] and Entry["props"]["Pane"]=="First"
    View._Cycle("Pane")
    assert Entry["props"]["Pane"]=="Second"
    View._Select(Tabs["id"])
    View._Cycle("Active")
    assert Tabs["props"]["Active"]=="Second"
    View._Fields["Choices"][0].Set("Files, Logs")
    assert View._Apply()
    assert Entry["props"]["Pane"]=="Logs" and Tabs["props"]["Active"]=="Logs"
    View._Select(Split["id"])
    View._Insert("Dock",780,336)
    Dock = View._Node
    assert Dock["props"]["Pane"]=="Second",Dock
    Dock["props"].update(Left=8,Top=8,Width=465,Height=640,Split="35%")
    View._Refresh()
    View._Insert("Accordion")
    Sections = View._Node
    assert Sections["props"]["Pane"]=="Panel"
    View._Insert("Label")
    assert View._Node["parent_id"]==Sections["id"]
    View._Select(Dock["id"])
    View._Insert("Command_Palette",836,324)
    assert View._Node["props"]["Pane"]=="Main",View._Node
    View._Node["events"]["On_Change"]="Chosen"
    View._Document["code"] = """
def Chosen(Root, Widget, Event):
    Root.State["Selection"] = Event.value

def On_Start(Root):
    Split = Root.Main.Splitter_1
    Tabs = Split.Tabs_1
    assert Tabs.Get()=="Logs"
    assert Tabs.Entry_1.Control.Parent is Tabs.Pane("Logs")
    Tabs.Entry_1.Set("saved value")
    Tabs.Select("Files")
    Tabs.Reorder("Logs",0)
    Tabs.Select("Logs")
    assert Tabs.Entry_1.Get()=="saved value"
    Dock = Split.Dock_1
    Dock.Collapse()
    Dock.Expand()
    assert Dock.Control.Parent is Split.Pane("Second")
    assert Dock.Accordion_1.Label_1.Control.Parent is Dock.Accordion_1.Pane("First")
    Palette = Dock.Command_Palette_1
    assert Palette.Control.Parent is Dock.Pane("Main")
    assert Palette.Search("save")==["Save"]
    Palette.Choose()
    assert Root.State["Selection"]=="Save"
    assert not Root.Root._Error, Root.Root._Error
    print("Nested five-widget app passed", flush=True)
"""
    View._Save()
    assert Read_Project(File)==View._Document,View._Messages
    View._Select(Split["id"])
    View._Duplicate()
    assert View._Node["name"]=="Splitter_2"
    View._Step()
    assert Read_Project(File)==View._Document
    assert not View._Root._Error, View._Root._Error
    View._Panel_Settings()
    View._Close_Dialog()
    View._Inspector_Host.Collapse()
    assert View._Inspector_Host.Is_Collapsed()
    View._Inspector_Host.Expand()

def _Create(Mode, Folder):
    Done = threading.Event()
    Passed = []
    def _Build(View):
        def _Check():
            try:
                _Exercise(View)
                Passed.append(True)
            except Exception:
                traceback.print_exc()
            finally:
                if Mode=="TK":
                    View._Root.Close()
                    View._Root._App.ExitMainLoop()
                Done.set()
        View._Root.After(500,_Check)
    if Mode=="WB":
        Root = UI.GUI(Base=Mode,Width="100%",Height="100%",IP="127.0.0.1",Port=0,HTTPS=False,Use_Client_Area=True)
        from App.A_Workspace import Workspace
        Root.Page(lambda:_Build(Workspace(Root,Mode,Folder,Browser=False)))
        Server = Root.Serve()
        try:
            with Client(Server.url):
                assert Done.wait(75)
        finally:
            Server.stop()
    else:
        Designer.Launch("TK",Folder,Browser=False,On_Build=_Build)
    assert Passed
    print("PASS Designer",Mode)

def _Run(Folder):
    File = Folder/"Demo/Main.py"
    Saved = Read_Project(File)
    Output = Export_Project(Saved,File,Folder)
    for Target in ("TK","WB"):
        for Export in (False,True):
            Runner = Preview(False)
            try:
                if Export:
                    Runner._Process = subprocess.Popen([sys.executable,"-Bu","Main.py","--base",Target,"--no-browser"],cwd=Output,
                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                    threading.Thread(target=Runner._Reader,args=(Runner._Process,),daemon=True).start()
                else:
                    Runner.Start(Saved,File,Folder,Target)
                _Verify(Runner,Target)
                print("PASS","export" if Export else "preview",Target)
            finally:
                Runner.Stop()

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
        _Create(sys.argv[1],Path(Folder))
        _Run(Path(Folder))
