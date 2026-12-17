"""Worker, language service, refactoring and recovery contracts."""
import ast
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from App.A_Addons import Execute,Require_Addon
from App.A_Git_Review import Merge_Section
from App.A_Language import Position,Offset,Delta,Language,Unit,Server_Command
from App.A_Profiles import Require_Profile
from App.A_Recovery import Restore,_Delta,_Snapshot
from App.A_Refactor import Imports,Reorder
from App.A_Test_Tree import Discover,Test_Status,Debug_Test
from Lib.L_Project import Read_Project, Create_Project
from Lib.L_Preview import Temporary_Root

class Service_Tests(unittest.TestCase):
    def test_unicode(self):
        Old = "🍎 = 'test'\nß"
        New = "🍎 = 'test'\n🌎"
        for Index in range(len(Old)+1):
            self.assertEqual(Offset(Old,Position(Old,Index)),Index)
        self.assertEqual(Delta(Old,New)["text"],"🌎")
        Sources = {"a":"🍎abc","b":"456"}
        Document = Unit(Sources,set(),"a")
        With_Overlap = dict(range=dict(start=Position(Document._Text,1),end=Position(Document._Text,3)),newText="xyz")
        self.assertEqual(Document.Apply(Sources,[With_Overlap]),{"a":"🍎xyzc"})
        with self.assertRaises(ValueError):
            Document.Apply(Sources,[With_Overlap]*2)
        With_Overlap["range"]["end"] = Position(Document._Text,6)
        with self.assertRaises(ValueError):
            Document.Apply(Sources,[With_Overlap])

    def test_signature(self):
        Files = {"a":"def Join(Left, Right):\n    return Left+Right","b":"X = Join(A(), B())"}
        Node = ast.parse(Files["a"]).body[0]
        Edited = Reorder(Files,"a",Node,"Right, Left")
        self.assertIn("Join(Right, Left)",Edited["a"])
        self.assertEqual(Edited["b"],"X = Join(Left=A(), Right=B())")
        for Text in ("Join(*Items)","Other = Join","def Join(): pass","Join = 5"):
            with self.assertRaises(ValueError):
                Reorder(dict(Files,b=Text),"a",Node,"Right, Left")

    def test_imports(self):
        Text = "# import Old\nimport Old, Old as Alias\nfrom Old import Name\nfrom Scripts import Old\n"
        self.assertEqual(Imports({"A":Text},"Old.py","New.py")["A"],"# import Old\nimport New as Old, New as Alias\nfrom New import Name\nfrom Scripts import New as Old\n")
        with self.assertRaises(ValueError):
            Imports({"A":"import Scripts.Old"},"Old.py","New.py")

    def test_journal(self):
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            File = Path(Folder)/"a.gluonix"
            Project = Create_Project()
            _Snapshot(File,Project,dict(file="main.py",positions={}))
            Text = Project["code"]
            _Delta(File,"main.py",Text,Text+"# valid\n",[4,4])
            _Delta(File,"main.py","wrong base","bad",[0,1])
            with File.with_suffix(".edits").open("ab") as Stream:
                Stream.write(b"{")
            Draft = Read_Project(File)
            self.assertEqual(Restore(File,Draft)["positions"]["main.py"],[4,4])
            self.assertEqual(Draft["code"],Text+"# valid\n")
            Draft["code"] = "stale"
            self.assertEqual(Restore(File,Draft),{})

    def test_abrupt_exit(self):
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            File = Path(Folder)/"checkpoint.gluonix"
            Program = """
import sys,os
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from Lib.L_Project import Create_Project
from App.A_Recovery import _Snapshot,_Delta
File = Path(sys.argv[2])
Draft = Create_Project()
_Snapshot(File,Draft,dict(file="main.py",positions={}))
_Delta(File,"main.py",Draft["code"],"Unsaved = 8",[11,11])
os._exit(7)
"""
            Process = subprocess.run([sys.executable,"-I","-B","-c",Program,str(Path(__file__).resolve().parents[1]),str(File)],cwd=Folder,timeout=15)
            self.assertEqual(Process.returncode,7)
            Document = Read_Project(File)
            State = Restore(File,Document)
            self.assertEqual(Document["code"],"Unsaved = 8")
            self.assertEqual(State["positions"]["main.py"],[11,11])

    def test_profiles(self):
        for Value in (dict(backend="QQ"),dict(backend="WB",variables=["X=Y"]),dict(backend="TK",python="relative"),dict(backend="TK",save="yes")):
            with self.assertRaises(ValueError):
                Require_Profile(Value)

    def test_conflicts(self):
        Region = "<<<<<<< ours\nA\n||||||| ancestor\nB\n=======\nC\n>>>>>>> remote\n"
        for Key,Result in [("Ours","A\n"),("Theirs","C\n"),("Both","A\nC\n"),("Base","B\n")]:
            self.assertEqual(Merge_Section(Region*2,1,Key),Region+Result)

    def test_discovery(self):
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            Location = Path(Folder)/"Tests"
            Location.mkdir()
            (Location/"test_cases.py").write_text("raise AssertionError('never import')\ndef test_fun():\n    assert True\nclass Test_A:\n    def test_one(self): pass\n")
            Cases = Discover(Path(Folder))
            self.assertEqual(len(Cases),2)
            self.assertIn("Tests/test_cases.py::test_fun",Debug_Test(Path(Folder),Cases[0]))
            self.assertEqual(Test_Status("Tests/test.py::test_fun PASSED [100%]"),("Tests/test.py::test_fun","PASSED"))

    def test_extension(self):
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            Folder = Path(Folder)
            File = Folder/"Example.py"
            File.write_text("import json,sys\nprint(json.dumps({'code':json.load(sys.stdin)['code'].upper()}))")
            Digest = Require_Addon(Folder,File)
            self.assertEqual(Execute(Folder,File,Digest,"main.py","source"),"SOURCE")
            File.write_text("raise RuntimeError()")
            with self.assertRaises(ValueError):
                Execute(Folder,File,Digest,"main.py","source")

    def test_missing_server(self):
        from unittest.mock import patch
        Service = Language(Allow_Path=False)
        self.addCleanup(Service.Close)
        self.assertIsNone(Service._Source)
        with patch("App.A_Language.Server_Command",side_effect=FileNotFoundError("unavailable")):
            with self.assertRaises(FileNotFoundError):
                Service.Request("refresh",{"main.py":"Foo = 1"},set(),"main.py",0).result(3)
        self.assertIsNone(Service._Process)

    def test_server(self):
        try:
            Server_Command()
        except FileNotFoundError:
            self.skipTest("No Python language server available")
        Service = Language()
        self.addCleanup(Service.Close)
        Files = {"helper.py":"def Total(Price: int) -> str:\n    return str(Price)\n","main.py":"Value = Total(3)"}
        def _Ask(Method, At=10, Options=None):
            return Service.Request(Method,dict(Files),set(),"main.py",At,Options).result(30)
        self.assertIn("Price",str(_Ask("hover")[0]))
        Process = Service._Process
        self.assertTrue(_Ask("definition")[0])
        self.assertIn("Price",str(_Ask("signatureHelp",14)[0]))
        self.assertEqual(len(_Ask("references",10,dict(context=dict(includeDeclaration=True)))[0]),2)
        Answer,Document,Uri = _Ask("rename",10,dict(newName="Amount"))
        Edits = [Edit for Values in Answer.get("changes",{}).values() for Edit in Values]
        Edits += [Edit for Row in Answer.get("documentChanges",[]) for Edit in Row["edits"]]
        self.assertEqual(set(Document.Apply(Files,Edits)),set(Files))
        Files["main.py"] = "Value = Tot"
        self.assertIn("Total",str(_Ask("completion",11)[0]))
        Files["main.py"] = "Value: int = 'bad'"
        _Ask("refresh")
        End = time.monotonic()+6
        while not Service._Diagnostics and time.monotonic()<End:
            time.sleep(.04)
        self.assertIs(Service._Process,Process)
        self.assertTrue(Service._Diagnostics and Service._Diagnostics[1],Service._Diagnostics)
