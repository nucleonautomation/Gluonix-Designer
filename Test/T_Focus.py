"""Focus must follow the user's latest action, including on editor padding."""

import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import UI

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode, Width=560, Height=410, Use_Client_Area=True, Port=0, IP="127.0.0.1",
              HTTPS=False, Error_Log=False, Title="Editor focus")
Passed = []

def _Build():
    Entry = UI.Entry(Root, Left=20, Top=20, Width=330, Height=50, Value="alpha", Align="left").Create()
    Text = UI.Text(Root, Left=20, Top=90, Width=330, Height=120, Text_Margin=12, Value="bravo").Create()
    Code = UI.Code(Root, Left=20, Top=230, Width=330, Height=140, Code_Margin=12, Value="delta").Create()
    Fields = [Entry, Text, Code]
    def _Select():
        Entry.Focus()
        Entry._Input.SetSelection(0, 3)
    def _Switch(Index):
        Fields[Index].Focus()
        Fields[(Index+1)%3]._Input_Target().SetFocus()
    def _Button(Top, Label, Action):
        Button = UI.Button(Root, Left=365, Top=Top, Width=180, Height=42, Value=Label).Create()
        Button.Bind(On_Click=lambda Event:Action())
    _Button(20, "Select", _Select)
    for Index in range(3):
        _Button(80+60*Index, "From "+Fields[Index]._Type, lambda Value=Index:_Switch(Value))
    if Mode == "WB":
        print("READY", flush=True)
        return
    Window = Root.Widget().native
    def _Click(Widget):
        Widget.native.event_generate("<ButtonPress-1>", x=3, y=3)
        Widget.native.event_generate("<ButtonRelease-1>", x=3, y=3)
        Window.update()
    def _Check(Field):
        Input = Field._Input_Target()
        assert Input.HasFocus(), (Field._Type, Window.focus_get())
        assert Root.Focus_Check(Field), (Field._Type, Root.Focus_Get())
        Before = Field.Get()
        Input.native.event_generate("<KeyPress-x>")
        Input.native.event_generate("<KeyRelease-x>")
        Window.update()
        assert Before != Field.Get(), (Field._Type, Before)
    def _Steps():
        Window.focus_force()
        Window.update()
        Fresh = UI.Entry(Root, Left=365, Top=310, Width=170, Height=42).Create()
        Fresh.Focus()
        yield
        _Check(Fresh)
        Fresh.Delete()
        _Select()
        yield
        assert Entry._Input.GetSelection() == (0,3), Entry._Input.GetSelection()
        for Index in range(3):
            _Switch(Index)
            yield
            _Check(Fields[(Index+1)%3])
        # Repeated outside dismissal used to strand all subsequent typing on Windows.
        for Index, Field in enumerate(Fields):
            Popup = Field.Open_Keyboard()
            Window.update()
            assert Popup._Panel.Widget().HasFocus()
            Other = Fields[(Index+1)%3]
            _Click(Other._Input_Target())
            assert Popup._Window is None
            _Check(Other)
            _Click(Field._Input_Target())
            _Check(Field)
        Popup = Entry.Open_Keyboard()
        Window.update()
        Popup._Panel.Press("Done")
        Window.update()
        _Check(Entry)
        for Field in Fields:
            _Click(Field._Frame)
            _Check(Field)
            if Field is not Entry:
                _Click(Entry._Input)
                _Check(Entry)
                _Click(Field._Content)
                _Check(Field)
        for Field in Fields:
            _Click(Field._Input_Target())
            _Check(Field)
        from UI.X_Platform import Toolkit
        Popup = Toolkit.PopupWindow(Root.Widget())
        Popup.SetClientSize((100, 80))
        Popup.Show()
        Window.update()
        Popup.SetFocus()
        Window.update()
        assert Popup.IsActive()
        Popup.Hide()
        Window.update()
        _Click(Text._Textarea)
        _Check(Text)
        Popup.Show()
        Window.update()
        Code.Focus()
        Window.update()
        Popup.Destroy()
        Window.update()
        _Check(Code)
        Entry.Config(Disable=True)
        _Click(Entry._Frame)
        assert not Entry.Focus()
        assert not Entry._Input.HasFocus()
        Entry.Config(Disable=False)
        _Click(Entry._Input)
        _Check(Entry)
        assert not Root._Error, Root._Error
    Steps = _Steps()
    def _Next():
        try:
            next(Steps)
            Root.After(110, _Next)
            return
        except StopIteration:
            print("PASS TK focus, selection, editor padding and typing")
            Passed.append(True)
        except Exception:
            traceback.print_exc()
        Root.Close()
        Root._App.ExitMainLoop()
    Root.After(430, _Next)

Root.Page(_Build)
if Mode == "TK":
    Root.Start()
    assert Passed
else:
    Server = Root.Serve()
    print(Server.url, flush=True)
    Server.join()
