"""Open Designer settings from the real toolbar and exercise its shared controls."""

import sys
from types import SimpleNamespace
from T_Designer_Motion import Main

def Exercise(Editor, Mode):
    from App.A_Settings import Settings_Window
    def _Click(View, Label):
        for Box,Action,Drag in View._Hits:
            if View._Tips.get(Box)==Label:
                X,Y,Width,Height = Box
                Event = SimpleNamespace(x=X+Width//2,y=Y+Height//2)
                View._Down(Event)
                View._Up(Event)
                return
        raise AssertionError((Label,View._Tips))
    def _Check(View):
        assert View._Hits
        for (X,Y,Width,Height),Action,Drag in View._Hits:
            assert 0<=X<X+Width<=View._Canvas_Width and 0<=Y<Y+Height<=View._Canvas_Height,(X,Y,Width,Height)
    def _Open():
        _Click(Editor._Top,"Settings")
        assert isinstance(Editor._Dialog,Settings_Window)
        return Editor._Dialog
    for Width in (920,965,966,1070,1100,1159,1160,1309,1310,1360,1920):
        from App.A_Panel import Panel
        Header = Panel(Editor._Host,0,0,Width,52,Editor._Header)
        Header.Redraw()
        yield 120
        _Check(Header)
        assert "Settings" in Header._Tips.values()
        Boxes = sorted(Box for Box,Action,Drag in Header._Hits)
        for Left,Right in zip(Boxes,Boxes[1:]):
            assert Left[0]+Left[2]<=Right[0],(Width,Left,Right)
        Header.Delete()
    Editor._Top.Redraw()
    yield 180
    Window = _Open()
    yield 250
    _Check(Window)
    _Check(Window._Content)
    assert len(Window._Sections)==10
    _Click(Window._Content,"Underline unresolved imports")
    assert not Editor._Preferences["check_imports"]
    yield 180
    _Click(Window._Content,"Underline unresolved imports")
    assert Editor._Preferences["check_imports"]
    for Index,(Name,Icon,Open) in enumerate(Window._Sections):
        _Click(Window,Name)
        yield 250
        assert Window is Editor._Dialog and Window._Selected_Index==Index and not Window._Question,Name
        _Check(Window._Content)
        if Name=="Appearance":
            _Click(Window._Content,"Dark")
            assert Editor._Theme.Dark
            yield 180
            _Click(Window._Content,"Light")
            assert not Editor._Theme.Dark
        if Name=="Tools & Dependencies":
            _Click(Window._Content,"Native Scene")
            yield 200
            assert "Native Scene" in Editor._Selected_Tools and Editor._Dialog is Window
            _Click(Window._Content,"Native Scene")
        if Name=="Terminal":
            _Click(Window._Content,"Python")
            assert Editor._Preferences["shell"]=="Python" and not Editor._Active_Shell()
    print("PASS",Mode,"Settings toolbar, ten sections, two themes, feature preference, dependencies and shell selection")
    _Click(Window,"Editor")
    yield 240
    Field = Window._Content._Fields["completion_length"]
    Field.Set("7")
    _Click(Window,"Application")
    yield 240
    assert Window._Question
    _Click(Window._Question,"Keep editing")
    yield 200
    assert Field.Get()=="7"
    _Click(Window,"Performance")
    yield 240
    _Click(Window._Question,"Discard")
    yield 240
    assert Editor._Preferences.get("completion_length")!=7
    _Click(Window,"Application")
    yield 240
    Window._Content._Fields["title"].Set("Preferences test")
    _Click(Window._Content,"Window")
    yield 240
    _Click(Window._Content,"Identity")
    yield 240
    assert Window._Content._Fields["title"].Get()=="Preferences test"
    _Click(Window._Content,"Apply settings")
    yield 240
    assert Editor._Document["options"]["window"]["title"]=="Preferences test"
    Window = _Open()
    yield 240
    _Click(Window,"Editor")
    yield 240
    Window._Content._Fields["completion_length"].Set("13")
    _Click(Window._Content,"Save")
    assert Editor._Dialog is Window
    Window._Content._Fields["completion_length"].Set("6")
    _Click(Window._Content,"Save")
    yield 280
    assert Editor._Dialog is None and Editor._Preferences["completion_length"]==6
    print("PASS",Mode,"draft protection, discard, application tabs, project apply, validation and editor save")
    from Lib.L_Project import Create_Project
    Editor._Add_Project(Create_Project())
    yield 250
    Window = _Open()
    yield 250
    _Click(Window,"Python Environment")
    yield 250
    assert "Save project" in Window._Content._Tips.values()
    _Click(Window,"Run & Debug")
    yield 250
    assert "Save project" in Window._Content._Tips.values()
    _Click(Window,"Terminal")
    yield 250
    assert "Python" in Window._Content._Tips.values()
    _Click(Window._Content,"Done")
    assert Editor._Dialog is None
    print("PASS",Mode,"unsaved project guidance and terminal access")

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
