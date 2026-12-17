"""Python folder round trips and static loading, including unfinished editor text."""

import keyword
import sys
import tempfile
import unittest
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
from Lib.L_Project import Create_Project, Create_Screen, History, Read_Project, Save_Project
from UI.X_Code_Syntax import Python_Spans

class Python_Folders(unittest.TestCase):
    def setUp(self):
        Temporary = Source_Root / "Temp"
        Temporary.mkdir(exist_ok=True)
        Directory = tempfile.TemporaryDirectory(dir=Temporary)
        self.addCleanup(Directory.cleanup)
        self._Folder = Path(Directory.name)
        self._File = self._Folder / "Sample/Main.py"
        self._Document = Create_Project(True)
        self._Document["screens"].append(Create_Screen("Details"))
        self._Document["screens"][1]["code"] = "# Editing 🌊\ndef Incomplete(\n"
        self._Document["scripts"] = [dict(name="Format.py", code="raise AssertionError('Never run on open')\n")]
        Save_Project(self._Document, self._File)

    def test_Portable_Launcher(self):
        from Lib.L_Source import _Launch, _Local_Launch, _Designer_Launch, _Bundled_Launch
        Source = self._File.read_text(encoding="utf-8")
        self.assertIn("from Gluonix import Main", Source)
        for Launcher in (_Local_Launch, _Designer_Launch, _Bundled_Launch):
            self._File.write_text(Source.replace(_Launch, Launcher), encoding="utf-8")
            self.assertEqual(Read_Project(self._File), self._Document)
        self._File.write_text(Source.replace("Main(__file__)", "Main('another.py')"), encoding="utf-8")
        with self.assertRaises(ValueError):
            Read_Project(self._File)

    def test_Screen(self):
        self.assertEqual(Read_Project(self._File.parent), self._Document)
        self.assertFalse(list(self._File.parent.rglob("*.json")))
        Screen = self._File.parent / "Screens/Main.py"
        Text = Screen.read_text(encoding="utf-8")
        self.assertIn("self.Summary.Count = UI.Label(", Text)
        Screen.write_text(Text + "# On disk\n", encoding="utf-8")
        self.assertEqual(Read_Project(self._File)["screens"][0]["code"], self._Document["screens"][0]["code"] + "# On disk\n")
        with self.assertRaises(FileExistsError):
            Save_Project(self._Document, self._File)

    def test_Inert(self):
        Sentinel = self._Folder / "called"
        File = self._File.parent / "Screens/Details.py"
        Change = File.read_text(encoding="utf-8").replace("Properties = ", f"Properties = open({str(Sentinel)!r}, 'w') or ")
        File.write_text(Change, encoding="utf-8")
        with self.assertRaises(ValueError):
            Read_Project(self._File)
        self.assertFalse(Sentinel.exists())

    def test_Rename(self):
        Page = self._Document["screens"][1]
        Page["code"] = "def Target(Root):\n    return Root.Details\n"
        History(self._Document).Rename(Page, "Settings")
        self.assertIn("Root.Settings", Page["code"])
        self._Document["scripts"][0]["name"] = "format.py"
        Save_Project(self._Document, self._File, True)
        self.assertEqual(Read_Project(self._File), self._Document)
        self.assertFalse((self._File.parent / "Screens/Details.py").exists())
        with self.assertRaises(ValueError):
            History(self._Document).Rename(Page, "main")

    def test_Unmanaged(self):
        Local = self._File.parent / "Scripts/Local.py"
        Local.write_text("# private\n")
        self._Document["scripts"].append(dict(name="Local.py", code=""))
        with self.assertRaises(FileExistsError):
            Save_Project(self._Document, self._File, True)
        self.assertEqual(Local.read_text(), "# private\n")
        self.assertEqual(len(Read_Project(self._File)["scripts"]), 1)

    def test_Assets(self):
        Image = self._Folder / "Assets" / "Icon.png"
        Image.parent.mkdir()
        Image.write_bytes(b"image")
        from Lib.L_Project import Create_Widget
        self._Document["screens"][0]["nodes"].append(Create_Widget("Image", "Icon", 1, 1, Path="Assets/Icon.png"))
        Target = self._Folder / "Copy/Main.py"
        Save_Project(self._Document, Target, Resources=self._Folder)
        self.assertEqual((Target.parent / "Assets/Icon.png").read_bytes(), b"image")

class Highlighting(unittest.TestCase):
    def test_Tokens(self):
        Text = '@dataclass\nclass Demo:\n    def Check(self):\n        return len("# 🌱") + 42  # count\n'
        Lines = Text.splitlines()
        Roles = {Lines[Row - 1][Start:End]: Role for Role, (Row, Start), (Last, End) in Python_Spans(Text, keyword.kwlist)}
        for Name, Role in (("dataclass", 13), ("Demo", 9), ("Check", 10), ("self", 14), ("len", 11),
                           ("return", 5), ('"# 🌱"', 3), ("42", 2), ("# count", 1)):
            self.assertEqual(Roles[Name], Role)

    def test_Unfinished(self):
        for Text in ('def Work(', 'class View:\n    """two\nlines', 'def Work():\n    pass\n  print()\ndef Other():\n    pass'):
            Spans = list(Python_Spans(Text, keyword.kwlist))
            self.assertEqual(Spans[0][0], 5)
            self.assertTrue(all(Start < End for Role, Start, End in Spans))
            if "Other" in Text:
                self.assertIn((10, (4, 4), (4, 9)), Spans)

if __name__ == "__main__":
    unittest.main()
