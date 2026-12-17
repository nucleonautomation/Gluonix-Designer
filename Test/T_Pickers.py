"""Native picker interactions and a web fixture for real pointer events."""

import sys
import traceback
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import UI
from UI.X_Picker_Values import Pickers, Popup_Box

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode, Width=800, Height=540, Title="Choose a value", Use_Client_Area=True,
              IP="127.0.0.1", Port=0, HTTPS=False, Background="#EDEFF7", Error_Log=False)
Passed = []
Values = ["#3253AF","2024-02-28","23:59","2024-02-28 09:05"]

def _Build():
    Fields, Changes = [], []
    def _Change(Event):
        Changes.append(Event.value)
        print("CHANGE",Event.value,flush=True)
    for Index, Kind in enumerate(Pickers):
        Field = getattr(UI,Kind)(Root,Left=532 if Index%2 else 24,Top=478 if Index>=2 else 20,
                                 Width=244,Height=40,Value=Values[Index],Format_24=False).Create()
        Field.Bind(On_Change=_Change)
        Fields.append(Field)
    def _Check():
        try:
            for Area in [(0,0,320,200),(-1920,-450,1920,1080),(0,0,1366,740)]:
                X,Y,W,H = Area
                for A,B in [(X,Y),(X+W-1,Y+H-1),(-4000,-3000),(0,0)]:
                    L,T,Width,Height = Popup_Box(Area,(A,B,5,4),(320,340))
                    assert X<=L<=X+W-Width and Y<=T<=Y+H-Height
            Color, Date, Time, Both = Fields
            First = Color.Open(Left=45,Top=70)
            assert First._Box[:2] == (45,70), First._Box
            Second = Date.Open()
            assert First._Window is None
            Second._Panel._Choose(("Day",29))
            Second._Panel._Choose("Apply")
            assert Date.Get()=="2024-02-29"
            Panel = Time.Open()._Panel
            Panel._Choose(("Step",1))
            Panel._Choose("Apply")
            assert Time.Get()=="00:00"
            Panel = Both.Open()._Panel
            Panel._Choose(("Day",29))
            Panel._Choose("Apply")
            Panel._Choose(("Period",1))
            Panel._Choose("Apply")
            assert Both.Get()=="2024-02-29 21:05"
            Panel = Color.Open()._Panel
            Panel._Hex_Field.Set("bad")
            Panel._Choose("Apply")
            assert Color.Get()==Values[0]
            Panel._Hex_Field.Set("#00aa11")
            Panel._Choose("Apply")
            assert Color.Get()=="#00AA11"
            Date.Open()._Panel._Choose("Cancel")
            assert len(Changes)==4
            Color.Clear()
            assert not Color.Get() and len(Changes)==4
            Color.Config(Background="#13192C",Foreground="#F4F6FF")
            Dark = Color.Open()
            assert Dark._Panel._Surface_Color=="#202D44"
            Color.Delete()
            assert Dark._Window is None
            assert not Root._Error, Root._Error
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    if Mode=="TK":
        Root.After(400,_Check)
    else:
        def _Report():
            Active = getattr(Fields[0].Widget().GetTopLevelParent(),"_Active_Picker",None)
            Box = Active._Box if Active else None
            if Box!=getattr(_Report,"_Last",None):
                print("BOX",Box,flush=True)
                _Report._Last = Box
            Root.After(100,_Report)
        Root.After(200,_Report)
        print("READY",flush=True)

Root.Page(_Build)
if Mode=="TK":
    Root.Start()
    assert Passed
else:
    Server = Root.Serve()
    print(Server.url,flush=True)
    Server.join()
