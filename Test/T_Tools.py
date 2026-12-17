"""Exercise native wheel routing, app recovery and a local terminal under Temp."""

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import time
import traceback

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import Designer
from Lib.L_Project import Create_Project, Save_Project, Read_Project

Passed = []

def _Test(View):
    Root = View._Root
    Before = deepcopy(View._Document)
    End = time.monotonic()+35
    def _Done():
        View._Stop_Terminal()
        Root.Close()
        Root._App.ExitMainLoop()
    def _Run(Action):
        try:
            Action()
        except Exception:
            traceback.print_exc()
            _Done()
    def _Later(Action):
        Root.After(350,lambda:_Run(Action))
    def _Wheel(Widget):
        Widget.native.event_generate("<MouseWheel>",x=18,y=16,state=4,delta=120)
    def _Start():
        # Tk discards synthetic input until the initial layout is mapped.
        if not View._Board._Widget.native.winfo_ismapped() and time.monotonic()<End:
            return _Later(_Start)
        assert View._Board._Widget.native.winfo_ismapped()
        _Wheel(View._Board._Widget)
        _Later(_Canvas)
    def _Canvas():
        assert View._Zoom==1.1 and View._Document==Before,View._Zoom
        View._Open_Code()
        _Later(_Editor)
    def _Editor():
        _Wheel(View._Code._Editor)
        _Later(_Code)
    def _Code():
        assert View._Code_Size==16 and View._Code._Font_Size==16,View._Code_Size
        assert View._Document==Before
        View._Code.Set(View._Code.Get()+"\n# recovery\n")
        View._Backup(False)
        assert Read_Project(View._Recovery)["code"].endswith("# recovery\n")
        View._Save()
        assert Read_Project(View._Path)["code"].endswith("# recovery\n")
        View._Start_Terminal()
        View._Terminal_Send("echo GLUONIX_TERMINAL_TEST")
        _Later(_Check)
    def _Check():
        # A Windows shell may write its prompt immediately before piped command output.
        Received = any(Line.rsplit(">",1)[-1]=="GLUONIX_TERMINAL_TEST" for Line in View._Terminal_Lines)
        if not Received and time.monotonic()<End:
            return _Later(_Check)
        assert Received,View._Terminal_Lines
        View._Stop_Terminal()
        View._Close_Groups()
        Tool = View._Add_Group("Help")
        View._Move_Group(Tool,"Hide")
        View._Reveal(Tool)
        assert Tool._Tool._Widget
        View._Move_Group(Tool,"Dock")
        assert not Tool._Auto_Hide
        View._Close_Groups()
        assert not Root._Error,Root._Error
        Passed.append(True)
        print("PASS native Ctrl+wheel, recovery, save, host terminal and auto-hide")
        _Done()
    _Later(_Start)

Temporary = Source_Root/"Temp"
Temporary.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=Temporary) as Folder:
    File = Path(Folder)/"Water/Main.py"
    Save_Project(Create_Project(True),File)
    Designer.Launch("TK",Path(Folder),File_Path=File,Browser=False,On_Build=_Test)
sys.exit(0 if Passed else 1)
