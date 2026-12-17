"""Project theme selection remains portable and does not choose a concrete UI toolkit."""

from copy import deepcopy
import unittest

from Lib.L_Appearance import Automatic, Require_Theme
from Lib.L_Design import Theme_Page, Themes
from Lib.L_Project import Create_Project, Create_Widget, Require_Project

class Project_Appearance(unittest.TestCase):
    def test_Existing_Options(self):
        Document = Create_Project(True,Auto_Theme=False)
        self.assertNotIn("options",Document)
        Page = Document["screens"][0]
        self.assertIs(Theme_Page(Document,Page),Page)
        self.assertEqual(Theme_Page(Document,Page,"Dark")["props"]["Background"],"#FFFFFF")
        self.assertFalse(Automatic("Auto",{"Auto":Themes["Light"]}))
        self.assertRaises(ValueError,Require_Theme,"Auto",{"Light":Themes["Light"]})
        self.assertRaises(ValueError,Require_Theme,"Missing",Themes)

    def test_Standard_And_Custom(self):
        Document = Create_Project()
        self.assertEqual(Document["options"]["theme"],"Auto")
        Page = Document["screens"][0]
        Page["nodes"] = [Create_Widget("Entry","Title",12,12),
                         Create_Widget("Label","Brand",12,62,Foreground="#C74A33"),
                         Create_Widget("Button","Test",12,110)]
        Page["nodes"][2]["tokens"] = {"Background":"Primary"}
        Require_Project(Document)
        Before = deepcopy(Document)
        Dark = Theme_Page(Document,Page,"Dark")
        self.assertEqual(Dark["props"]["Background"],Themes["Dark"]["Background"])
        self.assertEqual(Dark["nodes"][0]["props"]["Foreground"],Themes["Dark"]["Foreground"])
        self.assertEqual(Dark["nodes"][1]["props"]["Foreground"],"#C74A33")
        self.assertEqual(Dark["nodes"][2]["props"]["Background"],Themes["Dark"]["Primary"])
        self.assertEqual(Document,Before)
        Document["options"]["theme_defaults"] = False
        Dark = Theme_Page(Document,Page,"Dark")
        self.assertEqual(Dark["nodes"][0]["props"]["Background"],"#FFFFFF")
        self.assertEqual(Dark["nodes"][2]["props"]["Background"],Themes["Dark"]["Primary"])
        Document["options"]["theme_defaults"] = "no"
        self.assertRaises(ValueError,Require_Project,Document)
