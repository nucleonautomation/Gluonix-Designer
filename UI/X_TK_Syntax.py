"""Tk Text editing, syntax tags and line number gutter."""

from .X_Code_Syntax import Python_Spans, Python_Styles, Other_Ranges
import tkinter as tk
from collections import deque
from time import perf_counter
from tkinter import ttk
from . import X_Tk as T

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

# Tk tag positions represent token roles. Each lexer maps these to its
# comment, number, string, quoted character, keyword and identifier styles.
_TOKEN_STYLES = {
    STC_LEX_PYTHON: Python_Styles,
    STC_LEX_CPP: (1, 4, 6, 7, 5, 11, 2, 9),
    STC_LEX_JSON: (6, 1, 2, 4, 11, 0, 7),
    STC_LEX_HTML: (9, 5, 6, 7, 1, 3),
    STC_LEX_CSS: (9, 8, 13, 14, 1, 6),
}

class StyledTextCtrl(T.TextCtrl):
    def __init__(self, parent, style=0, **kw):
        super().__init__(parent, style=style | T.TE_MULTILINE, **kw)
        self._Edit_Delays = deque(maxlen=240)
        self._View_Pending = False
        self._Painted_Rows = None
        self._Keystroke = 0
        self.native.bind("<KeyPress>",self._Record_Key,add="+")
        self.gutter = tk.Canvas(self.native.master, bd=0, highlightthickness=0)
        self._Rail = tk.Canvas(self.native.master,bd=0,highlightthickness=0,cursor="hand2")
        self._Rail.bind("<Button-1>",self._Seek)
        self._Rail.bind("<Configure>",lambda Event:self._Paint_Rail())
        self._Search = []
        self._Errors,self._Added = set(),set()
        self._Current = None
        self._Aids = False
        self._Active_Line = None
        self._Changes, self._Breakpoints = set(), set()
        self.gwidth = 0
        self.lexer = 0
        self.mask = 3
        self.keywords = set()
        self.indent = 4
        self.horizontal = self.vertical = False
        self._scroll_width = 2000
        self._x_scale = 1.0
        self._need_vertical = True
        self.hbar = tk.Scrollbar(self.native.master, orient="horizontal", command=self._horizontal_view)
        self.vbar = tk.Scrollbar(self.native.master, orient="vertical", command=self.native.yview)
        self.native.configure(
            yscrollcommand=lambda a, b: self._view_changed(self.vbar, a, b),
            xscrollcommand=lambda a, b: self._view_changed(self.hbar, a, b),
        )
        # Specific bindings outrank KeyPress. Let later editor handlers consume the key first.
        for Key in ("Tab", "Shift-Tab", "ISO_Left_Tab", "Return", "KP_Enter"):
            self.native.bind("<" + Key + ">", self._Editor_Key, add="+")

    def Set_Aids(self, Enabled, Dark=False):
        self._Dark = Dark
        self.Set_Dark_Scrollbars(Dark)
        if self._Aids and not Enabled:
            for Tag in ("active_line", "match", "problem", "warning", "indent"):
                self.native.tag_remove(Tag, "1.0", "end")
            self._Active_Line = None
            self._Changes, self._Breakpoints = set(), set()
            self._lines()
        self._Aids = Enabled

    def Set_Hints(self, Names):
        self._Names = Names

    def Mark_Search(self, Ranges, Current):
        Native = self.native
        if self._Search is not Ranges:
            Native.tag_remove("found","1.0","end")
            Native.tag_configure("found",background="#ffdf78",foreground="#151e32")
            Native.tag_configure("chosen",background="#ff9a46",foreground="#151e32")
            for Start in range(0,len(Ranges),512):
                Pairs = Ranges[Start:Start+512]
                Native.tag_add("found",*(f"1.0+{Point}c" for Item in Pairs for Point in Item[:2]))
            self._Search = Ranges
        self._Current = Current
        Native.tag_remove("chosen","1.0","end")
        if Current[0]!=Current[1] and Ranges:
            Native.tag_add("chosen",*(f"1.0+{Point}c" for Point in Current))
        for Tag in ("found","chosen","sel"):
            if Tag in Native.tag_names():
                Native.tag_raise(Tag)
        self._Paint_Rail()

    def _Paint_Rail(self):
        Height = max(1,self._Rail.winfo_height()-3)
        Count = max(1,self.GetLineCount()-1)
        self._Rail.configure(background="#162238" if self._Dark else "#eef1f7")
        self._Rail.delete("all")
        self._Targets = {}
        def _Tick(Row,Color,Target):
            Pixel = min(Height,round((Row-1)*Height/Count))
            self._Targets[Pixel] = (Color,Target)
        for Row in self._Changes:
            _Tick(Row,"#438be2",Row)
        for Row in self._Added:
            _Tick(Row,"#24af8b",Row)
        for Row in self._Errors:
            _Tick(Row,"#ed475d",Row)
        Selected = None
        for Item in self._Search:
            _Tick(Item[2],"#dfb022",Item)
            if Item[:2]==self._Current:
                Selected = Item
        if Selected:
            _Tick(Selected[2],"#ff7929",Selected)
        for Pixel,(Color,Target) in self._Targets.items():
            self._Rail.create_rectangle(0,Pixel,7,Pixel+2,outline="",fill=Color)

    def _Seek(self, Event):
        if not self._Targets:
            return
        # A changed line can touch a match. Give the match a usable click area.
        Nearby = [Row for Row,(_,Item) in self._Targets.items() if isinstance(Item,tuple) and abs(Row-Event.y)<=5]
        Pixel = min(Nearby or self._Targets,key=lambda Row:abs(Row-Event.y))
        Target = self._Targets[Pixel][1]
        self.SetFocus()
        if isinstance(Target,int):
            self.SetFirstVisibleLine(Target-1)
        else:
            self.SetSelection(*Target[:2])
            self.ShowPosition(Target[0])
            self.Mark_Search(self._Search,Target[:2])

    def Mark_Code(self, Line, Pair, Guides, Changes, Error, Breakpoints, Problems=()):
        Native = self.native
        for Tag in ("active_line", "match", "problem", "warning", "indent"):
            Native.tag_remove(Tag, "1.0", "end")
        Native.tag_configure("active_line", background="#1c2b44" if self._Dark else "#eef3ff")
        Native.tag_add("active_line", f"{Line}.0", f"{Line}.end+1c")
        Native.tag_raise("active_line")
        Native.tag_configure("match", background="#d9b34d", foreground="#10192a")
        Native.tag_configure("problem", underline=True, underlinefg="#ed475d")
        Native.tag_configure("indent", background="#415474" if self._Dark else "#dfe7fa")
        for Name, Positions in (("match", Pair), ("indent", Guides)):
            if Positions:
                Native.tag_add(Name, *(f"1.0+{Index + Delta}c" for Index in Positions for Delta in (0, 1)))
                Native.tag_raise(Name)
        Native.tag_configure("warning", underline=True, underlinefg="#de9919")
        self._Import_Problems = Problems
        if (Problems or getattr(self,"_Names",None)) and not getattr(self,"_Hover_Problem",False):
            self._Hover_Problem = True
            self._Hover_Text = ""
            def _Hover(Event):
                Position = Native.index(f"@{Event.x},{Event.y}")
                Length = Native.count("1.0",Position,"chars")
                Index = Length[0] if Length else 0
                Text = next((Item[1] for Item in self._Import_Problems if Item[2]<=Index<Item[3]),"")
                if not Text:
                    Name = Native.get(Position+" wordstart",Position+" wordend")
                    Text = getattr(self,"_Names",{}).get(Name,"")
                if Text!=self._Hover_Text:
                    self._Hover_Text = Text
                    self.SetToolTip(Text) if Text else self.UnsetToolTip()
            Native.bind("<Motion>",_Hover,add="+")
        if not Problems and getattr(self,"_Hover_Text",""):
            self._Hover_Text = ""
            self.UnsetToolTip()
        for Row,Message,Start,End,Level,Name in Problems:
            Tag = "warning" if Level=="warning" else "problem"
            Native.tag_add(Tag, f"1.0+{Start}c", f"1.0+{End}c")
            Native.tag_raise(Tag)
        if Error:
            Native.tag_add("problem", f"{Error[0]}.0", f"{Error[0]}.end")
            Native.tag_raise("problem")
        Native.tag_raise("sel")
        self._Active_Line = Line
        self._Changes, self._Breakpoints = set(Changes), set(Breakpoints)
        self._Added = set(getattr(Changes,"_Added",()))
        self._Errors = {Mark[0] for Mark in Problems}
        if Error:
            self._Errors.add(Error[0])
        if self._Search:
            Native.tag_raise("found")
            Native.tag_raise("chosen")
            Native.tag_raise("sel")
        self._Paint_Rail()
        self._lines()

    def _Editor_Key(self, Event):
        return self._input(T.EVT_KEY_DOWN, Event)

    def _Record_Key(self, Event):
        self._Keystroke = perf_counter()

    def _change(self, *a):
        old = self._text
        super()._change(*a)
        if old != self._text:
            Start,self._Keystroke = self._Keystroke,0
            self.Colourise()
            if Start and perf_counter()-Start<1:
                self.native.after_idle(lambda:self._Edit_Delays.append(round(1000*(perf_counter()-Start),2)))
            e = T.Event(EVT_STC_MODIFIED, owner=self)
            e.GetModificationType = lambda: 1 if len(self._text) > len(old) else 2
            self.ProcessEvent(e)

    def _place(self):
        super()._place()
        if not hasattr(self, "vbar") or self._dead:
            return
        self.gutter.place_forget()
        self.hbar.place_forget()
        self.vbar.place_forget()
        self._Rail.place_forget()
        if not self._visible:
            return
        x, y, w, h = self._rect
        sx, sy = self._parent._scroll
        x, y = x - sx, y - sy
        vw = self.vbar.winfo_reqwidth() if self.vertical and self._need_vertical else 0
        hh = self.hbar.winfo_reqheight() if self.horizontal else 0
        w, h = max(1, w - vw), max(1, h - hh)
        gutter = min(self.gwidth, w - 1)
        if gutter:
            self.gutter.place(x=x, y=y, width=gutter, height=h)
        self.native.place_configure(x=x + gutter, width=w - gutter, height=h)
        if vw:
            if self._Aids:
                self._Rail.place(x=x+w-7,y=y,width=7,height=h)
                self._Rail.tk.call("raise",self._Rail._w)
            self.vbar.place(x=x + w, y=y, width=vw, height=h)
        if hh:
            self.hbar.place(x=x, y=y + h, width=w, height=hh)

    def _destroyed(self, e):
        if e.widget == self.native and not self._dead:
            for bar in (self.hbar, self.vbar, self.gutter, self._Rail):
                if bar.winfo_exists():
                    bar.destroy()
        super()._destroyed(e)

    def _horizontal_view(self, *args):
        if args and args[0] == "moveto":
            self.native.xview_moveto(float(args[1]) * self._x_scale)
        else:
            self.native.xview(*args)

    def _view_changed(self, bar, first, last):
        if self._dead:
            return
        first, last = float(first), float(last)
        if bar is self.vbar and self.native.winfo_height() > 1:
            need = first > 0 or last < 1
            if need != self._need_vertical:
                self._need_vertical = need
                self._place()
            if need and self.native.cget("wrap") == "none":
                count = max(self.GetLineCount(), 1)
                first = self.GetFirstVisibleLine() / count
                last = min(1.0, first + self.LinesOnScreen() / count)
        if bar is self.hbar and self.native.winfo_width() > 1:
            # Keep a stable horizontal extent while editing short lines.
            page = min(last-first, self.native.winfo_width() / self._scroll_width)
            self._x_scale = (1.0 - last + first) / max(1e-10, 1.0-page)
            first = first / self._x_scale if self._x_scale else 0
            last = min(1.0, first + page)
        bar.set(first, last)
        self._Schedule_View()

    def _Schedule_View(self):
        if not self._View_Pending:
            self._View_Pending = True
            self.native.after_idle(self._Refresh_View)

    def _Refresh_View(self):
        self._View_Pending = False
        if self._dead:
            return
        if self._Painted_Rows:
            First = self.GetFirstVisibleLine()
            if First<self._Painted_Rows[0] or First+self.LinesOnScreen()>self._Painted_Rows[1]:
                self.Colourise()
        self._lines()
        self._emit(EVT_STC_UPDATEUI)

    def _lines(self):
        if not self.gwidth:
            return
        self.gutter.delete("all")
        Note = getattr(self,"_Debug_Note",None)
        if getattr(self,"_Note_Label",None):
            self._Note_Label.place_forget()
        if Note:
            Position = self.native.bbox(f"{Note[0]}.end")
            if Position:
                import tkinter
                if not getattr(self,"_Note_Label",None):
                    self._Note_Label = tkinter.Label(self.native,fg="#392b04",bg="#ffe6a2",borderwidth=0)
                self._Note_Label.configure(text=Note[1],font=self._font.native())
                self._Note_Label.place(x=Position[0]+14,y=Position[1],height=Position[3])
        row = self.GetFirstVisibleLine() + 1
        for i in range(row, min(row + self.LinesOnScreen() + 3, self.GetLineCount() + 1)):
            info = self.native.dlineinfo(f"{i}.0")
            if info:
                if i == self._Active_Line:
                    self.gutter.create_rectangle(0, info[1], self.gwidth, info[1] + info[3], fill="#304360" if self._Dark else "#d6e4ff", outline="")
                if i in self._Changes:
                    self.gutter.create_rectangle(0, info[1], 3, info[1] + info[3], fill="#24af8b", outline="", tags="changed")
                if i in getattr(self,"_Uncovered",()):
                    self.gutter.create_rectangle(3,info[1],6,info[1]+info[3],fill="#e79524",outline="",tags="coverage")
                if i in self._Breakpoints:
                    Center = info[1] + info[3] // 2
                    self.gutter.create_oval(5, Center - 4, 13, Center + 4, fill="#ed475d", outline="", tags="breakpoint")
                self.gutter.create_text(
                    self.gwidth - 3,
                    info[1],
                    anchor="ne",
                    text=str(i),
                    font=self._font.native(),
                    fill=getattr(self, "numbercolor", "#64748b"),
                )

    def SetMarginWidth(self, i, w):
        if i or w == self.gwidth:
            return
        self.gwidth = w
        self._place()
        self._lines()

    def GetMarginWidth(self, i):
        return self.gwidth if not i else 0

    def GetLineCount(self):
        return int(self.native.index("end-1c").split(".")[0])

    def GetFirstVisibleLine(self):
        return int(self.native.index("@0,0").split(".")[0]) - 1

    def SetFirstVisibleLine(self, n):
        self.native.yview(f"{n + 1}.0")
        # A hidden or detached editor can change rows without a scrollbar callback.
        self._Schedule_View()

    def TextHeight(self, i):
        return self._font.native().metrics("linespace")

    def TextWidth(self, i, t):
        return self._font.native().measure(t)

    def GetScrollWidth(self):
        return max((self.TextWidth(0, t) for t in self.GetText().split("\n")), default=0)

    def GetXOffset(self):
        return int(self.native.xview()[0] * self.GetScrollWidth())

    def SetXOffset(self, x):
        self.native.xview_moveto(x / max(1, self.GetScrollWidth()))

    def LinesOnScreen(self):
        return self.native.winfo_height() // max(1, self.TextHeight(0))

    def GetEndAtLastLine(self):
        return True

    def VisibleFromDocLine(self, n):
        return (self.native.count("1.0", f"{n + 1}.0", "displaylines") or (0,))[0]

    def WrapCount(self, n):
        return max(1, self.VisibleFromDocLine(n + 1) - self.VisibleFromDocLine(n))

    def SetReadOnly(self, b):
        self.SetEditable(not b)

    def GetReadOnly(self):
        return not self.IsEditable()

    def EmptyUndoBuffer(self):
        self.native.edit_reset()

    def GetModEventMask(self):
        return self.mask

    def SetModEventMask(self, m):
        self.mask = m

    def SetLexer(self, v):
        self.lexer = v

    def SetKeyWords(self, i, s):
        self.keywords = set(s.split())

    def _style_tags(self, index):
        for role, number in enumerate(_TOKEN_STYLES.get(self.lexer, ()), 1):
            if number == index:
                yield str(role)

    def StyleSetForeground(self, i, c):
        if i == 32:
            self.SetForegroundColour(c)
        elif i == 33:
            self.numbercolor = str(c)
            self._lines()
        else:
            for tag in self._style_tags(i):
                self.native.tag_configure(tag, foreground=str(c))

    def StyleSetBackground(self, i, c):
        if i == 32:
            self.SetBackgroundColour(c)
        elif i == 33:
            self.gutter.configure(bg=str(c))
        else:
            for tag in self._style_tags(i):
                self.native.tag_configure(tag, background=str(c))

    def StyleSetFont(self, i, f):
        if i == 32:
            self.SetFont(f)
        else:
            for tag in self._style_tags(i):
                self.native.tag_configure(tag, font=f.native())

    def StyleClearAll(self):
        for k in self.native.tag_names():
            if k.isdigit():
                self.native.tag_delete(k)

    def Colourise(self, *Args):
        Offset,Last = 0,"end"
        Prior = self._Painted_Rows
        self._Painted_Rows = None
        if self.lexer and len(self._text)>24000:
            First = self.GetFirstVisibleLine()
            Offset,Stop = max(0,First-32),First+max(32,self.LinesOnScreen())+32
            self._Painted_Rows = Offset,Stop
            Last = f"{Stop+1}.0"
        Start = f"{Offset+1}.0"
        for Tag in self.native.tag_names():
            if Tag.isdigit():
                if Prior:
                    self.native.tag_remove(Tag,f"{Prior[0]+1}.0",f"{Prior[1]+1}.0")
                self.native.tag_remove(Tag,Start if Prior else "1.0",Last if Prior else "end")
        if not self.lexer:
            return
        Text = self.native.get(Start,Last+"-1c" if Last=="end" else Last)[:64000]
        Groups = {}
        if self.lexer == STC_LEX_PYTHON:
            # Relative columns handle Tcl builds that count surrogate pairs twice in row.column.
            for Role, (Row, Column), (End_Row, End_Column) in Python_Spans(Text, self.keywords):
                Groups.setdefault(str(Role), []).extend((f"{Offset+Row}.0+{Column}c", f"{Offset+End_Row}.0+{End_Column}c"))
        else:
            Language = {STC_LEX_JSON: "JSON", STC_LEX_HTML: "HTML", STC_LEX_CSS: "CSS"}.get(self.lexer, "C")
            Ranges = Other_Ranges(Text, self.keywords, Language)
            for Role, Start, End in Ranges:
                Groups.setdefault(str(Role), []).extend((f"{Offset+1}.0+{Start}c", f"{Offset+1}.0+{End}c"))
        for Tag, Positions in Groups.items():
            self.native.tag_add(Tag, *Positions)
        for Tag in ("active_line", "indent", "match", "problem", "sel"):
            if Tag in self.native.tag_names():
                self.native.tag_raise(Tag)

    def SetText(self, text):
        self.SetValue(text)
        self.Colourise()

    def SetCaretForeground(self, c):
        self.native.configure(insertbackground=str(c))

    def SetSelBackground(self, b, c):
        self.native.configure(selectbackground=str(c))

    def SetSelForeground(self, b, c):
        self.native.configure(selectforeground=str(c))

    def SetTabWidth(self, n):
        self.native.configure(tabs=(max(1, self.TextWidth(0, " " * n)),))

    def SetIndent(self, n):
        self.indent = n

    def SetUseTabs(self, b):
        self.tabs = b

    def SetWrapMode(self, b):
        self.native.configure(wrap="word" if b else "none")

    def Set_Dark_Scrollbars(self, Dark):
        if Dark == getattr(self, "_Dark_Scrollbars", False):
            return
        # Copy just the configurable elements. Changing the Tk theme would affect every other window.
        Style = ttk.Style(self.native)
        if Dark and "clam" not in Style.theme_names():
            return
        for Orientation, Field, Command in (("Horizontal", "hbar", self._horizontal_view),
                                            ("Vertical", "vbar", self.native.yview)):
            Options = dict(orient=Orientation.lower(), command=Command)
            if Dark:
                Key = "GluonixDark." + Orientation + ".Scrollbar"
                if Key + ".thumb" not in Style.element_names():
                    for Part in (".trough", ".thumb"):
                        Style.element_create(Key + Part, "from", "clam", Orientation + ".Scrollbar" + Part)
                    Thumb = (Key + ".thumb", dict(sticky="nswe", expand=True))
                    Style.layout(Key, [(Key + ".trough", dict(sticky="nswe", children=[Thumb]))])
                    Style.configure(Key, troughcolor="#162238", background="#637896", arrowsize=17,
                                    bordercolor="#162238", lightcolor="#637896", darkcolor="#637896")
                    Style.map(Key, background=[("active", "#9AACC7")])
                New_Bar = ttk.Scrollbar(self.native.master, style=Key, **Options)
            else:
                New_Bar = tk.Scrollbar(self.native.master, **Options)
            Previous = getattr(self, Field)
            # An unmapped classic Tk scrollbar can still return its four legacy units.
            Position = Previous.get()
            New_Bar.set(*(Position if len(Position)==2 else (0,1)))
            setattr(self, Field, New_Bar)
            Previous.destroy()
        self._Dark_Scrollbars = Dark
        self._place()

    def SetUseHorizontalScrollBar(self, b):
        self.horizontal = b
        self._place()

    def SetUseVerticalScrollBar(self, b):
        self.vertical = b
        self._place()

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
        self.native.insert(f"1.0+{i}c", text)

    def BeginUndoAction(self):
        self.native.edit_separator()
        self.native.configure(autoseparators=False)

    def EndUndoAction(self):
        self.native.configure(autoseparators=True)
        self.native.edit_separator()

    def GetCurrentPos(self):
        return self.GetInsertionPoint()

    def GotoPos(self, i):
        self.SetInsertionPoint(i)
        self.native.see("insert")

    def Undo(self):
        self.native.edit_undo()

    def Redo(self):
        self.native.edit_redo()

    GetText = T.TextCtrl.GetValue
    ReplaceSelection = T.TextCtrl.WriteText
    SetSavePoint = T.TextCtrl.DiscardEdits
