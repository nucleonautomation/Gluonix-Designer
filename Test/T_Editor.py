"""Native editor shortcuts, tab lifecycle, recovery and standalone files."""

import sys
import tempfile
import traceback
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import Designer
from Lib.L_Preview import Export_Project
from Lib.L_Project import Read_Project, Save_Project

Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)
Folder = Path(tempfile.mkdtemp(dir=Temporary))
Results = []

def _Exercise(Workspace):
    from App.A_Search import Find_Ranges
    Root = Workspace._Root
    def _Test():
        try:
            assert Find_Ranges("xX x x.", "x", True, True) == [(3, 4), (5, 6)]
            assert Find_Ranges("a.*b.*", ".*") == [(1, 3), (4, 6)]
            assert not Find_Ranges("abc", "")
            Workspace._Open_Code()
            Code = Workspace._Code
            Editor = Code._Editor
            Original = Code.Get()
            def _Press(Control, Keys):
                Control.native.update()
                Control.native.focus_force()
                Control.native.update()
                Control.native.event_generate(Keys)
            Code.Set("def Multiply(Value):\n    return len('hi') * 2  # count\n")
            Editor.native.update()
            assert [str(Editor.native.tag_cget(Tag, "foreground")).lower() for Tag in ("5", "10", "11", "3", "2", "1")] == [
                "#7727b3", "#1459b8", "#00697d", "#087445", "#a54308", "#587163"]
            for Tag, Position in (("5","1.0"), ("10","1.4"), ("11","2.11"), ("3","2.15"), ("2","2.23"), ("1","2.26")):
                assert Tag in Editor.native.tag_names(Position), (Tag, Position, Editor.native.tag_names(Position))
            Code.Set("# ")
            Editor.SetInsertionPoint(2)
            for Letter in "sample":
                _Press(Editor,"<KeyPress-"+Letter+">")
            Editor.native.update()
            assert Code.Get()=="# sample",Code.Get()
            assert Editor._Edit_Delays
            Code.Set("Call")
            Editor.SetInsertionPoint(4)
            _Press(Editor,"<KeyPress-parenleft>")
            Editor.native.update()
            assert Code.Get()=="Call()" and Editor.GetSelection()==(5,5),Code.Get()
            _Press(Editor,"<KeyPress-parenright>")
            Editor.native.update()
            assert Code.Get()=="Call()" and Editor.GetSelection()==(6,6),Code.Get()
            print("PASS TK ordinary typing, input timing, bracket pairing and skip")
            Code.Set("    if Value:")
            Editor.SetInsertionPoint(len(Code.Get()))
            _Press(Editor, "<Return>")
            assert Code.Get() == "    if Value:\n        ", repr(Code.Get())
            Code.Set("First\nSecond\nThird")
            Editor.SetSelection(0, 13)
            _Press(Editor, "<Tab>")
            assert Code.Get() == "    First\n    Second\nThird", repr(Code.Get())
            _Press(Editor, "<Shift-Tab>")
            assert Code.Get() == "First\nSecond\nThird", repr(Code.Get())
            Workspace._Toggle_Theme()
            assert str(Editor.native.tag_cget("5", "foreground")).lower() == "#c4a5ff"
            Workspace._Toggle_Theme()
            Code.Set(Original + "\n    Root.Main.Summary.")
            Editor.SetInsertionPoint(len(Code.Get()))
            _Press(Editor, "<KeyRelease-period>")
            assert Workspace._Hints and Workspace._Candidates[0][0] == "Count"
            _Press(Editor, "<Tab>")
            assert Code.Get().endswith("Root.Main.Summary.Count"), (Code.Get()[-45:],Editor.GetSelection(),Workspace._Hints)
            Code.Set(Original)
            Workspace._Edit_File(None, "Format")
            Code.Set("raise RuntimeError('Do not run')\nif :\n")
            Workspace._Choose_File("main.py")
            assert not Workspace._Check_Python()
            assert Workspace._Active_File == "Format.py"
            assert Code.Get()[slice(*Editor.GetSelection())] == "if :"
            Code.Set("raise RuntimeError('Do not run')\n")
            assert Workspace._Check_Python()
            Text = "# 🌊\n# Foo foo Foo Foo_Bar\n"
            Code.Set(Text)
            Editor.SetInsertionPoint(0)
            _Press(Editor, "<Control-h>")
            Search = Workspace._Find_Bar
            Search._Find.Set("Foo")
            Search._Replace.Set("Done")
            Search._Toggle(True)
            Search._Toggle(False)
            Search.Next()
            assert Code.Get()[slice(*Editor.GetSelection())] == "Foo", Editor.GetSelection()
            Search._Replace_One()
            assert Code.Get() == Text.replace("Foo", "Done", 1)
            Search._Replace_All()
            assert Code.Get() == "# 🌊\n# Done foo Done Foo_Bar\n", repr(Code.Get())
            Workspace._Step()
            Workspace._Step()
            assert Code.Get() == Text
            _Press(Editor, "<Escape>")
            _Press(Editor, "<Control-g>")
            Workspace._Find_Bar._Find.Set("2")
            _Press(Workspace._Find_Bar._Find._Input, "<Return>")
            assert Editor.GetSelection() == (4, 4), Editor.GetSelection()
            Workspace._Choose_File("main.py")
            assert Code.Get() == Original
            Workspace._Choose_File("Format.py")
            assert Editor.GetSelection() == (4, 4)
            Workspace._Edit_File("Format.py", "Helpers")
            Workspace._Startup()
            assert Workspace._Active_File=="main.py" and Code.Get().count("def On_Start")==1
            Original = Code.Get()
            Workspace._Choose_File("Helpers.py")
            Workspace._Handler("On_Release")
            assert Workspace._Active_File=="Screens/Main.py"
            Workspace._Choose_File("main.py")
            Workspace._Hide_File("Screens/Main.py")
            assert Code.Get() == Original
            Workspace._Handler("On_Release")
            assert Workspace._Active_File == "Screens/Main.py"
            assert Code.Get().count("def Add_On_Release") == 1
            Workspace._Startup()
            assert Workspace._Active_File=="main.py" and Code.Get()==Original
            Workspace._Choose_File("Helpers.py")
            Code.Set(Code.Get() + "\n# save me\n")
            Workspace._Backup(False)
            Draft = Read_Project(Workspace._Recovery)
            assert Draft["scripts"][0]["code"] == Code.Get()
            assert Draft["code"] == Original
            Workspace._Sync_Code()
            Target = Folder / "Sample/Main.py"
            Save_Project(Workspace._Document, Target)
            Workspace._Open_File(Target)
            Workspace._Open_Code()
            Workspace._Choose_File("Helpers.py")
            assert Code is not Workspace._Code
            assert Workspace._Code.Get().endswith("save me\n")
            Workspace._Edit_File("Helpers.py", None)
            assert Workspace._Active_File == "main.py"
            Workspace._Step()
            Workspace._Choose_File("Helpers.py")
            assert Workspace._Code.Get().endswith("save me\n")
            Export = Export_Project(Workspace._Document, Target, Folder)
            Extra = Export / "Scripts" / "Helpers.py"
            assert Extra.read_text(encoding="utf-8") == Workspace._Code.Get()
            Extra.write_text("# external edit\n", encoding="utf-8")
            Workspace._Open_File(Export / "Main.py")
            assert Workspace._Document["scripts"][0]["code"] == "# external edit\n"
            assert Workspace._Document["code"] == Original
            assert not Root._Error, Root._Error
            print("TK tabs, search, history, handlers, recovery and export passed.")
            Results.append(True)
        except BaseException:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(450, _Test)

Designer.Launch("TK", Folder, Browser=False, On_Build=_Exercise)
sys.exit(0 if Results else 1)
