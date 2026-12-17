"""Exercise native file selection and launch a trusted converted fixture."""

import sys
from T_Async import Run_Steps, Wait_Export
import tempfile
import traceback
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_Legacy import Fixture, Source_Root
import Designer
from Lib.L_Project import Read_Project
from Lib.L_Runtime import Application

Results = []
Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)

def _Exercise(View):
    Root = View._Root
    def _Finish():
        Root.Close()
        Root._App.ExitMainLoop()
    def _Check():
        try:
            View._Dialog._Hit(SimpleNamespace(x=356, y=288))[1]()
            assert View._Path.is_file() and View._Path.parent.parent == Projects
            assert len(View._Items) == 7
            Document = Read_Project(View._Path)
            assert Document["migration"]["target_size"] == [1280, 720]
            View._Export()
            View._Submit_Location()
            yield from Wait_Export(View)
            File = Projects / "Exports/Example Converted/Main.py"
            App = Application(Root, Read_Project(File), File.parent, File.parent / "main.py")
            App.Main.Left.Start.Control._Bind_Input["On_Click"](None)
            assert App.Main.Right.Start.Get() == "Updated"
            assert App.Main.Left.Field.Get() == ""
            App.Main.Control.Delete()
            View._Open_File(File)
            assert (Projects / View._Document["code_assets"][0]).is_file()
            assert not Root._Error, Root._Error[-4:]
            Results.append(True)
            print("Passed native import, export, startup, callback and reopening.")
        except Exception:
            traceback.print_exc()
        finally:
            _Finish()
    def _Open():
        try:
            with patch.object(Root, "Folder", return_value=str(Entry.parent)):
                View._Choose_Legacy()
            Root.After(500, lambda:Run_Steps(Root,_Check()))
        except Exception:
            traceback.print_exc()
            _Finish()
    Root.After(500, _Open)

with tempfile.TemporaryDirectory(dir=Temporary) as Directory:
    Projects = Path(Directory) / "Projects"
    Entry = Fixture(Path(Directory) / "Legacy")
    Designer.Launch("TK", Projects, Browser=False, On_Build=_Exercise)
sys.exit(0 if Results else 1)
