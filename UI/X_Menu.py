import ctypes
from copy import deepcopy
import sys
import time
from PIL import Image, ImageDraw
from .X_Platform import Toolkit as UI, Base as _Base
from .X_Base import _Color, _Color_Text, _Font, _PIL_To_Surface_Bitmap, _Wheel_Amount
from .X_GUI import GUI
from .X_Scrollbar import _Painted_Thumb_Drag

class _Menu_Level_Panel(UI.Panel):

    def __init__(self, Parent, Owner, Level):
        UI.Panel.__init__(self, Parent)
        self._Owner = Owner
        self._Level = Level
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_MOTION, lambda Event: Owner._On_Menu_Motion(Level, Event))
        self.Bind(UI.EVT_LEAVE_WINDOW, lambda Event: Owner._On_Menu_Leave(Level, Event))
        self.Bind(UI.EVT_LEFT_UP, lambda Event: Owner._On_Menu_Click(Level, Event))
        self.Bind(UI.EVT_MOUSEWHEEL, lambda Event: Owner._On_Menu_Wheel(Level, Event))
        self.Bind(UI.EVT_RIGHT_DOWN, lambda Event: None)
        self.Bind(UI.EVT_KEY_DOWN, self._On_Key)
        _Painted_Thumb_Drag(self, lambda:Owner._Scrollbar_Geometry(Level), lambda Position:Owner._Scroll_Level(Level, Position - Level['Offset']))

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        self._Owner._Draw_Menu(self._Level, DC)

    def _On_Key(self, Event=None):
        try:
            self._Owner._On_Menu_Key(Event, self._Level)
        except Exception:
            pass

class Menu:

    _Open_Instance = None
    _Capture_Tag = '__Native_Menu_Capture__'

    def __init__(self, Main, *Args, **Kwargs):
        self._GUI = GUI._Instance
        if self._GUI is None:
            self._GUI = GUI()
        self._Type = 'Menu'
        self._Main = Main
        self._Config = {
            'Name': False,
            'Layout': {},
            'Disable': False,
            'Font_Size': 12,
            'Font_Weight': 'normal',
            'Font_Family': 'Helvetica',
            'Foreground': '#000000',
            'Background': '#ffffff',
            'Active_Foreground': '#000000',
            'Active_Background': '#d9d9d9',
            'Border_Color': '#000000',
            'Border_Size': 1,
            'Border_Radius': 6,
            'Disabled_Foreground': '#9ca3af',
            'Separator_Color': '#e5e7eb',
            'Row_Height': 24,
            'Row_Padding_X': 8,
            'Row_Padding_Y': 0,
            'Item_Gap': 0,
            'Separator_Margin': 3,
            'Icon_Size': 0,
            'Icon_Gap': 0,
            'Arrow_Width': 18,
            'Min_Width': 0,
            'Max_Width': 320,
            'Max_Height': 600,
            'Scrollbar_Size': 10,
            'Open_Delay': 120,
            'Close_On_Click': True,
            'Topmost': True,
        }
        for Each, Value in self._Config.items():
            setattr(self, '_' + Each, deepcopy(Value))
        self._Last_Name = False
        self._Initialized = False
        self._Last_Target = None
        self._Windows = []
        self._Levels = []
        self._Hover_After = None
        self._Root = None
        self._Focus_Timer = None
        self._Capture_Timer = None
        self._Root_Binds = []
        self._Open_Time = 0
        self._Click_Away_Ready_Time = 0
        if Kwargs:
            self.Config(**Kwargs)
        self.Create()

    def __str__(self):
        return 'Native_Menu[]'

    def __repr__(self):
        return 'Native_Menu[]'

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

    def _Color(self, Value, Default='#000000'):
        try:
            if Value in [None, False, '']:
                Value = Default
            if isinstance(Value, str) and Value.lower() in ['transparent', 'transparency']:
                return Default
            return str(Value)
        except Exception:
            return Default

    def _Number(self, Value):
        try:
            if Value in [None, False, '']:
                return 0
            Text = str(Value).strip()
            if Text.endswith('px'):
                Text = Text[:-2]
            return float(Text)
        except Exception:
            return 0

    def _Int(self, Value, Default=0):
        try:
            return int(round(self._Number(Value)))
        except Exception:
            return int(Default)

    def _Font(self):
        try:
            Weight = self._GUI.Font_Weight_Value(self._Font_Weight).lower()
            if Weight in ['900', '800', '700', '600', 'bold']:
                Weight = 'bold'
            else:
                Weight = 'normal'
            return _Font(self._Font_Size, Weight, self._GUI.Font_Family_Value(self._Font_Family))
        except Exception:
            return _Font(12, 'normal', 'Helvetica')

    def _Font_Object(self):
        try:
            return self._Font()
        except Exception:
            return _Font(12, 'normal', 'Helvetica')

    def _Resolve_Master(self):
        try:
            if hasattr(self._Main, 'Widget') and callable(self._Main.Widget):
                Widget = self._Main.Widget()
                if Widget is not None:
                    return Widget
            if hasattr(self._Main, 'Body') and callable(self._Main.Body):
                Widget = self._Main.Body()
                if Widget is not None:
                    return Widget
            if hasattr(self._Main, '_Frame') and self._Main._Frame is not None:
                return self._Main._Frame
            if hasattr(self._Main, '_Widget') and self._Main._Widget is not None and not isinstance(self._Main._Widget, list):
                return self._Main._Widget
            if hasattr(self._GUI, '_Frame') and self._GUI._Frame is not None:
                return self._GUI._Frame
            return self._Main
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resolve_Master -> {E}')
            return None

    def _Resolve_Root_Window(self):
        try:
            Widget = self._Resolve_Master()
            if Widget is not None and isinstance(Widget, UI.Window):
                try:
                    Root = Widget.GetTopLevelParent()
                    if Root is not None:
                        return Root
                except Exception:
                    pass
                return Widget
            if hasattr(self._GUI, '_Frame') and self._GUI._Frame is not None:
                return self._GUI._Frame
            return Widget
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resolve_Root_Window -> {E}')
            return self._Resolve_Master()

    def _Resolve_Target(self, Widget=False):
        try:
            if Widget is not False and Widget is not None:
                if hasattr(Widget, 'Widget') and callable(Widget.Widget):
                    return Widget.Widget()
                if hasattr(Widget, 'Body') and callable(Widget.Body):
                    Body = Widget.Body()
                    if Body is not None:
                        return Body
                if hasattr(Widget, '_Widget') and Widget._Widget is not None and not isinstance(Widget._Widget, list):
                    return Widget._Widget
                if hasattr(Widget, '_Frame') and Widget._Frame is not None:
                    return Widget._Frame
                return Widget
            return self._Resolve_Master()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resolve_Target -> {E}')
            return None

    def _Rows_From_Layout(self, Layout):
        Rows = []
        try:
            if not isinstance(Layout, dict):
                return Rows
            for Key, Value in Layout.items():
                Text = str(Key)
                if isinstance(Key, str) and len(Key) > 1 and Key[0] == 'S' and Key[1:].isdigit():
                    Rows.append({'Kind': 'Separator', 'Text': '', 'Command': None, 'Layout': None, 'Enabled': False})
                elif isinstance(Value, dict):
                    Rows.append({'Kind': 'Submenu', 'Text': Text, 'Command': None, 'Layout': Value, 'Enabled': True})
                else:
                    Enabled = not (Value in [None, False, ''] and not callable(Value))
                    Rows.append({'Kind': 'Command', 'Text': Text, 'Command': self._Wrap_Command(Value), 'Layout': None, 'Enabled': Enabled})
            return Rows
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Rows_From_Layout -> {E}')
            return Rows

    def _Wrap_Command(self, Value):
        try:
            if callable(Value):
                return lambda Value=Value: Value()
            return lambda Value=Value: Value
        except Exception:
            return lambda: None

    def _Text_Extent(self, Text):
        try:
            Bitmap = UI.Bitmap(1, 1)
            DC = UI.MemoryDC(Bitmap)
            DC.SetFont(self._Font_Object())
            Size = DC.GetTextExtent(str(Text))
            DC.SelectObject(UI.NullBitmap)
            return Size
        except Exception:
            return (len(str(Text)) * self._Int(self._Font_Size, 12), self._Int(self._Row_Height, 24))

    def _Row_Metrics(self, Rows):
        Measure = None
        try:
            Row_Height = max(16, self._Int(self._Row_Height, 24))
            Pad_X = max(0, self._Int(self._Row_Padding_X, 8))
            Icon_Size = max(0, self._Int(self._Icon_Size, 0))
            Icon_Gap = max(0, self._Int(self._Icon_Gap, 0)) if Icon_Size > 0 else 0
            Arrow = max(0, self._Int(self._Arrow_Width, 18)) if any(Row.get('Kind', '') == 'Submenu' for Row in Rows if isinstance(Row, dict)) else 0
            Max_Text = 0
            Height = max(0, self._Int(self._Border_Size, 1)) * 2
            Measure = UI.MemoryDC(UI.Bitmap(1, 1))
            Measure.SetFont(self._Font_Object())
            for Row in Rows:
                if Row['Kind'] == 'Separator':
                    Height += max(1, self._Int(self._Separator_Margin, 3) * 2 + 1)
                else:
                    Max_Text = max(Max_Text, Measure.GetTextExtent(str(Row['Text']))[0])
                    Height += Row_Height + max(0, self._Int(self._Item_Gap, 0))
            Width = max(1, Pad_X + max(10, Pad_X) + Icon_Size + Icon_Gap + Max_Text + Arrow)
            Min_Width = max(0, self._Int(self._Min_Width, 0))
            Max_Width = max(1, self._Int(self._Max_Width, 320))
            Width = max(Min_Width, min(Max_Width, Width))
            Content_Height = max(1, Height)
            Height = min(Content_Height, max(100, self._Int(self._Max_Height, 600)))
            if Content_Height>Height+1:
                Width = max(Min_Width,min(Max_Width,Width+max(6,self._Int(self._Scrollbar_Size,10))+6))
            return Width, Height, Content_Height
        except Exception:
            Width = max(1, self._Int(self._Min_Width, 0))
            return Width, 100, 100
        finally:
            if Measure is not None:
                Measure.SelectObject(UI.NullBitmap)

    def _Create_Window(self, Level, X, Y, Width, Height):
        try:
            Parent = self._Resolve_Root_Window()
            if Parent is not None and not isinstance(Parent, UI.Window):
                Parent = None
            Style = UI.FRAME_NO_TASKBAR | UI.BORDER_NONE
            if bool(self._Topmost) and hasattr(UI, 'FRAME_FLOAT_ON_PARENT'):
                Style = Style | UI.FRAME_FLOAT_ON_PARENT
            Window = UI.Frame(Parent, style=Style)
            Window.SetBackgroundColour(_Color(self._Background, '#ffffff'))
            Window.SetClientSize((Width, Height))
            Window.SetPosition((int(X), int(Y)))
            Panel = _Menu_Level_Panel(Window, self, Level)
            Sizer = UI.BoxSizer(UI.VERTICAL)
            Sizer.Add(Panel, 1, UI.EXPAND)
            Window.SetSizer(Sizer)
            Panel.SetSize(Window.GetClientSize())
            Window.Layout()
            try:
                Window.Bind(UI.EVT_ACTIVATE, self._On_Window_Activate)
            except Exception:
                pass
            try:
                Window.Bind(UI.EVT_CLOSE, lambda Event: self.Close())
            except Exception:
                pass
            Level['Window'] = Window
            Level['Panel'] = Panel
            return Window, Panel
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Create_Window -> {E}')
            return None, None

    def _Apply_No_Activate(self, Window):
        if _Base == 'WB':
            Window.SetCanFocus(False)
            return True
        try:
            if not sys.platform.startswith('win'):
                return False
            Handle = self._Window_Handle(Window)
            if Handle <= 0:
                return False
            User32 = ctypes.windll.user32
            Get_Style = getattr(User32, 'GetWindowLongPtrW', User32.GetWindowLongW)
            Set_Style = getattr(User32, 'SetWindowLongPtrW', User32.SetWindowLongW)
            Style = int(Get_Style(Handle, -20))
            Style = Style | 0x08000000 | 0x00000080
            Set_Style(Handle, -20, Style)
            return True
        except Exception:
            return False

    def _Raise_No_Activate(self, Window):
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

    def _Show_No_Activate(self, Window):
        try:
            try:
                Window.Layout()
                for Child in Window.GetChildren():
                    Child.SetSize(Window.GetClientSize())
            except Exception:
                pass
            if isinstance(Window, UI.PopupWindow):
                Window.Show(True)
                return True
            self._Apply_No_Activate(Window)
            if hasattr(Window, 'ShowWithoutActivating'):
                Window.ShowWithoutActivating()
            else:
                Window.Show()
            self._Raise_No_Activate(Window)
            return True
        except Exception:
            try:
                Window.Show()
            except Exception:
                pass
            return False

    def _Show_No_Activate_Windows(self, Window):
        return self._Show_No_Activate(Window)

    def _Level_Overflow(self, Level):
        try:
            return float(Level.get('Content_Height', Level.get('Height', 0))) > float(Level.get('Height', 0)) + 1
        except Exception:
            return False

    def _Scroll_Button_Height(self, Level):
        try:
            if not self._Level_Overflow(Level):
                return 0
            return max(14, min(22, self._Int(self._Row_Height, 24)))
        except Exception:
            return 0

    def _Scroll_Max(self, Level):
        try:
            Border_Size = max(0, self._Int(self._Border_Size, 1))
            Button_Height = self._Scroll_Button_Height(Level)
            Body_Height = max(1, int(Level.get('Height', 1)) - Border_Size * 2 - Button_Height * 2)
            Content_Height = max(1, int(Level.get('Content_Height', Level.get('Height', 1))) - Border_Size * 2)
            return max(0, Content_Height - Body_Height)
        except Exception:
            return 0

    def _Clamp_Scroll(self, Level):
        try:
            Maximum = self._Scroll_Max(Level)
            Level['Offset'] = max(0, min(Maximum, self._Int(Level.get('Offset', 0), 0)))
            return Level['Offset']
        except Exception:
            Level['Offset'] = 0
            return 0

    def _Scroll_Area(self, Level):
        try:
            Border_Size = max(0, self._Int(self._Border_Size, 1))
            Button_Height = self._Scroll_Button_Height(Level)
            Top = Border_Size + Button_Height
            Bottom = max(Top + 1, int(Level.get('Height', 1)) - Border_Size - Button_Height)
            return Top, Bottom
        except Exception:
            return 0, int(Level.get('Height', 1))

    def _Redraw_Level(self, Level):
        try:
            Panel = Level.get('Panel', None)
            if Panel is not None:
                Panel.Refresh(False)
                Panel.Update()
            return True
        except Exception:
            return False

    def _Scroll_Level(self, Level, Delta):
        try:
            if not self._Level_Overflow(Level):
                return False
            Old = self._Int(Level.get('Offset', 0), 0)
            Level['Offset'] = Old + int(Delta)
            New = self._Clamp_Scroll(Level)
            if New == Old:
                return False
            Level['Hover'] = None
            self._Close_From_Level(Level.get('Index', 0) + 1)
            self._Redraw_Level(Level)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scroll_Level -> {E}')
            return False

    def _Draw_Rectangle(self, DC, X1, Y1, X2, Y2, Fill, Outline=None, Width=1, Radius=0):
        try:
            Fill_Color = _Color(Fill, '#ffffff')
            Outline_Color = _Color(Outline if Outline is not None else Fill, '#000000')
            DC.SetBrush(UI.Brush(Fill_Color))
            DC.SetPen(UI.Pen(Outline_Color, max(1, int(Width))) if Outline not in [None, False, '', 'transparent', 'transparency'] else UI.TRANSPARENT_PEN)
            X = int(round(X1))
            Y = int(round(Y1))
            W = max(1, int(round(X2 - X1)))
            H = max(1, int(round(Y2 - Y1)))
            Radius = max(0, int(Radius))
            Radius = min(Radius, max(0, int(W / 2)), max(0, int(H / 2)))
            if Radius > 0:
                GC = UI.GraphicsContext.Create(DC)
                if GC is not None:
                    GC.SetBrush(UI.Brush(Fill_Color))
                    GC.SetPen(UI.Pen(Outline_Color, max(1, int(Width))) if Outline not in [None, False, '', 'transparent', 'transparency'] else UI.TRANSPARENT_PEN)
                    GC.DrawRoundedRectangle(X, Y, W, H, Radius)
                    return True
                DC.DrawRoundedRectangle(X, Y, W, H, Radius)
            else:
                DC.DrawRectangle(X, Y, W, H)
            return True
        except Exception:
            return False

    def _Scrollbar_Geometry(self, Level):
        if not self._Level_Overflow(Level):
            return None
        Border = max(0, self._Int(self._Border_Size, 1))
        Right = Level['Width'] - Border - 3
        Left = max(Border + 2, Right - max(6, self._Int(self._Scrollbar_Size, 10)))
        Top, Bottom = self._Scroll_Area(Level)
        Track = UI.Rect(Left, Top, Right - Left, Bottom - Top)
        Content = max(1, Level['Content_Height'] - Border * 2)
        Length = min(Track.height, max(18, round(Track.height ** 2 / Content)))
        Maximum = self._Scroll_Max(Level)
        Thumb_Top = Top + round((Track.height - Length) * self._Clamp_Scroll(Level) / max(1, Maximum))
        return Track, UI.Rect(Left, Thumb_Top, Track.width, Length), Maximum

    def _Draw_Scroll_Controls(self, DC, Level, Width, Height):
        try:
            if not self._Level_Overflow(Level):
                return False
            Border_Size = max(0, self._Int(self._Border_Size, 1))
            Button_Height = self._Scroll_Button_Height(Level)
            Bg = self._Color(self._Background, '#ffffff')
            Active = self._Color(self._Foreground, '#000000')
            Disabled = self._Color(self._Disabled_Foreground, '#9ca3af')
            Offset = self._Clamp_Scroll(Level)
            Maximum = self._Scroll_Max(Level)
            Top_Y1 = Border_Size
            Top_Y2 = Border_Size + Button_Height
            Bottom_Y1 = Height - Border_Size - Button_Height
            Bottom_Y2 = Height - Border_Size
            self._Draw_Rectangle(DC, Border_Size, Top_Y1, Width - Border_Size, Top_Y2, Bg, Bg, 1)
            self._Draw_Rectangle(DC, Border_Size, Bottom_Y1, Width - Border_Size, Bottom_Y2, Bg, Bg, 1)
            CX = Width / 2
            Top_Color = Active if Offset > 0 else Disabled
            Bottom_Color = Active if Offset < Maximum else Disabled
            DC.SetBrush(UI.Brush(_Color(Top_Color, '#000000')))
            DC.SetPen(UI.Pen(_Color(Top_Color, '#000000'), 1))
            DC.DrawPolygon([(int(CX - 5), int(Top_Y2 - 5)), (int(CX + 5), int(Top_Y2 - 5)), (int(CX), int(Top_Y1 + 5))])
            DC.SetBrush(UI.Brush(_Color(Bottom_Color, '#000000')))
            DC.SetPen(UI.Pen(_Color(Bottom_Color, '#000000'), 1))
            DC.DrawPolygon([(int(CX - 5), int(Bottom_Y1 + 5)), (int(CX + 5), int(Bottom_Y1 + 5)), (int(CX), int(Bottom_Y2 - 5))])
            Track, Thumb, Maximum = self._Scrollbar_Geometry(Level)
            Thumb_Color = self._Color(self._Separator_Color, '#e5e7eb')
            self._Draw_Rectangle(DC, Track.x, Track.y, Track.x + Track.width, Track.y + Track.height, Bg, Thumb_Color, 1)
            self._Draw_Rectangle(DC, Thumb.x, Thumb.y, Thumb.x + Thumb.width, Thumb.y + Thumb.height, Thumb_Color, Thumb_Color, 1)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Scroll_Controls -> {E}')
            return False

    def _Draw_Border(self, Level, DC, Size):
        if not Size:
            return
        Width,Height = Level['Width'],Level['Height']
        Radius = min(max(0,self._Int(self._Border_Radius)),Width//2,Height//2)
        Color = _Color_Text(self._Border_Color)
        Background = _Color_Text(self._Background,'#ffffff')
        Key = (Width,Height,Radius,Size,Color,Background)
        if Level.get('Border_Key')!=Key:
            # Keep the entire outline inside the last pixel on each side.
            Frame = Image.new('RGBA',(Width,Height),Background)
            ImageDraw.Draw(Frame).rounded_rectangle((0,0,Width-1,Height-1),Radius,
                fill=(0,0,0,0),outline=Color,width=Size)
            Level['Border_Bitmap'] = _PIL_To_Surface_Bitmap(Frame)
            Level['Border_Key'] = Key
        DC.DrawBitmap(Level['Border_Bitmap'],0,0,True)

    def _Draw_Menu(self, Level, DC):
        try:
            Rows = Level['Rows']
            Width = Level['Width']
            Height = Level['Height']
            Offset = self._Clamp_Scroll(Level)
            DC.SetBackground(UI.Brush(_Color(self._Background, '#ffffff')))
            DC.Clear()
            Border_Size = max(0, self._Int(self._Border_Size, 1))
            Body_Top, Body_Bottom = self._Scroll_Area(Level)
            Content_Right = self._Scrollbar_Geometry(Level)[0].x-3 if self._Level_Overflow(Level) else Width
            Text_Right = Content_Right-max(10,self._Int(self._Row_Padding_X,8))-(max(0,self._Int(self._Arrow_Width,18)) if any(Row.get('Kind')=='Submenu' for Row in Rows) else 0)
            Y = (Body_Top if self._Level_Overflow(Level) else Border_Size) - Offset
            Level['Boxes'] = []
            Font = self._Font()
            DC.SetFont(Font)
            Text_H = max(1, DC.GetTextExtent('Ag')[1])
            try:
                DC.SetClippingRegion(0, Body_Top, max(1,Content_Right), max(1, Body_Bottom - Body_Top))
            except Exception:
                pass
            for Index, Row in enumerate(Rows):
                Row_Advance = max(0, self._Int(self._Separator_Margin, 3)) * 2 + 1 if Row['Kind'] == 'Separator' else max(16, self._Int(self._Row_Height, 24)) + max(0, self._Int(self._Item_Gap, 0))
                if Y + Row_Advance <= Body_Top or Y >= Body_Bottom:
                    Level['Boxes'].append((-1, -1, -1, -1))
                    Y += Row_Advance
                    continue
                if Row['Kind'] == 'Separator':
                    Margin = max(0, self._Int(self._Separator_Margin, 3))
                    Line_Y = Y + Margin
                    DC.SetPen(UI.Pen(_Color(self._Separator_Color, '#e5e7eb'), 1))
                    DC.DrawLine(max(6, self._Int(self._Row_Padding_X, 8)), int(Line_Y), Width - max(6, self._Int(self._Row_Padding_X, 8)), int(Line_Y))
                    Box = (0, Y, Width, Y + Margin * 2 + 1)
                    Y += Margin * 2 + 1
                else:
                    Row_Height = max(16, self._Int(self._Row_Height, 24))
                    Box = (Border_Size, Y, Width - Border_Size, Y + Row_Height)
                    if Index == Level.get('Hover', None):
                        self._Draw_Rectangle(DC, Box[0], Box[1], Box[2], Box[3], self._Active_Background, self._Active_Background, 1)
                    Text_Color = self._Color(self._Foreground, '#000000') if Row.get('Enabled', True) else self._Color(self._Disabled_Foreground, '#9ca3af')
                    Text_X = max(0, self._Int(self._Row_Padding_X, 8)) + max(0, self._Int(self._Icon_Size, 0)) + (max(0, self._Int(self._Icon_Gap, 0)) if self._Int(self._Icon_Size, 0) > 0 else 0)
                    Draw_Icon = getattr(self,"_Draw_Icon",None)
                    if Draw_Icon and self._Icon_Size:
                        DC.SetPen(UI.Pen(_Color(Text_Color,"#000000"),1))
                        Draw_Icon(DC,Row["Text"],int(self._Row_Padding_X),int(Y+(Row_Height-self._Icon_Size)/2))
                    DC.SetTextForeground(_Color(Text_Color, '#000000'))
                    Text = UI.Control.Ellipsize(str(Row['Text']),DC,UI.ELLIPSIZE_END,max(1,int(Text_Right-Text_X)))
                    DC.DrawText(Text, int(Text_X), int(Y + (Row_Height - Text_H) / 2))
                    if Row['Kind'] == 'Submenu':
                        Arrow = '>'
                        Arrow_W, Arrow_H = DC.GetTextExtent(Arrow)
                        DC.DrawText(Arrow, int(Content_Right - max(10, self._Int(self._Row_Padding_X, 8)) - Arrow_W), int(Y + (Row_Height - Arrow_H) / 2))
                    Y += Row_Height + max(0, self._Int(self._Item_Gap, 0))
                if Box[3] > Body_Top and Box[1] < Body_Bottom:
                    Level['Boxes'].append(Box)
                else:
                    Level['Boxes'].append((-1, -1, -1, -1))
            try:
                DC.DestroyClippingRegion()
            except Exception:
                pass
            self._Draw_Scroll_Controls(DC, Level, Width, Height)
            # Hover fills and scroll controls must stay behind the outline.
            self._Draw_Border(Level,DC,Border_Size)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Menu -> {E}')
            return False

    def _Rounded_Rectangle(self, Canvas, X1, Y1, X2, Y2, Radius, **Kwargs):
        return True

    def _Open_Level(self, Layout, X, Y, Level_Index=0, Direction=1):
        try:
            self._Close_From_Level(Level_Index)
            Rows = self._Rows_From_Layout(Layout)
            if len(Rows) <= 0:
                return False
            Width, Height, Content_Height = self._Row_Metrics(Rows)
            Geometry = self._Screen_Geometry(X, Y)
            Width = min(Width, max(1, int(Geometry.width)))
            Height = min(Height, max(1, int(Geometry.height)))
            X, Y = self._Fit_To_Screen(X, Y, Width, Height)
            Level = {'Window': None, 'Panel': None, 'Layout': Layout, 'Rows': Rows, 'Width': Width, 'Height': Height, 'Content_Height': Content_Height, 'Boxes': [], 'Hover': None, 'Index': Level_Index, 'Offset': 0, 'Direction': -1 if int(Direction) < 0 else 1}
            Window, Panel = self._Create_Window(Level, X, Y, Width, Height)
            if Window is None or Panel is None:
                return False
            self._Levels.append(Level)
            self._Windows.append(Window)
            self._Show_No_Activate(Window)
            self._Redraw_Level(Level)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Open_Level -> {E}')
            return False

    def _Screen_Geometry(self, X, Y):
        try:
            Display_Index = UI.Display.GetFromPoint(UI.Point(int(X), int(Y)))
            if Display_Index == UI.NOT_FOUND:
                Display_Index = 0
            return UI.Display(Display_Index).GetClientArea()
        except Exception:
            try:
                return UI.Display(0).GetClientArea()
            except Exception:
                return UI.Rect(0, 0, 100000, 100000)

    def _Fit_To_Screen(self, X, Y, Width, Height):
        try:
            X = int(X)
            Y = int(Y)
            Geometry = self._Screen_Geometry(X, Y)
            if X + Width > Geometry.x + Geometry.width:
                X = max(Geometry.x, Geometry.x + Geometry.width - Width - 2)
            if Y + Height > Geometry.y + Geometry.height:
                Y = max(Geometry.y, Geometry.y + Geometry.height - Height - 2)
            if X < Geometry.x:
                X = Geometry.x
            if Y < Geometry.y:
                Y = Geometry.y
            return X, Y
        except Exception:
            return int(X), int(Y)

    def _Submenu_Position(self, Level, Box, Layout):
        try:
            Rows = self._Rows_From_Layout(Layout)
            Width, Height, Content_Height = self._Row_Metrics(Rows)
            Position = Level['Window'].GetScreenPosition()
            Parent_Left = int(Position.x)
            Parent_Top = int(Position.y)
            Parent_Width = int(Level.get('Width', 0))
            Right_X = Parent_Left + Parent_Width
            Body_Top, Body_Bottom = self._Scroll_Area(Level)
            Y = Parent_Top + max(Body_Top, min(Body_Bottom - 1, int(Box[1])))
            Geometry = self._Screen_Geometry(Parent_Left, Y)
            Width = min(Width, max(1, int(Geometry.width)))
            Left_X = Parent_Left - Width
            Screen_Left = int(Geometry.x)
            Screen_Right = int(Geometry.x + Geometry.width)
            Fits_Right = Right_X + Width <= Screen_Right
            Fits_Left = Left_X >= Screen_Left
            Prefer = int(Level.get('Direction', 1) or 1)
            Direction = 1 if Prefer >= 0 else -1
            if Direction >= 0 and not Fits_Right and Fits_Left:
                Direction = -1
            elif Direction < 0 and not Fits_Left and Fits_Right:
                Direction = 1
            elif not Fits_Right and not Fits_Left:
                Left_Space = max(0, Parent_Left - Screen_Left)
                Right_Space = max(0, Screen_Right - (Parent_Left + Parent_Width))
                Direction = -1 if Left_Space >= Right_Space else 1
            X = Left_X if Direction < 0 else Right_X
            return X, Y, Direction
        except Exception:
            Position = Level['Window'].GetScreenPosition()
            return Position.x + Level['Width'], Position.y + int(Box[1]), 1

    def _Row_Index_At(self, Level, Y):
        try:
            Body_Top, Body_Bottom = self._Scroll_Area(Level)
            if Y < Body_Top or Y >= Body_Bottom:
                return None
            for Index, Box in enumerate(Level.get('Boxes', [])):
                if Box[3] > Box[1] and Y >= Box[1] and Y < Box[3]:
                    return Index
            return None
        except Exception:
            return None

    def _On_Menu_Motion(self, Level, Event):
        try:
            Index = self._Row_Index_At(Level, Event.GetY())
            if self._Level_Overflow(Level):
                Border_Size = max(0, self._Int(self._Border_Size, 1))
                Track_Right = int(Level.get('Width', 1)) - Border_Size - 3
                Track_Left = max(Border_Size + 2, Track_Right - max(6, self._Int(self._Scrollbar_Size, 10)))
                if Track_Left <= Event.GetX() <= Track_Right:
                    Index = None
            if Index == Level.get('Hover', None):
                return
            Level['Hover'] = Index
            self._Redraw_Level(Level)
            self._Cancel_Hover_After()
            if Index is None:
                return
            Row = Level['Rows'][Index]
            if Row['Kind'] == 'Submenu' and Row.get('Enabled', True):
                Delay = max(0, self._Int(self._Open_Delay, 120))
                self._Hover_After = UI.CallLater(Delay, lambda Level=Level, Index=Index: self._Open_Submenu(Level, Index))
            else:
                self._Close_From_Level(Level['Index'] + 1)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Menu_Motion -> {E}')

    def _On_Menu_Leave(self, Level, Event):
        try:
            return None
        except Exception:
            return None

    def _On_Menu_Click(self, Level, Event):
        try:
            Y = Event.GetY()
            if self._Level_Overflow(Level):
                Button_Height = self._Scroll_Button_Height(Level)
                Border_Size = max(0, self._Int(self._Border_Size, 1))
                Step = max(self._Int(self._Row_Height, 24) * 3, 48)
                if Y <= Border_Size + Button_Height:
                    self._Scroll_Level(Level, -Step)
                    return None
                if Y >= int(Level.get('Height', 1)) - Border_Size - Button_Height:
                    self._Scroll_Level(Level, Step)
                    return None
                Track_Right = int(Level.get('Width', 1)) - Border_Size - 3
                Track_Left = max(Border_Size + 2, Track_Right - max(6, self._Int(self._Scrollbar_Size, 10)))
                if Track_Left <= Event.GetX() <= Track_Right:
                    Top, Bottom = self._Scroll_Area(Level)
                    Offset = self._Scroll_Max(Level) * float(Y - Top) / max(1, Bottom - Top - 1)
                    self._Scroll_Level(Level, int(round(Offset)) - self._Int(Level.get('Offset', 0), 0))
                    return None
            Index = self._Row_Index_At(Level, Y)
            if Index is None:
                return None
            Row = Level['Rows'][Index]
            if not Row.get('Enabled', True):
                return None
            if Row['Kind'] == 'Submenu':
                self._Open_Submenu(Level, Index)
                return None
            if Row['Kind'] == 'Command':
                Command = Row.get('Command', None)
                if self._Close_On_Click:
                    self.Close()
                if callable(Command):
                    Command()
                return None
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Menu_Click -> {E}')
            return None

    def _On_Menu_Wheel(self, Level, Event):
        try:
            Step = max(self._Int(self._Row_Height, 24) * 3, 48)
            Amount = _Wheel_Amount(self, Event, Scale=Step, Key=('Menu', Level.get('Index', 0)))
            if Amount == 0:
                return None
            self._Scroll_Level(Level, -Amount)
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Menu_Wheel -> {E}')
            return None

    def _On_Menu_Key(self, Event=None, Level=None):
        try:
            if Event is None or not self._Levels:
                if Event is not None:
                    Event.Skip()
                return False
            Key = Event.GetKeyCode()
            if Key == UI.WXK_ESCAPE:
                self.Close()
                return True
            Level = Level if Level is not None else self._Levels[-1]
            Top, Bottom = self._Scroll_Area(Level)
            Step = max(16, self._Int(self._Row_Height, 24))
            Amounts = {UI.WXK_UP:-Step, UI.WXK_DOWN:Step, UI.WXK_PAGEUP:Top - Bottom, UI.WXK_PAGEDOWN:Bottom - Top, UI.WXK_HOME:-self._Scroll_Max(Level), UI.WXK_END:self._Scroll_Max(Level)}
            if Key in Amounts and not Event.AltDown() and not Event.ControlDown():
                self._Scroll_Level(Level, Amounts[Key])
                return True
            Event.Skip()
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _On_Menu_Key -> {E}')
            return False

    def _Root_Menu_Wheel(self, Event=None):
        try:
            # Non-activating menus keep keyboard focus in the parent application.
            Position = UI.GetMousePosition()
            for Level in reversed(self._Levels):
                Window = Level.get('Window', None)
                if Window is not None and Window.GetScreenRect().Contains(Position):
                    return self._On_Menu_Wheel(Level, Event)
            if Event is not None:
                Event.Skip()
            return None
        except Exception:
            if Event is not None:
                Event.Skip()
            return None

    def _Open_Submenu(self, Level, Index):
        try:
            if Index is None or Index < 0 or Index >= len(Level['Rows']):
                return False
            Row = Level['Rows'][Index]
            if Row['Kind'] != 'Submenu':
                return False
            Box = Level['Boxes'][Index]
            Layout = Row.get('Layout', {})
            X, Y, Direction = self._Submenu_Position(Level, Box, Layout)
            return self._Open_Level(Layout, X, Y, Level['Index'] + 1, Direction=Direction)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Open_Submenu -> {E}')
            return False

    def _Cancel_Hover_After(self):
        try:
            if self._Hover_After is not None:
                try:
                    self._Hover_After.Stop()
                except Exception:
                    pass
                self._Hover_After = None
        except Exception:
            pass

    def _Close_From_Level(self, Level_Index):
        try:
            self._Cancel_Hover_After()
            while len(self._Levels) > Level_Index:
                Level = self._Levels.pop()
                Window = Level.get('Window', None)
                if Window in self._Windows:
                    self._Windows.remove(Window)
                try:
                    if Window is not None:
                        Window.Destroy()
                except Exception:
                    pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Close_From_Level -> {E}')
            return False

    def _Point_Inside_Menu(self, X, Y):
        try:
            for Window in list(self._Windows):
                try:
                    Position = Window.GetScreenPosition()
                    Size = Window.GetSize()
                    if X >= Position.x and X <= Position.x + Size.width and Y >= Position.y and Y <= Position.y + Size.height:
                        return True
                except Exception:
                    pass
            return False
        except Exception:
            return False

    def _Install_Click_Away(self):
        try:
            Root = self._Resolve_Root_Window()
            self._Root = Root
            self._Restore_Click_Away()
            self._Open_Time = int(time.time() * 1000)
            self._Click_Away_Ready_Time = self._Open_Time + 260
            self._Bind_Click_Away(Root)
            self._Bind_Root_Activate(Root)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Install_Click_Away -> {E}')
            return False

    def _Bind_Click_Away(self, Widget):
        try:
            if Widget is None or not isinstance(Widget, UI.Window):
                return False
            for Binder in [UI.EVT_LEFT_DOWN, UI.EVT_RIGHT_DOWN]:
                def Handler(Event=None, self=self):
                    return self._Root_Mouse_Down(Event)
                try:
                    Widget.Bind(Binder, Handler)
                    self._Root_Binds.append((Widget, Binder, Handler))
                except Exception:
                    pass
            Wheel_Handler = self._Root_Menu_Wheel
            Widget.Bind(UI.EVT_MOUSEWHEEL, Wheel_Handler)
            self._Root_Binds.append((Widget, UI.EVT_MOUSEWHEEL, Wheel_Handler))
            for Child in Widget.GetChildren():
                self._Bind_Click_Away(Child)
            return True
        except Exception:
            return False

    def _Bind_Root_Activate(self, Widget):
        try:
            if Widget is None or not isinstance(Widget, UI.Window):
                return False
            def Handler(Event=None, self=self):
                return self._Root_Activate(Event)
            Widget.Bind(UI.EVT_ACTIVATE, Handler)
            self._Root_Binds.append((Widget, UI.EVT_ACTIVATE, Handler))
            Key_Handler = self._On_Menu_Key
            Widget.Bind(UI.EVT_CHAR_HOOK, Key_Handler)
            self._Root_Binds.append((Widget, UI.EVT_CHAR_HOOK, Key_Handler))
            return True
        except Exception:
            return False

    def _Apply_Capture_Tag(self, Widget):
        return True

    def _Schedule_Capture_Refresh(self):
        return self._Schedule_Focus_Watch()

    def _Schedule_Focus_Watch(self):
        try:
            if len(self._Windows) <= 0:
                return False
            if self._Focus_Timer is not None:
                try:
                    self._Focus_Timer.Stop()
                except Exception:
                    pass
            self._Focus_Timer = UI.CallLater(80, self._Focus_Watch)
            return True
        except Exception:
            return False

    def _Focus_Watch(self):
        try:
            if len(self._Windows) <= 0:
                return False
            Mouse = UI.GetMouseState()
            Position = UI.GetMousePosition()
            Now = int(time.time() * 1000)
            if Now >= self._Click_Away_Ready_Time and self._Foreground_Is_Other_Window():
                self.Close()
                return True
            if Now >= self._Click_Away_Ready_Time and (Mouse.LeftIsDown() or Mouse.RightIsDown()) and not self._Point_Inside_Menu(Position.x, Position.y):
                self.Close()
                return True
            self._Schedule_Focus_Watch()
            return True
        except Exception:
            try:
                self._Schedule_Focus_Watch()
            except Exception:
                pass
            return False

    def _Foreground_Is_Other_Window(self):
        if _Base == 'WB':
            return not self._GUI._App.connected
        try:
            if not sys.platform.startswith('win') or len(self._Windows) <= 0:
                return False
            GetForeground = ctypes.windll.user32.GetForegroundWindow
            GetForeground.restype = ctypes.c_void_p
            Foreground = int(GetForeground() or 0)
            if Foreground == 0:
                return False
            Windows = list(self._Windows)
            Root = self._Root if isinstance(self._Root, UI.Window) else self._Resolve_Root_Window()
            if Root is not None:
                Windows.append(Root)
            for Window in Windows:
                Handle = self._Window_Handle(Window)
                if Handle <= 0:
                    continue
                if Foreground == Handle:
                    return False
                try:
                    if ctypes.windll.user32.IsChild(Handle, Foreground):
                        return False
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def _Window_Handle(self, Window):
        try:
            if Window is None or not isinstance(Window, UI.Window):
                return 0
            return int(Window.GetHandle())
        except Exception:
            return 0

    def _On_Window_Activate(self, Event=None):
        try:
            if Event is not None and not Event.GetActive():
                UI.CallLater(30, self._Close_If_Focus_Left)
            Event.Skip()
        except Exception:
            pass

    def _Root_Activate(self, Event=None):
        try:
            if Event is not None and not Event.GetActive():
                UI.CallLater(30, self._Close_If_Focus_Left)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Root_Mouse_Down(self, Event=None):
        try:
            if int(time.time() * 1000) < self._Click_Away_Ready_Time:
                if Event is not None:
                    Event.Skip()
                return None
            Source = Event.GetEventObject() if Event is not None else None
            Position = getattr(Event,'_Screen_Point',None)
            if Position is None:
                Position = Source.ClientToScreen(Event.GetPosition()) if Source else UI.GetMousePosition()
            if not self._Point_Inside_Menu(Position.x, Position.y):
                self.Close()
            if Event is not None:
                Event.Skip()
            return None
        except Exception:
            try:
                if Event is not None:
                    Event.Skip()
            except Exception:
                pass
            return None

    def _Root_Left_Click(self, Event):
        try:
            if int(time.time() * 1000) < self._Click_Away_Ready_Time:
                return None
            Position = UI.GetMousePosition()
            if self._Point_Inside_Menu(Position.x, Position.y):
                return None
            self.Close()
            return None
        except Exception:
            return None

    def _Capture_Left_Click(self, Event):
        return self._Root_Left_Click(Event)

    def _Capture_Right_Click(self, Event):
        return self._Root_Left_Click(Event)

    def _Capture_Escape(self, Event=None):
        try:
            self.Close()
            return None
        except Exception:
            return None

    def _Root_Focus_Out(self, Event=None):
        return None

    def _Close_If_Focus_Left(self):
        try:
            if len(self._Windows) <= 0:
                return False
            if int(time.time() * 1000) < self._Click_Away_Ready_Time:
                return False
            Position = UI.GetMousePosition()
            if not self._Point_Inside_Menu(Position.x, Position.y):
                self.Close()
            return True
        except Exception:
            return False

    def _Pointer_Inside_Menu(self):
        try:
            Position = UI.GetMousePosition()
            return self._Point_Inside_Menu(Position.x, Position.y)
        except Exception:
            return False

    def _Restore_Click_Away(self):
        try:
            for Timer in [self._Capture_Timer, self._Focus_Timer]:
                try:
                    if Timer is not None:
                        Timer.Stop()
                except Exception:
                    pass
            self._Capture_Timer = None
            self._Focus_Timer = None
            for Widget, Binder, Handler in list(self._Root_Binds):
                try:
                    Widget.Unbind(Binder, handler=Handler)
                except Exception:
                    pass
            self._Root_Binds = []
            return True
        except Exception:
            return False

    def Create(self):
        try:
            self._Initialized = True
            self._Sync_Name()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Create -> {E}')
            return self

    def Delete(self):
        try:
            if self._Last_Name:
                if self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                    del self._Main.__dict__[self._Last_Name]
                self._Last_Name = False
            self.Close()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')
            return False

    def Close(self):
        try:
            self._Cancel_Hover_After()
            self._Close_From_Level(0)
            self._Restore_Click_Away()
            if self._GUI._Open_Menu is self:
                self._GUI._Open_Menu = None
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Close -> {E}')
            return False

    def Get(self):
        try:
            return self._Layout
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')
            return {}

    def Set(self, Value=False):
        try:
            if Value is not False:
                self._Layout = Value if isinstance(Value, dict) else {}
            return self._Layout
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return {}

    def Open(self, Widget=False, Left=False, Top=False, Event=False):
        try:
            if self._Disable:
                return False
            if not isinstance(self._Layout, dict) or len(self._Layout) == 0:
                return False
            if self._GUI._Open_Menu is not None and self._GUI._Open_Menu is not self:
                try:
                    self._GUI._Open_Menu.Close()
                except Exception:
                    pass
            self.Close()
            Target = self._Resolve_Target(Widget)
            Root = self._Resolve_Master()
            self._Root = Root
            if Event is not False and Event is not None and hasattr(Event, 'x_root') and hasattr(Event, 'y_root'):
                X = Event.x_root
                Y = Event.y_root
            elif Event is not False and Event is not None and hasattr(Event, 'Root_X') and hasattr(Event, 'Root_Y'):
                X = Event.Root_X
                Y = Event.Root_Y
            elif Event is not False and Event is not None and hasattr(Event, 'X_Root') and hasattr(Event, 'Y_Root'):
                X = Event.X_Root
                Y = Event.Y_Root
            elif Left is not False and Top is not False:
                X = int(self._Number(Left))
                Y = int(self._Number(Top))
            elif Target is not None and isinstance(Target, UI.Window):
                Position = Target.GetScreenPosition()
                Size = Target.GetSize()
                X = Position.x
                Y = Position.y + Size.height
            else:
                Position = UI.GetMousePosition()
                X = Position.x
                Y = Position.y
            self._Install_Click_Away()
            Result = self._Open_Level(self._Layout, X, Y, 0)
            if Result:
                self._GUI._Open_Menu = self
                # The watcher needs a live window before it can start.
                self._Schedule_Focus_Watch()
            else:
                self._Restore_Click_Away()
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Open -> {E}')
            return False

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
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    Value = Input[Each]
                    if str(Value).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Value = '#ffffff'
                        else:
                            Value = '#000000'
                    setattr(self, '_' + Each, Value)
            if Name_Changed:
                self._Sync_Name()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return self
