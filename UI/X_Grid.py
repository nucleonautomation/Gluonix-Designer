"""Virtual canvas grid. Only visible cells request values and styles."""

from .X_Platform import Toolkit as T, Base as _Base
from types import SimpleNamespace

(
    EVT_GRID_CELL_CHANGED,
    EVT_GRID_CELL_LEFT_CLICK,
    EVT_GRID_CELL_LEFT_DCLICK,
    EVT_GRID_CELL_RIGHT_CLICK,
    EVT_GRID_COL_SIZE,
    EVT_GRID_EDITOR_HIDDEN,
    EVT_GRID_EDITOR_SHOWN,
    EVT_GRID_LABEL_LEFT_DCLICK,
    EVT_GRID_RANGE_SELECT,
    EVT_GRID_ROW_SIZE,
    EVT_GRID_SELECT_CELL,
) = map(T.EventType, range(300, 311))
(
    GRIDTABLE_NOTIFY_COLS_APPENDED,
    GRIDTABLE_NOTIFY_COLS_DELETED,
    GRIDTABLE_NOTIFY_ROWS_APPENDED,
    GRIDTABLE_NOTIFY_ROWS_DELETED,
) = range(4)


class GridTableBase:
    def GetView(self):
        return self.view


class GridTableMessage:
    def __init__(self, model, action, *args):
        self.model, self.action, self.args = model, action, args


class GridWithLabelRenderersMixin:
    def SetDefaultColLabelRenderer(self, r):
        self.chead = r

    def SetDefaultRowLabelRenderer(self, r):
        self.rhead = r

    def SetCornerLabelRenderer(self, r):
        self.corner = r


class GridCellAttr:
    refs = 1

    def IncRef(self):
        self.refs += 1

    def DecRef(self):
        self.refs -= 1

    def SetBackgroundColour(self, c):
        self.bg = c

    def SetTextColour(self, c):
        self.fg = c

    def SetAlignment(self, h, v):
        self.align = (h, v)

    def SetFont(self, f):
        self.font = f

    def SetOverflow(self, b):
        self.overflow = b

    def SetReadOnly(self, b):
        self.readonly = b

    def SetSize(self, r, c):
        self.span = (r, c)

    def SetRenderer(self, r):
        self.renderer = r


class GridCellStringRenderer:
    wrap = False

    def Draw(self, g, a, dc, rect, r, c, selected):
        dc.SetPen(T.TRANSPARENT_PEN)
        # Selection ranges are logical. The default sheet paints the active cell border
        # over the underlying cell styles. Preserve explicit selection colour overrides.
        selected = selected and (g.sbg.Get() != (208, 228, 245) or bool(g._Sheet_Owner._Selected_Foreground) or g._Sheet_Owner._Selection_Count()>1)
        if g._preview is not None:
            first, left, last, right = g._preview
            selected = selected or (first <= r <= last and left <= c <= right)
        dc.SetBrush(T.Brush(g.sbg if selected else a.bg))
        dc.DrawRectangle(rect)
        if g.lines:
            dc.SetPen(T.Pen(g.line))
            dc.DrawLine(rect.Right, rect.y, rect.Right, rect.Bottom + 1)
            dc.DrawLine(rect.x, rect.Bottom, rect.Right + 1, rect.Bottom)
        dc.SetTextForeground(g.sfg if selected else a.fg)
        dc.SetFont(a.font)
        text = str(g.GetCellValue(r, c))
        if not text:
            return
        if self.wrap:
            text = g._wrap(text, rect.width - 4, dc)
        bounds = T.Rect(rect)
        separators = []
        if a.overflow and a.align[0] == T.ALIGN_LEFT:
            # The row is painted right-to-left. Only empty, unmerged neighbors can be covered.
            need = dc.GetMultiLineTextExtent(text)[0] + 4
            col = c + 1
            while bounds.width < need and col < g.model.GetNumberCols() and bounds.Right < g.GetSize().width:
                if g.GetCellValue(r, col) or g._Sheet_Owner._Merged(r, col):
                    break
                separators.append(bounds.Right)
                bounds.width += g.GetColSize(col)
                col += 1
        g.DrawTextRectangle(dc, text, bounds.Deflate(2, 1), *a.align)
        if g.lines and separators:
            dc.SetPen(T.Pen(g.line))
            for x in separators:
                dc.DrawLine(x, rect.y, x, rect.Bottom + 1)

    def GetBestSize(self, g, a, dc, r, c):
        dc.SetFont(a.font)
        return dc.GetMultiLineTextExtent(str(g.GetCellValue(r, c)))


class GridCellAutoWrapStringRenderer(GridCellStringRenderer):
    wrap = True


class Grid(T.Window):
    SelectCells = 0

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.widths, self.heights = {}, {}
        self.rh, self.cw = 32, 120
        self.top = self.left = 0
        self.line = T.Colour("#cccccc")
        self.lines = True
        self.edit = None
        self.cursor = (0, 0)
        self.Bind(T.EVT_PAINT, self._draw)
        self.Bind(T.EVT_LEFT_DOWN, lambda e: self._click(e, EVT_GRID_CELL_LEFT_CLICK))
        self.Bind(T.EVT_LEFT_DCLICK, lambda e: self._click(e, EVT_GRID_CELL_LEFT_DCLICK))
        self.Bind(T.EVT_RIGHT_DOWN, lambda e: self._click(e, EVT_GRID_CELL_RIGHT_CLICK))
        if _Base == 'WB':
            self.extra['precise_wheel'] = True
        self.Bind(T.EVT_MOUSEWHEEL, self._wheel)
        self._gesture = None
        self._preview = None
        self.Bind(T.EVT_MOTION, self._motion)
        self.Bind(T.EVT_LEFT_UP, self._release)
        self.Bind(T.EVT_LEAVE_WINDOW, self._leave)
        self.Bind(T.EVT_SET_FOCUS, self._focus_changed)
        self.Bind(T.EVT_KILL_FOCUS, self._focus_changed)
        self.Bind(T.EVT_MOUSE_CAPTURE_LOST, self._lost)

    def SetTable(self, m, *a):
        self.model = m
        m.view = self

    def ProcessTableMessage(self, m):
        self.Refresh()
        return True

    def GetGridWindow(self):
        return self

    GetGridColLabelWindow = GetGridRowLabelWindow = GetGridWindow

    def SetDefaultCellBackgroundColour(self, c):
        self.SetBackgroundColour(c)

    def SetDefaultCellTextColour(self, c):
        self.SetForegroundColour(c)

    def SetDefaultCellFont(self, f):
        self.SetFont(f)

    def SetGridLineColour(self, c):
        self.line = c

    def EnableGridLines(self, b):
        self.lines = b

    def SetSelectionBackground(self, c):
        self.sbg = c

    def SetSelectionForeground(self, c):
        self.sfg = c

    def SetColLabelSize(self, n):
        self.top = n

    def SetRowLabelSize(self, n):
        self.left = n

    def GetColLabelSize(self):
        return self.top

    def GetRowLabelSize(self):
        return self.left

    def EnableEditing(self, b):
        self.editable = b

    def EnableDragGridSize(self, b):
        self.drag = b

    def EnableDragColSize(self, b):
        self.dragc = b

    def EnableDragRowSize(self, b):
        self.dragr = b

    def SetCellHighlightPenWidth(self, n):
        self.highlight = n

    def SetCellHighlightROPenWidth(self, n):
        self.rohighlight = n

    def SetDefaultColSize(self, n, reset=False):
        self.cw = n
        if reset:
            self.widths.clear()

    def SetDefaultRowSize(self, n, reset=False):
        self.rh = n
        if reset:
            self.heights.clear()

    def SetColSize(self, i, n):
        self.widths[i] = n

    def SetRowSize(self, i, n):
        self.heights[i] = n

    def GetRowSize(self, r):
        return self.heights.get(r, self.rh)

    def GetColSize(self, c):
        return self.widths.get(c, self.cw)

    def GetColLeft(self, c):
        return c * self.cw + sum(w - self.cw for i, w in self.widths.items() if i < c)

    def GetCellValue(self, r, c):
        return self.model.GetValue(r, c)

    def SetGridCursor(self, r, c):
        self.cursor = (r, c)

    def ClearSelection(self):
        self.Refresh()

    def BeginBatch(self):
        self.Freeze()

    def EndBatch(self):
        self.Thaw()

    def RefreshAttr(self, r, c):
        self.Refresh()

    def ForceRefresh(self):
        self.Refresh()

    def ViewportSize(self):
        w, h = self.GetClientSize()
        return T.Size(max(1, w - self.left), max(1, h - self.top))

    @staticmethod
    def _wrap(text, width, dc):
        result = []
        for paragraph in text.split("\n"):
            line = ""
            for word in paragraph.split(" "):
                value = line + " " + word if line else word
                if line and dc.GetTextExtent(value).width > width:
                    result.append(line)
                    line = word
                else:
                    line = value
            result.append(line)
        return "\n".join(result)

    def _row(self, i):
        return self._Sheet_Owner._Row_Position(i)

    def _index(self, x, col):
        f = self.GetColLeft if col else self._row
        a, b = 0, self.model.GetNumberCols() if col else self.model.GetNumberRows()
        while a < b:
            mid = (a + b) // 2
            if f(mid + 1) <= x:
                a = mid + 1
            else:
                b = mid
        return a

    def XToCol(self, x, *a):
        return self._index(x, True)

    def CellToRect(self, r, c):
        return T.Rect(self.GetColLeft(c) + self.left, self._row(r) + self.top, self.GetColSize(c), self.GetRowSize(r))

    def CalcScrolledPosition(self, x, y):
        return x - self._scroll[0], y - self._scroll[1]

    def Scroll(self, x, y):
        w, h = self.GetSize()
        self._scroll = (
            max(0, min(x, self.GetColLeft(self.model.GetNumberCols()) + self.left - w)),
            max(0, min(y, self._row(self.model.GetNumberRows()) + self.top - h)),
        )
        self.Refresh()

    def _wheel(self, e):
        if hasattr(getattr(self,'_Sheet_Owner',None),'_Wheel_Scroll'):
            e.Skip()
            return
        x, y = self._scroll
        delta = round(e.delta / 120 * 3 * self.rh)
        self.Scroll(x - delta, y) if e.ShiftDown() else self.Scroll(x, y - delta)

    def MakeCellVisible(self, r, c):
        x, y, w, h = self.CellToRect(r, c)
        sx, sy = self._scroll
        vw, vh = self.GetSize()
        self.Scroll(min(x - self.left, max(sx, x + w - vw)), min(y - self.top, max(sy, y + h - vh)))

    def _resize_hit(self, e):
        x, y = e.x - self.left, e.y - self.top
        if x >= 0 and y < 0 and self.dragc:
            pos = x + self._scroll[0]
            col = self.XToCol(pos)
            if abs(pos - self.GetColLeft(col)) <= 4:
                col -= 1
            if 0 <= col < self.model.GetNumberCols() and abs(pos - self.GetColLeft(col + 1)) <= 4:
                return ("column", col, self.left + self.GetColLeft(col + 1) - self._scroll[0], self.GetColSize(col))
        if y >= 0 and x < 0 and self.dragr:
            pos = y + self._scroll[1]
            row = self._index(pos, False)
            if abs(pos - self._row(row)) <= 4:
                row -= 1
            if 0 <= row < self.model.GetNumberRows() and abs(pos - self._row(row + 1)) <= 4:
                return ("row", row, self.top + self._row(row + 1) - self._scroll[1], self.GetRowSize(row))

    def _hover(self, e=None):
        hit = self._gesture or (self._resize_hit(e) if e is not None else None)
        cursor = T.CURSOR_ARROW
        if hit and hit[0] in ("column", "row"):
            cursor = T.CURSOR_SIZEWE if hit[0] == "column" else T.CURSOR_SIZENS
        cursor = T.Cursor(cursor)
        if (self.GetCursor().name if _Base == 'WB' else self.native.cget('cursor')) != cursor.name:
            self.SetCursor(cursor)

    def SetFocus(self):
        # A UI grid takes keyboard focus when it is clicked or explicitly
        # focused. Tk focus_set alone defers this in an inactive window.
        if _Base == "TK" and T.Platform == "win32" and self.native.winfo_viewable():
            self.native.focus_force()
        else:
            super().SetFocus()

    def _focus_changed(self, e):
        self.Refresh()
        e.Skip()

    def _leave(self, e):
        self._hover()
        e.Skip()

    def _lost(self, e):
        if self._gesture and self._gesture[0] == "select":
            self._Sheet_Owner._Pointer = None
        self._gesture = self._preview = None
        self._hover()
        self.Refresh()
        e.Skip()

    def _click(self, e, k):
        self.SetFocus()
        x, y = e.x - self.left, e.y - self.top
        r = self._index(y + self._scroll[1], False) if y >= 0 else -1
        c = self.XToCol(x + self._scroll[0]) if x >= 0 else -1
        if k == EVT_GRID_CELL_LEFT_CLICK:
            self._gesture = self._resize_hit(e)
            self._dragged = False
            self._preview = None
            if not self._gesture and r < self.model.GetNumberRows() and c < self.model.GetNumberCols():
                self._gesture = ("select", r, c, e.state)
                self._Sheet_Owner._Pointer_Begin(r,c,bool(e.state & 4),bool(e.state & 1))
            if self._gesture and not self.HasCapture():
                self.CaptureMouse()
            self._hover(e)
            return
        if r >= self.model.GetNumberRows() or c >= self.model.GetNumberCols():
            return
        if r < 0 or c < 0:
            if k == EVT_GRID_CELL_RIGHT_CLICK:
                self._Sheet_Owner._Heading_Context(r,c)
            if k != EVT_GRID_CELL_LEFT_DCLICK:
                return
            k = EVT_GRID_LABEL_LEFT_DCLICK
        self._emit(k, row=r, col=c, x=e.x, y=e.y, state=e.state)

    def _motion(self, e):
        if not self._gesture or not e.LeftIsDown():
            if self._gesture and not self.HasCapture():
                self._lost(e)
            self._hover(e)
            return
        self._dragged = True
        action, i, j, value = self._gesture
        if action == "column":
            self.SetColSize(i, max(8, value + e.x - j))
        elif action == "row":
            self.SetRowSize(i, max(8, value + e.y - j))
        else:
            r = min(self.model.GetNumberRows() - 1, self._index(e.y - self.top + self._scroll[1], False))
            c = min(self.model.GetNumberCols() - 1, self.XToCol(e.x - self.left + self._scroll[0]))
            self._Sheet_Owner._Pointer_Update(r,c)
        self.Refresh()

    def _release(self, e):
        if not self._gesture:
            return
        action, i, j, state = self._gesture
        self._gesture = self._preview = None
        if self.HasCapture():
            self.ReleaseMouse()
        self._hover(e)
        if action == "column":
            self._emit(EVT_GRID_COL_SIZE, col=i)
        if action == "row":
            self._emit(EVT_GRID_ROW_SIZE, row=i)
        if action == "select":
            r = min(self.model.GetNumberRows() - 1, self._index(e.y - self.top + self._scroll[1], False))
            c = min(self.model.GetNumberCols() - 1, self.XToCol(e.x - self.left + self._scroll[0]))
            self._Sheet_Owner._Pointer_Update(r,c)
            self._Sheet_Owner._Pointer = None
            self.Refresh()

    def DrawTextRectangle(self, dc, text, r, h, v):
        dc.SetClippingRegion(r)
        lines = text.split("\n")
        lineheight = dc.GetTextExtent("Mg").height
        height = len(lines) * lineheight
        y = r.y + (
            (r.height - height) // 2 if v == T.ALIGN_CENTER else r.height - height if v == T.ALIGN_BOTTOM else 0
        )
        for line in lines:
            if y >= r.y and y + lineheight <= r.y + r.height:
                w = dc.GetTextExtent(line).width
                x = r.x + ((r.width - w) // 2 if h == T.ALIGN_CENTER else r.width - w if h == T.ALIGN_RIGHT else 0)
                dc.DrawText(line, max(r.x, x), y)
            y += lineheight
        dc.DestroyClippingRegion()

    def _draw(self, e):
        if not hasattr(self, "model"):
            return
        dc = T.PaintDC(self)
        focused = self.HasFocus()
        w, h = self.GetSize()
        sx, sy = self._scroll
        cols = []
        first = self.XToCol(sx)
        for c in range(first, self.model.GetNumberCols()):
            x = self.left + self.GetColLeft(c) - sx
            if x >= w:
                break
            cols.append((c, x, self.GetColSize(c)))
        painted = set()
        rows = []
        for r in range(self._index(sy, False), self.model.GetNumberRows()):
            y = self.top + self._row(r) - sy
            if y >= h:
                break
            rows.append((r, y, self.GetRowSize(r)))
            visible = [c for c, x, width in reversed(cols)]
            if first > 0 and self.model.IsEmptyCell(r, first):
                keys = self._Sheet_Owner._Data_Rows.get(r, ())
                source = max((c for c in keys if c < first), default=None)
                if source is not None and (source == first - 1 or self.model.IsEmptyCell(r, first - 1)):
                    visible.append(source)
            for c in visible:
                # A merged cell's origin can lie outside the scrolled viewport.
                row, col = self._Sheet_Owner._Anchor(r, c)
                if (row, col) in painted:
                    continue
                painted.add((row, col))
                attr = self.model.GetAttr(row, col, 0)
                try:
                    dr, dcnt = attr.span
                    box = T.Rect(
                        self.left + self.GetColLeft(col) - sx,
                        self.top + self._row(row) - sy,
                        self.GetColLeft(col + dcnt) - self.GetColLeft(col),
                        self._row(row + dr) - self._row(row),
                    )
                    attr.renderer.Draw(self, attr, dc, box, row, col, self._Sheet_Owner._In_Selection(row, col))
                    if focused and not self.edit and self.cursor == (row, col):
                        dc.SetBrush(T.TRANSPARENT_BRUSH)
                        dc.SetPen(
                            T.Pen(
                                self.GetForegroundColour(),
                                self.rohighlight if attr.readonly else self.highlight,
                            )
                        )
                        dc.DrawRectangle(box.x, box.y, max(1, box.width - 1), max(1, box.height - 1))
                finally:
                    attr.DecRef()
        if self.left:
            for row, y, height in rows:
                self.rhead.Draw(self, dc, T.Rect(0, y - 1, self.left, height + 1), row)
        if self.top:
            for c, x, width in cols:
                self.chead.Draw(self, dc, T.Rect(x - 1, 0, width + 1, self.top), c)
            if self.left:
                self.corner.Draw(self, dc, T.Rect(0, 0, self.left, self.top), -1)

    def GetCellEditor(self, r, c):
        return SimpleNamespace(GetControl=lambda: self.edit)

    def IsCellEditControlShown(self):
        return bool(self.edit)

    def EnableCellEditControl(self):
        if self.edit or not self.editable:
            return
        r, c = self.cursor
        edit = self.edit = T.TextCtrl(self, value=str(self.GetCellValue(r, c)), style=T.TE_PROCESS_ENTER)
        edit.SelectAll()
        edit.SetFocus()

        def finish(e, save=True):
            if self.edit is not edit:
                return
            self.edit = None
            if save:
                self.model.SetValue(r, c, edit.GetValue())
                self._emit(EVT_GRID_CELL_CHANGED, row=r, col=c)
            edit.Destroy()
            if _Base == 'WB' and e.kind != T.EVT_KILL_FOCUS and self:
                self.SetFocus()
            self._emit(EVT_GRID_EDITOR_HIDDEN, row=r, col=c)
            self.Refresh()

        edit.Bind(T.EVT_TEXT_ENTER, finish)
        edit.Bind(T.EVT_KILL_FOCUS, finish)
        edit.Bind(T.EVT_KEY_DOWN, lambda e: finish(e, False) if e.key == T.WXK_ESCAPE else e.Skip())
        self._emit(EVT_GRID_EDITOR_SHOWN, row=r, col=c)
