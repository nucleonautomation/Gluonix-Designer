from .X_Code_Syntax import Python_Ranges, Python_Styles, Other_Ranges

from . import X_Surface as T

EVT_STC_CHANGE = T.EVT_TEXT
EVT_STC_UPDATEUI = T.EventType(201)
EVT_STC_MODIFIED = T.EventType(202)
STC_MOD_INSERTCHECK, STC_MOD_INSERTTEXT, STC_MOD_DELETETEXT = 4, 1, 2
STC_STYLE_DEFAULT, STC_STYLE_LINENUMBER = 32, 33
STC_LEX_NULL, STC_LEX_PYTHON, STC_LEX_HTML, STC_LEX_CPP, STC_LEX_JSON, STC_LEX_CSS = range(6)
STC_WRAP_NONE, STC_WRAP_WORD, STC_MARGIN_NUMBER = 0, 1, 1

# Compatibility constants are local to each lexer.
STC_P_COMMENTLINE, STC_P_COMMENTBLOCK = 1, 12
STC_P_STRING, STC_P_CHARACTER, STC_P_TRIPLE, STC_P_TRIPLEDOUBLE = 3, 4, 6, 7
STC_P_NUMBER, STC_P_WORD, STC_P_WORD2 = 2, 5, 14
STC_C_COMMENT, STC_C_COMMENTLINE, STC_C_COMMENTDOC = 1, 2, 3
STC_C_STRING, STC_C_CHARACTER, STC_C_WORD, STC_C_WORD2 = 6, 7, 5, 16
STC_C_NUMBER, STC_C_PREPROCESSOR = 4, 9
STC_H_COMMENT, STC_H_DOUBLESTRING, STC_H_SINGLESTRING = 9, 6, 7
STC_H_TAG, STC_H_ATTRIBUTE, STC_H_NUMBER = 1, 3, 5
STC_HJ_COMMENT, STC_HJ_DOUBLESTRING, STC_HJ_SINGLESTRING, STC_HJ_KEYWORD, STC_HJ_NUMBER = 42, 48, 49, 47, 45
STC_HJA_COMMENT, STC_HJA_DOUBLESTRING, STC_HJA_SINGLESTRING, STC_HJA_KEYWORD, STC_HJA_NUMBER = 57, 63, 64, 62, 60
STC_CSS_COMMENT, STC_CSS_DOUBLESTRING, STC_CSS_SINGLESTRING = 9, 13, 14
STC_CSS_TAG, STC_CSS_CLASS, STC_CSS_PSEUDOCLASS, STC_CSS_IDENTIFIER = 1, 2, 3, 6
STC_JSON_LINECOMMENT, STC_JSON_BLOCKCOMMENT = 6, 7
STC_JSON_STRING, STC_JSON_PROPERTYNAME, STC_JSON_KEYWORD, STC_JSON_NUMBER = 2, 4, 11, 1

# Text spans represent token roles. Each lexer maps these to its
# comment, number, string, quoted character, keyword and identifier styles.
_TOKEN_STYLES = {
    STC_LEX_PYTHON: Python_Styles,
    STC_LEX_CPP: (1, 4, 6, 7, 5, 11, 2, 9),
    STC_LEX_JSON: (6, 1, 2, 4, 11, 0, 7),
    STC_LEX_HTML: (9, 5, 6, 7, 1, 3),
    STC_LEX_CSS: (9, 8, 13, 14, 1, 6),
}

from collections import deque

class StyledTextCtrl(T.TextCtrl):
    def __init__(self, parent, style=0, **kw):
        super().__init__(parent, style=style | T.TE_MULTILINE, **kw)

        self._Edit_Delays = deque(maxlen=240)
        self._Painted_Rows = None
        self.mask = 7
        self.lexer = 0
        self.keywords = set()
        self.colors = {}
        self.weights = {}
        self._text = ""
        self.extra.update(gutter=0, tab=4, wrap=False, scroll_revision=0)

    def _change(self, *a):
        old = self._text
        self._text = self.GetValue()
        if old != self._text:
            self.extra.pop("marks", None)
        super()._change()
        if old != self._text:
            self.Colourise()
            e = T.Event(EVT_STC_MODIFIED, owner=self)
            e.GetModificationType = lambda: 1 if len(self._text) > len(old) else 2
            self.ProcessEvent(e)

    def SetMarginWidth(self, i, w):
        if not i:
            self.extra["gutter"] = w
        self.dirty()

    def GetMarginWidth(self, i):
        return self.extra["gutter"] if not i else 0

    GetLineCount = T.TextCtrl.GetNumberOfLines
    GetFirstVisibleLine = T.TextCtrl.FirstVisibleLine

    def ScrollToLine(self, Line):
        self.extra["scroll_revision"] += 1
        super().ScrollToLine(Line)
        self._Visible_Styles()

    SetFirstVisibleLine = ScrollToLine

    def TextHeight(self, i):
        return self._font.native().metrics("linespace")

    def TextWidth(self, i, t):
        return self._font.native().measure(t)

    def GetScrollWidth(self):
        return max((self.TextWidth(0, t) for t in self.GetText().split("\n")), default=0)

    def GetXOffset(self):
        return self.extra["offset"]

    def SetScrollPos(self, Axis, Position, *Args):
        if Axis == T.HORIZONTAL:
            self.extra["scroll_revision"] += 1
        super().SetScrollPos(Axis, Position, *Args)

    def SetXOffset(self, x):
        self.SetScrollPos(T.HORIZONTAL, x)

    def LinesOnScreen(self):
        return self.GetSize()[1] // max(1, self.TextHeight(0))

    def GetEndAtLastLine(self):
        return True

    def VisibleFromDocLine(self, n):
        return n

    def EmptyUndoBuffer(self):
        self.history = []
        self.future = []

    def WrapCount(self, n):
        return max(1, self.VisibleFromDocLine(n + 1) - self.VisibleFromDocLine(n))

    def SetReadOnly(self, b):
        self.SetEditable(not b)

    def GetReadOnly(self):
        return not self.IsEditable()

    def GetModEventMask(self):
        return self.mask

    def SetModEventMask(self, m):
        self.mask = m

    def SetLexer(self, v):
        self.lexer = v
        self.extra["python"] = v == STC_LEX_PYTHON

    def SetKeyWords(self, i, s):
        self.keywords = set(s.split())

    def StyleSetForeground(self, i, c):
        self.colors[i] = str(c)
        if i == STC_STYLE_DEFAULT:
            self.SetForegroundColour(c)
        if i == STC_STYLE_LINENUMBER:
            self.extra["gutfg"] = str(c)

    def StyleSetBackground(self, i, c):
        if i == STC_STYLE_DEFAULT:
            self.SetBackgroundColour(c)
        if i == STC_STYLE_LINENUMBER:
            self.extra["gutbg"] = str(c)

    def StyleSetFont(self, i, f):
        self.weights[i] = f.weight
        if i == STC_STYLE_DEFAULT:
            self.SetFont(f)

    def StyleClearAll(self):
        self.colors.clear()
        self.weights.clear()

    def _Line_Offset(self, Text, Count):
        Position = 0
        Limit = len(Text)
        while Count>64 and Limit-Position>4096:
            Middle = (Limit+Position)//2
            Rows = Text.count("\n",Position,Middle)
            if Rows>=Count:
                Limit = Middle
            else:
                Position,Count = Middle,Count-Rows
        while Count:
            End = Text.find("\n",Position)
            if End<0:
                return len(Text)
            Position,Count = End+1,Count-1
        return Position

    def _Visible_Styles(self):
        if self._Painted_Rows:
            First = self.GetFirstVisibleLine()
            if First<self._Painted_Rows[0] or First+self.LinesOnScreen()>self._Painted_Rows[1]:
                self.Colourise()

    def Colourise(self, *Args):
        self.extra["syntax_revision"] = self.extra.get("syntax_revision", 0) + 1
        Spans = self.extra["styles"] = []
        self.dirty()
        self._Painted_Rows = None
        if not self.lexer:
            return
        Text,Offset = self.GetText(),0
        if len(Text)>24000:
            First = max(0,int(self.GetFirstVisibleLine()))
            Start,Stop = max(0,First-32),First+max(32,self.LinesOnScreen())+32
            self._Painted_Rows = Start,Stop
            # Locate a handful of visible rows without retaining one string per line.
            if Start:
                Offset = self._Line_Offset(Text,Start)
            Text = Text[Offset:Offset+64000]
            Text = Text[:self._Line_Offset(Text,Stop-Start)]
        if self.lexer == STC_LEX_PYTHON:
            Ranges = Python_Ranges(Text, self.keywords)
        else:
            Language = {STC_LEX_JSON: "JSON", STC_LEX_HTML: "HTML", STC_LEX_CSS: "CSS"}.get(self.lexer, "C")
            Ranges = Other_Ranges(Text, self.keywords, Language)
        Styles = _TOKEN_STYLES[self.lexer]
        for Role, Start, End in Ranges:
            Index = Styles[Role - 1]
            Spans.append([Offset+Start, Offset+End, self.colors.get(Index, str(self._fg)), None, self.weights.get(Index, self._font.weight)])

    def SetText(self, text):
        Same = self.GetText() == text
        self.SetValue(text)
        if Same:
            self.Colourise()

    def SetCaretForeground(self, c):
        self.extra["caret"] = str(c)

    def SetSelBackground(self, b, c):
        self.extra["selbg"] = str(c)

    def SetSelForeground(self, b, c):
        self.extra["selfg"] = str(c)

    def SetTabWidth(self, n):
        self.extra["tab"] = n

    def SetIndent(self, n):
        self.extra["indent"] = n

    def SetUseTabs(self, b):
        self.extra["tabs"] = b

    def Set_Aids(self, Enabled, Dark=False):
        self.Set_Dark_Scrollbars(Dark)
        self.extra["editing_aids"] = bool(Enabled)
        if not Enabled:
            self.extra.pop("marks", None)
        self.dirty()

    def Set_Hints(self, Names):
        if Names!=self.extra.get("tips"):
            self.extra["tips"] = Names
            self.dirty()

    def Mark_Search(self, Ranges, Current):
        Value = [Ranges,Current] if Ranges else None
        if self.extra.get("search")!=Value:
            self.extra["search"] = Value
            self.dirty()

    def Mark_Code(self, Line, Pair, Guides, Changes, Error, Breakpoints, Problems=()):
        Marks = [Line, Pair, Guides, Changes, Error, Breakpoints, list(Problems),getattr(Changes,"_Added",[])]
        if Marks != self.extra.get("marks"):
            self.extra["marks"] = Marks
            self.dirty()

    def Set_Dark_Scrollbars(self, Dark):
        self.extra["dark_bars"] = bool(Dark)
        self.dirty()

    def SetWrapMode(self, b):
        self.extra["wrap"] = bool(b)

    def SetUseHorizontalScrollBar(self, b):
        self.extra["hbar"] = bool(b)

    def SetUseVerticalScrollBar(self, b):
        self.extra["vbar"] = bool(b)

    def SetViewWhiteSpace(self, b):
        self.whitespace = b

    def SetIndentationGuides(self, b):
        self.indentguides = b

    def SetMarginLeft(self, n):
        self.left = n

    def SetMarginRight(self, n):
        self.right = n

    def SetMarginType(self, i, t):
        self.margin_type = t

    def SetCurrentPos(self, i):
        self.GotoPos(i)

    def InsertText(self, i, text):
        self.Replace(i, i, text)

    def BeginUndoAction(self):
        self.undo_start = (len(self.history), self.GetValue())

    def EndUndoAction(self):
        i, v = self.undo_start
        if v != self.GetValue():
            self.history[i:] = [v]

    def GetCurrentPos(self):
        return self.GetInsertionPoint()

    def GotoPos(self, i):
        self.SetInsertionPoint(i)
        self.ShowPosition(i)

    ReplaceSelection = T.TextCtrl.WriteText
    SetSavePoint = T.TextCtrl.DiscardEdits
