"""Check live appearance changes and project isolation in the native Designer."""

import sys
import tempfile
import traceback
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import Designer
from Lib.L_Project import Create_Project

Passed = []

def _Exercise(View):
    from App.A_Theme import Designer_Theme
    Root = View._Root
    def _Check():
        try:
            Original = deepcopy(View._Document)
            Board = View._Board
            Entry = View._Fields["Name"][0]
            Entry.Set("Unsaved_Name")
            View._Toggle_Theme()
            assert View._Theme.Dark and Designer_Theme(View._Theme._Preference).Dark
            assert View._Board is Board and Board._Background == Original["screens"][0]["props"]["Background"]
            assert not View._Project_Dirty(0) and View._Document == Original
            assert Entry.Get() == "Unsaved_Name" and View._Palette._Background == "#192235"
            assert str(Entry._Input.native.cget("insertbackground")).lower() == "#ebf0fb"
            assert str(Entry._Input.native.cget("background")).lower() == "#121b2d"
            Entry.Set("Add")
            View._Open_Code()
            assert View._Code.Theme() == "basicDark"
            Editor = View._Code._Editor
            assert Editor.hbar.cget("style") == "GluonixDark.Horizontal.Scrollbar"
            Text = View._Code.Get() + "\n# Unsaved code\n" * 180
            View._Code.Set(Text)
            Editor.native.update()
            Editor.native.yview_moveto(0.46)
            Editor.native.update()
            assert Editor.vbar.winfo_ismapped() and 0.3 < Editor.vbar.get()[0] < 0.6
            Line = Editor.GetFirstVisibleLine()
            Start = Text.index("# Unsaved", len(Text) // 2)
            Editor.SetInsertionPoint(Start)
            Editor.SetSelection(Start, Start + 9)
            View._Search_Code("Replace", False)
            Search = View._Find_Bar
            Search._Find.Set("Glasses")
            Search._Replace.Set("Total")
            View._Toggle_Theme()
            assert View._Find_Bar is Search and Search._Replace.Get() == "Total"
            assert Search._Find._Background == "#F5F7FC" and View._Code.Theme() == "basicLight"
            assert View._Code.Get() == Text and View._Code._Editor is Editor
            Editor.native.update()
            assert Editor.GetSelection() == (Start, Start + 9), Editor.GetSelection()
            assert abs(Editor.GetFirstVisibleLine() - Line) < 3, (Line, Editor.GetFirstVisibleLine())
            View._Close_Search()
            View._Add_Project(Create_Project())
            View._Toggle_Theme()
            assert View._Activate_Project(0)
            assert View._Code.Theme() == "basicDark" and View._Code.Get() == Text
            View._Open_Picker()
            assert View._Dialog._Panel._Background == "#192235"
            View._Toggle_Theme()
            assert View._Dialog._Panel._Background == "#FFFFFF"
            View._Close_Dialog()
            View._Toggle_Theme()
            with patch("webbrowser.open") as Open:
                View._Open_Help()
                Open.assert_called_once_with((Source_Root / "Help/index.html").as_uri() + "?theme=dark")
            View._Toggle_Theme()
            assert not Designer_Theme(View._Theme._Preference).Dark
            assert not Root._Error, Root._Error
            print("PASS native themes, pending changes, preview isolation, tabs, search, picker and Help")
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(550, _Check)

Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=Temporary) as Folder:
    Designer.Launch("TK", Path(Folder), Browser=False, On_Build=_Exercise)
sys.exit(0 if Passed else 1)
