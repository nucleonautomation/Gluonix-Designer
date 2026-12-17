from copy import deepcopy
from functools import wraps
import math
from .X_Platform import Toolkit as UI
_Word_Wrap = UI.wordwrap
from .X_Base import _Color, _Font
from .X_Table_State import _Missing, _Contains, _Intersects, _Range_Index

def _Safe(Function):
    @wraps(Function)
    def _Call(self, *Args, **Keywords):
        try:
            return Function(self, *Args, **Keywords)
        except Exception as Error:
            self._GUI.Error(f'{self._Type} -> {Function.__name__} -> {Error}')
            return False
    return _Call

def _Export_Value(Value):
    if isinstance(Value, dict):
        return {Key:_Export_Value(Item) for Key, Item in Value.items()}
    if isinstance(Value, (list, tuple)):
        return [_Export_Value(Item) for Item in Value]
    if isinstance(Value, float) and not math.isfinite(Value):
        raise ValueError('Sheet appearance requires finite numbers')
    if Value is None or isinstance(Value, (str, bool, int, float)):
        return Value
    raise ValueError('Sheet appearance contains an unsupported value')

class _Table_Edit_Mixin:
    def _Validate_Style(self, Style):
        Result = deepcopy(Style)
        Accepted = {'Background', 'Foreground', 'Font_Size', 'Font_Weight', 'Font_Family', 'Align', 'Vertical_Align', 'Text_Mode', 'Borders', 'Border_Color', 'Border_Size', 'Disable'}
        if set(Result) - Accepted:
            raise ValueError('Unknown cell appearance setting: ' + ', '.join(sorted(set(Result) - Accepted)))
        for Key, Values in [('Align', ('Left', 'Center', 'Right')), ('Vertical_Align', ('Top', 'Center', 'Bottom')), ('Text_Mode', ('Overflow', 'Clip', 'Wrap', 'Indicator', 'Ellipsis'))]:
            if Key in Result and Result[Key] not in Values:
                raise ValueError(Key + ' must be one of ' + ', '.join(Values))
        if 'Font_Size' in Result and (not math.isfinite(float(Result['Font_Size'])) or float(Result['Font_Size']) <= 0):
            raise ValueError('Font_Size must be a positive finite number')
        if 'Disable' in Result and not isinstance(Result['Disable'], bool):
            raise ValueError('Disable must be True or False')
        _Export_Value(Result)
        if 'Borders' in Result:
            Border = Result['Borders']
            if isinstance(Border, str):
                if Border not in ('All', 'Outside', 'Inside', 'None'):
                    raise ValueError('Borders must be All, Outside, Inside, None or a side dictionary')
                Result['_Border_Kind'] = Border
                Result['Borders'] = {Side:{'Color':Result.get('Border_Color', self._Grid_Color), 'Size':max(1, int(Result.get('Border_Size', 1)))} for Side in ('Top', 'Left', 'Bottom', 'Right')} if Border != 'None' else {}
            elif not isinstance(Border, dict) or set(Border) - {'Top', 'Left', 'Bottom', 'Right'}:
                raise ValueError('Border sides must be Top, Left, Bottom or Right')
            else:
                for Value in Border.values():
                    if Value and (not isinstance(Value, dict) or int(Value.get('Size', 1)) < 1 or Value.get('Style', 'Solid') not in ('Solid', 'Dot')):
                        raise ValueError('Each border needs Color, positive Size and Solid or Dot Style')
        Result.pop('Border_Color', None)
        Result.pop('Border_Size', None)
        return Result

    def Get(self, Row=0, Column=0):
        try:
            return self._Cell_Value(*self._Anchor(int(Row), int(Column))) if self._Valid_Cell(Row, Column) else ''
        except Exception:
            return ''

    @_Safe
    def Set(self, Value='', Row=0, Column=0):
        Row, Column = self._Anchor(*self._Range(Row, Column)[:2])
        if self._Cell_Is_Disabled(Row, Column):
            return False
        Old = self._Cell_Value(Row, Column)
        Value = '' if Value is None else str(Value)
        Changed = self._Commit({'_Data':{(Row, Column):Value if Value else _Missing}}, Name='set', Notify=False)
        if Changed:
            self._Fire_Change(Row=Row, Column=Column, Value=Value, Old_Value=Old, Name='set', Cells=[(Row, Column)])
        return True

    @_Safe
    def Set_Range(self, Values, Row=0, Column=0, Expand=False):
        if not isinstance(Values, (list, tuple)) or not Values or any(not isinstance(Line, (list, tuple)) for Line in Values):
            raise ValueError('Values must be a nonempty list of rows')
        Row, Column = int(Row), int(Column)
        Height, Width = len(Values), max((len(Line) for Line in Values), default=0)
        if Row < 0 or Column < 0 or not Width:
            raise ValueError('Invalid destination range')
        Fields = {'Rows':max(self._Rows, Row + Height), 'Columns':max(self._Columns, Column + Width)} if Expand else {}
        if not Expand:
            self._Range(Row, Column, Row + Height - 1, Column + Width - 1)
        Rect = (Row, Column, Row + Height - 1, Column + Width - 1)
        for Merge in self._Merge_Index._Find(Rect):
            if Merge[2:] != (1, 1) and not (Height == Width == 1):
                raise ValueError('Unmerge the destination before setting a multi-cell range')
        Changes = {}
        for Offset, Line in enumerate(Values):
            for Index, Value in enumerate(Line):
                Cell = self._Anchor(Row + Offset, Column + Index)
                if self._Cell_Is_Disabled(*Cell):
                    raise ValueError('Destination contains a disabled cell')
                Text = '' if Value is None else str(Value)
                Changes[Cell] = Text if Text else _Missing
        self._Commit({'_Data':Changes}, Fields, Name='set_range')
        return True

    @_Safe
    def Config_Cell(self, Row=0, Column=0, Background=None, Foreground=None, Font_Size=None, Font_Weight=None, Font_Family=None, Disable=None, **Appearance):
        Row, Column = self._Anchor(*self._Range(Row, Column)[:2])
        Style = {Key:Value for Key, Value in dict(Background=Background, Foreground=Foreground, Font_Size=Font_Size, Font_Weight=Font_Weight, Font_Family=Font_Family, Disable=Disable, **Appearance).items() if Value is not None}
        if not Style:
            return True
        Style = self._Validate_Style(Style)
        Maps = {'_Cell_Styles':{(Row, Column):self._Next_Style(Style, self._Cell_Styles.get((Row, Column)))}}
        if Disable is not None:
            Maps['_Disabled_Cells'] = {(Row, Column):True if Disable else _Missing}
        self._Commit(Maps, Name='format')
        return True

    @_Safe
    def Config_Range(self, Row=0, Column=0, End_Row=None, End_Column=None, **Appearance):
        Rect = self._Expand_Range(self._Range(Row, Column, End_Row, End_Column))
        if not Appearance:
            return True
        Style = self._Validate_Style(Appearance)
        Style['_Border_Rect'] = Rect
        Key = self._Range_Appearance_Keys.get(Rect) if 'Borders' not in Style else None
        Previous = self._Range_Styles[Key][1] if Key is not None else None
        Style = self._Next_Style(Style, Previous)
        self._Commit({'_Range_Styles':{self._Style_Serial if Key is None else Key:(Rect, Style)}}, Name='format')
        return True

    @_Safe
    def Config_Row(self, Row=0, Height=None, **Appearance):
        Row = int(Row)
        self._Range(Row, 0)
        Maps = {}
        if Appearance:
            Maps['_Row_Styles'] = {Row:self._Next_Style(self._Validate_Style(Appearance), self._Row_Styles.get(Row))}
        if Height is not None:
            Maps['_Row_Heights'] = {Row:max(1, int(Height))}
        self._Commit(Maps, Name='row')
        return True

    @_Safe
    def Config_Column(self, Column=0, Width=None, **Appearance):
        Column = int(Column)
        self._Range(0, Column)
        Maps = {}
        if Appearance:
            Maps['_Column_Styles'] = {Column:self._Next_Style(self._Validate_Style(Appearance), self._Column_Styles.get(Column))}
        if Width is not None:
            Maps['_Column_Widths'] = {Column:max(1, int(Width))}
        self._Commit(Maps, Name='column')
        return True

    @_Safe
    def Cell_Appearance(self, Row=0, Column=0):
        self._Range(Row, Column)
        return {Key:deepcopy(Value) for Key, Value in self._Resolve_Style(*self._Anchor(int(Row), int(Column))).items() if not Key.startswith('_')}

    @_Safe
    def Disable_Cell(self, Row=0, Column=0):
        Cell = self._Anchor(*self._Range(Row, Column)[:2])
        self._Commit({'_Disabled_Cells':{Cell:True}}, Name='disable_cell')
        return True

    @_Safe
    def Enable_Cell(self, Row=0, Column=0):
        Cell = self._Anchor(*self._Range(Row, Column)[:2])
        Style = self._Next_Style({'Disable':False}, self._Cell_Styles.get(Cell))
        self._Commit({'_Disabled_Cells':{Cell:_Missing}, '_Cell_Styles':{Cell:Style}}, Name='enable_cell')
        return True

    @_Safe
    def Merge(self, Row=0, Column=0, End_Row=None, End_Column=None, Clear=False):
        Rect = self._Range(Row, Column, End_Row, End_Column)
        if self._Disable or getattr(self, '_Editing', None) or self._Merge_Index._Find(Rect) or Rect[:2] == Rect[2:]:
            return False
        Covered = {Key:Value for Key, Value in self._Range_Data(Rect).items() if Key != Rect[:2] and Value != ''}
        if Covered and not Clear:
            raise ValueError('Merge would hide existing values; use Clear=True explicitly or clear them first')
        if any(_Contains(Rect, *Key) for Key in self._Disabled_Cells) or any(self._Range_Styles[Key][1].get('Disable') for Key in self._Style_Index._Find(Rect)):
            raise ValueError('Merge contains disabled cells')
        if any(Rect[0] <= Key <= Rect[2] and Style.get('Disable') for Key, Style in self._Row_Styles.items()) or any(Rect[1] <= Key <= Rect[3] and Style.get('Disable') for Key, Style in self._Column_Styles.items()):
            raise ValueError('Merge contains a disabled row or column')
        self._Commit({'_Merges':{Rect[:2]:(Rect[2] - Rect[0] + 1, Rect[3] - Rect[1] + 1)}, '_Data':{Key:_Missing for Key in Covered}}, Name='merge')
        self._Set_Ranges([Rect], Anchor=Rect[:2], Fire=True)
        return True

    @_Safe
    def Unmerge(self, Row=0, Column=0, End_Row=None, End_Column=None):
        Rect = self._Range(Row, Column, End_Row, End_Column)
        if self._Disable:
            return False
        Changes = {(Value[0], Value[1]):_Missing for Value in self._Merge_Index._Find(Rect)}
        return self._Commit({'_Merges':Changes}, Name='unmerge')

    def Merges(self):
        return [(Row, Column, Row + Span[0] - 1, Column + Span[1] - 1) for (Row, Column), Span in sorted(self._Merges.items())]

    @_Safe
    def Select_Range(self, Row=0, Column=0, End_Row=None, End_Column=None, Add=False):
        Rect = self._Range(Row, Column, End_Row, End_Column)
        self._Select_Start = Rect[:2]
        return self._Set_Ranges((self._Selection_Ranges if Add else []) + [Rect], Anchor=Rect[:2], Fire=True)

    @_Safe
    def Clear_Selection(self):
        self._Select_Start = None
        self._Pointer = None
        return self._Set_Ranges([],Fire=True)

    def Selected(self):
        return sorted(self._Selection_List())

    def Selected_Ranges(self):
        return list(self._Selection_Ranges)

    @_Safe
    def Shape(self, Rows=None, Columns=None):
        if Rows is None and Columns is None:
            return [self._Rows, self._Columns]
        New_Rows = self._Rows if Rows is None else max(1, int(Rows))
        New_Columns = self._Columns if Columns is None else max(1, int(Columns))
        Maps = {}
        for Name in ('_Data', '_Cell_Styles', '_Disabled_Cells'):
            Maps[Name] = {Key:_Missing for Key in getattr(self, Name) if Key[0] >= New_Rows or Key[1] >= New_Columns}
        Maps['_Merges'] = {Key:_Missing for Key, Span in self._Merges.items() if Key[0] + Span[0] > New_Rows or Key[1] + Span[1] > New_Columns}
        Maps['_Range_Styles'] = {}
        for Key, (Rect, Style) in self._Range_Styles.items():
            Clipped = (Rect[0], Rect[1], min(Rect[2], New_Rows - 1), min(Rect[3], New_Columns - 1))
            Value = _Missing if Clipped[0] > Clipped[2] or Clipped[1] > Clipped[3] else (Clipped, dict(Style, _Border_Rect=Clipped))
            Maps['_Range_Styles'][Key] = Value
        for Name in ('_Headings', '_Heading_Styles'):
            Maps[Name] = {Key:_Missing for Key in getattr(self, Name) if Key[1] >= (New_Rows if Key[0] == 'Row' else New_Columns)}
        for Name, Limit in (('_Row_Heights', New_Rows), ('_Column_Widths', New_Columns), ('_Row_Styles', New_Rows), ('_Column_Styles', New_Columns)):
            Maps[Name] = {Key:_Missing for Key in getattr(self, Name) if Key >= Limit}
        self._Commit(Maps, {'Rows':New_Rows, 'Columns':New_Columns}, Name='shape')
        return [self._Rows, self._Columns]

    @_Safe
    def Clear(self, Reset_Headings=False):
        Names = [Name for Name in self._Map_Names() if Reset_Headings or Name not in ('_Headings', '_Heading_Styles')]
        self._Commit({Name:{Key:_Missing for Key in getattr(self, Name)} for Name in Names}, Name='clear')
        self._Set_Ranges([])
        return True

    def _Heading_Key(self, Row, Column, Axis=None):
        Axis = Axis or ('Column' if int(Row) == 0 and self._Column_Heading else 'Row')
        Index = int(Column) if Axis == 'Column' else int(Row)
        if Axis not in ('Column', 'Row') or not 0 <= Index < (self._Columns if Axis == 'Column' else self._Rows):
            raise ValueError('Invalid heading address')
        return (Axis, Index)

    @_Safe
    def Set_Heading(self, Value='', Row=0, Column=0, Axis=None):
        Key = self._Heading_Key(Row, Column, Axis)
        self._Commit({'_Headings':{Key:'' if Value is None else str(Value)}}, Name='heading')
        return True

    @_Safe
    def Get_Heading(self, Row=0, Column=0, Axis=None):
        return self._Headings.get(self._Heading_Key(Row, Column, Axis), '')

    @_Safe
    def Config_Heading(self, Row=0, Column=0, Background=None, Foreground=None, Font_Size=None, Font_Weight=None, Font_Family=None, Axis=None):
        Key = self._Heading_Key(Row, Column, Axis)
        Style = dict(self._Heading_Styles.get(Key, {}))
        Style.update({Name:Value for Name, Value in dict(Background=Background, Foreground=Foreground, Font_Size=Font_Size, Font_Weight=Font_Weight, Font_Family=Font_Family).items() if Value is not None})
        self._Validate_Style(Style)
        self._Commit({'_Heading_Styles':{Key:Style}}, Name='heading_format')
        return True

    @_Safe
    def Auto_Fit(self, Column=None, Row=None, Maximum=800):
        if self._Grid is None:
            return False
        if (Column is None) == (Row is None):
            raise ValueError('Choose one column or row to auto-fit')
        DC = UI.ClientDC(self._Grid)
        Maximum = max(16, int(Maximum))
        Best = 16
        Rect = (0, int(Column), self._Rows - 1, int(Column)) if Column is not None else (int(Row), 0, int(Row), self._Columns - 1)
        for (Item_Row, Item_Column), Value in self._Range_Data(Rect).items():
            if (Column is not None and Item_Column != int(Column)) or (Row is not None and Item_Row != int(Row)) or self._Merged(Item_Row, Item_Column):
                continue
            Style = self._Resolve_Style(Item_Row, Item_Column)
            DC.SetFont(_Font(Style.get('Font_Size', self._Cell_Font_Size), Style.get('Font_Weight', self._Cell_Font_Weight), Style.get('Font_Family', self._Cell_Font_Family)))
            Size = DC.GetMultiLineTextExtent(str(Value))
            Height = Size[1]
            if Row is not None and Style.get('Text_Mode', self._Cell_Text_Mode) == 'Wrap':
                Wrapped = _Word_Wrap(str(Value), max(1, self._Grid.GetColSize(Item_Column) - 6), DC, breakLongWords=True)
                Height = DC.GetMultiLineTextExtent(Wrapped)[1] + 4
            Best = max(Best, (Size[0] if Column is not None else Height) + 10)
        return self.Config_Column(Column, Width=min(Maximum, Best)) if Column is not None else self.Config_Row(Row, Height=min(Maximum, Best))

    @_Safe
    def Export(self):
        Maps = {}
        for Name in self._Map_Names():
            Maps[Name[1:]] = [[list(Key) if isinstance(Key, tuple) else Key, _Export_Value(Value)] for Key, Value in sorted(getattr(self, Name).items())]
        return {'Type':'Table', 'Version':2, 'Size':{Name:deepcopy(getattr(self, '_' + Name)) for Name in self._Size_Names()}, 'Appearance':{Name:deepcopy(getattr(self, '_' + Name)) for Name in self._Appearance_Names()}, 'Sheet':Maps}

    def _Prepare_Import(self, Data):
        if not isinstance(Data, dict) or Data.get('Type', 'Table') != 'Table' or Data.get('Version', 1) not in (1, 2):
            raise ValueError('Unsupported Table state')
        Size = Data.get('Size', {})
        Appearance = Data.get('Appearance', {})
        if not isinstance(Appearance, dict):
            raise ValueError('Invalid sheet appearance')
        Fields = {Name:deepcopy(Size.get(Name, getattr(self, '_' + Name))) for Name in self._Size_Names()}
        Fields.update({Name:deepcopy(Appearance.get(Name, getattr(self, '_' + Name))) for Name in self._Appearance_Names()})
        _Export_Value(Fields)
        self._Validate_Style({'Font_Size':Fields['Cell_Font_Size'], 'Align':Fields['Cell_Align'], 'Vertical_Align':Fields['Cell_Vertical_Align'], 'Text_Mode':Fields['Cell_Text_Mode']})
        self._Validate_Style({'Font_Size':Fields['Heading_Font_Size']})
        if not 0 <= float(Fields['Cell_Disable_Opacity']) <= 1 or int(Fields['Grid_Size']) < 0 or int(Fields['Scrollbar_Size']) < 1:
            raise ValueError('Invalid opacity, grid size or scrollbar size')
        if any(type(Fields[Name]) is not bool for Name in ('Scrollbar_Active', 'Custom_Scrollbars', 'Sticky_Heading')):
            raise ValueError('Invalid sheet display option')
        Fields['Rows'], Fields['Columns'] = int(Fields['Rows']), int(Fields['Columns'])
        if Fields['Rows'] < 1 or Fields['Columns'] < 1:
            raise ValueError('Table dimensions must be positive')
        if any(type(Fields[Name]) is not bool for Name in ('Column_Heading', 'Row_Heading')):
            raise ValueError('Heading visibility must be True or False')
        for Name in ('Cell_Width', 'Cell_Height', 'Heading_Width', 'Heading_Height'):
            if not math.isfinite(float(Fields[Name])) or float(Fields[Name]) < 1:
                raise ValueError('Invalid table dimension: ' + Name)
        Result = {Name:{} for Name in self._Map_Names()}
        if Data.get('Version', 1) == 2:
            if not isinstance(Data.get('Sheet'), dict):
                raise ValueError('Missing sheet data')
            for Name in self._Map_Names():
                for Key, Value in Data['Sheet'].get(Name[1:], []):
                    Key = tuple(Key) if isinstance(Key, list) else int(Key)
                    if Key in Result[Name]:
                        raise ValueError('Duplicate sheet address')
                    Result[Name][Key] = deepcopy(Value)
        else:
            for Name in ('_Data', '_Headings', '_Cell_Styles', '_Heading_Styles'):
                for Key, Value in Data.get(Name[1:], {}).items():
                    Parts = str(Key).split(',')
                    if len(Parts) != 2:
                        raise ValueError('Invalid legacy cell address')
                    Row, Column = map(int, Parts)
                    Target = ('Column', Column) if Name in ('_Headings', '_Heading_Styles') and Row == 0 and Fields['Column_Heading'] else ('Row', Row) if Name in ('_Headings', '_Heading_Styles') else (Row, Column)
                    Result[Name][Target] = deepcopy(Value)
            Result['_Disabled_Cells'] = {tuple(map(int, str(Key).split(','))):True for Key in Data.get('Disabled_Cells', [])}
        for Name in ('_Data', '_Cell_Styles', '_Disabled_Cells', '_Merges'):
            for Key in Result[Name]:
                if len(Key) != 2 or any(type(Value) is not int for Value in Key) or not (0 <= Key[0] < Fields['Rows'] and 0 <= Key[1] < Fields['Columns']):
                    raise ValueError('Cell address outside imported sheet')
        Result['_Data'] = {Key:str(Value) for Key, Value in Result['_Data'].items() if Value is not None and str(Value) != ''}
        for Name in ('_Row_Styles', '_Row_Heights', '_Column_Styles', '_Column_Widths'):
            Limit = Fields['Rows'] if Name.startswith('_Row') else Fields['Columns']
            if any(type(Key) is not int or not 0 <= Key < Limit for Key in Result[Name]):
                raise ValueError('Invalid row or column address')
        for Name in ('_Row_Heights', '_Column_Widths'):
            if any(type(Value) is not int or Value < 1 for Value in Result[Name].values()):
                raise ValueError('Invalid row or column size')
        for Name in ('_Headings', '_Heading_Styles'):
            for Key in Result[Name]:
                if len(Key) != 2 or Key[0] not in ('Row', 'Column') or type(Key[1]) is not int or not 0 <= Key[1] < Fields['Rows' if Key[0] == 'Row' else 'Columns']:
                    raise ValueError('Invalid heading address')
        Styles = list(Result['_Cell_Styles'].values()) + list(Result['_Row_Styles'].values()) + list(Result['_Column_Styles'].values()) + list(Result['_Heading_Styles'].values())
        for Key, Value in Result['_Range_Styles'].items():
            Rect, Style = Value
            if len(Rect) != 4 or any(type(Item) is not int for Item in Rect) or not (0 <= Rect[0] <= Rect[2] < Fields['Rows'] and 0 <= Rect[1] <= Rect[3] < Fields['Columns']):
                raise ValueError('Invalid appearance range')
            Result['_Range_Styles'][Key] = (tuple(Rect), Style)
            Styles.append(Style)
        for Style in Styles:
            if not isinstance(Style, dict):
                raise ValueError('Invalid cell appearance')
            if set(Key for Key in Style if Key.startswith('_')) - {'_Order', '_Orders', '_Borders_Clear', '_Border_Rect', '_Border_Kind'}:
                raise ValueError('Unknown appearance metadata')
            if type(Style.get('_Order', 0)) is not int or Style.get('_Order', 0) < 0:
                raise ValueError('Invalid appearance order')
            if not isinstance(Style.get('_Orders', {}), dict) or any(not isinstance(Key, str) or type(Value) is not int or Value < 0 for Key, Value in Style.get('_Orders', {}).items()):
                raise ValueError('Invalid appearance field order')
            if type(Style.get('_Borders_Clear', 0)) is not int or Style.get('_Borders_Clear', 0) < 0:
                raise ValueError('Invalid border reset order')
            if '_Border_Rect' in Style:
                Rect = Style['_Border_Rect']
                if not isinstance(Rect, (list, tuple)) or len(Rect) != 4 or any(type(Item) is not int for Item in Rect):
                    raise ValueError('Invalid border bounds')
                if not (0 <= Rect[0] <= Rect[2] < Fields['Rows'] and 0 <= Rect[1] <= Rect[3] < Fields['Columns']):
                    raise ValueError('Border bounds are outside imported sheet')
                Style['_Border_Rect'] = tuple(Rect)
            if Style.get('_Border_Kind', 'All') not in ('All', 'Outside', 'Inside', 'None'):
                raise ValueError('Invalid border mode')
            self._Validate_Style({Key:Value for Key, Value in Style.items() if not Key.startswith('_')})
        Rectangles = []
        for (Row, Column), Span in Result['_Merges'].items():
            if len(Span) != 2 or any(type(Value) is not int or Value < 1 for Value in Span):
                raise ValueError('Invalid merged cell span')
            Rect = (Row, Column, Row + Span[0] - 1, Column + Span[1] - 1)
            if Rect[2] >= Fields['Rows'] or Rect[3] >= Fields['Columns']:
                raise ValueError('Out-of-bounds merged cells')
            Rectangles.append(Rect)
            Result['_Merges'][(Row, Column)] = tuple(Span)
        Index = _Range_Index([(Rect, Rect) for Rect in Rectangles])
        if any(len(Index._Find(Rect)) > 1 for Rect in Rectangles):
            raise ValueError('Overlapping merged cells')
        for Key in Result['_Data']:
            Matches = Index._Find((*Key, *Key))
            if Matches and Key != Matches[0][:2]:
                raise ValueError('Covered merged cells contain hidden data')
        return Result, Fields

    @_Safe
    def Import(self, Data):
        Result, Fields = self._Prepare_Import(Data)
        Maps = {Name:{Key:_Missing for Key in getattr(self, Name)} for Name in self._Map_Names()}
        for Name, Values in Result.items():
            Maps[Name].update(Values)
        self._Commit(Maps, Fields, Name='import')
        Orders = [self._Style_Serial]
        Orders.extend(int(Style.get('_Order', 0)) for Name in ('_Cell_Styles', '_Row_Styles', '_Column_Styles') for Style in getattr(self, Name).values())
        Orders.extend(int(Style.get('_Order', 0)) for Rect, Style in self._Range_Styles.values())
        self._Style_Serial = max(Orders)
        self._Set_Ranges([])
        return True
