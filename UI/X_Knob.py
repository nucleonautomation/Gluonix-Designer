from types import SimpleNamespace
import math
from .X_Platform import Toolkit as UI
from .X_Circular import Circular
from .X_Base import _Color, _Font

class Knob(Circular):
    def __init__(self, Main, *args, **kwargs):
        super().__init__(Main, *args, **kwargs)
        if self._GUI is not None:
            self._Type = 'Knob'
            self._Foreground = '#000000'
            self._Fill_Color = '#1976d2'
            self._Track_Color = '#d0d3d4'
            self._Center_Color = False
            self._Value = 0.3
            self._Dragging = False
            self._Config['Foreground'] = '#000000'
            self._Config['Fill_Color'] = '#1976d2'
            self._Config['Track_Color'] = '#d0d3d4'
            self._Config['Center_Color'] = False
            self._Config['Value'] = 0.3
            if kwargs:
                self.Config(**kwargs)

    def _Create_Widget(self, Parent):
        Widget = super()._Create_Widget(Parent)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Handle_Mouse_Down)
        Widget.Bind(UI.EVT_MOTION, self._Handle_Mouse_Drag)
        Widget.Bind(UI.EVT_LEFT_UP, self._Handle_Mouse_Up)
        Widget.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Handle_Mouse_Lost)
        return Widget

    def _Angle_Config(self):
        return 90, 359.9

    def _Draw_Outer_Box(self, X1, Y1, X2, Y2, Line):
        try:
            Pad = float(Line) / 2.0
            return [X1 - Pad, Y1 - Pad, X2 + Pad, Y2 + Pad]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Outer_Box -> {E}')
            return [X1, Y1, X2, Y2]

    def _Draw_Inner_Box(self, X1, Y1, X2, Y2, Line):
        try:
            Pad = float(Line) / 2.0
            return [X1 + Pad, Y1 + Pad, X2 - Pad, Y2 - Pad]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Inner_Box -> {E}')
            return [X1, Y1, X2, Y2]

    def _Draw_Straight_Fill(self, DC, X1, Y1, X2, Y2, Start, Sweep, Ratio, Line, Fill_Color, Center_Color):
        try:
            Ratio = max(0.0, min(1.0, float(Ratio)))
            if Ratio <= 0:
                return False
            if Ratio >= 0.999999:
                self._Draw_Full_Ring(DC, X1, Y1, X2, Y2, Line, Fill_Color)
                return True
            return self._Draw_Ring_Arc(DC, X1, Y1, X2, Y2, Start, Sweep, Ratio, Line, Fill_Color)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Straight_Fill -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            Fill_Color = self._Get_Fill_Color()
            Track_Color = self._Get_Track_Color()
            Center_Color = self._Get_Center_Color()
            Foreground = self._Get_Foreground()
            Border_Color = self._Get_Border_Color()
            Border_Size = max(0, int(self._Number(self._Border_Size)))
            Width, Height, Size_Value, X1, Y1, X2, Y2, Line = self._Circle_Box(Size)
            Start, Sweep = self._Angle_Config()
            Ratio = self._Ratio()
            self._Draw_Arc_Stroke(DC, X1, Y1, X2, Y2, Start, Sweep, Line, Track_Color)
            self._Draw_Straight_Fill(DC, X1, Y1, X2, Y2, Start, Sweep, Ratio, Line, Fill_Color, Center_Color)
            self._Draw_Center(DC, X1, Y1, X2, Y2, Size_Value, Line, Center_Color, Border_Color, Border_Size)
            if self._Show_Value:
                Text = self._Format_Value()
                DC.SetTextForeground(_Color(Foreground, '#000000'))
                DC.SetFont(_Font(self._Font_Size, self._Font_Weight, self._Font_Family))
                Text_Width, Text_Height = DC.GetTextExtent(Text)
                DC.DrawText(Text, int((Width - Text_Width) / 2), int((Height - Text_Height) / 2))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Value_From_Event(self, Event):
        try:
            Size = self._Widget.GetClientSize()
            CX = Size.width / 2
            CY = Size.height / 2
            Position = Event.GetPosition()
            Angle = math.degrees(math.atan2(CY - Position.y, Position.x - CX))
            if Angle < 0:
                Angle += 360
            Start, Sweep = self._Angle_Config()
            Clockwise = (Start - Angle) % 360
            Previous_Ratio = self._Ratio()
            if Sweep >= 359:
                Ratio = max(0, min(1, Clockwise / 359.9))
                if Previous_Ratio > 0.85 and Ratio < 0.15:
                    Ratio = 1.0
                elif Previous_Ratio < 0.15 and Ratio > 0.85:
                    Ratio = 0.0
            else:
                if Clockwise > Sweep:
                    if Clockwise > (Sweep + (360 - Sweep) / 2):
                        Clockwise = 0
                    else:
                        Clockwise = Sweep
                Ratio = max(0, min(1, Clockwise / Sweep))
            Value = float(self._Minimum) + Ratio * (float(self._Maximum) - float(self._Minimum))
            return self._Clamp(Value)
        except Exception:
            return self._Value

    def _Set_From_Event(self, Event=None):
        try:
            if self._Disable:
                return False
            Value = self._Value_From_Event(Event)
            Changed = Value != self._Value
            self._Value = Value
            self._Apply()
            if Changed and self._On_Change:
                self._On_Change(SimpleNamespace(value=self.Get(), sender=self))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Mouse -> {E}')
            return False

    def _Handle_Mouse_Down(self, Event=None):
        try:
            if self._Disable:
                return False
            self._Dragging = True
            if self._Widget is not None and not self._Widget.HasCapture():
                self._Widget.CaptureMouse()
            return self._Set_From_Event(Event)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Mouse_Down -> {E}')
            return False

    def _Handle_Mouse_Drag(self, Event=None):
        try:
            if not self._Dragging:
                return False
            if Event is not None and not Event.LeftIsDown():
                return self._Handle_Mouse_Up(Event)
            return self._Set_From_Event(Event)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Mouse_Drag -> {E}')
            return False

    def _Handle_Mouse_Up(self, Event=None):
        try:
            self._Dragging = False
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Mouse_Up -> {E}')
            return False

    def _Handle_Mouse_Lost(self, Event=None):
        self._Dragging = False
        return True
