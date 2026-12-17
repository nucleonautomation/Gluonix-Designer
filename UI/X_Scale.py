from types import SimpleNamespace
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, _Color

class Scale_Panel(UI.Panel):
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
        Size = self.GetClientSize()
        Owner = self._Owner
        DC.SetBackground(UI.Brush(_Color(Owner._Get_Background(), '#ffffff')))
        DC.Clear()
        Owner._Draw_Content(DC, Size)

class Scale(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Foreground': '#d0d3d4',
        'Fill_Color': '#1976d2',
        'Border_Color': '#000000',
        'Border_Size': 0,
        'Border_Radius': 0,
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
        'Increment': 1,
        'Minimum': 0,
        'Maximum': 100,
        'Orient': 'Horizontal',
        'Zero': False,
        'Bar_Size': 4,
        'Knob_Size': 8,
        'Scale_Margin': 0,
        'Disable': False,
        'Value': 0,
        'Range': False,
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

    def __init__(self, Main, *args, **kwargs):
        self._Drag_Index = 1
        Base_Widget.__init__(self, Main, *args, **kwargs)

    def _Create_Widget(self, Parent):
        Widget = Scale_Panel(Parent, self)
        Widget.Bind(UI.EVT_LEFT_DOWN, lambda Event: self._Handle_Mouse(Event, Press=True))
        Widget.Bind(UI.EVT_MOTION, lambda Event: self._Handle_Mouse(Event) if Event.Dragging() and Event.LeftIsDown() else Event.Skip())
        Widget.Bind(UI.EVT_LEFT_UP, lambda Event: self._Handle_Mouse(Event, Release=True))
        Widget.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Handle_Capture_Lost)
        return Widget

    def _Get_Fill_Color(self):
        try:
            return self._Fill_Color
        except Exception:
            return '#1976d2'

    def _Orient_Value(self):
        try:
            Value = str(self._Orient).strip().lower()
            if Value in ['vertical', 'v', 'y']:
                return 'Vertical'
            return 'Horizontal'
        except Exception:
            return 'Horizontal'

    def _Zero_Value(self):
        try:
            Value = self._Zero
            Orient = self._Orient_Value()
            if Value in [False, None, '']:
                if Orient == 'Vertical':
                    return 'Bottom'
                return 'Left'
            Text = str(Value).strip().lower()
            Map = {'left': 'Left', 'l': 'Left', 'right': 'Right', 'r': 'Right', 'top': 'Top', 't': 'Top', 'bottom': 'Bottom', 'b': 'Bottom'}
            Result = Map.get(Text, False)
            if Orient == 'Horizontal':
                if Result in ['Left', 'Right']:
                    return Result
                return 'Left'
            if Result in ['Top', 'Bottom']:
                return Result
            return 'Bottom'
        except Exception:
            if self._Orient_Value() == 'Vertical':
                return 'Bottom'
            return 'Left'

    def _Range_Value(self):
        try:
            return bool(self._Range)
        except Exception:
            return False

    def _Clamp(self, Value):
        try:
            Value = float(Value)
        except Exception:
            Value = self._Minimum
        Minimum = float(self._Minimum)
        Maximum = float(self._Maximum)
        if Value < Minimum:
            Value = Minimum
        if Value > Maximum:
            Value = Maximum
        Increment = self._Number(self._Increment)
        if Increment > 0:
            Value = round((Value - Minimum) / Increment) * Increment + Minimum
        return max(Minimum, min(Maximum, Value))

    def _Clamp_Range(self, Value):
        try:
            if isinstance(Value, dict):
                Low = Value.get('min', Value.get('Minimum', Value.get('Min', self._Minimum)))
                High = Value.get('max', Value.get('Maximum', Value.get('Max', self._Maximum)))
            elif isinstance(Value, (list, tuple)) and len(Value) >= 2:
                Low = Value[0]
                High = Value[1]
            else:
                Low = self._Minimum
                High = Value
            Low = self._Clamp(Low)
            High = self._Clamp(High)
            if Low > High:
                Low, High = High, Low
            return [Low, High]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Clamp_Range -> {E}')
            return [self._Minimum, self._Maximum]

    def _Store_Value(self, Value):
        try:
            if self._Range_Value():
                self._Value = self._Clamp_Range(Value)
            else:
                self._Value = self._Clamp(Value)
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Store_Value -> {E}')
            return self._Value

    def _Range_Set(self, Value):
        try:
            New_Value = str(Value).strip().lower() in ['true', '1', 'yes', 'on', 'range'] if isinstance(Value, str) else bool(Value)
            if New_Value == self._Range_Value():
                return False
            Old_Value = self._Value
            self._Range = New_Value
            if self._Range_Value():
                self._Value = self._Clamp_Range(Old_Value)
            else:
                if isinstance(Old_Value, dict):
                    self._Value = self._Clamp(Old_Value.get('max', Old_Value.get('Maximum', self._Maximum)))
                elif isinstance(Old_Value, (list, tuple)) and len(Old_Value) > 0:
                    self._Value = self._Clamp(Old_Value[-1])
                else:
                    self._Value = self._Clamp(Old_Value)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Range_Set -> {E}')
            return False

    def _Track_Box(self, Size=None):
        try:
            if Size is None:
                Size = self._Widget.GetClientSize()
            Width = max(1, int(Size.width))
            Height = max(1, int(Size.height))
            Knob = max(2, int(self._Number(self._Knob_Size)))
            Margin = max(0, int(self._Number(self._Scale_Margin))) + max(Knob // 2, 1)
            if self._Orient_Value() == 'Vertical':
                Center = Width / 2.0
                Start = Margin
                End = max(Margin, Height - Margin)
                return Width, Height, Center, Start, End
            Center = Height / 2.0
            Start = Margin
            End = max(Margin, Width - Margin)
            return Width, Height, Center, Start, End
        except Exception:
            return 1, 1, 1, 1, 1

    def _Ratio(self, Value):
        try:
            Minimum = float(self._Minimum)
            Maximum = float(self._Maximum)
            if Maximum == Minimum:
                return 0
            return max(0, min(1, (float(Value) - Minimum) / (Maximum - Minimum)))
        except Exception:
            return 0

    def _Position_From_Value(self, Value, Size=None):
        Width, Height, Center, Start, End = self._Track_Box(Size)
        Ratio = self._Ratio(Value)
        Zero = self._Zero_Value()
        if self._Orient_Value() == 'Vertical':
            if Zero == 'Top':
                return Start + Ratio * (End - Start)
            return End - Ratio * (End - Start)
        if Zero == 'Right':
            return End - Ratio * (End - Start)
        return Start + Ratio * (End - Start)

    def _Value_From_Position(self, Position):
        Width, Height, Center, Start, End = self._Track_Box()
        Length = max(1, End - Start)
        Zero = self._Zero_Value()
        Ratio = max(0, min(1, (float(Position) - Start) / Length))
        if self._Orient_Value() == 'Vertical' and Zero == 'Bottom':
            Ratio = 1 - Ratio
        if self._Orient_Value() == 'Horizontal' and Zero == 'Right':
            Ratio = 1 - Ratio
        Value = float(self._Minimum) + Ratio * (float(self._Maximum) - float(self._Minimum))
        return self._Clamp(Value)

    def _Zero_Position(self, Size=None):
        Width, Height, Center, Start, End = self._Track_Box(Size)
        Zero = self._Zero_Value()
        if self._Orient_Value() == 'Vertical':
            return Start if Zero == 'Top' else End
        return End if Zero == 'Right' else Start

    def _Draw_Rounded_Rect(self, DC, X1, Y1, X2, Y2, Radius, Fill, Outline='', Width=0):
        try:
            W = max(0.0, float(X2) - float(X1))
            H = max(0.0, float(Y2) - float(Y1))
            if W <= 0 or H <= 0:
                return False
            Radius = max(0.0, min(float(Radius), W / 2.0, H / 2.0))
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Fill, '#000000')))
                if Outline not in [None, False, ''] and Width > 0:
                    GC.SetPen(UI.Pen(_Color(Outline, '#000000'), int(Width)))
                else:
                    GC.SetPen(UI.TRANSPARENT_PEN)
                GC.DrawRoundedRectangle(float(X1), float(Y1), W, H, Radius)
            else:
                DC.SetBrush(UI.Brush(_Color(Fill, '#000000')))
                if Outline not in [None, False, ''] and Width > 0:
                    DC.SetPen(UI.Pen(_Color(Outline, '#000000'), int(Width)))
                else:
                    DC.SetPen(UI.TRANSPARENT_PEN)
                DC.DrawRoundedRectangle(int(round(X1)), int(round(Y1)), int(round(W)), int(round(H)), int(round(Radius)))
            return True
        except Exception:
            return False

    def _Draw_Knob(self, DC, X, Y, Size, Fill):
        try:
            Radius = Size / 2.0
            Border = max(0, int(self._Number(self._Border_Size)))
            Outline = self._Get_Border_Color() if Border > 0 else Fill
            DC.SetBrush(UI.Brush(_Color(Fill, '#1976d2')))
            DC.SetPen(UI.Pen(_Color(Outline, '#000000'), Border) if Border > 0 else UI.TRANSPARENT_PEN)
            DC.DrawEllipse(int(round(X - Radius)), int(round(Y - Radius)), max(1, int(round(Size))), max(1, int(round(Size))))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Knob -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            Width, Height, Center, Start, End = self._Track_Box(Size)
            Bar = max(1, int(self._Number(self._Bar_Size)))
            Knob = max(2, int(self._Number(self._Knob_Size)))
            Track_Color = self._Get_Foreground()
            Fill_Color = self._Get_Fill_Color()
            if self._Orient_Value() == 'Vertical':
                X1 = Center - Bar / 2.0
                X2 = Center + Bar / 2.0
                self._Draw_Rounded_Rect(DC, X1, Start, X2, End, Bar / 2.0, Track_Color)
                if self._Range_Value():
                    Low, High = self._Clamp_Range(self._Value)
                    P1 = self._Position_From_Value(Low, Size)
                    P2 = self._Position_From_Value(High, Size)
                    self._Draw_Rounded_Rect(DC, X1, min(P1, P2), X2, max(P1, P2), Bar / 2.0, Fill_Color)
                    self._Draw_Knob(DC, Center, P1, Knob, Fill_Color)
                    self._Draw_Knob(DC, Center, P2, Knob, Fill_Color)
                else:
                    Position = self._Position_From_Value(self._Value, Size)
                    Zero = self._Zero_Position(Size)
                    self._Draw_Rounded_Rect(DC, X1, min(Position, Zero), X2, max(Position, Zero), Bar / 2.0, Fill_Color)
                    self._Draw_Knob(DC, Center, Position, Knob, Fill_Color)
            else:
                Y1 = Center - Bar / 2.0
                Y2 = Center + Bar / 2.0
                self._Draw_Rounded_Rect(DC, Start, Y1, End, Y2, Bar / 2.0, Track_Color)
                if self._Range_Value():
                    Low, High = self._Clamp_Range(self._Value)
                    P1 = self._Position_From_Value(Low, Size)
                    P2 = self._Position_From_Value(High, Size)
                    self._Draw_Rounded_Rect(DC, min(P1, P2), Y1, max(P1, P2), Y2, Bar / 2.0, Fill_Color)
                    self._Draw_Knob(DC, P1, Center, Knob, Fill_Color)
                    self._Draw_Knob(DC, P2, Center, Knob, Fill_Color)
                else:
                    Position = self._Position_From_Value(self._Value, Size)
                    Zero = self._Zero_Position(Size)
                    self._Draw_Rounded_Rect(DC, min(Position, Zero), Y1, max(Position, Zero), Y2, Bar / 2.0, Fill_Color)
                    self._Draw_Knob(DC, Position, Center, Knob, Fill_Color)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Pick_Range_Index(self, Position):
        try:
            Low, High = self._Clamp_Range(self._Value)
            P1 = self._Position_From_Value(Low)
            P2 = self._Position_From_Value(High)
            return 0 if abs(Position - P1) <= abs(Position - P2) else 1
        except Exception:
            return 1

    def _Range_Drag_Value(self, Values, Index, Value):
        try:
            Values = self._Clamp_Range(Values)
            Index = 0 if int(Index) <= 0 else 1
            Value = self._Clamp(Value)
            if Index == 0:
                Values[0] = min(Value, Values[1])
            else:
                Values[1] = max(Value, Values[0])
            return Values
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Range_Drag_Value -> {E}')
            return self._Clamp_Range(Values)

    def _Handle_Mouse(self, Event=None, Press=False, Release=False):
        try:
            # Motion and release belong to a slider only after it captures the press.
            if self._Disable or not Press and (self._Widget is None or not self._Widget.HasCapture()):
                try:
                    Event.Skip()
                except Exception:
                    pass
                return False
            Position_Object = Event.GetPosition()
            Position = Position_Object.y if self._Orient_Value() == 'Vertical' else Position_Object.x
            if Press and self._Widget is not None and not self._Widget.HasCapture():
                try:
                    self._Widget.CaptureMouse()
                except Exception:
                    pass
            if self._Range_Value():
                if Press:
                    self._Drag_Index = self._Pick_Range_Index(Position)
                Values = self._Range_Drag_Value(self._Value, self._Drag_Index, self._Value_From_Position(Position))
                Changed = Values != self._Value
                self._Value = Values
            else:
                Value = self._Value_From_Position(Position)
                Changed = Value != self._Value
                self._Value = Value
            if Release and self._Widget is not None and self._Widget.HasCapture():
                try:
                    self._Widget.ReleaseMouse()
                except Exception:
                    pass
            if self._Widget is not None:
                self._Widget.Refresh()
            if Changed and self._On_Change:
                self._On_Change(SimpleNamespace(value=self.Get(), sender=self))
            try:
                Event.Skip()
            except Exception:
                pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Mouse -> {E}')
            return False

    def _Handle_Capture_Lost(self, Event=None):
        try:
            self._Drag_Index = 1
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Capture_Lost -> {E}')
            return False

    def _Apply_Style(self):
        try:
            if self._Widget is None:
                return self
            self._Widget.Enable(not bool(self._Disable))
            self._Widget.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def _Apply_Value(self):
        try:
            if self._Widget is not None:
                self._Widget.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def Get(self):
        try:
            if self._Range_Value():
                return list(self._Clamp_Range(self._Value))
            return self._Clamp(self._Value)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value):
        try:
            self._Store_Value(Value)
            self._Apply()
            return self.Get()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Range(self, Value=True):
        try:
            if Value is None:
                return self._Range_Value()
            self._Range_Set(Value)
            if self._Initialized:
                self._Apply()
            return self._Range_Value()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Range -> {E}')
            return self._Range_Value()

    def Config(self, **Input):
        try:
            Run = False
            Name_Changed = False
            for Each in self._Config:
                if Each in Input and Each not in ['Range', 'Value']:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    if str(Input[Each]).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Input[Each] = False
                        else:
                            Input[Each] = '#000000'
                    setattr(self, '_' + Each, Input[Each])
                    Run = True
            if 'Range' in Input:
                self._Range_Set(Input['Range'])
                Run = True
            if 'Value' in Input:
                self._Store_Value(Input['Value'])
                Run = True
            else:
                self._Store_Value(self._Value)
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self
