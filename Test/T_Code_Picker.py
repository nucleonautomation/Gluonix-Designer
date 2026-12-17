"""Exercise native code completion and the shared widget catalogue."""

import ast
import sys
import tempfile
import traceback
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Source_Root))
import Designer
from Lib.L_Project import Widget_Kinds
from Lib.L_Runtime import Application

Temporary = Source_Root / "Temp"
Temporary.mkdir(exist_ok=True)
Results = []

def _Exercise(Workspace):
    from App.A_Code_Picker import _Members, _Suggestion
    Root = Workspace._Root
    def _Test():
        try:
            for Kind in Widget_Kinds:
                Node = dict(kind=Kind, name="Example", props={}, events={})
                for Tab, Members in _Members(Kind).items():
                    for Name, Signature in Members:
                        Text, Start, End, Note = _Suggestion(Node, Tab, Name, Signature, "App.Example")
                        ast.parse(Text, mode="eval")
                        assert 0 <= Start <= End <= len(Text), Text
            assert ("On_Node_Add", "") in _Members("Flowchart")["Bind"]
            assert ("On_Node_Add", "") not in _Members("Entry")["Bind"]
            Workspace._Set_Selection([Node["id"] for Node in Workspace._Page["nodes"][-2:]])
            Workspace._Show_File("Screens/Main.py")
            Workspace._Open_Picker()
            assert Workspace._Dialog._Node is Workspace._Node and Workspace._Node["name"]=="Reset"
            Workspace._Dialog._Cancel()
            Code = Workspace._Code
            Editor = Code._Editor
            Original = Code.Get()
            Source = Original + "\n    App.Add.Se"
            Code.Set(Source)
            Editor.SetInsertionPoint(len(Source))
            Editor.native.update()
            Editor.native.focus_force()
            Editor.native.update()
            Editor.native.event_generate("<Control-space>")
            Picker = Workspace._Dialog
            assert Picker._Preview()[0].startswith("App.Add.Set("), Picker._Preview()
            Picker._Search._Input.native.update()
            Picker._Search._Input.native.focus_force()
            Picker._Search._Input.native.update()
            Picker._Search._Input.native.event_generate("<Return>")
            assert Code.Get().startswith(Source + "t("), Code.Get()[-90:]
            First, Last = Editor.GetSelection()
            assert Last > First, (First, Last)
            Editor.native.update()
            Editor.native.focus_force()
            Editor.native.event_generate("<Control-z>")
            assert Code.Get() == Source,Code.Get()[-80:]
            Editor.native.event_generate("<Control-y>")
            assert Code.Get().startswith(Source + "t(")
            Workspace._Step()
            assert Code.Get()==Source
            Workspace._Step(True)
            assert Code.Get().startswith(Source + "t(")
            Code.Set("def Test(app, event):\n    replace\n")
            Editor.SetSelection(26, 33)
            Workspace._Open_Picker("Add")
            Workspace._Dialog._Change_Tab("Bind")
            Workspace._Dialog._Insert()
            assert Code.Get() == "def Test(app, event):\n    app.Add.Bind(On_Click=lambda Event: None)\n", repr(Code.Get())
            Workspace._Open_Picker("Add")
            Workspace._Dialog._Change_Tab("Bind")
            Workspace._Dialog._Handler()
            assert "def Add_Glass(Root, Widget, Event)" in Code.Get()
            Workspace._Open_Picker("Add")
            Workspace._Dialog._Change_Tab("Bind")
            Workspace._Dialog._Handler()
            assert Code.Get().count("def Add_Glass") == 1
            Workspace._Open_Picker("Count")
            Workspace._Dialog._Change_Tab("Options")
            Workspace._Dialog._Search.Set("Background")
            Workspace._Dialog._Find_Member()
            Workspace._Dialog._Insert()
            assert "Root.Main.Summary.Count.Config(Background=" in Code.Get()
            Workspace._Open_Picker()
            Code.Set("# another edit")
            Workspace._Dialog._Insert()
            assert Code.Get() == "# another edit"
            Code.Set("def on_start(app):\n    pass\n")
            Workspace._Startup()
            assert "def On_Start" not in Code.Get()
            Workspace._Open_Picker("Count")
            Workspace._Dialog._Insert(True)
            assert Code.Get().endswith("    app.Count\n")
            Code.Set(Original)
            Workspace._Startup()
            Workspace._Startup()
            assert Code.Get().count("def On_Start") == 1
            Workspace._Open_Picker("Add")
            Workspace._Dialog._Change_Tab("Bind")
            Workspace._Dialog._Insert()
            Workspace._Open_Picker("Hint")
            Workspace._Dialog._Search.Set("Set")
            Workspace._Dialog._Find_Member()
            Workspace._Dialog._Insert()
            Editor.Replace(*Editor.GetSelection(), "'Clicked'")
            Workspace._Sync_Code()
            App = Application(Root, Workspace._Document, Temporary, Temporary / "main.py")
            App.Add._Bind_Input["On_Click"](None)
            assert App.Hint.Get() == "Clicked", Code.Get()
            for Host in App.Pages.values():
                Host.Delete()
            assert not Root._Error, Root._Error
            print("Native widget catalogue, insertion, history, bindings and options passed.")
            Results.append(True)
        except BaseException:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(400, _Test)

Designer.Launch("TK", Path(tempfile.mkdtemp(dir=Temporary)), Browser=False, On_Build=_Exercise)
sys.exit(0 if Results else 1)
