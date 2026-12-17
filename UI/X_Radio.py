from types import SimpleNamespace
from .X_Platform import Toolkit as UI
from .X_Check import Check
from .X_Base import _Color

class _Radio_Panel(UI.Panel):

    def __init__(self, Parent, Owner):
        UI.Panel.__init__(self, Parent)
        self._Owner = Owner
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)

    def _Size(self, Event=None):
        self.Refresh()
        try:
            Event.Skip()
        except Exception:
            pass

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Owner = self._Owner
        Size = self.GetClientSize()
        try:
            Parent_Background = Owner._Get_Parent_Background()
        except Exception:
            Parent_Background = '#F0F0F0'
        DC.SetBackground(UI.Brush(_Color(Parent_Background, '#F0F0F0')))
        DC.Clear()
        Owner._Draw_Content(DC, Size)

class Variable:

    def __init__(self, *args, **kwargs):
        from .X_GUI import GUI
        self._GUI = GUI._Instance
        if self._GUI is not None:
            self._Type = 'Variable'
            self._Variable = False
            self._Widget = []

    def __str__(self):
        return 'Native_Radio_Value[]'

    def __repr__(self):
        return 'Native_Radio_Value[]'

    def Get(self):
        try:
            return self._Variable
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')
            return False

    def Set(self, Value):
        try:
            self._Variable = Value
            for Each in list(self._Widget):
                try:
                    Each.Refresh()
                except Exception:
                    pass
            return self._Variable
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return self._Variable

class Radio(Check):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Foreground': '#000000',
        'Border_Color': '#000000',
        'Border_Size': 2,
        'Border_Radius': 9999,
        'Display': True,
        'Left': None,
        'Top': None,
        'Right': None,
        'Bottom': None,
        'Width': None,
        'Height': None,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Text': '',
        'Value': False,
        'Variable': False,
        'Disable': False,
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
        'Padding': 0,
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

    def _Box_Size(self):
        try:
            Parent_Width, Parent_Height = self._Parent_Size()
            Width_Value = self._Dimension_Value(self._Width, Parent_Width)
            Height_Value = self._Dimension_Value(self._Height, Parent_Height)
            if Width_Value and Height_Value:
                return max(8, min(int(Width_Value), int(Height_Value)))
            if Width_Value:
                return max(8, int(Width_Value))
            if Height_Value:
                return max(8, int(Height_Value))
            return 22
        except Exception:
            return 22

    def _Selected(self):
        try:
            return bool(self._Variable and self._Variable.Get() == self._Value)
        except Exception:
            return False

    def _Radio_Border_Size(self):
        try:
            Value = int(self._Number(self._Border_Size))
            if Value <= 0:
                return 2
            return Value
        except Exception:
            return 2

    def _Radio_Size(self):
        try:
            Size = int(self._Box_Size())
            return max(8, Size)
        except Exception:
            return 22

    def _Radio_Radius(self):
        try:
            Size = self._Radio_Size()
            return max(4, int(Size / 2))
        except Exception:
            return 999

    def _Dot_Size(self):
        try:
            Size = self._Radio_Size()
            Border = self._Radio_Border_Size()
            Dot = int(round((Size - Border * 2) * 0.48))
            return max(4, min(Size - Border * 2, Dot))
        except Exception:
            return 10

    def _Current_Background(self):
        try:
            if getattr(self, '_Hover', False) and self._Hover_Background not in [None, False, ''] and not self._Disable and not self._Selected():
                return self._Get_Hover_Background()
            return self._Get_Background()
        except Exception:
            return self._Get_Background()

    def _Current_Border_Color(self):
        try:
            if self._Hover_Border_Color not in [None, False, ''] and getattr(self, '_Hover', False) and not self._Disable:
                from .X_Base import _Color_Text
                return _Color_Text(self._Hover_Border_Color, self._Get_Border_Color())
            return self._Get_Border_Color()
        except Exception:
            return self._Get_Border_Color()

    def _Create_Widget(self, Parent):
        Widget = _Radio_Panel(Parent, self)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Command)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self._Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self._Hover_Out)
        return Widget

    def _Draw_Content(self, DC, Size):
        try:
            Size_Value = max(8, min(int(Size.width), int(Size.height)))
            X = int((Size.width - Size_Value) / 2)
            Y = int((Size.height - Size_Value) / 2)
            Border_Size = self._Radio_Border_Size()
            Background = self._Current_Background()
            Border_Color = self._Current_Border_Color()
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
                GC.SetPen(UI.Pen(_Color(Border_Color, '#000000'), Border_Size))
                Offset = Border_Size / 2.0
                GC.DrawEllipse(X + Offset, Y + Offset, max(0.0, float(Size_Value) - Border_Size), max(0.0, float(Size_Value) - Border_Size))
            else:
                DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
                DC.SetPen(UI.Pen(_Color(Border_Color, '#000000'), Border_Size))
                DC.DrawEllipse(X, Y, max(0, Size_Value - 1), max(0, Size_Value - 1))
            if self._Selected():
                Dot_Size = self._Dot_Size()
                Dot_X = X + int(round((Size_Value - Dot_Size) / 2))
                Dot_Y = Y + int(round((Size_Value - Dot_Size) / 2))
                Dot_GC = UI.GraphicsContext.Create(DC)
                if Dot_GC is not None:
                    Dot_GC.SetBrush(UI.Brush(_Color(self._Get_Foreground(), '#000000')))
                    Dot_GC.SetPen(UI.TRANSPARENT_PEN)
                    Dot_GC.DrawEllipse(Dot_X, Dot_Y, Dot_Size, Dot_Size)
                else:
                    DC.SetBrush(UI.Brush(_Color(self._Get_Foreground(), '#000000')))
                    DC.SetPen(UI.TRANSPARENT_PEN)
                    DC.DrawEllipse(Dot_X, Dot_Y, Dot_Size, Dot_Size)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Command(self, Event=None):
        try:
            if self._Disable:
                return self._Selected()
            if self._Variable:
                Old = self._Variable.Get()
                self._Variable.Set(self._Value)
                if Old != self._Value and self._On_Change:
                    self._On_Change(SimpleNamespace(value=self._Value, sender=self))
            self._Apply()
            if Event is not None:
                Event.Skip()
            return self._Selected()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Command -> {E}')
            return self._Selected()

    def Create(self):
        try:
            Result = super().Create()
            if self._Variable and hasattr(self._Variable, '_Widget') and self not in self._Variable._Widget:
                self._Variable._Widget.append(self)
            self.Refresh()
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Create -> {E}')
            return self

    def Delete(self):
        try:
            if self._Variable and hasattr(self._Variable, '_Widget') and self in self._Variable._Widget:
                self._Variable._Widget.remove(self)
            return super().Delete()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')
            return self

    def Refresh(self):
        try:
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')
            return self

    def Get(self):
        try:
            return self._Selected()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')
            return False

    def Set(self):
        try:
            if self._Variable:
                self._Variable.Set(self._Value)
            self._Apply()
            return self._Selected()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return self._Selected()

    def Toggle(self):
        """Select this option as a click would, preserving an existing selection."""
        return self._Command()

    def Reset(self):
        try:
            self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Reset -> {E}')
            return self

    def Config(self, **Input):
        try:
            Old_Variable = getattr(self, '_Variable', False)
            Result = super().Config(**Input)
            New_Variable = getattr(self, '_Variable', False)
            if Old_Variable is not New_Variable:
                try:
                    if Old_Variable and hasattr(Old_Variable, '_Widget') and self in Old_Variable._Widget:
                        Old_Variable._Widget.remove(self)
                except Exception:
                    pass
                try:
                    if New_Variable and hasattr(New_Variable, '_Widget') and self not in New_Variable._Widget:
                        New_Variable._Widget.append(self)
                except Exception:
                    pass
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self
