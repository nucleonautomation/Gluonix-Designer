"""Native regression and browser fixture for editable fields, keyboards and actions."""

import sys
import traceback
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import UI

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode,Width=1050,Height=790,Use_Client_Area=True,Port=0,IP="127.0.0.1",HTTPS=False,Error_Log=False,
              Background="#F1F4FA",Title="Input controls")
Passed = []

def _Build():
    Widgets = {}
    def _Add(Kind, Left, Top, Width, Height, **Options):
        Item = getattr(UI,Kind)(Root,Left=Left,Top=Top,Width=Width,Height=Height,**Options).Create()
        Widgets[Kind] = Item
        Item.Bind(On_Change=lambda Event:print("CHANGE",Kind,str(Event.value)[-28:],flush=True))
        return Item
    Bar = _Add("Toolbar",16,12,560,44,Choices="+ New, Open, |, Save")
    Path_View = _Add("Breadcrumb",588,12,446,44)
    Num = _Add("Number",16,70,166,40,Minimum=-10,Maximum=10,Precision=2,Increment=0.25)
    Combo = _Add("Combo_Box",194,70,180,40)
    Mask = _Add("Masked_Entry",386,70,190,40)
    Font = _Add("Font_Picker",588,70,253,40)
    Light = _Add("LED",853,70,181,40)
    Labels = _Add("Tags",16,122,296,112,Value="Blue, Red")
    Grid = _Add("Property_Grid",588,122,446,270)
    Entry = _Add("Entry",324,122,252,40,Value="beforeafter",Keyboard="Full",Align="left")
    Text = _Add("Text",324,174,252,124,Value="beforeafter",Align="left")
    Code = _Add("Code",16,310,560,160,Value="beforeafter",Language="Python",Keyboard="Full")
    Board = _Add("Keyboard",16,486,690,238)
    Pad = _Add("Number_Pad",718,486,316,238)
    Status = _Add("Status_Bar",16,740,1018,36)
    def _Test():
        try:
            Calls = []
            Bar.Separator().Add("Copy",lambda:Calls.append(True),"▣")
            Bar.Invoke(5)
            assert Calls==[True]
            Path_View._Choose(1)
            assert Path_View.Get()==["Home","Projects"]
            Status.Section(1,"Running")
            assert Status.Section(1)=="Running"
            Light.Set("Busy")
            assert Light.Get()=="Busy"
            Mask.Set("12z34567890")
            assert Mask.Valid() and Mask.Get()=="123-456-7890"
            Combo.Set("Test")
            assert Combo.Search("ap")==["Apple","Apricot"]
            Popup = Combo.Open(Query="man")
            Popup._Panel._Choose(0)
            assert Combo.Get()=="Mango"
            Labels.Add("Green").Remove("Blue")
            assert Labels.Get()==["Red","Green"]
            Grid.Edit("Layout.Width","413")
            assert Grid.Get("Layout.Width")==413
            Grid._Editor.Set("bad")
            assert not Grid.Commit() and Grid.Get("Layout.Width")==413
            Grid._Choose(("Property","General.Visible"))
            assert Grid.Get("General.Visible") is False
            Options = Font.Open()._Panel
            Options._Choose(("Family","Georgia"))
            Options._Choose("More")
            Options._Choose("Bold")
            assert Options._Sample.Config_Get("Font_Family")["Font_Family"]=="Georgia"
            Options._Choose("Apply")
            assert Font.Get()==dict(Font_Family="Georgia",Font_Size=15,Font_Weight="bold")
            assert Num.Step()==0.25 and Num.Step(100)==10
            Pad.Attach(Num)
            Pad.Take_Focus()
            for Key in ("Clear","−","1",".","5","Done"):
                assert Pad.Press(Key)
            assert Num.Get()==-1.5,Num.Get()
            for Field, Input in ((Entry,Entry._Input),(Text,Text._Textarea),(Code,Code._Editor)):
                Original = "before"+"\nsecond line"*(0 if Field is Entry else 350)+"after"
                Field.Set(Original)
                Input.SetFocus()
                Root.Widget().native.update()
                Input.SetSelection(len(Original)-5,len(Original))
                Popup = Field.Open_Keyboard()
                Root.Widget().native.update()
                Panel = Popup._Panel
                assert Panel.Widget().HasFocus(),Field._Type
                assert Panel.Press("z")
                assert Field.Get()==Original[:-5]+"z",Field.Get()[-20:]
                Panel.Press("Done")
                Root.Widget().native.update()
                assert Input.HasFocus()
                if Field is not Entry:
                    Field.Undo()
                    assert Field.Get()==Original
                Board.Attach(Field)
                Board.Take_Focus()
                Input.SetSelection(0,6)
                Board.Press("Shift")
                Board.Press("Q")
                assert Field.Get().startswith("Q")
                Board.Press("Done")
            for Field in (Num,Mask,Combo,Labels,Grid):
                Popup = Field.Open_Keyboard(Numeric=True)
                assert Popup._Panel._Entry is Field._Editor
                Popup._Panel.Press("Done")
            Num._Editor._Input.SetFocus()
            Root.Widget().native.update()
            Pad.Attach()
            Pad.Take_Focus()
            for Key in ("Clear","4"):
                assert Pad.Press(Key)
            Num.Config(Width=178)
            assert Num._Editor.Get()=="4","Resizing replaced the number draft"
            Text._Textarea.SetFocus()
            Root.Widget().native.update()
            assert Num.Get()==4,Num.Get()
            assert not Root._Error, Root._Error
            Passed.append(True)
            print("PASS TK controls and focus")
        except Exception:
            traceback.print_exc()
        finally:
            Root.Close()
            Root._App.ExitMainLoop()
    if Mode=="TK":
        Root.After(600,_Test)
    else:
        print("READY",flush=True)

Root.Page(_Build)
if Mode=="TK":
    Root.Start()
    assert Passed
else:
    Server=Root.Serve()
    print(Server.url,flush=True)
    Server.join()
