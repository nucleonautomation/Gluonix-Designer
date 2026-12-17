"""Exercise Explorer in a temporary root and Network with an offline adapter."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
import traceback
from unittest.mock import patch

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
from T_Launches import Client
import UI

Mode = sys.argv[1]
Done = Event()
Passed = []

def _Files():
    Images = Folder/"Images"
    Images.mkdir()
    Photo = Images/"Readme.txt"
    Photo.write_text("Example",encoding="utf-8")
    Files = UI.Explorer(Root,Root=str(Folder),Root_Locked=True,Path=str(Folder),Allow_System_Open=False).Create()
    assert Files and Files.Show(Path=str(Folder)) and Files.Widget(),Root._Error
    assert Files.Open(str(Images)) and Path(Files.Path())==Images
    assert len(Files._Items)==1,Files._Items
    Files.Set_View("Tiles").Set_Sort("Name",True)
    Files._Select_Path(str(Photo))
    assert Files.Selection()==[str(Photo)] and Files.Get()==str(Photo),Files.Selection()
    (Images/"Extra.txt").touch()
    Files.Refresh().Set_View("List")
    assert len(Files._Items)==2
    assert not Files.Open(str(Folder.parent)) and Path(Files.Path())==Images
    assert Files.Open(str(Folder)) and not Files.Selection()
    Files.Hide().Show()
    Files.Delete()
    assert not Root._Error,Root._Error
    print("PASS",Mode,"Explorer navigation, selection, refresh, views and root restriction")

def _Network():
    Example = {"Id":"Test","Name":"Example","System":"Windows","Status":"Up","Addresses":[]}
    with patch.object(UI.Network,"_Load_Adapters",return_value=[Example]):
        Panel = UI.Network(Root,Dry_Run=True,Show_Dry_Run=True,Threaded=False).Create()
        assert Panel and Panel.Show() and Panel.Widget(),Root._Error
        assert Panel.Get()==Example and Panel.Adapters()==[Example],Root._Error
        Panel.Set_Form(Ip="192.0.2.8",Prefix=24,Gateway="192.0.2.1")
        assert "192.0.2.8" in str(Panel.Preview_Static()),Root._Error
        assert "dhcp" in str(Panel.Preview_DHCP()).lower()
        Panel.Set_Add_Form(Ip="192.0.2.9",Prefix=24)
        assert "192.0.2.9" in str(Panel.Preview_Add_Address())
        Panel.Refresh().Hide().Show()
        Panel.Delete()
        assert not Root._Error,Root._Error
        print("PASS",Mode,"Network simulated adapter, refresh and dry-run previews")

def _Build():
    def _Run():
        try:
            _Files()
            _Network()
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Done.set()
            if Mode=="TK":
                Root.Close()
                Root._App.ExitMainLoop()
    Root.After(300,_Run)

Temporary = Source_Root/"Temp"
Temporary.mkdir(exist_ok=True)
with TemporaryDirectory(dir=Temporary) as Work:
    Folder = Path(Work)
    Options = {"Explorer_Root":str(Folder)} if Mode=="WB" else {}
    Root = UI.GUI(Base=Mode,Width=1300,Height=850,IP="127.0.0.1",Port=0,HTTPS=False,Error_Log=False,**Options)
    Root.Page(_Build)
    if Mode=="TK":
        Root.Start()
    else:
        Server = Root.Serve()
        try:
            with Client(Server.url):
                assert Done.wait(25)
        finally:
            Server.stop()
    assert Passed
