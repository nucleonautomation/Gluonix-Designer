"""Template file contracts, transfer, import review and inert editing."""
import tempfile
import unittest
import zipfile
from pathlib import Path
from Lib.L_Project import Create_Project, Read_Project, Save_Project, History, Project_Sources
from Lib.L_Patterns import Build, Catalog, Variants
from Lib.L_Template_Library import Install, Capture, Place, Export_Package, Require_Panel
from Lib.L_Template import Contract

class Template_Tests(unittest.TestCase):
    def setUp(self):
        Work = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"Temp")
        self.addCleanup(Work.cleanup)
        self._Folder = Path(Work.name)

    def test_all_designs(self):
        self.assertEqual(50,len(Catalog))
        for Name in Catalog:
            for Variant in Variants:
                with self.subTest(Name=Name,Variant=Variant):
                    Document = Build(Name,Variant)
                    Target = self._Folder/Variant/Name/"Main.py"
                    Save_Project(Document,Target)
                    self.assertEqual(Read_Project(Target),Document)
                    Require_Panel(Document)
                    for Item in Project_Sources(Document).values():
                        compile(Item["code"],"template","exec")

    def test_copies(self):
        Source = Build("Login_Form")
        Target = Create_Project()
        for Linked in (False,False,True,True):
            Target,Frame,Warning = Place(Source,self._Folder,Target,0,self._Folder,Linked=Linked)
        Page = Target["screens"][0]
        Panels = [Item for Item in Page["nodes"] if Item.get("template")]
        self.assertEqual(len(Panels),4)
        self.assertEqual(len(Target["scripts"]),3)
        self.assertEqual(Panels[2]["component"],Panels[3]["component"])
        File = self._Folder/"Linked"/"Main.py"
        Save_Project(Target,File)
        self.assertEqual(Read_Project(File),Target)
        Panel = Panels[1]
        Panel["template"]["values"]["Minimum"] = 12
        Other = Build("Login_Form","Compact")
        Updated,Frame,Warning = Place(Other,self._Folder,Target,0,self._Folder,Replace=Panel)
        self.assertEqual(Frame["template"]["variant"],"Compact")
        self.assertEqual(Frame["template"]["values"]["Minimum"],12)
        self.assertEqual(Frame["name"],Panel["name"])
        Copy,Warning = Capture(Updated,0,Frame,self._Folder,"My_Form")
        self.assertEqual(Require_Panel(Copy)["name"],"My_Form")

    def test_package(self):
        Document = Build("Custom_View")
        File = self._Folder/"Code.gxt"
        Library = self._Folder/"Private"
        Flag = self._Folder/"Executed"
        Document["scripts"][0]["code"] += f"\nopen({str(Flag)!r},'w').close()\n"
        Export_Package(Document,self._Folder,File)
        Target = Install(File,Library)
        Other = Install(Target,Library)
        self.assertNotEqual(Other,Target)
        Restored = Read_Project(Target)
        self.assertTrue(Restored["options"]["imported_templates"])
        Panel = Require_Panel(Restored)
        self.assertIn("Submit",Contract(Restored,Panel)[2])
        Inserted,Frame,Warning = Place(Restored,Target.parent,Create_Project(),0,self._Folder)
        self.assertTrue(Inserted["options"]["imported_templates"])
        self.assertFalse(Flag.exists())
        for Index,Key in enumerate(("../Escape.py","bad.txt","another.py","Scripts/Other.py","..\\Outside.py","C:File.py","CON.py")):
            Bad = self._Folder/f"Bad{Index}.gxt"
            Bad.write_bytes(File.read_bytes())
            with zipfile.ZipFile(Bad,"a") as Package:
                Package.writestr(Key,"pass")
            with self.assertRaises(ValueError):
                Install(Bad,Library)
        self.assertFalse(Flag.exists())


    def test_relative_rename_and_linked_edit(self):
        Source = Build("Loading_Panel")
        Target = Create_Project()
        for Index in range(2):
            Target,Frame,Warning = Place(Source,self._Folder,Target,0,self._Folder,Linked=True)
        Model = History(Target)
        from copy import deepcopy
        Before = deepcopy(Target)
        Page = Target["screens"][0]
        Child = next(Item for Item in Page["nodes"] if Item["name"]=="Status")
        Model.Rename(Child,"Operation")
        Model.Commit(Before)
        self.assertEqual(2,len([Item for Item in Page["nodes"] if Item["name"]=="Operation"]))
        self.assertIn("self.Operation.Set",Target["scripts"][0]["code"])
        File = self._Folder/"Shared"/"Main.py"
        Save_Project(Target,File)
        self.assertEqual(Read_Project(File),Target)

    def test_source_images(self):
        from Lib.L_Project import Create_Widget
        Document = Build("My_Card")
        Frame = Require_Panel(Document)
        Folder = self._Folder/"Source"
        Image = Folder/"Assets"/"Example.png"
        Image.parent.mkdir(parents=True)
        Image.write_bytes((Path(__file__).resolve().parents[1]/"Docs"/"Images"/"Template_Preview.png").read_bytes())
        Item = Create_Widget("Image","Picture",0,0,Parent=Frame["name"],Path="Assets/Example.png")
        Item["parent_id"] = Frame["id"]
        Document["screens"][0]["nodes"].append(Item)
        File = self._Folder/"Picture.gxt"
        Export_Package(Document,Folder,File)
        Saved = Install(File,self._Folder/"Private")
        self.assertEqual((Saved.parent/Item["props"]["Path"]).read_bytes(),Image.read_bytes())
        Item["props"]["Path"] = "../Example.png"
        with self.assertRaises(ValueError):
            Export_Package(Document,Folder,self._Folder/"Outside.gxt")

