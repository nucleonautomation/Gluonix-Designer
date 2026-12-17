"""Project storage and geometry tests that do not select a GUI backend."""

import unittest
from copy import deepcopy

from Lib.L_Project import Create_Project, Create_Widget, History, Require_Project
from Lib.L_Runtime import Layout_Geometry
from Lib.L_Design import Responsive_Page
from UI.X_Regions import Regions, Require_Layout

class Container_Models(unittest.TestCase):
    def setUp(self):
        self._Document = Create_Project()
        self._Page = self._Document["screens"][0]
        self._Tabs = Create_Widget("Tabs","Pages",10,20,440,310)
        self._Split = Create_Widget("Splitter","Split",8,9,400,235,Parent="Pages",Pane="Second")
        self._Child = Create_Widget("Label","Count",5,6,90,25,Parent="Split",Pane="Second")
        self._Page["nodes"] = [self._Tabs,self._Split,self._Child]
        Require_Project(self._Document)

    def test_Origins_And_Visibility(self):
        Boxes,Origins,Hidden = Layout_Geometry(self._Page)
        self.assertEqual(Hidden,{self._Split["id"],self._Child["id"]})
        self.assertEqual(Boxes[self._Split["id"]],(18,63,400,235))
        self.assertEqual(Boxes[self._Child["id"]][:2],(226,69))
        self._Tabs["props"]["Active"] = "Second"
        self.assertFalse(Layout_Geometry(self._Page)[2])

    def test_Percent_Of_Pane(self):
        self._Child["layout"] = {"width":"50%"}
        Displayed = Responsive_Page(self._Page,(900,650))
        self.assertEqual(Displayed["nodes"][-1]["props"]["Width"],98)

    def test_Invalid_Parent_Or_Pane(self):
        Model = History(self._Document)
        Before = deepcopy(self._Document)
        self._Child["props"]["Pane"] = "Missing"
        self.assertRaises(ValueError,Model.Commit,Before)
        self.assertEqual(Model._Document,Before)
        for Kind,Props in (("Tabs",dict(Choices="A,A")),("Splitter",dict(Split="120%")),("Dock",dict(Side="Middle"))):
            self.assertRaises(ValueError,Require_Layout,Kind,Props)

    def test_Dock_And_Tiny_Sizes(self):
        for Side in ("Left","Right","Top","Bottom"):
            for Width,Height in ((800,400),(2,1),(121,55)):
                for Collapsed in (True,False):
                    Boxes,Visible,Headers = Regions("Dock",dict(Side=Side,Collapsed=Collapsed),Width,Height)
                    self.assertEqual("Panel" not in Visible,Collapsed)
                    for X,Y,W,H in [*Boxes.values(),Headers["Divider"]]:
                        self.assertTrue(0<=X<=X+W<=Width and 0<=Y<=Y+H<=Height)

    def test_Duplicate_Branch(self):
        Model = History(self._Document)
        Model.Paste(self._Page,Model.Branch(self._Page,[self._Tabs["id"]]))
        Require_Project(self._Document)
        self.assertEqual(self._Page["nodes"][-1]["props"]["Pane"],"Second")
        self.assertEqual(self._Page["nodes"][-1]["parent_id"],self._Page["nodes"][-2]["id"])
