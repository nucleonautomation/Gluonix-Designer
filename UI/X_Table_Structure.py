from copy import deepcopy
from .X_Table_Edit import _Safe
from .X_Table_State import _Missing

class _Table_Structure_Mixin:
    def _Shift_Interval(self, Start, End, Position, Count, Delete):
        if not Delete:
            return (Start + Count, End + Count) if Start >= Position else (Start, End + Count) if End >= Position else (Start, End)
        Before = max(0, min(End + 1, Position) - Start)
        After = max(0, End - max(Start, Position + Count) + 1)
        if not Before and not After:
            return None
        New_Start = Start if Start < Position else max(Start, Position + Count) - Count
        return New_Start, New_Start + Before + After - 1

    def _Structure(self, Axis, Position, Count, Delete):
        Position, Count = int(Position), int(Count)
        Length = self._Rows if Axis == 0 else self._Columns
        if self._Disable or Position < 0 or Count < 1 or Position > Length or (Delete and (Position + Count > Length or Count >= Length)):
            return False
        def Shift(Index):
            if not Delete:
                return Index + Count if Index >= Position else Index
            return None if Position <= Index < Position + Count else Index - Count if Index >= Position + Count else Index
        Result = {Name:{} for Name in self._Map_Names()}
        for Name in ('_Data', '_Cell_Styles', '_Disabled_Cells'):
            for Key, Value in getattr(self, Name).items():
                Index = Shift(Key[Axis])
                if Index is not None:
                    New_Key = (Index, Key[1]) if Axis == 0 else (Key[0], Index)
                    Result[Name][New_Key] = deepcopy(Value)
        for Name in ('_Headings', '_Heading_Styles'):
            for (Kind, Index), Value in getattr(self, Name).items():
                New_Index = Shift(Index) if Kind == ('Row' if Axis == 0 else 'Column') else Index
                if New_Index is not None:
                    Result[Name][(Kind, New_Index)] = deepcopy(Value)
        for Name in ('_Row_Heights', '_Row_Styles', '_Column_Widths', '_Column_Styles'):
            for Index, Value in getattr(self, Name).items():
                New_Index = Shift(Index) if Name.startswith('_Row' if Axis == 0 else '_Column') else Index
                if New_Index is not None:
                    Result[Name][New_Index] = deepcopy(Value)
        for Key, (Rect, Style) in self._Range_Styles.items():
            New_Interval = self._Shift_Interval(Rect[Axis], Rect[Axis + 2], Position, Count, Delete)
            if New_Interval is not None:
                New_Rect = list(Rect)
                New_Rect[Axis], New_Rect[Axis + 2] = New_Interval
                New_Style = deepcopy(Style)
                if '_Border_Rect' in New_Style:
                    New_Style['_Border_Rect'] = tuple(New_Rect)
                Result['_Range_Styles'][Key] = (tuple(New_Rect), New_Style)
        for (Row, Column), Span in self._Merges.items():
            Start = Row if Axis == 0 else Column
            New_Interval = self._Shift_Interval(Start, Start + Span[Axis] - 1, Position, Count, Delete)
            if New_Interval is None:
                continue
            New_Key = (New_Interval[0], Column) if Axis == 0 else (Row, New_Interval[0])
            New_Span = (New_Interval[1] - New_Interval[0] + 1, Span[1]) if Axis == 0 else (Span[0], New_Interval[1] - New_Interval[0] + 1)
            if New_Span != (1, 1):
                Result['_Merges'][New_Key] = New_Span
            if Shift(Start) is None:
                for Name in ('_Data', '_Cell_Styles', '_Disabled_Cells'):
                    if (Row, Column) in getattr(self, Name):
                        Result[Name][New_Key] = deepcopy(getattr(self, Name)[(Row, Column)])
        Maps = {}
        for Name in self._Map_Names():
            Maps[Name] = {Key:_Missing for Key in getattr(self, Name)}
            Maps[Name].update(Result[Name])
        self._Commit(Maps, {'Rows' if Axis == 0 else 'Columns':Length + (-Count if Delete else Count)}, Name=('delete_' if Delete else 'insert_') + ('rows' if Axis == 0 else 'columns'))
        self._Set_Ranges([])
        return True

    @_Safe
    def Insert_Rows(self, Row=0, Count=1):
        return self._Structure(0, Row, Count, False)

    @_Safe
    def Delete_Rows(self, Row=0, Count=1):
        return self._Structure(0, Row, Count, True)

    @_Safe
    def Insert_Columns(self, Column=0, Count=1):
        return self._Structure(1, Column, Count, False)

    @_Safe
    def Delete_Columns(self, Column=0, Count=1):
        return self._Structure(1, Column, Count, True)
