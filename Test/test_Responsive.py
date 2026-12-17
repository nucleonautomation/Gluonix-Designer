"""Inherited container rules, saved overrides and pane-relative geometry."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from Lib.L_Design import Responsive_Page
from Lib.L_Project import Create_Project, Create_Widget, Read_Project, Require_Project, Save_Project
from Lib.L_Preview import Temporary_Root

def Example():
    Document = Create_Project()
    Page = Document["screens"][0]
    Page["props"].update(Width=400, Height=300)
    Outer = Create_Widget("Frame", "Outer", 0, 0, 400, 300)
    Outer.update(parent_id="", layout=dict(anchor="ltrb", children="all"))
    Inner = Create_Widget("Frame", "Inner", 20, 30, 200, 100, Parent="Outer")
    Inner.update(parent_id=Outer["id"])
    Button = Create_Widget("Button", "Action", 10, 20, 80, 40, Parent="Inner")
    Button.update(parent_id=Inner["id"])
    Other = Create_Widget("Button", "Other", 0, 0, 20, 20)
    Other.update(parent_id="")
    Page["nodes"] = [Outer, Inner, Button, Other]
    return Document

def _Boxes(Page, Size=(800, 450)):
    return [tuple(Item["props"][Key] for Key in ("Left", "Top", "Width", "Height"))
            for Item in Responsive_Page(Page, Size)["nodes"]]

class Responsive(unittest.TestCase):
    def setUp(self):
        self._Document = Example()
        self._Page = self._Document["screens"][0]
        self._Outer, self._Inner, self._Button, self._Other = self._Page["nodes"]

    def test_Scope(self):
        Before = deepcopy(self._Page)
        self.assertEqual(_Boxes(self._Page), [(0,0,800,450), (20,30,600,250), (10,20,480,190), (0,0,20,20)])
        self.assertEqual(Before, self._Page)
        self._Outer["layout"]["children"] = "direct"
        self.assertEqual(_Boxes(self._Page)[1:3], [(20,30,600,250), (10,20,80,40)])
        self._Outer["layout"]["anchor"] = "lrt"
        self.assertEqual(_Boxes(self._Page)[1], (20,30,600,100))
        del self._Outer["layout"]["children"]
        self.assertEqual(_Boxes(self._Page)[1], (20,30,200,100))

    def test_Added_And_Moved_Items(self):
        New = Create_Widget("Label", "New", 8, 12, 120, 36, Parent="Inner")
        New["parent_id"] = self._Inner["id"]
        self._Page["nodes"].append(New)
        self.assertEqual(_Boxes(self._Page)[-1], (8,12,520,186))
        self._Outer["layout"]["children"] = "direct"
        self.assertEqual(_Boxes(self._Page)[-1], (8,12,120,36))
        New.update(parent="Outer", parent_id=self._Outer["id"])
        self.assertEqual(_Boxes(self._Page)[-1], (8,12,520,186))
        self.assertNotIn("layout", New)
        New.update(parent="", parent_id="")
        self.assertEqual(_Boxes(self._Page)[-1], (8,12,120,36))

    def test_Overrides(self):
        self._Inner["layout"] = dict(width="50%")
        self.assertEqual(_Boxes(self._Page)[2], (10,20,280,40))
        self._Inner["layout"]["children"] = "none"
        self.assertEqual(_Boxes(self._Page)[2], (10,20,80,40))
        self._Inner["layout"]["children"] = "direct"
        self.assertEqual(_Boxes(self._Page)[2], (10,20,200,40))
        self._Button["layout"] = dict(anchor="lt")
        self.assertEqual(_Boxes(self._Page)[2], (10,20,80,40))
        self._Button.pop("layout")
        self._Inner["layout"] = dict(children="scale_direct")
        self.assertEqual(_Boxes(self._Page)[2], (30,50,240,100))

    def test_Scale(self):
        self._Outer["layout"]["children"] = "scale_all"
        self.assertEqual(_Boxes(self._Page)[1:3], [(40,45,400,150), (20,30,160,60)])
        self.assertEqual(_Boxes(self._Page, (200,150))[2], (5,10,40,20))
        self._Outer["layout"]["children"] = "scale_direct"
        self.assertEqual(_Boxes(self._Page)[2], (10,20,80,40))
        self._Inner["props"]["Mode"] = "Flow"
        self.assertEqual(_Boxes(self._Page)[1], (24,18,400,150))

    def test_Panes_And_Flow(self):
        self._Outer["kind"] = "Tabs"
        self._Outer["props"].update(Choices="First, Second", Header_Size=50)
        self._Inner["props"].update(Pane="First")
        self._Outer["layout"]["children"] = "scale_all"
        self.assertEqual(_Boxes(self._Page)[1], (40,48,400,160))
        self._Other.update(parent_id=self._Outer["id"], parent="Outer")
        self._Other["props"]["Pane"] = "First"
        for Mode, Expected in [("row", (216,8)), ("column", (8,116)), ("grid", (404,8))]:
            self._Outer["layout"]["children"] = Mode
            self.assertEqual(_Boxes(self._Page)[3][:2], Expected)
        self.assertEqual(_Boxes(self._Page,(390,300))[3][:2], (8,116))
        self._Other["props"]["Pane"] = "Second"
        self.assertEqual(_Boxes(self._Page)[3][:2], (8,8))

    def test_Breakpoints_And_Save(self):
        self._Outer["layout"] = dict(width="80%", children="all", compact=dict(width="100%"))
        self.assertEqual([Box[2] for Box in _Boxes(self._Page, (900,300))], [720,576,576,20])
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            File = Path(Folder)/"Nested"/"Main.py"
            Save_Project(self._Document, File)
            Saved = Read_Project(File)
            self.assertEqual(Saved, self._Document)
            self.assertEqual(_Boxes(Saved["screens"][0]), _Boxes(self._Page))

    def test_Invalid_Settings(self):
        for Item, Layout in [(self._Button, dict(children="all")), (self._Outer, dict(children="invalid")),
                             (self._Inner, dict(compact=dict(children="direct"))), (self._Page, dict(children="all"))]:
            Document = deepcopy(self._Document)
            Page = Document["screens"][0]
            next(Node for Node in [Page, *Page["nodes"]] if Node["id"] == Item["id"])["layout"] = Layout
            with self.assertRaisesRegex(ValueError, "child layout"):
                Require_Project(Document)
