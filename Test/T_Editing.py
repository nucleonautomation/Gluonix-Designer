"""Native linked groups and zoom with disposable projects."""

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import time
import traceback

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
from Lib.L_Project import Create_Project

Passed = []

def _Test(View):
    Root = View._Root
    Deadline = time.monotonic()+12
    def _Check():
        Board = View._Board._Widget
        if not Board.native.winfo_viewable() and time.monotonic()<Deadline:
            Root.After(50,_Check)
            return
        try:
            assert Board.native.winfo_viewable(), "The native board never became visible"
            # Queue a fast drag without moving the system pointer, then release on the new border.
            Board.native.event_generate("<ButtonPress-1>",x=20,y=280)
            assert View._Marquee[0]==(20,280),View._Marquee
            Board.native.event_generate("<Motion>",x=495,y=359,state=256)
            Board.native.update_idletasks()
            Edge = View._Box_Lines[-1]._Widget.native
            Edge.event_generate("<ButtonRelease-1>",x=0,y=79,state=256)
            assert not Board.HasCapture() and not View._Marquee and not View._Box_Lines
            assert View._Selected==[Node["id"] for Node in View._Page["nodes"][-2:]],View._Selected
            print("PASS TK fast drag and release on the selection border")
            Before = deepcopy(View._Document)
            View._Zoom_By(0.2,(280,165))
            assert View._Zoom==1.2 and View._Document==Before
            View._Zoom_By(0)
            View._Select_Siblings()
            assert len(View._Selected)==6
            Nodes = View._Page["nodes"]
            View._Set_Selection([Nodes[-2]["id"],Nodes[-1]["id"]])
            View._Align("Width")
            assert View._Node["props"]["Width"]==Nodes[-2]["props"]["Width"]==120
            View._Step()
            assert View._Document==Before
            View._Open_Code()
            Code = View._Add_Group("Code")
            assert Code._Code.Get()==View._Code.Get()
            Code._Code.Set(Code._Code.Get()+"\n# companion\n")
            Code._Edit()
            assert View._Code.Get().endswith("# companion\n")
            View._Code.Set(View._Code.Get()+"# primary\n")
            View._Text_Changed()
            assert Code._Code.Get().endswith("# primary\n")
            Code._Step()
            assert View._Code.Get().endswith("# companion\n")
            View._Move_Group(Code,"Float")
            assert Code._Frame._Window and Code._Code.Get()==View._Code.Get()
            View._Move_Group(Code,"Pin")
            assert Code._Pinned
            Code._Frame._Window.Close()
            assert not Code._Floating and Code._Code.Get()==View._Code.Get()
            Design = View._Add_Group("Design",Side="Bottom")
            assert Design._Board and Design._History is Code._History
            Design._Select_Siblings()
            Design._Zoom_Selection()
            View._Move_Group(Design,"Max")
            View._Move_Group(Design,"Max")
            Layout = View._Layout_Record()
            View._Close_Groups()
            View._Restore_Layout(Layout)
            assert len(View._Groups)==2
            View._Close_Groups()
            View._Device_Groups()
            assert [Group._Displayed_Page()["props"]["Width"] for Group in View._Groups]==[1366,768,390]
            View._Close_Groups()
            View._Switch(0)
            for Kind in ("Toolbox","Explorer","Properties","Events","Debug","Output","Files","Search","Problems","Terminal","Help"):
                Tool = View._Add_Group(Kind)
                assert Tool._Tool._Widget,Kind
                Tool._Tool.Redraw()
                if Kind in ("Files","Search","Problems","Terminal","Help"):
                    Tool._Query = "Add"
                    assert View._Tool_Rows(Tool) or Kind=="Problems",Kind
                View._Close_Groups()
            View._Context_Help()
            View._Close_Groups()
            First = View._Add_Group("Code")
            Shared = First._History
            View._Add_Project(Create_Project())
            assert First._History is Shared and First._Tab() and View._History is not Shared
            First._Code.Set("# changed from another view")
            First._Edit()
            assert View._Document["code"]!="# changed from another view"
            View._Activate_Project(0)
            assert View._Document["code"]=="# changed from another view"
            View._Close_Groups()
            assert not Root._Error,Root._Error
            print("PASS TK linked edits, undo, floating window, pin, dock, layouts and device previews")
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            View._Close_Groups(False)
            Root.Close()
            Root._App.ExitMainLoop()
    Root.After(420,_Check)

Temporary = Source_Root/"Temp"
Temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=Temporary) as Folder:
    Designer.Launch("TK",Path(Folder),Browser=False,On_Build=_Test)
sys.exit(0 if Passed else 1)
