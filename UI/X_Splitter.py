"""Two-pane splitter and collapsible edge dock."""

from .X_Platform import Toolkit
from .X_Workbench import Container

class Splitter(Container):
    _Config_Default = dict(Container._Config_Default, Orientation="Horizontal", Split="50%", Minimum=36,
                           Other_Minimum=36, Divider_Size=7, Divider_Only=False, Reverse=False)

    def _Horizontal(self):
        if self._Type=="Dock":
            return self._Side in ("Left","Right")
        return self._Orientation=="Horizontal"

    def _Reversed(self):
        return self._Side in ("Right","Bottom") if self._Type=="Dock" else self._Reverse

    def _Arrange(self):
        super()._Arrange()
        if self._Divider_Only:
            Size = self._Widget.GetClientSize()
            self._Headers = {"Divider":(0,0,Size.width,Size.height)}

    def _Paint(self, Width, Height):
        Bar = self._Headers.get("Divider")
        if not Bar:
            return
        X,Y,W,H = Bar
        Highlight = self._Held or self._Hover_Key or getattr(self,"_Collapsed",False)
        self._Box(Bar,self._Highlight if Highlight else self._Surface_Color)
        Color = self._Accent if Highlight else self._Muted
        A,B = X+W//2,Y+H//2
        if self._Horizontal():
            self._Box((A-1,B-15,2,30),Color,1)
        else:
            self._Box((A-15,B-1,30,2),Color,1)
        if self._Type=="Dock":
            Sign = 1 if self._Reversed()!=self._Collapsed else -1
            Points = [(-2*Sign,-4),(2*Sign,0),(-2*Sign,4)]
            Points = [(A+I,B+J) if self._Horizontal() else (A+J,B+I) for I,J in Points]
            self._Box((A-5,B-6,11,13),self._Highlight if Highlight else self._Surface_Color)
            self._Drawing.line(Points,fill=Color,width=2)

    def Get(self):
        if self._Divider_Only:
            if str(self._Split).endswith("%"):
                Size = self._Widget.GetClientSize()
                return round((Size.width if self._Horizontal() else Size.height)*float(self._Split[:-1])/100)
            return int(self._Split)
        Key = "Panel" if self._Type=="Dock" else "First"
        return self._Boxes[Key][2 if self._Horizontal() else 3]

    def Set(self, Split):
        self.Config(Split=Split)
        self._Changed("Resize",self.Get())
        return self

    def _Motion(self, Event):
        super()._Motion(Event)
        Cursor = Toolkit.CURSOR_SIZEWE if self._Horizontal() else Toolkit.CURSOR_SIZENS
        self._Widget.SetCursor(Toolkit.Cursor(Cursor))

    def _Coordinate(self, Event):
        # Use event coordinates during capture. The global pointer can already be ahead.
        if self._Divider_Only:
            return Event.x_root if self._Horizontal() else Event.y_root
        return Event.x if self._Horizontal() else Event.y

    def _Press(self, Event):
        super()._Press(Event)
        if self._Held:
            self._Origin = self._Coordinate(Event)
            self._Initial = self.Get()
            self._Dragged = False
            self._Proposed = None

    def _Drag(self, Event):
        Distance = (self._Coordinate(Event)-self._Origin)*(-1 if self._Reversed() else 1)
        if abs(Distance)<3:
            if self._Dragged and getattr(self,"_Preview_Line",None):
                self._Proposed = self._Initial
                self._Preview_Line(None)
                return
            if not self._Dragged:
                return
        self._Dragged = True
        if getattr(self,"_Preview_Line",None):
            self._Proposed = self._Preview_Line(self._Initial+Distance)
            return
        if getattr(self,"_Collapsed",False):
            self._Collapsed = False
        self._Split = max(self._Minimum,self._Initial+Distance)
        self._Arrange()

    def _Release(self, Event):
        if not self._Held:
            return
        self._Drag(Event)
        self._Held = None
        if self._Widget.HasCapture():
            self._Widget.ReleaseMouse()
        self._Widget.Refresh(False)
        if getattr(self,"_Preview_Line",None):
            self._Preview_Line(None)
            if self._Proposed is not None:
                if self._Proposed!=self._Initial:
                    self._Changed("Resize",self._Proposed)
                return
        if self._Type=="Dock" and not self._Dragged:
            self.Toggle()
        elif self.Get()!=self._Initial:
            self._Split = self.Get()
            self._Changed("Resize",self._Split)

    def _Cancel_Line(self, Event=None):
        if self._Held and getattr(self,"_Preview_Line",None):
            self._Held = self._Proposed = None
            self._Preview_Line(None)
            if self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self._Widget.Refresh(False)

    def _Key(self, Event):
        Key = Event.event.GetKeyCode()
        if Key==Toolkit.WXK_ESCAPE:
            return self._Cancel_Line()
        if self._Type=="Dock" and Key in (Toolkit.WXK_RETURN,Toolkit.WXK_SPACE):
            self.Toggle()
            return
        Keys = (Toolkit.WXK_LEFT,Toolkit.WXK_RIGHT) if self._Horizontal() else (Toolkit.WXK_UP,Toolkit.WXK_DOWN)
        if Key in Keys:
            Step = 1 if Event.event.ShiftDown() else 10
            Delta = Step if (Key==Keys[1])!=self._Reversed() else -Step
            if getattr(self,"_Collapsed",False):
                self.Expand()
            else:
                self.Set(max(self._Minimum,self.Get()+Delta))
        else:
            Event.event.Skip()

class Dock(Splitter):
    _Config_Default = dict(Splitter._Config_Default,Side="Left",Collapsed=False,Divider_Size=13,Split="30%")

    def Collapse(self, Value=True):
        if self._Collapsed != bool(Value):
            self._Collapsed = bool(Value)
            self._Arrange()
            self._Changed("Collapse" if Value else "Expand",self.Get(),collapsed=self._Collapsed)
        return self

    def Expand(self):
        return self.Collapse(False)

    def Toggle(self):
        return self.Collapse(not self._Collapsed)

    def Is_Collapsed(self):
        return self._Collapsed

    def Dock_To(self, Side):
        self.Config(Side=Side)
        self._Changed("Dock",self.Get(),side=Side)
        return self
