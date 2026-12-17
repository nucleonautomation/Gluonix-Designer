import ctypes
from copy import deepcopy
import math
import sys
import time
from .X_Platform import Toolkit as UI, Base as _Base
from .X_Base import _Color
from .X_Custom import Event_Bind
from .X_GUI import GUI

class _Popup_Panel(UI.Panel):

    def __init__(self, Parent, Popup):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE | UI.CLIP_CHILDREN)
        self._Popup = Popup
        try:
            self.SetDoubleBuffered(True)
        except Exception:
            pass
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)
        self.Bind(UI.EVT_ERASE_BACKGROUND, lambda Event: None)

    def _Size(self, Event=None):
        self.Refresh(False)
        try:
            Event.Skip()
        except Exception:
            pass

    def _Paint(self, Event=None):
        try:
            DC = UI.AutoBufferedPaintDC(self)
            DC.SetBackground(UI.Brush(_Color(self._Popup._Get_Background(), '#ffffff')))
            DC.Clear()
        except Exception:
            pass

class _Popup_Handle(UI.Panel):

    def __init__(self, Parent, Popup, Label=''):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE | UI.CLIP_CHILDREN)
        self._Popup = Popup
        self._Label = str(Label)
        try:
            self.SetDoubleBuffered(True)
        except Exception:
            pass
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)
        self.Bind(UI.EVT_ERASE_BACKGROUND, lambda Event: None)

    def SetLabel(self, Label):
        self._Label = str(Label)
        self.Refresh(False)

    def GetLabel(self):
        return self._Label

    def _Size(self, Event=None):
        self.Refresh(False)
        try:
            Event.Skip()
        except Exception:
            pass

    def _Default_Mark(self):
        try:
            Text = str(self._Label)
            return len(Text) == 1 and ord(Text) == 10021
        except Exception:
            return False

    def _Draw_Default_Mark(self, DC, Size):
        try:
            Width = max(1, int(Size.width))
            Height = max(1, int(Size.height))
            Base = max(8, min(Width, Height))
            Center_X = int(Width / 2)
            Center_Y = int(Height / 2)
            Radius = max(6, int(Base * 0.42))
            Inner = max(1, int(Base * 0.08))
            Pen_Size = max(2, int(Base * 0.11))
            DC.SetPen(UI.Pen(self.GetForegroundColour(), Pen_Size))
            for Angle in [0, 90, 180, 270]:
                Radians = math.radians(Angle)
                Start_X = int(round(Center_X + math.cos(Radians) * Inner))
                Start_Y = int(round(Center_Y + math.sin(Radians) * Inner))
                End_X = int(round(Center_X + math.cos(Radians) * Radius))
                End_Y = int(round(Center_Y + math.sin(Radians) * Radius))
                DC.DrawLine(Start_X, Start_Y, End_X, End_Y)
            Dot = max(2, int(Base * 0.13))
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(self.GetForegroundColour()))
            DC.DrawEllipse(int(Center_X - Dot / 2), int(Center_Y - Dot / 2), Dot, Dot)
            return True
        except Exception:
            return False

    def _Paint(self, Event=None):
        try:
            DC = UI.AutoBufferedPaintDC(self)
            DC.SetBackground(UI.Brush(self.GetBackgroundColour()))
            DC.Clear()
            DC.SetFont(self.GetFont())
            DC.SetTextForeground(self.GetForegroundColour())
            Size = self.GetClientSize()
            if self._Default_Mark() and self._Draw_Default_Mark(DC, Size):
                return
            Text = str(self._Label)
            Width, Height = DC.GetTextExtent(Text)
            X = max(0, int((Size.width - Width) / 2))
            Y = max(0, int((Size.height - Height) / 2))
            DC.DrawText(Text, X, Y)
        except Exception:
            pass

class _Popup_Overlay(UI.Panel):

    def __init__(self, Parent, Popup):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE | UI.CLIP_CHILDREN)
        self._Popup = Popup
        try:
            self.SetDoubleBuffered(True)
        except Exception:
            pass
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)
        self.Bind(UI.EVT_ERASE_BACKGROUND, lambda Event: None)

    def _Size(self, Event=None):
        self.Refresh(False)
        try:
            Event.Skip()
        except Exception:
            pass

    def _Paint(self, Event=None):
        try:
            DC = UI.AutoBufferedPaintDC(self)
            DC.SetBackground(UI.Brush(_Color(self._Popup._Overlay_Background(), '#000000')))
            DC.Clear()
        except Exception:
            pass

class _Popup_Window(UI.Frame):

    def __init__(self, Parent, Popup):
        Flags = UI.FRAME_NO_TASKBAR | UI.BORDER_NONE | UI.CLIP_CHILDREN
        try:
            Flags = Flags | UI.FRAME_FLOAT_ON_PARENT
        except Exception:
            pass
        UI.Frame.__init__(self, Parent, title='', style=Flags)
        self._Popup = Popup
        try:
            self.SetDoubleBuffered(True)
        except Exception:
            pass
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)
        self.Bind(UI.EVT_SHOW, self._Size)
        self.Bind(UI.EVT_WINDOW_DESTROY, self._Destroyed)
        self.Bind(UI.EVT_ERASE_BACKGROUND, lambda Event: None)

    def _Size(self, Event=None):
        self.Refresh(False)
        self._Popup._Queue_Layout()
        try:
            Event.Skip()
        except Exception:
            pass

    def _Destroyed(self, Event):
        if Event.GetEventObject() is self:
            self._Popup._Cancel_Layout()
        Event.Skip()

    def _Paint(self, Event=None):
        try:
            Popup = self._Popup
            DC = UI.AutoBufferedPaintDC(self)
            Size = self.GetClientSize()
            Background = Popup._Get_Background()
            Border_Color = Popup._Get_Border_Color()
            Border_Size = max(0, Popup._Pixel_Value(Popup._Border_Size, min(max(1, Size.width), max(1, Size.height)), 0))
            DC.SetBackground(UI.Brush(_Color(Border_Color if Border_Size > 0 else Background, '#ffffff')))
            DC.Clear()
            if Border_Size > 0:
                DC.SetBrush(UI.Brush(_Color(Border_Color, '#000000')))
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.DrawRectangle(0, 0, max(0, Size.width), max(0, Size.height))
            DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.DrawRectangle(Border_Size, Border_Size, max(0, Size.width - Border_Size * 2), max(0, Size.height - Border_Size * 2))
        except Exception:
            pass

class Popup:

    _Instance = []

    def __init__(self, Main=False, **kwargs):
        self._GUI = GUI._Instance
        if self._GUI is None:
            self._GUI = GUI()
        self._Type = 'Popup'
        self._Config = {
            'Name': False,
            'Background': False,
            'Foreground': '#000000',
            'Border_Color': '#000000',
            'Border_Size': 1,
            'Width': 420,
            'Height': 220,
            'Left': 240,
            'Top': 160,
            'Animate_Left': 0,
            'Animate_Top': 0,
            'Animate_Width': 0,
            'Animate_Height': 0,
            'Animate_Time': 1.0,
            'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
            'Display': False,
            'Draggable': True,
            'Padding': 12,
            'Gap': 10,
            'Z_Index': 3000,
            'Shadow_X': 0,
            'Shadow_Y': 12,
            'Shadow_Blur': 30,
            'Shadow_Spread': 0,
            'Shadow_Color': '#000000',
            'Handle_Foreground': '#666666',
            'Handle_Size': 18,
            'Handle_Mark': '✥',
            'Handle_Left': 8,
            'Handle_Top': 6,
            'Handle_Position': 'NW',
            'Handle_Display': True,
            'Modal': False,
            'Modal_Blur': 6,
            'Modal_Background': 'rgba(0,0,0,0.25)',
            'Modal_Overlay': False,
            'Modal_Close': False,
            'Scroll': False,
            'Scroll_X': False,
            'Scroll_Y': False,
        }
        for Each, Value in self._Config.items():
            setattr(self, '_' + Each, deepcopy(Value))
        self._Handle_Mark = '✥'
        self._Main = Main
        self._Right = None
        self._Bottom = None
        self._Overlay = None
        self._Window = None
        self._Widget = None
        self._Frame = None
        self._Body = None
        self._Handle = None
        self._Child_Widget = []
        self._Initialized = False
        self._Last_Name = False
        self._Dragging = False
        self._Drag_Start = None
        self._Window_Start = None
        self._Start_Left = 0
        self._Start_Top = 0
        self._Drag_Left_Unit = 'px'
        self._Drag_Top_Unit = 'px'
        self._Capture_Binding = []
        self._Modal_Capture_Installed = False
        self._Modal_Capture_Ignore_Until = 0.0
        self._Modal_Outside_Presses = set()
        self._Handle_Refresh_Timer = []
        self._Surface_Refresh_Timer = []
        self._Popup_Layout_Timer = None
        self._Popup_Layout_Running = False
        self._Bind_Input = {}
        self._On_Show = False
        self._On_Hide = False
        self._On_Close = False
        self._On_Animate = False
        self._Grid_Row = 0
        self._Grid_Column = 0
        self._Direction = 'column'
        if kwargs:
            self.Config(**kwargs)
        if self not in self._GUI._Popups:
            self._GUI._Popups.append(self)

    def __str__(self):
        return f'Native_Popup[{self._Left},{self._Top},{self._Width},{self._Height}]'

    def __repr__(self):
        return f'Native_Popup[{self._Left},{self._Top},{self._Width},{self._Height}]'

    def _Sync_Name(self):
        try:
            if self._Name != self._Last_Name:
                if self._Last_Name:
                    if self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                        del self._Main.__dict__[self._Last_Name]
                if self._Name and self._Main:
                    self._Main.__dict__[self._Name] = self
                self._Last_Name = self._Name
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Sync_Name -> {E}')

    def _Parent_Window(self):
        try:
            if self._GUI is not None:
                if not self._GUI._Created:
                    self._GUI.Create()
                return self._GUI._Frame
            if self._Main not in [None, False] and hasattr(self._Main, 'Widget'):
                Widget = self._Main.Widget()
                if Widget is not None:
                    return Widget.GetTopLevelParent()
        except Exception:
            pass
        return None

    def _Create_Body(self):
        try:
            Parent = self._Frame
            if self._Scroll or self._Scroll_X or self._Scroll_Y:
                Body = UI.ScrolledWindow(Parent, style=UI.BORDER_NONE | UI.CLIP_CHILDREN)
                Body.SetScrollRate(10, 10)
                try:
                    Body.SetDoubleBuffered(True)
                except Exception:
                    pass
                Body.SetBackgroundStyle(UI.BG_STYLE_PAINT)
                Body.Bind(UI.EVT_ERASE_BACKGROUND, lambda Event: None)
            else:
                Body = _Popup_Panel(Parent, self)
            Body.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
            return Body
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Create_Body -> {E}')
            return None

    def _Get_Background(self):
        try:
            if self._Background in [None, False, '', 'transparent', 'transparency']:
                return getattr(self._GUI, '_Background', '#F0F0F0')
            return self._Background
        except Exception:
            return '#F0F0F0'

    def _Get_Border_Color(self):
        return self._Border_Color

    def _Get_Handle_Foreground(self):
        return self._Handle_Foreground

    def _RGBA_Color(self, Value):
        try:
            if not isinstance(Value, str) or not Value.strip().lower().startswith('rgb'):
                return [str(Value), 1.0]
            Text = Value.strip()[Value.find('(') + 1:Value.rfind(')')]
            Parts = [Each.strip() for Each in Text.split(',')]
            Red = max(0, min(255, int(float(Parts[0]))))
            Green = max(0, min(255, int(float(Parts[1]))))
            Blue = max(0, min(255, int(float(Parts[2]))))
            Alpha = float(Parts[3]) if len(Parts) > 3 else 1.0
            Alpha = max(0.0, min(1.0, Alpha))
            return [f'#{Red:02x}{Green:02x}{Blue:02x}', Alpha]
        except Exception:
            return ['#000000', 0.25]

    def _Hex_RGB(self, Value, Default='#000000'):
        try:
            if Value in [None, False, '', 'transparent', 'transparency']:
                Value = Default
            Color = _Color(Value, Default)
            try:
                Text = Color.GetAsString(UI.C2S_HTML_SYNTAX)
            except Exception:
                Text = str(Value).strip()
            if len(Text) == 4 and Text.startswith('#'):
                Text = '#' + Text[1] + Text[1] + Text[2] + Text[2] + Text[3] + Text[3]
            if len(Text) == 7 and Text.startswith('#'):
                return [int(Text[1:3], 16), int(Text[3:5], 16), int(Text[5:7], 16)]
            Color_Text = self._RGBA_Color(Text)[0]
            if Color_Text != Text:
                return self._Hex_RGB(Color_Text, Default)
            return self._Hex_RGB(Default, '#000000')
        except Exception:
            return [0, 0, 0]

    def _Blend_Color(self, Base, Top, Alpha):
        try:
            Alpha = max(0.0, min(1.0, float(Alpha)))
            Base_RGB = self._Hex_RGB(Base, '#000000')
            Top_RGB = self._Hex_RGB(Top, '#000000')
            Red = int(round(Base_RGB[0] * (1.0 - Alpha) + Top_RGB[0] * Alpha))
            Green = int(round(Base_RGB[1] * (1.0 - Alpha) + Top_RGB[1] * Alpha))
            Blue = int(round(Base_RGB[2] * (1.0 - Alpha) + Top_RGB[2] * Alpha))
            return f'#{Red:02x}{Green:02x}{Blue:02x}'
        except Exception:
            return '#000000'

    def _Overlay_Color(self):
        try:
            Value = self._Modal_Background
            if isinstance(Value, str) and Value.strip().lower().startswith('rgb'):
                return self._RGBA_Color(Value)
            return [_Color(Value, '#000000').GetAsString(UI.C2S_HTML_SYNTAX), 0.35]
        except Exception:
            return ['#000000', 0.25]

    def _Overlay_Background(self):
        try:
            Value = self._Modal_Background
            if Value in [None, False, '', 'transparent', 'transparency']:
                return self._Get_Background()
            Color, Alpha = self._Overlay_Color()
            return self._Blend_Color(self._Get_Background(), Color, Alpha)
        except Exception:
            return '#000000'

    def _Modal_Overlay_Enabled(self):
        try:
            Overlay = self._Modal_Overlay
            if isinstance(Overlay, str) and Overlay.strip().lower() in ['false', '0', 'off', 'no', 'none', 'transparent', 'transparency']:
                return False
            if not bool(Overlay):
                return False
            Value = self._Modal_Background
            if Value in [None, False, '']:
                return False
            if isinstance(Value, str) and Value.strip().lower() in ['transparent', 'transparency', 'none', 'false', '0']:
                return False
            if isinstance(Value, str) and Value.strip().lower().startswith('rgba'):
                Text = Value.strip()[Value.find('(') + 1:Value.rfind(')')]
                Parts = [Each.strip() for Each in Text.split(',')]
                if len(Parts) >= 4 and float(Parts[3]) <= 0:
                    return False
            return True
        except Exception:
            return True

    def _Number(self, Value, Default=0):
        try:
            if Value in [None, False, '']:
                return Default
            Text = str(Value).strip()
            if Text.endswith('px'):
                Text = Text[:-2]
            if Text.endswith('%'):
                return float(Text[:-1])
            return float(Text)
        except Exception:
            return Default

    def _CSS_Number_Unit(self, Value):
        try:
            if Value in [None, False, '']:
                return [0.0, 'px']
            if isinstance(Value, (int, float)):
                return [float(Value), 'px']
            Text = str(Value).strip()
            if Text.endswith('%'):
                return [float(Text[:-1]), '%']
            if Text.endswith('px'):
                return [float(Text[:-2]), 'px']
            return [float(Text), 'px']
        except Exception:
            return [0.0, 'px']

    def _CSS_Format(self, Number, Unit):
        try:
            if Unit == 'px' and int(Number) == Number:
                return int(Number)
            if int(Number) == Number:
                return str(int(Number)) + Unit
            return str(round(Number, 3)) + Unit
        except Exception:
            return Number

    def _CSS_Add(self, Base, Value):
        try:
            Number, Unit = self._CSS_Number_Unit(Base)
            Add, Add_Unit = self._CSS_Number_Unit(Value)
            if Unit == Add_Unit:
                return self._CSS_Format(Number + Add, Unit)
            return Value
        except Exception:
            return Base

    def _CSS_Subtract(self, Base, Value):
        try:
            Number, Unit = self._CSS_Number_Unit(Base)
            Sub, Sub_Unit = self._CSS_Number_Unit(Value)
            if Unit == Sub_Unit:
                return self._CSS_Format(Number - Sub, Unit)
            return Base
        except Exception:
            return Base

    def _CSS_Scale(self, Value, Scale):
        try:
            Number, Unit = self._CSS_Number_Unit(Value)
            return self._CSS_Format(Number * float(Scale), Unit)
        except Exception:
            return Value

    def _Draw_Content(self, DC, Size):
        return True

    def _Reference_Box(self):
        try:
            Parent = self._Parent_Window()
            if Parent is not None:
                Size = Parent.GetClientSize()
                return 0, 0, max(1, Size.width), max(1, Size.height)
        except Exception:
            pass
        return 0, 0, 900, 600

    def _Pixel_Value(self, Value, Total, Default=0):
        try:
            if Value in [None, False, '']:
                return int(round(float(Default)))
            Text = str(Value).strip()
            if Text.endswith('%'):
                return int(round(float(Total) * float(Text[:-1]) / 100.0))
            if Text.endswith('px'):
                Text = Text[:-2]
            return int(round(float(Text)))
        except Exception:
            return int(round(float(Default)))

    def _Handle_Position_Value(self):
        try:
            Value = str(self._Handle_Position or 'NW').upper()
            if Value not in ['NW', 'N', 'NE', 'W', 'C', 'E', 'SW', 'S', 'SE']:
                Value = 'NW'
            return Value
        except Exception:
            return 'NW'

    def _Position_Unit(self, Value):
        try:
            if isinstance(Value, str) and Value.strip().endswith('%'):
                return '%'
            return 'px'
        except Exception:
            return 'px'

    def _Position_Output(self, Value, Unit, Axis):
        try:
            if Unit == '%':
                Base_X, Base_Y, Reference_Width, Reference_Height = self._Reference_Box()
                Base = Reference_Width if Axis == 'Width' else Reference_Height
                if Base <= 0:
                    return '0%'
                return str(round(float(Value) * 100.0 / float(Base), 3)) + '%'
            return int(round(float(Value)))
        except Exception:
            return Value

    def _Content_Inset(self, Width, Height):
        try:
            Base = min(max(1, int(Width)), max(1, int(Height)))
            Border_Size = max(0, self._Pixel_Value(self._Border_Size, Base, 0))
            return max(0, Border_Size)
        except Exception:
            return max(0, self._Pixel_Value(self._Border_Size, min(max(1, int(Width)), max(1, int(Height))), 0))

    def _Layout_Window(self):
        try:
            if self._Window is None:
                return self
            Base_X, Base_Y, Reference_Width, Reference_Height = self._Reference_Box()
            Width = max(1, self._Pixel_Value(self._Width, Reference_Width, 420))
            Height = max(1, self._Pixel_Value(self._Height, Reference_Height, 220))
            Left = Base_X + self._Pixel_Value(self._Left, Reference_Width, 0)
            Top = Base_Y + self._Pixel_Value(self._Top, Reference_Height, 0)
            if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
                Left = Base_X + Reference_Width - self._Pixel_Value(self._Right, Reference_Width, 0) - Width
            if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
                Top = Base_Y + Reference_Height - self._Pixel_Value(self._Bottom, Reference_Height, 0) - Height
            if self._Overlay is not None:
                self._Set_Widget_Position_Size(self._Overlay, 0, 0, Reference_Width, Reference_Height)
            self._Set_Widget_Position_Size(self._Window, Left, Top, Width, Height)
            if UI.Platform == 'x11' and self._Window.IsShownOnScreen():
                Size = self._Window.GetClientSize()
                Width, Height = max(1, Size.width), max(1, Size.height)
            Border_Size = max(0, self._Pixel_Value(self._Border_Size, min(Width, Height), 0))
            Content_Inset = self._Content_Inset(Width, Height)
            Frame_Width = max(1, Width - Content_Inset * 2)
            Frame_Height = max(1, Height - Content_Inset * 2)
            if self._Frame is not None:
                self._Set_Widget_Position_Size(self._Frame, Content_Inset, Content_Inset, Frame_Width, Frame_Height)
            if self._Body is not None:
                Padding = self._Pixel_Value(self._Padding, min(Width, Height), 0)
                self._Set_Widget_Position_Size(self._Body, Padding, Padding, max(1, Frame_Width - Padding * 2), max(1, Frame_Height - Padding * 2))
            if self._Handle is not None:
                Handle_Size = max(1, self._Pixel_Value(self._Handle_Size, min(Width, Height), 18))
                Hit_Size = max(Handle_Size + 10, 28)
                Left_Offset = self._Pixel_Value(self._Handle_Left, Width, 0)
                Top_Offset = self._Pixel_Value(self._Handle_Top, Height, 0)
                Safe_Left = max(Left_Offset, Content_Inset)
                Safe_Top = max(Top_Offset, Content_Inset)
                Position = self._Handle_Position_Value()
                X = Safe_Left
                Y = Safe_Top
                if Position in ['N', 'C', 'S']:
                    X = int((Width - Hit_Size) / 2)
                elif Position in ['NE', 'E', 'SE']:
                    X = Width - Hit_Size - Safe_Left
                if Position in ['W', 'C', 'E']:
                    Y = int((Height - Hit_Size) / 2)
                elif Position in ['SW', 'S', 'SE']:
                    Y = Height - Hit_Size - Safe_Top
                self._Set_Widget_Position_Size(self._Handle, X, Y, Hit_Size, Hit_Size)
                self._Handle.SetFont(UI.Font(max(1, Handle_Size), UI.FONTFAMILY_DEFAULT, UI.FONTSTYLE_NORMAL, UI.FONTWEIGHT_BOLD, False, 'Segoe UI Symbol'))
                self._Handle.SetForegroundColour(_Color(self._Get_Handle_Foreground(), '#666666'))
                self._Handle.SetBackgroundColour(_Color(self._Get_Background(), '#ffffff'))
                if self._Handle.IsShown() != bool(self._Handle_Display):
                    self._Handle.Show(bool(self._Handle_Display))
                if self._Handle_Display:
                    self._Handle.Raise()
            self._Apply()
            self._Raise_Layers()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Layout_Window -> {E}')
            return self

    def _Queue_Layout(self):
        # GTK confirms a floating window's first allocation after Show returns.
        if UI.Platform != 'x11' or not self._Display or not self._Window or self._Popup_Layout_Running or self._Popup_Layout_Timer is not None:
            return
        self._Popup_Layout_Timer = UI.CallLater(40, self._Reconcile_Layout)

    def _Cancel_Layout(self):
        if self._Popup_Layout_Timer is not None:
            self._Popup_Layout_Timer.Stop()
            self._Popup_Layout_Timer = None

    def _Reconcile_Layout(self):
        self._Popup_Layout_Timer = None
        try:
            if not self._Display or not self._Window or self._Window.IsBeingDeleted() or not self._Window.IsShownOnScreen():
                return
            self._Popup_Layout_Running = True
            self._Layout_Window()
            self._GUI._Refresh_Layout_Children(self)
            self._Refresh_Surface()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Reconcile_Layout -> {E}')
        finally:
            self._Popup_Layout_Running = False

    def _Set_Widget_Position_Size(self, Widget, Left, Top, Width, Height):
        try:
            if Widget is None:
                return False
            Changed = False
            Left = int(round(float(Left)))
            Top = int(round(float(Top)))
            Width = max(1, int(round(float(Width))))
            Height = max(1, int(round(float(Height))))
            if Widget is self._Window:
                Parent = self._Parent_Window()
                try:
                    Point = Parent.ClientToScreen((Left, Top)) if Parent is not None else UI.Point(Left, Top)
                    Left = int(Point.x)
                    Top = int(Point.y)
                except Exception:
                    pass
            Position = Widget.GetPosition()
            Size = Widget.GetSize()
            if int(Position.x) != Left or int(Position.y) != Top:
                Widget.SetPosition((Left, Top))
                Changed = True
            if int(Size.width) != Width or int(Size.height) != Height:
                Widget.SetSize((Width, Height))
                Changed = True
            return Changed
        except Exception:
            return False

    def _Set_Widget_Background(self, Widget, Color, Default='#ffffff'):
        try:
            if Widget is None:
                return False
            Target = _Color(Color, Default)
            Current = Widget.GetBackgroundColour()
            Changed = not Current.IsOk() or Current.GetAsString(UI.C2S_HTML_SYNTAX).lower() != Target.GetAsString(UI.C2S_HTML_SYNTAX).lower()
            if Changed:
                Widget.SetBackgroundColour(Target)
                if Widget.IsShown():
                    Widget.Refresh(False)
            return Changed
        except Exception:
            return False

    def _Apply(self):
        try:
            if self._Window is not None:
                self._Set_Widget_Background(self._Window, self._Get_Border_Color() if int(self._Number(self._Border_Size)) > 0 else self._Get_Background(), '#ffffff')
            if self._Frame is not None:
                self._Set_Widget_Background(self._Frame, self._Get_Background(), '#ffffff')
            if self._Body is not None:
                self._Set_Widget_Background(self._Body, self._Get_Background(), '#ffffff')
            if self._Overlay is not None:
                self._Set_Widget_Background(self._Overlay, self._Overlay_Background(), '#000000')
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply -> {E}')
            return self

    def _Window_Handle(self, Window):
        try:
            if Window is None or not isinstance(Window, UI.Window):
                return 0
            return int(Window.GetHandle())
        except Exception:
            return 0

    def _Raise_Window_No_Activate(self, Window):
        if _Base == 'WB':
            Window.Raise()
            return True
        try:
            if sys.platform.startswith('win'):
                Handle = self._Window_Handle(Window)
                if Handle > 0:
                    Flags = 0x0001 | 0x0002 | 0x0010 | 0x0040
                    return bool(ctypes.windll.user32.SetWindowPos(Handle, 0, 0, 0, 0, 0, Flags))
            try:
                Window.Raise()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _Show_Window_No_Activate(self, Window):
        if _Base == 'WB':
            Window.Show()
            return self._Raise_Window_No_Activate(Window)
        try:
            if Window is None:
                return False
            if not Window.IsShown():
                if hasattr(Window, 'ShowWithoutActivating'):
                    Window.ShowWithoutActivating()
                elif sys.platform.startswith('win'):
                    Handle = self._Window_Handle(Window)
                    if Handle > 0:
                        ctypes.windll.user32.ShowWindow(Handle, 4)
                    else:
                        Window.Show(True)
                else:
                    Window.Show(True)
            return self._Raise_Window_No_Activate(Window)
        except Exception:
            try:
                Window.Show(True)
            except Exception:
                pass
            return False

    def _Raise_Layers(self, Overlay=False):
        try:
            if not self._Display:
                return self
            if Overlay and self._Overlay is not None and self._Overlay.IsShown() and self._Modal and self._Modal_Overlay_Enabled():
                self._Overlay.Raise()
            if self._Window is not None and self._Window.IsShown():
                self._Raise_Window_No_Activate(self._Window)
            if self._Handle is not None and self._Handle_Display and self._Handle.IsShown():
                self._Handle.Raise()
                self._Refresh_Handle()
            return self
        except Exception:
            return self

    def _Refresh_Handle(self):
        try:
            if self._Handle is None:
                return self
            try:
                self._Handle.SetLabel(str(self._Handle_Mark))
            except Exception:
                pass
            if self._Handle.IsShown() != bool(self._Handle_Display):
                self._Handle.Show(bool(self._Handle_Display))
            if self._Handle_Display:
                self._Handle.Raise()
                self._Handle.Refresh(False)
            return self
        except Exception:
            return self

    def _Refresh_Handle_Later(self):
        try:
            self._Cancel_Handle_Refresh()
            self._Refresh_Handle()
            UI.CallAfter(self._Refresh_Handle)
            return self
        except Exception:
            return self

    def _Refresh_Handle_After(self, Delay):
        try:
            Timer = None
            def Run():
                try:
                    self._Refresh_Handle()
                finally:
                    try:
                        if Timer in self._Handle_Refresh_Timer:
                            self._Handle_Refresh_Timer.remove(Timer)
                    except Exception:
                        pass
            Timer = UI.CallLater(max(1, int(Delay)), Run)
            self._Handle_Refresh_Timer.append(Timer)
            return self
        except Exception:
            return self

    def _Cancel_Handle_Refresh(self):
        try:
            for Timer in list(self._Handle_Refresh_Timer):
                try:
                    Timer.Stop()
                except Exception:
                    pass
            self._Handle_Refresh_Timer = []
            return self
        except Exception:
            return self

    def _Refresh_Surface(self):
        try:
            if self._Window is None or not self._Window.IsShown():
                return self
            self._Apply()
            for Widget in [self._Window, self._Frame, self._Body, self._Handle]:
                try:
                    if Widget is not None and Widget.IsShown():
                        Widget.Refresh(False)
                except Exception:
                    pass
            self._Raise_Layers(False)
            self._Refresh_Handle()
            return self
        except Exception:
            return self

    def _Refresh_Surface_Later(self):
        try:
            self._Cancel_Surface_Refresh()
            UI.CallAfter(self._Refresh_Surface)
            self._Queue_Layout()
            return self
        except Exception:
            return self

    def _Cancel_Surface_Refresh(self):
        try:
            for Timer in list(self._Surface_Refresh_Timer):
                try:
                    Timer.Stop()
                except Exception:
                    pass
            self._Surface_Refresh_Timer = []
            return self
        except Exception:
            return self

    def _Refresh_Surface_After(self, Delay):
        try:
            Timer = None
            def Run():
                try:
                    self._Refresh_Surface()
                finally:
                    try:
                        if Timer in self._Surface_Refresh_Timer:
                            self._Surface_Refresh_Timer.remove(Timer)
                    except Exception:
                        pass
            Timer = UI.CallLater(max(1, int(Delay)), Run)
            self._Surface_Refresh_Timer.append(Timer)
            return self
        except Exception:
            return self

    def _On_Drag_Start(self, Event=None):
        try:
            if not self._Display or not self._Draggable or not self._Handle_Display or self._Window is None:
                return
            self._Dragging = True
            self._Drag_Start = UI.GetMousePosition()
            self._Window_Start = self._Window.GetPosition()
            self._Start_Left = int(self._Window_Start.x)
            self._Start_Top = int(self._Window_Start.y)
            self._Drag_Left_Unit = self._Position_Unit(self._Left)
            self._Drag_Top_Unit = self._Position_Unit(self._Top)
            if self._Handle is not None and not self._Handle.HasCapture():
                self._Handle.CaptureMouse()
        except Exception:
            pass

    def _On_Drag_Move(self, Event=None):
        try:
            if not self._Dragging or self._Window is None:
                return
            if Event is not None and hasattr(Event, 'LeftIsDown') and not Event.LeftIsDown():
                return self._On_Drag_End(Event)
            Now = UI.GetMousePosition()
            DX = Now.x - self._Drag_Start.x
            DY = Now.y - self._Drag_Start.y
            Left = self._Start_Left + DX
            Top = self._Start_Top + DY
            self._Left = self._Position_Output(Left, self._Drag_Left_Unit, 'Width')
            self._Top = self._Position_Output(Top, self._Drag_Top_Unit, 'Height')
            self._Window.SetPosition((int(Left), int(Top)))
        except Exception:
            pass

    def _On_Drag_End(self, Event=None):
        try:
            self._Dragging = False
            if self._Handle is not None and self._Handle.HasCapture():
                self._Handle.ReleaseMouse()
        except Exception:
            self._Dragging = False

    def _Root_Size(self, Event=None):
        try:
            if self._Display:
                self._Layout_Window()
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Event_Is_Release(self, Event=None):
        try:
            if Event is None:
                return False
            Type = Event.GetEventType()
            return Type in [UI.wxEVT_LEFT_UP, UI.wxEVT_RIGHT_UP]
        except Exception:
            return False

    def _Set_Modal_Capture_Ignore(self, Milliseconds=250):
        try:
            self._Modal_Capture_Ignore_Until = time.time() + max(0.0, float(Milliseconds) / 1000.0)
            return True
        except Exception:
            self._Modal_Capture_Ignore_Until = time.time() + 0.25
            return False

    def _Modal_Capture_Ignored(self):
        try:
            return time.time() < float(self._Modal_Capture_Ignore_Until)
        except Exception:
            return False

    def _Event_Screen_Point(self, Event=None):
        try:
            if Event is None:
                Point = UI.GetMousePosition()
                return int(Point.x), int(Point.y)
            Object = Event.GetEventObject()
            Position = Event.GetPosition()
            if Object is not None and hasattr(Object, 'ClientToScreen'):
                Point = Object.ClientToScreen(Position)
                return int(Point.x), int(Point.y)
            Point = UI.GetMousePosition()
            return int(Point.x), int(Point.y)
        except Exception:
            return 0, 0

    def _Point_Inside_Window(self, X, Y):
        try:
            if self._Window is None or not self._Window.IsShown():
                return False
            Left_Top = self._Window.ClientToScreen((0, 0))
            Size = self._Window.GetClientSize()
            Left = int(Left_Top.x)
            Top = int(Left_Top.y)
            Width = int(Size.width)
            Height = int(Size.height)
            return X >= Left and X <= Left + Width and Y >= Top and Y <= Top + Height
        except Exception:
            return False

    def _Capture_Targets(self):
        try:
            Root = self._Parent_Window()
            Items = []
            def Add(Widget):
                try:
                    if Widget is None or Widget in Items:
                        return
                    Items.append(Widget)
                    for Child in Widget.GetChildren():
                        Add(Child)
                except Exception:
                    pass
            Add(Root)
            return Items
        except Exception:
            return []

    def _Install_Modal_Capture(self):
        try:
            if self._Modal_Capture_Installed:
                return True
            for Widget in self._Capture_Targets():
                for Binder, Handler in [(UI.EVT_LEFT_DOWN, self._Capture_Left_Click), (UI.EVT_LEFT_UP, self._Capture_Left_Click), (UI.EVT_RIGHT_DOWN, self._Capture_Right_Click), (UI.EVT_RIGHT_UP, self._Capture_Right_Click), (UI.EVT_CHAR_HOOK, self._Capture_Key)]:
                    try:
                        Widget.Bind(Binder, Handler)
                        self._Capture_Binding.append((Widget, Binder, Handler))
                    except Exception:
                        pass
            self._Modal_Capture_Installed = True
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Install_Modal_Capture -> {E}')
            return False

    def _Restore_Modal_Capture(self):
        try:
            for Widget, Binder, Handler in list(self._Capture_Binding):
                try:
                    Widget.Unbind(Binder, handler=Handler)
                except Exception:
                    pass
            self._Capture_Binding = []
            self._Modal_Capture_Installed = False
            self._Modal_Capture_Ignore_Until = 0.0
            self._Modal_Outside_Presses.clear()
            return True
        except Exception:
            return False

    def _Capture_Click(self, Event=None):
        try:
            if not self._Modal or not bool(self._Display):
                if Event is not None:
                    Event.Skip()
                return None
            X, Y = self._Event_Screen_Point(Event)
            if Event is not None and self._Event_Is_Release(Event):
                # A child that captured the press must finish its drag even outside the modal.
                Captured = UI.Window.GetCapture()
                if Captured is not None and Captured is Event.GetEventObject() and self._Window.IsDescendant(Captured):
                    self._Modal_Outside_Presses.clear()
                    Event.Skip()
                    return None
            if self._Point_Inside_Window(X, Y):
                self._Modal_Outside_Presses.clear()
                if Event is not None:
                    Event.Skip()
                return None
            return self._Modal_Click(Event)
        except Exception:
            return False

    def _Capture_Left_Click(self, Event=None):
        return self._Capture_Click(Event)

    def _Capture_Right_Click(self, Event=None):
        return self._Capture_Click(Event)

    def _Capture_Key(self, Event=None):
        try:
            Code = Event.GetKeyCode() if Event is not None else None
            if Code == UI.WXK_ESCAPE:
                if self._Modal_Close:
                    self.Hide()
                if Event is not None:
                    try:
                        Event.Skip(False)
                    except Exception:
                        pass
                return True
            if Event is not None:
                Event.Skip()
            return None
        except Exception:
            return False

    def _Modal_Click(self, Event=None):
        # Dismiss only a complete outside click that started after this popup opened.
        try:
            if self._Modal_Capture_Ignored():
                self._Modal_Outside_Presses.clear()
                if Event is not None:
                    try:
                        Event.Skip(False)
                    except Exception:
                        pass
                return True
            if self._Modal and self._Display and Event is not None:
                Type = Event.GetEventType()
                if Type in (UI.wxEVT_LEFT_DOWN, UI.wxEVT_RIGHT_DOWN):
                    self._Modal_Outside_Presses.add(Event.GetButton())
                elif self._Event_Is_Release(Event):
                    Button = Event.GetButton()
                    Pressed = Button in self._Modal_Outside_Presses
                    self._Modal_Outside_Presses.discard(Button)
                    if self._Modal_Close and Pressed:
                        self.Hide()
            if Event is not None:
                try:
                    Event.Skip(False)
                except Exception:
                    pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Modal_Click -> {E}')
            return False

    def _Bind_Widget_Event(self, Widget, Key, Function):
        try:
            if Widget is not None and callable(Function):
                Event_Bind(Widget, **{Key: Function})
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Bind_Widget_Event -> {E}')
            return False

    def Create(self):
        try:
            if self._Window is None:
                Parent = self._Parent_Window()
                if self._Overlay is None:
                    self._Overlay = _Popup_Overlay(Parent, self)
                    self._Overlay.SetBackgroundColour(_Color(self._Overlay_Background(), '#000000'))
                    self._Overlay.Bind(UI.EVT_LEFT_DOWN, self._Modal_Click)
                    self._Overlay.Bind(UI.EVT_LEFT_UP, self._Modal_Click)
                    self._Overlay.Bind(UI.EVT_RIGHT_DOWN, self._Modal_Click)
                    self._Overlay.Bind(UI.EVT_RIGHT_UP, self._Modal_Click)
                    self._Overlay.Show(False)
                self._Window = _Popup_Window(Parent, self)
                self._Window.Show(False)
                self._Widget = self._Window
                self._Frame = _Popup_Panel(self._Window, self)
                self._Body = self._Create_Body()
                self._Handle = _Popup_Handle(self._Window, self, str(self._Handle_Mark))
                self._Handle.Show(False)
                self._Handle.SetCursor(UI.Cursor(UI.CURSOR_SIZING))
                self._Handle.Bind(UI.EVT_LEFT_DOWN, self._On_Drag_Start)
                self._Handle.Bind(UI.EVT_MOTION, self._On_Drag_Move)
                self._Handle.Bind(UI.EVT_LEFT_UP, self._On_Drag_End)
                self._Handle.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._On_Drag_End)
                try:
                    Parent.Bind(UI.EVT_SIZE, lambda Event: self._Root_Size(Event))
                except Exception:
                    pass
                try:
                    Parent.Bind(UI.EVT_MOVE, lambda Event: self._Root_Size(Event))
                except Exception:
                    pass
                for Key, Value in self._Bind_Input.items():
                    if self._Frame is not None:
                        self._Bind_Widget_Event(self._Frame, Key, Value)
            self._Initialized = True
            self._Sync_Name()
            self._Layout_Window()
            if self._Display:
                if self._Overlay is not None:
                    self._Overlay.Show(bool(self._Modal and self._Modal_Overlay_Enabled()))
                if self._Window is not None:
                    if not self._Window.IsShown():
                        self._Show_Window_No_Activate(self._Window)
                self._Raise_Layers(True)
                self._Refresh_Surface_Later()
                if self._Modal:
                    self._Install_Modal_Capture()
                    self._Set_Modal_Capture_Ignore(300)
                else:
                    self._Restore_Modal_Capture()
            else:
                if self._Window is not None:
                    self._Window.Show(False)
                if self._Overlay is not None:
                    self._Overlay.Show(False)
                self._Restore_Modal_Capture()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Create -> {E}')
            return self

    def Delete(self):
        try:
            self._Dragging = False
            self._Cancel_Layout()
            self._Cancel_Handle_Refresh()
            self._Cancel_Surface_Refresh()
            if self._Last_Name:
                if self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                    del self._Main.__dict__[self._Last_Name]
                self._Last_Name = False
            for Child in list(self._Child_Widget):
                try:
                    Child.Delete()
                except Exception:
                    pass
            self._Child_Widget = []
            if self in self._GUI._Popups:
                self._GUI._Popups.remove(self)
            if self._Window is not None:
                self._Window.Destroy()
                self._Window = None
                self._Widget = None
                self._Frame = None
                self._Body = None
                self._Handle = None
            if self._Overlay is not None:
                self._Overlay.Destroy()
                self._Overlay = None
            self._Restore_Modal_Capture()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Clear(self):
        try:
            for Child in list(self._Child_Widget):
                try:
                    Child.Delete()
                except Exception:
                    pass
            self._Child_Widget = []
            if self._Body is not None:
                for Child in list(self._Body.GetChildren()):
                    Child.Destroy()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')

    def Show(self):
        try:
            self._Cancel_Handle_Refresh()
            self._Cancel_Surface_Refresh()
            if self._Window is None:
                self._Display = False
                self.Create()
            self._Display = True
            self._Layout_Window()
            if self._Overlay is not None:
                Overlay_Display = bool(self._Modal and self._Modal_Overlay_Enabled())
                if self._Overlay.IsShown() != Overlay_Display:
                    self._Overlay.Show(Overlay_Display)
            if self._Window is not None:
                if not self._Window.IsShown():
                    self._Show_Window_No_Activate(self._Window)
            self._Raise_Layers(True)
            self._Refresh_Surface_Later()
            if self._Handle is not None and self._Handle_Display:
                self._Handle.Raise()
                self._Refresh_Handle_Later()
            if self._Modal:
                self._Restore_Modal_Capture()
                self._Install_Modal_Capture()
                self._Set_Modal_Capture_Ignore(300)
            else:
                self._Restore_Modal_Capture()
            if self._On_Show:
                self._On_Show()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show -> {E}')

    def Hide(self):
        try:
            self._Dragging = False
            self._Display = False
            self._Cancel_Layout()
            self._Cancel_Handle_Refresh()
            self._Cancel_Surface_Refresh()
            if self._Window is not None:
                self._Window.Show(False)
            if self._Overlay is not None:
                self._Overlay.Show(False)
            self._Restore_Modal_Capture()
            if self._On_Hide:
                self._On_Hide()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide -> {E}')

    def Toggle(self):
        try:
            if self._Display:
                return self.Hide()
            return self.Show()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Toggle -> {E}')

    def Close(self):
        try:
            if self._On_Close:
                self._On_Close()
            self.Delete()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Close -> {E}')
            return False

    def Animate(self, Widget=None, Hide=False, Thread=True):
        try:
            if Hide:
                self.Hide()
            else:
                self.Show()
            if self._On_Animate:
                self._On_Animate()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Animate -> {E}')

    def Animate_Cancel(self):
        return True

    def Widget(self):
        try:
            if self._Body is None:
                self.Create()
            return self._Body
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Widget -> {E}')

    def Body(self):
        try:
            if self._Body is None:
                self.Create()
            return self._Body
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Body -> {E}')

    def Handle(self, Display=None, Position=None, Mark=None, Size=None, Left=None, Top=None):
        try:
            if Display is not None:
                self._Handle_Display = Display
            if Position is not None:
                self._Handle_Position = Position
            if Mark is not None:
                self._Handle_Mark = Mark
            if Size is not None:
                self._Handle_Size = Size
            if Left is not None:
                self._Handle_Left = Left
            if Top is not None:
                self._Handle_Top = Top
            if self._Handle is not None:
                self._Handle.SetLabel(str(self._Handle_Mark))
                self._Handle.Show(bool(self._Handle_Display))
            self._Layout_Window()
            self._Refresh_Handle_Later()
            return {'Display': self._Handle_Display, 'Position': self._Handle_Position, 'Mark': self._Handle_Mark, 'Size': self._Handle_Size, 'Left': self._Handle_Left, 'Top': self._Handle_Top}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Handle -> {E}')

    def Scroll(self, Value=None, X=None, Y=None):
        try:
            if Value is not None:
                self._Scroll = Value
            if X is not None:
                self._Scroll_X = X
            if Y is not None:
                self._Scroll_Y = Y
            return [self._Scroll, self._Scroll_X, self._Scroll_Y]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Scroll -> {E}')

    def After(self, Delay, Function):
        try:
            return self._GUI.After(Delay, Function)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> After -> {E}')

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if 'On_Close' in Input:
                self._On_Close = Input['On_Close']
                del Input['On_Close']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            self._Bind_Input.update(Input)
            if self._Frame is not None:
                for Key, Value in Input.items():
                    self._Bind_Widget_Event(self._Frame, Key, Value)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')

    def Config_Get(self, *Input):
        try:
            if not Input:
                Return = {}
                for Each in self._Config:
                    Return[Each] = getattr(self, '_' + Each)
                return Return
            Return = {}
            for Each in self._Config:
                if Each in Input:
                    Return[Each] = getattr(self, '_' + Each)
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Get -> {E}')
            return {}

    def Config(self, **Input):
        try:
            if 'Model' in Input and 'Modal' not in Input:
                Input['Modal'] = Input['Model']
            if 'model' in Input and 'Modal' not in Input:
                Input['Modal'] = Input['model']
            if 'modal' in Input and 'Modal' not in Input:
                Input['Modal'] = Input['modal']
            if 'Model_Overlay' in Input and 'Modal_Overlay' not in Input:
                Input['Modal_Overlay'] = Input['Model_Overlay']
            if 'model_overlay' in Input and 'Modal_Overlay' not in Input:
                Input['Modal_Overlay'] = Input['model_overlay']
            if 'modal_overlay' in Input and 'Modal_Overlay' not in Input:
                Input['Modal_Overlay'] = Input['modal_overlay']
            if 'Model_Close' in Input and 'Modal_Close' not in Input:
                Input['Modal_Close'] = Input['Model_Close']
            if 'model_close' in Input and 'Modal_Close' not in Input:
                Input['Modal_Close'] = Input['model_close']
            if 'modal_close' in Input and 'Modal_Close' not in Input:
                Input['Modal_Close'] = Input['modal_close']
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    if str(Input[Each]).lower() in ['transparent', 'transparency']:
                        if Each in ['Background', 'Modal_Background']:
                            Input[Each] = False
                        else:
                            Input[Each] = '#000000'
                    setattr(self, '_' + Each, Input[Each])
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized:
                self._Layout_Window()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')

    def Move(self, Left=None, Top=None):
        try:
            if Left is not None:
                self._Left = self._CSS_Add(self._Left, Left)
            if Top is not None:
                self._Top = self._CSS_Add(self._Top, Top)
            self._Layout_Window()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Move -> {E}')

    def Center(self, Left=None, Top=None):
        try:
            if Left is not None:
                self._Left = self._CSS_Subtract(Left, self._CSS_Scale(self._Width, 0.5))
            if Top is not None:
                self._Top = self._CSS_Subtract(Top, self._CSS_Scale(self._Height, 0.5))
            self._Layout_Window()
            return [self._CSS_Add(self._Left, self._CSS_Scale(self._Width, 0.5)), self._CSS_Add(self._Top, self._CSS_Scale(self._Height, 0.5))]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Center -> {E}')

    def Position(self, Left=None, Top=None, Right=None, Bottom=None):
        try:
            if Left is not None:
                self._Left = Left
            if Top is not None:
                self._Top = Top
            if Right is not None:
                self._Right = Right
            if Bottom is not None:
                self._Bottom = Bottom
            self._Layout_Window()
            return [self._Left, self._Top, self._Right, self._Bottom]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Position -> {E}')

    def Size(self, Width=False, Height=False):
        try:
            if Width is not False:
                self._Width = Width
            if Height is not False:
                self._Height = Height
            self._Layout_Window()
            return [self._Width, self._Height]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Size -> {E}')

    def Enlarge(self, Value=None):
        try:
            if Value is not None:
                self._Width = self._CSS_Add(self._Width, Value)
                self._Height = self._CSS_Add(self._Height, Value)
                self._Layout_Window()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Enlarge -> {E}')

    def Shrink(self, Value=None):
        try:
            if Value is not None:
                self._Width = self._CSS_Subtract(self._Width, Value)
                self._Height = self._CSS_Subtract(self._Height, Value)
                self._Layout_Window()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shrink -> {E}')

    def Box(self):
        try:
            return [self._Left, self._Top, self._Width, self._Height]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Box -> {E}')

    def Ratio(self):
        try:
            return [1, 1]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Ratio -> {E}')
