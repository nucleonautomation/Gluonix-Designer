"""Run native layout checks or serve the same five controls for the browser test."""

import sys
import traceback
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
import UI

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode, Width=1020, Height=670, Title="Shared layout tools", Use_Client_Area=True,
              IP="127.0.0.1",Port=0,HTTPS=False,Background="#E9EDF6",Error_Log=False)
Passed = []

def _Build():
    try:
        Split = UI.Splitter(Root,Left=20,Top=20,Width=480,Height=162,Split=200,Divider_Size=10,Minimum=80).Create()
        Dock = UI.Dock(Root,Left=520,Top=20,Width=480,Height=162,Split=145,Divider_Size=14).Create()
        Tabs = UI.Tabs(Root,Left=20,Top=202,Width=480,Height=195,Choices="Overview, Reports, Notes").Create()
        Sections = UI.Accordion(Root,Left=20,Top=417,Width=480,Height=230,Choices="Details, History, Settings").Create()
        Palette = UI.Command_Palette(Root,Left=520,Top=202,Width=480,Height=445,Title="Project commands").Create()
        Palette.Set_Commands([("Open project","Ctrl+P",None),("Save changes","Ctrl+S",lambda:print("SAVED")),
                              ("Switch theme","Appearance",None),("Compare screens","Designer",None)])
        for Control, Labels in [(Split,["First pane","Second pane"]),(Dock,["Side panel","Main view"]),
                                (Tabs,Tabs.Panes()),(Sections,Sections.Panes())]:
            for Key, Text in zip(Control.Panes(),Labels):
                UI.Label(Control.Pane(Key),Left=14,Top=16,Width="80%",Height=30,Align="left",Value=Text,
                         Foreground="#36436B",Font_Size=15,Font_Weight="bold").Create()
        Entry = UI.Entry(Tabs.Pane("Reports"),Left=14,Top=58,Width=260,Height=36,Value="Kept across switches").Create()
        for Item in (Split,Dock,Tabs,Sections,Palette):
            Item.Bind(On_Change=lambda Event:print(Event.sender._Type, Event.action, Event.value,flush=True))
        print("READY", Root._Error,flush=True)
        if Mode=="TK":
            def _Exercise():
                try:
                    assert Split.Get()==200 and Dock.Get()==145
                    def _Pointer(Control, X, Y, End=None):
                        Window = Control.Widget().native
                        Window.event_generate("<ButtonPress-1>",x=X,y=Y)
                        Window.event_generate("<ButtonRelease-1>",x=End if End is not None else X,y=Y)
                    _Pointer(Tabs,155,16)
                    assert Tabs.Get()=="Reports"
                    _Pointer(Tabs,155,16,48)
                    assert Tabs.Panes()[0]=="Reports"
                    Tabs.Reorder("Reports",1)
                    _Pointer(Sections,120,210)
                    assert Sections.Expanded()==["Settings"]
                    Sections.Select("Details")
                    _Pointer(Dock,152,70)
                    assert Dock.Is_Collapsed()
                    _Pointer(Dock,7,70)
                    assert not Dock.Is_Collapsed()
                    _Pointer(Palette,84,158)
                    assert Palette.Get()=="Save changes"
                    Split.Set("60%")
                    assert Split.Get()==282
                    Split.Config(Orientation="Vertical",Split=3)
                    assert Split.Get()==80
                    Split.Config(Orientation="Horizontal",Split=200)
                    Dock.Collapse()
                    assert Dock.Is_Collapsed() and Dock.Get()==0
                    for Side in ("Right","Top","Bottom","Left"):
                        Dock.Dock_To(Side)
                        Dock.Expand()
                        assert Dock.Get()>0
                    Tabs.Select("Reports")
                    Page = Tabs.Pane("Reports")
                    Tabs.Reorder("Reports",0)
                    Tabs.Select("Overview")
                    Tabs.Select("Reports")
                    assert Tabs.Pane("Reports") is Page and Entry.Get()=="Kept across switches"
                    Tabs.Close("Reports")
                    assert Tabs.Get()=="Overview" and Entry._Widget is None
                    Tabs.Add("Another")
                    assert Tabs.Panes()==["Overview","Notes","Another"]
                    Sections.Toggle("History")
                    assert Sections.Expanded()==["History"]
                    Sections.Config(Multiple=True)
                    Sections.Toggle("Settings")
                    assert Sections.Expanded()==["History","Settings"]
                    assert Palette.Search("changes save")==["Save changes"]
                    assert Palette.Choose() and Palette.Get()=="Save changes"
                    assert Palette.Search("nothing")==[] and not Palette.Choose()
                    assert not Root._Error, Root._Error
                    Passed.append(True)
                    print("PASS native shared containers")
                except Exception:
                    traceback.print_exc()
                finally:
                    Root.Close()
                    Root._App.ExitMainLoop()
            Root.After(500,_Exercise)
    except Exception:
        traceback.print_exc()
        print(Root._Error)
        if Mode=="TK":
            Root.After(200,Root.Close)

Root.Page(_Build)
if Mode=="TK":
    Root.Start()
    assert Passed
else:
    Server = Root.Serve()
    print(Server.url,flush=True)
    Server.join()
