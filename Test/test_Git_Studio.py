"""Stable generated declarations and Git presentation without a checkout."""

from copy import deepcopy
import difflib
from pathlib import Path
import tempfile
import unittest

from App.A_Git_History import Aligned_Diff, Graph_Rows, Require_Name
from App.A_Git_Review import _Both
from App.A_Repository import _Safe_Error
from Lib.L_Project import Create_Project, Create_Widget, Require_Project
from Lib.L_Source import Read_Source, Save_Source, _Sources

class Studio(unittest.TestCase):
    def test_Stable_Save(self):
        Document = Create_Project()
        Document["code"] = "raise AssertionError('inert')\n# end  \n"
        Page = Document["screens"][0]
        Page["nodes"] = [Create_Widget("Button","Run",42,18,Value="α\n'quoted'"),Create_Widget("Label","Caption",12,124)]
        Require_Project(Document)
        First = _Sources(Document)
        Page["props"] = dict(reversed(Page["props"].items()))
        Node = Page["nodes"][0]
        Node["props"] = dict(reversed(Node["props"].items()))
        self.assertEqual(First,_Sources(Document))
        Original = deepcopy(Document)
        Temporary = Path(__file__).resolve().parents[1]/"Temp"
        Temporary.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Temporary) as Folder:
            File = Path(Folder)/"Demo/Main.py"
            Save_Source(Document,File)
            Stamp = File.stat().st_mtime_ns
            Save_Source(Document,File,True)
            Node["props"]["Left"] += 1
            Save_Source(Document,File,True)
            self.assertEqual(Read_Source(File),Document)
            self.assertEqual(File.stat().st_mtime_ns,Stamp)
            self.assertTrue(File.read_text(encoding="utf-8").endswith(Document["code"]))
            Second = _Sources(Document)
            Delta = [Line.strip() for Key in First for Line in difflib.ndiff(First[Key].splitlines(),Second[Key].splitlines()) if Line.startswith(("+ ","- "))]
            self.assertEqual([Line.replace(" ","") for Line in Delta],["-Left=42,","+Left=43,"])
            Save_Source(Original,File,True)
            self.assertEqual(_Sources(Read_Source(File)),First)

    def test_Lanes(self):
        Text = "".join("\0".join((Key,Parents,"2026-01-01","Author","HEAD",Key,"")) for Key,Parents in [("d","b c"),("b","a"),("c","a"),("a","")])
        Rows = Graph_Rows(Text)
        self.assertEqual(Rows[0]["outgoing"],[0,1])
        self.assertEqual(Rows[2]["lane"],1)
        self.assertEqual(Rows[2]["outgoing"],[0])
        self.assertFalse(Rows[3]["outgoing"])

    def test_Review(self):
        self.assertEqual(Aligned_Diff("@@ -1 +1 @@\n-a\n+b\n+c\n ok\n")[1:],[("-","a","b"),("-","","c"),(" ","ok","ok")])
        self.assertEqual(_Both("x\n<<<<<<< HEAD\na\n=======\nb\n>>>>>>> branch\ny\n"),"x\na\nb\ny\n")
        self.assertNotIn("ghp_123",_Safe_Error("failure ghp_123"))
        for Value in ("-f","branch^","..","a b","@{1}"):
            with self.assertRaises(ValueError):
                Require_Name(Value)
