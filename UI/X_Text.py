import math
from .X_Platform import Toolkit as UI, Base as _Base
from types import SimpleNamespace
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Text, _Apply_Surface_Compat, _Wheel_Amount, _Wheel_Rotation, _Editor_Font_Zoom
from .X_Custom import Event_Bind
from .X_Scrollbar import _Scrollbar

class Text(Base_Widget):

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
        'Font_Family': 'Consolas' if 'Text' == 'Code' else 'Helvetica',
        'Disable': False,
        'Keyboard': 'Off',
        'Placeholder': '',
        'Value': '',
        'Text_Margin': 8,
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
        'Scrollbar_Color': False,
        'Scrollbar_Hover_Color': False,
        'Scrollbar_Track_Color': False,
    }

    def __init__(self, Main, *args, **kwargs):
        super().__init__(Main, *args, **kwargs)
        self._Frame = None
        self._Content = None
        self._Textarea = None
        self._Scroll_X = None
        self._Scroll_Y = None
        self._Scroll_X_Visible = False
        self._Scroll_Y_Visible = False
        self._Scroll_Y_Line = 0
        self._Scroll_Update_Pending = False
        self._Undo_Stack = []
        self._Redo_Stack = []
        self._History_Block = False
        self._On_Export = False
        self._On_Import = False
        self._On_Undo = False
        self._On_Redo = False
        self._Input_Block = False
        self._Applied_Text_Style = None

    def _Create_Widget(self, Parent):
        Frame = Draw_Panel(Parent, self)
        _Apply_Surface_Compat(Frame)
        self._Frame = Frame
        self._Content = UI.Panel(Frame)
        _Apply_Surface_Compat(self._Content)
        self._Content.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
        Style = UI.TE_MULTILINE | UI.TE_RICH2 | UI.TE_PROCESS_TAB | UI.TE_NO_VSCROLL | UI.BORDER_NONE
        try:
            Style = Style | UI.TE_WORDWRAP
        except Exception:
            pass
        self._Textarea = UI.TextCtrl(self._Content, value='', style=Style)
        self._Textarea.ChangeValue(_Text(self._Value))
        _Apply_Surface_Compat(self._Textarea)
        self._Textarea.Bind(UI.EVT_TEXT, self._Handle_Modified)
        from .X_Keyboard import Track_Editor
        Track_Editor(self,self._Textarea)
        Frame.Bind(UI.EVT_LEFT_DOWN, self._Handle_Frame_Click)
        self._Content.Bind(UI.EVT_LEFT_DOWN, self._Handle_Frame_Click)
        if _Base == 'WB':
            self._Textarea.extra['font_wheel'] = True
        self._Textarea.Bind(UI.EVT_MOUSEWHEEL, self._On_Mouse_Wheel)
        self._Textarea.Bind(UI.EVT_KEY_UP, self._On_Text_Size)
        self._Textarea.Bind(UI.EVT_LEFT_UP, self._On_Text_Size)
        if UI.Platform == 'win32':
            self._Textarea.Bind(UI.EVT_SCROLLWIN_THUMBTRACK, self._On_Text_Thumb_Track)
        self._Textarea.Bind(UI.EVT_SIZE, self._On_Text_Size)
        self._Content.Bind(UI.EVT_SIZE, self._On_Content_Size)
        self._Scroll_Y = _Scrollbar(self._Content, self)
        self._Scroll_Y.Bind(UI.EVT_SCROLL, self._On_Scroll_Y)
        self._Scroll_Y.Hide()
        if self._Bind_Input:
            Event_Bind(Frame, **self._Bind_Input)
        return Frame

    def _Handle_Frame_Click(self, Event):
        self._Focus_Input()
        Event.Skip()

    def _Input_Target(self):
        return self._Textarea

    def _Text_Margin_Value(self):
        try:
            Value = self._Text_Margin
            if Value in [False, None, '']:
                Value = self._Padding
            return max(0, int(self._Number(Value)))
        except Exception:
            return 0

    def _Frame_Inset(self):
        try:
            Border = max(0, int(self._Number(self._Border_Size)))
            Padding = max(0, int(self._Number(self._Padding)))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(math.ceil(Radius * (1 - math.sqrt(0.5)))) if Radius > 0 else 0
            return max(0, Border + Padding + Corner)
        except Exception:
            return 0

    def _Line_Height(self):
        try:
            DC = UI.ClientDC(self._Textarea)
            DC.SetFont(self._Textarea.GetFont())
            Width, Height = DC.GetTextExtent('Mg')
            return max(1, int(Height))
        except Exception:
            try:
                return max(1, int(self._GUI.Font_Size_Value(self._Font_Size) * 1.4))
            except Exception:
                return 16

    def _Visible_Line_Count(self):
        try:
            if self._Textarea is None:
                return 1
            Height = max(1, self._Textarea.GetClientSize().height)
            return max(1, int(Height / self._Line_Height()))
        except Exception:
            return 1

    def _Line_Count(self):
        try:
            if self._Textarea is None:
                return 1
            return max(1, int(self._Textarea.GetNumberOfLines()))
        except Exception:
            try:
                return max(1, len(str(self.Get()).splitlines()))
            except Exception:
                return 1

    def _Max_Scroll_Line(self):
        try:
            return max(0, int(self._Line_Count()) - int(self._Visible_Line_Count()))
        except Exception:
            return 0

    def _Clamp_Scroll_Line(self, Line=None):
        try:
            if Line is None:
                Line = self._Scroll_Y_Line
            return max(0, min(int(Line), self._Max_Scroll_Line()))
        except Exception:
            return 0

    def _Content_Size(self):
        try:
            if self._Content is None:
                return UI.Size(1, 1)
            return self._Content.GetClientSize()
        except Exception:
            return UI.Size(1, 1)

    def _Apply_Style(self):
        try:
            if self._Widget is not None:
                self._Widget.Enable(True)
                self._Widget.Refresh()
            if self._Content is not None:
                self._Content.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
            if self._Textarea is None:
                return self
            self._Textarea.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
            self._Textarea.SetForegroundColour(_Color(self._Foreground, '#000000'))
            self._Textarea.SetFont(_Font(self._Font_Size, self._Font_Weight, self._Font_Family))
            self._Textarea.SetEditable(not bool(self._Disable))
            try:
                Pad = self._Text_Margin_Value()
                self._Textarea.SetMargins(Pad, Pad)
            except Exception:
                pass
            try:
                Colors = (str(self._Foreground), str(self._Get_Background()), self._Textarea.GetFont().GetNativeFontInfoDesc())
                if self._Applied_Text_Style != Colors:
                    # Refresh the uniform display color without adding character-format undo records.
                    Modified = self._Textarea.IsModified()
                    self._Textarea.SetForegroundColour(UI.NullColour)
                    self._Textarea.SetForegroundColour(_Color(self._Foreground, '#000000'))
                    self._Textarea.SetModified(Modified)
                    self._Applied_Text_Style = Colors
            except Exception:
                pass
            self._Update_Scrollbars()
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
            if self._Content is None or self._Textarea is None:
                return False
            Size = self._Content_Size()
            Pad = self._Text_Margin_Value()
            Bar = max(12, UI.SystemSettings.GetMetric(UI.SYS_VSCROLL_X)) if self._Scroll_Y_Visible else 0
            self._Textarea.SetPosition((Pad, Pad))
            self._Textarea.SetSize((max(1, Size.width - Pad * 2 - Bar), max(1, Size.height - Pad * 2)))
            if self._Scroll_Y is not None:
                self._Scroll_Y.SetPosition((max(0, Size.width - Pad - Bar), Pad))
                self._Scroll_Y.SetSize((max(1, Bar), max(1, Size.height - Pad * 2)))
                self._Scroll_Y.Show(self._Scroll_Y_Visible)
            try:
                self._Textarea.SetMargins(Pad, Pad)
            except Exception:
                pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Content_Geometry -> {E}')
            return False

    def _Update_Scrollbars(self, Event=None):
        try:
            if self._Textarea is None:
                return False
            Visible_Lines = self._Visible_Line_Count()
            Lines = self._Line_Count()
            Visible = bool(Lines > Visible_Lines)
            if self._Scroll_Y_Visible != Visible:
                self._Scroll_Y_Visible = Visible
                self._Apply_Content_Geometry()
                Visible_Lines, Lines = self._Visible_Line_Count(), self._Line_Count()
            self._Scroll_X_Visible = False
            self._Scroll_Y_Line = self._Native_Scroll_Line()
            if self._Scroll_Y is not None:
                self._Scroll_Y.SetScrollbar(self._Scroll_Y_Line, Visible_Lines, Lines, Visible_Lines)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Update_Scrollbars -> {E}')
            return False

    def _Schedule_Scrollbar_Update(self):
        try:
            if self._Scroll_Update_Pending:
                return True
            self._Scroll_Update_Pending = True
            UI.CallAfter(self._Run_Scrollbar_Update)
            return True
        except Exception:
            self._Scroll_Update_Pending = False
            return False

    def _Run_Scrollbar_Update(self):
        try:
            Result = self._Update_Scrollbars()
            self._Scroll_Update_Pending = False
            return Result
        except Exception as E:
            self._Scroll_Update_Pending = False
            self._GUI.Error(f'{self._Type} -> _Run_Scrollbar_Update -> {E}')
            return False

    def _Native_Scroll_Line(self):
        if not self._Textarea:
            return self._Clamp_Scroll_Line(self._Scroll_Y_Line)
        return self._Clamp_Scroll_Line(self._Textarea.FirstVisibleLine())

    def _On_Content_Size(self, Event=None):
        try:
            self._Update_Scrollbars()
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _On_Text_Size(self, Event=None):
        try:
            self._Schedule_Scrollbar_Update()
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _On_Text_Thumb_Track(self, Event=None):
        try:
            # Windows RichEdit needs its live tracking position committed so the native thumb repaints during drag.
            if self._Textarea is not None and Event is not None and Event.GetOrientation() == UI.VERTICAL:
                self._Textarea.SetScrollPos(UI.VERTICAL, int(Event.GetPosition()), True)
            if Event is not None:
                Event.Skip()
        except Exception:
            try:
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
                Zoom_Steps = _Wheel_Amount(self, Event, Key='Font')
                if Zoom_Steps:
                    Selection = self._Textarea.GetSelection()
                    if _Editor_Font_Zoom(self, Zoom_Steps) and self._Textarea.GetSelection() != Selection:
                        self._Textarea.SetSelection(*Selection)
                self._Schedule_Scrollbar_Update()
                return True
            Lines = max(1, int(Event.GetLinesPerAction()))
            Steps = _Wheel_Amount(self, Event, Scale=Lines)
            if Steps == 0:
                return True
            Current = self._Native_Scroll_Line()
            Target = self._Clamp_Scroll_Line(Current - Steps)
            if Target != Current:
                self._Scroll_To_Line(Target)
                return True
            Event.Skip()
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Mouse_Wheel -> {E}')
            return False

    def _On_Scroll_Y(self, Event=None):
        try:
            Position = 0
            try:
                Position = int(Event.GetPosition())
            except Exception:
                Position = 0
            self._Scroll_To_Line(Position)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Scroll_Y -> {E}')
            return False

    def _On_Scroll_X(self, Event=None):
        try:
            return True
        except Exception:
            return False

    def _Scroll_To_Line(self, Line):
        try:
            if self._Textarea is None:
                return False
            Current = self._Native_Scroll_Line()
            Line = self._Clamp_Scroll_Line(Line)
            if Line == Current:
                self._Scroll_Y_Line = Current
                return True
            self._Textarea.ScrollToLine(Line)
            self._Scroll_Y_Line = self._Native_Scroll_Line()
            self._Update_Scrollbars()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scroll_To_Line -> {E}')
            return False

    def _Apply_Value(self):
        try:
            if self._Textarea is None:
                return self
            Text = '' if self._Value is None else str(self._Value)
            if self._Textarea.GetValue() != Text:
                self._Input_Block = True
                self._Textarea.SetValue(Text)
                self._Input_Block = False
                self._Applied_Text_Style = None
                self._Apply_Style()
                self._Schedule_Scrollbar_Update()
            return self
        except Exception as E:
            self._Input_Block = False
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def _Push_Undo(self, Value):
        try:
            if self._History_Limit and len(self._Undo_Stack) >= int(self._History_Limit):
                self._Undo_Stack.pop(0)
            self._Undo_Stack.append(Value)
            self._Redo_Stack.clear()
            return True
        except Exception:
            return False

    def _Handle_Modified(self, Event=None):
        try:
            if self._Input_Block:
                try:
                    Event.Skip()
                except Exception:
                    pass
                return
            New_Value = self._Textarea.GetValue()
            Old_Value = self._Value
            if New_Value != Old_Value:
                if not self._History_Block:
                    self._Push_Undo(Old_Value)
                self._Value = New_Value
                if self._On_Change:
                    self._On_Change(SimpleNamespace(value=self._Value, old_value=Old_Value, sender=self))
                self._Schedule_Scrollbar_Update()
            try:
                Event.Skip()
            except Exception:
                pass
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Modified -> {E}')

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
            self._Textarea = None
            self._Scroll_X = None
            self._Scroll_Y = None
            self._Scroll_Update_Pending = False
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')
            return self

    def _Apply(self):
        try:
            self._Apply_Geometry()
            self._Apply_Style()
            self._Apply_Value()
            self._Update_Scrollbars()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply -> {E}')
            return self

    def Config(self, **Input):
        if 'Keyboard' in Input:
            from .X_Control_Values import Require_Control
            Require_Control('Text', {'Keyboard':Input['Keyboard']})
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
                    setattr(self, '_' + Each, Input[Each])
                    Run = True
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
                if self._On_Change and 'Value' not in Input:
                    self._On_Change()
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
            if self._Textarea is not None:
                self._Value = self._Textarea.GetValue()
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value):
        try:
            Old_Value = self._Value
            self._Value = '' if Value is None else str(Value)
            if self._Textarea is not None:
                self._Apply_Value()
            self._Update_Scrollbars()
            if Old_Value != self._Value and self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Value, old_value=Old_Value, sender=self))
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Export(self, Fire=True):
        try:
            Value = self.Get()
            if Fire and self._On_Export:
                self._On_Export(SimpleNamespace(value=Value, sender=self))
            return Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export -> {E}')

    def Import(self, Data):
        try:
            Value = self.Set(Data)
            if self._On_Import:
                self._On_Import(SimpleNamespace(value=Value, sender=self))
            return Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Import -> {E}')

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
