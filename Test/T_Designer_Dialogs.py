"""Exercise settings, visual choices, report paging and confirmation boundaries."""

import sys
from types import SimpleNamespace
from T_Designer_Motion import Main

def Exercise(View, Mode):
    import UI
    from App.A_Choices import Choices
    from App.A_Panel import Panel
    def _Check():
        Dialog = View._Dialog
        assert isinstance(Dialog,Panel) and Dialog._Hits,type(Dialog)
        for (X,Y,Width,Height),Action,Drag in Dialog._Hits:
            assert 0<=X<X+Width<=Dialog._Canvas_Width and 0<=Y<Y+Height<=Dialog._Canvas_Height,(X,Y,Width,Height)
            if isinstance(Dialog,Choices) and Y>=Dialog._Content_Top and Y<Dialog._Canvas_Height-58:
                assert Y+Height<=Dialog._Canvas_Height-58,(Dialog._Title,Y,Height)
        return Dialog
    def _Click(Label):
        Dialog = _Check()
        for Box,Action,Drag in Dialog._Hits:
            if Dialog._Tips.get(Box,"").split("   ·   ")[0]==Label:
                Event = SimpleNamespace(x=Box[0]+Box[2]//2,y=Box[1]+Box[3]//2)
                Dialog._Down(Event)
                Dialog._Up(Event)
                return
        raise AssertionError((Label,Dialog._Tips))
    View._Studio()
    assert isinstance(View._Dialog,UI.Command_Palette)
    View._Close_Dialog()
    View._Select(View._Page["nodes"][0]["id"])
    for Open in (View._Themes,View._Responsive,View._Child_Layout,View._Devices,View._Shell_Menu,View._Default_Shell,
                 View._Actions,lambda:View._Actions("On_Click"),View._Debug_Menu,View._Shortcuts_Menu,View._Agent_Menu,
                 View._Performance_Settings,View._Explorer,View._Welcome,View._Problems):
        Open()
        yield 240
        _Check()
        View._Close_Dialog()
    View._Actions()
    yield 250
    assert "On_Click" in _Check().Results() and "Width" not in View._Dialog.Results()
    View._Explorer()
    yield 250
    assert "Screens/Main.py" in _Check().Results()
    _Click("Project tools")
    yield 250
    assert "New Python file" in _Check().Results()
    View._Template_Menu()
    yield 300
    Gallery = _Check()
    assert len(Gallery.Results())>Gallery._Count
    Gallery._Move(1)
    assert Gallery._Page==1
    Gallery._Search.Set("login form")
    Gallery._Filter()
    assert "Login Form" in Gallery.Results() and Gallery._Page==0
    yield 240
    _Click("Manage")
    yield 240
    assert "Import template" in _Check().Results()
    View._Close_Dialog()
    print("PASS",Mode,"command isolation, in-bounds controls, template filter, pagination and tabs")
    Before = View._Preferences.get("trim_save",False)
    View._Editor_Preferences()
    yield 250
    _Click("Trim trailing whitespace on save")
    _Click("Cancel")
    assert View._Preferences.get("trim_save",False)==Before
    View._Editor_Preferences()
    yield 250
    _Click("Trim trailing whitespace on save")
    Field = View._Dialog._Fields["completion_length"]
    Field.Set("13")
    _Click("Save")
    assert View._Dialog and View._Preferences.get("trim_save",False)==Before
    Field.Set("5")
    _Click("Save")
    assert View._Dialog is None and View._Preferences["completion_length"]==5
    assert View._Preferences["trim_save"]!=Before
    View._Profiles()
    yield 250
    _Click("New profile")
    yield 250
    Fields = _Check()._Fields
    Fields["name"].Set("Preview")
    Fields["arguments"].Set('--name,"Jones, Sam"')
    Fields["variables"].Set("LOG_LEVEL, REGION")
    _Click("Save profile")
    Profile = View._Preferences["launch_profiles"][str(View._Directory())]["Preview"]
    assert Profile["arguments"]==["--name","Jones, Sam"] and Profile["variables"]==["LOG_LEVEL","REGION"]
    View._Close_Dialog()
    print("PASS",Mode,"cancel, validation, switch persistence and structured launch profile")
    View._Open_Code()
    View._Breakpoint_Options()
    yield 250
    _Check()._Fields["hit"].Set("3")
    _Click("Save")
    assert any(Rule["hit"]==3 for Rule in View._Rules.values())
    View._Find_Project("def")
    Results = View._Results
    Results._More()
    yield 250
    _Click("Match case")
    _Click("Apply")
    assert Results._Settings.Case
    Results.Close()
    Applied = []
    View._Menu("Review changes",[("Apply","Confirm edits",lambda:Applied.append(True)),("Cancel","",lambda:None)]+
               [("+ Added line","",None)]*40,"","Review")
    yield 250
    Review = _Check()
    assert not Review.Choose(0) and not Applied
    _Click("Confirm edits")
    assert Applied and View._Dialog is None
    print("PASS",Mode,"breakpoint, search settings and explicit review approval")

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
