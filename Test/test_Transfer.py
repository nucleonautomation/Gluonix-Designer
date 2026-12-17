"""Project comparison and cross-folder copy checks."""

import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
from Lib.L_Project import Create_Project, Create_Widget, History, Require_Project, Widget_Paths
from Lib.L_Transfer import Compare_Pages, Copy_Properties, Copy_Python, Transfer

class Transfers(unittest.TestCase):
    def setUp(self):
        Temp = Source_Root / "Temp"
        Temp.mkdir(exist_ok=True)
        Work = tempfile.TemporaryDirectory(dir=Temp)
        self.addCleanup(Work.cleanup)
        self._Folder = Path(Work.name) / "From"
        self._Folder.mkdir()
        self._Target = Path(Work.name) / "To"
        self._Source = Create_Project()
        Page = self._Source["screens"][0]
        Page["nodes"] = [
            Create_Widget("Frame", "Card", 30, 50),
            Create_Widget("Button", "Start", 10, 20, Parent="Card"),
            Create_Widget("Image", "Icon", 10, 80, Parent="Card", Path="Badge.png"),
            Create_Widget("Frame", "Other", 280, 50),
            Create_Widget("Button", "Start", 20, 25, Parent="Other"),
        ]
        Page["nodes"][1]["events"]["On_Click"] = "Start_Click"
        self._Source["code"] = "def Start_Click(Root, Widget, Event):\n    Update(Root.Main.Card.Start)\n"
        self._Source["scripts"] = [dict(name="Tools.py",code="def Update(Item):\n    Item.Set('OK')\n")]
        self._Page = Require_Project(self._Source)["screens"][0]
        (self._Folder / "Badge.png").write_bytes(b"icon")
        self._Dest = deepcopy(self._Source)
        self._Dest["screens"][0]["name"] = "Home"
        self._Dest["code"] = "def Start_Click(Root, Widget, Event):\n    pass\n"

    def test_Copy_Tree(self):
        Before = deepcopy(self._Dest)
        Keys = [Node["id"] for Node in self._Page["nodes"][:2]]
        Result, Index, Selection, Message = Transfer(self._Source, 0, Keys, self._Folder, self._Dest, 0,
                                                     self._Target, Match=True)
        self.assertEqual(Before, self._Dest)
        self.assertEqual(Index, 0)
        self.assertEqual(len(Selection), 1)
        self.assertEqual(Widget_Paths(Result)[Selection[0]], "Home.Card_1")
        Nodes = Result["screens"][0]["nodes"]
        self.assertEqual(len(Nodes), 8)
        self.assertEqual(Nodes[-2]["parent_id"], Selection[0])
        self.assertEqual(Nodes[-2]["events"]["On_Click"], "Start_Click_1")
        self.assertIn("Update_1(Root.Home.Card_1.Start)", Result["code"])
        self.assertEqual((self._Target / Nodes[-1]["props"]["Path"]).read_bytes(), b"icon")
        self.assertEqual(Nodes[1]["events"]["On_Click"], "Start_Click")
        self.assertEqual(self._Page["nodes"][1]["events"]["On_Click"], "Start_Click")

    def test_Compare_And_Update(self):
        Different = self._Dest["screens"][0]
        Target = Different["nodes"][1]
        Target["props"]["Left"] = 220
        Target["events"]["On_Click"] = "Keep"
        Rows = {Name: (Status, Fields) for Name, A, B, Status, Fields in Compare_Pages(self._Page, Different)}
        self.assertEqual(Rows["Card.Start"], ("Changed", [("Left", 10, 220), ("On_Click", "Start_Click", "Keep")]))
        self.assertEqual(Rows["Other.Start"][0], "Same")
        Document, Index, Selection, Message = Copy_Properties(self._Page, {Target["id"]}, self._Folder,
                                                             self._Dest, 0, self._Target)
        New = Document["screens"][0]["nodes"][1]
        self.assertEqual(New["props"]["Left"], 10)
        self.assertEqual(New["events"]["On_Click"], "Keep")
        self.assertEqual(Target["props"]["Left"], 220)
        self.assertEqual(New["id"], Target["id"])

    def test_Copy_Screen(self):
        Model = History(self._Source)
        Document, Index, Selection, Message = Transfer(self._Source, 0, [], self._Folder, self._Source, 0,
                                                       self._Folder, Whole=True, Same_Project=True)
        self.assertEqual(Index, 1)
        self.assertEqual(Document["screens"][1]["name"], "Main_1")
        self.assertEqual(Document["code"], self._Source["code"])
        self.assertEqual(len(Widget_Paths(Document)), 12)
        self.assertEqual(len(Model._Document["screens"]), 1)

    def test_Projects_With_Shared_Ids(self):
        Target = self._Dest["screens"][0]
        Document, Index, Keys, Message = Transfer(self._Source, 0, [self._Page["nodes"][1]["id"]],
                                                  self._Folder, self._Dest, 0, self._Target,
                                                  Parent=Target["nodes"][3]["id"])
        self.assertIn("Home.Other.Start_1", Widget_Paths(Document).values())
        self.assertIn("Root.Home.Other.Start_1", Document["code"])

    def test_Python_Files(self):
        Original = self._Dest["code"]
        Name = Copy_Python(self._Source, self._Dest, "main.py", self._Folder, self._Target)
        self.assertEqual(Name, "main_1.py")
        self.assertEqual(Original, self._Dest["code"])
        self.assertEqual(self._Dest["scripts"][-1]["code"], self._Source["code"])

    def test_Failed_Copy(self):
        Target = deepcopy(self._Dest)
        self._Page["nodes"][2]["props"]["Path"] = "../outside.png"
        with self.assertRaises(ValueError):
            Transfer(self._Source, 0, [], self._Folder, self._Dest, 0, self._Target, Whole=True)
        self.assertEqual(Target, self._Dest)

