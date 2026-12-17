"""Inert deletion plans and source folder round trips."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from Lib.L_Deletion import Deletion, Handler_Stub
from Lib.L_Patterns import Build, Catalog, Variants
from Lib.L_Project import Create_Project, Create_Screen, Create_Widget, History, Read_Project, Save_Project
from Lib.L_Template_Library import Place

class Deletion_Tests(unittest.TestCase):
    def setUp(self):
        self._Document = Create_Project()
        self._Page = self._Document["screens"][0]
        self._Button = Create_Widget("Button","Send",10,10)
        self._Button["events"]["On_Click"] = "Send_Click"
        self._Page["nodes"] = [self._Button]
        self._Page["code"] = "\n\n"+Handler_Stub("Send_Click")
        self._Model = History(self._Document)

    def test_Stub_And_Undo(self):
        Before = deepcopy(self._Document)
        Plan = Deletion(self._Document,[self._Button])
        self.assertFalse(Plan._Review or Plan._Warnings)
        Plan.Apply(self._Document,self._Page,True)
        self._Model.Commit(Before)
        self.assertEqual(self._Page["code"],"")
        self.assertTrue(self._Model.Step())
        self.assertEqual(self._Model._Document,Before)
        self.assertTrue(self._Model.Step(True))
        self.assertEqual(self._Model._Document["screens"][0]["nodes"],[])

    def test_Protected(self):
        for Text in ("Send_Click(Root, None, None)","Alias = Send_Click","globals()['Send_Click']",
                     "def Send_Click(): pass","def Incomplete(Send_Click","from Helpers import Send_Click"):
            self._Document["code"] = Text
            self.assertFalse(Deletion(self._Document,[self._Button])._Changes,Text)
        self._Document["code"] = ""
        self._Document["options"]["shortcuts"] = {"Ctrl+S":"Send_Click"}
        self.assertFalse(Deletion(self._Document,[self._Button])._Changes)
        self._Document["options"]["shortcuts"] = {}
        for Group in ("screens","components"):
            Other = Create_Screen("Second")
            Other["nodes"] = [Create_Widget("Button","Share",5,5)]
            Other["nodes"][0]["parent_id"] = ""
            Other["nodes"][0]["events"]["On_Click"] = "Send_Click"
            self._Document.setdefault(Group,[]).append(Other)
            self.assertFalse(Deletion(self._Document,[self._Button])._Changes)
            self._Document[Group].pop()
        self._Page["code"] = "def Send_Click(\n"
        self.assertFalse(Deletion(self._Document,[self._Button])._Changes)
        self._Page["code"] = Handler_Stub("On_Ready")
        self._Button["events"]["On_Click"] = "On_Ready"
        self.assertFalse(Deletion(self._Document,[self._Button])._Changes)

    def test_References(self):
        for Text in ("Root.Main.Send.Get()","app.Send.Get()","App.Widgets['Send'].Get()"):
            self._Document["code"] = Text
            self.assertTrue(Deletion(self._Document,[self._Button])._Warnings)
        self._Document["code"] = "Root.Main.Sender.Get()"
        self.assertFalse(Deletion(self._Document,[self._Button])._Warnings)

    def test_Mixed_File(self):
        Prefix = "# Keep this comment 🧊\nTitle = 'line\u2028separator'\nraise AssertionError('never execute')\n"
        Suffix = "def Helper():\n    return 42\n"
        Text = Prefix+"\n\n@Wrapper\ndef Send_Click(Root, Widget, Event):\n    Root.Main.Send.Set('sent')\n"+Suffix
        self._Page["code"] = ""
        self._Document["scripts"] = [dict(name="Actions.py",code=Text)]
        Plan = Deletion(self._Document,[self._Button])
        self.assertTrue(Plan._Review)
        self.assertFalse(Plan._Warnings)
        self.assertEqual(Plan._Changes,{"Actions.py":Prefix+Suffix})
        Plan.Apply(self._Document,self._Page,False)
        self.assertEqual(self._Document["scripts"][0]["code"],Text)

    def test_Module_And_Comment(self):
        self._Page["code"] = ""
        self._Document["scripts"] = [dict(name="Actions.py",code=Handler_Stub("Send_Click"))]
        self._Document["code"] = "import Actions"
        self.assertEqual(Deletion(self._Document,[self._Button])._Changes,{"Actions.py":""})
        self._Document["code"] = ""
        self.assertEqual(Deletion(self._Document,[self._Button])._Changes,{"Actions.py":None})
        self._Document["scripts"][0]["code"] += "# Work in progress\n"
        self.assertEqual(Deletion(self._Document,[self._Button])._Changes,{"Actions.py":"# Work in progress\n"})

    def test_Template_Catalog(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"Temp") as Directory:
            Folder = Path(Directory)
            for Name in Catalog:
                for Variant in Variants:
                    with self.subTest(Name=Name,Variant=Variant):
                        Document,Frame,Warning = Place(Build(Name,Variant),Folder,Create_Project(),0,Folder)
                        Plan = Deletion(Document,Document["screens"][0]["nodes"])
                        self.assertFalse(Plan._Warnings or Plan._Review)
                        self.assertEqual(Plan._Changes,{Name+".py":None})

    def test_Template_And_Save(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"Temp") as Directory:
            Folder = Path(Directory)
            File = Folder/"Example/Main.py"
            Document,Frame,Warning = Place(Build("Login_Form"),Folder,self._Document,0,Folder)
            Model = History(Document)
            Page = Document["screens"][0]
            Branch = Model.Branch(Page,[Frame["id"]])
            Before = deepcopy(Document)
            Save_Project(Document,File)
            Script = File.parent/"Scripts/Login_Form.py"
            Original = Script.read_bytes()
            Other = Script.with_name("Other.py")
            Other.write_text("# unrelated",encoding="utf-8")
            Plan = Deletion(Document,Branch)
            self.assertFalse(Plan._Review or Plan._Warnings)
            self.assertEqual(Plan._Changes,{"Login_Form.py":None})
            Plan.Apply(Document,Page,True)
            Model.Commit(Before)
            self.assertTrue(Script.exists())
            Save_Project(Document,File,True)
            self.assertFalse(Script.exists())
            self.assertEqual(Read_Project(File),Document)
            Model.Step()
            Save_Project(Model._Document,File,True)
            self.assertEqual(Script.read_bytes(),Original)
            self.assertEqual(Other.read_text(encoding="utf-8"),"# unrelated")

    def test_Template_Edits_And_Nested_Reference(self):
        Document = Build("Loading_Panel")
        Page = Document["screens"][0]
        Action = next(Item for Item in Page["nodes"] if Item["name"]=="Action_1")
        self.assertTrue(Deletion(Document,[Action])._Warnings)
        File = Document["scripts"][0]
        File["code"] = File["code"].replace("def On_Create(self):","def On_Create(self):\n        self.Extra = 42")
        Plan = Deletion(Document,Page["nodes"])
        self.assertTrue(Plan._Review)
        self.assertEqual(Plan._Changes,{File["name"]:None})
        File["code"] += "\ndef Other(): return 1\n"
        Plan = Deletion(Document,Page["nodes"])
        Rest = Plan._Changes[File["name"]]
        self.assertNotIn("class Loading_Panel(",Rest)
        self.assertIn("def Other(): return 1",Rest)
        self.assertTrue(Rest.startswith("# Gluonix template class"))
        Other = Create_Screen("Other")
        Other["nodes"] = [deepcopy(Page["nodes"][0])]
        Other["nodes"][0]["id"] = "another"
        Document["screens"].append(Other)
        self.assertFalse(Deletion(Document,Page["nodes"])._Changes)
