"""Check native Studio commands, shared controls, project history and docked editing."""

import sys
import tempfile
import traceback
from pathlib import Path
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import Designer

Passed = []

def _Command(View, Open, Label, Answer=None):
    Rows = []
    def _List(Title, Items, *Args):
        Rows.extend(Items)
    with patch.object(View,"_Menu",_List):
        Open()
    Action = next(Action for Text, Detail, Action in Rows if Text==Label)
    if Answer is None:
        Action()
    else:
        with patch.object(View,"_Ask",lambda Title, Default, Accept, *Rest:Accept(Answer)):
            Action()

def _Responsive_Selection(View):
    from copy import deepcopy
    def _Item(Name):
        return next(Item for Item in View._Page["nodes"] if Item["name"] == Name)
    Before = deepcopy(View._Document)
    View._Select(_Item("Add")["id"])
    View._Select(_Item("Reset")["id"], True)
    _Command(View, View._Responsive, "Stretch both")
    assert all(_Item(Name)["layout"] == {"anchor":"ltrb"} for Name in ("Add", "Reset"))
    _Command(View, View._Responsive, "Custom layout", "{'width':'40%'}")
    assert all(_Item(Name)["layout"] == {"width":"40%"} for Name in ("Add", "Reset"))
    _Command(View, lambda: _Command(View, View._Themes, "Bind Background"), "Primary")
    assert all(_Item(Name)["tokens"]["Background"] == "Primary" for Name in ("Add", "Reset"))
    for Step in range(3):
        View._Step()
    assert View._Document == Before
    View._Select(_Item("Summary")["id"])
    View._Select(_Item("Card_1")["id"], True)
    _Command(View, View._Child_Layout, "All descendants inherit")
    _Command(View, View._Responsive, "Stretch both")
    assert all(_Item(Name)["layout"] == dict(anchor="ltrb", children="all") for Name in ("Summary", "Card_1"))
    View._Select(_Item("Count")["id"])
    _Command(View, View._Responsive, "Fixed")
    assert _Item("Count")["layout"] == {"anchor":"lt"}
    _Command(View, View._Responsive, "Use inherited layout")
    assert "layout" not in _Item("Count")
    View._Step()
    View._Select(_Item("Summary")["id"])
    _Command(View, View._Child_Layout, "Clear direct overrides")
    assert "layout" not in _Item("Count")
    View._Step()
    _Command(View, View._Child_Layout, "Clear all descendant overrides")
    assert "layout" not in _Item("Count")
    for Step in range(4):
        View._Step()
    assert View._Document == Before
    print("PASS shared responsive settings, theme bindings, container scopes, linked overrides and undo")

def _Tools(View):
    from App.A_Library import Asset_Index
    from App.A_Sharing import Read_Snippets
    from Lib.L_Project import Read_Project
    from PIL import Image
    _Command(View,View._Themes,"Use Dark")
    assert View._Displayed_Page()["props"]["Background"]=="#101827"
    _Command(View,View._Themes,"Use Auto")
    assert View._Document["options"]["theme"]=="Auto"
    assert View._Displayed_Page()["props"]["Background"]=="#FFFFFF"
    _Command(View,View._Themes,"Use bound colors only")
    assert not View._Document["options"]["theme_defaults"]
    _Command(View,View._Themes,"Use Light")
    _Command(View,View._Devices,"Mobile")
    assert View._Displayed_Page()["props"]["Width"]==390
    _Command(View,View._Devices,"Design size")
    assert View._Device is None
    View._Select(next(Item["id"] for Item in View._Page["nodes"] if Item["name"]=="Add"))
    _Command(View,View._Responsive,"Half to full")
    _Command(View,View._Devices,"Mobile")
    assert next(Item["props"]["Width"] for Item in View._Displayed_Page()["nodes"] if Item["name"]=="Add")==390
    _Command(View,View._Devices,"Design size")
    _Command(View,View._Responsive,"Fixed")
    View._Select(next(Item["id"] for Item in View._Page["nodes"] if Item["name"]=="Summary"))
    _Command(View,View._Frame_Library,"Save selected frame","Test_Card")
    Library = Read_Project(View._Folder/"Library/Test_Card/Main.py")
    assert Library["screens"][0]["nodes"][0]["name"]=="Summary"
    _Command(View,View._Components,"Insert Card")
    assert View._Node["name"]=="Card_2"
    _Command(View,View._Components,"Detach selected frame")
    assert "component" not in View._Node
    View._Step()
    View._Step()
    Snippet = View._Folder/"Example.py"
    Snippet.write_text(repr({"Print":"print(1)"}), encoding="utf-8")
    assert Read_Snippets(Snippet)=={"Print":"print(1)"}
    Image_File = View._Folder/"Example.png"
    Image.new("RGB",(5,5),"navy").save(Image_File)
    with patch.object(View._Root,"File",return_value=str(Image_File)):
        View._Import_Image()
    View._Close_Dialog()
    Folder = View._Path.parent
    Name = next((Folder/"Assets").glob("*.png"))
    (Name.parent/"Duplicate.png").write_bytes(Name.read_bytes())
    assert any("Duplicate of" in Detail for Key,Detail in Asset_Index(View._Document,Folder))
    View._Select(next(Item["id"] for Item in View._Page["nodes"] if Item["name"]=="Add"))
    View._Arrange_Do("group")
    Group = View._Node
    Key = next(Item["id"] for Item in View._Page["nodes"] if Item["name"]=="Reset")
    View._Change_Design(lambda: View._Reparent(Key,Group))
    assert View._Node["parent_id"]==Group["id"]
    View._Step()
    View._Step()
    print("PASS themes, mobile preview, layout, components, frame library, snippets, image import, duplicates and reparenting")

def _Exercise(View):
    Root = View._Root
    def _Check():
        try:
            from App.A_Development import Format_Code, Rename_Symbol
            from App.A_Debug import Diagnostics
            from Lib.L_Project import Save_Project, Read_Project
            from test_Studio import Example
            assert Format_Code("A=1") == "A = 1\n"
            Document = Example()
            File = View._Folder / "Test" / "Main.py"
            Save_Project(Document,File)
            View._Reset(Document,File)
            assert not Diagnostics(Document,File.parent)
            _Responsive_Selection(View)
            _Tools(View)
            New = Rename_Symbol(Document,"Add_Glass","Increment")
            assert "Increment" in New["screens"][0]["code"] and "Add_Glass" not in New["screens"][0]["code"]
            assert not Diagnostics(New,File.parent)
            View._Selected = [View._Page["nodes"][0]["id"]]
            for Open in (View._Studio, View._Explorer, View._Welcome, View._Themes, View._Responsive, View._Components,
                         View._Devices, View._Arrange, View._Assets, View._Problems, View._History_Menu, View._Debug_Menu,
                         View._Layout_Tools, View._Python_Tools, View._Outline_Project, View._Bookmarks_Menu,
                         View._Folded, View._Snippets, View._Frame_Library):
                Open()
                assert View._Dialog, Open
                View._Dialog.Redraw()
                View._Close_Dialog()
            View._Find_Project()
            assert View._Results._Active()
            View._Results.Close()
            View._Selected = [next(Node["id"] for Node in View._Page["nodes"] if Node["name"]=="Summary")]
            View._Arrange_Do("group")
            assert "Root.Main.Group_1.Summary.Count" in View._Page["code"]
            View._Arrange_Do("ungroup")
            assert "Root.Main.Summary.Count" in View._Page["code"]
            View._Share_Window()
            View._Close_Dialog()
            File_Copy = next((View._Settings.parent/"Transfers").glob("*/Selection.gluonix"))
            Transfer_Copy = Read_Project(File_Copy)
            assert Transfer_Copy["screens"][0]["nodes"][0]["name"] == "Summary"
            View._Selected = []
            View._Paste_Library(Transfer_Copy,File_Copy.parent)
            assert View._Node["name"] == "Summary_1"
            View._Step()
            View._Selected = [View._Page["nodes"][0]["id"]]
            View._Arrange_Do("group")
            assert View._Node["kind"] == "Frame"
            View._Arrange_Do("ungroup")
            View._Arrange_Do("hide")
            View._Arrange_Do("show")
            View._Toggle_Split()
            assert View._Code and View._Code_Host and View._Board
            View._Jump("Shared/Tools.py",2)
            View._Bookmark()
            assert ("Shared/Tools.py",2) in View._Bookmarks
            View._Breakpoint()
            assert View._Breakpoints["Shared/Tools.py"] == [2]
            View._Code.Edit_Lines("Duplicate")
            View._Sync_Code()
            assert View._Code.Get().count("return") == 2
            View._Save()
            assert Read_Project(File)==View._Document
            Revision = next(View._History_Directory().glob("*.gluonix"))
            assert Read_Project(Revision)["scripts"][0]["code"].count("return")==1
            _Command(View,lambda:View._Revision(Revision),"Restore code   /   Shared/Tools.py")
            assert View._Code.Get().count("return")==1
            View._Step()
            assert View._Code.Get().count("return")==2
            View._Remember_Workspace(True)
            View._Restore_Workspace()
            assert View._Active_File=="Shared/Tools.py" and View._Coding
            View._Dock("left",0)
            assert View._Left==0 and View._Code_Host
            View._Reset_Docks()
            View._Toggle_Split()
            assert not View._Code_Host and View._Code
            assert not Root._Error, Root._Error
            print("PASS Studio, commands, grouping, history, format, rename, split, breakpoint and dock panels")
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(550, _Check)

Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=Temporary) as Folder:
    Designer.Launch("TK", Path(Folder), Browser=False, On_Build=_Exercise)
sys.exit(0 if Passed else 1)
