"""Designer model, project files and static Python tools."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from Lib.L_Project import Create_Project, History, Read_Project, Save_Project, Require_Script_Name
from Lib.L_Design import Themes, Create_Component, Insert_Component, Detach, Theme_Page, Responsive_Page
from Lib.L_Preview import Temporary_Root
from Lib.L_Transfer import Transfer

def Example():
    Document = Create_Project(True)
    Page = Document["screens"][0]
    Frame = next(Item for Item in Page["nodes"] if Item["name"] == "Summary")
    Frame["layout"] = dict(anchor="lrt", compact=dict(width="60%"))
    Document["options"] = dict(theme="Light", themes=deepcopy(Themes))
    Page["tokens"] = dict(Background="Background")
    Count = next(Item for Item in Page["nodes"] if Item["name"] == "Count")
    Count["tokens"] = dict(Foreground="Primary")
    Definition = Create_Component(Document,Page,Frame,"Card")
    Definition["code"] = "def Card_Value():\n    return 42\n"
    Insert_Component(Document,Page,"Card")
    Document["scripts"] = [dict(name="Shared/Tools.py",code="def Shared_Value():\n    return Card_Value()\n")]
    return Document

class Studio(unittest.TestCase):
    def test_Round_Trip(self):
        Model = History(Example())
        Document = Model._Document
        Before = deepcopy(Document)
        Page = Document["screens"][0]
        Counts = [Item for Item in Page["nodes"] if Item["name"]=="Count"]
        Counts[1]["props"]["Value"] = "Shared"
        Model.Commit(Before)
        self.assertEqual([Node["props"]["Value"] for Node in Page["nodes"] if Node["name"]=="Count"], ["Shared"]*2)
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            File = Path(Folder)/"App/Main.py"
            Save_Project(Document,File)
            self.assertEqual(Read_Project(File),Document)
            self.assertTrue((File.parent/"Components/Card.py").is_file())
            self.assertNotIn("self.Summary.Count", (File.parent/"Screens/Main.py").read_text(encoding="utf-8"))
            Second = next(Item for Item in Page["nodes"] if Item["name"] == "Card_1")
            Detach(Page,Second)
            Save_Project(Document,File,True)
            self.assertEqual(Read_Project(File),Document)
            Other = Transfer(Document,0,[],File.parent,Create_Project(),0,Path(Folder),Whole=True)[0]
            self.assertFalse(any("part" in Item or "component" in Item for Item in Other["screens"][-1]["nodes"]))

    def test_Design(self):
        Document = Example()
        Page = Document["screens"][0]
        Dark = Theme_Page(Document,Page,"Dark")
        self.assertEqual(Dark["props"]["Background"], Themes["Dark"]["Background"])
        self.assertNotEqual(Page["props"]["Background"],Dark["props"]["Background"])
        Small = Responsive_Page(Dark,(400,700))
        self.assertEqual(next(Item for Item in Small["nodes"] if Item["name"]=="Summary")["props"]["Width"],240)
        for Name in ("../file.py","X/../file.py","/file.py","Dir/con.py",r"..\file.py"):
            self.assertRaises(ValueError,Require_Script_Name,Name)

    def test_Invalid_Layouts(self):
        for Key, Value in (("width","bad"),("flow","broken"),("gap",-1),("anchor","south"),("columns",0)):
            Document = Example()
            Document["screens"][0]["nodes"][0]["layout"] = {Key:Value}
            self.assertRaises(ValueError, History, Document)

    def test_Editing(self):
        from UI.X_Code_Tools import Analyze, Edit_Lines
        self.assertIsNotNone(Analyze("def oops(:", "", 4)[3])
        self.assertEqual(Edit_Lines("abc",0,0,"Comment")[0],"# abc")
        self.assertEqual(Analyze("(1)",None,4)[0][0],2)
        self.assertEqual(Edit_Lines("One\nTwo",0,0,"Down")[0],"Two\nOne")
        self.assertEqual(Edit_Lines("One\nTwo",4,5,"Up")[0],"Two\nOne")
        self.assertEqual(Edit_Lines("One\nTwo",0,4,"Duplicate")[0],"One\nOne\nTwo")
        self.assertEqual(Analyze("A\nB","A",4)[2],[2])
