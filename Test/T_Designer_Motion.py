"""Exercise retained canvas controls and real workspace panels on both backends."""

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import threading
import traceback
from types import SimpleNamespace

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
from Lib.L_Project import Create_Project, Create_Widget, Save_Project

def Motion_Project():
    Document = Create_Project()
    Document["title"] = "Layer review"
    Page = Document["screens"][0]
    Page["props"].update(Width=600,Height=376,Background="#F5F7FC")
    Back = Create_Widget("Frame","Background",44,76,307,194,Background="#DDE6FA",Border_Color="#7892CE")
    Caption = Create_Widget("Label","Caption",18,20,175,32,Parent=Back["name"],Value="Back panel",Foreground="#254475",Background="#DDE6FA")
    Banner = Create_Widget("Label","Banner",224,128,286,100,Value="Middle layer",Background="#126C65",Foreground="#FFFFFF")
    Front = Create_Widget("Button","Continue",321,184,205,66,Value="Front button")
    Page["nodes"] = [Back,Caption,Banner,Front]
    return Document

def _Exercise(View, Mode):
    Document = deepcopy(View._Document)
    Back,Caption,Banner,Front = [Item["id"] for Item in View._Page["nodes"]]
    Items = View._Items.copy()
    Host,Board = View._Host,View._Board
    def _Order():
        Widgets = [Items[Key]._Widget for Key in (Back,Banner,Front)]
        if Mode=="WB":
            return sorted(Widgets,key=lambda Item:Item.z)
        Stack = Widgets[0].native.master.winfo_children()
        return sorted(Widgets,key=lambda Item:Stack.index(Item.native))
    Stack = _Order()
    assert Stack==[Items[Key]._Widget for Key in (Back,Banner,Front)]
    def _Stable():
        assert View._Host is Host and View._Board is Board
        assert all(View._Items[Key] is Item for Key,Item in Items.items())
        assert _Order()==Stack,"An overlapping sibling changed layers"
    # Verify the shared Config path separately from Designer's geometry-only updates.
    Items[Back].Config(Left=48,Top=80,Width=312,Height=200)
    _Stable()
    Items[Back].Config(Left=44,Top=76,Width=307,Height=194)
    _Stable()
    Items[Back].Show()
    assert _Order()[-1] is Items[Back]._Widget
    Items[Banner].Show()
    Items[Front].Show()
    _Stable()
    for Target in (Back,Banner,Front,Caption):
        View._Select(Target)
        _Stable()
        Grip = View._Handles[-1]
        for Index in (-1,4,5,6,7):
            Handle = View._Handles[Index]
            Fields = View._Fields["Width"][0]
            Corner = list(View._Outline_Parts())[Index][1]
            Event = SimpleNamespace(sender=Handle,x_root=100,y_root=100)
            View._Press(Event,Target,Corner)
            for Offset in (4,12,16,16,24):
                Event.x_root,Event.y_root = 100+Offset,100+Offset//2
                View._Move(Event)
                _Stable()
                assert View._Handles[-1] is Grip
            View._Release(Event)
            _Stable()
            assert Fields is View._Fields["Width"][0] and int(Fields.Get())==View._Node["props"]["Width"]
            assert not View._Gesture and View._Document!=Document
            View._Step()
            assert View._Document==Document
            _Stable()
    print("PASS",Mode,"selection, grip, 4 corners, nested label, overlapping frame and widgets, release and undo")
    View._Select(Back)
    Name = View._Fields["Name"][0]
    Name.Set("Pending")
    Controls = View._Palette,View._Inspector,View._Tree,View._Output,View._Stage
    for Key,Value in [("left",188),("right",320),("tree",215),("bottom",212),("bottom",74),("right",272),("left",205)]:
        View._Dock(Key,Value)
        _Stable()
        assert Controls==(View._Palette,View._Inspector,View._Tree,View._Output,View._Stage)
        assert Name is View._Fields["Name"][0] and Name.Get()=="Pending"
        assert Name._Width==View._Inspector._List._Content._Width-124,(Name._Width,View._Inspector._List._Content._Width)
    Name.Set("Background")
    View._Toggle_Split()
    assert View._Code_Host
    assert View._Active_File=="Screens/Main.py"
    View._Code.Set("# Selected text survives a resize.\n")
    Editor = View._Code._Editor
    Editor.SetSelection(0,4)
    assert tuple(Editor.GetSelection())==(0,4)
    Split_Host = View._Host
    for Key in ("left","right"):
        if Key in View._Workspace_Bars:
            Limit = View._Workspace_Bars[Key]._Preview_Limits[1]
            View._Dock(Key,Limit)
            assert View._Host is Split_Host and View._Canvas_Width>=718
    View._Preferences["code_split"] = .58
    View._Reflow(Resize=True)
    assert Editor is View._Code._Editor and tuple(Editor.GetSelection())==(0,4)
    View._Toggle_Split()
    Group = View._Add_Group("Design",Side="Bottom")
    Panel,Surface = View._Host,Group._Surface
    View._Group_Ratio = 42
    View._Reflow(Resize=True)
    assert View._Host is Panel and Group._Surface is Surface
    View._Close_Groups()
    print("PASS",Mode,"dock identity, pending field, split editor and design group")

def Main(Mode, Exercise=_Exercise):
    import Designer
    import UI
    from T_Launches import Client
    Done,Passed = threading.Event(),[]
    def _Build(View):
        Root = View._Root
        def _Run():
            try:
                Steps = Exercise(View,Mode)
                if Steps is not None:
                    yield from Steps
                assert not Root._Error,Root._Error
                Passed.append(True)
            except Exception:
                traceback.print_exc()
            finally:
                Done.set()
                if Mode=="TK":
                    Root.Close()
                    Root._App.ExitMainLoop()
        from T_Async import Run_Steps
        Root.After(700,lambda:Run_Steps(Root,_Run()))
    Temporary = Source_Root/"Temp"
    Temporary.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Temporary) as Work:
        Folder = Path(Work)
        File = Folder/"Motion/Main.py"
        Save_Project(Motion_Project(),File)
        if Mode=="TK":
            Designer.Launch(Mode,Folder,File_Path=File,Browser=False,On_Build=_Build)
        else:
            Root = UI.GUI(Base="WB",Width="100%",Height="100%",Use_Client_Area=True,IP="127.0.0.1",Port=0,HTTPS=False)
            from App.A_Workspace import Workspace
            Root.Page(lambda:_Build(Workspace(Root,Mode,Folder,File,Browser=False)))
            Server = Root.Serve()
            try:
                with Client(Server.url,Drain=True):
                    assert Done.wait(90)
            finally:
                Server.stop()
        assert Passed

if __name__=="__main__":
    Main(sys.argv[1])
