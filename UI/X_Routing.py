from copy import deepcopy
from types import SimpleNamespace
import math
from heapq import heappop, heappush

def _Route_Distance(X1, Y1, X2, Y2):
    DX = X2 - X1
    DY = Y2 - Y1
    return math.sqrt(DX * DX + DY * DY)

def _Route_Distance_To_Segment(X, Y, X1, Y1, X2, Y2):
    DX = X2 - X1
    DY = Y2 - Y1
    Length = DX * DX + DY * DY
    if Length <= 0.0:
        return _Route_Distance(X, Y, X1, Y1)
    Ratio = ((X - X1) * DX + (Y - Y1) * DY) / Length
    if Ratio < 0.0:
        Ratio = 0.0
    elif Ratio > 1.0:
        Ratio = 1.0
    Close_X = X1 + Ratio * DX
    Close_Y = Y1 + Ratio * DY
    return _Route_Distance(X, Y, Close_X, Close_Y)

def _Route_Ranges_Overlap(A1, A2, B1, B2):
    Low_A = A1 if A1 < A2 else A2
    High_A = A2 if A1 < A2 else A1
    Low_B = B1 if B1 < B2 else B2
    High_B = B2 if B1 < B2 else B1
    Low_Max = Low_A if Low_A > Low_B else Low_B
    High_Min = High_A if High_A < High_B else High_B
    return Low_Max <= High_Min

def _Route_Point_In_Rect(X, Y, Rect):
    R0 = float(Rect[0])
    R1 = float(Rect[1])
    R2 = float(Rect[2])
    R3 = float(Rect[3])
    return X >= R0 and X <= R2 and Y >= R1 and Y <= R3

def _Route_Segment_Hits_Rect(X1, Y1, X2, Y2, Rect):
    R0 = float(Rect[0])
    R1 = float(Rect[1])
    R2 = float(Rect[2])
    R3 = float(Rect[3])
    if X1 >= R0 and X1 <= R2 and Y1 >= R1 and Y1 <= R3:
        return True
    if X2 >= R0 and X2 <= R2 and Y2 >= R1 and Y2 <= R3:
        return True
    if math.fabs(X1 - X2) <= 0.001:
        X = X1
        return X >= R0 and X <= R2 and _Route_Ranges_Overlap(Y1, Y2, R1, R3)
    if math.fabs(Y1 - Y2) <= 0.001:
        Y = Y1
        return Y >= R1 and Y <= R3 and _Route_Ranges_Overlap(X1, X2, R0, R2)
    return _Route_Ranges_Overlap(X1, X2, R0, R2) and _Route_Ranges_Overlap(Y1, Y2, R1, R3)

def _Route_Point_In_Obstacles(X, Y, Obstacles):
    for Rect in Obstacles:
        if _Route_Point_In_Rect(X, Y, Rect):
            return True
    return False

def _Route_Segment_Is_Clear(X1, Y1, X2, Y2, Obstacles):
    for Rect in Obstacles:
        if _Route_Segment_Hits_Rect(X1, Y1, X2, Y2, Rect):
            return False
    return True

def _Route_Edge_Clean_Points(Points):
    Clean = []
    for Point in Points:
        if Point is None:
            continue
        X = float(Point[0])
        Y = float(Point[1])
        if len(Clean) > 0 and math.fabs(float(Clean[-1][0]) - X) <= 0.001 and math.fabs(float(Clean[-1][1]) - Y) <= 0.001:
            continue
        if len(Clean) > 1:
            A = Clean[-2]
            B = Clean[-1]
            Same_X = math.fabs(float(A[0]) - float(B[0])) <= 0.001 and math.fabs(float(B[0]) - X) <= 0.001
            Same_Y = math.fabs(float(A[1]) - float(B[1])) <= 0.001 and math.fabs(float(B[1]) - Y) <= 0.001
            if Same_X or Same_Y:
                Clean[-1] = [X, Y]
                continue
        Clean.append([X, Y])
    return Clean

def _Route_Edge_Route_Candidates(SX, SY, EX, EY, Stagger, Obstacles, Gap):
    Candidate_X = [SX, EX]
    Candidate_Y = [SY, EY]
    Min_X = SX if SX < EX else EX
    Max_X = EX if SX < EX else SX
    Min_Y = SY if SY < EY else EY
    Max_Y = EY if SY < EY else SY
    if math.fabs(Stagger) > 0.001:
        if math.fabs(SX - EX) >= math.fabs(SY - EY):
            Candidate_X.append(((SX + EX) / 2.0) + Stagger)
        else:
            Candidate_Y.append(((SY + EY) / 2.0) + Stagger)
    for Rect in Obstacles:
        R0 = float(Rect[0])
        R1 = float(Rect[1])
        R2 = float(Rect[2])
        R3 = float(Rect[3])
        if R0 < Min_X:
            Min_X = R0
        if R2 > Max_X:
            Max_X = R2
        if R1 < Min_Y:
            Min_Y = R1
        if R3 > Max_Y:
            Max_Y = R3
        Candidate_X.append(R0 - Gap)
        Candidate_X.append(R2 + Gap)
        Candidate_Y.append(R1 - Gap)
        Candidate_Y.append(R3 + Gap)
    Candidate_X.append(Min_X - Gap)
    Candidate_X.append(Max_X + Gap)
    Candidate_Y.append(Min_Y - Gap)
    Candidate_Y.append(Max_Y + Gap)
    Candidate_X = sorted(list(set([round(float(Value), 2) for Value in Candidate_X])))
    Candidate_Y = sorted(list(set([round(float(Value), 2) for Value in Candidate_Y])))
    return [Candidate_X, Candidate_Y]

def _Route_Edge_Point_Neighbors(Point, Candidate_X, Candidate_Y, Index_X, Index_Y, Obstacles, Row_Obstacles, Column_Obstacles, Valid):
    # Visit the same adjacent grid points only when the search reaches them.
    Result = []
    for Axis in range(2):
        if Axis == 0:
            Coordinates = Candidate_X
            Index = Index_X[Point[0]]
            Route_Obstacles = Row_Obstacles.get(Point[1])
            if Route_Obstacles is None:
                Route_Obstacles = [Rect for Rect in Obstacles if float(Rect[1]) <= float(Point[1]) <= float(Rect[3])]
                Row_Obstacles[Point[1]] = Route_Obstacles
        else:
            Coordinates = Candidate_Y
            Index = Index_Y[Point[1]]
            Route_Obstacles = Column_Obstacles.get(Point[0])
            if Route_Obstacles is None:
                Route_Obstacles = [Rect for Rect in Obstacles if float(Rect[0]) <= float(Point[0]) <= float(Rect[2])]
                Column_Obstacles[Point[0]] = Route_Obstacles
        for Side in range(2):
            Step = -1 if Side == 0 else 1
            Next_Index = Index + Step
            while Next_Index >= 0 and Next_Index < len(Coordinates):
                Next_Point = (Coordinates[Next_Index], Point[1]) if Axis == 0 else (Point[0], Coordinates[Next_Index])
                Is_Valid = Valid.get(Next_Point)
                if Is_Valid is None:
                    Is_Valid = not _Route_Point_In_Obstacles(Next_Point[0], Next_Point[1], Route_Obstacles)
                    Valid[Next_Point] = Is_Valid
                if Is_Valid:
                    A = Next_Point if Side == 0 else Point
                    B = Point if Side == 0 else Next_Point
                    if _Route_Segment_Is_Clear(A[0], A[1], B[0], B[1], Route_Obstacles):
                        Result.append([Next_Point, 'H' if Axis == 0 else 'V', math.fabs(B[Axis] - A[Axis])])
                    break
                Next_Index += Step
    return Result

def _Route_Edge_Find_Path(SX, SY, EX, EY, Stagger, Obstacles, Gap, Canvas_Width, Canvas_Height):
    Start = (round(SX, 2), round(SY, 2))
    End = (round(EX, 2), round(EY, 2))
    Points = set()
    Index_X = {}
    Index_Y = {}
    Valid = {}
    Row_Obstacles = {}
    Column_Obstacles = {}
    Finite_Grid = True
    Queue = []
    Counter = 0
    Parent = {}
    Found = None
    Path = []
    if (math.fabs(Start[0] - End[0]) <= 0.001 or math.fabs(Start[1] - End[1]) <= 0.001) and _Route_Segment_Is_Clear(Start[0], Start[1], End[0], End[1], Obstacles):
        return [[Start[0], Start[1]], [End[0], End[1]]]
    Candidate_Data = _Route_Edge_Route_Candidates(SX, SY, EX, EY, Stagger, Obstacles, Gap)
    Candidate_X = Candidate_Data[0]
    Candidate_Y = Candidate_Data[1]
    for X in Candidate_X:
        if not math.isfinite(float(X)):
            Finite_Grid = False
    for Y in Candidate_Y:
        if not math.isfinite(float(Y)):
            Finite_Grid = False
    Corner_Penalty = 250.0
    if Canvas_Width > Canvas_Height and Canvas_Width * 0.25 > Corner_Penalty:
        Corner_Penalty = Canvas_Width * 0.25
    elif Canvas_Height * 0.25 > Corner_Penalty:
        Corner_Penalty = Canvas_Height * 0.25
    if Finite_Grid:
        Index_X = {X:Index for Index, X in enumerate(Candidate_X)}
        Index_Y = {Y:Index for Index, Y in enumerate(Candidate_Y)}
        Valid = {Start:True, End:True}
        Neighbors = {}
    else:
        for X in Candidate_X:
            for Y in Candidate_Y:
                Point = (round(float(X), 2), round(float(Y), 2))
                if Point != Start and Point != End and _Route_Point_In_Obstacles(Point[0], Point[1], Obstacles):
                    continue
                Points.add(Point)
        Points.add(Start)
        Points.add(End)
        Neighbors = {Point: [] for Point in Points}
        for Y in Candidate_Y:
            Row = sorted([Point for Point in Points if math.fabs(Point[1] - float(Y)) <= 0.001])
            for Index in range(len(Row) - 1):
                A = Row[Index]
                B = Row[Index + 1]
                if _Route_Segment_Is_Clear(A[0], A[1], B[0], B[1], Obstacles):
                    Length = math.fabs(B[0] - A[0])
                    Neighbors[A].append([B, 'H', Length])
                    Neighbors[B].append([A, 'H', Length])
        for X in Candidate_X:
            Column = sorted([Point for Point in Points if math.fabs(Point[0] - float(X)) <= 0.001], key=lambda Point: Point[1])
            for Index in range(len(Column) - 1):
                A = Column[Index]
                B = Column[Index + 1]
                if _Route_Segment_Is_Clear(A[0], A[1], B[0], B[1], Obstacles):
                    Length = math.fabs(B[1] - A[1])
                    Neighbors[A].append([B, 'V', Length])
                    Neighbors[B].append([A, 'V', Length])
    Best = {(Start, ''): 0.0}
    heappush(Queue, [0.0, 0, Counter, Start, ''])
    while Queue:
        Cost, Corners, Order, Point, Direction = heappop(Queue)
        Key = (Point, Direction)
        if Cost > Best.get(Key, 1000000000000.0) + 0.001:
            continue
        if Point == End:
            Found = Key
            break
        if Finite_Grid and Point not in Neighbors:
            Neighbors[Point] = _Route_Edge_Point_Neighbors(Point, Candidate_X, Candidate_Y, Index_X, Index_Y, Obstacles, Row_Obstacles, Column_Obstacles, Valid)
        for Next_Point, Next_Direction, Length in Neighbors.get(Point, []):
            Extra_Corner = 1 if Direction not in ['', Next_Direction] else 0
            New_Corners = Corners + Extra_Corner
            New_Cost = Cost + float(Length) + Extra_Corner * Corner_Penalty
            Next_Key = (Next_Point, Next_Direction)
            if New_Cost + 0.001 < Best.get(Next_Key, 1000000000000.0):
                Counter += 1
                Best[Next_Key] = New_Cost
                Parent[Next_Key] = Key
                heappush(Queue, [New_Cost, New_Corners, Counter, Next_Point, Next_Direction])
    if Found is None:
        return []
    Key = Found
    while True:
        Path.append([float(Key[0][0]), float(Key[0][1])])
        if Key == (Start, ''):
            break
        Key = Parent.get(Key, (Start, ''))
    Path.reverse()
    return _Route_Edge_Clean_Points(Path)

class _Flowchart_Router:
    def __init__(self, Nodes, Edges, Settings):
        self._Nodes = {int(Key):Value for Key,Value in Nodes.items()}
        self._Edges = {int(Key):Value for Key,Value in Edges.items()}
        self._Canvas_Width = Settings.get('Canvas_Width',1800)
        self._Canvas_Height = Settings.get('Canvas_Height',1200)
        self._Node_Label_Mode = Settings.get('Node_Label_Mode','Both')
        self._Node_Anchor = Settings.get('Node_Anchor','Center')
        self._Node_Width = Settings.get('Node_Width',100)
        self._Node_Height = Settings.get('Node_Height',50)
        self._Port_Counts = Settings.get('Port_Counts',{'Top':3,'Bottom':3,'Left':2,'Right':2})
        self._Port_Offset = Settings.get('Port_Offset',5)
        self._Port_Radius = Settings.get('Port_Radius',5)
        self._Edge_Route_Padding = Settings.get('Edge_Route_Padding',10)
        self._Edge_Thickness = Settings.get('Edge_Thickness',2)
        for Key,Value in Settings.items():
            setattr(self,'_'+Key,Value)

    def _Node_Display_Height(self, Node):
        return float(Node.get('Height',self._Node_Height))

    def _Normalize_Anchor(self, Anchor=None):
        try:
            if Anchor in [None, False, '']:
                Anchor = self._Node_Anchor
            Text = str(Anchor).strip().replace('-', '_').replace(' ', '_').lower()
            Map = {'center': 'Center', 'middle': 'Center', 'c': 'Center', 'nw': 'NW', 'north_west': 'NW', 'top_left': 'NW', 'left_top': 'NW', 'n': 'N', 'north': 'N', 'top': 'N', 'ne': 'NE', 'north_east': 'NE', 'top_right': 'NE', 'right_top': 'NE', 'w': 'W', 'west': 'W', 'left': 'W', 'e': 'E', 'east': 'E', 'right': 'E', 'sw': 'SW', 'south_west': 'SW', 'bottom_left': 'SW', 'left_bottom': 'SW', 's': 'S', 'south': 'S', 'bottom': 'S', 'se': 'SE', 'south_east': 'SE', 'bottom_right': 'SE', 'right_bottom': 'SE'}
            return Map.get(Text, 'Center')
        except Exception:
            return 'Center'

    def _Anchor_Ratio(self, Anchor=None):
        try:
            Anchor = self._Normalize_Anchor(Anchor)
            Map = {'NW': [0.0, 0.0], 'N': [0.5, 0.0], 'NE': [1.0, 0.0], 'W': [0.0, 0.5], 'Center': [0.5, 0.5], 'E': [1.0, 0.5], 'SW': [0.0, 1.0], 'S': [0.5, 1.0], 'SE': [1.0, 1.0]}
            return Map.get(Anchor, [0.5, 0.5])
        except Exception:
            return [0.5, 0.5]

    def _Node_Rect(self, Node):
        X = float(Node.get('X', 0))
        Y = float(Node.get('Y', 0))
        W = float(Node.get('Width', self._Node_Width))
        H = self._Node_Display_Height(Node)
        Anchor_X, Anchor_Y = self._Anchor_Ratio(Node.get('Anchor', self._Node_Anchor))
        X -= W * Anchor_X
        Y -= H * Anchor_Y
        return X, Y, W, H

    def _Node_Port_Counts(self, Node):
        return self._Normalize_Port_Counts(Node.get('Port_Counts', Node.get('PortCounts', self._Node_Port_Counts_Default())) if isinstance(Node, dict) else None)

    def _Node_Port_Counts_Default(self):
        try:
            Value = deepcopy(self._Port_Counts)
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                if Side not in Value:
                    Value[Side] = 0
            return Value
        except Exception:
            return {'Top': 3, 'Bottom': 3, 'Left': 2, 'Right': 2}

    def _Normalize_Port_Counts(self, Value=None):
        try:
            Default = self._Node_Port_Counts_Default()
            Input = dict(Value or {})
            Result = {}
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                Result[Side] = max(0, int(Input.get(Side, Default.get(Side, 0))))
            return Result
        except Exception:
            return self._Node_Port_Counts_Default()

    def _Normalize_Ports(self, Ports=None):
        try:
            Default = {'Top': True, 'Bottom': True, 'Left': True, 'Right': True}
            Input = dict(Ports or {})
            Result = {}
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                Result[Side] = bool(Input.get(Side, Default.get(Side, True)))
            return Result
        except Exception:
            return {'Top': True, 'Bottom': True, 'Left': True, 'Right': True}

    def _Node_Rect_Data(self, Node):
        try:
            X, Y, W, H = self._Node_Rect(Node)
            return [float(X), float(Y), float(X + W), float(Y + H)]
        except Exception:
            return [0.0, 0.0, 1.0, 1.0]

    def _Node_Port_Point_Data(self, Node, Side, Index=0):
        try:
            Ports = self._Normalize_Ports(Node.get('Ports', None))
            Side = str(Side)
            if not Ports.get(Side, False):
                return None
            Counts = self._Node_Port_Counts(Node)
            Count = int(Counts.get(Side, 0))
            if Count <= 0:
                return None
            Index = max(0, min(Count - 1, int(Index)))
            X1, Y1, X2, Y2 = self._Node_Rect_Data(Node)
            Offset = float(self._Port_Offset)
            Pad = float(max(14, min(28, (min(X2 - X1, Y2 - Y1) * 0.15))))
            Length = X2 - X1 if Side in ['Top', 'Bottom'] else Y2 - Y1
            Pad = 0.0 if self._Node_Label_Mode == 'Description' else min(Pad, max(0.0, Length / 2.0))
            Ratio = float(Index + 1) / float(Count + 1)
            if Side in ['Top', 'Bottom']:
                X = X1 + Pad + Ratio * max(0, X2 - X1 - 2 * Pad)
                Y = Y1 - Offset if Side == 'Top' else Y2 + Offset
                return [float(X), float(Y)]
            X = X1 - Offset if Side == 'Left' else X2 + Offset
            Y = Y1 + Pad + Ratio * max(0, Y2 - Y1 - 2 * Pad)
            return [float(X), float(Y)]
        except Exception:
            return None

    def _Port_Point(self, Node_Id, Side='Right', Index=0):
        try:
            Node = self._Nodes.get(int(Node_Id))
            if Node is None:
                return None
            return self._Node_Port_Point_Data(Node, Side, Index)
        except Exception:
            return None

    def _Node_Port_All_Points_Data(self, Node):
        Result = []
        try:
            Ports = self._Normalize_Ports(Node.get('Ports', None))
            Counts = self._Node_Port_Counts(Node)
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                if not Ports.get(Side, False):
                    continue
                for Index in range(max(0, int(Counts.get(Side, 0)))):
                    Point = self._Node_Port_Point_Data(Node, Side, Index)
                    if Point is not None:
                        Result.append([Side, int(Index), Point[0], Point[1]])
        except Exception:
            pass
        return Result

    def _Point_In_Obstacles(self, X, Y, Obstacles):
        try:
            return _Route_Point_In_Obstacles(float(X), float(Y), Obstacles)
        except Exception:
            return False

    def _Segment_Clear(self, A, B, Obstacles):
        try:
            return _Route_Segment_Is_Clear(float(A[0]), float(A[1]), float(B[0]), float(B[1]), Obstacles)
        except Exception:
            return True

    def _Clean_Points(self, Points):
        try:
            return _Route_Edge_Clean_Points(Points)
        except Exception:
            return []

    def _Path_Clear(self, Points, Obstacles):
        try:
            Points = self._Clean_Points(Points)
            if len(Points) < 2:
                return False
            for Index in range(len(Points) - 1):
                if not self._Segment_Clear(Points[Index], Points[Index + 1], Obstacles):
                    return False
            return True
        except Exception:
            return False

    def _Edge_Side_Motion_Clear(self, A, B, Side, End=False):
        try:
            Side = str(Side)
            DX = float(B[0]) - float(A[0])
            DY = float(B[1]) - float(A[1])
            Tolerance = 0.001
            if not bool(End):
                if Side == 'Left' and DX > Tolerance:
                    return False
                if Side == 'Right' and DX < -Tolerance:
                    return False
                if Side == 'Top' and DY > Tolerance:
                    return False
                if Side == 'Bottom' and DY < -Tolerance:
                    return False
            else:
                if Side == 'Left' and DX < -Tolerance:
                    return False
                if Side == 'Right' and DX > Tolerance:
                    return False
                if Side == 'Top' and DY < -Tolerance:
                    return False
                if Side == 'Bottom' and DY > Tolerance:
                    return False
            return True
        except Exception:
            return True

    def _Edge_Simple_Path(self, Start, End, Obstacles, From_Side=None, To_Side=None):
        try:
            SX = float(Start[0])
            SY = float(Start[1])
            EX = float(End[0])
            EY = float(End[1])
            Candidates = []
            if abs(SX - EX) <= 0.001 or abs(SY - EY) <= 0.001:
                Candidates.append([[SX, SY], [EX, EY]])
            if From_Side in ['Left', 'Right']:
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
            elif From_Side in ['Top', 'Bottom']:
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
            elif abs(SX - EX) >= abs(SY - EY):
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
            else:
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
            for Path in Candidates:
                Clean = self._Clean_Points(Path)
                if len(Clean) < 2:
                    continue
                if not self._Edge_Side_Motion_Clear(Clean[0], Clean[1], From_Side, End=False):
                    continue
                if not self._Edge_Side_Motion_Clear(Clean[-2], Clean[-1], To_Side, End=True):
                    continue
                if self._Path_Clear(Clean, Obstacles):
                    return Clean
            return []
        except Exception:
            return []

    def _Edge_Node_Rects(self):
        # Share visible node geometry only during the current paint.
        Context = getattr(self, '_Edge_Obstacle_Context', None)
        if isinstance(Context, dict) and 'Nodes' in Context:
            return Context['Nodes']
        Result = []
        for Node_Id, Node in self._Nodes.items():
            if bool(Node.get('Visible', True)):
                Result.append((int(Node_Id), tuple(self._Node_Rect_Data(Node))))
        if isinstance(Context, dict):
            Context['Nodes'] = Result
        return Result

    def _Edge_Port_Rects(self, Radius):
        # Keep immutable port bounds so every edge receives independent obstacles.
        Context = getattr(self, '_Edge_Obstacle_Context', None)
        if isinstance(Context, dict) and Radius in Context.get('Ports', {}):
            return Context['Ports'][Radius]
        Result = []
        for Node_Id, Node in self._Nodes.items():
            if not bool(Node.get('Visible', True)):
                continue
            for Side, Index, X, Y in self._Node_Port_All_Points_Data(Node):
                Key = (int(Node_Id), str(Side), int(Index))
                Rect = (float(X) - Radius, float(Y) - Radius, float(X) + Radius, float(Y) + Radius)
                Result.append((Key, Rect))
        if isinstance(Context, dict):
            Context.setdefault('Ports', {})[Radius] = Result
        return Result

    def _Obstacle_Rects(self, Ignore=None, Pad=None):
        Result = []
        try:
            Ignore_Set = set([int(Each) for Each in (Ignore or [])])
            if Pad is None:
                Pad = max(8.0, float(self._Edge_Route_Padding) + float(self._Port_Offset) + 8.0)
            for Node_Id, Rect in self._Edge_Node_Rects():
                if Node_Id in Ignore_Set:
                    continue
                X1, Y1, X2, Y2 = Rect
                Result.append([X1 - float(Pad), Y1 - float(Pad), X2 + float(Pad), Y2 + float(Pad)])
        except Exception:
            pass
        return Result

    def _Edge_Node_Obstacles(self, From_Node=None, To_Node=None):
        try:
            Padding = float(max(2.0, float(getattr(self, '_Edge_Route_Padding', 10))))
            Port_Padding = float(max(1.0, min(Padding, float(self._Port_Offset) - 1.0)))
            Endpoint_Nodes = set()
            if From_Node not in [None, False, '']:
                Endpoint_Nodes.add(int(From_Node))
            if To_Node not in [None, False, '']:
                Endpoint_Nodes.add(int(To_Node))
            Obstacles = []
            for Node_Id, Rect in self._Edge_Node_Rects():
                X1, Y1, X2, Y2 = Rect
                Use_Padding = Port_Padding if Node_Id in Endpoint_Nodes else Padding
                Obstacles.append([float(X1) - Use_Padding, float(Y1) - Use_Padding, float(X2) + Use_Padding, float(Y2) + Use_Padding])
            return Obstacles
        except Exception as E:
            raise ValueError('Flowchart routing failed: '+str(E)) from E
            return []

    def _Edge_Node_Obstacles_Ignore(self, From_Node=None, To_Node=None):
        try:
            Ignore = []
            if From_Node not in [None, False, '']:
                Ignore.append(int(From_Node))
            if To_Node not in [None, False, '']:
                Ignore.append(int(To_Node))
            return self._Obstacle_Rects(Ignore=Ignore, Pad=max(2.0, float(self._Edge_Route_Padding)))
        except Exception:
            return []

    def _Edge_Port_Obstacles(self, From_Node=None, From_Side=None, From_Index=0, To_Node=None, To_Side=None, To_Index=0, Pad=None):
        try:
            Ignore = set()
            if From_Node not in [None, False, ''] and From_Side not in [None, False, '']:
                Ignore.add((int(From_Node), str(From_Side), int(From_Index)))
            if To_Node not in [None, False, ''] and To_Side not in [None, False, '']:
                Ignore.add((int(To_Node), str(To_Side), int(To_Index)))
            if Pad is None:
                Pad = max(2.0, float(getattr(self, '_Edge_Route_Padding', 10)) * 0.55)
            Radius = float(self._Port_Radius) + float(getattr(self, '_Edge_Thickness', 2)) + float(Pad)
            Obstacles = []
            for Key, Rect in self._Edge_Port_Rects(Radius):
                if Key not in Ignore:
                    Obstacles.append(list(Rect))
            return Obstacles
        except Exception as E:
            raise ValueError('Flowchart routing failed: '+str(E)) from E
            return []

    def _Edge_Parallel_Offset(self, Edge):
        try:
            Edge_Id = int(Edge.get('ID', -1))
            From_Node = int(Edge.get('From_Node', Edge.get('FromID', 0)))
            To_Node = int(Edge.get('To_Node', Edge.get('ToID', 0)))
            Related = []
            for Each_Id, Each_Edge in self._Edges.items():
                Each_From = int(Each_Edge.get('From_Node', Each_Edge.get('FromID', 0)))
                Each_To = int(Each_Edge.get('To_Node', Each_Edge.get('ToID', 0)))
                if Each_From == From_Node and Each_To == To_Node:
                    Related.append(int(Each_Id))
            Related = sorted(Related)
            if len(Related) <= 1 or Edge_Id not in Related:
                return 0.0
            Index = Related.index(Edge_Id)
            Spacing = float(max(44.0, float(self._Port_Radius) * 7.0, float(self._Edge_Thickness) * 12.0))
            return float(Index - ((len(Related) - 1) / 2.0)) * Spacing
        except Exception:
            return 0.0

    def _Edge_Find_Path(self, SX, SY, EX, EY, Stagger, Obstacles):
        try:
            Gap = float(max(24.0, float(getattr(self, '_Edge_Route_Padding', 10)) * 2.0, float(self._Port_Offset) * 2.0))
            return _Route_Edge_Find_Path(float(SX), float(SY), float(EX), float(EY), float(Stagger), Obstacles, Gap, float(self._Canvas_Width), float(self._Canvas_Height))
        except Exception as E:
            raise ValueError('Flowchart routing failed: '+str(E)) from E
            return []

    def _Best_Fallback_Path(self, Start, End, Obstacles):
        try:
            Extra = max(32.0, float(self._Edge_Route_Padding) + float(self._Port_Offset) + float(self._Port_Radius) + float(self._Edge_Thickness) + 18.0)
            if len(Obstacles) > 0:
                Left = min([float(Rect[0]) for Rect in Obstacles]) - Extra
                Right = max([float(Rect[2]) for Rect in Obstacles]) + Extra
                Top = min([float(Rect[1]) for Rect in Obstacles]) - Extra
                Bottom = max([float(Rect[3]) for Rect in Obstacles]) + Extra
            else:
                Left = min(float(Start[0]), float(End[0])) - Extra
                Right = max(float(Start[0]), float(End[0])) + Extra
                Top = min(float(Start[1]), float(End[1])) - Extra
                Bottom = max(float(Start[1]), float(End[1])) + Extra
            Candidates = [[Start, [Start[0], End[1]], End], [Start, [End[0], Start[1]], End], [Start, [Start[0], Top], [End[0], Top], End], [Start, [Start[0], Bottom], [End[0], Bottom], End], [Start, [Left, Start[1]], [Left, End[1]], End], [Start, [Right, Start[1]], [Right, End[1]], End], [Start, [Start[0], Top], [Right, Top], [Right, End[1]], End], [Start, [Start[0], Bottom], [Right, Bottom], [Right, End[1]], End], [Start, [Left, Start[1]], [Left, Top], [End[0], Top], End], [Start, [Right, Start[1]], [Right, Bottom], [End[0], Bottom], End]]
            Best = []
            Best_Length = None
            for Path in Candidates:
                Clean = self._Clean_Points(Path)
                if not self._Path_Clear(Clean, Obstacles):
                    continue
                Length = 0.0
                for Index in range(len(Clean) - 1):
                    Length += math.hypot(Clean[Index + 1][0] - Clean[Index][0], Clean[Index + 1][1] - Clean[Index][1])
                if Best_Length is None or Length < Best_Length:
                    Best_Length = Length
                    Best = Clean
            return Best
        except Exception:
            return []

    def _Edge_Finalize_Points(self, Points, Obstacles):
        try:
            Clean = self._Clean_Points(Points)
            if self._Path_Clear(Clean, Obstacles):
                return Clean
            return []
        except Exception:
            return self._Clean_Points(Points)

    def _Edge_Emergency_Path(self, FX, FY, SX, SY, EX, EY, TX, TY):
        try:
            if abs(float(SX) - float(EX)) >= abs(float(SY) - float(EY)):
                Middle = (float(SX) + float(EX)) / 2.0
                return self._Clean_Points([[FX, FY], [SX, SY], [Middle, SY], [Middle, EY], [EX, EY], [TX, TY]])
            Middle = (float(SY) + float(EY)) / 2.0
            return self._Clean_Points([[FX, FY], [SX, SY], [SX, Middle], [EX, Middle], [EX, EY], [TX, TY]])
        except Exception:
            return self._Clean_Points([[FX, FY], [TX, TY]])

    def _Route_Edge(self, Edge):
        try:
            From_Node = int(Edge.get('From_Node', Edge.get('FromID', 0)))
            To_Node = int(Edge.get('To_Node', Edge.get('ToID', 0)))
            From_Side = str(Edge.get('From_Side', Edge.get('FromSide', 'Right')))
            To_Side = str(Edge.get('To_Side', Edge.get('ToSide', 'Left')))
            From_Index = int(Edge.get('From_Index', Edge.get('FromIndex', 0)))
            To_Index = int(Edge.get('To_Index', Edge.get('ToIndex', 0)))
            A = self._Port_Point(From_Node, From_Side, From_Index)
            B = self._Port_Point(To_Node, To_Side, To_Index)
            if A is None or B is None:
                return []
            FX, FY = A
            TX, TY = B
            Escape = float(max(30.0, float(self._Port_Offset) * 2.0, float(getattr(self, '_Edge_Route_Padding', 10)) * 2.0))
            Stagger = float(self._Edge_Parallel_Offset(Edge))
            SX = FX + (Escape if From_Side == 'Right' else (-Escape if From_Side == 'Left' else 0.0))
            SY = FY + (Escape if From_Side == 'Bottom' else (-Escape if From_Side == 'Top' else 0.0))
            EX = TX + (Escape if To_Side == 'Right' else (-Escape if To_Side == 'Left' else 0.0))
            EY = TY + (Escape if To_Side == 'Bottom' else (-Escape if To_Side == 'Top' else 0.0))
            Port_Obstacles = self._Edge_Port_Obstacles(From_Node, From_Side, From_Index, To_Node, To_Side, To_Index)
            Obstacles = self._Edge_Node_Obstacles(From_Node, To_Node) + Port_Obstacles
            Strict_Obstacles = self._Edge_Node_Obstacles_Ignore(From_Node, To_Node) + Port_Obstacles
            if bool(getattr(self, '_Edge_Shortcut', True)) and abs(Stagger) <= 0.001:
                Route = self._Edge_Simple_Path([FX, FY], [TX, TY], Strict_Obstacles, From_Side, To_Side)
                if len(Route) > 0:
                    return Route
            if not self._Point_In_Obstacles(SX, SY, Obstacles) and not self._Point_In_Obstacles(EX, EY, Obstacles) and self._Segment_Clear([FX, FY], [SX, SY], Obstacles) and self._Segment_Clear([EX, EY], [TX, TY], Obstacles):
                Route = self._Edge_Find_Path(SX, SY, EX, EY, Stagger, Obstacles)
                if len(Route) > 0:
                    Points = [[FX, FY], [SX, SY]]
                    Points.extend(Route[1:-1])
                    Points.append([EX, EY])
                    Points.append([TX, TY])
                    Final = self._Edge_Finalize_Points(Points, Obstacles)
                    if len(Final) > 0:
                        return Final
            Route = self._Edge_Find_Path(FX, FY, TX, TY, Stagger, Obstacles)
            if len(Route) > 0:
                Final = self._Edge_Finalize_Points(Route, Obstacles)
                if len(Final) > 0:
                    return Final
            Route = self._Edge_Find_Path(FX, FY, TX, TY, Stagger, Strict_Obstacles)
            if len(Route) > 0:
                Final = self._Edge_Finalize_Points(Route, Strict_Obstacles)
                if len(Final) > 0:
                    return Final
            Fallback = self._Best_Fallback_Path([FX, FY], [TX, TY], Obstacles)
            if len(Fallback) > 0:
                return Fallback
            Fallback = self._Best_Fallback_Path([FX, FY], [TX, TY], Strict_Obstacles)
            if len(Fallback) > 0:
                return Fallback
            return self._Edge_Emergency_Path(FX, FY, SX, SY, EX, EY, TX, TY)
        except Exception as E:
            raise ValueError('Flowchart routing failed: '+str(E)) from E
            return []


def Flowchart_Route(Nodes, Edges, Settings=None, Edge_Id=None):
    # Native and browser routes use the same obstacle and parallel-port geometry.
    if not isinstance(Nodes,dict) or not isinstance(Edges,dict):
        raise TypeError('Nodes and Edges must be dictionaries')
    Router = _Flowchart_Router(Nodes,Edges,Settings or {})
    Selected = Edges if Edge_Id is None else {Edge_Id:Edges[Edge_Id]}
    return {str(Key):Router._Route_Edge(Edge) for Key,Edge in Selected.items()}
