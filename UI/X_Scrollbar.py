from .X_Platform import Toolkit as UI
from .X_Base import _Color, _Wheel_Amount

class _Painted_Thumb_Drag:
    def __init__(self, Panel, Geometry, Scroll):
        # Use the painted track's coordinates and consume only gestures that begin on its thumb.
        self._Panel = Panel
        self._Geometry = Geometry
        self._Scroll = Scroll
        self._Offset = None
        Panel.Bind(UI.EVT_LEFT_DOWN, self._Down)
        Panel.Bind(UI.EVT_LEFT_DCLICK, self._Down)
        Panel.Bind(UI.EVT_MOTION, self._Motion)
        Panel.Bind(UI.EVT_LEFT_UP, self._Up)
        Panel.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Lost)

    def _Down(self, Event):
        Geometry = self._Geometry()
        if Geometry and Geometry[1].Contains(Event.GetPosition()):
            self._Offset = Event.GetY() - Geometry[1].y
            self._Position = Event.GetY()
            if not self._Panel.HasCapture():
                self._Panel.CaptureMouse()
            return
        Event.Skip()

    def _Motion(self, Event):
        if self._Offset is None:
            Event.Skip()
            return
        if self._Position == Event.GetY():
            return
        self._Position = Event.GetY()
        Geometry = self._Geometry()
        if Geometry:
            Track, Thumb, Maximum = Geometry
            Travel = Track.height - Thumb.height
            if Travel > 0:
                Position = min(Travel, max(0, Event.GetY() - Track.y - self._Offset))
                self._Scroll(round(Maximum * Position / Travel))

    def _Up(self, Event):
        if self._Offset is None:
            Event.Skip()
            return
        self._Motion(Event)
        self._Offset = None
        if self._Panel.HasCapture():
            self._Panel.ReleaseMouse()

    def _Lost(self, Event):
        self._Offset = None
        Event.Skip()

class _Scrollbar(UI.Control):
    def __init__(self, Parent, Owner, Vertical=True):
        super().__init__(Parent, style=UI.BORDER_NONE | UI.WANTS_CHARS)
        self._Owner = Owner
        self._Vertical = Vertical
        self._Position = 0
        self._Thumb = 1
        self._Range = 1
        self._Page = 1
        self._Drag = None
        self._Hover = False
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.SetName('Vertical scrollbar' if Vertical else 'Horizontal scrollbar')
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_LEFT_DOWN, self._Down)
        self.Bind(UI.EVT_LEFT_DCLICK, self._Down)
        self.Bind(UI.EVT_LEFT_UP, self._Up)
        self.Bind(UI.EVT_MOTION, self._Motion)
        self.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Capture_Lost)
        self.Bind(UI.EVT_ENTER_WINDOW, self._Enter)
        self.Bind(UI.EVT_LEAVE_WINDOW, self._Leave)
        self.Bind(UI.EVT_MOUSEWHEEL, self._Wheel)
        self.Bind(UI.EVT_KEY_DOWN, self._Key)
        self.Bind(UI.EVT_SIZE, self._Resize)

    def SetScrollbar(self, Position, Thumb_Size, Range, Page_Size, Refresh=True):
        self._Thumb = max(1, int(Thumb_Size))
        self._Range = max(self._Thumb, int(Range))
        self._Page = max(1, int(Page_Size))
        self._Position = max(0, min(int(Position), self._Range - self._Thumb))
        if Refresh:
            self.Refresh(False)

    def GetThumbPosition(self):
        return self._Position

    def _Colors(self):
        # Match the owner's surface by default; explicit colors follow live Config updates.
        Track = _Color(getattr(self._Owner, '_Scrollbar_Track_Color', False) or self._Owner._Get_Background(), '#ffffff')
        Light = (Track.Red() * 299 + Track.Green() * 587 + Track.Blue() * 114) / 1000 >= 128
        Target = 0 if Light else 255
        Mix = 0.55 if self._Hover or self._Drag is not None else 0.38
        Default = UI.Colour(*(int(Value + (Target - Value) * Mix) for Value in (Track.Red(), Track.Green(), Track.Blue())))
        Color = getattr(self._Owner, '_Scrollbar_Hover_Color', False) if self._Hover or self._Drag is not None else False
        # Preserve the grid's native fallback without changing the exported configuration.
        if hasattr(self._Owner, '_Grid'):
            Default = '#000000'
        Thumb = _Color(Color or getattr(self._Owner, '_Scrollbar_Color', False) or Default, '#808080')
        return Track, Thumb

    def _Geometry(self):
        Size = self.GetClientSize()
        Length = max(1, Size.height if self._Vertical else Size.width)
        Thumb = min(Length, max(18, int(Length * self._Thumb / max(1, self._Range))))
        Travel = max(0, Length - Thumb)
        Start = int(Travel * self._Position / max(1, self._Range - self._Thumb))
        return Start, Thumb, Travel

    def _Paint(self, Event):
        DC = UI.AutoBufferedPaintDC(self)
        Track, Thumb = self._Colors()
        DC.SetBackground(UI.Brush(Track))
        DC.Clear()
        Start, Length, Travel = self._Geometry()
        Size = self.GetClientSize()
        DC.SetPen(UI.TRANSPARENT_PEN)
        DC.SetBrush(UI.Brush(Thumb))
        if self._Vertical:
            DC.DrawRoundedRectangle(3, Start, max(1, Size.width - 6), Length, 3)
        else:
            DC.DrawRoundedRectangle(Start, 3, Length, max(1, Size.height - 6), 3)

    def _Move(self, Position):
        Position = max(0, min(int(Position), self._Range - self._Thumb))
        if Position == self._Position:
            return False
        self._Position = Position
        Event = UI.ScrollEvent(UI.wxEVT_SCROLL_THUMBTRACK, self.GetId(), Position, UI.VERTICAL if self._Vertical else UI.HORIZONTAL)
        Event.SetEventObject(self)
        self.GetEventHandler().ProcessEvent(Event)
        self.Refresh(False)
        return True

    def _Coordinate(self, Event):
        return Event.GetY() if self._Vertical else Event.GetX()

    def _Down(self, Event):
        Start, Length, Travel = self._Geometry()
        Position = self._Coordinate(Event)
        if Start <= Position < Start + Length:
            self._Drag = Position - Start
            self._Drag_Position = Position
            if not self.HasCapture():
                self.CaptureMouse()
        else:
            self._Move(self._Position + (-self._Page if Position < Start else self._Page))

    def _Motion(self, Event):
        Position = self._Coordinate(Event)
        if self._Drag is not None and Position != self._Drag_Position:
            self._Drag_Position = Position
            Start, Length, Travel = self._Geometry()
            self._Move(round((Position - self._Drag) * (self._Range - self._Thumb) / max(1, Travel)))

    def _Up(self, Event):
        # Some backends coalesce the final motion into the button release.
        if self._Drag is not None:
            self._Motion(Event)
        self._Drag = None
        if self.HasCapture():
            self.ReleaseMouse()
        self.Refresh(False)

    def _Capture_Lost(self, Event):
        self._Drag = None
        self.Refresh(False)

    def _Enter(self, Event):
        self._Hover = True
        self.Refresh(False)

    def _Leave(self, Event):
        self._Hover = False
        self.Refresh(False)

    def _Wheel(self, Event):
        Step = max(1, int(getattr(self._Owner, '_Scroll_Unit_Y' if self._Vertical else '_Scroll_Unit_X', 1)))
        if self._Vertical and Event.GetWheelAxis() == UI.MOUSE_WHEEL_HORIZONTAL:
            return
        Amount = _Wheel_Amount(self, Event, Scale=max(1, Event.GetLinesPerAction()) * Step, Horizontal=not self._Vertical)
        if Amount:
            self._Move(self._Position - Amount)

    def _Key(self, Event):
        Key = Event.GetKeyCode()
        Step = max(1, int(getattr(self._Owner, '_Scroll_Unit_Y' if self._Vertical else '_Scroll_Unit_X', 1)))
        Positions = {UI.WXK_HOME:0, UI.WXK_END:self._Range, UI.WXK_PAGEUP:self._Position - self._Page, UI.WXK_PAGEDOWN:self._Position + self._Page, UI.WXK_UP:self._Position - Step, UI.WXK_DOWN:self._Position + Step, UI.WXK_LEFT:self._Position - Step, UI.WXK_RIGHT:self._Position + Step}
        if Key in Positions:
            self._Move(Positions[Key])
        else:
            Event.Skip()

    def _Resize(self, Event):
        self.Refresh(False)
        Event.Skip()
