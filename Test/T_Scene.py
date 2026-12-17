"""Scene runtime regression. TK needs OpenGL 3.3 or NATIVE_MESA. WB checks the server side."""
import sys
from tempfile import TemporaryDirectory
from threading import Event
import traceback
from T_Launches import Client, Source_Root
from Lib.L_Project import Create_Project, Create_Widget, Read_Project, Save_Project
from Lib.L_Runtime import Application
from pathlib import Path
from types import SimpleNamespace
import UI

Mode = sys.argv[1]
Done = Event()
Passed = []

def _Build():
    def _Check():
        try:
            Window = Application(Root,Read_Project(File),Folder,File)
            Scene = Window.Main.Viewport.Control
            if "fallback" in sys.argv:
                assert ("OpenGL" if Mode=="TK" else "Scene dependencies") in Scene.Get() and not hasattr(Scene,"Add_Box")
                print("PASS",Mode,"runtime without graphics dependencies")
            else:
                assert hasattr(Scene,"Add_Box") and Scene._Initialized,Root._Error
                Box = Scene.Add_Box(Width=1,Depth=1,Height=1,Color="#5549E8")
                assert Box in Scene._Objects
                Scene.Reset_Camera()
                Size = Scene.Get_Camera()["Orthographic_Size"]
                assert Size>0
                from UI.X_Platform import Toolkit
                Surface = Scene._GL_Widget
                if Mode=="TK":
                    Surface.native.update_idletasks()
                    Surface.native.event_generate("<MouseWheel>",x=70,y=70,delta=120)
                else:
                    # Exercise the paint before reporting success, including the normal matrix.
                    assert Surface.Render() and Surface.extra["scene"][1]
                    assert not Toolkit.GetApp().errors,Toolkit.GetApp().errors
                    Scene._Handle_Surface_Wheel(SimpleNamespace(delta=120))
                assert Scene.Get_Camera()["Orthographic_Size"]<Size
                # Unhandled shortcuts must reach the containing window.
                from unittest.mock import Mock
                Key = Mock()
                Key.GetKeyCode.return_value = 0
                Key.GetPosition.return_value = Toolkit.Point(0,0)
                Scene._Handle_Surface_Key(Scene._Wx_Event_To_Surface(Key))
                Key.Skip.assert_called_once()
                assert Scene.Delete_Object(Box) and Box not in Scene._Objects
                print("PASS",Mode,"saved Scene, box, camera zoom, shortcut propagation and removal")
            assert not Root._Error,Root._Error
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Done.set()
            if Mode=="TK":
                Root.Close()
                Root._App.ExitMainLoop()
    Root.After(400,_Check)

Temporary = Source_Root/"Temp"
Temporary.mkdir(exist_ok=True)
with TemporaryDirectory(dir=Temporary) as Work:
    Folder = Path(Work)/"Graphics"
    Document = Create_Project()
    Document["screens"][0]["nodes"].append(Create_Widget("Scene","Viewport",20,20))
    File = Folder/"Main.py"
    Save_Project(Document,File)
    Root = UI.GUI(Base=Mode,Width=600,Height=440,Use_Client_Area=True,IP="127.0.0.1",Port=0,HTTPS=False,Error_Log=False)
    Root.Page(_Build)
    if Mode=="TK":
        Root.Start()
    else:
        Server = Root.Serve()
        try:
            with Client(Server.url):
                assert Done.wait(30)
        finally:
            Server.stop()
    assert Passed
