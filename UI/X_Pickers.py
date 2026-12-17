"""Shared value fields and a single anchored popup per window."""

import datetime
from .X_Base import _Event, _Maybe_Call
from .X_Platform import Toolkit
from .X_Picker_Values import Require_Value, Popup_Box
from .X_Picker_Panel import Picker_Panel
from .X_Workbench import Surface

class Picker_Window:
    def __init__(self, GUI, Kind, Target, Function, Value, Left, Top, Format_24, Width, Colors, Panel=Picker_Panel, Height=None):
        self._GUI, self._Kind, self._Target = GUI, Kind, Target
        self._Standard = Panel is Picker_Panel
        self._Value, self._Function = Require_Value(Kind, Value) if self._Standard else Value, Function
        self._Format_24 = Format_24
        self._Anchor = GUI._Picker_Target_Widget(Target)
        self._Root = Toolkit.GetTopLevelParent(self._Anchor)
        self._Left, self._Top = Left, Top
        self._Width = max(200,min(500,int(Width))) if self._Standard else max(1,int(Width))
        self._Height = max(1,int(Height)) if Height else round(self._Width*340/320)
        self._Bindings = []
        self._Box = self._Position()
        Previous = getattr(self._Root, "_Active_Picker", None)
        if Previous:
            Previous.Close()
        self._Root._Active_Picker = self
        self._Window = Toolkit.PopupWindow(self._Root, Toolkit.BORDER_NONE)
        try:
            self._Window.SetClientSize(self._Box[2:])
            self._Window.SetPosition(self._Box[:2])
            self._Panel = Panel(self._Window, self, Left=0, Top=0, Width=self._Box[2], Height=self._Box[3],
                                       Mode="Place", **Colors).Create()
            self._Window.Show(True)
            self._Window.Raise()
            self._Listen(self._Root, Toolkit.EVT_CHAR_HOOK, self._Key)
            self._Listen(self._Window, Toolkit.EVT_CHAR_HOOK, self._Key)
            self._Listen(self._Anchor, Toolkit.EVT_WINDOW_DESTROY, self._Destroyed)
            self._Outside(self._Root)
            self._Timer = self._GUI.After(120, self._Follow)
        except Exception:
            self.Close()
            raise

    def _Position(self):
        Rect = self._Anchor.GetScreenRect()
        X = Rect.x+Rect.width//2 if self._Left is None else int(self._Left)
        Y = Rect.y+Rect.height//2 if self._Top is None else int(self._Top)
        Index = Toolkit.Display.GetFromPoint(Toolkit.Point(X,Y))
        if Index == Toolkit.NOT_FOUND:
            Index = Toolkit.Display.GetFromWindow(self._Anchor)
        View = Toolkit.Display(max(0,Index)).GetClientArea()
        Bounds = View.x, View.y, View.width, View.height
        Anchor = Rect.x, Rect.y, Rect.width, Rect.height
        if self._Target is None:
            Anchor = Rect.x+(Rect.width-self._Width)//2, Rect.y+(Rect.height-self._Height)//2, 0, 0
        # Keep the rest of a compact form usable while typing in one of its fields.
        if self._Kind=="Keyboard" and self._Root is not self._GUI.Widget() and self._Top is None:
            Form = self._Root.GetScreenRect()
            if Form.height+self._Height+5<=View.height:
                Anchor = Form.x+(Form.width-self._Width)//2,Form.y,Form.width,Form.height
        Size = self._Width,self._Height
        Box = Popup_Box(Bounds,Anchor,Size,self._Left,self._Top)
        if self._Kind=="Keyboard" and self._Top is None and getattr(self._Target,"_Keyboard_Kind","") in ("Text","Code"):
            if Box[1]<Rect.y+Rect.height and Box[1]+Box[3]>Rect.y:
                from .X_Keyboard import Caret_Anchor
                Line = Caret_Anchor(self._Target)
                if Line and Line[1]<Box[1]+Box[3] and Line[1]+Line[3]>Box[1]:
                    Box = Popup_Box(Bounds,Line,Size,self._Left)
        return Box

    def _Follow(self):
        if self._Window is None:
            return
        if not self._Anchor or self._Anchor.IsBeingDeleted() or not self._Anchor.IsShownOnScreen():
            self.Close()
            return
        Box = self._Position()
        if Box != self._Box:
            self._Window.SetPosition(Box[:2])
            if Box[2:] != self._Box[2:]:
                self._Window.SetClientSize(Box[2:])
                self._Panel.Config(Width=Box[2], Height=Box[3])
            self._Box = Box
        self._Timer = self._GUI.After(120, self._Follow)

    def _Listen(self, Widget, Kind, Handler):
        Widget.Bind(Kind, Handler)
        self._Bindings.append((Widget,Kind,Handler))

    def _Outside(self, Widget):
        if Widget is self._Window:
            return
        for Kind in (Toolkit.EVT_LEFT_DOWN, Toolkit.EVT_RIGHT_DOWN):
            self._Listen(Widget, Kind, self._Dismiss)
        for Child in Widget.GetChildren():
            self._Outside(Child)

    def _Dismiss(self, Event):
        Event.Skip()
        if self._Window is not None:
            self.Close()

    def _Destroyed(self, Event):
        Event.Skip()
        if Event.GetEventObject() is self._Anchor:
            self.Close()

    def _Key(self, Event):
        Key = Event.GetKeyCode()
        if Key == Toolkit.WXK_ESCAPE:
            if self._Kind=="Keyboard":
                self._Panel.Press("Done")
            else:
                self.Close()
        elif not self._Standard and hasattr(self._Panel,"Popup_Key"):
            self._Panel.Popup_Key(Event)
        elif Key in (Toolkit.WXK_RETURN, Toolkit.WXK_NUMPAD_ENTER):
            self._Panel._Choose("Apply")
        else:
            Event.Skip()

    def Commit(self, Value):
        if self._Window is None:
            return
        if self._Standard:
            Value = Require_Value(self._Kind, Value)
        self.Close()
        if self._Function:
            _Maybe_Call(self._Function, _Event(self._Target,Value=Value,Args={"Value":Value,"value":Value}))

    def Close(self):
        Window, self._Window = self._Window, None
        if Window is None:
            return
        if getattr(self, "_Timer", None):
            self._GUI.After_Cancel(self._Timer)
            self._Timer = None
        if getattr(self._Root, "_Active_Picker", None) is self:
            self._Root._Active_Picker = None
        for Widget, Kind, Handler in self._Bindings:
            if Widget and not Widget.IsBeingDeleted():
                Widget.Unbind(Kind, handler=Handler)
        self._Bindings.clear()
        if getattr(self._Target, "_Popup", None) is self:
            self._Target._Popup = None
        if Window and not Window.IsBeingDeleted():
            self._Destroy(Window)

    def _Destroy(self, Window):
        if Window and not Window.IsBeingDeleted():
            if hasattr(self, "_Panel"):
                self._Panel.Delete()
            Window.Destroy()

class _Field(Surface):
    _Config_Default = dict(Surface._Config_Default, Disable=False, Value="", Width=204, Height=38, Border_Color="#CAD1E0",
                           Border_Size=1, Border_Radius=7, Placeholder="Choose a value", Format_24=True)

    def __init__(self, Main, **Options):
        self._Popup = None
        super().__init__(Main, **Options)

    def Config(self, **Options):
        if "Value" in Options:
            Options["Value"] = Require_Value(self._Type,Options["Value"])
        return super().Config(**Options)

    def _Arrange(self):
        self._Widget.Refresh(False)

    def _Paint(self, Width, Height):
        self._Headers = {"Open":(0,0,Width,Height)}
        Center = Height//2
        Stroke = self._Accent if self._Hover_Key else self._Border_Color
        self._Drawing.rounded_rectangle((0,0,Width-1,Height-1),self._Border_Radius,outline=Stroke,width=self._Border_Size)
        Text = self._Value or self._Placeholder
        if self._Value and not self._Format_24 and self._Type in ("Time_Picker","Date_Time_Picker"):
            Clock = datetime.time.fromisoformat(self._Value[-5:])
            Text = self._Value[:-5]+Clock.strftime("%I:%M %p")
        X = 12
        if Width>=70 and Height>=22:
            X = 38
            if self._Type == "Color_Picker":
                self._Box((11,Center-9,18,18),self._Border_Color,5)
                self._Box((12,Center-8,16,16),self._Value or self._Surface_Color,4)
            elif self._Type == "Time_Picker":
                self._Drawing.ellipse((11,Center-8,27,Center+8),outline=self._Accent,width=2)
                self._Drawing.line((19,Center-5,19,Center,23,Center+2),fill=self._Accent,width=2)
            else:
                self._Drawing.rounded_rectangle((11,Center-7,27,Center+8),3,outline=self._Accent,width=2)
                self._Box((11,Center-3,16,2),self._Accent)
                for Left in (15,22):
                    self._Box((Left,Center-9,2,5),self._Accent)
        Color = self._GUI._Picker_Readable_Foreground(self._Background,self._Foreground) if self._Value else self._Muted
        self._Text(X,Center,Text,max(0,Width-X-27),Color)
        if Width>36:
            self._Drawing.line((Width-21,Center-2,Width-16,Center+3,Width-11,Center-2),fill=self._Muted,width=2)

    def _Choose(self, Key):
        if not self._Disable:
            self.Open()

    def _Key(self, Event):
        if Event.event.GetKeyCode() in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER,32):
            self.Open()
        else:
            Event.event.Skip()

    def Get(self):
        return self._Value

    def Set(self, Value):
        self.Config(Value=Value)
        return self

    def Clear(self):
        return self.Set("")

    def Open(self, Left=None, Top=None):
        """Open beside the field or at absolute screen or browser viewport coordinates."""
        if not self._Widget or self._Disable or self._Design_Mode:
            return False
        Colors = self.Config_Get("Background","Foreground","Accent","Muted","Highlight","Surface_Color","Border_Color")
        if self._GUI._Picker_Luminance(self._Background)<0.5:
            for Key, Dark in (("Surface_Color","#202D44"),("Highlight","#30426A"),("Muted","#A5B3D0"),("Border_Color","#43516D")):
                if Colors[Key]==self._Config_Default[Key]:
                    Colors[Key] = Dark
        Colors["Foreground"] = self._GUI._Picker_Readable_Foreground(self._Background,self._Foreground)
        self._Popup = self._GUI.Pick(self._Type, self, self._Commit, self.Get(), Left, Top, self._Format_24, **Colors)
        return self._Popup

    def _Commit(self, Event):
        self._Popup = None
        Before = self.Get()
        self.Set(Event.value)
        if Before != self.Get():
            self._Changed("Choose", self.Get())

    def Close(self):
        if self._Popup:
            self._Popup.Close()
            self._Popup = None

    def Hide(self):
        self.Close()
        return super().Hide()

    def Delete(self):
        self.Close()
        return super().Delete()

class Color_Picker(_Field):
    _Config_Default = dict(_Field._Config_Default, Placeholder="Choose a color")

class Date_Picker(_Field):
    _Config_Default = dict(_Field._Config_Default, Placeholder="Choose a date")

class Time_Picker(_Field):
    _Config_Default = dict(_Field._Config_Default, Placeholder="Choose a time")

class Date_Time_Picker(_Field):
    _Config_Default = dict(_Field._Config_Default, Width=244, Placeholder="Choose date and time")
