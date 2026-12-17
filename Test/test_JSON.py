"""Check line-oriented project JSON and the private web session store."""

import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
from Lib.L_Preview import Export_Project
from Lib.L_Project import Create_Project, Project_Filename, Read_Project, Save_Project
from UI.X_Sessions import Registry

class JSON_Files(unittest.TestCase):
    def setUp(self):
        Temporary = Source_Root / "Temp"
        Temporary.mkdir(exist_ok=True)
        Directory = tempfile.TemporaryDirectory(dir=Temporary)
        self.addCleanup(Directory.cleanup)
        self._Folder = Path(Directory.name)
        self._Project = self._Folder / Project_Filename("Example", JSON=True)
        self._Document = Create_Project(True)
        self._Document["scripts"] = [dict(name="Tools.py", code="# Notes 🌿\n\nValue = 3\n")]

    def test_Review(self):
        Save_Project(self._Document, self._Project)
        Original = self._Project.read_bytes()
        self.assertTrue(Original.endswith(b"\n"))
        self.assertNotIn(b"\r", Original)
        self.assertEqual(Read_Project(self._Project), self._Document)
        self.assertEqual(json.loads(Original)["scripts"][0]["code"], ["# Notes 🌿", "", "Value = 3", ""])
        with self.assertRaises(FileExistsError):
            Save_Project(self._Document, self._Project)
        Save_Project(Read_Project(self._Project), self._Project, Replace=True)
        self.assertEqual(self._Project.read_bytes(), Original)
        self._Document["scripts"][0]["code"] = "# Notes 🌿\n\nValue = 4\n"
        Save_Project(self._Document, self._Project, Replace=True)
        self.assertEqual(self._Project.read_bytes(), Original.replace(b"Value = 3", b"Value = 4"))
        Standard = self._Folder / "Example.gluonix"
        Save_Project(Read_Project(self._Project), Standard)
        self.assertIsInstance(json.loads(Standard.read_bytes())["code"], str)
        self.assertEqual(Read_Project(Standard), self._Document)

    def test_Export(self):
        Save_Project(self._Document, self._Project)
        Export = Export_Project(Read_Project(self._Project), self._Project, self._Folder)
        self.assertEqual((Export / "Scripts/Tools.py").read_text(encoding="utf-8"), self._Document["scripts"][0]["code"])
        self.assertIn("WebappSessions/", (Export / ".gitignore").read_text())
        self.assertIn("*.gluonix text", (Export / ".gitattributes").read_text())
        self.assertEqual(Read_Project(Export / "Main.py")["code"], self._Document["code"])

    def test_Invalid_Line(self):
        self._Document["code"] = ["# comment", 10]
        self._Project.write_text(json.dumps(self._Document), encoding="utf-8")
        with self.assertRaises(ValueError):
            Read_Project(self._Project)

    def _Session(self, Store, Value):
        Record = Store.new(hashlib.sha256(Value.encode()).hexdigest())
        Record["Data"]["Label"] = Value
        Store.save(Record)
        return Record

    def test_Sessions(self):
        Store = Registry()
        with patch.dict(sys.modules, {"sqlite3": None}):
            Store.open(None, False)
            self._Session(Store, "Memory")
            self.assertFalse(list(self._Folder.iterdir()))
            Store.open(self._Folder, False)
            First = self._Session(Store, "First")
            Second = self._Session(Store, "Second")
            self.assertEqual(len(list(Store.path.glob("*.json"))), 2)
            Previous = Store.path / (First["Id"] + ".json")
            Before = Previous.read_bytes()
            with patch("UI.X_Sessions.os.replace", side_effect=OSError("busy")):
                with self.assertRaises(OSError):
                    Store.save(First)
            self.assertEqual(Previous.read_bytes(), Before)
            self.assertEqual(len(list(Store.path.iterdir())), 2)
            Store.open(self._Folder, False)
            self.assertEqual(Store.resolve("First"), First)
            Store.revoke(Store.resolve("First"))
            self.assertFalse(Previous.exists())
            Store.open(self._Folder, False)
            self.assertIsNone(Store.resolve("First"))
            self.assertEqual(Store.resolve("Second"), Second)
            Other = Store.path / "notes.json"
            Other.write_text("{}", encoding="utf-8")
            Store.open(self._Folder, True)
            self.assertEqual(Store.records, {})
            self.assertTrue(Other.is_file())
            self.assertFalse(list(self._Folder.glob("*.sqlite3*")))

    def test_Session_Migration(self):
        Store = Registry()
        Record = self._Session(Store, "Saved")
        Database = self._Folder / "WebappSessions.sqlite3"
        with closing(sqlite3.connect(Database)) as Connection, Connection:
            Connection.execute("CREATE TABLE sessions(id TEXT PRIMARY KEY, record TEXT)")
            Connection.execute("INSERT INTO sessions VALUES (?, ?)", (Record["Id"], json.dumps(Record)))
        Original = Database.read_bytes()
        Store.open(self._Folder, False)
        self.assertEqual(Store.resolve("Saved"), Record)
        self.assertEqual(Database.read_bytes(), Original)
        Store.revoke(Store.resolve("Saved"))
        Store.path.rmdir()
        with patch.dict(sys.modules, {"sqlite3": None}):
            Store.open(self._Folder, False)
        self.assertIsNone(Store.resolve("Saved"))

    def test_Expired_And_Invalid(self):
        Store = Registry()
        Store.open(self._Folder, False)
        Record = self._Session(Store, "Expired")
        Record["Created"] = 0
        Store.save(Record)
        Store.open(self._Folder, False)
        self.assertFalse(list(Store.path.iterdir()))
        Bad = Store.path / ("a" * 32 + ".json")
        Bad.write_text('{"Id":"../outside"}', encoding="utf-8")
        with self.assertRaises(ValueError):
            Store.open(self._Folder, False)
        self.assertTrue(Bad.is_file())

