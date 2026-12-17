from types import SimpleNamespace
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Color_Text

class Switch(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': '#e2e8f0',
        'Foreground': '#334155',
        'Active_Background': '#22c55e',
        'Active_Foreground': '#ffffff',
        'Knob_Background': '#ffffff',
        'Border_Color': '#cbd5e1',
        'Border_Size': 1,
        'Border_Radius': 999,
        'Display': True,
        'Left': None,
        'Top': None,
        'Right': None,
        'Bottom': None,
        'Width': 82,
        'Height': 38,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Dot_Margin': 5,
        'Dot_Speed': 30,
        'Font_Size': 10,
        'Font_Weight': '700',
        'Font_Family': 'Helvetica',
        'Disable': False,
        'Value': False,
        'Text_On': '',
        'Text_Off': '',
        'Hover_Background': False,
        'Hover_Border_Color': False,
        'Padding': 3,
        'Margin': 0,
        'Mode': 'Flow',
        'Classes': '',
        'Style': '',
        'Z_Index': None,
        'Shadow_X': 0,
        'Shadow_Y': 1,
        'Shadow_Blur': 4,
        'Shadow_Spread': 0,
        'Shadow_Color': '#000000',
    }

    def _Bool(self, Value=False):
        try:
            if isinstance(Value, bool):
                return Value
            if isinstance(Value, (int, float)):
                return Value != 0
            if isinstance(Value, str):
                Text = Value.strip().lower()
                if Text in ['1', 'true', 'yes', 'on', 'active', 'checked']:
                    return True
                if Text in ['0', 'false', 'no', 'off', 'none', '', 'inactive', 'unchecked']:
                    return False
            return bool(Value)
        except Exception:
            return False

    def _Base_Background(self):
        try:
            if self._Background in [None, False, '', 'transparent', 'transparency']:
                if self._Main is not None and hasattr(self._Main, '_Background') and self._Main._Background not in [None, False, '']:
                    return self._Main._Background
                return getattr(self._GUI, '_Background', '#F0F0F0')
            return _Color_Text(self._Background, '#e2e8f0')
        except Exception:
            return '#e2e8f0'

    def _Get_Hover_Background(self):
        try:
            if self._Hover_Background in [None, False, '']:
                return self._Base_Background()
            return _Color_Text(self._Hover_Background, self._Base_Background())
        except Exception:
            return self._Base_Background()

    def _Current_Background(self):
        try:
            if self._Value:
                return _Color_Text(self._Active_Background, '#22c55e')
            if getattr(self, '_Hover', False) and self._Hover_Background not in [None, False, '']:
                return self._Get_Hover_Background()
            return self._Base_Background()
        except Exception:
            return self._Base_Background()

    def _Get_Background(self):
        try:
            return self._Current_Background()
        except Exception:
            return '#e2e8f0'

    def _Switch_Size(self):
        try:
            Parent_Width, Parent_Height = self._Parent_Size()
            Width_Value = self._Place_Value(self._Width, Parent_Width, 0) if self._Width not in [None, False, ''] else 0
            Height_Value = self._Place_Value(self._Height, Parent_Height, 0) if self._Height not in [None, False, ''] else 0
            Width = int(Width_Value) if Width_Value else 58
            Height = int(Height_Value) if Height_Value else 30
            return max(8, Width), max(8, Height)
        except Exception:
            return 58, 30

    def _Current_Box(self):
        try:
            Parent_Width, Parent_Height = self._Parent_Size()
            Width, Height = self._Switch_Size()
            Left = self._Place_Value(self._Left, Parent_Width, 0)
            Top = self._Place_Value(self._Top, Parent_Height, 0)
            if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
                Left = Parent_Width - self._Place_Value(self._Right, Parent_Width, 0) - Width
            if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
                Top = Parent_Height - self._Place_Value(self._Bottom, Parent_Height, 0) - Height
            return {'Left': Left, 'Top': Top, 'Width': max(1, Width), 'Height': max(1, Height)}
        except Exception:
            return {'Left': 0, 'Top': 0, 'Width': 58, 'Height': 30}

    def _Inner_Switch_Size(self, Width=None, Height=None):
        try:
            if Width is None or Height is None:
                Width, Height = self._Switch_Size()
            Width = max(8, int(round(float(Width))))
            Height = max(8, int(round(float(Height))))
            Border = max(0, int(self._Number(self._Border_Size)))
            Dot_Margin = max(0, int(self._Number(self._Dot_Margin)))
            Natural_Margin = int(round(min(float(Width), float(Height)) * 0.14))
            Margin = max(Border + 1, Dot_Margin, Natural_Margin)
            Max_Margin = max(0, min(int((min(Width, Height) - 6) / 2), int(round(min(Width, Height) * 0.24))))
            Margin = min(Margin, Max_Margin)
            Inner_Width = max(6, Width - Margin * 2)
            Inner_Height = max(6, Height - Margin * 2)
            return Inner_Width, Inner_Height, Margin
        except Exception:
            return 58, 30, 0

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Switch_Click)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self._Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self._Hover_Out)
        return Widget

    def _Apply_Style(self):
        try:
            if self._Widget is None:
                return self
            self._Widget.Enable(not bool(self._Disable))
            try:
                self._Widget.SetCursor(UI.Cursor(UI.CURSOR_ARROW if self._Disable else UI.CURSOR_HAND))
            except Exception:
                pass
            self._Widget.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def _Hover_In(self, Event=None):
        try:
            if self._Disable:
                return self
            self._Hover = True
            self._Apply()
            if Event is not None:
                Event.Skip()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Hover_In -> {E}')
            return self

    def _Hover_Out(self, Event=None):
        try:
            self._Hover = False
            self._Apply()
            if Event is not None:
                Event.Skip()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Hover_Out -> {E}')
            return self

    def _Draw_Rounded_Rectangle(self, DC, X, Y, Width, Height, Radius, Fill, Outline=None, Border=1):
        try:
            Outline = Fill if Outline is None else Outline
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Fill, '#000000')))
                GC.SetPen(UI.Pen(_Color(Outline, '#000000'), max(0, int(Border))) if Border > 0 else UI.TRANSPARENT_PEN)
                Offset = Border / 2.0 if Border > 0 else 0.0
                GC.DrawRoundedRectangle(float(X) + Offset, float(Y) + Offset, max(0.0, float(Width) - Border), max(0.0, float(Height) - Border), Radius)
            else:
                DC.SetBrush(UI.Brush(_Color(Fill, '#000000')))
                DC.SetPen(UI.Pen(_Color(Outline, '#000000'), max(0, int(Border))) if Border > 0 else UI.TRANSPARENT_PEN)
                DC.DrawRoundedRectangle(int(X), int(Y), max(0, int(Width)), max(0, int(Height)), int(Radius))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Rounded_Rectangle -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            Width = max(8, int(Size.width))
            Height = max(8, int(Size.height))
            Inner_Width, Inner_Height, Margin = self._Inner_Switch_Size(Width, Height)
            Current_Background = self._Current_Background()
            Track_Color = _Color_Text(self._Active_Background, '#22c55e') if self._Value else Current_Background
            Knob_Background = _Color_Text(self._Knob_Background, '#ffffff')
            Track_Height = max(4, min(Inner_Height, Inner_Width))
            Track_X1 = Margin
            Track_Y1 = Margin + (Inner_Height - Track_Height) / 2
            Track_X2 = Margin + Inner_Width
            Track_Width = Inner_Width
            Track_Radius = Track_Height / 2
            self._Draw_Rounded_Rectangle(DC, Track_X1, Track_Y1, Track_Width, Track_Height, Track_Radius, Track_Color, Track_Color, 0)
            Inset = max(1, int(round(Track_Height * 0.12)))
            Knob_Size = max(2, int(round(Track_Height - Inset * 2)))
            Max_Knob_Size = max(2, int(round(Track_Width - Inset * 2)))
            Knob_Size = min(Knob_Size, Max_Knob_Size)
            Knob_Y1 = Track_Y1 + (Track_Height - Knob_Size) / 2
            Off_X = Track_X1 + Inset
            On_X = Track_X2 - Inset - Knob_Size
            Knob_X1 = On_X if self._Value else Off_X
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Knob_Background, '#ffffff')))
                GC.SetPen(UI.TRANSPARENT_PEN)
                GC.DrawEllipse(Knob_X1, Knob_Y1, Knob_Size, Knob_Size)
            else:
                DC.SetBrush(UI.Brush(_Color(Knob_Background, '#ffffff')))
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.DrawEllipse(int(Knob_X1), int(Knob_Y1), int(Knob_Size), int(Knob_Size))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Switch_Click(self, Event=None):
        try:
            if self._Disable:
                return self._Value
            self._Value = not bool(self._Value)
            self._Apply()
            if self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Value, sender=self))
            if Event is not None:
                Event.Skip()
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Switch_Click -> {E}')
            return self._Value

    def _Command(self):
        try:
            self._Apply()
            if self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Value, sender=self))
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Command -> {E}')
            return self._Value

    def Refresh(self):
        try:
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')
            return self

    def Get(self):
        try:
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')
            return False

    def Set(self, Value=False):
        try:
            self._Value = self._Bool(Value)
            self._Apply()
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return self._Value

    def Set_On_Click(self):
        try:
            return self._Switch_Click()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_On_Click -> {E}')
            return self._Value

    def Config(self, **Input):
        try:
            Run = False
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    if str(Input[Each]).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Input[Each] = False
                        else:
                            Input[Each] = '#000000'
                    setattr(self, '_' + Each, Input[Each])
                    Run = True
            if self._Left is not None or self._Top is not None or self._Right is not None or self._Bottom is not None:
                self._Mode = 'Place'
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if 'On_Change' in Input:
                self._On_Change = Input['On_Change']
                del Input['On_Change']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            self._Bind_Input.update(Input)
            if self._Widget is not None and len(Input) > 0:
                from .X_Custom import Event_Bind
                Event_Bind(self._Widget, **Input)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')
            return self
