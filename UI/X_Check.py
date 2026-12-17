from types import SimpleNamespace
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color

class Check(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Foreground': '#000000',
        'Border_Color': '#000000',
        'Border_Size': 2,
        'Border_Radius': 4,
        'Display': True,
        'Left': None,
        'Top': None,
        'Right': None,
        'Bottom': None,
        'Width': None,
        'Height': None,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Text': '',
        'Check': False,
        'Checked_Background': False,
        'Checked_Foreground': False,
        'Checked_Border_Color': False,
        'Checked_Hover_Background': False,
        'Disable': False,
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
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
    }

    def _Dimension_Value(self, Value, Total):
        try:
            if Value in [None, False, '']:
                return None
            return self._Place_Value(Value, Total, 0)
        except Exception:
            return None

    def _Box_Size(self):
        try:
            Parent_Width, Parent_Height = self._Parent_Size()
            Width_Value = self._Dimension_Value(self._Width, Parent_Width)
            Height_Value = self._Dimension_Value(self._Height, Parent_Height)
            if Width_Value and Height_Value:
                return max(4, min(int(Width_Value), int(Height_Value)))
            if Width_Value:
                return max(4, int(Width_Value))
            if Height_Value:
                return max(4, int(Height_Value))
            return 22
        except Exception:
            return 22

    def _Current_Box(self):
        try:
            Parent_Width, Parent_Height = self._Parent_Size()
            Size = self._Box_Size()
            Left = self._Place_Value(self._Left, Parent_Width, 0)
            Top = self._Place_Value(self._Top, Parent_Height, 0)
            if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
                Left = Parent_Width - self._Place_Value(self._Right, Parent_Width, 0) - Size
            if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
                Top = Parent_Height - self._Place_Value(self._Bottom, Parent_Height, 0) - Size
            return {'Left': Left, 'Top': Top, 'Width': max(1, Size), 'Height': max(1, Size)}
        except Exception:
            return {'Left': 0, 'Top': 0, 'Width': 22, 'Height': 22}

    def _Apply_Geometry(self):
        try:
            if self._Widget is None:
                return self
            Parent = self._Get_Parent()
            Box = self._Current_Box()
            if self._Mode == 'Place' or self._Left is not None or self._Top is not None or self._Right is not None or self._Bottom is not None:
                Sizer = self._Widget.GetContainingSizer()
                if Sizer is not None:
                    Sizer.Detach(self._Widget)
                    try:
                        Parent.Layout()
                    except Exception:
                        pass
                self._Widget.SetPosition((Box['Left'], Box['Top']))
                self._Widget.SetSize((Box['Width'], Box['Height']))
            else:
                Sizer = Parent.GetSizer()
                if Sizer is None:
                    Sizer = UI.BoxSizer(UI.VERTICAL)
                    Parent.SetSizer(Sizer)
                if self._Widget.GetContainingSizer() is None:
                    Sizer.Add(self._Widget, 0, UI.ALL, int(self._Number(self._Margin)))
                self._Widget.SetMinSize((Box['Width'], Box['Height']))
                self._Widget.SetSize((Box['Width'], Box['Height']))
                Parent.Layout()
            self._Widget.Show(bool(self._Display))
            self._Notify_Parent_Box()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Geometry -> {E}')
            return self

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Command)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self._Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self._Hover_Out)
        return Widget

    def _Apply_Style(self):
        try:
            if self._Widget is None:
                return self
            self._Widget.Enable(not bool(self._Disable))
            try:
                self._Widget.SetCursor(UI.Cursor(UI.CURSOR_ARROW if self._Disable else UI.CURSOR_HAND))
            except Exception:
                pass
            self._Widget.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def _Get_Checked_Background(self):
        try:
            if self._Checked_Background in [None, False, '']:
                return self._Get_Border_Color()
            from .X_Base import _Color_Text
            return _Color_Text(self._Checked_Background, self._Get_Border_Color())
        except Exception:
            return self._Get_Border_Color()

    def _Get_Checked_Foreground(self):
        try:
            if self._Checked_Foreground in [None, False, '']:
                return '#ffffff'
            from .X_Base import _Color_Text
            return _Color_Text(self._Checked_Foreground, '#ffffff')
        except Exception:
            return '#ffffff'

    def _Get_Checked_Border_Color(self):
        try:
            if self._Checked_Border_Color in [None, False, '']:
                return self._Get_Border_Color()
            from .X_Base import _Color_Text
            return _Color_Text(self._Checked_Border_Color, self._Get_Border_Color())
        except Exception:
            return self._Get_Border_Color()

    def _Get_Hover_Background(self):
        try:
            if self._Hover_Background in [None, False, '']:
                return self._Get_Background()
            from .X_Base import _Color_Text
            return _Color_Text(self._Hover_Background, self._Get_Background())
        except Exception:
            return self._Get_Background()

    def _Get_Checked_Hover_Background(self):
        try:
            if self._Checked_Hover_Background in [None, False, '']:
                return self._Get_Checked_Background()
            from .X_Base import _Color_Text
            return _Color_Text(self._Checked_Hover_Background, self._Get_Checked_Background())
        except Exception:
            return self._Get_Checked_Background()

    def _Current_Background(self):
        try:
            if bool(self._Check):
                if getattr(self, '_Hover', False) and not self._Disable:
                    return self._Get_Checked_Hover_Background()
                return self._Get_Checked_Background()
            if getattr(self, '_Hover', False) and not self._Disable:
                return self._Get_Hover_Background()
            return self._Get_Background()
        except Exception:
            return self._Get_Background()

    def _Current_Border_Color(self):
        try:
            if bool(self._Check):
                return self._Get_Checked_Border_Color()
            return self._Get_Border_Color()
        except Exception:
            return self._Get_Border_Color()

    def _Hover_In(self, Event=None):
        try:
            if not self._Disable:
                self._Hover = True
                self._Apply()
            if Event is not None:
                Event.Skip()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Hover_In -> {E}')
            return self

    def _Hover_Out(self, Event=None):
        try:
            self._Hover = False
            self._Apply()
            if Event is not None:
                Event.Skip()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Hover_Out -> {E}')
            return self

    def _Draw_Content(self, DC, Size):
        try:
            Size_Value = max(4, min(int(Size.width), int(Size.height)))
            X = int((Size.width - Size_Value) / 2)
            Y = int((Size.height - Size_Value) / 2)
            Border_Size = max(1, int(self._Number(self._Border_Size)))
            Radius_Value = int(self._Number(self._Border_Radius))
            Radius = min(Radius_Value, int(Size_Value / 2)) if Radius_Value > 0 else 0
            Background = self._Current_Background()
            Border_Color = self._Current_Border_Color()
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
                GC.SetPen(UI.Pen(_Color(Border_Color, '#000000'), Border_Size))
                Offset = Border_Size / 2.0
                GC.DrawRoundedRectangle(X + Offset, Y + Offset, max(0.0, float(Size_Value) - Border_Size), max(0.0, float(Size_Value) - Border_Size), Radius)
            else:
                DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
                DC.SetPen(UI.Pen(_Color(Border_Color, '#000000'), Border_Size))
                DC.DrawRoundedRectangle(X, Y, max(0, Size_Value - 1), max(0, Size_Value - 1), Radius)
            if self._Check:
                Foreground = self._Get_Checked_Foreground()
                Pen_Size = max(2, int(Size_Value / 6))
                DC.SetPen(UI.Pen(_Color(Foreground, '#ffffff'), Pen_Size, UI.PENSTYLE_SOLID))
                DC.DrawLine(X + int(Size_Value * 0.22), Y + int(Size_Value * 0.52), X + int(Size_Value * 0.42), Y + int(Size_Value * 0.72))
                DC.DrawLine(X + int(Size_Value * 0.42), Y + int(Size_Value * 0.72), X + int(Size_Value * 0.78), Y + int(Size_Value * 0.28))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Command(self, Event=None):
        try:
            if self._Disable:
                return self._Check
            self._Check = not bool(self._Check)
            self._Apply()
            if self._On_Change:
                Callback = self._On_Change
                Value = self._Check
                if Event is None:
                    self._Run_On_Change(Callback, Value)
                else:
                    UI.CallAfter(self._Run_On_Change, Callback, Value)
            if Event is not None:
                Event.Skip()
            return self._Check
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Command -> {E}')
            return self._Check

    def _Run_On_Change(self, Callback, Value):
        # Run deferred click callbacks after the native mouse event has finished.
        try:
            Callback(SimpleNamespace(value=Value, sender=self))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Run_On_Change -> {E}')
            return False

    def Toggle(self):
        try:
            self._Check = not self._Check
            self._Apply()
            if self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Check, sender=self))
            return self._Check
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Toggle -> {E}')
            return self._Check

    def Get(self):
        try:
            return self._Check
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')
            return False

    def Set(self, Check):
        try:
            self._Check = bool(Check)
            self._Apply()
            return self._Check
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return self._Check

    def Text(self, Value=None):
        try:
            if Value is not None:
                self._Text = Value
                self._Apply()
            return self._Text
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Text -> {E}')
            return self._Text

    def Config(self, **Input):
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
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if 'On_Change' in Input:
                self._On_Change = Input['On_Change']
                del Input['On_Change']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            self._Bind_Input.update(Input)
            if self._Widget is not None and len(Input) > 0:
                from .X_Custom import Event_Bind
                Event_Bind(self._Widget, **Input)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')
            return self
