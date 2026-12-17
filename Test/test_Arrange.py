"""Static checks for design geometry, scopes and live appearance."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import unittest
import tempfile

from Lib.L_Project import Create_Project, Create_Widget, Require_Project, Read_Project, Save_Project
from App.A_Arrange import Arrange
from App.A_Intelligence import Rename_Local, Symbols
from App.A_Checks import Layout_Issues
from App.A_Processes import Processes_Mixin

class Editing(unittest.TestCase):
    def setUp(self):
        self._Document = Create_Project()
        self._Page = self._Document["screens"][0]
        self._Nodes = self._Page["nodes"] = [Create_Widget("Button",Name,X,Y,W,H) for Name,X,Y,W,H in
                       (("One",20,40,60,24),("Two",80,95,84,42),("Three",310,210,100,60))]
        Require_Project(self._Document)
        self._Keys = [Node["id"] for Node in self._Nodes]

    def _Arrange(self, Action):
        Arrange(self._Page,self._Keys,set(),Action)
        return [Item["props"] for Item in self._Nodes]

    def test_Edges(self):
        for Action,Key,Value in (("Left","Left",310),("Right","Left",350),("Top","Top",210),
                                 ("Bottom","Top",246),("Center_X","Left",330),("Center_Y","Top",228),
                                 ("Width","Width",100),("Height","Height",60)):
            with self.subTest(Action=Action):
                self.setUp()
                self.assertEqual(self._Arrange(Action)[0][Key],Value)

    def test_Parent(self):
        First,Middle,Last = self._Arrange("Parent")
        self.assertEqual(First["Left"]+Last["Left"]+Last["Width"],520)
        self.assertEqual(First["Top"]+Last["Top"]+Last["Height"],388)
        self.assertEqual(Middle["Left"]-First["Left"],60)

    def test_Spacing(self):
        First,Middle,Last = self._Arrange("Distribute_X")
        self.assertEqual(Middle["Left"]-First["Left"]-First["Width"],Last["Left"]-Middle["Left"]-Middle["Width"])
        self.assertEqual(Last["Left"],310)
        self._Arrange("Pack_Y")
        self.assertEqual(Middle["Top"],64)
        self.assertEqual(Last["Top"],106)

    def test_Atomic(self):
        Original = deepcopy(self._Page)
        with self.assertRaises(ValueError):
            Arrange(self._Page,self._Keys[::-1],set(),"Right")
        with self.assertRaises(ValueError):
            Arrange(self._Page,self._Keys,{self._Keys[0]},"Left")
        self.assertEqual(self._Page,Original)
        self._Nodes[0]["props"]["Pane"] = "Other"
        with self.assertRaises(ValueError):
            self._Arrange("Center")

    def test_Styles(self):
        self._Document["options"]["styles"] = {"Primary":{"Background":"#556677"}}
        self._Nodes[0]["style"] = "Primary"
        Folder = Path(__file__).resolve().parents[1]/"Temp"
        Folder.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Folder) as Name:
            File = Path(Name)/"Test/Main.py"
            Save_Project(self._Document,File)
            self.assertEqual(self._Document,Read_Project(File))

    def test_Layout(self):
        self._Nodes[1]["props"].update(Left=34,Top=42)
        self._Nodes[2]["props"]["Left"] = 500
        self.assertEqual(len(list(Layout_Issues(self._Document))),2)

    def test_Scopes(self):
        Code = "def First(Count: int):\n    Size = 2\n    return Size, 'Size'\ndef Second():\n    Size = 4\n"
        Changed = Rename_Local(Code,2,"Size","Length")
        self.assertEqual(Changed,Code.replace("Size","Length",2))
        self._Document["code"] = Code
        Names = Symbols(self._Document,"main.py",2)
        self.assertEqual(Names["Count"],"int")
        self.assertEqual(Names["Size"],"int")
        self.assertNotIn("Count",Symbols(self._Document,"main.py",5))
        with self.assertRaises(ValueError):
            Rename_Local(Code,2,"Size","Count")

    def test_Git_Arguments(self):
        View = Processes_Mixin()
        View._Path = Path(__file__)
        Calls,Menu = [],[]
        View._Git_State = {"unborn":False}
        View._Git_Write = Calls.append
        View._Menu = lambda Title,Rows:Menu.extend(Rows)
        View._Git_File("file with spaces.py")
        next(Action for Name,Detail,Action in Menu if Name=="Stage file")()
        self.assertEqual(Calls[-1],["add","--","file with spaces.py"])
