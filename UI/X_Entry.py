from types import SimpleNamespace
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Color_Text, _Font, _Text, _Apply_Surface_Compat
from .X_Custom import Event_Bind

class _Entry_Eye_Button(UI.Panel):

    def __init__(self, Parent, Owner):
        UI.Panel.__init__(self, Parent)
        self._Owner = Owner
        self._Hover = False
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.SetCursor(UI.Cursor(UI.CURSOR_HAND))
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_LEFT_DOWN, self._Click)
        self.Bind(UI.EVT_ENTER_WINDOW, self._Enter)
        self.Bind(UI.EVT_LEAVE_WINDOW, self._Leave)
        self.Bind(UI.EVT_SIZE, self._Size)

    def _Size(self, Event=None):
        self.Refresh()
        try:
            Event.Skip()
        except Exception:
            pass

    def _Enter(self, Event=None):
        self._Hover = True
        self.Refresh()
        try:
            Event.Skip()
        except Exception:
            pass

    def _Leave(self, Event=None):
        self._Hover = False
        self.Refresh()
        try:
            Event.Skip()
        except Exception:
            pass

    def _Click(self, Event=None):
        try:
            if not getattr(self._Owner, '_Disable', False):
                self._Owner.Secure_Toggle()
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._Owner._GUI.Error(f'{self._Owner._Type} -> _Entry_Eye_Button -> {E}')

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Owner = self._Owner
        Background = Owner._Current_Background()
        if self._Hover and not Owner._Disable and Owner._Hover_Background not in [None, False, '']:
            Background = _Color_Text(Owner._Hover_Background, Background)
        Foreground = Owner._Current_Foreground()
        DC.SetBackground(UI.Brush(_Color(Background, '#ffffff')))
        DC.Clear()
        Width = max(1, Size.width)
        Height = max(1, Size.height)
        Center_X = Width / 2
        Center_Y = Height / 2
        Eye_Width = max(10, int(Width * 0.56))
        Eye_Height = max(6, int(Height * 0.32))
        Left = int(Center_X - Eye_Width / 2)
        Top = int(Center_Y - Eye_Height / 2)
        Pen_Size = max(1, int(min(Width, Height) / 14))
        DC.SetPen(UI.Pen(_Color(Foreground, '#000000'), Pen_Size))
        DC.SetBrush(UI.TRANSPARENT_BRUSH)
        DC.DrawEllipse(Left, Top, Eye_Width, Eye_Height)
        Radius = max(2, int(min(Eye_Width, Eye_Height) * 0.22))
        DC.SetBrush(UI.Brush(_Color(Foreground, '#000000')))
        DC.DrawCircle(int(Center_X), int(Center_Y), Radius)
        if Owner._Password_Visible:
            DC.SetPen(UI.Pen(_Color(Foreground, '#000000'), Pen_Size + 1))
            DC.DrawLine(Left - 1, Top + Eye_Height + 2, Left + Eye_Width + 1, Top - 2)

class Entry(Base_Widget):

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
        'Height': 40,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Font_Size': 12,
        'Font_Weight': 'normal',
        'Font_Family': 'Helvetica',
        'Disable': False,
        'Placeholder': '',
        'Placeholder_Color': False,
        'Value': '',
        'Align': 'center',
        'Secure': False,
        'Keyboard': 'Off',
        'Disable_Background': '#d0d3d4',
        'Disable_Foreground': '#7b7d7d',
        'Select_Background': '#000000',
        'Select_Foreground': '#ffffff',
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
        super().__init__(Main, *args, **kwargs)
        self._Frame = None
        self._Input = None
        self._Eye_Button = None
        self._Input_Block = False
        self._Password_Visible = False
        self._Flat_Entry = UI.Platform == 'x11'
        self._Input_Focused = False
        self._Input_Layout_Pending = False

    def _Handle_Input_Focus(self, Event):
        self._Input_Focused = Event.GetEventType() == UI.wxEVT_SET_FOCUS
        if self._Frame is not None:
            self._Frame.Refresh(False)
        Event.Skip()

    def _Get_Border_Color(self):
        if self._Flat_Entry and self._Input_Focused and not self._Disable:
            return self._Current_Foreground()
        return Base_Widget._Get_Border_Color(self)

    def _Draw_Content(self, DC, Size):
        if self._Flat_Entry and self._Input_Focused and not self._Disable and not self._Number(self._Border_Size):
            DC.SetPen(UI.Pen(_Color(self._Current_Foreground()), 1))
            DC.SetBrush(UI.TRANSPARENT_BRUSH)
            DC.DrawRoundedRectangle(0, 0, max(0, Size.width - 1), max(0, Size.height - 1), max(0, int(self._Number(self._Border_Radius))))

    def _Current_Background(self):
        try:
            if self._Disable:
                return _Color_Text(self._Disable_Background, '#d0d3d4')
            if self._Background in [None, False, '', 'transparent', 'transparency']:
                return '#ffffff'
            return _Color_Text(self._Background, '#ffffff')
        except Exception:
            return '#ffffff'

    def _Current_Foreground(self):
        try:
            if self._Disable:
                return _Color_Text(self._Disable_Foreground, '#7b7d7d')
            return _Color_Text(self._Foreground, '#000000')
        except Exception:
            return '#000000'

    def _Get_Background(self):
        return self._Current_Background()

    def _Get_Foreground(self):
        return self._Current_Foreground()

    def _Get_Placeholder_Color(self):
        try:
            if self._Placeholder_Color not in [None, False, '']:
                return _Color_Text(self._Placeholder_Color, '#7b7d7d')
            return _Color_Text(self._Disable_Foreground if self._Disable else '#7b7d7d', '#7b7d7d')
        except Exception:
            return '#7b7d7d'

    def _Create_Widget(self, Parent):
        Frame = Draw_Panel(Parent, self)
        _Apply_Surface_Compat(Frame)
        self._Frame = Frame
        self._Create_Input()
        self._Eye_Button = _Entry_Eye_Button(Frame, self)
        _Apply_Surface_Compat(self._Eye_Button)
        Frame.Bind(UI.EVT_SIZE, self._Handle_Frame_Size)
        Frame.Bind(UI.EVT_LEFT_DOWN, self._Handle_Frame_Click)
        return Frame

    def _Handle_Frame_Click(self, Event):
        self._Focus_Input()
        Event.Skip()

    def _Handle_Frame_Size(self, Event):
        self._Apply_Input_Geometry()
        self._Queue_Input_Layout()
        Event.Skip()

    def _Queue_Input_Layout(self):
        # Windows can finish moving ancestors after their child size handlers return.
        if UI.Platform == 'win32' and not self._Input_Layout_Pending:
            self._Input_Layout_Pending = True
            UI.CallAfter(self._Settle_Input_Layout)

    def _Settle_Input_Layout(self):
        self._Input_Layout_Pending = False
        if self._Widget_Alive() and self._Input is not None:
            self._Apply_Input_Geometry()

    def _Input_Target(self):
        return self._Input

    def _Style_Value(self):
        try:
            Style = UI.TE_PROCESS_ENTER | UI.BORDER_NONE
            Style = Style | self._Align_Value()
            if self._Secure and not self._Password_Visible:
                Style = Style | UI.TE_PASSWORD
            return Style
        except Exception:
            return UI.TE_PROCESS_ENTER | UI.BORDER_NONE

    def _Create_Input(self):
        try:
            if self._Frame is None:
                return None
            self._Input = UI.TextCtrl(self._Frame, value=_Text(self._Value), style=self._Style_Value())
            self._Input_Focused = False
            _Apply_Surface_Compat(self._Input)
            self._Input.Bind(UI.EVT_TEXT, self._Handle_Change)
            from .X_Keyboard import Track_Editor
            Track_Editor(self,self._Input)
            self._Input.Bind(UI.EVT_KILL_FOCUS, self._Handle_Change)
            if self._Flat_Entry:
                self._Input.Bind(UI.EVT_SET_FOCUS, self._Handle_Input_Focus)
                self._Input.Bind(UI.EVT_KILL_FOCUS, self._Handle_Input_Focus)
            if self._Bind_Input:
                Event_Bind(self._Input, **self._Bind_Input)
            return self._Input
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Create_Input -> {E}')
            return None

    def Open_Keyboard(self, Numeric=None, Left=None, Top=None):
        """Open a keyboard explicitly, even when automatic opening is off."""
        if self._Widget_Alive():
            return self._GUI.Keyboard(self,self._Keyboard=="Numeric" if Numeric is None else Numeric,Left,Top)

    def _Recreate_Input(self):
        try:
            Value = self.Get()
            Focus = self._Input is not None and self._Input.HasFocus()
            Position = None
            try:
                Position = self._Input.GetInsertionPoint()
            except Exception:
                Position = None
            if self._Input is not None:
                self._Input.Destroy()
                self._Input = None
            self._Value = Value
            self._Create_Input()
            self._Apply()
            if Position is not None and self._Input is not None:
                try:
                    self._Input.SetInsertionPoint(min(int(Position), len(self._Value)))
                except Exception:
                    pass
            if Focus and self._Input is not None:
                self._Input.SetFocus()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Recreate_Input -> {E}')
            return self

    def _Align_Value(self):
        try:
            Text = str(self._Align).strip().lower()
            if Text in ['left', 'w', 'west']:
                return UI.TE_LEFT
            if Text in ['right', 'e', 'east']:
                return UI.TE_RIGHT
            return UI.TE_CENTER
        except Exception:
            return UI.TE_CENTER

    def _Apply(self):
        try:
            self._Apply_Style()
            self._Apply_Geometry()
            self._Apply_Value()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply -> {E}')
            return self

    def _Apply_Style(self):
        try:
            if not self._Widget_Alive():
                return self
            self._Widget.Enable(True)
            self._Apply_Z_Order()
            self._Widget.Refresh(False)
            if self._Input is None:
                return self
            Background = self._Current_Background()
            Foreground = self._Current_Foreground()
            Background_Color = _Color(Background, '#ffffff')
            Foreground_Color = _Color(Foreground, '#000000')
            try:
                self._Input.SetOwnBackgroundColour(Background_Color)
            except Exception:
                pass
            try:
                self._Input.SetOwnForegroundColour(Foreground_Color)
            except Exception:
                pass
            self._Input.SetBackgroundColour(Background_Color)
            self._Input.SetForegroundColour(Foreground_Color)
            self._Input.SetFont(_Font(self._GUI.Font_Size_Value(self._Font_Size), self._GUI.Font_Weight_Value(self._Font_Weight), self._GUI.Font_Family_Value(self._Font_Family)))
            try:
                self._Input.SetHint(str(self._Placeholder or ''))
                self._Input.SetHintColour(self._Get_Placeholder_Color())
            except Exception:
                pass
            self._Input.Enable(True)
            try:
                self._Input.SetEditable(not bool(self._Disable))
            except Exception:
                pass
            if self._Eye_Button is not None:
                self._Eye_Button.Enable(True)
                self._Eye_Button.SetCursor(UI.Cursor(UI.CURSOR_ARROW if self._Disable else UI.CURSOR_HAND))
                self._Eye_Button.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def _Apply_Geometry(self):
        try:
            Base_Widget._Apply_Geometry(self)
            self._Apply_Input_Geometry()
            self._Queue_Input_Layout()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Geometry -> {E}')
            return self

    def _Apply_Input_Geometry(self):
        try:
            if self._Input is not None and self._Frame is not None:
                Size = self._Frame.GetClientSize()
                Border = int(self._Number(self._Border_Size))
                Radius = int(self._Number(self._Border_Radius))
                Padding = int(self._Number(self._Padding))
                Corner_Inset = int(round(max(0, Radius) * 0.2929))
                Inset = max(2, Border + Padding + Corner_Inset)
                if Size.height > 0:
                    Inset = min(Inset, max(2, int(Size.height / 4)))
                Button_Width = 0
                Gap = 0
                if self._Secure and self._Eye_Button is not None:
                    Button_Width = max(24, min(52, max(24, Size.height - Inset * 2)))
                    Gap = max(2, int(Inset / 2))
                Input_Width = max(1, Size.width - Inset * 2 - Button_Width - Gap)
                Available_Height = max(1, Size.height - Inset * 2)
                try:
                    Best_Height = max(1, int(self._Input.GetBestSize().height))
                except Exception:
                    Best_Height = max(1, int(self._GUI.Font_Size_Value(self._Font_Size) * 1.6))
                Input_Height = Available_Height if self._Flat_Entry else max(1, min(Available_Height, Best_Height))
                Input_Top = Inset + max(0, int((Available_Height - Input_Height) / 2))
                # Apply one complete child rectangle while native parent moves are pending.
                self._Input.SetSize(Inset, Input_Top, Input_Width, Input_Height)
                if self._Eye_Button is not None:
                    if self._Secure:
                        self._Eye_Button.Show(True)
                        self._Eye_Button.SetSize(Size.width - Inset - Button_Width, Inset, Button_Width, Available_Height)
                        self._Eye_Button.Raise()
                    else:
                        self._Eye_Button.Show(False)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Input_Geometry -> {E}')
            return self

    def _Apply_Value(self):
        try:
            if self._Input is None:
                return self
            Text = '' if self._Value is None else str(self._Value)
            if self._Input.GetValue() != Text:
                self._Input_Block = True
                self._Input.SetValue(Text)
                self._Input_Block = False
            return self
        except Exception as E:
            self._Input_Block = False
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def _Handle_Change(self, Event=None):
        try:
            if self._Input_Block:
                try:
                    Event.Skip()
                except Exception:
                    pass
                return
            Old_Value = self._Value
            if self._Input is None:
                return
            self._Value = self._Input.GetValue()
            if Old_Value != self._Value and self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Value, old_value=Old_Value, sender=self))
            try:
                Event.Skip()
            except Exception:
                pass
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Change -> {E}')

    def _Toggle_Secure_Visible(self):
        try:
            self._Password_Visible = not self._Password_Visible
            self._Recreate_Input()
            self.Focus()
            return self._Password_Visible
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Toggle_Secure_Visible -> {E}')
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
                Target.SetInsertionPointEnd()
            except Exception:
                pass
            try:
                self._GUI.Focus_Set(self, self._Type)
            except Exception:
                pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Focus_Input -> {E}')
            return False

    def Focus(self):
        return self._Focus_Input()

    def Delete(self):
        try:
            Result = super().Delete()
            self._Frame = None
            self._Input = None
            self._Eye_Button = None
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')
            return self

    def Config(self, **Input):
        if 'Keyboard' in Input:
            from .X_Control_Values import Require_Control
            Require_Control('Entry', {'Keyboard':Input['Keyboard']})
        try:
            Old_Secure = getattr(self, '_Secure', False)
            Old_Visible = getattr(self, '_Password_Visible', False)
            Old_Align = getattr(self, '_Align', None)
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
                if self._Input is not None and (Old_Secure != self._Secure or Old_Visible != self._Password_Visible or Old_Align != self._Align):
                    self._Recreate_Input()
                else:
                    self._Apply()
                if self._On_Change and 'Value' not in Input:
                    self._On_Change()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self

    def Font(self, Size=None, Weight=None, Family=None, Align=None):
        try:
            Old_Align = getattr(self, '_Align', None)
            if Size is not None:
                self._Font_Size = Size
            if Weight is not None:
                self._Font_Weight = Weight
            if Family is not None:
                self._Font_Family = Family
            if Align is not None:
                self._Align = Align
            if self._Input is not None and Align is not None and Old_Align != self._Align:
                self._Recreate_Input()
            else:
                self._Apply()
            return [self._Font_Size, self._Font_Weight, self._Font_Family, self._Align]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Font -> {E}')
            return [getattr(self, '_Font_Size', None), getattr(self, '_Font_Weight', None), getattr(self, '_Font_Family', None), getattr(self, '_Align', None)]

    def Clear(self):
        return self.Set('')

    def Get(self):
        try:
            if self._Input is not None:
                self._Value = self._Input.GetValue()
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')
            return self._Value

    def Set(self, Value):
        try:
            Old_Value = self._Value
            self._Value = '' if Value is None else str(Value)
            if self._Input is not None:
                self._Apply_Value()
            if Old_Value != self._Value and self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Value, old_value=Old_Value, sender=self))
            return self._Value
        except Exception as E:
            self._Input_Block = False
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return self._Value

    def Secure_Show(self, Value=True):
        try:
            self._Password_Visible = bool(Value)
            self._Recreate_Input()
            return self._Password_Visible
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Secure_Show -> {E}')
            return False

    def Secure_Hide(self):
        return self.Secure_Show(False)

    def Secure_Toggle(self):
        return self._Toggle_Secure_Visible()

    def Bind(self, **Input):
        try:
            for Name in ['On_Show', 'On_Hide', 'On_Change', 'On_Animate']:
                if Name in Input:
                    setattr(self, '_' + Name, Input[Name])
                    del Input[Name]
            self._Bind_Input.update(Input)
            if self._Input is not None and len(Input) > 0:
                Event_Bind(self._Input, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')
