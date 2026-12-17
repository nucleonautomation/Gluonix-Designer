from copy import deepcopy
import sys
from bisect import bisect_left, insort

_Missing = ('__Native_Table_Missing__',)

def _Intersects(First, Second):
    return First[0] <= Second[2] and Second[0] <= First[2] and First[1] <= Second[3] and Second[1] <= First[3]

def _Contains(Rect, Row, Column):
    return Rect[0] <= Row <= Rect[2] and Rect[1] <= Column <= Rect[3]

def _Subtract(Rect, Other):
    if not _Intersects(Rect, Other):
        return [Rect]
    Top, Left, Bottom, Right = Rect
    A, B, C, D = max(Top, Other[0]), max(Left, Other[1]), min(Bottom, Other[2]), min(Right, Other[3])
    Result = []
    if Top < A:
        Result.append((Top, Left, A - 1, Right))
    if C < Bottom:
        Result.append((C + 1, Left, Bottom, Right))
    if Left < B:
        Result.append((A, Left, C, B - 1))
    if D < Right:
        Result.append((A, D + 1, C, Right))
    return Result

def _Disjoint(Ranges):
    Result = []
    for Rect in Ranges:
        Parts = [tuple(Rect)]
        for Existing in Result:
            Parts = [Piece for Part in Parts for Piece in _Subtract(Part, Existing)]
        Result.extend(Parts)
    return Result

def _Memory(Value, Seen=None):
    Seen = set() if Seen is None else Seen
    if id(Value) in Seen:
        return 0
    Seen.add(id(Value))
    Size = sys.getsizeof(Value)
    if isinstance(Value, dict):
        Size += sum(_Memory(Key, Seen) + _Memory(Item, Seen) for Key, Item in Value.items())
    elif isinstance(Value, (tuple, list, set)):
        Size += sum(_Memory(Item, Seen) for Item in Value)
    return Size

class _Range_Index:
    # A bounded spatial tree indexes rectangles without expanding their covered cells.
    def __init__(self, Items=()):
        self._Root = self._Build(list(Items))

    def _Build(self, Items):
        if not Items:
            return None
        Bounds = (min(Item[0][0] for Item in Items), min(Item[0][1] for Item in Items), max(Item[0][2] for Item in Items), max(Item[0][3] for Item in Items))
        if len(Items) <= 8:
            return (Bounds, Items, None, None, len(Items))
        Axis = 0 if Bounds[2] - Bounds[0] >= Bounds[3] - Bounds[1] else 1
        Items.sort(key=lambda Item:Item[0][Axis] + Item[0][Axis + 2])
        Middle = len(Items) // 2
        return (Bounds, None, self._Build(Items[:Middle]), self._Build(Items[Middle:]), len(Items))

    def _Collect(self, Node):
        if Node is None:
            return []
        return list(Node[1]) if Node[1] is not None else self._Collect(Node[2]) + self._Collect(Node[3])

    def _Insert(self, Rect, Value):
        self._Root = self._Insert_Node(self._Root, (Rect, Value))

    def _Insert_Node(self, Node, Item):
        if Node is None:
            return self._Build([Item])
        Bounds, Items, First, Second, Count = Node
        if Items is not None:
            return self._Build(Items + [Item])
        Rect = Item[0]
        def Growth(Child):
            Box = Child[0]
            Area = (Box[2] - Box[0] + 1) * (Box[3] - Box[1] + 1)
            Expanded = (max(Box[2], Rect[2]) - min(Box[0], Rect[0]) + 1) * (max(Box[3], Rect[3]) - min(Box[1], Rect[1]) + 1)
            return (Expanded - Area, Child[4])
        if Growth(First) <= Growth(Second):
            First = self._Insert_Node(First, Item)
        else:
            Second = self._Insert_Node(Second, Item)
        if max(First[4], Second[4]) > 4 * min(First[4], Second[4]):
            return self._Build(self._Collect(First) + self._Collect(Second))
        Box = (min(Bounds[0], Rect[0]), min(Bounds[1], Rect[1]), max(Bounds[2], Rect[2]), max(Bounds[3], Rect[3]))
        return (Box, None, First, Second, Count + 1)

    def _Find(self, Rect):
        Result = []
        Pending = [self._Root] if self._Root is not None else []
        while Pending:
            Bounds, Items, First, Second, Count = Pending.pop()
            if not _Intersects(Bounds, Rect):
                continue
            if Items is not None:
                Result.extend(Value for Bounds, Value in Items if _Intersects(Bounds, Rect))
            else:
                Pending.extend((First, Second))
        return Result

class _Table_State_Mixin:
    def _Initialize_State(self):
        for Name in self._Map_Names():
            setattr(self, Name, {})
        self._Merge_Index = _Range_Index()
        self._Style_Index = _Range_Index()
        self._Merge_Indexed_Count = 0
        self._Style_Indexed_Count = 0
        self._Range_Key_Rects = {}
        self._Range_Appearance_Keys = {}
        self._Data_Rows = {}
        self._Data_Columns = {}
        self._Data_Row_Keys = []
        self._Data_Column_Keys = []
        self._Style_Serial = 0
        self._Undo_Stack = []
        self._Redo_Stack = []
        self._History_Bytes = 0
        self._Update_Depth = 0
        self._Pending_Commands = []
        self._Pending_Events = []
        self._Pending_Select = False
        self._Selection_Ranges = []
        self._Selected = None
        self._Select_Start = None
        self._State_Revision = 0

    def _Map_Names(self):
        return ('_Data', '_Headings', '_Cell_Styles', '_Heading_Styles', '_Disabled_Cells', '_Row_Styles', '_Column_Styles', '_Range_Styles', '_Row_Heights', '_Column_Widths', '_Merges')

    def _State_Names(self):
        return self._Size_Names() + self._Appearance_Names()

    def _Size_Names(self):
        return ('Rows', 'Columns', 'Column_Heading', 'Row_Heading', 'Cell_Width', 'Cell_Height', 'Heading_Width', 'Heading_Height')

    def _Appearance_Names(self):
        return ('Cell_Background', 'Cell_Foreground', 'Cell_Font_Size', 'Cell_Font_Weight', 'Cell_Font_Family', 'Cell_Align', 'Cell_Vertical_Align', 'Cell_Text_Mode', 'Cell_Disable_Background', 'Cell_Disable_Foreground', 'Cell_Disable_Opacity', 'Heading_Background', 'Heading_Foreground', 'Heading_Font_Size', 'Heading_Font_Weight', 'Heading_Font_Family', 'Selected_Background', 'Selected_Foreground', 'Edit_Background', 'Edit_Foreground', 'Grid_Color', 'Grid_Size', 'Scrollbar_Active', 'Scrollbar_Size', 'Custom_Scrollbars', 'Scrollbar_Color', 'Scrollbar_Hover_Color', 'Scrollbar_Track_Color', 'Sticky_Heading')

    def _Reindex(self, Maps):
        if '_Merges' in Maps:
            if len(self._Merges) == self._Merge_Indexed_Count + len(Maps['_Merges']):
                for Row, Column in Maps['_Merges']:
                    Span = self._Merges[(Row, Column)]
                    self._Merge_Index._Insert((Row, Column, Row + Span[0] - 1, Column + Span[1] - 1), (Row, Column, Span[0], Span[1]))
            else:
                self._Merge_Index = _Range_Index([((Row, Column, Row + Span[0] - 1, Column + Span[1] - 1), (Row, Column, Span[0], Span[1])) for (Row, Column), Span in self._Merges.items()])
            self._Merge_Indexed_Count = len(self._Merges)
        if '_Range_Styles' in Maps:
            Rebuild = any(Key not in self._Range_Styles or (Key in self._Range_Key_Rects and self._Range_Key_Rects[Key] != tuple(self._Range_Styles[Key][0])) for Key in Maps['_Range_Styles'])
            if Rebuild:
                self._Style_Index = _Range_Index([(Value[0], Key) for Key, Value in self._Range_Styles.items()])
                self._Range_Key_Rects = {Key:tuple(Value[0]) for Key, Value in self._Range_Styles.items()}
                self._Range_Appearance_Keys = {tuple(Value[0]):Key for Key, Value in self._Range_Styles.items() if 'Borders' not in Value[1]}
            else:
                for Key in Maps['_Range_Styles']:
                    Rect, Style = self._Range_Styles[Key]
                    if Key not in self._Range_Key_Rects:
                        self._Style_Index._Insert(Rect, Key)
                        self._Range_Key_Rects[Key] = tuple(Rect)
                    if 'Borders' not in Style:
                        self._Range_Appearance_Keys[tuple(Rect)] = Key
            self._Style_Indexed_Count = len(self._Range_Styles)
        if '_Data' in Maps:
            self._Index_Data(Maps['_Data'])
            if self._Model is not None:
                self._Model._Overflow_Boundaries.clear()
        if self._Model is not None and any(Name != '_Data' for Name in Maps):
            self._Model._Invalidate()

    def _Index_Data(self, Changes):
        if len(Changes) > 1024:
            self._Data_Rows = {}
            self._Data_Columns = {}
            for Row, Column in self._Data:
                self._Data_Rows.setdefault(Row, set()).add(Column)
                self._Data_Columns.setdefault(Column, set()).add(Row)
            self._Data_Row_Keys = sorted(self._Data_Rows)
            self._Data_Column_Keys = sorted(self._Data_Columns)
            return
        for Row, Column in Changes:
            for Index, Other, Store, Keys in ((Row, Column, self._Data_Rows, self._Data_Row_Keys), (Column, Row, self._Data_Columns, self._Data_Column_Keys)):
                if (Row, Column) in self._Data:
                    if Index not in Store:
                        Store[Index] = set()
                        insort(Keys, Index)
                    Store[Index].add(Other)
                elif Index in Store:
                    Store[Index].discard(Other)
                    if not Store[Index]:
                        del Store[Index]
                        Keys.pop(bisect_left(Keys, Index))

    def _Range_Data(self, Rect):
        Rows = self._Data_Row_Keys[bisect_left(self._Data_Row_Keys, Rect[0]):bisect_left(self._Data_Row_Keys, Rect[2] + 1)]
        Columns = self._Data_Column_Keys[bisect_left(self._Data_Column_Keys, Rect[1]):bisect_left(self._Data_Column_Keys, Rect[3] + 1)]
        if len(Rows) <= len(Columns):
            return {Cell:self._Data[Cell] for Row in Rows for Column in self._Data_Rows[Row] if Rect[1] <= Column <= Rect[3] for Cell in [(Row, Column)]}
        return {Cell:self._Data[Cell] for Column in Columns for Row in self._Data_Columns[Column] if Rect[0] <= Row <= Rect[2] for Cell in [(Row, Column)]}

    def _Record(self, Commands, Bytes=None):
        if not Commands:
            return
        Record = {'Commands':Commands, 'Bytes':_Memory(Commands) if Bytes is None else Bytes}
        self._Undo_Stack.append(Record)
        self._History_Bytes += Record['Bytes']
        self._Redo_Stack.clear()
        Limit = max(0, int(self._History_Memory_Limit)) * 1024 * 1024
        while self._Undo_Stack and (len(self._Undo_Stack) > max(0, int(self._History_Limit)) or self._History_Bytes > Limit):
            self._History_Bytes -= self._Undo_Stack.pop(0)['Bytes']

    def _Commit(self, Maps=None, Fields=None, Name='change', Notify=True):
        Changes = {}
        for Key, Values in (Maps or {}).items():
            Target = getattr(self, Key)
            Delta = {Cell:(deepcopy(Target.get(Cell, _Missing)), deepcopy(Value)) for Cell, Value in Values.items() if Target.get(Cell, _Missing) != Value}
            if Delta:
                Changes[Key] = Delta
        Properties = {Key:(deepcopy(getattr(self, '_' + Key)), deepcopy(Value)) for Key, Value in (Fields or {}).items() if getattr(self, '_' + Key) != Value}
        if not Changes and not Properties:
            return False
        Command = {'Maps':Changes, 'Fields':Properties, 'Name':Name}
        self._Apply_Command(Command, True)
        if self._Update_Depth:
            self._Pending_Commands.append(Command)
        else:
            self._Record([Command])
        self._Queue_Refresh()
        if Notify:
            self._Fire_Change(Name=Name)
        return True

    def _Apply_Command(self, Command, Forward):
        self._State_Revision += 1
        for Key, Delta in Command['Maps'].items():
            Target = getattr(self, Key)
            for Cell, Pair in Delta.items():
                Value = Pair[1 if Forward else 0]
                if Value == _Missing:
                    Target.pop(Cell, None)
                else:
                    Target[Cell] = deepcopy(Value)
        for Key, Pair in Command['Fields'].items():
            setattr(self, '_' + Key, deepcopy(Pair[1 if Forward else 0]))
        self._Reindex(Command['Maps'])
        if self._Model is not None and any(Key in self._Appearance_Names() for Key in Command['Fields']):
            self._Model._Invalidate()

    def _Merged(self, Row, Column):
        Values = self._Merge_Index._Find((Row, Column, Row, Column))
        return Values[0] if Values else None

    def _Anchor(self, Row, Column):
        Merge = self._Merged(Row, Column)
        return (Merge[0], Merge[1]) if Merge else (int(Row), int(Column))

    def _Expand_Range(self, Rect):
        while True:
            Before = Rect
            for Row, Column, Rows, Columns in self._Merge_Index._Find(Rect):
                Rect = (min(Rect[0], Row), min(Rect[1], Column), max(Rect[2], Row + Rows - 1), max(Rect[3], Column + Columns - 1))
            if Rect == Before:
                return Rect

    def _Range(self, Row, Column, End_Row=None, End_Column=None):
        Row, Column = int(Row), int(Column)
        End_Row = Row if End_Row is None else int(End_Row)
        End_Column = Column if End_Column is None else int(End_Column)
        Rect = (min(Row, End_Row), min(Column, End_Column), max(Row, End_Row), max(Column, End_Column))
        if not self._Valid_Cell(Rect[0], Rect[1]) or not self._Valid_Cell(Rect[2], Rect[3]):
            raise ValueError('Cell range is outside the sheet')
        return Rect

    def _In_Selection(self, Row, Column):
        return any(_Contains(Rect, Row, Column) for Rect in self._Selection_Ranges)

    def _Selection_Count(self):
        return sum((Rect[2] - Rect[0] + 1) * (Rect[3] - Rect[1] + 1) for Rect in self._Selection_Ranges)

    def _Selection_List(self):
        return [(Row, Column) for Rect in self._Selection_Ranges for Row in range(Rect[0], Rect[2] + 1) for Column in range(Rect[1], Rect[3] + 1)]

    def _Set_Ranges(self, Ranges, Anchor=None, Fire=False, Expand=True):
        Checked = [self._Range(*Rect) for Rect in Ranges]
        self._Selection_Ranges = _Disjoint([self._Expand_Range(Rect) for Rect in Checked]) if Expand else Checked
        if Anchor is not None and self._Valid_Cell(*Anchor):
            self._Selected = self._Anchor(*Anchor)
        elif self._Selection_Ranges:
            self._Selected = self._Anchor(*self._Selection_Ranges[0][:2])
        else:
            self._Selected = None
        self._Refresh_Selection()
        if Fire:
            self._Fire_Select()
        return True

    def _Resolve_Style(self, Row, Column):
        Layers = [self._Row_Styles.get(Row, {}), self._Column_Styles.get(Column, {})]
        Layers.extend(self._Range_Styles[Key][1] for Key in self._Style_Index._Find((Row, Column, Row, Column)))
        Layers.append(self._Cell_Styles.get((Row, Column), {}))
        Result = {}
        Orders = {}
        Border_Rules = []
        for Layer in Layers:
            Order = Layer.get('_Order', 0)
            Field_Orders = Layer.get('_Orders', {})
            for Key, Value in Layer.items():
                if Key.startswith('_') or Key == 'Borders':
                    continue
                Stamp = Field_Orders.get(Key, Order)
                if Stamp >= Orders.get(Key, -1):
                    Result[Key], Orders[Key] = Value, Stamp
            if 'Borders' in Layer:
                if '_Borders_Clear' in Layer or not Layer['Borders']:
                    Border_Rules.append((Layer.get('_Borders_Clear', Order), '', None, None, None))
                for Side, Value in Layer['Borders'].items():
                    Border_Rules.append((Field_Orders.get('Borders.' + Side, Order), Side, Value, Layer.get('_Border_Rect'), Layer.get('_Border_Kind', 'All')))
        for Stamp, Side, Value, Rect, Kind in sorted(Border_Rules, key=lambda Item:Item[0]):
            if not Side:
                Result['Borders'] = {}
                continue
            if Rect and Kind in ('Outside', 'Inside'):
                Span = self._Merged(Row, Column)
                Bottom, Right = (Span[0] + Span[2] - 1, Span[1] + Span[3] - 1) if Span else (Row, Column)
                Edges = {'Top':Row == Rect[0], 'Left':Column == Rect[1], 'Bottom':Bottom == Rect[2], 'Right':Right == Rect[3]}
                if Edges[Side] != (Kind == 'Outside'):
                    continue
            Result.setdefault('Borders', {})[Side] = Value
        return Result

    def _Next_Style(self, Style, Previous=None):
        self._Style_Serial += 1
        Previous = Previous or {}
        Result = deepcopy(Previous)
        Orders = dict(Previous.get('_Orders', {Key:Previous.get('_Order', 0) for Key in Previous if not Key.startswith('_')}))
        for Key, Value in Style.items():
            if Key == 'Borders':
                if Value:
                    Result['Borders'] = dict(Result.get('Borders', {}), **deepcopy(Value))
                    for Side in Value:
                        Orders['Borders.' + Side] = self._Style_Serial
                else:
                    Result['Borders'] = {}
                    Result['_Borders_Clear'] = self._Style_Serial
            else:
                Result[Key] = deepcopy(Value)
                if not Key.startswith('_'):
                    Orders[Key] = self._Style_Serial
        Result['_Order'], Result['_Orders'] = self._Style_Serial, Orders
        return Result

    def Begin_Update(self):
        self._Update_Depth += 1
        return self

    def End_Update(self):
        if self._Update_Depth <= 0:
            return False
        self._Update_Depth -= 1
        if not self._Update_Depth:
            self._Record(self._Pending_Commands)
            self._Pending_Commands = []
            self._Queue_Refresh()
            if self._Pending_Events:
                Names = list(dict.fromkeys(self._Pending_Events))
                self._Pending_Events = []
                self._Fire_Change(Name='batch', List=Names)
            if self._Pending_Select:
                self._Pending_Select = False
                self._Fire_Select()
        return True

    def Undo(self):
        if self._Update_Depth or not self._Undo_Stack or self._Disable or not self._Editable:
            return False
        Record = self._Undo_Stack.pop()
        self._History_Bytes -= Record['Bytes']
        for Command in reversed(Record['Commands']):
            self._Apply_Command(Command, False)
        self._Redo_Stack.append(Record)
        self._Queue_Refresh()
        self._Fire_Change(Name='undo')
        if self._On_Undo:
            self._On_Undo(self._Make_Event(Name='undo'))
        return True

    def Redo(self):
        if self._Update_Depth or not self._Redo_Stack or self._Disable or not self._Editable:
            return False
        Record = self._Redo_Stack.pop()
        for Command in Record['Commands']:
            self._Apply_Command(Command, True)
        self._Undo_Stack.append(Record)
        self._History_Bytes += Record['Bytes']
        self._Queue_Refresh()
        self._Fire_Change(Name='redo')
        if self._On_Redo:
            self._On_Redo(self._Make_Event(Name='redo'))
        return True
