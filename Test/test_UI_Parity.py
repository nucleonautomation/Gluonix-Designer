"""Pure checks for the shared source editor, shell selection and theme rules."""

import keyword
import os
from pathlib import Path
import tempfile
import unittest

from UI.X_Appearance import Theme_Values
from UI.X_Code_Syntax import Other_Ranges, Python_Ranges
from UI.X_Code_Tools import Analyze, Edit_Lines
from UI.X_Control_Values import Require_Control
from UI.X_Regions import Require_Layout
from UI.X_Shell import Require_Shell

class Shared_UI_Tests(unittest.TestCase):
    def test_Block_Move(self):
        Text = "one\r\ntwo\r\n🌱"
        Result,Start,End = Edit_Lines(Text,5,len(Text),"Up")
        self.assertEqual(Result,"two\r\n🌱\r\none")
        self.assertEqual(Result[Start:End],"two\r\n🌱")
        self.assertEqual(Analyze("one","one\ntwo",4)[2],[1])

    def test_Syntax(self):
        Text = "@tools.decorator\nmatch = '🌱'\nmatch value:\n    case 5:\n        print(obj.print())\n"
        Tokens = [(Role,Text[Start:End]) for Role,Start,End in Python_Ranges(Text,keyword.kwlist)]
        self.assertEqual(Tokens.count((5,"match")),1)
        for Pair in ((5,"case"),(13,"decorator"),(11,"print"),(12,"print"),(3,"'🌱'")):
            self.assertIn(Pair,Tokens)
        for Sample in ("'\n","🌱 = '''open\nnext","def bad(\n","if :","f'{X","print('🌱')\n  a\n b\nclass Later:"):
            for Role,Start,End in Python_Ranges(Sample,keyword.kwlist):
                self.assertTrue(0<=Start<End<=len(Sample),(Start,End,Sample))
        Data = '{"a":"🌱", "b":3}'
        self.assertEqual([Role for Role,Start,End in Other_Ranges(Data,(),"JSON")],[4,3,4,2])

    def test_Explicit_Tokens(self):
        Values = Theme_Values(dict(kind="Label",props={"Foreground":"#000000"},tokens={"Foreground":"Link"}),{"Link":"#2468AC"},"Dark",True)
        self.assertEqual(Values["Foreground"],"#2468AC")

    def test_Validation(self):
        with self.assertRaises(ValueError):
            Require_Control("Font_Picker",dict(Font_Weight="bolder"))
        with self.assertRaises(ValueError):
            Require_Layout("Dock",dict(Split=True))
        with self.assertRaises(ValueError):
            Require_Layout("Tabs",dict(Tab_Width=0))

    @unittest.skipIf(os.name=="nt","Unix execute permission")
    def test_Non_Executable(self):
        with tempfile.TemporaryDirectory(dir="Temp") as Folder:
            File = Path(Folder).resolve()/"not-a-shell"
            File.touch(mode=0o600)
            with self.assertRaises(ValueError):
                Require_Shell(File)
