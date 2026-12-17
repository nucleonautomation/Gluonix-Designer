"""Static checks for optional tools, imports and persisted window settings."""

from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

from App.A_Builder import Build_Files, Mode_For, Tool_Flags
from App.A_Dependencies import Newer, Require_Package, Satisfies
from Lib.L_Imports import Import_Marks, Requirements
from Lib.L_Preview import Export_Project
from Lib.L_Version import Version
from Lib.L_Project import Create_Project, Create_Widget, Read_Project, Require_Project, Save_Project
from Lib.L_Window import Window_Options

class Studio_Tests(unittest.TestCase):
    def setUp(self):
        Root = Path(__file__).resolve().parents[1]/"Temp"
        Root.mkdir(exist_ok=True)
        Work = TemporaryDirectory(dir=Root)
        self.addCleanup(Work.cleanup)
        self._Work = Path(Work.name)

    def test_Build_Imports_Leave_Backend_Open(self):
        Command = "import App.A_Builder, UI.X_Platform as Platform; Platform.Select('WB')"
        subprocess.run([sys.executable,"-B","-c",Command],cwd=Path(__file__).resolve().parents[1],check=True)

    def test_Build_Priority(self):
        Normal = getattr(subprocess,"CREATE_NO_WINDOW",0)
        Background = getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0)
        self.assertEqual(Tool_Flags(False),Normal)
        self.assertEqual(Tool_Flags(True),Normal|Background)

    def test_Import_Ranges(self):
        Text = ("import os, absent_name as Other\nfrom not_here import (\n    First, Second)\n"
                "try:\n    import optional_x\nexcept ImportError:\n    pass\n"
                "if sys.platform=='linux':\n    import conditional_y\n"
                "Label = '🦊'; import absent_again\n")
        Marks = Import_Marks(Text,self._Work)
        self.assertEqual([Text[Start:End] for Row,Message,Start,End,Level,Name in Marks],
                         ["absent_name","not_here","optional_x","conditional_y","absent_again"])
        self.assertEqual([Mark[4] for Mark in Marks],["error","error","warning","warning","error"])
        self.assertFalse(Import_Marks("import absent_name",self._Work,Ignored=["absent_name"]))
        self.assertFalse(Import_Marks("from pathlib import Path\nimport math",self._Work))

    def test_Inert(self):
        Package = self._Work/"sample_package"
        Package.mkdir()
        (Package/"__init__.py").write_text("raise RuntimeError('must not import')")
        (Package/"helper.py").touch()
        self.assertEqual(Import_Marks("import sample_package.helper",self._Work),[])
        self.assertNotIn("sample_package",sys.modules)
        self.assertEqual(len(Import_Marks("import sample_package.absent",self._Work)),1)
        self.assertFalse(Import_Marks("import this_local",self._Work,Local={"this_local"}))
        self.assertFalse(Import_Marks("import ",self._Work))

    def test_Interpreter(self):
        Home = self._Work/"venv"
        Folder = Home/"Lib/site-packages"
        Folder.mkdir(parents=True)
        (Folder/"only_in_project.py").touch()
        self.assertFalse(Import_Marks("import only_in_project",self._Work,Home/"Scripts/python.exe"))
        self.assertTrue(Import_Marks("import only_in_project",self._Work))

    def test_Application(self):
        Document = Create_Project()
        Document["options"]["window"] = {"backend":"WB","persistent":True,"position":"45,60","version":"1.4.0","startup":"Maximized"}
        File = self._Work/"Example/Main.py"
        Save_Project(Document,File)
        self.assertEqual(Read_Project(File),Document)
        self.assertTrue(Window_Options(Document)["persistent"])
        for Key,Value in (("icon","../escape.png"),("persistent","1"),("version","oops"),("minimum","12"),("executable","../folder")):
            Document["options"]["window"] = {Key:Value}
            with self.assertRaises(ValueError):
                Require_Project(Document)

    def test_Requirements(self):
        Document = Create_Project()
        Document["code"] = "import yaml, PIL, cv2\nfrom bs4 import BeautifulSoup\nimport os\n"
        self.assertEqual(set(Requirements(Document,self._Work)),{"PyYAML","Pillow","opencv-python","beautifulsoup4"})
        for Scene in (False,True):
            if Scene:
                Document["screens"][0]["nodes"] = [Create_Widget("Scene","Model",5,5,200,150)]
            Folder = Export_Project(Document,None,self._Work,self._Work/str(Scene))
            Text = (Folder/"requirements.txt").read_text()
            self.assertEqual("PyOpenGL" in Text,Scene)
            self.assertNotIn("basedpyright",Text)
            self.assertIn("pyte",Text)
            self.assertIn("PyYAML",Text)

    def test_Separate_Runtime_Package(self):
        Document = Create_Project()
        Document["code"] = "from Gluonix import UI\n"
        Requirement = "Gluonix=="+Version
        self.assertEqual(Requirements(Document,self._Work),[])
        for Bundled in (False,True):
            Folder = Export_Project(Document,None,self._Work,self._Work/str(Bundled),Include_Runtime=Bundled)
            self.assertEqual((Folder/"requirements.txt").read_text().splitlines().count(Requirement),int(not Bundled))
            self.assertEqual((Folder/"Runtime/Gluonix.py").exists(),Bundled)
        self.assertNotIn("Runtime/Gluonix.py",Build_Files(Document,False))
        self.assertIn("Runtime/Gluonix.py",Build_Files(Document))

    def test_Profiles(self):
        Files = Build_Files(Create_Project())
        self.assertIn("main.py",Files)
        self.assertIn("Runtime/UI/X_GUI.py",Files)
        Profile = dict(mode="Bytecode",rules={"Runtime/":"Grouped","Runtime/UI/X_GUI.py":"Source"})
        self.assertEqual(Mode_For(Profile,"Runtime/UI/X_GUI.py"),"Source")
        self.assertEqual(Mode_For(Profile,"Runtime/Lib/L_Source.py"),"Grouped")
        self.assertEqual(Mode_For(Profile,"main.py"),"Bytecode")

    def test_Tools(self):
        self.assertTrue(Satisfies("pyte>=0.8.2,<0.9","0.8.2"))
        self.assertFalse(Satisfies("pyte>=0.8.2,<0.9","0.9.1"))
        self.assertFalse(Satisfies("Cython>=3.1","3.0.4"))
        self.assertTrue(Newer("10.1.0","10.10.0"))
        self.assertFalse(Newer("10.1.0","7.7"))
        self.assertFalse(Newer("10.1.0","Offline"))
        for Input in ("-e","../file","A B","name;cmd","https://example.org/test"):
            with self.assertRaises(ValueError):
                Require_Package(Input)
