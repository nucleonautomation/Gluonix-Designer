"""Static index, editor guardrails and restricted debugger expressions."""
import sqlite3
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from App.A_Index_Worker import Prepare
from App.A_Matches import Search, Options
from App.A_Selections import Fold_Text, Expand_Text
from App.A_Symbols import Project_Index
from App.A_Workbench import Listings
from Lib.L_Debug import Inspect_Value

class Workbench_Tests(unittest.TestCase):
    def test_cache(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"Temp") as Work:
            with patch("Lib.L_Preview.Temporary_Root",Path(Work)):
                Sources = {"a.py":"raise RuntimeError()\nclass Résumé:\n    def Show(self):\n        return 42\n",
                           "b.py":"Name = Résumé()\n","c.py":"def Unfinished(:\n    pass\n"}
                Rows = []
                def _Read():
                    return Prepare(Sources,"b.py",lambda *Row:Rows.append(Row),3)
                Cold = _Read()
                self.assertEqual(list(Cold),["b.py","a.py","c.py"])
                self.assertFalse(any(Hit for Item,Hit in Cold.values()))
                Hot = _Read()
                self.assertTrue(all(Hit for Item,Hit in Hot.values()))
                self.assertNotIn("_Tree",vars(Hot["a.py"][0]))
                self.assertEqual(Hot["a.py"][0].Scope(3),("Résumé","Show"))
                self.assertEqual(Hot["a.py"][0]._Tree.body[1].name,"Résumé")
                self.assertEqual(Hot["c.py"][0]._Errors[0][0],1)
                Sources["b.py"] += "Year = 2026\n"
                Changed = _Read()
                self.assertFalse(Changed["b.py"][1])
                self.assertEqual(Rows[-1][-1],2)
                Database = sqlite3.connect(Path(Work)/"SymbolCache/Symbols.sqlite")
                try:
                    Database.execute("UPDATE Symbols SET Payload='damaged'")
                    Database.commit()
                finally:
                    Database.close()
                self.assertFalse(any(Hit for Item,Hit in _Read().values()))

    def test_project(self):
        Sources = {f"Helper{Number}.py":f"def Run{Number}():\n    return 0\n" for Number in range(25)}
        Sources["main.py"] = "Value = Run12()\n"
        Index = Project_Index()
        Index._Priority = "main.py"
        Index.Update(Sources,Report=lambda *Row:None)
        Errors,Outline,Links = Listings(Index,"main.py")
        self.assertFalse(Errors)
        self.assertEqual(Links,[("Uses   Run12","Helper12.py",1)])
        self.assertEqual(len(Outline),26)
        self.assertNotIn("_Tree",vars(Index._Files["Helper12.py"]))

    def test_fold(self):
        Original = "def A():\n    print(3)\n\nclass B:\n    pass\n"
        Text,Hidden = Fold_Text(Original.split("\n"),{1,4},{1:2,4:5})
        self.assertEqual(Expand_Text(Text,Hidden),Original)
        self.assertEqual(Expand_Text(Text.replace("A()","Add()"),Hidden),Original.replace("A()","Add()"))
        for Invalid in (Text+Text,Text.replace("folded","open"),Text.split("\n")[0]):
            with self.assertRaises(ValueError):
                Expand_Text(Invalid,Hidden)

    def test_budget(self):
        for Regex in (False,True):
            Settings = Options("abc","a",Regex=Regex,Replace=True,Budget=1)
            with self.assertRaisesRegex(ValueError,"memory budget"):
                Search({"sample":"abc"*2000},Settings)
            self.assertEqual(len(Search({"sample":"abc"*800},Settings)),800)

    def test_inspection(self):
        Items = {"count":[1,2]}
        Frame = sys._getframe()
        self.assertTrue(Inspect_Value("Items['count'][0] == 1",Frame))
        for Expression in ("Items.clear()","__import__('os')","Items.__class__"):
            with self.assertRaises(ValueError):
                Inspect_Value(Expression,Frame)
        self.assertEqual(len(Items),1)
