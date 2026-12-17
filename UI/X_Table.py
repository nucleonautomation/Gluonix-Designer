from copy import deepcopy
from types import SimpleNamespace
from bisect import bisect_left
from itertools import accumulate
from .X_Platform import Toolkit as UI, Base as _Base
from . import X_Grid as WXGRID
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font
from .X_Scrollbar import _Scrollbar
from .X_Table_State import _Table_State_Mixin, _Missing, _Subtract, _Contains
from .X_Table_Edit import _Table_Edit_Mixin, _Safe
from .X_Table_Structure import _Table_Structure_Mixin
from .X_Table_Clipboard import _Table_Clipboard_Mixin
from .X_Table_Model import _Table_Grid, _Table_Model, _Table_Label
from .X_Table_Load import _Table_Load_Mixin

class Table(_Table_Edit_Mixin, _Table_Structure_Mixin, _Table_Clipboard_Mixin, _Table_Load_Mixin, _Table_State_Mixin, Base_Widget):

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
        'Height': 260,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Rows': 5,
        'Columns': 5,
        'Column_Heading': True,
        'Row_Heading': False,
        'Cell_Width': 120,
        'Cell_Height': 32,
        'Heading_Width': 120,
        'Heading_Height': 32,
        'Cell_Background': '#ffffff',
        'Cell_Foreground': '#000000',
        'Cell_Font_Size': 12,
        'Cell_Font_Weight': 'normal',
        'Cell_Font_Family': 'Helvetica',
        'Cell_Disable_Background': '#e5e7eb',
        'Cell_Disable_Foreground': '#7b7d7d',
        'Cell_Disable_Opacity': 0.65,
        'Heading_Background': '#f3f4f6',
        'Heading_Foreground': '#000000',
        'Heading_Font_Size': 12,
        'Heading_Font_Weight': '700',
        'Heading_Font_Family': 'Helvetica',
        'Selected_Background': '#d0e4f5',
        'Selected_Foreground': False,
        'Edit_Background': '#ffffff',
        'Edit_Foreground': '#000000',
        'Grid_Color': '#d9d9d9',
        'Grid_Size': 1,
        'Editable': True,
        'Disable': False,
        'Tooltip_Delay': 0.5,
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
        'Scrollbar_Active': True,
        'Scrollbar_Size': 10,
        'Sticky_Heading': True,
        'Cell_Align': 'Left',
        'Cell_Vertical_Align': 'Center',
        'Cell_Text_Mode': 'Overflow',
        'Row_Resize': True,
        'Column_Resize': True,
        'History_Limit': 100,
        'History_Memory_Limit': 64,
        'Clipboard_Cell_Limit': 1000000,
        'Event_Cell_Limit': 10000,
        'Custom_Scrollbars': True,
        'Scrollbar_Color': False,
        'Scrollbar_Hover_Color': False,
        'Scrollbar_Track_Color': False,
        'Context_Menu': True,
        'Menu_Labels': {},
    }

    def __init__(self, Main, *Args, **Keywords):
        self._Grid = None
        self._Load_Generation = 0
        self._Load_Worker = None
        self._Load_Future = None
        self._Load_Job = None
        self._Model = None
        self._Bar_X = None
        self._Bar_Y = None
        self._Native_Edit_Pending = {}
        self._Editing = None
        self._Edit_Start_Value = ''
        self._Grid_Selecting = False
        self._Refresh_Scheduled = False
        self._Input_Block = False
        self._Grid_Rows = 0
        self._Grid_Columns = 0
        self._Applied_Default_Sizes = None
        self._Applied_Row_Heights = {}
        self._Row_Size_Keys = []
        self._Row_Size_Prefix = [0]
        self._Applied_Column_Widths = {}
        self._Clipboard_Text = ''
        self._Clipboard_Payload = None
        self._Context = None
        self._On_Select = False
        for Name in ('Copy', 'Cut', 'Paste', 'Delete', 'Edit_Start', 'Edit_Finish', 'Undo', 'Redo'):
            setattr(self, '_On_' + Name, False)
        super().__init__(Main, *Args, **Keywords)
        self._Initialize_State()

    def _Create_Widget(self, Parent):
        Frame = Draw_Panel(Parent, self)
        Grid = _Table_Grid(Frame)
        Grid._Sheet_Owner = self
        self._Model = _Table_Model(self)
        Grid.SetTable(self._Model, True, WXGRID.Grid.SelectCells)
        self._Grid_Rows, self._Grid_Columns = self._Rows, self._Columns
        Grid.SetDefaultRowLabelRenderer(_Table_Label(self, 'Row'))
        Grid.SetDefaultColLabelRenderer(_Table_Label(self, 'Column'))
        Grid.SetCornerLabelRenderer(_Table_Label(self, 'Corner'))
        Grid.EnableDragGridSize(False)
        for Event, Handler in [(WXGRID.EVT_GRID_CELL_LEFT_CLICK, self._Cell_Click), (WXGRID.EVT_GRID_CELL_LEFT_DCLICK, self._Cell_Double), (WXGRID.EVT_GRID_SELECT_CELL, self._Cell_Select), (WXGRID.EVT_GRID_RANGE_SELECT, self._Range_Select), (WXGRID.EVT_GRID_CELL_CHANGED, self._Cell_Changed), (WXGRID.EVT_GRID_EDITOR_SHOWN, self._Editor_Shown), (WXGRID.EVT_GRID_EDITOR_HIDDEN, self._Editor_Hidden), (WXGRID.EVT_GRID_COL_SIZE, self._Column_Resized), (WXGRID.EVT_GRID_ROW_SIZE, self._Row_Resized), (WXGRID.EVT_GRID_LABEL_LEFT_DCLICK, self._Label_Double), (WXGRID.EVT_GRID_CELL_RIGHT_CLICK, self._Context_Click)]:
            Grid.Bind(Event, Handler)
        Grid.Bind(UI.EVT_KEY_DOWN, self._Key)
        Grid.Bind(UI.EVT_SET_FOCUS, self._Focus_In)
        self._Wheel_Move = [0.0,0.0]
        self._Scroll_Queued = False
        Grid.Bind(UI.EVT_MOUSEWHEEL, self._Wheel_Scroll)
        Grid.Bind(UI.EVT_SCROLLWIN, self._Scrolled)
        Grid.Bind(UI.EVT_WINDOW_DESTROY, self._Grid_Destroyed)
        Frame.Bind(UI.EVT_SIZE, self._Frame_Size)
        self._Bar_X = _Scrollbar(Frame, self, Vertical=False)
        self._Bar_Y = _Scrollbar(Frame, self)
        self._Bar_X.Bind(UI.EVT_SCROLL, self._Custom_Scroll)
        self._Bar_Y.Bind(UI.EVT_SCROLL, self._Custom_Scroll)
        self._Grid = Grid
        self._Body = Grid
        return Frame

    def _Valid_Cell(self, Row, Column):
        try:
            return 0 <= int(Row) < int(self._Rows) and 0 <= int(Column) < int(self._Columns)
        except Exception:
            return False

    def _Data_Key(self, Row, Column):
        return (int(Row), int(Column))

    def _Heading_Text(self, Axis, Index):
        return str(self._Headings.get((Axis, Index), self._Column_Name(Index) if Axis == 'Column' else str(Index + 1)))

    def _Cell_Is_Disabled(self, Row, Column):
        Row, Column = self._Anchor(int(Row), int(Column))
        return bool(self._Disable or (Row, Column) in self._Disabled_Cells or self._Resolve_Style(Row, Column).get('Disable', False))

    def _Cell_Style(self, Row, Column):
        Style = self._Resolve_Style(Row, Column)
        return (Style.get('Background', self._Cell_Background), Style.get('Foreground', self._Cell_Foreground), Style.get('Font_Size', self._Cell_Font_Size), Style.get('Font_Weight', self._Cell_Font_Weight), Style.get('Font_Family', self._Cell_Font_Family))

    @_Safe
    def _Sync_Grid_Size(self):
        if self._Grid is None:
            return False
        for Axis, Current, Wanted, Append, Delete in [('Rows', self._Grid_Rows, int(self._Rows), WXGRID.GRIDTABLE_NOTIFY_ROWS_APPENDED, WXGRID.GRIDTABLE_NOTIFY_ROWS_DELETED), ('Columns', self._Grid_Columns, int(self._Columns), WXGRID.GRIDTABLE_NOTIFY_COLS_APPENDED, WXGRID.GRIDTABLE_NOTIFY_COLS_DELETED)]:
            if Wanted > Current:
                self._Grid.ProcessTableMessage(WXGRID.GridTableMessage(self._Model, Append, Wanted - Current))
            elif Wanted < Current:
                self._Grid.ProcessTableMessage(WXGRID.GridTableMessage(self._Model, Delete, Wanted, Current - Wanted))
        self._Grid_Rows, self._Grid_Columns = int(self._Rows), int(self._Columns)
        return True

    @_Safe
    def _Style_Grid(self):
        Grid = self._Grid
        if Grid is None:
            return False
        Grid.Enable(not self._Disable)
        Grid.SetDefaultCellBackgroundColour(_Color(self._Cell_Background, '#ffffff'))
        Grid.SetDefaultCellTextColour(_Color(self._Cell_Foreground))
        Grid.SetDefaultCellFont(_Font(self._Cell_Font_Size, self._Cell_Font_Weight, self._Cell_Font_Family))
        Grid.SetGridLineColour(_Color(self._Grid_Color))
        Grid.EnableGridLines(self._Int(self._Grid_Size) > 0)
        Grid.SetCellHighlightPenWidth(max(1, self._Int(self._Grid_Size, 1)))
        Grid.SetCellHighlightROPenWidth(max(1, self._Int(self._Grid_Size, 1)))
        Grid.SetSelectionBackground(_Color(self._Selected_Background))
        Grid.SetSelectionForeground(_Color(self._Selected_Foreground or self._Cell_Foreground))
        Grid.SetColLabelSize(self._Int(self._Heading_Height, 32) if self._Column_Heading and (self._Sticky_Heading or Grid.GetViewStart()[1] == 0) else 0)
        Grid.SetRowLabelSize(self._Int(self._Heading_Width, 120) if self._Row_Heading else 0)
        Grid.EnableDragRowSize(bool(self._Row_Resize and not self._Disable))
        Grid.EnableDragColSize(bool(self._Column_Resize and not self._Disable))
        Sizes = (self._Int(self._Cell_Width, 120), self._Int(self._Cell_Height, 32))
        if Sizes != self._Applied_Default_Sizes:
            Grid.SetDefaultColSize(max(1, Sizes[0]), True)
            Grid.SetDefaultRowSize(max(1, Sizes[1]), True)
            self._Applied_Default_Sizes = Sizes
            self._Applied_Row_Heights = {}
            self._Applied_Column_Widths = {}
            self._Row_Size_Keys, self._Row_Size_Prefix = [], [0]
        for Row in self._Applied_Row_Heights.keys() | self._Row_Heights.keys():
            if Row < self._Rows and self._Applied_Row_Heights.get(Row) != self._Row_Heights.get(Row):
                Grid.SetRowSize(Row, self._Row_Heights.get(Row, Sizes[1]))
        for Column in self._Applied_Column_Widths.keys() | self._Column_Widths.keys():
            if Column < self._Columns and self._Applied_Column_Widths.get(Column) != self._Column_Widths.get(Column):
                Grid.SetColSize(Column, self._Column_Widths.get(Column, Sizes[0]))
        if self._Applied_Row_Heights != self._Row_Heights:
            self._Row_Size_Keys = sorted(self._Row_Heights)
            self._Row_Size_Prefix = [0] + list(accumulate(self._Row_Heights[Row] - Sizes[1] for Row in self._Row_Size_Keys))
        self._Applied_Row_Heights = dict(self._Row_Heights)
        self._Applied_Column_Widths = dict(self._Column_Widths)
        Grid.ShowScrollbars(UI.SHOW_SB_DEFAULT if self._Scrollbar_Active and not self._Custom_Scrollbars else UI.SHOW_SB_NEVER, UI.SHOW_SB_DEFAULT if self._Scrollbar_Active and not self._Custom_Scrollbars else UI.SHOW_SB_NEVER)
        if self._Editing is None:
            Grid.EnableEditing(False)
        return True

    def _Row_Position(self, Row):
        return int(Row) * self._Int(self._Cell_Height, 32) + self._Row_Size_Prefix[bisect_left(self._Row_Size_Keys, Row)]

    def _Queue_Refresh(self):
        if self._Grid is not None and not self._Update_Depth and not self._Refresh_Scheduled:
            self._Refresh_Scheduled = True
            UI.CallAfter(self._Refresh_Grid)

    @_Safe
    def _Refresh_Grid(self):
        self._Refresh_Scheduled = False
        if self._Grid is None:
            return False
        self._Grid.BeginBatch()
        try:
            self._Sync_Grid_Size()
            self._Style_Grid()
            self._Layout_Grid()
            self._Selection_Ranges = [Rect for Rect in self._Selection_Ranges if self._Valid_Cell(Rect[2], Rect[3])]
            if self._Selected and not self._Valid_Cell(*self._Selected):
                self._Selected = None
            self._Refresh_Selection()
        finally:
            self._Grid.EndBatch()
        self._Grid.ForceRefresh()
        self._Grid.GetGridColLabelWindow().Refresh(False)
        self._Grid.GetGridRowLabelWindow().Refresh(False)
        self._Update_Scrollbars()
        return True

    def _Apply_Style(self):
        if self._Widget is not None:
            self._Widget.Enable(not self._Disable)
            self._Widget.Refresh(False)
        if self._Model is not None:
            self._Model._Invalidate()
        self._Refresh_Grid()
        return self

    @_Safe
    def _Layout_Grid(self):
        if self._Widget is None or self._Grid is None:
            return False
        Inset = self._Frame_Inset()
        Size = self._Widget.GetClientSize()
        Width, Height = max(1, Size.width - Inset * 2), max(1, Size.height - Inset * 2)
        Bar = max(4, self._Int(self._Scrollbar_Size, 10)) if self._Custom_Scrollbars and self._Scrollbar_Active else 0
        Content_Width = int(self._Columns) * self._Int(self._Cell_Width, 120) + sum(Value - self._Int(self._Cell_Width, 120) for Value in self._Column_Widths.values()) + self._Grid.GetRowLabelSize()
        Content_Height = int(self._Rows) * self._Int(self._Cell_Height, 32) + sum(Value - self._Int(self._Cell_Height, 32) for Value in self._Row_Heights.values()) + self._Grid.GetColLabelSize()
        self._Content_Size = (Content_Width - self._Grid.GetRowLabelSize(), Content_Height - self._Grid.GetColLabelSize())
        Vertical, Horizontal = Content_Height > Height, Content_Width > Width
        Vertical = Vertical or (Horizontal and Content_Height > Height - Bar)
        Horizontal = Horizontal or (Vertical and Content_Width > Width - Bar)
        Vertical, Horizontal = bool(Vertical and Bar), bool(Horizontal and Bar)
        self._Grid.SetPosition((Inset, Inset))
        self._Grid.SetSize((max(1, Width - (Bar if Vertical else 0)), max(1, Height - (Bar if Horizontal else 0))))
        for Control, Visible, Box in [(self._Bar_Y, Vertical, (Inset + Width - Bar, Inset, Bar, Height - (Bar if Horizontal else 0))), (self._Bar_X, Horizontal, (Inset, Inset + Height - Bar, Width - (Bar if Vertical else 0), Bar))]:
            if Control is not None:
                Control.Show(Visible)
                if Visible:
                    Control.SetSize(*Box)
        self._Update_Scrollbars()
        return True

    def _Update_Scrollbars(self):
        if self._Grid is None:
            return
        Units = self._Grid.GetScrollPixelsPerUnit()
        Visible = self._Grid.ViewportSize()
        Position = self._Grid.GetViewStart()
        for Index, Control in enumerate((self._Bar_X, self._Bar_Y)):
            if Control is not None and Control.IsShown():
                # The custom thumb moves in grid units. Keep the canvas offset
                # in pixels so partially visible merged cells remain addressable.
                Unit = self._Scrollbar_Unit(Index) * max(1, Units[Index])
                Thumb = max(1, Visible[Index] // Unit)
                Total = max(Thumb, (getattr(self, '_Content_Size', Visible)[Index] + Unit - 1) // Unit)
                Control.SetScrollbar(Position[Index] // self._Scrollbar_Unit(Index), Thumb, Total, Thumb)

    @staticmethod
    def _Scrollbar_Unit(Index):
        return (15, 19)[Index] if _Base == 'WB' or UI.Platform == 'win32' else 1

    def _Custom_Scroll(self, Event):
        self._Wheel_Move = [0.0,0.0]
        Position = list(self._Grid.GetViewStart())
        Index = 1 if Event.GetOrientation() == UI.VERTICAL else 0
        Position[Index] = Event.GetPosition() * self._Scrollbar_Unit(Index)
        self._Grid.Scroll(*Position)
        self._After_Scroll()

    def _Grid_Destroyed(self, Event):
        if Event.GetEventObject() is self._Grid:
            self.Cancel_Load()
            if self._Load_Worker is not None:
                self._Load_Worker.shutdown(wait=False, cancel_futures=True)
                self._Load_Worker = None
            if self._Model is not None:
                self._Model._Dispose()
            self._Grid = None
            self._Model = None
        Event.Skip()

    @staticmethod
    def _Font_Families():
        if _Base=='TK':
            from tkinter.font import families
            return families(UI.GetApp().root)
        return ()

    def _Wheel_Scroll(self, Event):
        Grid = self._Grid
        if Grid is None or not Event.GetWheelDelta():
            return
        Horizontal = Event.GetWheelAxis()==UI.MOUSE_WHEEL_HORIZONTAL
        Axis = 0 if Horizontal or Event.ShiftDown() else 1
        Unit = max(1,Grid.GetScrollPixelsPerUnit()[Axis])
        Step = self._Int(self._Cell_Height,32)*max(1,Event.GetLinesPerAction())
        Direction = 1 if Horizontal and not Event.ShiftDown() else -1
        Move = Direction*Event.GetWheelRotation()*Step/(Unit*abs(Event.GetWheelDelta()))
        # Do not spend a reverse gesture draining an earlier burst.
        if Move*self._Wheel_Move[Axis]<0:
            self._Wheel_Move[Axis] = 0.0
        self._Wheel_Move[Axis] += Move
        self._Queue_Scroll()

    def _Scrolled(self, Event):
        Event.Skip()
        self._Queue_Scroll()

    def _Queue_Scroll(self):
        if not self._Scroll_Queued and self._Grid is not None:
            self._Scroll_Queued = True
            UI.CallAfter(self._Flush_Scroll,self._Grid)

    def _Flush_Scroll(self, Grid):
        if Grid is not self._Grid:
            return
        self._Scroll_Queued = False
        Steps = [int(Value) for Value in self._Wheel_Move]
        if any(Steps):
            X,Y = Grid.GetViewStart()
            self._Wheel_Move = [Value-Delta for Value,Delta in zip(self._Wheel_Move,Steps)]
            Grid.Scroll(max(0,X+Steps[0]),max(0,Y+Steps[1]))
        self._After_Scroll()

    def _After_Scroll(self):
        if self._Grid is not None:
            if not self._Sticky_Heading and self._Column_Heading:
                self._Grid.SetColLabelSize(self._Int(self._Heading_Height, 32) if self._Grid.GetViewStart()[1] == 0 else 0)
            self._Update_Scrollbars()

    def _Make_Event(self, Row=None, Column=None, Value=None, Old_Value=None, Name=None, Cells=None, Text=None, List=None, Changes=None):
        Count = self._Selection_Count()
        Cells = self._Selection_List() if Cells is None and Count <= int(self._Event_Cell_Limit) else [] if Cells is None else Cells
        return SimpleNamespace(sender=self, row=Row, column=Column, value=Value, old_value=Old_Value, name=Name, cells=Cells, ranges=self.Selected_Ranges(), cell_count=Count, text=Text, list=List, changes=Changes)

    @_Safe
    def _Fire_Select(self):
        if self._Update_Depth:
            self._Pending_Select = True
            return True
        if self._On_Select:
            self._On_Select(self._Make_Event(Name='select'))
        return True

    @_Safe
    def _Fire_Change(self, Row=None, Column=None, Value=None, Old_Value=None, Name='change', Cells=None, Text=None, List=None):
        if self._Update_Depth and Name != 'copy':
            self._Pending_Events.append(Name)
            return True
        Event = self._Make_Event(Row, Column, Value, Old_Value, Name, Cells, Text, List)
        if self._On_Change and Name != 'copy':
            self._On_Change(Event)
        Callback = getattr(self, '_On_' + Name.title(), False)
        if Callback and Name in ('copy', 'cut', 'paste', 'delete'):
            Callback(Event)
        return True

    @_Safe
    def _Refresh_Selection(self):
        if self._Grid is None or self._Grid_Selecting or self._Update_Depth:
            return False
        self._Sync_Grid_Size()
        self._Grid_Selecting = True
        try:
            # Native off-screen selection blocks scan skipped rows; paint our compact ranges instead.
            self._Grid.ClearSelection()
            if self._Selected is not None and self._Valid_Cell(*self._Selected):
                self._Grid.SetGridCursor(*self._Anchor(*self._Selected))
            self._Grid.GetGridWindow().Refresh(False)
        finally:
            self._Grid_Selecting = False
        return True

    def _Pointer_Rect(self, Row, Column):
        Axis,Start,Before,Remove = self._Pointer
        A,B = Start
        R,C = max(0,min(Row,self._Rows-1)),max(0,min(Column,self._Columns-1))
        if Axis=='Rows':
            B,C = 0,self._Columns-1
        if Axis=='Columns':
            A,R = 0,self._Rows-1
        if Axis=='All':
            A,B,R,C = 0,0,self._Rows-1,self._Columns-1
        Rect = self._Range(A,B,R,C)
        return self._Expand_Range(Rect) if Axis=='Cells' else Rect

    def _Pointer_Begin(self, Row, Column, Control=False, Shift=False):
        Axis = ('All' if Column<0 else 'Columns') if Row<0 else ('Rows' if Column<0 else 'Cells')
        Start = max(0,Row),max(0,Column)
        if Axis=='Cells':
            Start = self._Anchor(*Start)
        if Shift and self._Select_Start is not None:
            Start = self._Select_Start
        self._Select_Start = Start
        Previous = self.Selected_Ranges() if Control else []
        self._Pointer = Axis,Start,Previous,False
        Rect = self._Pointer_Rect(Row,Column)
        self._Pointer = Axis,Start,Previous,any(A<=Rect[0] and B<=Rect[1] and D>=Rect[2] and E>=Rect[3] for A,B,D,E in Previous)
        self._Pointer_Last = None
        self._Pointer_Update(Row,Column)

    def _Pointer_Update(self, Row, Column):
        if not getattr(self,'_Pointer',None):
            return
        Rect = self._Pointer_Rect(Row,Column)
        if Rect==self._Pointer_Last:
            return
        self._Pointer_Last = Rect
        Axis,Start,Before,Remove = self._Pointer
        Ranges = [Part for Old in Before for Part in _Subtract(Old,Rect)]
        if not Remove:
            Ranges.append(Rect)
        # A title spanning several columns must never widen a heading deletion.
        self._Set_Ranges(Ranges,Anchor=None if Remove else Start,Fire=True,Expand=False)

    def _Heading_Context(self, Row, Column):
        if not self._Context_Menu or self._Disable:
            return
        R,C = max(0,Row),max(0,Column)
        if not any(A<=R<=D and B<=C<=E and (D==self._Rows-1 if Row<0 else E==self._Columns-1)
                   for A,B,D,E in self._Selection_Ranges):
            self._Pointer_Begin(Row,Column)
            self._Pointer = None
        self._Context_Click(SimpleNamespace(GetRow=lambda:R,GetCol=lambda:C))

    @_Safe
    def _Cell_Click(self, Event):
        Cell = self._Anchor(int(Event.GetRow()), int(Event.GetCol()))
        if not self._Valid_Cell(*Cell):
            return
        self.Focus()
        self._Pointer_Begin(*Cell,Control=Event.ControlDown(),Shift=Event.ShiftDown())
        self._Pointer = None
        Event.Skip()

    def _Cell_Select(self, Event):
        if not self._Grid_Selecting:
            Event.Skip()

    @_Safe
    def _Range_Select(self, Event):
        if self._Grid_Selecting:
            return
        Rect = self._Range(Event.GetTopRow(), Event.GetLeftCol(), Event.GetBottomRow(), Event.GetRightCol())
        if Event.Selecting():
            self._Set_Ranges((self._Selection_Ranges if Event.ControlDown() else []) + [Rect], Anchor=Rect[:2], Fire=True)
        Event.Veto()

    def _Cell_Double(self, Event):
        self._Begin_Edit(*self._Anchor(int(Event.GetRow()), int(Event.GetCol())))

    @_Safe
    def _Begin_Edit(self, Row, Column):
        Row, Column = self._Anchor(int(Row), int(Column))
        if self._Grid is None or not self._Valid_Cell(Row, Column) or not self._Editable or self._Cell_Is_Disabled(Row, Column):
            return False
        self._Editing = (Row, Column)
        self._Edit_Start_Value = self._Cell_Value(Row, Column)
        self._Grid.RefreshAttr(Row, Column)
        self._Grid.SetGridCursor(Row, Column)
        self._Grid.MakeCellVisible(Row, Column)
        self._Grid.EnableEditing(True)
        self._Grid.EnableCellEditControl()
        UI.CallAfter(self._Adjust_Editor_Control, Row, Column)
        if self._On_Edit_Start:
            self._On_Edit_Start(self._Make_Event(Row, Column, self._Edit_Start_Value, Name='edit_start'))
        return True

    @_Safe
    def _Adjust_Editor_Control(self, Row, Column):
        if self._Grid is None or not self._Grid.IsCellEditControlShown():
            return False
        Control = self._Editor_Control(Row, Column)
        if Control is None:
            return False
        Background, Foreground, Size, Weight, Family = self._Cell_Style(Row, Column)
        Control.SetFont(_Font(Size, Weight, Family))
        Control.SetBackgroundColour(_Color(self._Edit_Background or Background))
        Control.SetForegroundColour(_Color(self._Edit_Foreground or Foreground))
        Rect = self._Grid.CellToRect(Row, Column)
        X, Y = self._Grid.CalcScrolledPosition(Rect.x, Rect.y)
        Control.SetSize(X + 1, Y + 1, max(1, Rect.width - 2), max(1, Rect.height - 2))
        self._GUI.Focus_Set(self, self._Type)
        return True

    @_Safe
    def _Finish_Edit_Value(self, Row, Column, New_Value):
        Cell = self._Anchor(int(Row), int(Column))
        Old = self._Edit_Start_Value if self._Editing == Cell else self._Cell_Value(*Cell)
        self._Native_Edit_Pending.pop(Cell, None)
        self._Editing = None
        self._Edit_Start_Value = ''
        if self._Grid is not None:
            self._Grid.EnableEditing(False)
        Value = '' if New_Value is None else str(New_Value)
        if self._Editable and not self._Cell_Is_Disabled(*Cell):
            Changed = self._Commit({'_Data':{Cell:Value if Value else _Missing}}, Name='edit', Notify=False)
            if Changed:
                self._Fire_Change(*Cell, Value, Old, Name='edit', Cells=[Cell])
        if self._On_Edit_Finish:
            self._On_Edit_Finish(self._Make_Event(*Cell, Value, Old, Name='edit_finish'))
        return True

    def _Focus_In(self, Event):
        self._GUI.Focus_Set(self, self._Type)
        Event.Skip()

    def _Move_Selected(self, Row_Change=0, Column_Change=0, Extend=False):
        Row, Column = self._Selected or (0, 0)
        Merge = self._Merged(Row, Column)
        Row += Merge[2] if Merge and Row_Change > 0 else Row_Change
        Column += Merge[3] if Merge and Column_Change > 0 else Column_Change
        Cell = self._Anchor(max(0, min(self._Rows - 1, Row)), max(0, min(self._Columns - 1, Column)))
        Start = self._Select_Start if Extend and self._Select_Start is not None else Cell
        self._Set_Ranges([self._Range(*Start, *Cell)], Anchor=Cell, Fire=True)
        if not Extend:
            self._Select_Start = Cell
        self._Grid.MakeCellVisible(*Cell)

    @_Safe
    def _Key(self, Event):
        if self._Grid.IsCellEditControlShown():
            Event.Skip()
            return
        Key, Control, Shift = Event.GetKeyCode(), Event.ControlDown(), Event.ShiftDown()
        if Control:
            Actions = {ord('C'):self.Copy_Selected, ord('X'):self.Cut, ord('V'):self.Paste, ord('Z'):self.Redo if Shift else self.Undo, ord('Y'):self.Redo, ord('A'):lambda:self.Select_Range(0, 0, self._Rows - 1, self._Columns - 1)}
            if Key in Actions:
                Actions[Key]()
                return
        if Key in (UI.WXK_DELETE, UI.WXK_BACK):
            self.Delete_Selected()
        elif Key in (UI.WXK_F2, UI.WXK_RETURN, UI.WXK_NUMPAD_ENTER):
            self._Begin_Edit(*(self._Selected or (0, 0)))
        elif Key in (UI.WXK_LEFT, UI.WXK_RIGHT, UI.WXK_UP, UI.WXK_DOWN, UI.WXK_TAB, UI.WXK_PAGEUP, UI.WXK_PAGEDOWN):
            Page = max(1, self._Grid.ViewportSize().height // max(1, self._Int(self._Cell_Height, 32)))
            Offsets = {UI.WXK_LEFT:(0, -1), UI.WXK_RIGHT:(0, 1), UI.WXK_UP:(-1, 0), UI.WXK_DOWN:(1, 0), UI.WXK_TAB:(0, -1 if Shift else 1), UI.WXK_PAGEUP:(-Page, 0), UI.WXK_PAGEDOWN:(Page, 0)}
            self._Move_Selected(*Offsets[Key], Extend=Shift and Key != UI.WXK_TAB)
        elif Key in (UI.WXK_HOME, UI.WXK_END):
            Cell = (0 if Control else (self._Selected or (0, 0))[0], 0) if Key == UI.WXK_HOME else (self._Rows - 1 if Control else (self._Selected or (0, 0))[0], self._Columns - 1)
            self.Select_Range(*Cell)
            self._Grid.MakeCellVisible(*Cell)
        elif not Control and not Event.AltDown() and Event.GetUnicodeKey() >= 32 and Event.GetUnicodeKey() != UI.WXK_NONE:
            if self._Begin_Edit(*(self._Selected or (0, 0))):
                Cell = self._Editing
                UI.CallAfter(self._Type_Character, Cell, chr(Event.GetUnicodeKey()))
        else:
            Event.Skip()

    def _Type_Character(self, Cell, Character):
        if Cell == self._Editing and self._Grid is not None:
            Control = self._Editor_Control(*Cell)
            if Control is not None:
                Control.SetValue(Character)
                Control.SetInsertionPointEnd()

    def _Column_Resized(self, Event):
        Column = Event.GetRowOrCol()
        self.Config_Column(Column, Width=self._Grid.GetColSize(Column))
        Event.Skip()

    def _Row_Resized(self, Event):
        Row = Event.GetRowOrCol()
        self.Config_Row(Row, Height=self._Grid.GetRowSize(Row))
        Event.Skip()

    def _Label_Double(self, Event):
        if Event.GetRow() < 0 and Event.GetCol() >= 0:
            self.Auto_Fit(Column=Event.GetCol())
        elif Event.GetCol() < 0 and Event.GetRow() >= 0:
            self.Auto_Fit(Row=Event.GetRow())

    def _Format_Selected(self, **Appearance):
        self.Begin_Update()
        try:
            for Rect in self._Selection_Ranges:
                self.Config_Range(*Rect, **Appearance)
        finally:
            self.End_Update()

    @_Safe
    def _Context_Click(self, Event):
        if not self._Context_Menu or self._Disable:
            return
        Cell = (Event.GetRow(), Event.GetCol())
        if not self._In_Selection(*Cell):
            self.Select_Range(*Cell)
        from .X_Menu import Menu
        Rect = self._Selection_Bounds()
        Layout = {'Copy':self.Copy_Selected, 'Cut':self.Cut, 'Paste':self.Paste, 'Clear contents':self.Delete_Selected, 'Undo':self.Undo, 'Redo':self.Redo, 'Merge':lambda:self.Merge(*Rect), 'Unmerge':lambda:self.Unmerge(*Rect), 'Alignment':{Name:lambda Value=Name:self._Format_Selected(Align=Value) for Name in ('Left', 'Center', 'Right')}, 'Text':{Name:lambda Value=Name:self._Format_Selected(Text_Mode=Value) for Name in ('Overflow', 'Clip', 'Wrap', 'Indicator', 'Ellipsis')}, 'Font':{'Normal':lambda:self._Format_Selected(Font_Weight='normal'), 'Bold':lambda:self._Format_Selected(Font_Weight='bold')}, 'Borders':{Name:lambda Value=Name:self._Format_Selected(Borders=Value) for Name in ('All', 'Outside', 'Inside', 'None')}, 'Insert row':lambda:self.Insert_Rows(Cell[0]), 'Delete row':lambda:self.Delete_Rows(Cell[0]), 'Insert column':lambda:self.Insert_Columns(Cell[1]), 'Delete column':lambda:self.Delete_Columns(Cell[1])}
        Layout['Font size'] = {str(Size):lambda Value=Size:self._Format_Selected(Font_Size=Value) for Size in (8, 10, 12, 14, 16, 18, 24, 32)}
        Layout['Vertical alignment'] = {Name:lambda Value=Name:self._Format_Selected(Vertical_Align=Value) for Name in ('Top', 'Center', 'Bottom')}
        Colors = {'White':'#ffffff', 'Black':'#000000', 'Gray':'#e5e7eb', 'Blue':'#dceafd', 'Green':'#d7f0df', 'Red':'#fbe1df', 'Yellow':'#fff1b8'}
        Layout['Fill color'] = {Name:lambda Value=Color:self._Format_Selected(Background=Value) for Name, Color in Colors.items()}
        Layout['Text color'] = {Name:lambda Value=Color:self._Format_Selected(Foreground=Value) for Name, Color in Colors.items()}
        Layout['Auto-fit column'] = lambda:self.Auto_Fit(Column=Cell[1])
        Layout['Auto-fit row'] = lambda:self.Auto_Fit(Row=Cell[0])
        if callable(self._Context_Menu):
            Layout = self._Context_Menu(Layout, Rect)
            if not Layout:
                return
        Layout = {self._Menu_Labels.get(Key, Key):Value for Key, Value in Layout.items()}
        if self._Context is not None:
            self._Context.Close()
        self._Context = Menu(self._Main)
        self._Context.Config(Layout=Layout)
        Point = UI.GetMousePosition()
        self._Context.Open(Left=Point.x, Top=Point.y)

    def Bind(self, **Input):
        for Name in ('Show', 'Hide', 'Select', 'Change', 'Copy', 'Cut', 'Paste', 'Delete', 'Edit_Start', 'Edit_Finish', 'Undo', 'Redo', 'Animate'):
            if 'On_' + Name in Input:
                setattr(self, '_On_' + Name, Input.pop('On_' + Name))
        if Input:
            Base_Widget.Bind(self, **Input)

    @_Safe
    def Config(self, **Input):
        for Name, Values in [('Cell_Align', ('Left', 'Center', 'Right')), ('Cell_Vertical_Align', ('Top', 'Center', 'Bottom')), ('Cell_Text_Mode', ('Overflow', 'Clip', 'Wrap', 'Indicator', 'Ellipsis'))]:
            if Name in Input and Input[Name] not in Values:
                raise ValueError('Invalid ' + Name)
        for Name in ('Rows', 'Columns', 'Cell_Width', 'Cell_Height', 'Heading_Width', 'Heading_Height', 'Scrollbar_Size'):
            if Name in Input and int(Input[Name]) < 1:
                raise ValueError(Name + ' must be positive')
        for Name in ('Cell_Font_Size', 'Heading_Font_Size'):
            if Name in Input:
                self._Validate_Style({'Font_Size':Input[Name]})
        if 'Cell_Disable_Opacity' in Input and not 0 <= float(Input['Cell_Disable_Opacity']) <= 1:
            raise ValueError('Cell_Disable_Opacity must be between zero and one')
        for Name in ('History_Limit', 'History_Memory_Limit', 'Event_Cell_Limit', 'Grid_Size'):
            if Name in Input and int(Input[Name]) < 0:
                raise ValueError(Name + ' cannot be negative')
        if 'Clipboard_Cell_Limit' in Input and int(Input['Clipboard_Cell_Limit']) < 1:
            raise ValueError('Clipboard_Cell_Limit must be positive')
        if self._Initialized and ('Rows' in Input or 'Columns' in Input):
            self.Shape(Input.pop('Rows', None), Input.pop('Columns', None))
        for Key, Value in Input.items():
            if Key in self._Config:
                setattr(self, '_' + Key, Value)
        if self._Initialized:
            self._State_Revision += 1
        self._Sync_Name()
        if self._Initialized:
            self._Apply()
        return self

    def Disable(self):
        self.Config(Disable=True)
        return True

    @_Safe
    def Font(self, Size=None, Weight=None, Family=None, Align=None):
        Appearance = {Key:Value for Key, Value in dict(Font_Size=Size, Font_Weight=Weight, Font_Family=Family, Align=str(Align).title() if Align is not None else None).items() if Value is not None}
        self._Validate_Style(Appearance)
        if Appearance:
            Keys = {'Font_Size':'Cell_Font_Size', 'Font_Weight':'Cell_Font_Weight', 'Font_Family':'Cell_Font_Family', 'Align':'Cell_Align'}
            self.Config(**{Keys[Key]:Value for Key, Value in Appearance.items()})
        return [self._Cell_Font_Size, self._Cell_Font_Weight, self._Cell_Font_Family, self._Cell_Align]

    def Enable(self):
        self.Config(Disable=False)
        return True

    def Pack(self, **Input):
        self.Config(Mode='Flow', **Input)
        return self

    def Delete(self):
        if self._Context is not None:
            self._Context.Close()
        Base_Widget.Delete(self)
        self._Grid = None
        self._Model = None
        self._Bar_X = None
        self._Bar_Y = None
        return True

    def _Int(self, Value, Default=0):
        try:
            return int(round(float(self._Number(Value, Default))))
        except Exception:
            return int(Default)

    def _Frame_Inset(self):
        try:
            Border = max(0, int(self._Number(self._Border_Size)))
            Padding = max(0, int(self._Number(self._Padding)))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(__import__('math').ceil(Radius * (1 - __import__('math').sqrt(0.5)))) if Radius > 0 else 0
            return max(0, Border + Padding + Corner)
        except Exception:
            return 0

    def _Frame_Size(self, Event=None):
        try:
            self._Layout_Grid()
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Apply_Geometry(self):
        Base_Widget._Apply_Geometry(self)
        self._Layout_Grid()
        return self

    def _Column_Name(self, Column):
        try:
            Text = ''
            Number = int(Column)
            while True:
                Text = chr(ord('A') + Number % 26) + Text
                Number = Number // 26 - 1
                if Number < 0:
                    break
            return Text
        except Exception:
            return ''

    def _Cell_Value(self, Row, Column):
        try:
            return str(self._Data.get(self._Data_Key(Row, Column), ''))
        except Exception:
            return ''

    def _Editor_Shown(self, Event):
        try:
            Row = int(Event.GetRow())
            Column = int(Event.GetCol())
            if self._Editing != (Row, Column):
                self._Editing = (Row, Column)
                self._Edit_Start_Value = self._Cell_Value(Row, Column)
                if self._On_Edit_Start:
                    self._On_Edit_Start(self._Make_Event(Row=Row, Column=Column, Value=self._Edit_Start_Value, Name='edit_start'))
            UI.CallAfter(self._Adjust_Editor_Control, Row, Column)
            Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Editor_Shown -> {E}')

    def _Editor_Control(self, Row, Column):
        Editor = None
        try:
            if self._Grid is None:
                return None
            Editor = self._Grid.GetCellEditor(int(Row), int(Column))
            if Editor is None:
                return None
            return Editor.GetControl()
        except Exception:
            return None
        finally:
            try:
                if Editor is not None and hasattr(Editor, 'DecRef'):
                    Editor.DecRef()
            except Exception:
                pass

    def _Editor_Hidden(self, Event):
        try:
            Row = int(Event.GetRow())
            Column = int(Event.GetCol())
            UI.CallAfter(self._Editor_Hidden_After, Row, Column)
            Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Editor_Hidden -> {E}')

    def _Editor_Hidden_After(self, Row, Column):
        try:
            if self._Editing == (Row, Column) and self._Grid is not None:
                self._Finish_Edit_Value(Row, Column, self._Grid.GetCellValue(Row, Column))
            elif self._Grid is not None:
                self._Grid.EnableEditing(False)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Editor_Hidden_After -> {E}')

    def _Cell_Changed(self, Event):
        try:
            if self._Input_Block:
                Event.Skip()
                return
            Row = int(Event.GetRow())
            Column = int(Event.GetCol())
            New_Value = self._Grid.GetCellValue(Row, Column)
            self._Finish_Edit_Value(Row, Column, New_Value)
            Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Cell_Changed -> {E}')

    def Create(self):
        return Base_Widget.Create(self)

    def Copy(self):
        try:
            Instance = type(self)(self._Main)
            for Key in self._Config:
                if hasattr(self, '_' + Key):
                    Value = getattr(self, '_' + Key)
                    setattr(Instance, '_' + Key, Value if callable(Value) else deepcopy(Value))
            Instance.Import(self.Export())
            Instance.Create()
            return Instance
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Copy -> {E}')

    def Show(self):
        try:
            Base_Widget.Show(self)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show -> {E}')

    def Hide(self):
        try:
            Base_Widget.Hide(self)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide -> {E}')

    def Animate(self, Widget=None, Hide=False, Thread=True):
        try:
            Base_Widget.Animate(self, Widget, Hide, Thread)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Animate -> {E}')
            self.Animate_Cancel()
            return False

    def Animate_Cancel(self):
        try:
            return Base_Widget.Animate_Cancel(self)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Animate_Cancel -> {E}')
            return False

    def Focus(self):
        try:
            if self._Grid is not None:
                self._Grid.SetFocus()
            self._GUI.Focus_Set(self, self._Type)
            return True
        except Exception:
            return False

    def Widget(self):
        return self._Widget

    def Config_Get(self, *Input):
        try:
            Return = {}
            for Each in self._Config:
                if Each in Input:
                    Return[Each] = getattr(self, '_' + Each)
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Get -> {E}')
            return {}
