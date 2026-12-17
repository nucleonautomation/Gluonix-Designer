"""Launch a saved app in TK or stage a standalone WB source export for T_Appearance.cjs."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
import traceback

Source = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source))
from Lib.L_Project import Create_Project, Create_Widget, Create_Screen, Read_Project, Save_Project
from Lib.L_Preview import Export_Project
from Lib.L_Runtime import Run

def _Example(Folder):
    Document = Create_Project()
    Document["title"] = "Appearance"
    Main = Document["screens"][0]
    Main["props"].update(Width=560,Height=406)
    Main["nodes"] = [
        Create_Widget("Label","Title",18,14,310,36,Value="Project notes",Font_Size=21,Align="left",Font_Weight="bold"),
        Create_Widget("Label","Status",346,14,195,36,Value="",Align="right"),
        Create_Widget("Entry","Subject",18,61,524,40,Placeholder="Note title"),
        Create_Widget("Code","Notes",18,115,338,202,Language="Python"),
        Create_Widget("Tree","Files",368,115,174,202),
    ]
    Main["nodes"][1]["tokens"] = dict(Foreground="Primary")
    Main["nodes"][2]["events"] = dict(On_Change="Changed")
    for Index,Name in enumerate(("Light","Dark","Auto")):
        Button = Create_Widget("Button",Name,18+Index*177,343,165,42,Value=Name)
        Button["events"] = dict(On_Click="Change")
        Main["nodes"].append(Button)
    Other = Create_Screen("Other")
    Other["nodes"] = [Create_Widget("Label","Custom",4,4,240,32,Foreground="#C84239"),
                      Create_Widget("Table","Data",8,52,400,180)]
    Document["screens"].append(Other)
    Document["code"] = """
def Changed(Root, Widget, Event):
    Root.State["changes"] = Root.State.get("changes",0)+1

def Change(Root, Widget, Event):
    Root.Set_Theme(Widget.Name)
    Report(Root)

def Report(Root):
    Info = Root.Inspect()
    Name = Info["Theme"]
    Main = Root.Main
    assert Main.Control._Background==Theme.Background
    assert Main.Status.Control._Foreground==Root.Theme.Primary
    assert Main.Notes.Theme()==("basicDark" if Name=="Dark" else "basicLight")
    assert Root.Other.Data.Control._Cell_Background.lower()==Theme.Background.lower()
    assert Root.Other.Custom.Control._Foreground=="#C84239"
    assert Main.Files.Child("parent")==["note"]
    assert not Root.Root._Error,Root.Root._Error
    Main.Status.Set(Info["Theme_Mode"] + "  /  " + Name)
    print("THEME",Info["Theme_Mode"],Name,Main.Subject.Get(),Root.State.get("changes",0),flush=True)

def On_Theme_Change(Root):
    Report(Root)

def On_Ready(Root):
    Root.Main.Notes.Set("def save_note(title):\\n    return title.strip()")
    Parent = Root.Main.Files.Add("Projects",ID="parent")
    Root.Main.Files.Add("Notes.py",Parent=Parent,ID="note")
    Root.Main.Files.Expand(Parent)
    Report(Root)
"""
    File = Folder/"Example/Main.py"
    Save_Project(Document,File)
    assert Read_Project(File)==Document
    return Document,File

def _Native(Folder):
    Document,File = _Example(Folder)
    Preference = ["Dark"]
    Passed = []
    def _Check(App):
        def _Steps():
            assert App.Inspect()["Theme"]=="Dark"
            App.Main.Subject.Set("Keep me")
            Before = App.State.get("changes",0)
            Original = App.Main.Notes.Get()
            Preference[0] = "Light"
            yield
            assert App.Inspect()["Theme"]=="Light"
            App.Set_Theme("Dark")
            yield
            assert App.Inspect()["Theme"]=="Dark"
            App.Set_Theme("Auto")
            assert App.Inspect()["Theme"]=="Light"
            assert App.Main.Subject.Get()=="Keep me" and App.Main.Notes.Get()==Original
            assert App.State.get("changes",0)==Before and not App.Root._Error
            App.Show("Other")
            App.Show("Main")
        Steps = _Steps()
        def _Next():
            try:
                next(Steps)
                App.After(2450,_Next)
            except StopIteration:
                Passed.append(True)
                App.Close()
            except Exception:
                traceback.print_exc()
                App.Close()
        App.After(380,_Next)
    def _Preference():
        return Preference[0]
    with patch("Lib.L_Appearance.Native_Theme",_Preference), patch("Lib.L_Services.Native_Theme",_Preference):
        Run(Document,"TK",File.parent,Browser=False,On_Build=_Check)
    assert Passed
    print("PASS TK automatic project appearance")

if __name__=="__main__":
    if sys.argv[1]=="TK":
        with TemporaryDirectory(dir=Source/"Temp") as Folder:
            _Native(Path(Folder))
    else:
        Folder = Path(sys.argv[2])
        Document,File = _Example(Folder)
        print(Export_Project(Document,File,Folder))
