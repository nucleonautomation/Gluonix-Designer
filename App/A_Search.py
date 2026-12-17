"""Literal search, replacement and line navigation in the active Python file."""

import re

from App.A_Code_Picker import Focus_Code
from App.A_Panel import Create_Entry, Ink, Muted, Pale, Panel, Stroke, Tint, Violet, White
from UI.X_Platform import Toolkit

def Find_Ranges(Text, Query, Case=False, Whole=False):
    if not Query:
        return []
    Pattern = re.escape(Query)
    if Whole:
        Pattern = r"(?<!\w)" + Pattern + r"(?!\w)"
    return [Match.span() for Match in re.finditer(Pattern, Text, 0 if Case else re.I)]

class Search_Popup:
    def __init__(self, Workspace, Mode):
        self._Workspace = Workspace
        self._Mode = Mode
        self._Cache = None
        self._Message = ""
        self._Ranges = []
        self._Current = None
        self._Replace = None
        self._Width = 360
        self._Height = {"Find": 116, "Replace": 154, "Line": 87}[Mode]
        self._Deleted = False
        Position = Workspace._Search_Position or (Workspace._Width - self._Width - 14, 182)
        self._Left, self._Top = self._Constrain(*Position)
        self._Panel = Panel(Workspace._Host, self._Left, self._Top, self._Width, self._Height, self._Draw)
        Line = Mode == "Line"
        self._Find = Create_Entry(self._Panel, 12, 43, 162 if Line else 254, 30,
                                  "" if Line else Workspace._Query, "Line number" if Line else "Find text")
        if Mode == "Replace":
            self._Replace = Create_Entry(self._Panel, 12, 81, 336, 30, Workspace._Replacement, "Replace with")
        for Field in (self._Find, self._Replace):
            if Field:
                Field.Bind(On_Change=self.Refresh)
                Field._Input.Bind(Toolkit.EVT_KEY_DOWN, lambda Event, Entry=Field: self._Key(Event, Entry))
                if Workspace._Backend == "WB":
                    Field._Input.extra["designer_keys"] = True
        self.Refresh()
        self._Find._Input.SetFocus()
        self._Find._Input.SetSelection(0, -1)

    def _Constrain(self, X, Y):
        Workspace = self._Workspace
        Bottom = Workspace._Height - Workspace._Output_Height - 26
        return max(4, min(X, Workspace._Width - self._Width - 4)), max(94, min(Y, Bottom - self._Height - 15))

    def _Drag(self, Mode, Event):
        if Mode == "start":
            self._Offset = Event.x_root - self._Left, Event.y_root - self._Top
            return
        X, Y = self._Offset
        self._Left, self._Top = self._Constrain(Event.x_root - X, Event.y_root - Y)
        self._Workspace._Search_Position = self._Left, self._Top
        self._Panel.Config(Left=self._Left, Top=self._Top)

    def Delete(self):
        self._Deleted = True
        self._Panel.Delete()

    def _Key(self, Event, Field):
        if self._Deleted:
            return
        Key = Event.GetKeyCode()
        if Event.AltDown() and Key in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            self._All()
        elif Key == Toolkit.WXK_ESCAPE:
            self._Workspace._Close_Search()
        elif Key in (Toolkit.WXK_RETURN, Toolkit.WXK_NUMPAD_ENTER) and self._Mode == "Line":
            self._Go()
        elif Key in (Toolkit.WXK_RETURN, Toolkit.WXK_NUMPAD_ENTER, Toolkit.WXK_F3):
            if Field is self._Replace and Key != Toolkit.WXK_F3:
                self._Replace_One()
            else:
                self.Next(Event.ShiftDown())
            Field._Input.SetFocus()
        elif Key == Toolkit.WXK_TAB and self._Replace:
            Target = self._Find if Field is self._Replace else self._Replace
            Target._Input.SetFocus()
            Target._Input.SetSelection(0, -1)
        elif Event.ControlDown() and Key in (ord("H"), ord("G"), ord("F"), ord("S")):
            self._Workspace._Code_Key(Event)
        else:
            Event.Skip()

    def Refresh(self, Event=None):
        if self._Deleted:
            return
        Workspace = self._Workspace
        Text = Workspace._Code.Get()
        self._Current = None
        if self._Mode == "Line":
            self._Message = "1 – " + str(Text.count("\n") + 1)
        else:
            Workspace._Query = self._Find.Get()
            if self._Replace:
                Workspace._Replacement = self._Replace.Get()
            Key = (Text,Workspace._Query,Workspace._Case,Workspace._Whole)
            if self._Cache!=Key:
                self._Cache = Key
                self._Ranges = Find_Ranges(*Key)
                self._Range_Index = {Pair:Index for Index,Pair in enumerate(self._Ranges)}
            Workspace._Code.Mark_Search(self._Ranges)
            self._Message = (f"{len(self._Ranges)} found" if self._Ranges else "No matches") if Workspace._Query else ""
            Selection = Workspace._Code._Editor.GetSelection()
            if Selection in self._Range_Index:
                self._Current = self._Range_Index[Selection]
                self._Message = f"{self._Current + 1} / {len(self._Ranges)}"
        self._Panel.Redraw()

    def _All(self):
        from App.A_Matches import Options
        Workspace = self._Workspace
        Settings = Options(Workspace._Query,Workspace._Replacement,Workspace._Case,Workspace._Whole,Replace=bool(self._Replace))
        Workspace._Close_Search()
        Workspace._Results_Panel().Open(Workspace._Query,Scope="File",Settings=Settings)

    def _Toggle(self, Case):
        Workspace = self._Workspace
        if Case:
            Workspace._Case = not Workspace._Case
        else:
            Workspace._Whole = not Workspace._Whole
        self.Refresh()

    def _Go(self):
        Text = self._Workspace._Code.Get()
        try:
            Number = int(self._Find.Get())
            if not 1 <= Number <= Text.count("\n") + 1:
                raise ValueError()
        except ValueError:
            self._Message = "Invalid line"
            self._Panel.Redraw()
            return
        Position = 0
        for Index in range(Number - 1):
            Position = Text.index("\n", Position) + 1
        self._Workspace._Close_Search()
        Focus_Code(self._Workspace._Code._Editor, Position, Position)

    def Next(self, Backward=False):
        self.Refresh()
        if not self._Ranges:
            return
        Editor = self._Workspace._Code._Editor
        Start, End = Editor.GetSelection()
        if Backward:
            Index = next((Index for Index in reversed(range(len(self._Ranges))) if self._Ranges[Index][1] <= Start),
                         len(self._Ranges) - 1)
        else:
            Index = next((Index for Index, Pair in enumerate(self._Ranges) if Pair[0] >= End), 0)
        Focus_Code(Editor, *self._Ranges[Index])
        self._Workspace._Code.Mark_Search(self._Ranges)
        self._Message = f"{Index + 1} / {len(self._Ranges)}"
        self._Panel.Redraw()

    def _Replace_One(self):
        self.Refresh()
        if self._Current is None:
            self.Next()
            return
        Start, End = self._Ranges[self._Current]
        self._Edit(Start, End, self._Workspace._Replacement)
        self.Next()

    def _Replace_All(self):
        self.Refresh()
        if not self._Ranges:
            return
        Workspace = self._Workspace
        Text = Workspace._Code.Get()
        Count = len(self._Ranges)
        Parts = []
        Position = 0
        for Start, End in self._Ranges:
            Parts.extend((Text[Position:Start], Workspace._Replacement))
            Position = End
        Parts.append(Text[Position:])
        self._Edit(0, len(Text), "".join(Parts), self._Ranges[0][0])
        self._Message = f"{Count} replaced"
        Workspace._Log(f"Replaced {Count} matches in {Workspace._Active_File}. Use Undo to restore them.")
        self._Panel.Redraw()

    def _Edit(self, Start, End, Value, Cursor=None):
        Workspace = self._Workspace
        Workspace._Sync_Code()
        Editor = Workspace._Code._Editor
        Editor.BeginUndoAction()
        try:
            Editor.Replace(Start, End, Value)
        finally:
            Editor.EndUndoAction()
        Position = Start + len(Value) if Cursor is None else Cursor
        Focus_Code(Editor, Position, Position)
        Workspace._Sync_Code()
        self.Refresh()

    def _Draw(self, View):
        Workspace = self._Workspace
        View.Draw_Box(0, 0, self._Width, self._Height, White, 7, "#AEBBD5")
        View.Action(3, 2, 319, 35, None, self._Drag)
        for X in (13, 18):
            for Y in (14, 19, 24):
                View.Draw_Box(X, Y, 2, 2, "#8F9BB6")
        for Mode, Title, X, Width in (("Find", "Find", 29, 55), ("Replace", "Replace", 86, 73), ("Line", "Go to line", 161, 80)):
            Active = Mode == self._Mode
            View.Button(X, 6, Width, 26, Title, lambda Key=Mode: Workspace._Search_Code(Key, False),
                        Tint if Active else None, Violet if Active else Muted, Active, Size=12)
        if self._Mode!="Line":
            View.Button(245,6,73,26,"Find all",self._All,Pale,Violet,Size=12)
        View.Button(322, 5, 29, 27, "×", Workspace._Close_Search, Foreground=Muted, Size=17)
        View.Line(1, 37, 358, 37, Stroke)
        if self._Mode == "Line":
            View.Button(278, 43, 70, 30, "Go", self._Go, Violet, White, True)
            View.Text(186, 58, self._Message, Muted, 12, Limit=87)
            return
        View.Button(273, 43, 35, 30, "↑", lambda: self.Next(True), Pale, Ink, Size=16)
        View.Button(313, 43, 35, 30, "↓", self.Next, Violet, White, Size=16)
        Y = self._Height - 36
        View.Button(12, Y, 33, 26, "Aa", lambda: self._Toggle(True), Tint if Workspace._Case else Pale,
                    Violet if Workspace._Case else Ink, True, Size=12)
        View.Button(49, Y, 47, 26, "Word", lambda: self._Toggle(False), Tint if Workspace._Whole else Pale,
                    Violet if Workspace._Whole else Ink, True, Size=12)
        View.Text(104, Y + 13, self._Message, Muted if self._Ranges else "#AD394B", 11, Limit=76 if self._Replace else 225)
        if self._Replace:
            View.Button(183, Y, 70, 26, "Replace", self._Replace_One, Pale, Ink, True, Stroke, 12)
            View.Button(258, Y, 90, 26, "Replace all", self._Replace_All, Tint, Violet, True, Size=12)
