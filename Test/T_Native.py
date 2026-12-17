"""Native integration tests using real UI controls, run by python -B Test/T_Native.py."""

import sys
from T_Async import Run_Steps, Wait_Export
import tempfile
import traceback
from pathlib import Path
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import Designer
from Lib.L_Project import Create_Project, Read_Project, Widget_Kinds
from Lib.L_Runtime import Application

Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)
Folder = Path(tempfile.mkdtemp(dir=Temporary))
Results = []

def _Exercise(Workspace_View):
    Root = Workspace_View._Root
    def _Test():
        try:
            assert Workspace_View._Board and len(Workspace_View._Items) == 9
            with patch("webbrowser.open") as Opener:
                Workspace_View._Open_Help()
                Opener.assert_called_once_with((Source_Root / "Help/index.html").as_uri() + "?theme=light")
            Workspace_View._Insert("Image")
            from PIL import Image
            Picture = Folder / "icon.png"
            Image.new("RGB", (20, 20), "red").save(Picture)
            Workspace_View._Fields["Path"][0].Set(str(Picture))
            assert Workspace_View._Apply()
            Workspace_View._Export()
            Workspace_View._Submit_Location()
            yield from Wait_Export(Workspace_View)
            Application_Directory = Folder / "Exports/Daily goal"
            assert (Application_Directory / "Assets/Image_1.png").exists()
            Main = Application_Directory / "Main.py"
            Changed = Main.read_text(encoding="utf-8") + "\n# changed outside Designer\n"
            Main.write_text(Changed, encoding="utf-8")
            Workspace_View._Open_File(Application_Directory / "Main.py")
            assert (
                Workspace_View._Path is None
                and Workspace_View._Document["code"].replace("\r\n", "\n") == Changed.partition("# --- Custom Python ---\n")[2]
                and "external_code" not in Workspace_View._Document
            )
            Asset = Workspace_View._Document["screens"][0]["nodes"][-1]["props"]["Path"]
            assert Asset.startswith("Assets/") and (Folder / Asset).read_bytes() == Picture.read_bytes()
            assert Main.read_text(encoding="utf-8") == Changed
            from Lib.L_Project import Save_Project
            Source = Folder / "Draft/Main.py"
            Save_Project(Workspace_View._Document, Source, Resources=Folder)
            Workspace_View._Open_File(Source)
            (Folder / Asset).unlink()
            Workspace_View._Document["code"] += "\n# unsaved\n"
            Workspace_View._Backup(False)
            Workspace_View._Open_File(Workspace_View._Recovery)
            assert Workspace_View._Document["code"].endswith("# unsaved\n")
            assert "recovery_source" not in Workspace_View._Document
            assert (Folder / Asset).read_bytes() == Picture.read_bytes()
            Workspace_View._Reset(Create_Project(True))
            Workspace_View._New()
            Workspace_View._Prompt_Entry.Set("NativeTest")
            Workspace_View._Close_Dialog()
            Workspace_View._Reset(Create_Project())
            Workspace_View._Document["title"] = "NativeTest"
            Workspace_View._Insert("Frame")
            Workspace_View._Insert("Button")
            assert Workspace_View._Node["parent"] == "Frame_1"
            Workspace_View._Fields["Value"][0].Set("Reader's button")
            Workspace_View._Fields["Name"][0].Set("Go")
            assert Workspace_View._Apply()
            assert Workspace_View._Items[Workspace_View._Node["id"]].Get()[0] == "Reader's button"
            Workspace_View._Pick_Color("Background")
            Workspace_View._Close_Dialog()
            Workspace_View._Property_Scroll = Workspace_View._Property_List().index("Mode")*34
            Workspace_View._Rebuild_Fields()
            Workspace_View._Cycle("Mode")
            assert Workspace_View._Node["props"]["Mode"] == "Flow"
            Workspace_View._Cycle("Mode")
            assert Workspace_View._Node["props"]["Mode"] == "Place"
            Workspace_View._Duplicate()
            Workspace_View._Step()
            assert len(Workspace_View._Items) == 2
            Workspace_View._Step(True)
            assert len(Workspace_View._Items) == 3
            Workspace_View._Delete()
            Workspace_View._Select(next(Item["id"] for Item in Workspace_View._Page["nodes"] if Item["name"] == "Go"))
            Workspace_View._Handler("On_Click")
            assert "def Go_On_Click" in Workspace_View._Code.Get()
            Workspace_View._Code.Set("def Go_On_Click(app, event):\n    app.Go.Set('Clicked')\n")
            Workspace_View._Switch(0)
            Workspace_View._Backup(Reschedule=False)
            assert Read_Project(Workspace_View._Recovery) == Workspace_View._Document
            Workspace_View._Add_Screen()
            Workspace_View._Insert("Entry")
            Workspace_View._Switch(0)
            Workspace_View._Path = Folder / "NativeTest.gluonix"
            Save_Project(Workspace_View._Document, Workspace_View._Path)
            Workspace_View._Saved = Read_Project(Workspace_View._Path)
            Workspace_View._Insert("Check")
            Workspace_View._Save()
            assert Read_Project(Workspace_View._Path) == Workspace_View._Document
            Workspace_View._Export()
            Workspace_View._Submit_Location()
            yield from Wait_Export(Workspace_View)
            assert (Folder / "Exports/NativeTest/main.py").exists()
            Review = Folder / "Review/Main.py"
            Save_Project(Workspace_View._Document, Review)
            Workspace_View._Open_File(Review)
            Workspace_View._Insert("Check")
            Workspace_View._Save()
            assert Read_Project(Review) == Workspace_View._Document
            External = Read_Project(Review)
            External["code"] += "# Merged by another developer"
            Save_Project(External, Review, True)
            Workspace_View._Save()
            assert "changed on disk" in Workspace_View._Messages[-1]
            assert Read_Project(Review) == External
            Workspace_View._Reset(Create_Project(True))
            Workspace_View._History.Rename(
                next(X for X in Workspace_View._Document["screens"][0]["nodes"] if X["name"] == "Count"), "Total"
            )
            App = Application(Root, Workspace_View._Document, Folder, Folder / "main.py")
            App.Add._Bind_Input["On_Click"](None)
            assert App.Total.Get() == "4 of 8 glasses"
            assert float(App.Meter.Get()) == 50
            App.Reset._Bind_Input["On_Click"](None)
            assert App.Total.Get() == "0 of 8 glasses"
            for Host in App.pages.values():
                Host.Delete()
            Navigation = Read_Project(Source_Root / "Program/Navigation/Main.py")
            App = Application(Root, Navigation, Folder, Folder / "main.py")
            App.Continue_Button._Bind_Input["On_Click"](None)
            assert App.active == "Details"
            App.Back_Button._Bind_Input["On_Click"](None)
            assert App.active == "Main"
            for Host in App.pages.values():
                Host.Delete()
            assert not Root._Error, Root._Error[-4:]
            print("Native edit, history, save, events, export and application checks passed", flush=True)
            for Kind in Widget_Kinds:
                Workspace_View._Reset(Create_Project())
                Workspace_View._Insert(Kind)
                assert Workspace_View._Items[Workspace_View._Node["id"]]._Widget is not None, Kind
                if Root._Error:
                    print("ERROR", Kind, Root._Error[-1])
                print("Created", Kind, flush=True)
            assert not Root._Error, Root._Error[-4:]
            print("All palette checks passed (Scene uses design placeholder)", flush=True)
            Results.append(True)
        except BaseException:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(450, lambda:Run_Steps(Root,_Test()))

Designer.Launch("TK", Folder, Browser=False, On_Build=_Exercise)
sys.exit(0 if Results else 1)
