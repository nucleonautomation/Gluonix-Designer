"""Loopback fixture for T_UI_Clients.cjs. No process starts in the terminal view."""

from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import UI

Root = UI.GUI(Base="WB",Theme_Mode="Auto",IP="127.0.0.1",Port=0,HTTPS=False,Width="100%",Height="100%")

def _Build():
    UI.Entry(Root,Left=20,Top=10,Width=230,Height=35,Value="fixed",Background="#AABBCC").Create()
    UI.Entry(Root,Left=260,Top=10,Width=230,Height=35,Value="palette",Theme_Tokens={"Background":"Primary"}).Create()
    UI.Code(Root,Left=20,Top=65,Width=500,Height=240,Editing_Aids=True,Wrap_Lines=True,Value="print('🌱')").Create()
    UI.Table(Root,Left=20,Top=315,Width=460,Height=190,Columns=4,Rows=20,Cell_Text_Mode="Ellipsis").Create().Set("example"*50)
    View = UI.Terminal(Root,Left=20,Top=520,Width=600,Height=120).Create()
    View.Bind(On_Key=lambda Event:print('key',Event.event.GetKeyCode()),On_Mouse_Wheel=lambda Event:print("wheel",Event.event.GetWheelRotation()))

Root.Page(_Build)
Host = Root.Serve()
print(Host.url)
try:
    input()
finally:
    Host.stop()
