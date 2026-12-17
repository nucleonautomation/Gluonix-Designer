"""Check the actual Designer header, native window and Windows small and large icons."""
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
from App import Designer_Icon
from Lib.L_Project import Create_Project

Passed = []

def _Windows(Window):
    import ctypes
    from ctypes import wintypes
    Message = ctypes.windll.user32.SendMessageW
    Message.argtypes = (wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM)
    Message.restype = ctypes.c_ssize_t
    # WM_GETICON checks the wrapper window Windows uses for the title and taskbar.
    Handles = [Message(Window.GetHandle(),0x007F,Kind,0) for Kind in (0,1)]
    assert all(Handles) and Handles[0]!=Handles[1],Handles
    print("PASS Windows small and large native icons",Handles)

def _Check(View):
    Root = View._Root
    Deadline = time.monotonic()+15
    def _Verify():
        if not getattr(View._Top,"_Bitmap",None) and time.monotonic()<Deadline:
            Root.After(100,_Verify)
            return
        try:
            assert Path(Root.Icon())==Designer_Icon
            assert Root.Widget().GetTitle()=="Gluonix Designer - Daily goal"
            assert Root._Icon_Objects,Root._Error
            Header = View._Top._Bitmap
            assert any(Header.getpixel((X,Y))[2]>180 and Header.getpixel((X,Y))[0]<120
                       for X in range(10,52) for Y in range(5,47))
            assert not Root._Error,Root._Error
            if sys.platform=="win32":
                _Windows(Root.Widget())
                View._Insert("Label")
                Group = View._Add_Group("Design")
                View._Move_Group(Group,"Float")
                _Windows(Group._Frame._Window)
                assert Group._Frame._Window.GetTitle()=="Gluonix Designer - Daily goal"
                with patch.object(View,"_Prompt",side_effect=lambda Title,Label,Save,Default:Save("My Planner")):
                    View._Save(True)
                assert Group._Frame._Window.GetTitle()=="Gluonix Designer - My Planner"
                View._Move_Group(Group,"Dock")
                assert Root.Widget().GetTitle()=="Gluonix Designer - My Planner"
                Count = len(View._Page["nodes"])
                View._Step()
                assert len(View._Page["nodes"])==Count-1 and Root.Widget().GetTitle()=="Gluonix Designer - My Planner"
                View._Step(True)
                assert len(View._Page["nodes"])==Count and Root.Widget().GetTitle()=="Gluonix Designer - My Planner"
                File = View._Path
                View._Add_Project(Create_Project())
                assert Root.Widget().GetTitle()=="Gluonix Designer - Untitled"
                View._Activate_Project(0)
                assert Root.Widget().GetTitle()=="Gluonix Designer - My Planner"
                View._Close_Project()
                assert Root.Widget().GetTitle()=="Gluonix Designer - Untitled"
                View._Open_File(File)
                assert Root.Widget().GetTitle()=="Gluonix Designer - My Planner"
                print("PASS native main and detached project titles, Save As, switch, close and reopen")
            print("PASS Gluonix header and native icon")
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(650,_Verify)

Temporary = Source_Root/"Temp"
Temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=Temporary) as Folder:
    Designer.Launch("TK",Path(Folder),Browser=False,On_Build=_Check)
assert Passed
