"""Regression fixtures for 7.x design databases and Python runtimes."""

import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from PIL import Image

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
from Lib.L_Legacy import Convert_Legacy, Inspect_Legacy
from Lib.L_Preview import Export_Project
from Lib.L_Project import Read_Project
from Lib.L_Runtime import Layout_Bounds

def Fixture(Folder, Runtime=True):
    Data = Folder / ("Nucleon/Data" if Runtime else "Data")
    (Data / "File").mkdir(parents=True)
    Entry = Folder / ("Example.py" if Runtime else "Example.ng")
    Entry.write_text("""if __name__ == '__main__':
    from Nucleon.Runner import *
    Root.Left.Start.Bind(On_Click=lambda E: Root.Right.Start.Set('Updated'))
    Root.Left.Icon.Set('./Icon.png')
    Root.Start()
""" if Runtime else "Example", encoding="utf-8")
    Image.new("RGB", (8, 8), "red").save(Data / "File/pic", "PNG")
    Image.new("RGB", (8, 8), "blue").save(Folder / "Icon.png")
    with closing(sqlite3.connect(Data / "NGD.dll")) as Database:
        Database.executescript("""
            CREATE TABLE Display(ID,Title,Width,Height,Alignment);
            INSERT INTO Display VALUES('Root','Example',1280,720,'Pixel');
            CREATE TABLE Frame(ID,Name,Root,Type,Left,Top,Width,Height,Alignment);
            INSERT INTO Frame VALUES('a','Left','Root','Canvas',80,48,400,240,'Pixel');
            INSERT INTO Frame VALUES('b','Right','Root','Frame',50,10,40,50,'Percentage');
            CREATE TABLE Widget(ID,Name,Root,Type,Left,Top,Width,Height,Alignment,Value);
            INSERT INTO Widget VALUES('c','Start','a','Roubel',10,25,50,25,'Percentage','Press');
            INSERT INTO Widget VALUES('d','Start','b','Label_Lite',16,32,160,32,'Pixel','Waiting');
            INSERT INTO Widget VALUES('pic','Icon','a','Image',24,12,24,24,'Pixel','');
            INSERT INTO Widget VALUES('e','Field','a','Entry',32,158,140,32,'Pixel','Entry_Lite1');
            CREATE TABLE Item(ID,Name,Root,Type,Left,Top,Width,Height,Alignment,Fill,Outline);
            INSERT INTO Item VALUES('f','Backing','a','Canvas_RectangleR',102,174,154,40,'Pixel','#FFFFFF','#000000');
        """)
    return Entry

class Legacy_Projects(unittest.TestCase):
    def setUp(self):
        Temporary = Source_Root / "Temp"
        Temporary.mkdir(exist_ok=True)
        Directory = tempfile.TemporaryDirectory(dir=Temporary)
        self.addCleanup(Directory.cleanup)
        self._Folder = Path(Directory.name)
        self._Output = self._Folder / "Projects"
        self._File = Fixture(self._Folder / "Old")
        self._Database = self._File.parent / "Nucleon/Data/NGD.dll"

    def test_Design(self):
        Marker = Fixture(self._Folder / "Design", False)
        Source = Marker.parent / "Data/NGD.dll"
        Before = Source.read_bytes()
        First = Convert_Legacy(Marker, self._Output)
        Second = Convert_Legacy(Source, self._Output)
        self.assertNotEqual(First, Second)
        self.assertEqual(Source.read_bytes(), Before)
        Page = Read_Project(First)["screens"][0]
        self.assertEqual(Page["props"]["Width"], 1280)
        self.assertEqual(len(Page["nodes"]), 7)
        self.assertEqual(Inspect_Legacy(Marker.parent).Size, (1280, 720))

    def test_Runtime(self):
        File = Convert_Legacy(self._File, self._Output, (640, 540))
        Project = Read_Project(File)
        Page = Project["screens"][0]
        Boxes = Layout_Bounds(Page)
        Buttons = [Node for Node in Page["nodes"] if Node["name"] == "Start"]
        self.assertEqual([Boxes[Node["id"]] for Node in Buttons], [(60, 81, 100, 45), (328, 78, 80, 24)])
        self.assertNotEqual(Buttons[0]["parent_id"], Buttons[1]["parent_id"])
        self.assertIn("Root.Main.Left.Start.Bind", Project["code"])
        self.assertIn("Root.Main.Right.Start.Set", Project["code"])
        self.assertNotIn("Nucleon.Runner", Project["code"])
        Export = Export_Project(Project, File, self._Output)
        Copy = Read_Project(Export / "Main.py")
        self.assertEqual(Copy["code"], Project["code"])
        self.assertEqual((Export / Copy["code_assets"][0]).read_bytes(), (self._File.parent / "Icon.png").read_bytes())
        Icon = next(Node for Node in Copy["screens"][0]["nodes"] if Node["kind"] == "Image")
        self.assertTrue((Export / Icon["props"]["Path"]).is_file())

    def test_No_Execution(self):
        Sentinel = self._Folder / "ran"
        self._File.write_text(f"open({str(Sentinel)!r}, 'w').close()", encoding="utf-8")
        Read_Project(Convert_Legacy(self._File.parent, self._Output))
        self.assertFalse(Sentinel.exists())
        self._File.write_text("from Program import Main\nRoot.Start()", encoding="utf-8")
        Project = Read_Project(Convert_Legacy(self._File, self._Output))
        self.assertIn("# from Program import Main", Project["scripts"][0]["code"])
        self.assertNotIn("Program", Project["code"])

    def test_Reference(self):
        with closing(sqlite3.connect(self._Database)) as Database:
            Database.executescript("UPDATE Display SET Width=50, Height=75, Alignment='Percentage';")
        Design = Inspect_Legacy(self._Database, (1600, 1000))
        Project = Read_Project(Convert_Legacy(Design, self._Output))
        self.assertEqual(Project["migration"]["target_size"], [800, 750])

    def test_Flowchart(self):
        with closing(sqlite3.connect(self._Database)) as Database:
            Database.executescript("INSERT INTO Frame VALUES('chart','Board','Root','Canvas',40,60,320,240,'Pixel');")
        self._File.write_text("""from Nucleon.Runner import *
Chart = Root.Board.Flowchart()
Chart.Add_Node(X=90, Y=64, Title='Example')
Chart.Context_Menu_Add('Read', lambda Event: None)
Root.Start()
""", encoding="utf-8")
        Project = Read_Project(Convert_Legacy(self._File, self._Output, (640, 360)))
        Board = next(Item for Item in Project["screens"][0]["nodes"] if Item["name"] == "Board")
        self.assertEqual(Board["kind"], "Flowchart")
        self.assertIn("Chart.Add_Node(X=45, Y=32", Project["code"])
        self.assertIn("custom flowchart menu", Project["scripts"][-1]["code"])

    def test_Program_Loader_Is_Inert(self):
        Folder = self._File.parent / "Program"
        Folder.mkdir()
        Sentinel = self._Folder / "ran"
        self._File.write_text("from Nucleon.Runner import *\nfrom Program import Variable\nVariable.Root = Root\n"
                              "Variable.Global = globals()\nfrom Program import Main\nRoot.Start()", encoding="utf-8")
        (Folder / "Variable.py").write_text("Root = False\nGlobal = False", encoding="utf-8")
        (Folder / "Main.py").write_text("from . import Actions", encoding="utf-8")
        (Folder / "Actions.py").write_text(f"from . import Variable\nRoot = Variable.Root\n"
                                            f"open({str(Sentinel)!r}, 'w').close()\nRoot.Left.Start.Set('Hi')", encoding="utf-8")
        Project = Read_Project(Convert_Legacy(self._File, self._Output))
        self.assertIn("Root.Main.Left.Start.Set", Project["code"])
        self.assertFalse(Sentinel.exists())
        (Folder / "Variable.py").write_text("Root = False\nGlobal = {}\n", encoding="utf-8")
        Project = Read_Project(Convert_Legacy(self._File, self._Output))
        self.assertEqual(Project["scripts"][0]["name"], "Legacy_Source.py")
        self.assertFalse(Sentinel.exists())

    def test_Media_And_Shared_Surface(self):
        with closing(sqlite3.connect(self._Database)) as Database:
            Database.executescript("INSERT INTO Frame VALUES('video','Film','Root','Canvas',40,60,320,240,'Pixel');")
        Video = self._File.parent / "Clip.mp4"
        Video.write_bytes(b"\x00\x00\x00\x14ftypisom")
        self._File.write_text("Clip = Root.Film.Player()\nClip.Set('Clip.mp4')", encoding="utf-8")
        File = Convert_Legacy(self._File, self._Output)
        Project = Read_Project(File)
        self.assertEqual(Project["scripts"][0]["name"], "Legacy_Player.py")
        Export = Export_Project(Project, File, self._Output)
        self.assertEqual((Export / Project["code_assets"][0]).read_bytes(), Video.read_bytes())
        self._File.write_text("Clip = Root.Film.Player()\nClip.Set('../Clip.mp4')", encoding="utf-8")
        self.assertNotIn("code_assets", Read_Project(Convert_Legacy(self._File, self._Output)))
        self._File.write_text("Drawing = Root.Left.Viewport()", encoding="utf-8")
        Project = Read_Project(Convert_Legacy(self._File, self._Output))
        self.assertEqual(Project["scripts"][0]["name"], "Legacy_Source.py")
        self.assertEqual(Project["screens"][0]["nodes"][0]["kind"], "Frame")

    def test_Missing_Image(self):
        with closing(sqlite3.connect(self._Database)) as Database:
            Database.executescript("UPDATE Widget SET ID='../../../Icon.png' WHERE ID='pic';")
        Project = Read_Project(Convert_Legacy(self._File, self._Output))
        Item = next(Node for Node in Project["screens"][0]["nodes"] if Node["name"] == "Icon")
        self.assertNotIn("Path", Item["props"])
        self.assertIn("Choose a local image", Project["scripts"][-1]["code"])

    def test_Geometry_Code(self):
        self._File.write_text("""from Nucleon.Runner import *
Root.Left.Position(32, -24)
Root.Left.Size(300, 120)
Root.Start()
""", encoding="utf-8")
        Project = Read_Project(Convert_Legacy(self._File, self._Output, (640, 540)))
        self.assertIn("Root.Main.Left.Position(16, -18)", Project["code"])
        self.assertIn("Root.Main.Left.Size(150, 90)", Project["code"])

    def test_Invalid(self):
        with self.assertRaises(ValueError):
            Convert_Legacy(self._File, self._Output, (0, 100))
        with closing(sqlite3.connect(self._Database)) as Database:
            Database.executescript("UPDATE Frame SET Root='a' WHERE ID='a';")
        with self.assertRaisesRegex(ValueError, "cycle"):
            Convert_Legacy(self._File, self._Output)
        self._Database.write_bytes(b"not SQLite")
        with self.assertRaises(ValueError):
            Inspect_Legacy(self._File)
        self.assertFalse(self._Output.exists())

if __name__ == "__main__":
    Fixture(Path(sys.argv[1]))
