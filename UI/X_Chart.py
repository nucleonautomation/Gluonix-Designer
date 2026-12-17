from copy import deepcopy
import math
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Text

class Chart(Base_Widget):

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
        'Width': 900,
        'Height': 500,
        'Canvas_Width': 900,
        'Canvas_Height': 500,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Chart_Type': 'Bar',
        'Direction': 'Bottom_To_Top',
        'Title': '',
        'Labels': [],
        'Series': [],
        'Plot': False,
        'Pie': [],
        'Axis': True,
        'Axis_X': True,
        'Axis_Y': True,
        'Axis_Text': True,
        'Value_Ticks': False,
        'Y_Ticks': False,
        'Tick_Count': 5,
        'Grid': True,
        'Legend': True,
        'Tooltip': True,
        'Tooltip_Background': '#111827',
        'Tooltip_Foreground': '#ffffff',
        'Tooltip_Border_Color': '#111827',
        'Text': False,
        'Text_Size': 10,
        'Title_Size': 14,
        'Legend_Size': 10,
        'Axis_Size': 10,
        'Font_Family': 'Helvetica',
        'Bar_Gap': 0.18,
        'Group_Gap': 0.18,
        'Line_Width': 3,
        'Point_Size': 5,
        'Pie_Donut': 0,
        'Pie_Start_Angle': -90,
        'Margin_Left': 70,
        'Margin_Right': 30,
        'Margin_Top': 55,
        'Margin_Bottom': 60,
        'Grid_Color': '#e5e7eb',
        'Axis_Color': '#111827',
        'Text_Color': '#111827',
        'Tooltip_Delay': 0.4,
        'Palette': ['#2563eb', '#16a34a', '#dc2626', '#ca8a04', '#9333ea', '#0891b2', '#be185d', '#0f172a'],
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
        'Aspect_Ratio': True,
    }

    def __init__(self, Main, *args, **kwargs):
        self._Plot_Hits = []
        self._Hover_Items = []
        self._Tooltip_Text = False
        self._Tooltip_Position = (0, 0)
        super().__init__(Main, *args, **kwargs)

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_MOTION, self._On_Mouse_Move)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self._On_Mouse_Leave)
        return Widget

    def _Int(self, Value, Default=0):
        try:
            return int(round(float(Value)))
        except Exception:
            return int(Default)

    def _Font(self, Size=None, Weight=None):
        try:
            Size_Value = self._Int(self._Text_Size if Size is None else Size, 12)
            Weight_Value = self._Font_Weight_Value(Weight)
            Family = self._GUI.Font_Family_Value(self._Font_Family)
            return _Font(max(1, Size_Value), Weight_Value, Family)
        except Exception:
            return _Font(12, 'normal', 'Helvetica')

    def _Font_Weight_Value(self, Value=None):
        try:
            Value = getattr(self, '_Font_Weight', 'normal') if Value is None else Value
            Text = str(Value).strip().lower()
            if Text in ['bold', '700', '800', '900', 'heavy', 'black', 'semibold']:
                return 'bold'
            return 'normal'
        except Exception:
            return 'normal'

    def _Get_Text_Color(self):
        try:
            return self._Text_Color if self._Text_Color not in [None, False, ''] else self._Foreground
        except Exception:
            return '#111827'

    def _Chart_Type_Value(self, Value=None):
        try:
            Text = str(self._Chart_Type if Value is None else Value).strip().lower().replace('-', '_').replace(' ', '_')
            if Text in ['line', 'lines']:
                return 'Line'
            if Text in ['pie', 'donut', 'doughnut']:
                return 'Pie'
            return 'Bar'
        except Exception:
            return 'Bar'

    def _Direction_Value(self, Value=None):
        try:
            Text = str(self._Direction if Value is None else Value).strip().lower().replace('-', '_').replace(' ', '_')
            Map = {'left_to_right': 'Left_To_Right', 'right_to_left': 'Right_To_Left', 'top_to_bottom': 'Top_To_Bottom', 'bottom_to_top': 'Bottom_To_Top', 'horizontal': 'Left_To_Right', 'vertical': 'Bottom_To_Top'}
            return Map.get(Text, 'Bottom_To_Top')
        except Exception:
            return 'Bottom_To_Top'

    def _Normalize_Labels(self, Labels=None):
        try:
            Value = self._Labels if Labels is None else Labels
            if Value in [None, False]:
                return []
            return [str(Each) for Each in list(Value)]
        except Exception:
            return []

    def _Normalize_Values(self, Values):
        try:
            Result = []
            if Values in [None, False, '']:
                return Result
            for Each in list(Values):
                try:
                    Result.append(float(Each))
                except Exception:
                    Result.append(0.0)
            return Result
        except Exception:
            return []

    def _Normalize_Series(self, Series=None):
        try:
            Value = self._Series if Series is None else Series
            Result = []
            if Value in [None, False, '']:
                return Result
            if isinstance(Value, dict):
                for Index, Key in enumerate(Value):
                    Result.append({'Name': str(Key), 'Values': self._Normalize_Values(Value[Key]), 'Color': self._Palette_Color(Index)})
                return Result
            if isinstance(Value, (list, tuple)):
                if len(Value) == 0:
                    return Result
                if all(isinstance(Each, (int, float)) for Each in Value):
                    return [{'Name': 'Value', 'Values': self._Normalize_Values(Value), 'Color': self._Palette_Color(0)}]
                for Index, Item in enumerate(Value):
                    if isinstance(Item, dict):
                        Name = Item.get('Name', Item.get('name', f'Series {Index + 1}'))
                        Values = Item.get('Values', Item.get('values', []))
                        Color = Item.get('Color', Item.get('color', self._Palette_Color(Index)))
                        Result.append({'Name': str(Name), 'Values': self._Normalize_Values(Values), 'Color': Color if Color not in [None, False, ''] else self._Palette_Color(Index)})
                    elif isinstance(Item, (list, tuple)):
                        Result.append({'Name': f'Series {Index + 1}', 'Values': self._Normalize_Values(Item), 'Color': self._Palette_Color(Index)})
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Normalize_Series -> {E}')
            return []

    def _Normalize_Pie(self, Pie=None):
        try:
            Value = self._Pie if Pie is None else Pie
            Result = []
            if Value in [None, False, '']:
                Series = self._Normalize_Series()
                Labels = self._Normalize_Labels()
                if len(Series) > 0:
                    for Index, Number in enumerate(Series[0]['Values']):
                        Label = Labels[Index] if Index < len(Labels) else f'Item {Index + 1}'
                        Result.append({'Name': Label, 'Value': float(Number), 'Color': self._Palette_Color(Index)})
                return Result
            if isinstance(Value, dict):
                for Index, Key in enumerate(Value):
                    Result.append({'Name': str(Key), 'Value': float(Value[Key]), 'Color': self._Palette_Color(Index)})
                return Result
            if isinstance(Value, (list, tuple)):
                for Index, Item in enumerate(Value):
                    if isinstance(Item, dict):
                        Name = Item.get('Name', Item.get('name', f'Item {Index + 1}'))
                        Value_Item = Item.get('Value', Item.get('value', 0))
                        Color = Item.get('Color', Item.get('color', self._Palette_Color(Index)))
                        Result.append({'Name': str(Name), 'Value': float(Value_Item), 'Color': Color if Color not in [None, False, ''] else self._Palette_Color(Index)})
                    else:
                        Result.append({'Name': f'Item {Index + 1}', 'Value': float(Item), 'Color': self._Palette_Color(Index)})
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Normalize_Pie -> {E}')
            return []

    def _Palette_Color(self, Index):
        try:
            Palette = self._Palette if isinstance(self._Palette, (list, tuple)) and len(self._Palette) > 0 else self._Config_Default['Palette']
            return Palette[int(Index) % len(Palette)]
        except Exception:
            return '#2563eb'

    def _Format_Number(self, Value):
        try:
            Number = float(Value)
            if abs(Number - int(Number)) < 0.000001:
                return str(int(Number))
            return str(round(Number, 2)).rstrip('0').rstrip('.')
        except Exception:
            return str(Value)

    def _Custom_Tick_List(self, Value, Min_Value, Max_Value):
        try:
            if Value in [None, False, '']:
                return False
            Ticks = []
            for Each in list(Value):
                Number = float(Each)
                if Number >= Min_Value and Number <= Max_Value:
                    Ticks.append(Number)
            return Ticks if len(Ticks) > 0 else False
        except Exception:
            return False

    def _Tick_List(self, Min_Value, Max_Value, Custom=False):
        try:
            if Custom not in [None, False, '']:
                Ticks = self._Custom_Tick_List(Custom, Min_Value, Max_Value)
                if Ticks:
                    return Ticks
            Count = max(1, int(self._Number(self._Tick_Count, 5)))
            if abs(Max_Value - Min_Value) < 0.000001:
                return [Min_Value]
            return [Min_Value + (Max_Value - Min_Value) * Index / Count for Index in range(Count + 1)]
        except Exception:
            return [0, 1]

    def _Domain(self, Values):
        try:
            Data = [float(Each) for Each in Values]
            if len(Data) == 0:
                return 0, 1
            Min_Value = min(Data)
            Max_Value = max(Data)
            if Min_Value > 0:
                Min_Value = 0
            if Max_Value < 0:
                Max_Value = 0
            if abs(Max_Value - Min_Value) < 0.000001:
                Max_Value = Min_Value + 1
            Padding = (Max_Value - Min_Value) * 0.06
            return Min_Value - Padding, Max_Value + Padding
        except Exception:
            return 0, 1

    def _Base_Value(self, Min_Value, Max_Value):
        try:
            if Min_Value <= 0 <= Max_Value:
                return 0
            return Min_Value
        except Exception:
            return 0

    def _Plot_Box(self, Width, Height):
        try:
            Left = max(0, int(self._Number(self._Margin_Left, 70)))
            Top = max(0, int(self._Number(self._Margin_Top, 55)))
            Right = max(Left + 1, int(Width - self._Number(self._Margin_Right, 30)))
            Bottom = max(Top + 1, int(Height - self._Number(self._Margin_Bottom, 60)))
            return Left, Top, Right, Bottom
        except Exception:
            return 70, 55, max(71, Width - 30), max(56, Height - 60)

    def _Value_To_Y(self, Value, Min_Value, Max_Value, Top, Bottom, Direction=None):
        try:
            Direction = self._Direction_Value(Direction)
            Ratio = (float(Value) - Min_Value) / (Max_Value - Min_Value)
            Ratio = max(0.0, min(1.0, Ratio))
            if Direction == 'Top_To_Bottom':
                return Top + Ratio * (Bottom - Top)
            return Bottom - Ratio * (Bottom - Top)
        except Exception:
            return Bottom

    def _Value_To_X(self, Value, Min_Value, Max_Value, Left, Right, Direction=None):
        try:
            Direction = self._Direction_Value(Direction)
            Ratio = (float(Value) - Min_Value) / (Max_Value - Min_Value)
            Ratio = max(0.0, min(1.0, Ratio))
            if Direction == 'Right_To_Left':
                return Right - Ratio * (Right - Left)
            return Left + Ratio * (Right - Left)
        except Exception:
            return Left

    def _Draw_Text(self, DC, Text, X, Y, Size=None, Weight='normal', Color=None, Anchor='center', Angle=0):
        try:
            Text = _Text(Text)
            DC.SetFont(self._Font(Size, Weight))
            DC.SetTextForeground(_Color(Color if Color is not None else self._Get_Text_Color(), '#111827'))
            Width, Height = DC.GetTextExtent(Text)
            Anchor_Text = str(Anchor or 'center').lower()
            Draw_X = X - Width / 2
            Draw_Y = Y - Height / 2
            if 'w' in Anchor_Text:
                Draw_X = X
            if 'e' in Anchor_Text:
                Draw_X = X - Width
            if 'n' in Anchor_Text:
                Draw_Y = Y
            if 's' in Anchor_Text:
                Draw_Y = Y - Height
            if Angle:
                DC.DrawRotatedText(Text, int(round(Draw_X)), int(round(Draw_Y)), float(Angle))
            else:
                DC.DrawText(Text, int(round(Draw_X)), int(round(Draw_Y)))
            return True
        except Exception:
            return False

    def _Draw_Rect(self, DC, X1, Y1, X2, Y2, Fill, Outline=None, Width=1):
        try:
            Left = int(round(min(X1, X2)))
            Top = int(round(min(Y1, Y2)))
            W = max(1, int(round(abs(X2 - X1))))
            H = max(1, int(round(abs(Y2 - Y1))))
            DC.SetBrush(UI.Brush(_Color(Fill, '#ffffff')) if Fill not in [None, False, '', 'transparent', 'transparency'] else UI.TRANSPARENT_BRUSH)
            DC.SetPen(UI.Pen(_Color(Outline if Outline is not None else Fill, '#000000'), max(1, int(round(float(Width))))) if Outline not in [None, False, '', 'transparent', 'transparency'] else UI.TRANSPARENT_PEN)
            DC.DrawRectangle(Left, Top, W, H)
            return True
        except Exception:
            return False

    def _Draw_Line_Segment(self, DC, X1, Y1, X2, Y2, Color, Width=1):
        try:
            DC.SetPen(UI.Pen(_Color(Color, '#000000'), max(1, int(round(float(Width))))))
            DC.DrawLine(int(round(X1)), int(round(Y1)), int(round(X2)), int(round(Y2)))
            return True
        except Exception:
            return False

    def _Draw_Circle(self, DC, X, Y, Radius, Fill, Outline=None, Width=1):
        try:
            DC.SetBrush(UI.Brush(_Color(Fill, '#ffffff')) if Fill not in [None, False, '', 'transparent', 'transparency'] else UI.TRANSPARENT_BRUSH)
            DC.SetPen(UI.Pen(_Color(Outline if Outline is not None else Fill, '#000000'), max(1, int(round(float(Width))))) if Outline not in [None, False, '', 'transparent', 'transparency'] else UI.TRANSPARENT_PEN)
            DC.DrawCircle(int(round(X)), int(round(Y)), max(1, int(round(Radius))))
            return True
        except Exception:
            return False

    def _Draw_Title(self, DC, Width):
        try:
            if self._Title not in [None, False, '']:
                self._Draw_Text(DC, self._Title, Width / 2, 15, self._Title_Size, 'bold', self._Get_Text_Color(), 'n')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Title -> {E}')
            return False

    def _Draw_Legend(self, DC, Items, Width):
        try:
            if not self._Legend:
                return True
            X = max(10, Width - int(self._Number(self._Margin_Right, 30)) - 125)
            Y = 18
            for Index, Item in enumerate(Items):
                Name = Item.get('Name', f'Item {Index + 1}')
                Color = Item.get('Color', self._Palette_Color(Index))
                Row_Y = Y + Index * 18
                self._Draw_Rect(DC, X, Row_Y, X + 10, Row_Y + 10, Color, Color)
                self._Draw_Text(DC, Name, X + 16, Row_Y + 5, self._Legend_Size, 'normal', self._Get_Text_Color(), 'w')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Legend -> {E}')
            return False

    def _Draw_Axis_Vertical(self, DC, Labels, Min_Value, Max_Value, Left, Top, Right, Bottom):
        try:
            if not self._Axis:
                return True
            Ticks = self._Tick_List(Min_Value, Max_Value, self._Y_Ticks if self._Y_Ticks not in [None, False, ''] else self._Value_Ticks)
            for Value in Ticks:
                Y = self._Value_To_Y(Value, Min_Value, Max_Value, Top, Bottom)
                if self._Grid:
                    self._Draw_Line_Segment(DC, Left, Y, Right, Y, self._Grid_Color, 1)
                if self._Axis_Text and self._Axis_Y:
                    self._Draw_Text(DC, self._Format_Number(Value), Left - 8, Y, self._Axis_Size, 'normal', self._Get_Text_Color(), 'e')
            if self._Axis_X:
                self._Draw_Line_Segment(DC, Left, Bottom, Right, Bottom, self._Axis_Color, 1)
            if self._Axis_Y:
                self._Draw_Line_Segment(DC, Left, Top, Left, Bottom, self._Axis_Color, 1)
            Count = max(1, len(Labels))
            for Index, Label in enumerate(Labels):
                X = Left + (Index + 0.5) * (Right - Left) / Count
                if self._Axis_Text and self._Axis_X:
                    self._Draw_Text(DC, Label, X, Bottom + 10, self._Axis_Size, 'normal', self._Get_Text_Color(), 'n')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Axis_Vertical -> {E}')
            return False

    def _Draw_Axis_Horizontal(self, DC, Labels, Min_Value, Max_Value, Left, Top, Right, Bottom):
        try:
            if not self._Axis:
                return True
            Ticks = self._Tick_List(Min_Value, Max_Value, self._Value_Ticks)
            for Value in Ticks:
                X = self._Value_To_X(Value, Min_Value, Max_Value, Left, Right)
                if self._Grid:
                    self._Draw_Line_Segment(DC, X, Top, X, Bottom, self._Grid_Color, 1)
                if self._Axis_Text and self._Axis_X:
                    self._Draw_Text(DC, self._Format_Number(Value), X, Bottom + 10, self._Axis_Size, 'normal', self._Get_Text_Color(), 'n')
            if self._Axis_X:
                self._Draw_Line_Segment(DC, Left, Bottom, Right, Bottom, self._Axis_Color, 1)
            if self._Axis_Y:
                self._Draw_Line_Segment(DC, Left, Top, Left, Bottom, self._Axis_Color, 1)
            Count = max(1, len(Labels))
            for Index, Label in enumerate(Labels):
                Y = Top + (Index + 0.5) * (Bottom - Top) / Count
                if self._Axis_Text and self._Axis_Y:
                    self._Draw_Text(DC, Label, Left - 8, Y, self._Axis_Size, 'normal', self._Get_Text_Color(), 'e')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Axis_Horizontal -> {E}')
            return False

    def _Tooltip_Format(self, Type, Label='', Series='', Value=0, Percent=None):
        try:
            Lines = []
            if Type == 'Pie':
                Lines.append(str(Label))
                Lines.append(self._Format_Number(Value))
                if Percent is not None:
                    Lines.append(str(round(float(Percent), 1)).rstrip('0').rstrip('.') + '%')
            else:
                if Series not in [None, False, '']:
                    Lines.append(str(Series))
                if Label not in [None, False, '']:
                    Lines.append(str(Label) + ': ' + self._Format_Number(Value))
                else:
                    Lines.append('Value: ' + self._Format_Number(Value))
            return '\n'.join(Lines)
        except Exception:
            return str(Value)

    def _Hover_Register_Rect(self, X1, Y1, X2, Y2, Text):
        self._Hover_Items.append({'Type': 'Rect', 'Box': (min(X1, X2), min(Y1, Y2), max(X1, X2), max(Y1, Y2)), 'Text': Text})

    def _Hover_Register_Circle(self, X, Y, Radius, Text):
        self._Hover_Items.append({'Type': 'Circle', 'Center': (X, Y), 'Radius': Radius, 'Text': Text})

    def _Hover_Register_Pie(self, X, Y, Radius, Inner, Start, End, Text):
        self._Hover_Items.append({'Type': 'Pie', 'Center': (X, Y), 'Radius': Radius, 'Inner': Inner, 'Start': Start, 'End': End, 'Text': Text})

    def _Hit_Test(self, X, Y):
        try:
            for Item in reversed(self._Hover_Items):
                Type = Item.get('Type')
                if Type == 'Rect':
                    X1, Y1, X2, Y2 = Item['Box']
                    if X >= X1 and X <= X2 and Y >= Y1 and Y <= Y2:
                        return Item.get('Text', False)
                elif Type == 'Circle':
                    CX, CY = Item['Center']
                    Radius = Item['Radius']
                    if (X - CX) ** 2 + (Y - CY) ** 2 <= Radius ** 2:
                        return Item.get('Text', False)
                elif Type == 'Pie':
                    CX, CY = Item['Center']
                    Radius = Item['Radius']
                    Inner = Item['Inner']
                    Distance = math.sqrt((X - CX) ** 2 + (Y - CY) ** 2)
                    if Distance >= Inner and Distance <= Radius:
                        Angle = math.degrees(math.atan2(Y - CY, X - CX))
                        if self._Angle_In_Range(Angle, Item['Start'], Item['End']):
                            return Item.get('Text', False)
            return False
        except Exception:
            return False

    def _Angle_In_Range(self, Angle, Start, End):
        try:
            Angle = Angle % 360
            Start = Start % 360
            End = End % 360
            if abs((End - Start) % 360) < 0.000001:
                return True
            if Start <= End:
                return Angle >= Start and Angle <= End
            return Angle >= Start or Angle <= End
        except Exception:
            return False

    def _On_Mouse_Move(self, Event=None):
        try:
            if not self._Tooltip or getattr(self, '_Disable', False):
                return
            X = Event.GetX()
            Y = Event.GetY()
            Text = self._Hit_Test(X, Y)
            Old_Text = self._Tooltip_Text
            Old_Position = self._Tooltip_Position
            self._Tooltip_Text = Text
            self._Tooltip_Position = (X, Y)
            if Old_Text != self._Tooltip_Text or Old_Position != self._Tooltip_Position:
                if self._Widget is not None:
                    self._Widget.Refresh(False)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Mouse_Move -> {E}')

    def _On_Mouse_Leave(self, Event=None):
        try:
            if self._Tooltip_Text:
                self._Tooltip_Text = False
                if self._Widget is not None:
                    self._Widget.Refresh(False)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Mouse_Leave -> {E}')

    def _Draw_Tooltip(self, DC, Size):
        try:
            if not self._Tooltip or not self._Tooltip_Text or getattr(self, '_Disable', False):
                return True
            Lines = str(self._Tooltip_Text).split('\n')
            DC.SetFont(self._Font(self._Axis_Size, 'normal'))
            Width = 0
            Height = 0
            Line_Height = 0
            for Line in Lines:
                Text_Width, Text_Height = DC.GetTextExtent(Line)
                Width = max(Width, Text_Width)
                Line_Height = max(Line_Height, Text_Height)
            Height = max(1, Line_Height) * len(Lines)
            Pad_X = 8
            Pad_Y = 6
            X, Y = self._Tooltip_Position
            X = X + 14
            Y = Y + 14
            Box_Width = Width + Pad_X * 2
            Box_Height = Height + Pad_Y * 2
            if X + Box_Width > Size.width:
                X = max(0, Size.width - Box_Width - 4)
            if Y + Box_Height > Size.height:
                Y = max(0, Size.height - Box_Height - 4)
            self._Draw_Rect(DC, X, Y, X + Box_Width, Y + Box_Height, self._Tooltip_Background, self._Tooltip_Border_Color, 1)
            for Index, Line in enumerate(Lines):
                self._Draw_Text(DC, Line, X + Pad_X, Y + Pad_Y + Index * Line_Height, self._Axis_Size, 'normal', self._Tooltip_Foreground, 'nw')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Tooltip -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            self._Hover_Items = []
            Width = max(1, int(Size.width))
            Height = max(1, int(Size.height))
            self._Canvas_Width = Width
            self._Canvas_Height = Height
            if isinstance(self._Plot, dict):
                from .X_Chart_Plot import _Draw_Plot
                try:
                    Plot_DC = UI.GCDC(DC)
                except Exception:
                    Plot_DC = DC
                _Draw_Plot(self, Plot_DC, Width, Height)
                self._Draw_Tooltip(Plot_DC, Size)
                return True
            self._Draw_Title(DC, Width)
            Type = self._Chart_Type_Value()
            if Type == 'Pie':
                self._Draw_Pie(DC, Width, Height)
            elif Type == 'Line':
                self._Draw_Line(DC, Width, Height)
            else:
                self._Draw_Bar(DC, Width, Height)
            self._Draw_Tooltip(DC, Size)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Draw_Bar(self, DC, Width, Height):
        try:
            Labels = self._Normalize_Labels()
            Series = self._Normalize_Series()
            Count = max(len(Labels), max([len(Each['Values']) for Each in Series] or [0]), 1)
            while len(Labels) < Count:
                Labels.append(f'Item {len(Labels) + 1}')
            Values = []
            for Each in Series:
                Values.extend(Each['Values'])
            Min_Value, Max_Value = self._Domain(Values)
            Left, Top, Right, Bottom = self._Plot_Box(Width, Height)
            Direction = self._Direction_Value()
            if Direction in ['Left_To_Right', 'Right_To_Left']:
                self._Draw_Axis_Horizontal(DC, Labels, Min_Value, Max_Value, Left, Top, Right, Bottom)
                self._Draw_Bar_Horizontal(DC, Labels, Series, Min_Value, Max_Value, Left, Top, Right, Bottom, Direction)
            else:
                self._Draw_Axis_Vertical(DC, Labels, Min_Value, Max_Value, Left, Top, Right, Bottom)
                self._Draw_Bar_Vertical(DC, Labels, Series, Min_Value, Max_Value, Left, Top, Right, Bottom, Direction)
            self._Draw_Legend(DC, Series, Width)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Bar -> {E}')
            return False

    def _Draw_Bar_Vertical(self, DC, Labels, Series, Min_Value, Max_Value, Left, Top, Right, Bottom, Direction):
        try:
            Count = max(1, len(Labels))
            Series_Count = max(1, len(Series))
            Plot_Width = max(1, Right - Left)
            Group_Width = Plot_Width / Count
            Group_Gap = Group_Width * max(0, min(0.8, float(self._Number(self._Group_Gap, 0.18))))
            Slot = max(1, Group_Width - Group_Gap)
            Bar_Width = max(1, Slot / Series_Count * (1 - max(0, min(0.8, float(self._Number(self._Bar_Gap, 0.18))))))
            Base = self._Value_To_Y(self._Base_Value(Min_Value, Max_Value), Min_Value, Max_Value, Top, Bottom, Direction)
            for Series_Index, Each in enumerate(Series):
                Color = Each.get('Color', self._Palette_Color(Series_Index))
                for Index, Value in enumerate(Each['Values']):
                    Center = Left + Index * Group_Width + Group_Width / 2
                    Start_X = Center - Slot / 2 + Series_Index * Slot / Series_Count + (Slot / Series_Count - Bar_Width) / 2
                    End_X = Start_X + Bar_Width
                    Y = self._Value_To_Y(Value, Min_Value, Max_Value, Top, Bottom, Direction)
                    Y1 = min(Y, Base)
                    Y2 = max(Y, Base)
                    self._Draw_Rect(DC, Start_X, Y1, End_X, Y2, Color, Color)
                    Label = Labels[Index] if Index < len(Labels) else ''
                    self._Hover_Register_Rect(Start_X, Y1, End_X, Y2, self._Tooltip_Format('Bar', Label, Each.get('Name', ''), Value))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Bar_Vertical -> {E}')
            return False

    def _Draw_Bar_Horizontal(self, DC, Labels, Series, Min_Value, Max_Value, Left, Top, Right, Bottom, Direction):
        try:
            Count = max(1, len(Labels))
            Series_Count = max(1, len(Series))
            Plot_Height = max(1, Bottom - Top)
            Group_Height = Plot_Height / Count
            Group_Gap = Group_Height * max(0, min(0.8, float(self._Number(self._Group_Gap, 0.18))))
            Slot = max(1, Group_Height - Group_Gap)
            Bar_Height = max(1, Slot / Series_Count * (1 - max(0, min(0.8, float(self._Number(self._Bar_Gap, 0.18))))))
            Base = self._Value_To_X(self._Base_Value(Min_Value, Max_Value), Min_Value, Max_Value, Left, Right, Direction)
            for Series_Index, Each in enumerate(Series):
                Color = Each.get('Color', self._Palette_Color(Series_Index))
                for Index, Value in enumerate(Each['Values']):
                    Center = Top + Index * Group_Height + Group_Height / 2
                    Start_Y = Center - Slot / 2 + Series_Index * Slot / Series_Count + (Slot / Series_Count - Bar_Height) / 2
                    End_Y = Start_Y + Bar_Height
                    X = self._Value_To_X(Value, Min_Value, Max_Value, Left, Right, Direction)
                    X1 = min(X, Base)
                    X2 = max(X, Base)
                    self._Draw_Rect(DC, X1, Start_Y, X2, End_Y, Color, Color)
                    Label = Labels[Index] if Index < len(Labels) else ''
                    self._Hover_Register_Rect(X1, Start_Y, X2, End_Y, self._Tooltip_Format('Bar', Label, Each.get('Name', ''), Value))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Bar_Horizontal -> {E}')
            return False

    def _Draw_Line(self, DC, Width, Height):
        try:
            Labels = self._Normalize_Labels()
            Series = self._Normalize_Series()
            Count = max(len(Labels), max([len(Each['Values']) for Each in Series] or [0]), 1)
            while len(Labels) < Count:
                Labels.append(f'Item {len(Labels) + 1}')
            Values = []
            for Each in Series:
                Values.extend(Each['Values'])
            Min_Value, Max_Value = self._Domain(Values)
            Left, Top, Right, Bottom = self._Plot_Box(Width, Height)
            Direction = self._Direction_Value()
            self._Draw_Axis_Vertical(DC, Labels, Min_Value, Max_Value, Left, Top, Right, Bottom)
            for Series_Index, Each in enumerate(Series):
                Color = Each.get('Color', self._Palette_Color(Series_Index))
                Last = None
                for Index, Value in enumerate(Each['Values']):
                    X = Left + (Index / max(1, Count - 1)) * (Right - Left) if Count > 1 else (Left + Right) / 2
                    Y = self._Value_To_Y(Value, Min_Value, Max_Value, Top, Bottom, Direction)
                    if Last is not None:
                        self._Draw_Line_Segment(DC, Last[0], Last[1], X, Y, Color, self._Line_Width)
                    Radius = max(1, self._Number(self._Point_Size, 5))
                    self._Draw_Circle(DC, X, Y, Radius, Color, Color)
                    Label = Labels[Index] if Index < len(Labels) else ''
                    self._Hover_Register_Circle(X, Y, Radius + 4, self._Tooltip_Format('Line', Label, Each.get('Name', ''), Value))
                    Last = (X, Y)
            self._Draw_Legend(DC, Series, Width)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Line -> {E}')
            return False

    def _Draw_Pie_Wedge(self, DC, Center_X, Center_Y, Radius, Start, End, Color):
        try:
            Points = [(int(round(Center_X)), int(round(Center_Y)))]
            Extent = End - Start
            Steps = max(8, int(abs(Extent) / 4))
            for Step in range(Steps + 1):
                Angle = math.radians(Start + Extent * Step / Steps)
                X = Center_X + math.cos(Angle) * Radius
                Y = Center_Y + math.sin(Angle) * Radius
                Points.append((int(round(X)), int(round(Y))))
            DC.SetBrush(UI.Brush(_Color(Color, '#2563eb')))
            DC.SetPen(UI.Pen(_Color(self._Get_Background(), '#ffffff'), 1))
            DC.DrawPolygon(Points)
            return True
        except Exception:
            return False

    def _Draw_Pie(self, DC, Width, Height):
        try:
            Pie = [Each for Each in self._Normalize_Pie() if float(Each.get('Value', 0)) > 0]
            Total = sum(float(Each.get('Value', 0)) for Each in Pie)
            if Total <= 0:
                self._Draw_Legend(DC, Pie, Width)
                return True
            Left, Top, Right, Bottom = self._Plot_Box(Width, Height)
            Center_X = Width / 2
            Center_Y = (Top + Bottom) / 2 + 10
            Radius = max(1, min(Right - Left, Bottom - Top) / 2)
            Donut = max(0.0, min(0.85, float(self._Number(self._Pie_Donut, 0))))
            Inner = Radius * Donut
            Start = float(self._Number(self._Pie_Start_Angle, -90))
            for Index, Each in enumerate(Pie):
                Value = float(Each.get('Value', 0))
                Extent = 360.0 * Value / Total
                End = Start + Extent
                Color = Each.get('Color', self._Palette_Color(Index))
                self._Draw_Pie_Wedge(DC, Center_X, Center_Y, Radius, Start, End, Color)
                Text = self._Tooltip_Format('Pie', Each.get('Name', f'Item {Index + 1}'), '', Value, 100.0 * Value / Total)
                self._Hover_Register_Pie(Center_X, Center_Y, Radius, Inner, Start, End, Text)
                if self._Text:
                    Mid = math.radians(Start + Extent / 2)
                    Text_X = Center_X + math.cos(Mid) * Radius * 0.68
                    Text_Y = Center_Y + math.sin(Mid) * Radius * 0.68
                    self._Draw_Text(DC, Each.get('Name', ''), Text_X, Text_Y, self._Text_Size, 'normal', self._Get_Text_Color(), 'center')
                Start = End
            if Donut > 0:
                self._Draw_Circle(DC, Center_X, Center_Y, Inner, self._Get_Background(), self._Get_Background())
            self._Draw_Legend(DC, Pie, Width)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Pie -> {E}')
            return False

    def Clear(self):
        try:
            self._Plot = False
            self._Plot_Hits = []
            self._Labels = []
            self._Series = []
            self._Pie = []
            self.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')
            return False

    def Refresh(self):
        try:
            self._Apply()
            if self._Widget is not None:
                self._Widget.Refresh(False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')
            return False

    def Grab(self, Path=False):
        try:
            if hasattr(self._GUI, 'Grab_Widget'):
                return self._GUI.Grab_Widget(Path=Path, Widget=self)
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Grab -> {E}')
            return False

    def Set(self, Labels=None, Series=None, Pie=None, Type=None, Direction=None):
        try:
            self._Plot = False
            if Labels is not None:
                self._Labels = deepcopy(Labels)
            if Series is not None:
                self._Series = deepcopy(Series)
            if Pie is not None:
                self._Pie = deepcopy(Pie)
            if Type is not None:
                self._Chart_Type = self._Chart_Type_Value(Type)
            if Direction is not None:
                self._Direction = self._Direction_Value(Direction)
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Add_Series(self, Name='Series', Values=None, Color=None):
        try:
            if Values is None:
                Values = []
            if not isinstance(self._Series, list):
                self._Series = []
            self._Series.append({'Name': str(Name), 'Values': self._Normalize_Values(Values), 'Color': Color if Color is not None else self._Palette_Color(len(self._Series))})
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Series -> {E}')

    def Plot(self, Data=None):
        # Numeric plots preserve actual X positions and missing observations.
        if Data is None:
            return deepcopy(self._Plot)
        from .X_Chart_Plot import _Require_Plot
        if Data is not False:
            _Require_Plot(Data)
        self._Plot_Hits = []
        self._Tooltip_Text = False
        return self.Config(Plot=Data)

    def Plot_Hit(self, X, Y, Radius=18):
        from .X_Chart_Plot import _Finite
        if not all(_Finite(Value) for Value in (X, Y, Radius)) or Radius < 0:
            raise ValueError('Plot_Hit requires finite coordinates and a nonnegative radius')
        if not isinstance(self._Plot, dict):
            return None
        Hits = [Item for Item in reversed(self._Plot_Hits) if Item.get('Key')]
        Hit = min(Hits, key=lambda Item:(Item['Pixel_X'] - X) ** 2 + (Item['Pixel_Y'] - Y) ** 2, default=None)
        return deepcopy(Hit) if Hit and (Hit['Pixel_X'] - X) ** 2 + (Hit['Pixel_Y'] - Y) ** 2 <= Radius ** 2 else None

    def Direction(self, Value=None):
        try:
            if Value is None:
                return self._Direction_Value()
            self._Direction = self._Direction_Value(Value)
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Direction -> {E}')

    def Export(self):
        try:
            return {'Type': self._Chart_Type_Value(), 'Direction': self._Direction_Value(), 'Labels': deepcopy(self._Labels), 'Series': deepcopy(self._Series), 'Pie': deepcopy(self._Pie), 'Config': self.Config_Get(*self._Config.keys())}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export -> {E}')
            return {}

    def Import(self, Data):
        try:
            if not isinstance(Data, dict):
                return False
            self._Plot = False
            if 'Config' in Data and isinstance(Data['Config'], dict):
                self.Config(**Data['Config'])
            if 'Type' in Data:
                self._Chart_Type = self._Chart_Type_Value(Data['Type'])
            if 'Direction' in Data:
                self._Direction = self._Direction_Value(Data['Direction'])
            if 'Labels' in Data:
                self._Labels = deepcopy(Data['Labels'])
            if 'Series' in Data:
                self._Series = deepcopy(Data['Series'])
            if 'Pie' in Data:
                self._Pie = deepcopy(Data['Pie'])
            if self._Initialized:
                self.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Import -> {E}')
            return False

    def Labels(self, Value=None):
        try:
            if Value is None:
                return deepcopy(self._Labels)
            self._Labels = deepcopy(Value)
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Labels -> {E}')

    def Pie(self, Value=None):
        try:
            if Value is None:
                return deepcopy(self._Pie)
            self._Pie = deepcopy(Value)
            self._Chart_Type = 'Pie'
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Pie -> {E}')

    def Scale(self, Scale=1, Width=True, Height=True, Left=False, Top=False):
        try:
            if Width:
                self._Width = self._CSS_Scale(self._Width, Scale)
            if Height:
                self._Height = self._CSS_Scale(self._Height, Scale)
            if Left:
                self._Left = self._CSS_Scale(self._Left, Scale)
            if Top:
                self._Top = self._CSS_Scale(self._Top, Scale)
            self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Scale -> {E}')
            return False

    def Series(self, Value=None):
        try:
            if Value is None:
                return deepcopy(self._Series)
            self._Series = deepcopy(Value)
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Series -> {E}')

    def Ticks(self, Value=None):
        try:
            if Value is None:
                return deepcopy(self._Value_Ticks)
            self._Value_Ticks = deepcopy(Value)
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Ticks -> {E}')
            return self

    def Type(self, Value=None):
        try:
            if Value is None:
                return self._Chart_Type_Value()
            self._Chart_Type = self._Chart_Type_Value(Value)
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Type -> {E}')

    def Y_Ticks(self, Value=None):
        try:
            if Value is None:
                return deepcopy(self._Y_Ticks)
            self._Y_Ticks = deepcopy(Value)
            if self._Initialized:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Y_Ticks -> {E}')
            return self

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            self._Bind_Input.update(Input)
            if self._Widget is not None and len(Input) > 0:
                from .X_Custom import Event_Bind
                Event_Bind(self._Widget, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')

    def Config_Get(self, *Input):
        try:
            Return = {}
            for Each in self._Config:
                if Each in Input:
                    Return[Each] = deepcopy(getattr(self, '_' + Each))
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Get -> {E}')
            return {}

    def Config(self, **Input):
        try:
            Run = False
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    Value = Input[Each]
                    if str(Value).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Value = False
                        else:
                            Value = '#000000'
                    if Each == 'Chart_Type':
                        Value = self._Chart_Type_Value(Value)
                    if Each == 'Direction':
                        Value = self._Direction_Value(Value)
                    if Each == 'Plot' and Value is not False:
                        from .X_Chart_Plot import _Require_Plot
                        _Require_Plot(Value)
                    setattr(self, '_' + Each, deepcopy(Value))
                    Run = True
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')

    def Center(self, Left=None, Top=None):
        try:
            Width = self._Width
            Height = self._Height
            if Left is not None:
                self._Left = self._CSS_Subtract(Left, self._CSS_Scale(Width, 0.5))
            if Top is not None:
                self._Top = self._CSS_Subtract(Top, self._CSS_Scale(Height, 0.5))
            if Left is not None or Top is not None:
                self._Mode = 'Place'
                self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Center -> {E}')
            return False
