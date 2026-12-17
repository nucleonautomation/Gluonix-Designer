from collections import OrderedDict
from bisect import bisect_left
from .X_Platform import Toolkit as UI
from . import X_Grid as WXGRID
from .X_Grid import GridWithLabelRenderersMixin
from .X_Base import _Color, _Font

class _Table_Grid(WXGRID.Grid, GridWithLabelRenderersMixin):
    def __init__(self, Parent):
        WXGRID.Grid.__init__(self, Parent, style=UI.WANTS_CHARS | UI.BORDER_NONE | UI.HSCROLL | UI.VSCROLL)
        GridWithLabelRenderersMixin.__init__(self)

    def _getRowTopBottom(self, Row):
        Top = self._Sheet_Owner._Row_Position(Row)
        return Top - 1, Top + self.GetRowSize(Row) - 1

    def _getColLeftRight(self, Column):
        Left = self.GetColLeft(Column)
        return Left - 1, Left + self.GetColSize(Column) - 1

class _Table_Label:
    def __init__(self, Owner, Axis):
        self._Owner = Owner
        self._Axis = Axis

    def Draw(self, Grid, DC, Rect, Index):
        Owner = self._Owner
        Style = Owner._Heading_Styles.get((self._Axis, Index), {})
        DC.SetPen(UI.Pen(_Color(Owner._Grid_Color)))
        DC.SetBrush(UI.Brush(_Color(Style.get('Background', Owner._Heading_Background))))
        DC.DrawRectangle(Rect)
        DC.SetTextForeground(_Color(Style.get('Foreground', Owner._Heading_Foreground)))
        DC.SetFont(_Font(Style.get('Font_Size', Owner._Heading_Font_Size), Style.get('Font_Weight', Owner._Heading_Font_Weight), Style.get('Font_Family', Owner._Heading_Font_Family)))
        Text_Rect = UI.Rect(Rect)
        Text_Rect.Deflate(3, 2)
        Text = Owner._Heading_Text(self._Axis, Index) if Index >= 0 else ''
        Grid.DrawTextRectangle(DC, Text, Text_Rect, UI.ALIGN_CENTER, UI.ALIGN_CENTER)

def _Fit_Text(Text, Mode, Width, Measure):
    if not Text or (not ('\n' in Text or '\r' in Text) and Measure(Text)<=Width):
        return Text
    if Mode=='Indicator':
        return '###' if Measure('###')<=Width else '#'
    End = '\u2026'
    Line = Text.splitlines()[0]
    Low,High = 0,len(Line)
    while Low<High:
        Mid = (Low+High+1)//2
        if Measure(Line[:Mid]+End)<=Width:
            Low = Mid
        else:
            High = Mid-1
    return Line[:Low]+End

class _Table_Renderer(WXGRID.GridCellStringRenderer):
    def __init__(self, Owner, Mode='Overflow'):
        WXGRID.GridCellStringRenderer.__init__(self)
        self._Owner = Owner
        self._Mode = Mode
        self._Wrapped = WXGRID.GridCellAutoWrapStringRenderer() if Mode=='Wrap' else None

    def Clone(self):
        return _Table_Renderer(self._Owner, self._Mode)

    def Draw(self, Grid, Attr, DC, Rect, Row, Column, Selected):
        Selected = self._Owner._In_Selection(Row, Column)
        Model = self._Owner._Model
        Model._Drawing_Text = True
        try:
            if self._Mode in ('Indicator','Ellipsis'):
                # Measure only visible cells, using the actual font and merged rect.
                # The original data must remain available for copying and auto-fit.
                DC.SetFont(Attr.font)
                Text = Model.GetValue(Row, Column)
                Display = _Fit_Text(Text, self._Mode, Rect.width-8, lambda T:DC.GetMultiLineTextExtent(T)[0])
                if Display!=Text:
                    Model._Display_Text = (Row, Column, Display)
            if self._Wrapped is not None:
                self._Wrapped.Draw(Grid, Attr, DC, Rect, Row, Column, Selected)
            else:
                WXGRID.GridCellStringRenderer.Draw(self, Grid, Attr, DC, Rect, Row, Column, Selected)
        finally:
            Model._Display_Text = None
            Model._Drawing_Text = False
        Style = self._Owner._Resolve_Style(Row, Column)
        Borders = Style.get('Borders', {})
        Border_Rect = Style.get('_Border_Rect')
        if Border_Rect:
            Kind = Style.get('_Border_Kind', 'All')
            Span = self._Owner._Merged(Row, Column)
            Bottom = Row + Span[2] - 1 if Span else Row
            Right = Column + Span[3] - 1 if Span else Column
            Edges = {'Top':Row == Border_Rect[0], 'Left':Column == Border_Rect[1], 'Bottom':Bottom == Border_Rect[2], 'Right':Right == Border_Rect[3]}
            Borders = {Side:Value for Side, Value in Borders.items() if Kind == 'All' or (Edges[Side] if Kind == 'Outside' else not Edges[Side])}
        Points = {'Top':(Rect.x, Rect.y, Rect.GetRight(), Rect.y), 'Bottom':(Rect.x, Rect.GetBottom(), Rect.GetRight(), Rect.GetBottom()), 'Left':(Rect.x, Rect.y, Rect.x, Rect.GetBottom()), 'Right':(Rect.GetRight(), Rect.y, Rect.GetRight(), Rect.GetBottom())}
        for Side, Border in Borders.items():
            if Side not in Points or not Border:
                continue
            DC.SetPen(UI.Pen(_Color(Border.get('Color', self._Owner._Grid_Color)), max(1, int(Border.get('Size', 1))), UI.PENSTYLE_DOT if Border.get('Style') == 'Dot' else UI.PENSTYLE_SOLID))
            DC.DrawLine(*Points[Side])

    def GetBestSize(self, Grid, Attr, DC, Row, Column):
        if self._Wrapped is not None:
            return self._Wrapped.GetBestSize(Grid, Attr, DC, Row, Column)
        return WXGRID.GridCellStringRenderer.GetBestSize(self, Grid, Attr, DC, Row, Column)

class _Table_Model(WXGRID.GridTableBase):
    # Values and attributes are requested on demand; empty sheet area has no cell objects.
    def __init__(self, Owner):
        WXGRID.GridTableBase.__init__(self)
        self._Owner = Owner
        self._Attrs = OrderedDict()
        self._Value_Reads = 0
        self._Attr_Reads = 0
        self._Last_Cell = None
        self._Drawing_Text = False
        self._Display_Text = None
        self._Overflow_Boundaries = {}
        self._Overflow_View = None

    def GetNumberRows(self):
        return int(self._Owner._Rows)

    def GetNumberCols(self):
        return int(self._Owner._Columns)

    def GetValue(self, Row, Column):
        self._Value_Reads += 1
        if self._Display_Text and self._Display_Text[:2]==(Row,Column):
            return self._Display_Text[2]
        return self._Owner._Native_Edit_Pending.get((Row, Column), self._Owner._Cell_Value(Row, Column))

    def SetValue(self, Row, Column, Value):
        self._Owner._Native_Edit_Pending[(Row, Column)] = str(Value)

    def IsEmptyCell(self, Row, Column):
        if self._Owner._Merged(Row, Column) or self.GetValue(Row, Column) != '':
            return False
        Grid = self._Owner._Grid
        if self._Drawing_Text or Grid is None:
            return True
        View = tuple(Grid.GetViewStart())
        if View != self._Overflow_View:
            self._Overflow_View = View
            self._Overflow_Boundaries.clear()
        Left = View[0] * Grid.GetScrollPixelsPerUnit()[0]
        First = Grid.XToCol(Left)
        if First <= 0 or Column != First - 1:
            return True
        # Bound native backward overflow searches when no off-screen text can reach the viewport.
        if Row not in self._Overflow_Boundaries:
            Keys = sorted(self._Owner._Data_Rows.get(Row, ()))
            Position = bisect_left(Keys, First)
            Allow = False
            if Position:
                Source = Keys[Position - 1]
                Style = self._Owner._Resolve_Style(Row, Source)
                if Style.get('Text_Mode', self._Owner._Cell_Text_Mode) == 'Overflow' and not self._Owner._Merge_Index._Find((Row, Source, Row, First - 1)):
                    DC = UI.ClientDC(Grid.GetGridWindow())
                    DC.SetFont(_Font(Style.get('Font_Size', self._Owner._Cell_Font_Size), Style.get('Font_Weight', self._Owner._Cell_Font_Weight), Style.get('Font_Family', self._Owner._Cell_Font_Family)))
                    Allow = Grid.GetColLeft(Source) + DC.GetMultiLineTextExtent(self._Owner._Cell_Value(Row, Source))[0] + 4 > Left
            self._Overflow_Boundaries[Row] = Allow
            if len(self._Overflow_Boundaries) > 1024:
                self._Overflow_Boundaries.clear()
                self._Overflow_Boundaries[Row] = Allow
        return self._Overflow_Boundaries[Row]

    def GetRowLabelValue(self, Row):
        return self._Owner._Heading_Text('Row', Row)

    def GetColLabelValue(self, Column):
        return self._Owner._Heading_Text('Column', Column)

    def CanHaveAttributes(self):
        return True

    def _Invalidate(self):
        if self._Last_Cell is not None and self._Owner._Grid is not None and self._Owner._Valid_Cell(*self._Last_Cell):
            self._Owner._Grid.RefreshAttr(*self._Last_Cell)
        for Attr in self._Attrs.values():
            Attr.DecRef()
        self._Attrs.clear()
        self._Overflow_Boundaries.clear()

    def _Dispose(self):
        for Attr in self._Attrs.values():
            Attr.DecRef()
        self._Attrs.clear()

    def GetAttr(self, Row, Column, Kind):
        self._Attr_Reads += 1
        self._Last_Cell = (Row, Column)
        Owner = self._Owner
        Style = Owner._Resolve_Style(Row, Column)
        Disabled = Owner._Cell_Is_Disabled(Row, Column)
        Span = Owner._Merged(Row, Column)
        Size = (Span[2], Span[3]) if Span and (Row, Column) == Span[:2] else (Span[0] - Row, Span[1] - Column) if Span else (1, 1)
        Key = (repr({Name:Value for Name, Value in Style.items() if Name != '_Order'}), Disabled, bool(Owner._Editable), Size)
        Attr = self._Attrs.get(Key)
        if Attr is None:
            Attr = WXGRID.GridCellAttr()
            Background = Style.get('Background', Owner._Cell_Background)
            Foreground = Style.get('Foreground', Owner._Cell_Foreground)
            if Disabled:
                Opacity = max(0.0, min(1.0, float(Owner._Cell_Disable_Opacity)))
                Base = _Color(Background)
                Color = _Color(Owner._Cell_Disable_Background)
                Background = '#%02x%02x%02x' % tuple(int(round(Color[Index] * Opacity + Base[Index] * (1 - Opacity))) for Index in range(3))
                Foreground = Owner._Cell_Disable_Foreground
            Attr.SetBackgroundColour(_Color(Background))
            Attr.SetTextColour(_Color(Foreground))
            Attr.SetFont(_Font(Style.get('Font_Size', Owner._Cell_Font_Size), Style.get('Font_Weight', Owner._Cell_Font_Weight), Style.get('Font_Family', Owner._Cell_Font_Family)))
            Horizontal = {'Left':UI.ALIGN_LEFT, 'Center':UI.ALIGN_CENTER, 'Right':UI.ALIGN_RIGHT}[Style.get('Align', Owner._Cell_Align)]
            Vertical = {'Top':UI.ALIGN_TOP, 'Center':UI.ALIGN_CENTER, 'Bottom':UI.ALIGN_BOTTOM}[Style.get('Vertical_Align', Owner._Cell_Vertical_Align)]
            Attr.SetAlignment(Horizontal, Vertical)
            Mode = Style.get('Text_Mode', Owner._Cell_Text_Mode)
            Attr.SetOverflow(Mode == 'Overflow' and not Span)
            Attr.SetReadOnly(Disabled or not Owner._Editable)
            Attr.SetSize(*Size)
            Attr.SetRenderer(_Table_Renderer(Owner, Mode))
            self._Attrs[Key] = Attr
            if len(self._Attrs) > 2048:
                self._Attrs.popitem(last=False)[1].DecRef()
        else:
            self._Attrs.move_to_end(Key)
        Attr.IncRef()
        return Attr
