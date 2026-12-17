"""Backend-independent search, history and name resolution regression checks."""
import unittest
from copy import deepcopy
from App.A_Matches import Options, Replace_Text, Search
from App.A_Symbols import Project_Index, Ranked
from App.A_Issues import Inspect
from Lib.L_Project import Create_Project, History

class Editor_Index(unittest.TestCase):
    def test_unicode_all_results(self):
        Files = {"main.py":"🌊 Name Name\n"*650,"Helpers.py":"name Name"}
        Hits = Search(Files,Options("name","type",Preserve=True,Replace=True))
        self.assertEqual(len(Hits),1302)
        self.assertEqual((Hits[1299].Line,Hits[1299].Column),(650,7))
        self.assertEqual(Replace_Text(Files,Hits)["Helpers.py"],"type Type")
        self.assertRaises(ValueError,Replace_Text,{"main.py":"X"},Hits)
        self.assertEqual(len(Search(Files,Options("Name",Filter="*.py,!main*"))),2)
        self.assertEqual(len(Search(Files,Options("Name"),{"main.py":(0,6)})),1)

    def test_exact_declaration_columns(self):
        from App.A_Navigation import References
        File = "main.py"
        Text = "class Cart:\n    Tax = 3\n    def Set(self):\n        'é Name'; self.Name = self.Tax\nCart.Tax = 2\n"
        Index = Project_Index().Update({File:Text})
        Field = next(Item for Item in Index.Members(File,5,"Cart") if Item.Name=="Name")
        self.assertEqual([Hit.Start for Hit in References(Index,Field)],[Text.index("Name =")])
        Rate = next(Item for Item in Index.Members(File,5,"Cart") if Item.Name=="Tax")
        self.assertEqual([Hit.Line for Hit in References(Index,Rate)],[2,4,5])

    def test_match_modes(self):
        Files = {"main.py":"One = 'one' # one\nTwo = one_more\n"}
        self.assertEqual(len(Search(Files,Options("one",Region="Comments"))),1)
        self.assertEqual(len(Search(Files,Options("one",Region="Code",Whole=True))),1)
        self.assertEqual(len(Search(Files,Options("one",Region="Skip comments"))),3)
        self.assertEqual(len(Search(Files,Options(r"one\nTwo",Multiline=True))),1)
        Hits = Search(Files,Options(r"(one)_more",r"\1_less",Regex=True,Replace=True))
        self.assertIn("one_less",Replace_Text(Files,Hits)["main.py"])
        self.assertRaises(ValueError,Search,Files,Options("[",Regex=True))

    def test_history_interleaving(self):
        Document = Create_Project()
        Document["scripts"] = [{"name":"Shared.py","code":"Before"}]
        State = History(Document)
        Original = Document["code"]
        State.Edit_Code({"main.py":"A","Shared.py":"B"})
        Before = deepcopy(State._Document)
        State._Document["title"] = "Example"
        State.Commit(Before)
        State.Edit_Code({"Shared.py":"C"})
        State.Accept_Save(deepcopy(State._Document))
        for Step in range(3):
            self.assertTrue(State.Step())
        self.assertEqual((State._Document["code"],State._Document["scripts"][0]["code"]),(Original,"Before"))
        for Step in range(3):
            self.assertTrue(State.Step(True))
        self.assertEqual((State._Document["code"],State._Document["scripts"][0]["code"]),("A","C"))

    def test_inert_completion(self):
        Sources = {"main.py":"def Work(Value: str):\n    Customer_Name = 'Jag'\n    Value.\n",
                   "User.py":"raise RuntimeError('Never run')\nclass Base:\n    def Load(self): pass\nclass Customer(Base):\n    def Save(self):\n        self.Name = 'Jag'\n        self.\n",
                   "Other.py":"class Customer_Group: pass\nCustomer_ID = 1\n",
                   "Component.py":"def Private(): pass\n"}
        Index = Project_Index().Update(Sources,{"Component.py"})
        Values = Index.Visible("main.py",3)
        self.assertNotIn("Private",[Item.Name for Item in Values])
        self.assertEqual(Ranked(Values,"CusNam")[0].Name,"Customer_Name")
        self.assertIn("upper",[Item.Name for Item in Index.Members("main.py",3,"Value")])
        self.assertIn("Load",[Item.Name for Item in Index.Members("User.py",7,"super()")])
        self.assertIn("Name",[Item.Name for Item in Index.Members("User.py",7,"self")])
        Original = Index._Files["User.py"]
        Sources["main.py"] = "Active = Customer()\nActive."
        Index.Update(Sources,{"Component.py"})
        self.assertIs(Index._Files["User.py"],Original)
        self.assertTrue({"Save","Load","Name"}<={Item.Name for Item in Index.Members("main.py",2,"Active")})
        self.assertIn("upper",[Item.Name for Item in Index.Members("main.py",2,"Active.Name")])

    def test_diagnostics(self):
        Sources = {"main.py":"def Add(First: int, Second):\n    return First+Second\n    print('never')\nAdd('one')\nMisspelled()\n"}
        Issues = Inspect(Project_Index().Update(Sources),"main.py")
        Labels = [Item[1] for Item in Issues]
        for Prefix in ("Check arguments","Expected int","Unreachable","Unresolved name"):
            self.assertTrue(any(Label.startswith(Prefix) for Label in Labels),Labels)
