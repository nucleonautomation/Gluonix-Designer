import keyword
import re
from .X_Platform import Base
from .X_Platform import Toolkit as UI
try:
    from .X_Platform import Syntax as STC
except Exception:
    STC = None
from types import SimpleNamespace
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Text, _Apply_Surface_Compat, _Wheel_Amount, _Wheel_Rotation, _Editor_Font_Zoom
from .X_Custom import Event_Bind

class Code(Base_Widget):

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
        'Height': 160,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Font_Size': 12,
        'Font_Weight': 'normal',
        'Font_Family': 'Consolas' if 'Code' == 'Code' else 'Helvetica',
        'Disable': False,
        'Keyboard': 'Off',
        'Placeholder': '',
        'Value': '',
        'Language': 'Python',
        'Editing_Aids': False,
        'Theme': 'basicLight',
        'Wrap_Lines': False,
        'Line_Numbers': True,
        'Line_Number_Background': '#e5e7eb',
        'Line_Number_Foreground': '#64748b',
        'Line_Number_Width': 44,
        'Line_Number_Padding': 6,
        'Tab_Size': 4,
        'Code_Margin': 8,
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
        'History_Limit': 100,
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
    }

    def __init__(self, Main, *args, **kwargs):
        self._Explicit_Colors = set()
        super().__init__(Main, *args, **kwargs)
        self._Frame = None
        self._Content = None
        self._Editor = None
        self._Textarea = None
        self._Undo_Stack = []
        self._Redo_Stack = []
        self._History_Block = False
        self._On_Export = False
        self._On_Import = False
        self._On_Undo = False
        self._On_Redo = False
        self._Input_Block = False

    def _Create_Widget(self, Parent):
        Frame = Draw_Panel(Parent, self)
        _Apply_Surface_Compat(Frame)
        self._Frame = Frame
        self._Content = UI.Panel(Frame)
        _Apply_Surface_Compat(self._Content)
        self._Content.SetBackgroundColour(_Color(self._Theme_Colors()['Background'], '#ffffff'))
        if STC is not None:
            self._Editor = STC.StyledTextCtrl(self._Content, style=UI.BORDER_NONE)
            self._Editor.Bind(STC.EVT_STC_CHANGE, self._Handle_Modified)
            self._Editor.Bind(UI.EVT_KEY_DOWN, self._On_Key_Down)
        else:
            Style = UI.TE_MULTILINE | UI.TE_RICH2 | UI.TE_PROCESS_TAB | UI.BORDER_NONE
            self._Editor = UI.TextCtrl(self._Content, value=_Text(self._Value), style=Style)
            self._Editor.Bind(UI.EVT_TEXT, self._Handle_Modified)
            self._Editor.Bind(UI.EVT_KEY_DOWN, self._On_Key_Down)
        _Apply_Surface_Compat(self._Editor)
        from .X_Keyboard import Track_Editor
        Track_Editor(self,self._Editor)
        Frame.Bind(UI.EVT_LEFT_DOWN, self._Handle_Frame_Click)
        self._Content.Bind(UI.EVT_LEFT_DOWN, self._Handle_Frame_Click)
        if Base == 'WB':
            self._Editor.extra['font_wheel'] = True
        self._Editor.Bind(UI.EVT_MOUSEWHEEL, self._On_Mouse_Wheel)
        self._Textarea = self._Editor
        self._Content.Bind(UI.EVT_SIZE, self._On_Content_Size)
        if self._Bind_Input:
            Event_Bind(Frame, **self._Bind_Input)
        return Frame

    def _Handle_Frame_Click(self, Event):
        self._Focus_Input()
        Event.Skip()

    def _Input_Target(self):
        return self._Editor

    def _Code_Margin_Value(self):
        try:
            Value = self._Code_Margin
            if Value in [False, None, '']:
                Value = self._Padding
            return max(0, int(self._Number(Value)))
        except Exception:
            return 0

    def _Normalize_Language(self, Value=None):
        try:
            if Value is None:
                Value = self._Language
            Text = str(Value).strip().lower()
            Map = {'py': 'Python', 'python': 'Python', 'js': 'JavaScript', 'javascript': 'JavaScript', 'json': 'JSON', 'html': 'HTML', 'xml': 'XML', 'css': 'CSS', 'cpp': 'C++', 'c++': 'C++', 'c': 'C', 'text': 'Text', 'plain': 'Text'}
            return Map.get(Text, str(Value).strip() if str(Value).strip() else 'Text')
        except Exception:
            return 'Python'

    def _Normalize_Theme(self, Value=None):
        try:
            if Value is None:
                Value = self._Theme
            Text = str(Value).strip()
            if Text == '':
                return 'basicLight'
            return Text
        except Exception:
            return 'basicLight'

    def _Theme_Colors(self):
        if 'dark' in str(self._Theme).lower():
            return dict(Background=self._Get_Background(), Foreground=self._Get_Foreground() if 'Foreground' in self._Explicit_Colors else '#e2e8f0', Comment='#99afc5', String='#a7e3a1',
                        Keyword='#c4a5ff', Builtin='#67dcee', Number='#ffbc80', Function='#91caff',
                        Type='#62dac1', Decorator='#ffd27c', Receiver='#f9a8cf', Constant='#ffae91')
        return dict(Background=Base_Widget._Get_Background(self), Foreground=self._Get_Foreground(),
                    Comment='#587163', String='#087445', Keyword='#7727b3', Builtin='#00697d',
                    Number='#a54308', Function='#1459b8', Type='#00756c', Decorator='#925609',
                    Receiver='#ae295c', Constant='#a33232')

    def _Get_Background(self):
        try:
            if not self._Background and 'dark' in str(getattr(self, '_Theme', '')).lower():
                return '#0f172a'
            return Base_Widget._Get_Background(self)
        except Exception:
            return '#000000'

    def _Tab_Size_Value(self):
        try:
            Value = int(self._Number(self._Tab_Size))
            return max(1, min(Value, 16))
        except Exception:
            return 4

    def _Line_Count(self):
        try:
            if self._Editor is None:
                return 1
            if STC is not None and isinstance(self._Editor, STC.StyledTextCtrl):
                return max(1, int(self._Editor.GetLineCount()))
            return max(1, len(str(self._Editor_Value()).splitlines()))
        except Exception:
            return 1

    def _Line_Number_Width_Value(self):
        try:
            if not self._Line_Numbers:
                return 0
            Padding = max(0, int(self._Number(self._Line_Number_Padding)))
            Digits = max(1, len(str(max(1, self._Line_Count()))))
            Text = '9' * Digits
            Width = 0
            if STC is not None and isinstance(self._Editor, STC.StyledTextCtrl):
                try:
                    Width = int(self._Editor.TextWidth(STC.STC_STYLE_LINENUMBER, Text))
                except Exception:
                    Width = 0
            if Width <= 0:
                try:
                    DC = UI.ClientDC(self._Editor)
                    DC.SetFont(_Font(self._Font_Size, self._Font_Weight, self._Font_Family))
                    Width = int(DC.GetTextExtent(Text)[0])
                except Exception:
                    Width = int(Digits * max(7, self._GUI.Font_Size_Value(self._Font_Size) * 0.65))
            Markers = 16 if self._Editing_Aids and self._Language == 'Python' else 0
            return max(18, int(self._Number(self._Line_Number_Width)), int(Width + Padding * 2) + Markers)
        except Exception:
            return 0

    def _Apply_Line_Number_Margin(self):
        try:
            if STC is None or self._Editor is None or not isinstance(self._Editor, STC.StyledTextCtrl):
                return 0
            Width = self._Line_Number_Width_Value()
            if Width != self._Editor.GetMarginWidth(0):
                self._Editor.SetMarginWidth(0, Width)
            return Width
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Line_Number_Margin -> {E}')
            return 0

    def _Frame_Inset(self):
        try:
            Border = max(0, int(self._Number(self._Border_Size)))
            Padding = max(0, int(self._Number(self._Padding)))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(__import__('math').ceil(Radius * (1 - __import__('math').sqrt(0.5)))) if Radius > 0 else 0
            return max(0, Border + Padding + Corner)
        except Exception:
            return 0

    def _Editor_Value(self):
        try:
            if self._Editor is None:
                return self._Value
            if STC is not None and isinstance(self._Editor, STC.StyledTextCtrl):
                return self._Editor.GetText()
            return self._Editor.GetValue()
        except Exception:
            return self._Value

    def _Set_Editor_Value(self, Value):
        try:
            if self._Editor is None:
                return False
            Text = '' if Value is None else str(Value)
            if STC is not None and isinstance(self._Editor, STC.StyledTextCtrl):
                Read_Only = False
                try:
                    Read_Only = bool(self._Editor.GetReadOnly())
                    self._Editor.SetReadOnly(False)
                except Exception:
                    pass
                self._Input_Block = True
                self._Editor.SetText(Text)
                self._Input_Block = False
                try:
                    self._Editor.EmptyUndoBuffer()
                    self._Editor.SetSavePoint()
                except Exception:
                    pass
                try:
                    self._Editor.SetReadOnly(Read_Only)
                except Exception:
                    pass
            else:
                self._Input_Block = True
                self._Editor.SetValue(Text)
                self._Input_Block = False
            return True
        except Exception as E:
            self._Input_Block = False
            self._GUI.Error(f'{self._Type} -> _Set_Editor_Value -> {E}')
            return False

    def _Style_Groups(self):
        if self._Language == 'Python':
            return dict(Comment=(1, 12), Number=(2,), String=(3, 4, 6, 7), Keyword=(5,), Type=(8,),
                        Function=(9, 15), Builtin=(14,), Decorator=(16,), Receiver=(17,), Constant=(18,))
        if self._Language == 'JSON':
            return dict(Comment=(6, 7), Number=(1,), String=(2,), Keyword=(11,), Function=(4,))
        if self._Language == 'HTML':
            return dict(Comment=(9,), Number=(5,), String=(6, 7), Keyword=(1,), Builtin=(3,))
        if self._Language == 'CSS':
            return dict(Comment=(9,), Number=(8,), String=(13, 14), Keyword=(1, 2, 3, 6))
        if self._Language in ('JavaScript', 'C', 'C++'):
            return dict(Comment=(1, 2, 3), Number=(4,), String=(6, 7), Keyword=(5, 16), Builtin=(9,))
        return {}

    def _Lexer_Value(self, Language):
        try:
            if STC is None:
                return None
            if Language == 'Python':
                return STC.STC_LEX_PYTHON
            if Language == 'JSON':
                return getattr(STC, 'STC_LEX_JSON', STC.STC_LEX_NULL)
            if Language in ['JavaScript', 'C', 'C++']:
                return STC.STC_LEX_CPP
            if Language == 'HTML':
                return STC.STC_LEX_HTML
            if Language == 'CSS':
                return STC.STC_LEX_CSS
            return STC.STC_LEX_NULL
        except Exception:
            return STC.STC_LEX_NULL if STC is not None else None

    def _Keywords(self, Language):
        try:
            if Language == 'Python':
                return ' '.join(keyword.kwlist)
            if Language == 'JavaScript':
                return 'break case catch class const continue debugger default delete do else export extends false finally for function if import in instanceof let new null return super switch this throw true try typeof var void while with yield async await of'
            if Language == 'JSON':
                return 'true false null'
            if Language in ['C', 'C++']:
                return 'auto break case char class const continue default delete do double else enum extern false float for goto if inline int long namespace new null nullptr private protected public return short signed sizeof static struct switch template this throw true try typedef typename union unsigned using virtual void volatile while'
            if Language == 'CSS':
                return 'color background border margin padding display position absolute relative fixed flex grid none block inline auto solid hidden visible'
            return ''
        except Exception:
            return ''

    def _Configure_STC(self):
        try:
            if STC is None or self._Editor is None or not isinstance(self._Editor, STC.StyledTextCtrl):
                return False
            Colors = self._Theme_Colors()
            Font = _Font(self._Font_Size, self._Font_Weight, self._Font_Family)
            Background = _Color(Colors['Background'], '#ffffff')
            Foreground = _Color(Colors['Foreground'], '#000000')
            self._Editor.SetLexer(self._Lexer_Value(self._Language))
            self._Editor.SetKeyWords(0, self._Keywords(self._Language))
            self._Editor.StyleSetBackground(STC.STC_STYLE_DEFAULT, Background)
            self._Editor.StyleSetForeground(STC.STC_STYLE_DEFAULT, Foreground)
            self._Editor.StyleSetFont(STC.STC_STYLE_DEFAULT, Font)
            self._Editor.StyleClearAll()
            self._Editor.SetCaretForeground(Foreground)
            self._Editor.SetSelBackground(True, _Color('#1d4ed8', '#1d4ed8'))
            self._Editor.SetSelForeground(True, _Color('#ffffff', '#ffffff'))
            self._Editor.SetUseTabs(False)
            self._Editor.SetTabWidth(self._Tab_Size_Value())
            self._Editor.SetIndent(self._Tab_Size_Value())
            self._Editor.SetWrapMode(STC.STC_WRAP_WORD if self._Wrap_Lines else STC.STC_WRAP_NONE)
            self._Editor.SetUseHorizontalScrollBar(not bool(self._Wrap_Lines))
            self._Editor.SetUseVerticalScrollBar(True)
            self._Editor.SetViewWhiteSpace(False)
            self._Editor.SetIndentationGuides(False)
            self._Editor.SetReadOnly(bool(self._Disable))
            self._Editor.SetMargins(9 if self._Line_Numbers else 0, 0)
            self._Editor.SetMarginType(0, STC.STC_MARGIN_NUMBER)
            for Index in range(1, 5):
                self._Editor.SetMarginWidth(Index, 0)
            Dark = 'dark' in self._Theme.lower()
            Aids = bool(self._Editing_Aids and self._Language == 'Python')
            self._Editor.Set_Aids(Aids, Dark)
            if not Aids:
                self._Analysis_Key = self._Analysis = None
            Gutter = '#162238' if Dark and 'Line_Number_Background' not in self._Explicit_Colors else self._Line_Number_Background_Value()
            Numbers = '#a7b9ce' if Dark and 'Line_Number_Foreground' not in self._Explicit_Colors else self._Line_Number_Foreground
            self._Editor.StyleSetBackground(STC.STC_STYLE_LINENUMBER, _Color(Gutter, '#e5e7eb'))
            self._Editor.StyleSetForeground(STC.STC_STYLE_LINENUMBER, _Color(Numbers, '#64748b'))
            self._Apply_Line_Number_Margin()
            Bold_Font = UI.Font(Font)
            Bold_Font.SetWeight(UI.FONTWEIGHT_BOLD)
            for Key, Styles in self._Style_Groups().items():
                for Style in Styles:
                    self._Editor.StyleSetForeground(Style, _Color(Colors[Key], '#000000'))
                    self._Editor.StyleSetBackground(Style, Background)
                    self._Editor.StyleSetFont(Style, Bold_Font if Key == 'Keyword' else Font)
            self._Editor.Colourise(0, -1)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Configure_STC -> {E}')
            return False

    def _Line_Number_Background_Value(self):
        try:
            Colors = self._Theme_Colors()
            if self._Line_Number_Background in [None, False, '']:
                return Colors['Background']
            return self._Line_Number_Background
        except Exception:
            return self._Get_Background()

    def _Configure_TextCtrl(self):
        try:
            if self._Editor is None:
                return False
            Colors = self._Theme_Colors()
            self._Editor.SetBackgroundColour(_Color(Colors['Background'], '#ffffff'))
            self._Editor.SetForegroundColour(_Color(Colors['Foreground'], '#000000'))
            self._Editor.SetFont(_Font(self._Font_Size, self._Font_Weight, self._Font_Family))
            self._Editor.SetEditable(not bool(self._Disable))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Configure_TextCtrl -> {E}')
            return False

    def _Apply_Style(self):
        try:
            if self._Widget is not None:
                self._Widget.Enable(True)
                self._Widget.Refresh()
            if self._Content is not None:
                self._Content.SetBackgroundColour(_Color(self._Theme_Colors()['Background'], '#ffffff'))
            self._Language = self._Normalize_Language(self._Language)
            self._Theme = self._Normalize_Theme(self._Theme)
            if STC is not None and isinstance(self._Editor, STC.StyledTextCtrl):
                self._Configure_STC()
            else:
                self._Configure_TextCtrl()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def _Apply_Geometry(self):
        Base_Widget._Apply_Geometry(self)
        try:
            if self._Frame is not None and self._Content is not None:
                Size = self._Frame.GetClientSize()
                Inset = self._Frame_Inset()
                self._Content.SetPosition((Inset, Inset))
                self._Content.SetSize((max(1, Size.width - Inset * 2), max(1, Size.height - Inset * 2)))
                self._Apply_Content_Geometry()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Geometry -> {E}')
            return self

    def _Apply_Content_Geometry(self):
        try:
            if self._Content is None or self._Editor is None:
                return False
            Size = self._Content.GetClientSize()
            Pad = self._Code_Margin_Value()
            self._Editor.SetPosition((Pad, Pad))
            self._Editor.SetSize((max(1, Size.width - Pad * 2), max(1, Size.height - Pad * 2)))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Content_Geometry -> {E}')
            return False

    def _On_Content_Size(self, Event=None):
        try:
            self._Apply_Content_Geometry()
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _On_Mouse_Wheel(self, Event=None):
        try:
            if Event is None:
                return False
            Rotation = _Wheel_Rotation(Event)
            if Rotation == 0:
                Event.Skip()
                return False
            if Event.ControlDown():
                Steps = _Wheel_Amount(self, Event, Key='Font')
                if Steps:
                    _Editor_Font_Zoom(self, Steps)
                return True
            Event.Skip()
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Mouse_Wheel -> {E}')
            return False

    def _Selection(self):
        Start, End = self._Editor.GetSelection()
        return Start, End

    def _Edit_Key(self, Enter, Outdent):
        Text = self._Editor_Value()
        Start, End = self._Selection()
        Width = self._Tab_Size_Value()
        Spaces = ' ' * Width
        First = Text.rfind('\n', 0, Start) + 1
        Select = False
        if Enter:
            Prefix = Text[First:Start]
            Indent = re.match(r'[ \t]*', Prefix).group()
            if self._Language == 'Python':
                # A hash inside a quoted test is not the start of a trailing comment.
                Statement = re.sub(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"", "''", Prefix)
                if re.search(r'[:(\[{]\s*$', Statement.split('#', 1)[0]):
                    Indent += Spaces
            Value = ('\r\n' if '\r\n' in Text else '\n') + Indent
            First, Last = Start, End
        elif Outdent or Start != End:
            Last = Text.find('\n', max(Start, End - 1))
            Last = len(Text) if Last < 0 else Last
            Lines = Text[First:Last].split('\n')
            for Index, Line in enumerate(Lines):
                if Outdent:
                    Count = 1 if Line.startswith('\t') else min(Width, len(Line) - len(Line.lstrip(' ')))
                    Lines[Index] = Line[Count:]
                elif Line.strip('\r'):
                    Lines[Index] = Spaces + Line
            Value = '\n'.join(Lines)
            if Value == Text[First:Last]:
                return
            Select = Start != End
        else:
            First, Last, Value = Start, End, Spaces
        Caret = First + len(Value) if not Outdent or Select else max(First, Start + len(Value) - (Last - First))
        self._Replace_Range(First, Last, Value, First if Select else Caret, Caret)

    def _Replace_Range(self, First, Last, Value, Start, End):
        # Keep selection, undo and change notification together for each logical edit.
        Editor = self._Editor
        Editor.BeginUndoAction()
        self._Input_Block = True
        try:
            Editor.Replace(First, Last, Value)
            Editor.SetInsertionPoint(Start)
            Editor.SetSelection(Start, End)
            if Base != 'WB' or not Editor.GetFirstVisibleLine() <= Editor.PositionToXY(Start)[-1] < Editor.GetFirstVisibleLine() + Editor.LinesOnScreen():
                Editor.ShowPosition(Start)
        finally:
            self._Input_Block = False
            Editor.EndUndoAction()
        self._Handle_Modified()

    def Edit_Lines(self, Action):
        from .X_Code_Tools import Edit_Lines
        if self._Disable or not self._Editor or self._Editor.GetReadOnly():
            return False
        Start, End = self._Selection()
        Text = self.Get()
        Value, A, B = Edit_Lines(Text, Start, End, Action)
        if Value == Text:
            return False
        # Replace only the affected region so the native scroll anchor survives.
        First = min(Text.rfind('\n', 0, Start) + 1, A)
        Last, Stop = len(Text), len(Value)
        while Last > First and Stop > First and Text[Last - 1] == Value[Stop - 1]:
            Last -= 1
            Stop -= 1
        self._Replace_Range(First, Last, Value[First:Stop], A, B)
        return True

    def Mark_Search(self, Ranges):
        if not self._Editor or not self._Editing_Aids:
            return
        Current = self._Selection()
        if Ranges is not getattr(self,"_Search_Input",None):
            self._Search_Input = Ranges
            if Ranges and len(Ranges[0])==2:
                from bisect import bisect_right
                import re
                Lines = [0]+[Match.end() for Match in re.finditer("\n",self.Get())]
                Ranges = [(First,Last,bisect_right(Lines,First)) for First,Last in Ranges]
            self._Search_Ranges = Ranges
        self._Editor.Mark_Search(self._Search_Ranges,Current)

    def Mark_Code(self, Original=None, Breakpoints=(), Problems=()):
        from .X_Code_Tools import Analyze
        if not self._Editor or not self._Editing_Aids or self._Language != 'Python':
            return None
        Text = self.Get()
        Key = (Text, Original, self._Tab_Size_Value())
        if Key != getattr(self, '_Analysis_Key', None):
            self._Analysis = Analyze(*Key) if len(Text)<=250000 else ({},[],[],None)
            self._Analysis_Key = Key
        Pairs, Guides, Changes, Error = self._Analysis
        Position = self._Selection()[0]
        Here = Position if Position in Pairs else Position - 1
        Pair = sorted((Here, Pairs[Here])) if Here in Pairs else []
        Line = Text.count('\n', 0, Position) + 1
        Points = list(Breakpoints)
        self._Editor.Mark_Code(Line, Pair, Guides, Changes, Error, Points, Problems)
        return Error

    def _Pair(self, Character):
        Closing = {'(': ')', '[': ']', '{': '}'}
        if Character not in '()[]{}':
            return False
        Start, End = self._Selection()
        Text = self._Editor_Value()
        if Character in Closing:
            self._Replace_Range(Start, End, Character + Text[Start:End] + Closing[Character], Start + 1, End + 1)
            return True
        if Start == End and Text[Start:Start + 1] == Character:
            self._Editor.GotoPos(Start + 1)
            return True
        return False

    def _On_Key_Down(self, Event=None):
        try:
            if Event is None:
                return
            Key = Event.GetKeyCode()
            if Base != 'WB' and self._Editing_Aids and self._Language == 'Python' and not self._Disable and not self._Editor.GetReadOnly():
                if Event.ControlDown() and not (Event.AltDown() or Event.ShiftDown() or Event.MetaDown()) and Key in (47, 68):
                    self.Edit_Lines('Comment' if Key == 47 else 'Duplicate')
                    return
                if Event.AltDown() and not (Event.ControlDown() or Event.ShiftDown() or Event.MetaDown()) and Key in (UI.WXK_UP, UI.WXK_DOWN):
                    self.Edit_Lines('Up' if Key == UI.WXK_UP else 'Down')
                    return
                if Base == 'TK' and Key not in (UI.WXK_TAB, UI.WXK_RETURN, UI.WXK_NUMPAD_ENTER):
                    Character = getattr(Event,"char","")
                    if Character and not (Event.ControlDown() or Event.AltDown() or Event.MetaDown()) and self._Pair(Character):
                        return
                    Event.Skip()
                    return
            Enter = Key in (UI.WXK_RETURN, UI.WXK_NUMPAD_ENTER)
            if Base == 'WB' or (not Enter and Key != UI.WXK_TAB) or Event.ControlDown() or Event.AltDown() or Event.MetaDown():
                Event.Skip()
                return
            if self._Disable or (self._Editor.GetReadOnly() if STC is not None else not self._Editor.IsEditable()):
                return
            if STC is not None and isinstance(self._Editor, STC.StyledTextCtrl):
                self._Edit_Key(Enter, Event.ShiftDown() and not Enter)
            elif not Enter:
                self._Editor.WriteText(' ' * self._Tab_Size_Value())
            else:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Key_Down -> {E}')

    def _Apply_Value(self):
        try:
            Text = '' if self._Value is None else str(self._Value)
            if self._Editor is not None and self._Editor_Value() != Text:
                self._Set_Editor_Value(Text)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def _Apply(self):
        try:
            self._Apply_Geometry()
            self._Apply_Value()
            self._Apply_Style()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply -> {E}')
            return self

    def _Handle_Modified(self, Event=None):
        try:
            if self._Input_Block:
                try:
                    Event.Skip()
                except Exception:
                    pass
                return
            Old_Value = self._Value
            New_Value = self._Editor_Value()
            if New_Value != Old_Value:
                if not self._History_Block:
                    self._Push_Undo(Old_Value)
                self._Value = New_Value
                if STC is not None and isinstance(self._Editor, STC.StyledTextCtrl):
                    self._Apply_Line_Number_Margin()
                if self._On_Change:
                    self._On_Change(SimpleNamespace(value=self._Value, old_value=Old_Value, language=self._Language, sender=self))
            try:
                Event.Skip()
            except Exception:
                pass
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Modified -> {E}')

    def _Push_Undo(self, Value):
        try:
            if self._History_Limit and len(self._Undo_Stack) >= int(self._History_Limit):
                self._Undo_Stack.pop(0)
            # Retain at least the latest undo for very large documents.
            if len(Value)>24000:
                import sys
                Size = sys.getsizeof(Value)
                for Index,Item in enumerate(reversed(self._Undo_Stack)):
                    Size += sys.getsizeof(Item)
                    if Size>32*1024*1024:
                        del self._Undo_Stack[:len(self._Undo_Stack)-Index]
                        break
            self._Undo_Stack.append(Value)
            self._Redo_Stack.clear()
            return True
        except Exception:
            return False

    def _Focus_Input(self):
        try:
            if not self._Display or self._Disable:
                return False
            Target = self._Input_Target()
            if Target is None:
                return False
            try:
                if Target.IsBeingDeleted():
                    return False
            except Exception:
                pass
            Target.SetFocus()
            try:
                self._GUI.Focus_Set(self, self._Type)
            except Exception:
                pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Focus_Input -> {E}')
            return False

    def Open_Keyboard(self, Numeric=None, Left=None, Top=None):
        """Transfer focus to the on-screen keyboard while retaining this editor as target."""
        if self._Widget_Alive():
            return self._GUI.Keyboard(self,self._Keyboard=="Numeric" if Numeric is None else Numeric,Left,Top)

    def Focus(self):
        return self._Focus_Input()

    def Delete(self):
        try:
            Result = super().Delete()
            self._Frame = None
            self._Content = None
            self._Editor = None
            self._Textarea = None
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')
            return self

    def Config(self, **Input):
        if 'Keyboard' in Input:
            from .X_Control_Values import Require_Control
            Require_Control('Code', {'Keyboard':Input['Keyboard']})
        try:
            Run = False
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    if str(Input[Each]).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Input[Each] = False
                        else:
                            Input[Each] = '#000000'
                    if Each in ('Foreground', 'Line_Number_Background', 'Line_Number_Foreground'):
                        self._Explicit_Colors.add(Each)
                    setattr(self, '_' + Each, Input[Each])
                    Run = True
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self

    def Font(self, Size=None, Weight=None, Family=None, Align=None):
        try:
            if Size is not None:
                self._Font_Size = Size
            if Weight is not None:
                self._Font_Weight = Weight
            if Family is not None:
                self._Font_Family = Family
            self._Apply()
            return [self._Font_Size, self._Font_Weight, self._Font_Family]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Font -> {E}')
            return [getattr(self, '_Font_Size', None), getattr(self, '_Font_Weight', None), getattr(self, '_Font_Family', None)]

    def Clear(self):
        return self.Set('')

    def Add(self, Value):
        try:
            return self.Set(str(self.Get()) + str(Value))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add -> {E}')
            return self.Get()

    def Get(self):
        try:
            if self._Editor is not None:
                self._Value = self._Editor_Value()
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value):
        try:
            Old_Value = self._Value
            self._Value = '' if Value is None else str(Value)
            if self._Editor is not None:
                self._Set_Editor_Value(self._Value)
                self._Apply_Style()
            if Old_Value != self._Value and self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Value, old_value=Old_Value, language=self._Language, sender=self))
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Export(self, Fire=True):
        try:
            Value = {'Value': self.Get(), 'Language': self._Language, 'Theme': self._Theme, 'Wrap_Lines': self._Wrap_Lines}
            if Fire and self._On_Export:
                self._On_Export(SimpleNamespace(value=Value, sender=self))
            return Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export -> {E}')

    def Import(self, Data):
        try:
            if isinstance(Data, dict):
                if 'Language' in Data:
                    self._Language = self._Normalize_Language(Data['Language'])
                if 'Theme' in Data:
                    self._Theme = self._Normalize_Theme(Data['Theme'])
                if 'Wrap_Lines' in Data:
                    self._Wrap_Lines = bool(Data['Wrap_Lines'])
                Value = Data.get('Value', Data.get('value', ''))
            else:
                Value = Data
            Result = self.Set(Value)
            self._Apply()
            if self._On_Import:
                self._On_Import(SimpleNamespace(value=Result, sender=self))
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Import -> {E}')

    def Get_Languages(self):
        return ['Python', 'JavaScript', 'JSON', 'HTML', 'CSS', 'C', 'C++', 'Text']

    def Languages(self):
        return self.Get_Languages()

    def Get_Themes(self):
        return ['basicLight', 'basicDark']

    def Themes(self):
        return self.Get_Themes()

    def Set_Language(self, Value):
        return self.Language(Value)

    def Language(self, Value=None):
        try:
            if Value is None:
                return self._Language
            self._Language = self._Normalize_Language(Value)
            self._Apply()
            return self._Language
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Language -> {E}')

    def Set_Theme(self, Value):
        return self.Theme(Value)

    def Theme(self, Value=None):
        try:
            if Value is None:
                return self._Theme
            self._Theme = self._Normalize_Theme(Value)
            self._Apply()
            return self._Theme
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Theme -> {E}')

    def Set_Wrap_Lines(self, Value):
        return self.Wrap_Lines(Value)

    def Wrap_Lines(self, Value=None):
        try:
            if Value is None:
                return self._Wrap_Lines
            self._Wrap_Lines = bool(Value)
            self._Apply()
            return self._Wrap_Lines
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Wrap_Lines -> {E}')

    def Wrap_Lines_Toggle(self):
        return self.Wrap_Lines(not self._Wrap_Lines)

    def History_Clear(self):
        try:
            self._Undo_Stack.clear()
            self._Redo_Stack.clear()
            return True
        except Exception:
            return False

    def Undo(self):
        try:
            if not self._Undo_Stack:
                return False
            Current = self.Get()
            Value = self._Undo_Stack.pop()
            self._Redo_Stack.append(Current)
            self._History_Block = True
            self.Set(Value)
            self._History_Block = False
            if self._On_Undo:
                self._On_Undo(SimpleNamespace(value=Value, sender=self))
            return True
        except Exception as E:
            self._History_Block = False
            self._GUI.Error(f'{self._Type} -> Undo -> {E}')
            return False

    def Redo(self):
        try:
            if not self._Redo_Stack:
                return False
            Current = self.Get()
            Value = self._Redo_Stack.pop()
            self._Undo_Stack.append(Current)
            self._History_Block = True
            self.Set(Value)
            self._History_Block = False
            if self._On_Redo:
                self._On_Redo(SimpleNamespace(value=Value, sender=self))
            return True
        except Exception as E:
            self._History_Block = False
            self._GUI.Error(f'{self._Type} -> Redo -> {E}')
            return False

    def Bind(self, **Input):
        try:
            for Name in ['On_Show', 'On_Hide', 'On_Change', 'On_Undo', 'On_Redo', 'On_Import', 'On_Export', 'On_Animate']:
                if Name in Input:
                    setattr(self, '_' + Name, Input[Name])
                    del Input[Name]
            self._Bind_Input.update(Input)
            if self._Frame is not None and len(Input) > 0:
                Event_Bind(self._Frame, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')
