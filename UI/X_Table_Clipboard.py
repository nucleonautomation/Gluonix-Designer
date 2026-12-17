import csv
import io
import json
import time
from copy import deepcopy
from .X_Platform import Toolkit as UI
from .X_Table_Edit import _Safe
from .X_Table_State import _Missing, _Contains, _Range_Index

class _Table_Clipboard_Mixin:
    def _Selection_Bounds(self):
        if not self._Selection_Ranges:
            return (0, 0, 0, 0)
        return (min(Rect[0] for Rect in self._Selection_Ranges), min(Rect[1] for Rect in self._Selection_Ranges), max(Rect[2] for Rect in self._Selection_Ranges), max(Rect[3] for Rect in self._Selection_Ranges))

    def _Clipboard_Format(self):
        return UI.DataFormat('Native.Table.Cells.v1')

    def _Selection_Text(self):
        if not self._Selection_Ranges:
            return ''
        Top, Left, Bottom, Right = self._Selection_Bounds()
        if (Bottom - Top + 1) * (Right - Left + 1) > int(self._Clipboard_Cell_Limit):
            raise ValueError('Selection exceeds Clipboard_Cell_Limit; use Export for large sheets')
        Stream = io.StringIO(newline='')
        Writer = csv.writer(Stream, delimiter='\t', lineterminator='\n')
        for Row in range(Top, Bottom + 1):
            Writer.writerow([self._Cell_Value(Row, Column) if self._In_Selection(Row, Column) else '' for Column in range(Left, Right + 1)])
        return Stream.getvalue()[:-1]

    def _Write_Clipboard(self, Text, Payload=None):
        if not UI.TheClipboard.Open():
            return False
        try:
            Data = UI.DataObjectComposite()
            Data.Add(UI.TextDataObject(Text), True)
            if Payload is not None:
                Rich = UI.CustomDataObject(self._Clipboard_Format())
                Rich.SetData(json.dumps(Payload, ensure_ascii=False).encode('utf-8'))
                Data.Add(Rich)
            if not UI.TheClipboard.SetData(Data):
                return False
            self._Clipboard_Text = Text
            self._Clipboard_Payload = Payload
        finally:
            UI.TheClipboard.Close()
        return True

    def _Read_Clipboard(self):
        self._Clipboard_Payload = None
        for Attempt in range(4):
            try:
                return self._Clipboard_Contents()
            except OSError:
                if Attempt == 3:
                    raise ValueError('The clipboard is temporarily unavailable; retry Paste')
                time.sleep(0.005)

    def _Clipboard_Contents(self):
        # Retry complete transfers after releasing the clipboard, without re-entering UI events.
        if not UI.TheClipboard.Open():
            raise OSError('The clipboard is currently unavailable')
        try:
            Text = UI.TextDataObject()
            if not UI.TheClipboard.GetData(Text):
                raise OSError('The clipboard text is currently unavailable')
            Value = Text.GetText()
            if UI.TheClipboard.IsSupported(self._Clipboard_Format()):
                Rich = UI.CustomDataObject(self._Clipboard_Format())
                if not UI.TheClipboard.GetData(Rich):
                    raise OSError('Sheet clipboard appearance is currently unavailable')
                Payload = json.loads(bytes(Rich.GetData()).decode('utf-8'))
                if Payload.get('Text') == Value:
                    self._Clipboard_Payload = Payload
                else:
                    raise ValueError('Sheet clipboard values and appearance do not match')
            return Value
        finally:
            UI.TheClipboard.Close()

    def _Text_List(self, Text):
        return list(csv.reader(io.StringIO(str(Text), newline=''), delimiter='\t')) or [['']]

    @_Safe
    def Copy_Selected(self):
        Text = self._Selection_Text()
        if not self._Selection_Ranges:
            return ''
        Top, Left, Bottom, Right = self._Selection_Bounds()
        Styles = []
        for Row in range(Top, Bottom + 1):
            for Column in range(Left, Right + 1):
                if self._In_Selection(Row, Column):
                    Style = {Key:Value for Key, Value in self._Resolve_Style(Row, Column).items() if not Key.startswith('_')}
                    if Style:
                        Styles.append([Row - Top, Column - Left, Style])
        Merges = [[Row - Top, Column - Left, Rows, Columns] for Row, Column, Rows, Columns in self._Merge_Index._Find((Top, Left, Bottom, Right)) if self._In_Selection(Row, Column)]
        Payload = {'Text':Text, 'Styles':Styles, 'Merges':Merges}
        if not self._Write_Clipboard(Text, Payload):
            raise ValueError('Could not copy to the clipboard')
        self._Fire_Change(Name='copy', Text=Text)
        return Text

    @_Safe
    def Delete_Selected(self):
        if not self._Editable or self._Disable or not self._Selection_Ranges:
            return False
        Changes = {Cell:_Missing for Rect in self._Selection_Ranges for Cell in self._Range_Data(Rect) if not self._Cell_Is_Disabled(*Cell)}
        return self._Commit({'_Data':Changes}, Name='delete')

    @_Safe
    def Cut(self):
        if not self._Editable or self._Disable:
            return False
        if any(self._Cell_Is_Disabled(*Cell) for Rect in self._Selection_Ranges for Cell in self._Range_Data(Rect)) or any(self._In_Selection(*Cell) for Cell in self._Disabled_Cells):
            raise ValueError('Cut contains disabled cells')
        Text = self.Copy_Selected()
        if Text is False:
            return False
        Maps = {'_Data':{Cell:_Missing for Rect in self._Selection_Ranges for Cell in self._Range_Data(Rect)}, '_Merges':{(Row, Column):_Missing for Rect in self._Selection_Ranges for Row, Column, Rows, Columns in self._Merge_Index._Find(Rect)}, '_Range_Styles':{}}
        Defaults = {'Background':self._Cell_Background, 'Foreground':self._Cell_Foreground, 'Font_Size':self._Cell_Font_Size, 'Font_Weight':self._Cell_Font_Weight, 'Font_Family':self._Cell_Font_Family, 'Align':self._Cell_Align, 'Vertical_Align':self._Cell_Vertical_Align, 'Text_Mode':self._Cell_Text_Mode, 'Borders':{}}
        for Rect in self._Selection_Ranges:
            if self._Style_Index._Find(Rect) or any(_Contains(Rect, *Cell) for Cell in self._Cell_Styles) or self._Row_Styles or self._Column_Styles:
                Style = self._Next_Style(Defaults)
                Maps['_Range_Styles'][self._Style_Serial] = (Rect, Style)
        if self._Commit(Maps, Name='cut', Notify=False):
            self._Fire_Change(Name='cut', Text=Text)
        return Text

    @_Safe
    def Paste(self, Text=None):
        if not self._Editable or self._Disable:
            return False
        Payload = None
        if Text is None or Text is False:
            Text = self._Read_Clipboard()
            Payload = self._Clipboard_Payload
        Data = self._Text_List('' if Text is None else Text)
        Height, Width = len(Data), max(map(len, Data), default=0)
        if Height * Width > int(self._Clipboard_Cell_Limit):
            raise ValueError('Clipboard exceeds Clipboard_Cell_Limit')
        Start = self._Selected or (0, 0)
        if not self._Valid_Cell(*Start):
            Start = (0, 0)
        Rect = self._Range(Start[0], Start[1], Start[0] + Height - 1, Start[1] + Width - 1)
        Existing = self._Merge_Index._Find(Rect)
        if any(not (Rect[0] <= Row and Rect[1] <= Column and Row + Rows - 1 <= Rect[2] and Column + Columns - 1 <= Rect[3]) for Row, Column, Rows, Columns in Existing):
            if Height == Width == 1:
                return self.Set(Data[0][0], *self._Anchor(*Start))
            raise ValueError('Paste must contain complete merged cells')
        Maps = {'_Data':{}, '_Cell_Styles':{}, '_Merges':{(Row, Column):_Missing for Row, Column, Rows, Columns in Existing}}
        for Offset, Values in enumerate(Data):
            for Index, Value in enumerate(Values):
                Cell = (Start[0] + Offset, Start[1] + Index)
                if self._Cell_Is_Disabled(*Cell):
                    raise ValueError('Paste destination contains disabled cells')
                Maps['_Data'][Cell] = Value if Value else _Missing
        if Payload:
            Rectangles = []
            for Row, Column, Style in Payload.get('Styles', []):
                Cell = (Start[0] + int(Row), Start[1] + int(Column))
                if not _Contains(Rect, *Cell):
                    raise ValueError('Invalid clipboard appearance address')
                Maps['_Cell_Styles'][Cell] = self._Next_Style(self._Validate_Style(Style))
            for Row, Column, Rows, Columns in Payload.get('Merges', []):
                Cell = (Start[0] + int(Row), Start[1] + int(Column))
                if Rows < 1 or Columns < 1 or not _Contains(Rect, *Cell) or not _Contains(Rect, Cell[0] + Rows - 1, Cell[1] + Columns - 1):
                    raise ValueError('Invalid clipboard merged region')
                Maps['_Merges'][Cell] = (Rows, Columns)
                Rectangles.append((Cell[0], Cell[1], Cell[0] + Rows - 1, Cell[1] + Columns - 1))
            Index = _Range_Index([(Box, Box) for Box in Rectangles])
            if any(len(Index._Find(Box)) > 1 for Box in Rectangles):
                raise ValueError('Clipboard contains overlapping merged regions')
            for Cell, Value in Maps['_Data'].items():
                Matches = Index._Find((*Cell, *Cell))
                if Value != _Missing and Matches and Cell != Matches[0][:2]:
                    raise ValueError('Clipboard contains hidden values inside a merged region')
        Changed = self._Commit(Maps, Name='paste', Notify=False)
        self._Set_Ranges([Rect], Anchor=Start)
        if Changed:
            self._Fire_Change(Name='paste', Text=str(Text), List=Data)
        return True

    def _Copy_Selected(self):
        return self.Copy_Selected()

    def _Delete_Selected(self):
        return self.Delete_Selected()

    def _Cut_Selected(self):
        return self.Cut()

    def _Paste_Text(self, Text=None):
        return self.Paste(Text)
