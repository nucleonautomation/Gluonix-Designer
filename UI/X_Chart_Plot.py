import math
from datetime import datetime

def _Finite(Value):
    return isinstance(Value, (int, float)) and not isinstance(Value, bool) and math.isfinite(Value)

def _Require_Plot(Data):
    if not isinstance(Data, dict) or Data.get('Kind') not in ('Bar', 'Line', 'Scatter', 'Histogram'):
        raise ValueError('Plot requires Kind Bar, Line, Scatter or Histogram')
    if not isinstance(Data.get('Series', []), list) or not isinstance(Data.get('References', []), list):
        raise ValueError('Plot Series and References must be lists')
    for Series in Data.get('Series', []):
        if not isinstance(Series, dict) or not isinstance(Series.get('Points'), list):
            raise ValueError('Plot series require a Points list')
        for Point in Series['Points']:
            if not isinstance(Point, dict) or not _Finite(Point.get('X')) or Point.get('Y') is not None and not _Finite(Point.get('Y')):
                raise ValueError('Plot points require finite X and finite Y or None')
            if Data.get('Index_Axis') and (Point['X'] < 0 or Point['X'] != int(Point['X'])):
                raise ValueError('Index_Axis requires nonnegative integer X positions')
    for Ref in Data.get('References', []):
        if not isinstance(Ref, dict) or not _Finite(Ref.get('Value')) or Ref.get('Axis', 'Y') not in ('X', 'Y'):
            raise ValueError('Plot references require a finite Value and Axis X or Y')
    if Data['Kind'] == 'Histogram' and (len(Data.get('Series', [])) != 1 or len(Data.get('Bins', [])) != len(Data['Series'][0].get('Points', []))):
        raise ValueError('Histogram requires one bin per point')
    for Bin in Data.get('Bins', []):
        if not isinstance(Bin, dict) or not _Finite(Bin.get('Start')) or not _Finite(Bin.get('End')) or Bin['End'] <= Bin['Start']:
            raise ValueError('Histogram bins require finite ordered Start and End')

def _Domain(Values, Zero=False):
    Low, High = min(Values), max(Values)
    if Zero:
        Low, High = min(0, Low), max(0, High)
    if Low == High:
        Span = max(abs(Low) * .01, 1)
        return (0 if Zero and Low >= 0 else Low - Span), High + Span
    Span = (High - Low) * .03
    Low -= 0 if Zero and Low == 0 else Span
    High += Span
    Raw = (High - Low) / 4
    Power = 10 ** math.floor(math.log10(Raw))
    for Factor in (1, 2, 2.5, 5, 10, 20):
        Step = Factor * Power
        Start = math.floor(Low / Step) * Step
        if Start + 4 * Step >= High:
            return Start, Start + 4 * Step
    return Low, High

def _Number(Value):
    return format(Value, '.5g')

def _Draw_Plot(Chart, DC, Width, Height):
    # Draw into the real chart surface; geometry and hit targets follow every resize.
    Data = Chart._Plot
    Chart._Plot_Hits = []
    Chart._Plot_Bars = []
    Series = Data.get('Series', [])
    Points = [Point for Line in Series for Point in Line['Points'] if _Finite(Point.get('Y'))]
    References = Data.get('References', [])
    Has_Rail = any(Ref.get('Axis') != 'X' for Ref in References)
    Left, Top, Right, Bottom = 76, 34, max(77, Width - (145 if Has_Rail else 30)), max(35, Height - 72)
    Vertical_Refs = [Ref for Ref in References if Ref.get('Axis') == 'X']
    Legend_Columns = max(1, int((Right - Left) / 170))
    Top += math.ceil(len(Vertical_Refs) / Legend_Columns) * 20
    Text = Chart._Text_Color
    if not Points:
        Chart._Draw_Text(DC, Data.get('Empty_Text', 'No measurements in this selection'), Width / 2, Height / 2, Chart._Text_Size, Color=Text)
        return
    Bars, Histogram = Data['Kind'] in ('Bar', 'Histogram'), Data['Kind'] == 'Histogram'
    XV = [Point['X'] for Point in Points] + [Ref['Value'] for Ref in References if Ref.get('Axis') == 'X']
    YV = [Point['Y'] for Point in Points] + [Ref['Value'] for Ref in References if Ref.get('Axis') != 'X']
    if Histogram:
        XV += [Value for Bin in Data['Bins'] for Value in (Bin['Start'], Bin['End'])]
    Min_X, Max_X = _Domain(XV)
    if Data.get('Index_Axis'):
        Min_X = 0
        Unit = 10 ** max(0, math.floor(math.log10(max(1, max(XV)))) - 1)
        Max_X = max(1, math.ceil(max(XV) / Unit) * Unit)
    if Data['Kind'] == 'Bar':
        Min_X, Max_X = min(XV) - .65, max(XV) + .65
    Min_Y, Max_Y = _Domain(YV, Bars)
    if Data.get('Y_Label') == 'Pass rate (%)':
        Min_Y, Max_Y = 0, 100
    X = lambda Value:Left + (Value - Min_X) / (Max_X - Min_X) * (Right - Left)
    Y = lambda Value:Bottom - (Value - Min_Y) / (Max_Y - Min_Y) * (Bottom - Top)
    Chart._Draw_Text(DC, Data.get('Y_Label', ''), Left, 12, Chart._Axis_Size, Color=Text, Anchor='w')
    for Index in range(5):
        Value = Min_Y + (Max_Y - Min_Y) * Index / 4
        if Data.get('Integer_Y') and abs(Value - round(Value)) > 1e-8:
            continue
        Chart._Draw_Line_Segment(DC, Left, Y(Value), Right, Y(Value), Chart._Grid_Color)
        Chart._Draw_Text(DC, _Number(Value), Left - 10, Y(Value), Chart._Axis_Size, Color=Text, Anchor='e')
    Chart._Draw_Line_Segment(DC, Left, Bottom, Right, Bottom, Chart._Axis_Color)
    Labels = Data.get('Labels', [])
    if Data['Kind'] == 'Bar':
        Marks = Series[0]['Points'] if Series else []
        Step = max(1, math.ceil(len(Marks) / max(2, int((Right - Left) / 110))))
        Ticks = [(Point['X'], str(Point.get('Label', Labels[Index] if Index < len(Labels) else _Number(Point['X'])))) for Index, Point in enumerate(Marks) if Index % Step == 0]
    elif Data.get('Index_Axis'):
        Raw = max(1, Max_X / 4)
        Power = 10 ** math.floor(math.log10(Raw))
        Step = max(1, max(Number * Power for Number in (1, 2, 2.5, 5, 10) if Number * Power <= Raw))
        Ticks = [(Index * Step, _Number(Index * Step)) for Index in range(int(Max_X / Step) + 1)]
    else:
        Ticks = [(Min_X + (Max_X - Min_X) * Index / 4, '') for Index in range(5)]
    for Value, Label in Ticks:
        if not Label:
            Label = datetime.fromtimestamp(Value).strftime('%m-%d %H:%M') if Data.get('Time_Axis') else _Number(Value)
        if len(Label) > 22:
            Label = Label[:20] + '…'
        Chart._Draw_Text(DC, Label, X(Value), Bottom + 17, Chart._Axis_Size, Color=Text)
    Chart._Draw_Text(DC, Data.get('X_Label', ''), (Left + Right) / 2, Height - 15, Chart._Axis_Size, Color=Text)
    for Line_Index, Line in enumerate(Series):
        Color = Line.get('Color') or Chart._Palette_Color(Line_Index)
        Previous = None
        for Index, Point in enumerate(Line['Points']):
            if not _Finite(Point.get('Y')):
                Previous = None
                continue
            PX, PY = X(Point['X']), Y(Point['Y'])
            Failed_Color = Data.get('Failure_Color', '#BC4250') if Point.get('Failed') else Color
            Label = str(Point.get('Label', '')) + '\n' + str(Line.get('Name', '')) + ': ' + _Number(Point['Y'])
            if Point.get('Count', 1) > 1:
                Label += '\n' + str(Point['Count']) + ' observations · ' + str(Point.get('Failures', 0)) + ' failed'
            if Bars:
                Half = min(18, max(2, (Right - Left) / max(1, len(Line['Points'])) * .3))
                if Histogram:
                    Bin = Data['Bins'][Index]
                    X1, X2 = X(Bin['Start']) + 1, X(Bin['End']) - 1
                    Label = _Number(Bin['Start']) + ' – ' + _Number(Bin['End']) + '\n' + _Number(Point['Y'])
                else:
                    Shift = (Line_Index - (len(Series) - 1) / 2) * (Half * 2 / max(1, len(Series)))
                    X1, X2 = PX + Shift - Half / max(1, len(Series)), PX + Shift + Half / max(1, len(Series))
                Chart._Draw_Rect(DC, X1, Y(0), max(X1 + 1, X2), PY, Failed_Color)
                Chart._Plot_Bars.append((X1, max(X1 + 1, X2), min(Y(0), PY), max(Y(0), PY)))
                Chart._Hover_Register_Rect(X1, min(Y(0), PY) - 3, max(X1 + 1, X2), max(Y(0), PY) + 3, Label)
            else:
                if Previous and Data['Kind'] == 'Line':
                    Chart._Draw_Line_Segment(DC, Previous[0], Previous[1], PX, PY, Color, 2)
                Chart._Draw_Circle(DC, PX, PY, 3.5 if Point.get('Failed') else 2.5, Failed_Color)
                Chart._Hover_Register_Circle(PX, PY, 9, Label)
            Chart._Plot_Hits.append(dict(Point, Pixel_X=PX, Pixel_Y=PY))
            Previous = PX, PY
    Rail = []
    Vertical_Index = 0
    for Index, Ref in enumerate(References):
        Vertical = Ref.get('Axis') == 'X'
        Position = X(Ref['Value']) if Vertical else Y(Ref['Value'])
        Color = Data.get('Failure_Color', '#BC4250') if Ref.get('Kind') == 'Specification' else Data.get('Control_Color', '#AA650E') if Ref.get('Kind') == 'Control' else Text
        Start, End = (Top, Bottom) if Vertical else (Left, Right)
        for Offset in range(int(Start), int(End), 10):
            Chart._Draw_Line_Segment(DC, Position, Offset, Position, min(End, Offset + 5), Color) if Vertical else Chart._Draw_Line_Segment(DC, Offset, Position, min(End, Offset + 5), Position, Color)
        Label = str(Ref.get('Name', '')) + ' ' + _Number(Ref['Value'])
        if Vertical:
            Legend_X = Left + (Vertical_Index % Legend_Columns) * (Right - Left) / Legend_Columns
            Legend_Y = 32 + (Vertical_Index // Legend_Columns) * 20
            Chart._Draw_Line_Segment(DC, Legend_X, Legend_Y, Legend_X + 12, Legend_Y, Color, 2)
            Chart._Draw_Text(DC, Label, Legend_X + 18, Legend_Y, Chart._Axis_Size, Color=Color, Anchor='w')
            Vertical_Index += 1
        else:
            Rail.append((Position, Label, Color))
    Rail.sort(key=lambda Item:Item[0])
    Positions = []
    for Position, Label, Color in Rail:
        Positions.append(max(Top + 9, Position, Positions[-1] + 18 if Positions else Top + 9))
    if Positions and Positions[-1] > Bottom - 5:
        Shift = Positions[-1] - Bottom + 5
        Positions = [Position - Shift for Position in Positions]
    for (Position, Label, Color), Label_Y in zip(Rail, Positions):
        Chart._Draw_Line_Segment(DC, Right, Position, Right + 5, Label_Y, Color)
        Chart._Draw_Text(DC, Label, Right + 9, Label_Y, Chart._Axis_Size, Color=Color, Anchor='w')
    if len(Series) > 1:
        for Index, Line in enumerate(Series[:4]):
            Position = Left + Index * (Right - Left) / min(4, len(Series))
            Chart._Draw_Line_Segment(DC, Position, Height - 38, Position + 16, Height - 38, Line.get('Color') or Chart._Palette_Color(Index), 3)
            Chart._Draw_Text(DC, str(Line.get('Name', ''))[:26], Position + 22, Height - 38, Chart._Legend_Size, Color=Text, Anchor='w')
