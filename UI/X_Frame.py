from .X_Platform import Toolkit as UI
from copy import deepcopy
import math
from .X_Base import Base_Widget, Draw_Panel, _Color, _Pixel, _Wheel_Amount, _Wheel_Rotation
from .X_Scrollbar import _Scrollbar

class Frame(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Border_Color': '#000000',
        'Border_Size': 0,
        'Border_Radius': 0,
        'Shadow_X': 0,
        'Shadow_Y': 0,
        'Shadow_Blur': 0,
        'Shadow_Spread': 0,
        'Shadow_Color': '#000000',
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
        'Hover_Background': False,
        'Hover_Border_Color': False,
        'Padding': 0,
        'Margin': 0,
        'Gap': 0,
        'Mode': 'Flow',
        'Classes': '',
        'Style': '',
        'Z_Index': None,
        'Direction': 'column',
        'Wrap': False,
        'Align_Items': None,
        'Justify_Content': None,
        'Scroll': False,
        'Scroll_X': False,
        'Scroll_Y': False,
        'Scrollbar_Color': False,
        'Scrollbar_Hover_Color': False,
        'Scrollbar_Track_Color': False,
    }

    def _Create_Widget(self, Parent):
        self._Viewport = None
        self._Scrollbar_X = None
        self._Scrollbar_Y = None
        self._Scrollbar_X_Visible = False
        self._Scrollbar_Y_Visible = False
        self._Scroll_Unit_X = 10
        self._Scroll_Unit_Y = 10
        self._Scroll_Range_X = 0
        self._Scroll_Range_Y = 0
        self._Scroll_Thumb_X = 0
        self._Scroll_Thumb_Y = 0
        self._Scroll_X_Pos = 0
        self._Scroll_Y_Pos = 0
        self._Scroll_Max_X = 0
        self._Scroll_Max_Y = 0
        if self._Scroll or self._Scroll_X or self._Scroll_Y:
            Widget = Draw_Panel(Parent, self)
            Style = UI.BORDER_NONE | UI.CLIP_CHILDREN
            Viewport = UI.Panel(Widget, style=Style)
            Body = UI.Panel(Viewport, style=UI.BORDER_NONE)
            Viewport.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
            Body.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
            if self._Scroll or self._Scroll_Y:
                self._Scrollbar_Y = _Scrollbar(Widget, self)
                self._Scrollbar_Y.Hide()
                self._Scrollbar_Y.Bind(UI.EVT_SCROLL, self._On_Scrollbar_Y)
            if self._Scroll_X:
                self._Scrollbar_X = _Scrollbar(Widget, self, Vertical=False)
                self._Scrollbar_X.Hide()
                self._Scrollbar_X.Bind(UI.EVT_SCROLL, self._On_Scrollbar_X)
            Viewport.Bind(UI.EVT_SIZE, self._On_Viewport_Size)
            Body.Bind(UI.EVT_SIZE, self._On_Body_Size)
            Widget.Bind(UI.EVT_SIZE, self._On_Widget_Size)
            Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
            Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
            Viewport.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
            Viewport.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
            Body.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
            Body.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
            self._Viewport = Viewport
            self._Body = Body
            self._Bind_Scroll_Wheel(Widget)
            self._Bind_Scroll_Wheel(Viewport)
            self._Bind_Scroll_Wheel(Body)
            return Widget
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
        self._Body = Widget
        return Widget

    def _On_Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self._Widget)
        Size = self._Widget.GetClientSize()
        Border = max(0, int(self._Number(self._Border_Size)))
        Radius = max(0, int(self._Number(self._Border_Radius)))
        Background = self._Get_Background()
        Parent_Background = self._Get_Parent_Background() if Radius > 0 else Background
        DC.SetBackground(UI.Brush(_Color(Parent_Background, '#ffffff')))
        DC.Clear()
        if self._Background not in [None, False, ''] or Border > 0:
            if Radius > 0:
                GC = UI.GraphicsContext.Create(DC)
                if GC is not None:
                    GC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
                    if Border > 0:
                        GC.SetPen(UI.Pen(_Color(self._Get_Border_Color(), '#000000'), Border))
                    else:
                        GC.SetPen(UI.TRANSPARENT_PEN)
                    Offset = Border / 2.0 if Border > 0 else 0.0
                    GC.DrawRoundedRectangle(Offset, Offset, max(0.0, float(Size.width) - Border), max(0.0, float(Size.height) - Border), Radius)
                else:
                    DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
                    DC.SetPen(UI.Pen(_Color(self._Get_Border_Color(), '#000000'), Border) if Border > 0 else UI.TRANSPARENT_PEN)
                    DC.DrawRoundedRectangle(0, 0, max(0, Size.width - 1), max(0, Size.height - 1), Radius)
            else:
                DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
                if Border > 0:
                    DC.SetPen(UI.Pen(_Color(self._Get_Border_Color(), '#000000'), Border))
                else:
                    DC.SetPen(UI.TRANSPARENT_PEN)
                DC.DrawRectangle(0, 0, max(0, Size.width), max(0, Size.height))

    def _Get_Background(self):
        try:
            Background = getattr(self, '_Hover_Paint_Background', False)
            if Background not in [None, False, '']:
                return _Color(Background, '#ffffff').GetAsString(UI.C2S_HTML_SYNTAX)
            return Base_Widget._Get_Background(self)
        except Exception:
            return Base_Widget._Get_Background(self)

    def _Get_Border_Color(self):
        try:
            Border_Color = getattr(self, '_Hover_Paint_Border_Color', False)
            if Border_Color not in [None, False, '']:
                return _Color(Border_Color, '#000000').GetAsString(UI.C2S_HTML_SYNTAX)
            return Base_Widget._Get_Border_Color(self)
        except Exception:
            return Base_Widget._Get_Border_Color(self)

    def _Hover_Refresh(self):
        try:
            if self._Widget_Alive():
                self._Widget.Refresh(False)
            return True
        except Exception:
            return False

    def _Scroll_Enabled(self):
        try:
            return bool(self._Scroll or self._Scroll_X or self._Scroll_Y)
        except Exception:
            return False

    def _Vertical_Scroll_Enabled(self):
        try:
            return bool(self._Scroll or self._Scroll_Y)
        except Exception:
            return False

    def _Horizontal_Scroll_Enabled(self):
        try:
            return bool(self._Scroll_X)
        except Exception:
            return False

    def _Bind_Scroll_Wheel(self, Widget):
        try:
            if Widget is None:
                return False
            Key = '_Native_Frame_Scroll_Wheel'
            if getattr(Widget, Key, None) == id(self):
                return True
            Widget.Bind(UI.EVT_MOUSEWHEEL, self._On_Mouse_Wheel)
            setattr(Widget, Key, id(self))
            return True
        except Exception:
            return False

    def _Scrollbar_Size(self):
        try:
            Width = UI.SystemSettings.GetMetric(UI.SYS_VSCROLL_X)
            Height = UI.SystemSettings.GetMetric(UI.SYS_HSCROLL_Y)
            return max(12, int(Width)), max(12, int(Height))
        except Exception:
            return 17, 17

    def _Apply_Scrollbar_Display(self, Show_X=False, Show_Y=False):
        try:
            Viewport = getattr(self, '_Viewport', None)
            if Viewport is None:
                return False
            Changed = bool(Show_X) != bool(self._Scrollbar_X_Visible) or bool(Show_Y) != bool(self._Scrollbar_Y_Visible)
            self._Scrollbar_X_Visible = bool(Show_X)
            self._Scrollbar_Y_Visible = bool(Show_Y)
            if self._Scrollbar_X is not None:
                self._Scrollbar_X.Show(bool(Show_X))
                if Show_X:
                    self._Scrollbar_X.Raise()
            if self._Scrollbar_Y is not None:
                self._Scrollbar_Y.Show(bool(Show_Y))
                if Show_Y:
                    self._Scrollbar_Y.Raise()
            if Changed:
                self._Layout_Body()
            return Changed
        except Exception:
            return False

    def _Content_Inset(self):
        try:
            Border = int(self._Number(self._Border_Size))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(math.ceil(Radius * (1 - (2 ** -0.5)))) if Radius > 0 else 0
            return max(0, Border + Corner)
        except Exception:
            return 0

    def _Layout_Body(self):
        try:
            if not (self._Scroll or self._Scroll_X or self._Scroll_Y):
                return self
            Viewport = getattr(self, '_Viewport', None)
            if self._Widget is None or self._Body is None or Viewport is None:
                return self
            Size = self._Widget.GetClientSize()
            Inset = self._Content_Inset()
            Scrollbar_Width, Scrollbar_Height = self._Scrollbar_Size()
            Width = max(1, Size.width - Inset * 2 - (Scrollbar_Width if self._Scrollbar_Y_Visible else 0))
            Height = max(1, Size.height - Inset * 2 - (Scrollbar_Height if self._Scrollbar_X_Visible else 0))
            Viewport.SetPosition((Inset, Inset))
            Viewport.SetSize((Width, Height))
            if self._Scrollbar_Y is not None:
                self._Scrollbar_Y.SetPosition((Inset + Width, Inset))
                self._Scrollbar_Y.SetSize((Scrollbar_Width, Height))
                self._Scrollbar_Y.Show(bool(self._Scrollbar_Y_Visible))
            if self._Scrollbar_X is not None:
                self._Scrollbar_X.SetPosition((Inset, Inset + Height))
                self._Scrollbar_X.SetSize((Width, Scrollbar_Height))
                self._Scrollbar_X.Show(bool(self._Scrollbar_X_Visible))
            Body_Size = self._Body.GetSize()
            Body_Width = max(Width, Body_Size.width)
            Body_Height = max(Height, Body_Size.height)
            self._Body.SetSize((Body_Width, Body_Height))
            self._Apply_Body_Position()
            Viewport.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
            self._Body.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
            Viewport.Show(bool(self._Display))
            self._Body.Show(bool(self._Display))
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Layout_Body -> {E}')
            return self

    def _On_Widget_Size(self, Event=None):
        try:
            self._Layout_Body()
            self._Refresh_Scroll_Size()
            if self._Widget_Alive():
                self._Widget.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _On_Viewport_Size(self, Event=None):
        try:
            for Child in list(self._Child_Widget):
                if getattr(Child, '_Mode', 'Flow') == 'Place' and hasattr(Child, '_Apply_Geometry'):
                    Child._Apply_Geometry()
            self._Refresh_Scroll_Size()
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _On_Body_Size(self, Event=None):
        try:
            for Child in list(self._Child_Widget):
                if getattr(Child, '_Mode', 'Flow') == 'Place' and hasattr(Child, '_Apply_Geometry'):
                    Child._Apply_Geometry()
            self._Refresh_Scroll_Size()
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _On_Scrollbar_X(self, Event=None):
        try:
            Viewport = getattr(self, '_Viewport', None)
            if Viewport is None:
                return False
            Position = 0
            try:
                Position = int(Event.GetPosition())
            except Exception:
                Position = 0
            self._Scroll_To(Position, None)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Scrollbar_X -> {E}')
            return False

    def _On_Scrollbar_Y(self, Event=None):
        try:
            Viewport = getattr(self, '_Viewport', None)
            if Viewport is None:
                return False
            Position = 0
            try:
                Position = int(Event.GetPosition())
            except Exception:
                Position = 0
            self._Scroll_To(None, Position)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Scrollbar_Y -> {E}')
            return False

    def _On_Mouse_Wheel(self, Event=None):
        try:
            Viewport = getattr(self, '_Viewport', None)
            if Viewport is None:
                return False
            Rotation = _Wheel_Rotation(Event, Horizontal=True)
            if Rotation == 0:
                return False
            Lines = 3
            Shift = False
            try:
                Lines = max(1, int(Event.GetLinesPerAction()))
            except Exception:
                Lines = 3
            try:
                Shift = bool(Event.ShiftDown()) or Event.GetWheelAxis() == UI.MOUSE_WHEEL_HORIZONTAL
            except Exception:
                Shift = False
            Steps = _Wheel_Amount(self, Event, Scale=max(24, Lines * 10), Horizontal=True)
            View_X = int(getattr(self, '_Scroll_X_Pos', 0))
            View_Y = int(getattr(self, '_Scroll_Y_Pos', 0))
            Max_X = max(0, int(getattr(self, '_Scroll_Max_X', 0)))
            Max_Y = max(0, int(getattr(self, '_Scroll_Max_Y', 0)))
            if Shift and Max_X > 0:
                View_X = max(0, min(Max_X, View_X - Steps))
            elif Event.GetWheelAxis() != UI.MOUSE_WHEEL_HORIZONTAL and Max_Y > 0:
                View_Y = max(0, min(Max_Y, View_Y - Steps))
            elif Max_X > 0:
                View_X = max(0, min(Max_X, View_X - Steps))
            else:
                if Event is not None:
                    Event.Skip()
                return False
            self._Scroll_To(View_X, View_Y)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Mouse_Wheel -> {E}')
            return False

    def _Scroll_To(self, X=None, Y=None):
        try:
            Viewport = getattr(self, '_Viewport', None)
            if Viewport is None:
                return False
            View_X = int(getattr(self, '_Scroll_X_Pos', 0))
            View_Y = int(getattr(self, '_Scroll_Y_Pos', 0))
            if X is None:
                X = View_X
            if Y is None:
                Y = View_Y
            Max_X = max(0, int(getattr(self, '_Scroll_Max_X', 0)))
            Max_Y = max(0, int(getattr(self, '_Scroll_Max_Y', 0)))
            X = max(0, min(Max_X, int(X))) if Max_X > 0 else 0
            Y = max(0, min(Max_Y, int(Y))) if Max_Y > 0 else 0
            self._Scroll_X_Pos = X
            self._Scroll_Y_Pos = Y
            self._Apply_Body_Position()
            self._Sync_Scrollbars()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scroll_To -> {E}')
            return False

    def _Apply_Body_Position(self):
        try:
            if self._Body is not None:
                self._Body.SetPosition((-int(getattr(self, '_Scroll_X_Pos', 0)), -int(getattr(self, '_Scroll_Y_Pos', 0))))
            return True
        except Exception:
            return False

    def _Sync_Scrollbars(self):
        try:
            Viewport = getattr(self, '_Viewport', None)
            if Viewport is None:
                return False
            View_X = int(getattr(self, '_Scroll_X_Pos', 0))
            View_Y = int(getattr(self, '_Scroll_Y_Pos', 0))
            Range_X = max(1, int(getattr(self, '_Scroll_Range_X', 0)))
            Range_Y = max(1, int(getattr(self, '_Scroll_Range_Y', 0)))
            Thumb_X = max(0, int(getattr(self, '_Scroll_Thumb_X', 0)))
            Thumb_Y = max(0, int(getattr(self, '_Scroll_Thumb_Y', 0)))
            if self._Scrollbar_X is not None:
                self._Scrollbar_X.SetScrollbar(View_X, max(0, Thumb_X), max(1, Range_X), max(0, Thumb_X), True)
            if self._Scrollbar_Y is not None:
                self._Scrollbar_Y.SetScrollbar(View_Y, max(0, Thumb_Y), max(1, Range_Y), max(0, Thumb_Y), True)
            return True
        except Exception:
            return False

    def _Viewport_Size(self):
        try:
            Viewport = getattr(self, '_Viewport', None)
            Width = 0
            Height = 0
            if Viewport is not None:
                Size = Viewport.GetClientSize()
                Width = Size.width
                Height = Size.height
            if (Width <= 1 or Height <= 1) and self._Widget is not None:
                Inset = self._Content_Inset()
                Size = self._Widget.GetClientSize()
                if Width <= 1:
                    Width = Size.width - Inset * 2
                if Height <= 1:
                    Height = Size.height - Inset * 2
            if Width <= 1:
                Width = self._Number(self._Width, 1)
            if Height <= 1:
                Height = self._Number(self._Height, 1)
            return max(1, int(Width)), max(1, int(Height))
        except Exception:
            return 1, 1

    def _Dimension_Pixel(self, Value, Base):
        try:
            if Value is None or Value is False or Value == '':
                return 0
            if isinstance(Value, str) and Value.strip().endswith('%'):
                return float(Value.strip()[:-1]) * float(Base) / 100.0
            return float(self._Number(Value))
        except Exception:
            return 0

    def _Child_Outer_Widget(self, Child):
        try:
            Widget = getattr(Child, '_Widget', None)
            if Widget is not None:
                return Widget
            if hasattr(Child, 'Widget') and callable(Child.Widget):
                return Child.Widget()
            return None
        except Exception:
            return None

    def _Child_Extent(self, Child, View_Width, View_Height):
        try:
            if not getattr(Child, '_Display', True):
                return [0, 0]
            Widget = self._Child_Outer_Widget(Child)
            if getattr(Child, '_Mode', 'Flow') == 'Place':
                Left = self._Dimension_Pixel(getattr(Child, '_Left', 0), View_Width)
                Top = self._Dimension_Pixel(getattr(Child, '_Top', 0), View_Height)
                Width_Value = getattr(Child, '_Width', None)
                Height_Value = getattr(Child, '_Height', None)
                Width = self._Dimension_Pixel(Width_Value, View_Width) if Width_Value not in [None, False, ''] else 0
                Height = self._Dimension_Pixel(Height_Value, View_Height) if Height_Value not in [None, False, ''] else 0
                if Width <= 0 and Widget is not None:
                    Size = Widget.GetSize()
                    Best = Widget.GetBestSize()
                    Width = max(Size.width, Best.width)
                if Height <= 0 and Widget is not None:
                    Size = Widget.GetSize()
                    Best = Widget.GetBestSize()
                    Height = max(Size.height, Best.height)
                return [Left + Width, Top + Height]
            if Widget is not None:
                Position = Widget.GetPosition()
                Size = Widget.GetSize()
                Best = Widget.GetBestSize()
                return [Position.x + max(Size.width, Best.width), Position.y + max(Size.height, Best.height)]
            return [0, 0]
        except Exception:
            return [0, 0]

    def _Refresh_Scroll_Size(self):
        try:
            if getattr(self, '_Refreshing_Scroll_Size', False):
                return self
            self._Refreshing_Scroll_Size = True
            Viewport = getattr(self, '_Viewport', None)
            if not (self._Scroll or self._Scroll_X or self._Scroll_Y) or self._Body is None or Viewport is None:
                self._Refreshing_Scroll_Size = False
                return self
            View_Width, View_Height = self._Viewport_Size()
            Padding = int(self._Number(self._Padding))
            Raw_Width = View_Width
            Raw_Height = View_Height
            for Child in list(self._Child_Widget):
                Right, Bottom = self._Child_Extent(Child, View_Width, View_Height)
                Raw_Width = max(Raw_Width, int(math.ceil(Right)) + Padding)
                Raw_Height = max(Raw_Height, int(math.ceil(Bottom)) + Padding)
            Show_X = bool(self._Scroll_X and Raw_Width > View_Width + 2)
            Show_Y = bool((self._Scroll or self._Scroll_Y) and Raw_Height > View_Height + 2)
            Changed = self._Apply_Scrollbar_Display(Show_X, Show_Y)
            if Changed:
                for Child in list(self._Child_Widget):
                    if getattr(Child, '_Mode', 'Flow') == 'Place' and hasattr(Child, '_Apply_Geometry'):
                        Child._Apply_Geometry()
                View_Width, View_Height = self._Viewport_Size()
                Raw_Width = View_Width
                Raw_Height = View_Height
                for Child in list(self._Child_Widget):
                    Right, Bottom = self._Child_Extent(Child, View_Width, View_Height)
                    Raw_Width = max(Raw_Width, int(math.ceil(Right)) + Padding)
                    Raw_Height = max(Raw_Height, int(math.ceil(Bottom)) + Padding)
                Show_X = bool(self._Scroll_X and Raw_Width > View_Width + 2)
                Show_Y = bool((self._Scroll or self._Scroll_Y) and Raw_Height > View_Height + 2)
            End_Padding_X = max(24, int(View_Width * 0.04)) if Show_X else 0
            End_Padding_Y = max(24, int(View_Height * 0.10)) if Show_Y else 0
            Needed_Width = Raw_Width + End_Padding_X if Show_X else View_Width
            Needed_Height = Raw_Height + End_Padding_Y if Show_Y else View_Height
            if not self._Scroll_X:
                Needed_Width = View_Width
            if not (self._Scroll or self._Scroll_Y):
                Needed_Height = View_Height
            Virtual = (max(1, int(Needed_Width)), max(1, int(Needed_Height)))
            Scroll_X = 10 if Show_X else 0
            Scroll_Y = 10 if Show_Y else 0
            Units_X = Virtual[0] if Show_X else 0
            Units_Y = Virtual[1] if Show_Y else 0
            Thumb_X = max(1, int(View_Width)) if Show_X else 0
            Thumb_Y = max(1, int(View_Height)) if Show_Y else 0
            Scroll_Width = max(View_Width, Units_X) if Show_X else View_Width
            Scroll_Height = max(View_Height, Units_Y) if Show_Y else View_Height
            self._Scroll_Unit_X = Scroll_X
            self._Scroll_Unit_Y = Scroll_Y
            self._Scroll_Range_X = Units_X
            self._Scroll_Range_Y = Units_Y
            self._Scroll_Thumb_X = Thumb_X
            self._Scroll_Thumb_Y = Thumb_Y
            self._Scroll_Max_X = max(0, Scroll_Width - View_Width)
            self._Scroll_Max_Y = max(0, Scroll_Height - View_Height)
            self._Body.SetSize((Scroll_Width, Scroll_Height))
            self._Scroll_To(self._Scroll_X_Pos if Show_X else 0, self._Scroll_Y_Pos if Show_Y else 0)
            self._Bind_Scroll_Wheel(self._Widget)
            self._Bind_Scroll_Wheel(Viewport)
            self._Bind_Scroll_Wheel(self._Body)
            for Child in list(self._Child_Widget):
                self._Bind_Scroll_Wheel(self._Child_Outer_Widget(Child))
            self._Refreshing_Scroll_Size = False
            return self
        except Exception as E:
            self._Refreshing_Scroll_Size = False
            self._GUI.Error(f'{self._Type} -> _Refresh_Scroll_Size -> {E}')
            return self

    def _Apply(self):
        Base_Widget._Apply(self)
        self._Layout_Body()
        self._Refresh_Scroll_Size()
        return self

    def Clear(self):
        try:
            for Child in list(self._Child_Widget):
                try:
                    Child.Delete()
                except Exception:
                    pass
            self._Child_Widget = []
            Target = self._Body if self._Body is not None else self._Widget
            for Child in list(Target.GetChildren()) if Target is not None else []:
                if Child is not self._Body:
                    Child.Destroy()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')

    def Scroll(self, Value=None, X=None, Y=None):
        try:
            if Value is not None:
                self._Scroll = Value
            if X is not None:
                self._Scroll_X = X
            if Y is not None:
                self._Scroll_Y = Y
            return {'Scroll': self._Scroll, 'Scroll_X': self._Scroll_X, 'Scroll_Y': self._Scroll_Y}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Scroll -> {E}')
            return {'Scroll': self._Scroll, 'Scroll_X': self._Scroll_X, 'Scroll_Y': self._Scroll_Y}

    def Widget(self):
        try:
            if self._Body is not None:
                return self._Body
            return self._Widget
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Widget -> {E}')

    def Body(self):
        try:
            if self._Body is not None:
                return self._Body
            return self._Widget
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Body -> {E}')

    def On_Hover_In(self, E=None):
        try:
            if self._Hover_Background not in [None, False, '']:
                self._Last_Background = Base_Widget._Get_Background(self)
                self._Hover_Paint_Background = self._Hover_Background
            if self._Hover_Border_Color not in [None, False, '']:
                self._Last_Border_Color = Base_Widget._Get_Border_Color(self)
                if int(self._Number(self._Border_Size)) > 0:
                    self._Hover_Paint_Border_Color = self._Hover_Border_Color
            self._Hover_Refresh()
        except Exception as Error:
            self._GUI.Error(f'{self._Type} -> On_Hover_In -> {Error}')

    def On_Hover_Out(self, E=None):
        try:
            if self._Last_Background:
                self._Hover_Paint_Background = False
                self._Last_Background = False
            if self._Last_Border_Color:
                if int(self._Number(self._Border_Size)) > 0:
                    self._Hover_Paint_Border_Color = False
                self._Last_Border_Color = False
            self._Hover_Refresh()
        except Exception as Error:
            self._GUI.Error(f'{self._Type} -> On_Hover_Out -> {Error}')

    def Colors(self, Background=None, Border_Color=None):
        try:
            if Background is not None:
                self._Background = Background
            if Border_Color is not None:
                self._Border_Color = Border_Color
            self._Apply()
            return [self._Background, self._Border_Color]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Colors -> {E}')

    def Pack(self, Classes=None, Style=None, Margin=None, Padding=None, Gap=None, Direction=None, Wrap=None):
        try:
            if Gap is not None:
                self._Gap = Gap
            if Direction is not None:
                self._Direction = Direction
            if Wrap is not None:
                self._Wrap = Wrap
            return super().Pack(Classes, Style, Margin, Padding)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Pack -> {E}')
            return self
