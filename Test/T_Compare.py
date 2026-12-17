"""Use the native Designer to exercise project switching, recovery and comparison."""

import sys
import tempfile
import traceback
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import Designer
from Lib.L_Project import Create_Project, Read_Project, Save_Project
from Lib.L_Runtime import Application

Results = []
Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)

def _Exercise(View):
    Root = View._Root
    def _Done():
        Root.Close()
        Root._App.ExitMainLoop()
    def _Click(X, Y):
        View._Dialog._Hit(SimpleNamespace(x=X, y=Y))[1]()
    def _Check():
        try:
            assert View._Comparing
            _Click(View._Width - 100, View._Height - 33)
            assert not View._Comparing
            assert View._Page["nodes"][0]["name"] == "Camera_1"
            assert len(View._Items) == 5
            assert View._Project_Index == 2
            App = Application(Root, View._Document, Folder, Folder / "main.py")
            App.Main.Camera_1.Start.Control._Bind_Input["On_Click"](None)
            assert App.Main.Camera_1.Status.Get() == "Running"
            App.Main.Control.Delete()
            View._Step()
            assert len(View._Items) == 0
            View._Step(True)
            assert len(View._Items) == 5
            View._Save()
            assert Read_Project(Target) == View._Document
            View._Activate_Project(1)
            assert View._Selected == [Camera]
            View._Copy()
            View._Activate_Project(2)
            View._Select("")
            View._Paste()
            assert len(View._Items) == 10
            assert View._Page["nodes"][5]["name"] == "Camera_2"
            View._Step()
            View._Compare()
            View._Copy_Compared(True)
            assert len(View._Document["screens"]) == 2
            assert len(View._Page["nodes"]) == 12
            View._Step()
            assert len(View._Document["screens"]) == 1
            View._Compare()
            View._Compare_Mode(True)
            View._Copy_Compared()
            assert View._Active_File == "main_1.py" and View._Code
            View._Step()
            assert not View._Document.get("scripts")
            View._Activate_Project(0)
            assert View._Code and View._Code.Get().endswith("# unsaved\n")
            assert View._Recovery.exists()
            View._Open_File(Target)
            assert View._Project_Index == 2 and len(View._Projects) == 3
            View._Activate_Project(0)
            View._Close_Project()
            assert View._Dialog and len(View._Projects) == 3
            View._Close_Dialog()
            View._Switch(0)
            View._Add_Screen()
            View._Zoom_By(0.3)
            View._Switch(0)
            View._Switch(1)
            assert View._Zoom == 1.3
            assert not Root._Error, Root._Error[-3:]
            View._Close_Project()
            Root.After(250, _Confirm)
        except Exception:
            traceback.print_exc()
            _Done()
    def _Confirm():
        try:
            Draft = View._Recovery
            _Click(361, 144)
            assert len(View._Projects) == 2 and not Draft.exists()
            View._Open_File(Target)
            assert View._Document == Read_Project(Target)
            External = Read_Project(Target)
            External["title"] = "Renamed on disk"
            Save_Project(External, Target, Replace=True)
            View._Open_File(Target)
            assert View._Document == External
            Results.append(True)
            print("PASS native comparison, independent history, callback, clipboard, Python, recovery and zoom")
        except Exception:
            traceback.print_exc()
        finally:
            _Done()
    def _Start():
        nonlocal Camera
        try:
            View._Open_Code()
            View._Code.Set(View._Code.Get() + "# unsaved\n")
            with patch.object(Root, "File", return_value=[str(Source_Root / "Program/Camera_Panels/Main.py"), str(Target)]):
                View._Browse_Projects()
            View._Activate_Project(1)
            Camera = next(Item["id"] for Item in View._Page["nodes"] if Item["name"] == "Camera_1")
            View._Select(Camera)
            View._Open_File(Target)
            View._Compare()
            View._Mark(Camera)
            Root.After(400, _Check)
        except Exception:
            traceback.print_exc()
            _Done()
    Camera = None
    Root.After(400, _Start)

with tempfile.TemporaryDirectory(dir=Temporary) as Directory:
    Folder = Path(Directory)
    Target = Folder / "Receiving.gluonix.json"
    Save_Project(Create_Project(), Target)
    Designer.Launch("TK", Folder, Browser=False, On_Build=_Exercise)
sys.exit(0 if Results else 1)
