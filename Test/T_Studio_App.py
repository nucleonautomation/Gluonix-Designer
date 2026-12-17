"""Generate an app with identical control names and an actual event handler for each backend."""

import sys
import tempfile
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
from Lib.L_Project import Create_Project, Create_Widget, Save_Project, Read_Project
from Lib.L_Design import Create_Component, Insert_Component
from Lib.L_Runtime import Run

def _Build(Folder):
    Document = Create_Project()
    Page = Document["screens"][0]
    Frame = Create_Widget("Frame","First",20,20,190,100)
    Frame["parent_id"] = ""
    Button = Create_Widget("Button","Action",12,15,150,50,Parent="First",Value="Press")
    Button.update(parent_id=Frame["id"], events={"On_Click":"Click"})
    Page["nodes"].extend([Frame,Button])
    Create_Component(Document,Page,Frame,"Panel")
    Other = Insert_Component(Document,Page,"Panel")
    Other["props"].update(Left=260,Top=20)
    Other["layout"] = dict(anchor="rt")
    from test_Responsive import Example
    Outer, Inner, Action = Example()["screens"][0]["nodes"][:3]
    Outer["props"].update(Width=520, Height=194, Top=180)
    Outer["layout"]["children"] = "scale_all"
    Inner["props"].update(Width=260, Height=97)
    Action["events"]["On_Click"] = "Click"
    Page["nodes"].extend([Outer, Inner, Action])
    Document["code"] = """
def Click(Root, Widget, Event):
    Name = Widget.Parent.Name
    Counts = Root.Screen_State["Main"]
    Counts[Name] = Counts.get(Name,0) + 1
    Widget.Set(str(Counts[Name]))
    print("CLICK", Name, Counts[Name], flush=True)

def On_Resize(Root):
    print("SIZE", *Root.Inspect()["Size"], flush=True)
"""
    File = Folder/"Demo/Main.py"
    Save_Project(Document, File)
    return Read_Project(File),File.parent

def _Native(App):
    def _Click():
        try:
            for Button in (App.Main.First.Action,App.Main.Panel_1.Action,App.Main.First.Action):
                Widget = Button.Control._Widget.native
                Widget.event_generate("<ButtonPress-1>",x=5,y=5)
                Widget.event_generate("<ButtonRelease-1>",x=5,y=5)
            assert App.Screen_State["Main"] == {"First":2,"Panel_1":1}
            Button = App.Main.Outer.Inner.Action
            assert App.Inspect()["Size"] == (780,582), App.Inspect()
            Values = Button.Config_Get("Left","Top","Width","Height")
            assert Values == dict(Left=15, Top=40, Width=120, Height=80), Values
            print("PASS native resize of nested button", Values)
            Passed.append(True)
        finally:
            App.Close()
    def _Resize():
        Window = App._Root.Widget()
        Size = Window.GetSize()
        Window.SetSize((Size.width + 260, Size.height + 194))
        App.After(550, _Click)
    App.After(550, _Resize)

if __name__=="__main__":
    Mode = sys.argv[1]
    Passed = []
    with tempfile.TemporaryDirectory(dir=Source_Root/"Temp") as Folder:
        Document,Directory = _Build(Path(Folder))
        Run(Document,Mode,Directory,Browser=False,On_Build=_Native if Mode=="TK" else None)
        if Mode=="TK":
            assert Passed
