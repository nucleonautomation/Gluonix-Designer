"""Exercise editor tools on each backend against a disposable project."""

from pathlib import Path
import sys
import tempfile
import threading
import traceback
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
import UI
from T_Archive import _Browser

Mode = sys.argv[1]
Passed = []
Done = threading.Event()

def _Tools(View):
    from App.A_Transforms import _Extract,Trim
    from App.A_Navigation import References
    from App.A_Selections import Edit_Ranges
    from types import SimpleNamespace
    View._Open_Code()
    Code = View._Code
    Editor = Code._Editor
    Text = "def Total(Price):\n    Value = 12\n    return Value + Price\n\ndef Other():\n    Value = 0\n    return Value\n"
    Code.Set(Text)
    View._Sync_Code()
    Editor.SetInsertionPoint(Text.index("Value")+1)
    Target = View._Symbol()
    assert [Item.Line for Item in References(View._Index(),Target)]==[2,3]
    View._Jump("main.py",5)
    View._Travel()
    assert Editor.GetSelection()[0]==Text.index("Value")+1,Editor.GetSelection()
    View._Travel(True)
    assert Editor.GetSelection()[0]==Text.index("def Other")
    View._Jump("main.py",2,5)
    View._Expand()
    assert Editor.GetSelection()[0]<Text.index("Value")+1
    View._Expand(True)
    assert Editor.GetSelection()[0]==Text.index("Value")+1
    for Mode in ("Fold current block","Fold all","Show whitespace","Minimap","Type hints","Bracket colors"):
        View._Projection(Mode)
        View._Dialog.Redraw()
        View._Close_Dialog()
        assert Code.Get()==Text
    View._Inspect_Symbols("Call hierarchy")
    View._Close_Dialog()
    Editor.SetSelection(Text.index("Value"),Text.index("Value")+5)
    View._Select_Next(True)
    assert len(Code._Multiple)==4
    Key = SimpleNamespace(char="N",ControlDown=lambda:False,AltDown=lambda:False)
    assert View._Multi_Key(Key,78)
    assert Code.Get()==Text.replace("Value","N"),Code.Get()
    View._End_Ranges()
    View._Step()
    assert Code.Get()==Text
    assert Edit_Ranges("ABC\nABC",[(1,2),(5,6)],"x")[0]=="AxC\nAxC"
    assert _Extract("X = 23\n",4,6,"Amount",False)=="Amount = 23\nX = Amount\n"
    assert Trim("A = 1   \nB = '''abc   \ndef'''\n").startswith("A = 1\nB = '''abc   \n")
    Editor.SetInsertionPoint(Text.index("Value")+1)
    Rows = []
    with patch.object(View,"_Menu",lambda Title,Items,*Rest:Rows.extend(Items)),patch.object(View,"_Ask",lambda Title,Value,Apply,*Rest:Apply("Count")):
        View._Scoped_Rename()
    assert Code.Get()==Text
    Rows[0][2]()
    assert Code.Get()==Text.replace("Value","Count",2)
    View._Step()
    assert Code.Get()==Text
    Code.Set("Date = datetime.now()\n")
    Editor.SetInsertionPoint(8)
    Rows = []
    with patch.object(View,"_Menu",lambda Title,Items,*Rest:Rows.extend(Items)):
        View._Quick_Fixes()
        assert Rows[0][0]=="from datetime import datetime",Rows
        Rows[0][2]()
        next(Action for Label,Detail,Action in Rows if Label=="Apply changes")()
    assert Code.Get().startswith("from datetime import datetime")
    View._Side_By_Side()
    View._Dialog.Redraw()
    View._Close_Dialog()
    Window = View._Add_Group("Code",Floating=True)
    Window._Studio()
    Window._Close_Dialog()
    Window._Window_Explorer()
    Window._Close_Dialog()
    Window._Window_Problems()
    Window._Close_Dialog()
    Window._Split_Window()
    assert Window._Peer and Window._Peer._Code.Get()==Window._Code.Get()
    Window._Peer._Code.Set("# Linked")
    Window._Peer._Edit()
    assert Window._Code.Get()==View._Code.Get()=="# Linked"
    Window._Step()
    assert Window._Peer._Code.Get()==Window._Code.Get() and Window._Code.Get()!="# Linked"
    Window._Close_Peer()
    View._Close_Groups()
    Design = View._Add_Group("Design",Floating=True)
    Design._Selected = [Design._Page["nodes"][0]["id"]]
    for Events in (False,True):
        Design._Window_Fields(Events)
        Design._Close_Dialog()
    View._Close_Groups()
    print("PASS",View._Backend,"scope, navigation, views, multiple selections, rename preview, quick fixes and undo")

def _Build(View):
    Root = View._Root
    def _Exercise():
        try:
            _Tools(View)
            assert not Root._Error,Root._Error
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Done.set()
            if Mode=="TK":
                Root.Close()
                Root._App.ExitMainLoop()
    Root.After(900,_Exercise)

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
