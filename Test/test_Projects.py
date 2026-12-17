"""Run with python -B -m unittest discover -s Test."""

import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

Project_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Project_Root))
from Lib.L_Preview import Export_Project
from Lib.L_Project import (
    Create_Project,
    Create_Screen,
    Create_Widget,
    Widget_Paths,
    History,
    Read_Project,
    Require_Project,
    Save_Project,
)
from Lib.L_Version import Version

class Changes(unittest.TestCase):
    def setUp(self):
        self._History = History(Create_Project(True))
        self._Document = self._History._Document
        self._Page = self._Document["screens"][0]
        self._Add = self._Page["nodes"][-2]

    def test_explicit_size_and_title_syntax(self):
        self.assertEqual(self._Add["props"]["Width"], 298)
        self.assertEqual(self._Add["props"]["Height"], 48)
        self._Document["code"] += '\ndef Open(App, Event):\n    App.Show("Main")\n    App.Add.Get()\n'
        self._History.Rename(self._Page, "Home")
        self._History.Rename(self._Add, "Submit")
        self.assertIn("App.Show('Home')", self._Document["code"])
        self.assertIn("App.Submit.Get()", self._Document["code"])

    def test_widget_rename(self):
        self._Document["code"] += """
# app.Add is an example
def click(app, event):
    text = "app.Add"
    print("café", app.Add.Get(), app.widgets["Add"], app.widgets.get("Add"))
    print(f"{app.Add.Get()}")
    return app.Address, other.app.Add
"""
        Before = deepcopy(self._Document)
        self._History.Rename(self._Add, "Send")
        self._History.Commit(Before)
        self.assertEqual(self._Add["events"]["On_Click"], "Add_Glass")
        Code = self._Document["code"]
        for Text in (
            "# app.Add",
            '"app.Add"',
            "app.Send.Get()",
            "app.widgets['Send']",
            "app.widgets.get('Send')",
            "app.Address",
            "other.app.Add",
        ):
            self.assertIn(Text, Code)
        self.assertEqual(Code.count("app.Send.Get()"), 2)
        self._History.Step()
        self.assertEqual(self._History._Document, Before)
        self._History.Step(True)
        self.assertEqual(self._History._Document["code"], Code)

    def test_page_and_frame(self):
        self._Document["screens"].append(Create_Screen("Login"))
        self._Document["code"] += (
            "\ndef go(app,event):\n    if app.active == 'Login':\n        app.show('Login')\n        app.pages['Login'].Show()\n"
        )
        self._History.Rename(self._Document["screens"][1], "Welcome")
        self.assertEqual(self._Document["code"].count("'Welcome'"), 3)
        self._History.Rename(self._Page["nodes"][3], "Details")
        self.assertEqual(self._Page["nodes"][4]["parent"], "Details")

    def test_bad_names_and_invalid_code(self):
        for Name in ("State", "Show", "state", "foo bar", "async", "Title", "show", "1"):
            with self.assertRaises(ValueError):
                self._History.Rename(self._Add, Name)
        self._Document["code"] = "def unfinished("
        with self.assertRaises(ValueError):
            self._History.Rename(self._Add, "Run")
        self.assertEqual(self._Add["name"], "Add")

    def test_two_deep_branches(self):
        Page = self._Page
        Page["nodes"] = [
            Create_Widget("Frame", "Camera_1", 5, 5),
            Create_Widget("Frame", "Panel", 7, 9, Parent="Camera_1"),
            Create_Widget("Button", "Start", 2, 3, Parent="Panel"),
        ]
        Original = Page["nodes"]
        Original[2]["events"]["On_Click"] = "Start_Click"
        Require_Project(self._Document)
        First = Original[0]["id"]
        Before = deepcopy(self._Document)
        Top = self._History.Paste(Page, self._History.Branch(Page, [First]))
        self._History.Commit(Before)
        self.assertEqual([Item["name"] for Item in Original[3:]], ["Camera_2", "Panel", "Start"])
        self.assertEqual(Top, [Original[3]["id"]])
        self.assertEqual(Original[5]["events"], Original[2]["events"])
        self.assertEqual(len({Item["id"] for Item in Original}), 6)
        self.assertEqual(Original[5]["parent_id"], Original[4]["id"])
        self.assertEqual(len(self._History.Branch(Page, Top)), 3)
        self._Document["code"] = "Root.Main.Camera_1.Panel.Start.Get()\nRoot.Main.Camera_2.Panel.Start.Get()\n"
        self._History.Rename(Original[4], "Controls")
        self._History.Rename(Original[5], "Run")
        self.assertEqual(Widget_Paths(self._Document)[Original[5]["id"]], "Main.Camera_2.Controls.Run")
        self.assertEqual(Original[2]["parent"], "Panel")
        self.assertEqual(self._Document["code"], "Root.Main.Camera_1.Panel.Start.Get()\nRoot.Main.Camera_2.Controls.Run.Get()\n")
        self.assertEqual(Original[0]["id"], First)
        with self.assertRaises(ValueError):
            self._History.Rename(Original[3], "Camera_1")
        self._History.Step()
        self.assertEqual(self._History._Document, Before)
        self._History.Step(True)
        self.assertEqual(self._History._Document["screens"][0]["nodes"][3]["id"], Top[0])

    def test_legacy_identity_and_sibling_validation(self):
        for Item in [self._Page, *self._Page["nodes"]]:
            Item.pop("id")
            Item.pop("parent_id", None)
        Second = deepcopy(self._Document)
        Require_Project(self._Document)
        self.assertEqual(Require_Project(Second), self._Document)
        Extra = Create_Screen("Details")
        Extra["nodes"].append(Create_Widget("Button", "Add", 0, 0))
        self._Document["screens"].append(Extra)
        Require_Project(self._Document)
        Extra["nodes"].append(Create_Widget("Button", "Add", 0, 0))
        with self.assertRaises(ValueError):
            Require_Project(self._Document)

    def test_script_names(self):
        for Name in ("main.py", "MAIN.py", "../bad.py", "D:/a.py", "NUL.py", "a.py.py", "", "sp ace.py"):
            self._Document["scripts"] = [dict(name=Name, code="")]
            with self.assertRaises(ValueError):
                Require_Project(self._Document)
        self._Document["scripts"] = [dict(name="Tools.py", code=""), dict(name="tools.py", code="")]
        with self.assertRaises(ValueError):
            Require_Project(self._Document)

    def test_rename_in_scripts(self):
        Helpers = dict(name="Helpers.py", code="def Hide(App):\n    App.Add.Hide()\n")
        Events = dict(name="Events.py", code="def unfinished(")
        self._Document["scripts"] = [Helpers, Events]
        Before = deepcopy(self._Document)
        with self.assertRaisesRegex(ValueError, "Events.py"):
            self._History.Rename(self._Add, "Submit")
        self.assertEqual(Before, self._Document)
        Events["code"] = "def Show(App):\n    App.Add.Show()\n"
        self._History.Rename(self._Add, "Submit")
        self.assertIn("App.Submit.Hide()", Helpers["code"])
        self.assertIn("App.Submit.Show()", Events["code"])

    def test_distinct_assets_for_repeated_image_names(self):
        (Project_Root / "Temp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Project_Root / "Temp") as Drawing:
            Folder = Path(Drawing)
            self._Page["nodes"] = []
            for Frame in ("Left_View", "Right_View"):
                Source = Folder / (Frame + ".png")
                Source.write_bytes(Frame.encode())
                self._Page["nodes"].extend([
                    Create_Widget("Frame", Frame, 0, 0),
                    Create_Widget("Image", "Image", 0, 0, Parent=Frame, Path=Source.name),
                ])
            Require_Project(self._Document)
            Export = Export_Project(self._Document, None, Folder)
            Images = Read_Project(Export / "Main.py")["screens"][0]["nodes"][1::2]
            for Node in Images:
                self.assertEqual((Export / Node["props"]["Path"]).read_bytes(), Node["parent"].encode())

    def test_Runtime_Options(self):
        from Lib.L_Preview import Temporary_Root
        Temporary_Root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Temporary:
            Folder = Path(Temporary)
            Asset = Path("Assets/Nested/Logo.png")
            (Folder / Asset).parent.mkdir(parents=True)
            (Folder / Asset).write_bytes(b"linked")
            self._Page["nodes"].append(Create_Widget("Image", "Photo", 0, 0, Path=Asset.as_posix()))
            Target = Export_Project(self._Document, None, Folder, Include_Runtime=False)
            self.assertFalse((Target / "Runtime").exists())
            self.assertEqual((Target / "requirements.txt").read_text().strip(), "Gluonix==" + Version)
            self.assertEqual((Target / Asset).read_bytes(), b"linked")
            Document = Read_Project(Target)
            self.assertEqual(Document["screens"][0]["nodes"][-1]["props"]["Path"], Asset.as_posix())
            Main = Target / "Main.py"
            Launcher = Main.read_bytes()
            Save_Project(Document, Main, True)
            self.assertEqual(Launcher, Main.read_bytes())
            self.assertFalse((Target / "Runtime").exists())

    def test_Preview_Assets(self):
        from Lib.L_Preview import Temporary_Root, Write_Snapshot, _Clear_Preview_Assets
        Temporary_Root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Temporary:
            Folder = Path(Temporary).resolve()
            Work = Folder / "Preview"
            Asset = Path("Assets/Nested/Logo.png")
            (Folder / Asset).parent.mkdir(parents=True)
            (Folder / Asset).write_bytes(b"linked")
            self._Page["nodes"].append(Create_Widget("Image", "Photo", 0, 0, Path=Asset.as_posix()))
            Copies = Write_Snapshot(self._Document, Work, Folder, False)
            self.assertEqual((Work / Asset).read_bytes(), b"linked")
            (Work / Asset).write_bytes(b"modified")
            _Clear_Preview_Assets(Work, Copies)
            self.assertEqual((Work / Asset).read_bytes(), b"modified")
            (Work / Asset).write_bytes(b"linked")
            _Clear_Preview_Assets(Work, Copies)
            self.assertFalse((Work / "Assets").exists())
            self.assertEqual((Folder / Asset).read_bytes(), b"linked")

    def test_reopen_export(self):
        (Project_Root / "Temp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Project_Root / "Temp") as Drawing:
            Folder = Path(Drawing)
            Normal = Folder / "project.gluonix"
            Save_Project(self._Document, Normal)
            (Folder / "main.py").write_text("raise AssertionError")
            self.assertEqual(self._Document, Read_Project(Normal))
            Target = Export_Project(self._Document, Normal, Folder)
            self.assertEqual(Read_Project(Target / "Main.py")["designer"], Version)
            Main = Target / "Main.py"
            Main.write_text(Main.read_text().partition("# --- Custom Python ---\n")[0] + "# --- Custom Python ---\nprint(123)")
            self.assertEqual(Read_Project(Target / "Main.py")["code"], "print(123)")
            self.assertEqual(Read_Project(Normal), self._Document)
            self.assertIn(Version, (Target / "Runtime/Lib/L_Version.py").read_text())
            self.assertTrue((Target / "Runtime/UI/__init__.py").is_file())
            self.assertEqual([Item.name for Item in Target.glob("*.py")], ["Main.py"])
            for Name in ("Lib", "UI"):
                self.assertFalse((Target / Name).exists())
            Launcher = Main.read_text().partition("if __name__")[2]
            Edited = Read_Project(Main)
            Edited["title"] = "Edited export"
            Save_Project(Edited, Main, True)
            Updated = Main.read_text()
            self.assertEqual(Updated.partition("if __name__")[2], Launcher)
            self.assertEqual(Read_Project(Main), Edited)
            Main.write_text(Updated.replace("Main(__file__)", "Main('other.py')"))
            with self.assertRaisesRegex(ValueError, "launcher"):
                Read_Project(Main)

if __name__ == "__main__":
    unittest.main()
