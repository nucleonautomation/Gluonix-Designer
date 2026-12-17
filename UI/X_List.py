from types import SimpleNamespace
import math
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Text, _Wheel_Amount
from .X_Scrollbar import _Painted_Thumb_Drag

class List(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Foreground': '#000000',
        'Border_Color': '#000000',
        'Border_Size': 0,
        'Border_Radius': 0,
        'Display': True,
        'Left': None,
        'Top': None,
        'Right': None,
        'Bottom': None,
        'Width': None,
        'Height': 160,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Font_Size': 12,
        'Font_Weight': 'normal',
        'Font_Family': 'Helvetica',
        'Align': 'left',
        'Option_Padding_X': 10,
        'Option_Padding_Y': 5,
        'Disable': False,
        'Scrollbar_Size': 12,
        'Select_Foreground': '#000000',
        'Select_Background': '#A1BEF7',
        'Multiple': False,
        'Values': [],
        'Value': '',
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
        'Padding': 4,
        'Margin': 0,
        'Mode': 'Flow',
        'Classes': '',
        'Style': '',
        'Z_Index': None,
        'Shadow_X': 0,
        'Shadow_Y': 0,
        'Shadow_Blur': 0,
        'Shadow_Spread': 0,
        'Shadow_Color': '#000000',
    }

    def __init__(self, Main, *args, **kwargs):
        self._Selected = set()
        self._Hover_Index = None
        self._Scroll_Offset = 0
        self._Row_Height_Cache = 24
        super().__init__(Main, *args, **kwargs)

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._On_Left_Down)
        Widget.Bind(UI.EVT_MOTION, self._On_Motion)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self._On_Leave)
        Widget.Bind(UI.EVT_MOUSEWHEEL, self._On_Wheel)
        _Painted_Thumb_Drag(Widget, self._Scrollbar_Geometry, self._Scroll_To)
        return Widget

    def _Font_Object(self):
        try:
            return _Font(self._Font_Size, self._Font_Weight, self._Font_Family)
        except Exception:
            return _Font(12, 'normal', 'Helvetica')

    def _Int(self, Value, Default=0):
        try:
            return int(round(self._Number(Value)))
        except Exception:
            return int(Default)

    def _Padding_Value(self):
        try:
            Value = getattr(self, '_Padding', 0)
            if isinstance(Value, str):
                Text = Value.strip()
                if ' ' in Text:
                    Text = Text.split()[0]
                if Text.endswith('px'):
                    Text = Text[:-2]
                return int(round(float(Text)))
            return int(round(float(Value)))
        except Exception:
            return 0

    def _Inner_Inset(self):
        try:
            Radius = max(0, self._Int(getattr(self, '_Border_Radius', 0)))
            Border = max(0, self._Int(getattr(self, '_Border_Size', 0)))
            Padding = max(0, self._Padding_Value())
            Corner = int(math.ceil(Radius * (1 - math.sqrt(0.5)))) if Radius > 0 else 0
            return max(Border + Padding, Border + Corner)
        except Exception:
            return 0

    def _Row_Height(self, DC=None):
        try:
            Font = self._Font_Object()
            if DC is not None:
                DC.SetFont(Font)
                Text_Height = DC.GetTextExtent('Hg')[1]
            else:
                Bitmap = UI.Bitmap(1, 1)
                Memory = UI.MemoryDC(Bitmap)
                Memory.SetFont(Font)
                Text_Height = Memory.GetTextExtent('Hg')[1]
                Memory.SelectObject(UI.NullBitmap)
            Row_Height = max(1, int(Text_Height) + max(0, self._Int(self._Option_Padding_Y)) * 2)
            self._Row_Height_Cache = Row_Height
            return Row_Height
        except Exception:
            return max(1, int(getattr(self, '_Row_Height_Cache', 24)))

    def _Needs_Scroll(self, Size, DC=None):
        try:
            Inset = self._Inner_Inset()
            Height = max(0, int(Size.height) - Inset * 2)
            return len(self._Values) * self._Row_Height(DC) > Height
        except Exception:
            return False

    def _Max_Scroll(self, Size, DC=None):
        try:
            Inset = self._Inner_Inset()
            Height = max(0, int(Size.height) - Inset * 2)
            Content = len(self._Values) * self._Row_Height(DC)
            return max(0, Content - Height)
        except Exception:
            return 0

    def _Clamp_Scroll(self, Size=None, DC=None):
        try:
            if Size is None and self._Widget is not None:
                Size = self._Widget.GetClientSize()
            if Size is None:
                return
            self._Scroll_Offset = max(0, min(int(self._Scroll_Offset), self._Max_Scroll(Size, DC)))
        except Exception:
            self._Scroll_Offset = 0

    def _Align_Mode(self):
        try:
            Text = str(self._Align).strip().lower()
            if Text in ['right', 'e', 'east']:
                return 'right'
            if Text in ['center', 'centre', 'c']:
                return 'center'
            return 'left'
        except Exception:
            return 'left'

    def _Row_Background(self, Index):
        try:
            if Index in self._Selected:
                return self._Select_Background
            if Index == self._Hover_Index and self._Hover_Background not in [None, False, '']:
                return self._Hover_Background
            return self._Get_Background()
        except Exception:
            return self._Get_Background()

    def _Row_Foreground(self, Index):
        try:
            if Index in self._Selected:
                return self._Select_Foreground
            if Index == self._Hover_Index and self._Hover_Foreground not in [None, False, '']:
                return self._Hover_Foreground
            return self._Get_Foreground()
        except Exception:
            return self._Get_Foreground()

    def _Draw_Text(self, DC, Text, X, Y, Width, Height, Color):
        try:
            Font = self._Font_Object()
            DC.SetFont(Font)
            DC.SetTextForeground(_Color(Color, '#000000'))
            Text_Value = _Text(Text)
            Text_Width, Text_Height = DC.GetTextExtent(Text_Value)
            Padding_X = max(0, self._Int(self._Option_Padding_X))
            Align = self._Align_Mode()
            if Align == 'right':
                Draw_X = X + Width - Padding_X - Text_Width
            elif Align == 'center':
                Draw_X = X + int((Width - Text_Width) / 2)
            else:
                Draw_X = X + Padding_X
            Draw_Y = Y + int((Height - Text_Height) / 2)
            DC.DrawText(Text_Value, int(Draw_X), int(Draw_Y))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Text -> {E}')
            return False

    def _Scrollbar_Geometry(self):
        Size = self._Widget.GetClientSize()
        Inset = self._Inner_Inset()
        Width = self._Int(self._Scrollbar_Size, 12)
        Height = max(0, Size.height - 2 * Inset)
        Maximum = self._Max_Scroll(Size)
        if Width <= 0 or Height <= 0 or Maximum <= 0:
            return None
        Track = UI.Rect(Size.width - Inset - Width, Inset, Width, Height)
        Length = min(Height, max(18, int(Height * max(0.08, Height / (Height + Maximum)))))
        Top = Inset + round(self._Scroll_Offset * (Height - Length) / Maximum)
        return Track, UI.Rect(Track.x, Top, Width, Length), Maximum

    def _Scroll_To(self, Position):
        self._Scroll_Offset = Position
        self._Widget.Refresh(False)

    def _Draw_Scrollbar(self, DC):
        try:
            Geometry = self._Scrollbar_Geometry()
            if not Geometry:
                return False
            Track, Thumb, Maximum = Geometry
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(_Color('#e5e7eb', '#e5e7eb')))
            DC.DrawRectangle(Track)
            DC.SetBrush(UI.Brush(_Color('#9ca3af', '#9ca3af')))
            DC.DrawRectangle(Thumb)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Scrollbar -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            self._Clamp_Scroll(Size, DC)
            Inset = self._Inner_Inset()
            Row_Height = self._Row_Height(DC)
            Scrollbar = max(0, self._Int(self._Scrollbar_Size, 12)) if self._Needs_Scroll(Size, DC) else 0
            X = Inset
            Y = Inset
            Width = max(0, int(Size.width) - Inset * 2 - Scrollbar)
            Height = max(0, int(Size.height) - Inset * 2)
            if Width <= 0 or Height <= 0:
                return True
            Start = max(0, int(self._Scroll_Offset / Row_Height))
            Offset = self._Scroll_Offset - Start * Row_Height
            Stop = min(len(self._Values), Start + int(math.ceil((Height + Offset) / Row_Height)) + 1)
            DC.SetClippingRegion(X, Y, Width, Height)
            for Index in range(Start, Stop):
                Row_Y = Y + (Index - Start) * Row_Height - Offset
                Background = self._Row_Background(Index)
                if Index in self._Selected or Index == self._Hover_Index:
                    DC.SetPen(UI.TRANSPARENT_PEN)
                    DC.SetBrush(UI.Brush(_Color(Background, self._Get_Background())))
                    DC.DrawRectangle(int(X), int(Row_Y), int(Width), int(Row_Height))
                self._Draw_Text(DC, self._Values[Index], X, Row_Y, Width, Row_Height, self._Row_Foreground(Index))
            DC.DestroyClippingRegion()
            if Scrollbar > 0:
                self._Draw_Scrollbar(DC)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Index_At(self, Event):
        try:
            if self._Widget is None:
                return None
            Size = self._Widget.GetClientSize()
            Inset = self._Inner_Inset()
            Scrollbar = max(0, self._Int(self._Scrollbar_Size, 12)) if self._Needs_Scroll(Size) else 0
            X = Event.GetX()
            Y = Event.GetY()
            if X < Inset or X > Size.width - Inset - Scrollbar or Y < Inset or Y > Size.height - Inset:
                return None
            Index = int((Y - Inset + self._Scroll_Offset) / max(1, self._Row_Height()))
            if 0 <= Index < len(self._Values):
                return Index
            return None
        except Exception:
            return None

    def _Ensure_Row_Visible(self, Index):
        try:
            if self._Widget is None or Index is None:
                return False
            Size = self._Widget.GetClientSize()
            Inset = self._Inner_Inset()
            Height = max(0, int(Size.height) - Inset * 2)
            Row_Height = self._Row_Height()
            Top = int(Index) * Row_Height
            Bottom = Top + Row_Height
            if Top < self._Scroll_Offset:
                self._Scroll_Offset = Top
            elif Bottom > self._Scroll_Offset + Height:
                self._Scroll_Offset = Bottom - Height
            self._Clamp_Scroll(Size)
            return True
        except Exception:
            return False

    def _Select_Index(self, Index):
        try:
            if self._Disable:
                return False
            Index = int(Index)
            if not 0 <= Index < len(self._Values):
                return False
            if self._Multiple:
                if Index in self._Selected:
                    self._Selected.remove(Index)
                else:
                    self._Selected.add(Index)
            else:
                self._Selected = {Index}
            Values = []
            for Each in sorted(self._Selected):
                if 0 <= Each < len(self._Values):
                    Values.append(self._Values[Each])
            self._Value = '/'.join([str(Each) for Each in Values]) if self._Multiple else (Values[0] if len(Values) > 0 else '')
            if self._Widget is not None:
                self._Widget.Refresh()
            if self._On_Change:
                self._On_Change(SimpleNamespace(value=self.Get(), sender=self, indices=sorted(self._Selected)))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Select_Index -> {E}')
            return False

    def _Values_From_Input(self, Value):
        try:
            if Value is None or Value is False:
                return []
            if isinstance(Value, str):
                if '/' in Value:
                    return [Each for Each in Value.split('/') if Each != '']
                return [Value]
            if isinstance(Value, (list, tuple, set)):
                return list(Value)
            return [Value]
        except Exception:
            return []

    def _Selected_Values(self):
        try:
            Return = []
            for Index in sorted(getattr(self, '_Selected', set())):
                if 0 <= Index < len(self._Values):
                    Return.append(self._Values[Index])
            return Return
        except Exception:
            return []

    def _Apply_Value(self):
        try:
            self.Set(self._Value)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def _On_Left_Down(self, Event=None):
        try:
            if self._Disable:
                return
            Index = self._Index_At(Event)
            if Index is not None:
                self._Select_Index(Index)
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Left_Down -> {E}')

    def _On_Motion(self, Event=None):
        try:
            Index = self._Index_At(Event)
            if Index != self._Hover_Index:
                self._Hover_Index = Index
                if self._Widget is not None:
                    self._Widget.Refresh()
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Motion -> {E}')

    def _On_Leave(self, Event=None):
        try:
            if self._Hover_Index is not None:
                self._Hover_Index = None
                if self._Widget is not None:
                    self._Widget.Refresh()
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Leave -> {E}')

    def _On_Wheel(self, Event=None):
        try:
            if self._Widget is None:
                return
            Amount = _Wheel_Amount(self, Event, Scale=self._Row_Height() * 3)
            if Amount == 0:
                return
            self._Scroll_Offset -= Amount
            self._Clamp_Scroll(self._Widget.GetClientSize())
            self._Widget.Refresh()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Wheel -> {E}')

    def Clear(self):
        try:
            self._Value = ''
            self._Values = []
            self._Selected = set()
            self._Scroll_Offset = 0
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')

    def Refresh(self, Value=False):
        try:
            self._Apply()
            if Value is not False:
                self.Set(Value)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')

    def Add(self, Value):
        try:
            Selected = self._Selected_Values()
            Values = self._Values_From_Input(Value)
            for Each in Values:
                if Each not in self._Values:
                    self._Values.append(Each)
            self._Selected = set()
            for Each in Selected:
                if Each in self._Values:
                    self._Selected.add(self._Values.index(Each))
            if self._Multiple:
                self._Value = '/'.join([str(Each) for Each in Selected if Each in self._Values])
            else:
                self._Value = Selected[0] if len(Selected) > 0 and Selected[0] in self._Values else ''
            self._Apply()
            return self._Values
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add -> {E}')

    def Get(self):
        try:
            Values = self._Selected_Values()
            if self._Multiple:
                return Values
            if len(Values) == 1:
                return Values[0]
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Remove(self, Value):
        try:
            Values = self._Values_From_Input(Value)
            Selected = self._Selected_Values()
            for Each in Values:
                if Each in self._Values:
                    self._Values.remove(Each)
            self._Selected = set()
            for Each in Selected:
                if Each in self._Values:
                    self._Selected.add(self._Values.index(Each))
            self._Apply()
            return self._Values
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove -> {E}')

    def Set(self, Value):
        try:
            New_Selected = set()
            Values = self._Values_From_Input(Value) if not isinstance(Value, int) else Value
            if isinstance(Values, (list, tuple, set)):
                for Each in Values:
                    if isinstance(Each, int) and 0 <= Each < len(self._Values):
                        New_Selected.add(Each)
                    elif Each in self._Values:
                        New_Selected.add(self._Values.index(Each))
            else:
                if isinstance(Values, int) and 0 <= Values < len(self._Values):
                    New_Selected.add(Values)
                elif Values in self._Values:
                    New_Selected.add(self._Values.index(Values))
            if not self._Multiple and len(New_Selected) > 1:
                New_Selected = {sorted(New_Selected)[0]}
            self._Selected = New_Selected
            Values = []
            for Index in self._Selected:
                if 0 <= Index < len(self._Values):
                    Values.append(self._Values[Index])
            self._Value = '/'.join([str(Each) for Each in Values]) if self._Multiple else (Values[0] if len(Values) > 0 else '')
            if len(self._Selected) > 0:
                self._Ensure_Row_Visible(sorted(self._Selected)[0])
            if self._Widget is not None:
                self._Widget.Refresh()
            return self.Get()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Reset(self):
        try:
            self._Selected = set()
            self._Value = ''
            if self._Widget is not None:
                self._Widget.Refresh()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Reset -> {E}')

    def Sort(self):
        try:
            Selected = self._Selected_Values()
            self._Values = sorted(self._Values, key=lambda X: str(X))
            self._Selected = set()
            for Each in Selected:
                if Each in self._Values:
                    self._Selected.add(self._Values.index(Each))
            self._Apply()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Sort -> {E}')

    def Top(self):
        try:
            self._Scroll_Offset = 0
            if self._Widget is not None:
                self._Widget.Refresh()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Top -> {E}')
