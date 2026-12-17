"""Portable validation before the user selects a backend."""

import unittest
from Lib.L_Project import Create_Project, Create_Widget, Require_Project
from UI.X_Control_Values import Defaults, Format_Mask, Require_Control, Require_Number

class Field_Values(unittest.TestCase):
    def test_Keyboard_Options(self):
        for Kind in ("Entry","Text","Code","Number","Masked_Entry","Combo_Box","Tags","Property_Grid"):
            Document = Create_Project()
            Node = Create_Widget(Kind,"Target",12,14,320,120)
            Document["screens"][0]["nodes"].append(Node)
            for Layout in ("Off","Full","Numeric"):
                Node["props"]["Keyboard"] = Layout
                Require_Project(Document)
            Node["props"]["Keyboard"] = "Unknown"
            with self.assertRaises(ValueError):
                Require_Project(Document)

    def test_Masks(self):
        self.assertEqual(Format_Mask("(###) ###-####","(555)1234567"),"(555) 123-4567")
        self.assertEqual(Format_Mask("AA-##-*","4ABc12X"),"AB-12-X")
        self.assertEqual(Format_Mask("(##)","1"),"(1")
        self.assertEqual(Format_Mask("(##)","12"),"(12)")
        with self.assertRaises(ValueError):
            Require_Control("Masked_Entry",dict(Mask="---"))

    def test_Numbers(self):
        Options = dict(Defaults["Number"],Minimum=-1,Maximum=1,Precision=2,Increment=0.25)
        self.assertEqual(Require_Number("-3",Options),-1)
        self.assertEqual(Require_Number("2",Options),1)
        self.assertEqual(Require_Number("0.756",Options),0.76)
        for Value in ("Infinity","NaN","none",""):
            with self.assertRaises(ValueError):
                Require_Number(Value,Options)
        for Values in (dict(Minimum=5),dict(Precision=1),dict(Increment=0)):
            with self.assertRaises(ValueError):
                Require_Control("Number",{**Options,**Values})

    def test_Named_States_And_Properties(self):
        for Kind, Choices in (("LED","Ready=#ABC"),("LED","Idle=#000000"),
                              ("Property_Grid","Size.X=1, Size.X=2"),("Property_Grid","No value")):
            with self.assertRaises(ValueError):
                Require_Control(Kind,dict(Choices=Choices))
