import math
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font

class Circular(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Foreground': '#2563eb',
        'Fill_Color': '#2563eb',
        'Track_Color': '#cbd5e1',
        'Center_Color': False,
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
        'Size': 80,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Increment': 0.01,
        'Minimum': 0,
        'Maximum': 1,
        'Value': 0.1,
        'Show_Value': True,
        'Disable': False,
        'Font_Size': 12,
        'Font_Weight': 'normal',
        'Font_Family': 'Helvetica',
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

    def _Create_Widget(self, Parent):
        return Draw_Panel(Parent, self)

    def _Current_Box(self):
        Parent_Width, Parent_Height = self._Parent_Size()
        Width_Source = self._Width if self._Width is not None else self._Size
        Height_Source = self._Height if self._Height is not None else self._Size
        Width = self._Place_Value(Width_Source, Parent_Width, 80)
        Height = self._Place_Value(Height_Source, Parent_Height, 80)
        Left = self._Place_Value(self._Left, Parent_Width, 0)
        Top = self._Place_Value(self._Top, Parent_Height, 0)
        if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
            Left = Parent_Width - self._Place_Value(self._Right, Parent_Width, 0) - Width
        if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
            Top = Parent_Height - self._Place_Value(self._Bottom, Parent_Height, 0) - Height
        return {'Left': Left, 'Top': Top, 'Width': max(1, Width), 'Height': max(1, Height)}

    def _Get_Fill_Color(self):
        try:
            return self._Fill_Color if self._Fill_Color not in [None, False, ''] else '#2563eb'
        except Exception:
            return '#2563eb'

    def _Get_Track_Color(self):
        try:
            return self._Track_Color if self._Track_Color not in [None, False, ''] else '#cbd5e1'
        except Exception:
            return '#cbd5e1'

    def _Get_Center_Color(self):
        try:
            if self._Center_Color in [None, False, '']:
                return self._Get_Background()
            return self._Center_Color
        except Exception:
            return self._Get_Background()

    def _Clamp(self, Value):
        try:
            Value = float(Value)
        except Exception:
            Value = self._Minimum
        try:
            Minimum = float(self._Minimum)
            Maximum = float(self._Maximum)
            if Maximum < Minimum:
                Minimum, Maximum = Maximum, Minimum
            if Value < Minimum:
                Value = Minimum
            if Value > Maximum:
                Value = Maximum
            Increment = self._Number(self._Increment)
            if Increment > 0:
                Value = round((Value - Minimum) / Increment) * Increment + Minimum
            return max(Minimum, min(Maximum, Value))
        except Exception:
            return Value

    def _Store_Value(self, Value):
        self._Value = self._Clamp(Value)
        return self._Value

    def _Ratio(self):
        try:
            Span = float(self._Maximum) - float(self._Minimum)
            if Span == 0:
                return 0
            return max(0, min(1, (float(self._Value) - float(self._Minimum)) / Span))
        except Exception:
            return 0

    def _Format_Value(self):
        try:
            Value = self.Get()
            if float(self._Minimum) == 0 and float(self._Maximum) == 1:
                return f'{Value * 100:.0f}%'
            if float(Value).is_integer():
                return str(int(Value))
            return str(round(float(Value), 2))
        except Exception:
            return str(self._Value)

    def _Font_Style(self):
        return self._GUI.Font_Weight_Value(self._Font_Weight)

    def _Circle_Box(self, Size):
        Width = max(1, int(Size.width))
        Height = max(1, int(Size.height))
        Size_Value = max(1, min(Width, Height))
        X = (Width - Size_Value) / 2
        Y = (Height - Size_Value) / 2
        Line = max(4, int(Size_Value * 0.11))
        Pad = max(Line // 2 + 2, int(self._Number(self._Padding)))
        return Width, Height, Size_Value, X + Pad, Y + Pad, X + Size_Value - Pad, Y + Size_Value - Pad, Line

    def _Draw_Full_Ring(self, DC, X1, Y1, X2, Y2, Line, Color):
        try:
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.TRANSPARENT_BRUSH)
                GC.SetPen(UI.Pen(_Color(Color, '#d0d3d4'), max(1, int(Line))))
                GC.DrawEllipse(float(X1), float(Y1), max(1.0, float(X2) - float(X1)), max(1.0, float(Y2) - float(Y1)))
            else:
                DC.SetBrush(UI.TRANSPARENT_BRUSH)
                DC.SetPen(UI.Pen(_Color(Color, '#d0d3d4'), max(1, int(Line))))
                DC.DrawEllipse(int(X1), int(Y1), int(X2 - X1), int(Y2 - Y1))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Full_Ring -> {E}')
            return False

    def _Arc_Point(self, CX, CY, Radius, Angle):
        Radian = math.radians(float(Angle))
        return float(CX) + float(Radius) * math.cos(Radian), float(CY) - float(Radius) * math.sin(Radian)

    def _Draw_Arc_Stroke(self, DC, X1, Y1, X2, Y2, Start, Sweep, Line, Color):
        try:
            GC = UI.GraphicsContext.Create(DC)
            CX = (float(X1) + float(X2)) / 2.0
            CY = (float(Y1) + float(Y2)) / 2.0
            Radius = max(1.0, min(abs(float(X2) - float(X1)), abs(float(Y2) - float(Y1))) / 2.0)
            Extent = -float(Sweep)
            Steps = max(18, int(abs(Extent) / 4))
            if GC is not None:
                Path = GC.CreatePath()
                X, Y = self._Arc_Point(CX, CY, Radius, float(Start))
                Path.MoveToPoint(X, Y)
                for Index in range(1, Steps + 1):
                    Angle = float(Start) + Extent * Index / Steps
                    X, Y = self._Arc_Point(CX, CY, Radius, Angle)
                    Path.AddLineToPoint(X, Y)
                GC.SetPen(UI.Pen(_Color(Color, '#d0d3d4'), max(1, int(Line))))
                GC.StrokePath(Path)
            else:
                DC.SetBrush(UI.TRANSPARENT_BRUSH)
                DC.SetPen(UI.Pen(_Color(Color, '#d0d3d4'), max(1, int(Line))))
                Points = []
                for Index in range(0, Steps + 1):
                    Angle = float(Start) + Extent * Index / Steps
                    X, Y = self._Arc_Point(CX, CY, Radius, Angle)
                    Points.append(UI.Point(int(round(X)), int(round(Y))))
                if len(Points) > 1:
                    DC.DrawLines(Points)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Arc_Stroke -> {E}')
            return False

    def _Draw_Ring_Arc(self, DC, X1, Y1, X2, Y2, Start, Sweep, Ratio, Line, Color, Start_Round=True, End_Round=True):
        try:
            Ratio = max(0.0, min(1.0, float(Ratio)))
            Line = max(1, int(Line))
            if Ratio <= 0.000001:
                return False
            if Ratio >= 0.999999:
                return self._Draw_Full_Ring(DC, X1, Y1, X2, Y2, Line, Color)
            GC = UI.GraphicsContext.Create(DC)
            if GC is None:
                DC.SetBrush(UI.TRANSPARENT_BRUSH)
                DC.SetPen(UI.Pen(_Color(Color, '#1976d2'), Line))
                Extent = -float(Sweep) * Ratio
                DC.DrawEllipticArc(int(X1), int(Y1), int(X2 - X1), int(Y2 - Y1), float(Start), float(Start) + Extent)
                return True
            CX = (float(X1) + float(X2)) / 2.0
            CY = (float(Y1) + float(Y2)) / 2.0
            Radius = max(1.0, min(abs(float(X2) - float(X1)), abs(float(Y2) - float(Y1))) / 2.0)
            Outer = Radius + Line / 2.0
            Inner = max(0.0, Radius - Line / 2.0)
            Extent = -float(Sweep) * Ratio
            Steps = max(18, int(abs(Extent) / 4))
            Path = GC.CreatePath()
            X, Y = self._Arc_Point(CX, CY, Outer, float(Start))
            Path.MoveToPoint(X, Y)
            for Index in range(1, Steps + 1):
                Angle = float(Start) + Extent * Index / Steps
                X, Y = self._Arc_Point(CX, CY, Outer, Angle)
                Path.AddLineToPoint(X, Y)
            for Index in range(Steps, -1, -1):
                Angle = float(Start) + Extent * Index / Steps
                X, Y = self._Arc_Point(CX, CY, Inner, Angle)
                Path.AddLineToPoint(X, Y)
            Path.CloseSubpath()
            GC.SetBrush(UI.Brush(_Color(Color, '#1976d2')))
            GC.SetPen(UI.TRANSPARENT_PEN)
            GC.FillPath(Path)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Ring_Arc -> {E}')
            return False

    def _Draw_Center(self, DC, X1, Y1, X2, Y2, Size_Value, Line, Center_Color, Border_Color, Border_Size):
        try:
            Inner_Pad = Line + max(2, int(Size_Value * 0.05))
            Width = max(0.0, float(X2) - float(X1) - Inner_Pad * 2)
            Height = max(0.0, float(Y2) - float(Y1) - Inner_Pad * 2)
            if Width <= 0 or Height <= 0:
                return False
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Center_Color, '#ffffff')))
                if Border_Size > 0:
                    GC.SetPen(UI.Pen(_Color(Border_Color, '#000000'), Border_Size))
                else:
                    GC.SetPen(UI.TRANSPARENT_PEN)
                GC.DrawEllipse(float(X1) + Inner_Pad, float(Y1) + Inner_Pad, Width, Height)
            else:
                DC.SetBrush(UI.Brush(_Color(Center_Color, '#ffffff')))
                DC.SetPen(UI.Pen(_Color(Border_Color, '#000000'), Border_Size) if Border_Size > 0 else UI.TRANSPARENT_PEN)
                DC.DrawEllipse(int(X1 + Inner_Pad), int(Y1 + Inner_Pad), int(Width), int(Height))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Center -> {E}')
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
            Ratio = self._Ratio()
            self._Draw_Full_Ring(DC, X1, Y1, X2, Y2, Line, Track_Color)
            self._Draw_Ring_Arc(DC, X1, Y1, X2, Y2, 90, 359.9, Ratio, Line, Fill_Color, False, False)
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

    def Get(self):
        try:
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
            self._Store_Value(self._Value)
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self

    def Center(self, Left=None, Top=None):
        try:
            Width = self._Width or self._Size or 0
            Height = self._Height or self._Size or 0
            if Left is not None:
                self._Left = self._CSS_Subtract(Left, self._CSS_Scale(Width, 0.5))
            if Top is not None:
                self._Top = self._CSS_Subtract(Top, self._CSS_Scale(Height, 0.5))
            if Left is not None or Top is not None:
                self._Mode = 'Place'
                self._Apply()
            return [self._CSS_Add(self._Left, self._CSS_Scale(Width, 0.5)), self._CSS_Add(self._Top, self._CSS_Scale(Height, 0.5))]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Center -> {E}')
