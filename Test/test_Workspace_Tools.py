"""Offline checks for incremental builds, language scope and workspace guardrails."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from App.A_Addons import Require_Pins
from App.A_Build_Progress import Build_Progress
from App.A_Build_Worker import _Incremental
from App.A_Design_Audit import Design_Index, Rename_Preview
from App.A_Language import Unit
from App.A_Workspace_Tools import Search_Open
from Lib.L_Project import Create_Project, Widget_Paths

class Studio_Tests(unittest.TestCase):
    def test_pins(self):
        for Pins in ([],["a==1","A==2"],["a_b==1","A-b==2"],["-r other.txt"],["pkg>=1"],["pkg==1 --index-url extra"]):
            with self.assertRaises(ValueError):
                Require_Pins(Pins)

    def test_scope(self):
        Sources = {"main.py":"print(1)","Helper.py":"def Helper(): pass"}
        self.assertEqual(Unit(Sources,set(),"Helper.py",True)._Text,Sources["Helper.py"])
        self.assertIn("print(1)",Unit(Sources,set(),"Helper.py")._Text)
        with self.assertRaises(ValueError):
            Search_Open([Sources],"pr")
        Matches,More = Search_Open([{"X":"Hello World\n"*501}],"HELLO")
        self.assertTrue(More)
        self.assertEqual((len(Matches),Matches[-1][2]),(500,500))

    def test_audit(self):
        Document = Create_Project(True)
        Document["code"] += "\ndef Go(Root):\n    Root.Show('Unknown')\n    Root.Show(Target)\n"
        Document["scripts"] = [dict(name="Bad.py",code="def Incomplete(")]
        Report = Design_Index(Document)
        self.assertEqual({Row[1] for Row in Report[3]},{"Unknown","Dynamic"})
        self.assertEqual(len(Report[4]),2)
        Key = next(Key for Key,Name in Widget_Paths(Document).items() if Name.endswith(".Count"))
        with self.assertRaises(ValueError):
            Rename_Preview(Document,Key,"Meter")
        self.assertIn("Root.Main.Summary.Count",Document["screens"][0]["code"])

    def test_incremental(self):
        # Use text placeholders. Only the Docker tests produce executable files.
        with TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"Temp") as Name:
            Folder = Path(Name)
            Profile = dict(cache=str(Folder/"Cache"),clean=False)
            File = Folder/"Module.py"
            def _Fake(Source):
                Target = Source.with_suffix(".pyc")
                Source.replace(Target)
                return Target
            def _Optimize(Source, Module, Stage, Work):
                Binary = Stage/"Binary"
                Binary.mkdir(exist_ok=True)
                (Binary/"Sample.so").write_bytes(Source.read_bytes())
                return "Binary/Sample.so"
            def _Run(Text, Module=None):
                File.write_text(Text)
                Task = Build_Progress([File.name],False)
                Output = _Incremental(File,File.name,Profile,Folder,Folder,Task,Module)
                Task.Check()
                self.assertFalse(File.exists())
                self.assertEqual(Output.read_text(),Text)
                return Task._Cached
            with patch("App.A_Build_Worker._Bytecode",side_effect=_Fake),patch("App.A_Build_Worker.Optimize",side_effect=_Optimize),patch("App.A_Build_Worker.version",return_value="v1"):
                for Module in (None,"Sample"):
                    Profile["clean"] = False
                    self.assertEqual(_Run("a",Module),0)
                    self.assertEqual(_Run("a",Module),1)
                    self.assertEqual(_Run("b",Module),0)
                    Profile["clean"] = True
                    self.assertEqual(_Run("b",Module),0)
