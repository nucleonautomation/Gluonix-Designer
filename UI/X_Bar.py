import math
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color

class Bar(Base_Widget):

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
        'Height': None,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Progress': 0,
        'Zero': 'Left',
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
        self._Hover = False
        Base_Widget.__init__(self, Main, *args, **kwargs)

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
        return Widget

    def _Ratio(self):
        try:
            return max(0.0, min(1.0, float(self._Progress) / 100.0))
        except Exception:
            return 0.0

    def _Current_Background(self):
        try:
            if self._Hover and self._Hover_Background not in [None, False, '']:
                return self._Hover_Background
            return self._Get_Background()
        except Exception:
            return self._Get_Background()

    def _Current_Foreground(self):
        try:
            if self._Hover and self._Hover_Foreground not in [None, False, '']:
                return self._Hover_Foreground
            return self._Get_Foreground()
        except Exception:
            return self._Get_Foreground()

    def _Current_Border_Color(self):
        try:
            if self._Hover and self._Hover_Border_Color not in [None, False, '']:
                return self._Hover_Border_Color
            return self._Get_Border_Color()
        except Exception:
            return self._Get_Border_Color()

    def _Draw_Rounded(self, DC, X, Y, Width, Height, Radius, Color):
        try:
            Width = max(0.0, float(Width))
            Height = max(0.0, float(Height))
            if Width <= 0 or Height <= 0:
                return False
            Radius = max(0.0, min(float(Radius), Width / 2.0, Height / 2.0))
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Color, '#000000')))
                GC.SetPen(UI.TRANSPARENT_PEN)
                GC.DrawRoundedRectangle(float(X), float(Y), Width, Height, Radius)
            else:
                DC.SetBrush(UI.Brush(_Color(Color, '#000000')))
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.DrawRoundedRectangle(int(round(X)), int(round(Y)), int(round(Width)), int(round(Height)), int(round(Radius)))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Rounded -> {E}')
            return False

    def _Fill_Box(self, X1, Y1, X2, Y2, Ratio):
        Width = max(0.0, float(X2) - float(X1))
        Height = max(0.0, float(Y2) - float(Y1))
        Zero = str(self._Zero).strip().lower()
        Fill_X1 = float(X1)
        Fill_Y1 = float(Y1)
        Fill_X2 = float(X1) + Width * Ratio
        Fill_Y2 = float(Y2)
        if Zero == 'right':
            Fill_X1 = float(X2) - Width * Ratio
            Fill_X2 = float(X2)
        elif Zero == 'top':
            Fill_X2 = float(X2)
            Fill_Y2 = float(Y1) + Height * Ratio
        elif Zero == 'bottom':
            Fill_X2 = float(X2)
            Fill_Y1 = float(Y2) - Height * Ratio
            Fill_Y2 = float(Y2)
        return Fill_X1, Fill_Y1, Fill_X2, Fill_Y2

    def _Rounded_Limits(self, X1, Y1, X2, Y2, Radius, Y):
        try:
            Width = max(0.0, float(X2) - float(X1))
            Height = max(0.0, float(Y2) - float(Y1))
            Radius = max(0.0, min(float(Radius), Width / 2.0, Height / 2.0))
            if Radius <= 0:
                return float(X1), float(X2)
            Position = float(Y) + 0.5
            Top = float(Y1) + Radius
            Bottom = float(Y2) - Radius
            if Position < Top:
                Distance = Position - Top
                Delta = math.sqrt(max(0.0, Radius * Radius - Distance * Distance))
                return float(X1) + Radius - Delta, float(X2) - Radius + Delta
            if Position > Bottom:
                Distance = Position - Bottom
                Delta = math.sqrt(max(0.0, Radius * Radius - Distance * Distance))
                return float(X1) + Radius - Delta, float(X2) - Radius + Delta
            return float(X1), float(X2)
        except Exception:
            return float(X1), float(X2)

    def _Draw_Fill(self, DC, X1, Y1, X2, Y2, Radius, Ratio, Color):
        try:
            Ratio = max(0.0, min(1.0, float(Ratio)))
            if Ratio <= 0:
                return True
            Width = max(0.0, float(X2) - float(X1))
            Height = max(0.0, float(Y2) - float(Y1))
            if Width <= 0 or Height <= 0:
                return True
            Fill_X1, Fill_Y1, Fill_X2, Fill_Y2 = self._Fill_Box(X1, Y1, X2, Y2, Ratio)
            DC.SetBrush(UI.Brush(_Color(Color, '#000000')))
            DC.SetPen(UI.TRANSPARENT_PEN)
            Radius = max(0.0, min(float(Radius), Width / 2.0, Height / 2.0))
            if Radius <= 0:
                DC.DrawRectangle(int(round(Fill_X1)), int(round(Fill_Y1)), max(1, int(round(Fill_X2 - Fill_X1))), max(1, int(round(Fill_Y2 - Fill_Y1))))
                return True
            Start_Y = int(math.ceil(max(float(Y1), float(Fill_Y1)) - 0.5))
            End_Y = int(math.floor(min(float(Y2), float(Fill_Y2)) - 0.5))
            for Row in range(Start_Y, End_Y + 1):
                Limits = self._Rounded_Limits(X1, Y1, X2, Y2, Radius, Row)
                Left = max(float(Fill_X1), Limits[0])
                Right = min(float(Fill_X2), Limits[1])
                if Right <= Left:
                    continue
                Draw_Left = int(math.ceil(Left - 0.5))
                Draw_Right = int(math.floor(Right - 0.5))
                if Draw_Right >= Draw_Left:
                    DC.DrawRectangle(Draw_Left, Row, max(1, Draw_Right - Draw_Left + 1), 1)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Fill -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            Width = max(0, Size.width)
            Height = max(0, Size.height)
            Border = max(0, int(self._Number(self._Border_Size)))
            Padding = max(0, int(self._Number(self._Padding)))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Background = self._Current_Background()
            Foreground = self._Current_Foreground()
            Border_Color = self._Current_Border_Color()
            if Border > 0:
                self._Draw_Rounded(DC, 0, 0, Width, Height, Radius, Border_Color)
            X1 = Border + Padding
            Y1 = Border + Padding
            X2 = Width - Border - Padding
            Y2 = Height - Border - Padding
            Inner_Width = max(0, X2 - X1)
            Inner_Height = max(0, Y2 - Y1)
            Inner_Radius = max(0, Radius - Border - Padding)
            self._Draw_Rounded(DC, X1, Y1, Inner_Width, Inner_Height, Inner_Radius, Background)
            self._Draw_Fill(DC, X1, Y1, X2, Y2, Inner_Radius, self._Ratio(), Foreground)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def Get(self):
        try:
            return self._Progress
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value):
        try:
            self._Progress = max(0, min(100, self._Number(Value)))
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def On_Hover_In(self, E=None):
        try:
            self._Hover = True
            self._Apply()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> On_Hover_In -> {E}')

    def On_Hover_Out(self, E=None):
        try:
            self._Hover = False
            self._Apply()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> On_Hover_Out -> {E}')
