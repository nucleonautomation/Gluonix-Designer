from types import SimpleNamespace
import math
import time
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Color_Text, _Font, _Text, _Wheel_Amount

class _Select_Popup_Panel(UI.Panel):

    def __init__(self, Parent, Owner):
        UI.Panel.__init__(self, Parent)
        self._Owner = Owner
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_MOTION, Owner._Popup_Motion)
        self.Bind(UI.EVT_LEAVE_WINDOW, Owner._Popup_Clear_Hover)
        self.Bind(UI.EVT_LEFT_DOWN, Owner._Popup_Click)
        self.Bind(UI.EVT_LEFT_UP, Owner._Popup_Release)
        self.Bind(UI.EVT_MOUSE_CAPTURE_LOST, Owner._Popup_Capture_Lost)
        self.Bind(UI.EVT_WINDOW_DESTROY, Owner._Popup_Capture_Lost)
        self.Bind(UI.EVT_MOUSEWHEEL, Owner._Popup_Mouse_Wheel)
        self.Bind(UI.EVT_KEY_DOWN, self._Key)

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        self._Owner._Draw_Popup(DC, self.GetClientSize())

    def _Key(self, Event=None):
        try:
            if Event.GetKeyCode() == UI.WXK_ESCAPE:
                self._Owner._Close_Popup()
                return
            Event.Skip()
        except Exception:
            pass

class Select(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Foreground': '#000000',
        'Border_Color': '#000000',
        'Highlight_Background_Color': '#aed6f1',
        'Highlight_Foreground_Color': '#000000',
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
        'Align': 'left',
        'Font_Size': 12,
        'Popup_Font_Size': False,
        'Font_Weight': 'normal',
        'Font_Family': 'Helvetica',
        'Option_Padding_X': 10,
        'Option_Padding_Y': 5,
        'Height_List': 0,
        'Popup_Max_Height': 350,
        'Disable': False,
        'Values': [],
        'Value': None,
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
        'Popup_Hover_Background': False,
        'Popup_Hover_Foreground': False,
        'Padding': '0 10px',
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

    def __init__(self, Main, *args, **kwargs):
        self._Current = None
        self._Hover_Active = False
        self._Popup = None
        self._Popup_Panel = None
        self._Popup_Visible = False
        self._Popup_Hover_Index = None
        self._Popup_Scroll_Offset = 0
        self._Popup_Scroll_Drag = None
        self._Popup_Row_Height_Cache = 28
        self._Root_Binds = []
        self._Click_Away_Ready_Time = 0
        self._Focus_Timer = None
        super().__init__(Main, *args, **kwargs)

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Open_Popup)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
        return Widget

    def _Int(self, Value, Default=0):
        try:
            return int(round(self._Number(Value)))
        except Exception:
            return int(Default)

    def _Color(self, Value, Default='#000000'):
        try:
            return _Color_Text(Value, Default)
        except Exception:
            return Default

    def _Base_Background(self):
        try:
            return Base_Widget._Get_Background(self)
        except Exception:
            return '#F0F0F0'

    def _Base_Foreground(self):
        try:
            return Base_Widget._Get_Foreground(self)
        except Exception:
            return '#000000'

    def _Base_Border_Color(self):
        try:
            return Base_Widget._Get_Border_Color(self)
        except Exception:
            return '#000000'

    def _Hover_Defined(self, Value):
        return Value not in [None, False, '']

    def _Get_Hover_Background(self):
        if not hasattr(self, '_Hover_Background') or self._Hover_Background in [None, False, '']:
            return self._Base_Background()
        return self._Color(self._Hover_Background, self._Base_Background())

    def _Get_Hover_Foreground(self):
        if not hasattr(self, '_Hover_Foreground') or self._Hover_Foreground in [None, False, '']:
            return self._Base_Foreground()
        return self._Color(self._Hover_Foreground, self._Base_Foreground())

    def _Get_Hover_Border_Color(self):
        if not hasattr(self, '_Hover_Border_Color') or self._Hover_Border_Color in [None, False, '']:
            return self._Base_Border_Color()
        return self._Color(self._Hover_Border_Color, self._Base_Border_Color())

    def _Get_Select_Background(self):
        if getattr(self, '_Hover_Active', False) and self._Hover_Defined(getattr(self, '_Hover_Background', False)):
            return self._Get_Hover_Background()
        return self._Base_Background()

    def _Get_Select_Foreground(self):
        if getattr(self, '_Hover_Active', False) and self._Hover_Defined(getattr(self, '_Hover_Foreground', False)):
            return self._Get_Hover_Foreground()
        return self._Base_Foreground()

    def _Get_Select_Border_Color(self):
        if getattr(self, '_Hover_Active', False) and self._Hover_Defined(getattr(self, '_Hover_Border_Color', False)):
            return self._Get_Hover_Border_Color()
        return self._Base_Border_Color()

    def _Get_Popup_Hover_Background(self):
        if self._Hover_Defined(getattr(self, '_Popup_Hover_Background', False)):
            return self._Color(self._Popup_Hover_Background, self._Get_Hover_Background())
        return self._Get_Hover_Background()

    def _Get_Popup_Hover_Foreground(self):
        if self._Hover_Defined(getattr(self, '_Popup_Hover_Foreground', False)):
            return self._Color(self._Popup_Hover_Foreground, self._Get_Hover_Foreground())
        return self._Get_Hover_Foreground()

    def _Get_Background(self):
        return self._Get_Select_Background()

    def _Get_Foreground(self):
        return self._Get_Select_Foreground()

    def _Get_Border_Color(self):
        return self._Get_Select_Border_Color()

    def _Popup_Selected_Background(self):
        try:
            return self._Color(self._Highlight_Background_Color, self._Base_Background())
        except Exception:
            return '#aed6f1'

    def _Popup_Selected_Foreground(self):
        try:
            return self._Color(self._Highlight_Foreground_Color, self._Base_Foreground())
        except Exception:
            return '#000000'

    def _Values_From_Input(self, Value):
        try:
            if Value is None or Value is False:
                return []
            if isinstance(Value, str):
                if '/' in Value:
                    return [Each for Each in Value.split('/') if Each != '']
                return [Value]
            if isinstance(Value, (list, tuple, set)):
                return list(Value)
            return [Value]
        except Exception:
            return []

    def _Safe_Value(self, Value):
        try:
            if Value in self._Values:
                return Value
            if len(self._Values) > 0:
                return self._Values[0]
            return None
        except Exception:
            return None

    def _Font_Object(self, Popup=False):
        try:
            Size = self._Font_Size
            if Popup and getattr(self, '_Popup_Font_Size', False) not in [None, False, '', 0]:
                Size = self._Popup_Font_Size
            return _Font(Size, self._Font_Weight, self._Font_Family)
        except Exception:
            return _Font(12, 'normal', 'Helvetica')

    def _Text_Extent(self, Text, Popup=False):
        try:
            Bitmap = UI.Bitmap(1, 1)
            DC = UI.MemoryDC(Bitmap)
            DC.SetFont(self._Font_Object(Popup))
            Size = DC.GetTextExtent(_Text(Text))
            DC.SelectObject(UI.NullBitmap)
            return Size
        except Exception:
            return (len(_Text(Text)) * 8, 16)

    def _Padding_Number(self, Value, Index=0):
        try:
            if isinstance(Value, str):
                Parts = Value.strip().split()
                if len(Parts) == 0:
                    Text = '0'
                elif len(Parts) == 1:
                    Text = Parts[0]
                else:
                    Text = Parts[min(Index, len(Parts) - 1)]
                if Text.endswith('px'):
                    Text = Text[:-2]
                return int(round(float(Text)))
            return int(round(float(Value)))
        except Exception:
            return 0

    def _Padding_X(self):
        try:
            Value = getattr(self, '_Padding', '0 10px')
            if isinstance(Value, str) and len(Value.strip().split()) > 1:
                return max(0, self._Padding_Number(Value, 1))
            return max(0, self._Padding_Number(Value, 0))
        except Exception:
            return 10

    def _Align_Mode(self):
        try:
            Value = str(self._Align).strip().lower()
            if Value in ['right', 'e', 'east']:
                return 'right'
            if Value in ['center', 'centre', 'c']:
                return 'center'
            return 'left'
        except Exception:
            return 'left'

    def _Option_Padding_X_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Option_Padding_X', 10))))
        except Exception:
            return 10

    def _Option_Padding_Y_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Option_Padding_Y', 5))))
        except Exception:
            return 5

    def _Popup_Row_Height(self, DC=None):
        try:
            Font = self._Font_Object(Popup=True)
            if DC is not None:
                DC.SetFont(Font)
                Text_Height = DC.GetTextExtent('Hg')[1]
            else:
                Text_Height = self._Text_Extent('Hg', Popup=True)[1]
            Height = max(22, int(Text_Height) + self._Option_Padding_Y_Value() * 2)
            self._Popup_Row_Height_Cache = Height
            return Height
        except Exception:
            return max(22, int(getattr(self, '_Popup_Row_Height_Cache', 28)))

    def _Popup_Size_Info(self):
        try:
            Border_Size = self._Get_Popup_Border_Size()
            Row_Height = self._Popup_Row_Height()
            Option_Count = max(1, len(self._Values))
            Max_Height = int(self._Number(getattr(self, '_Popup_Max_Height', 350)))
            if Max_Height <= 0:
                Max_Height = 350
            Max_Height = max(Row_Height + Border_Size * 2, Max_Height)
            Body_Max_Height = max(Row_Height, Max_Height - Border_Size * 2)
            Height_List = int(self._Number(getattr(self, '_Height_List', 0)))
            if Height_List > 0:
                Body_Max_Height = min(Body_Max_Height, max(Row_Height, Height_List * Row_Height))
            Content_Height = Option_Count * Row_Height
            Body_Height = max(Row_Height, min(Content_Height, Body_Max_Height))
            Visible_Count = max(1, int(Body_Height // Row_Height))
            Overflow = Content_Height > Body_Height + 1
            Height = min(Max_Height, Body_Height + Border_Size * 2)
            return {'Border_Size': Border_Size, 'Row_Height': Row_Height, 'Option_Count': Option_Count, 'Visible_Count': Visible_Count, 'Overflow': Overflow, 'Body_Height': Body_Height, 'Height': Height, 'Content_Height': Content_Height}
        except Exception:
            return {'Border_Size': 0, 'Row_Height': 28, 'Option_Count': 1, 'Visible_Count': 1, 'Overflow': False, 'Body_Height': 28, 'Height': 28, 'Content_Height': 28}

    def _Get_Popup_Border_Color(self):
        try:
            return self._Base_Border_Color()
        except Exception:
            return '#000000'

    def _Get_Popup_Border_Size(self):
        try:
            return max(0, int(self._Number(self._Border_Size)))
        except Exception:
            return 0

    def _Popup_Row_Background(self, Index):
        try:
            if self._Value in self._Values and int(Index) == self._Values.index(self._Value):
                return self._Popup_Selected_Background()
            if Index == self._Popup_Hover_Index:
                return self._Get_Popup_Hover_Background()
            return self._Base_Background()
        except Exception:
            return self._Base_Background()

    def _Popup_Row_Foreground(self, Index):
        try:
            if self._Value in self._Values and int(Index) == self._Values.index(self._Value):
                return self._Popup_Selected_Foreground()
            if Index == self._Popup_Hover_Index:
                return self._Get_Popup_Hover_Foreground()
            return self._Base_Foreground()
        except Exception:
            return self._Base_Foreground()

    def _Draw_Text(self, DC, Text, X, Y, Width, Height, Color, Popup=False):
        try:
            Font = self._Font_Object(Popup)
            DC.SetFont(Font)
            DC.SetTextForeground(_Color(Color, '#000000'))
            Text_Value = _Text(Text)
            Text_Width, Text_Height = DC.GetTextExtent(Text_Value)
            Padding_X = self._Option_Padding_X_Value() if Popup else self._Padding_X()
            Align = self._Align_Mode()
            if Align == 'right':
                Draw_X = X + Width - Padding_X - Text_Width
            elif Align == 'center':
                Draw_X = X + int((Width - Text_Width) / 2)
            else:
                Draw_X = X + Padding_X
            Draw_Y = Y + int((Height - Text_Height) / 2)
            DC.SetClippingRegion(int(X), int(Y), max(1, int(Width)), max(1, int(Height)))
            DC.DrawText(Text_Value, int(Draw_X), int(Draw_Y))
            DC.DestroyClippingRegion()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Text -> {E}')
            return False

    def _Draw_Arrow(self, DC, Size):
        try:
            Width = max(24, min(38, int(Size.width * 0.2)))
            X = int(Size.width - Width)
            Height = max(1, int(Size.height))
            Size_Value = max(5, min(9, int(Height * 0.22)))
            CX = X + int(Width * 0.5)
            CY = int(Height * 0.52)
            Points = [UI.Point(CX - Size_Value, CY - int(Size_Value * 0.45)), UI.Point(CX + Size_Value, CY - int(Size_Value * 0.45)), UI.Point(CX, CY + Size_Value)]
            DC.SetPen(UI.Pen(_Color(self._Get_Select_Foreground(), '#000000'), 1))
            DC.SetBrush(UI.Brush(_Color(self._Get_Select_Foreground(), '#000000')))
            DC.DrawPolygon(Points)
            return Width
        except Exception:
            return 30

    def _Draw_Content(self, DC, Size):
        try:
            Arrow_Width = self._Draw_Arrow(DC, Size)
            Border = max(0, self._Int(getattr(self, '_Border_Size', 0)))
            X = Border
            Y = Border
            Width = max(1, int(Size.width) - Border * 2 - Arrow_Width)
            Height = max(1, int(Size.height) - Border * 2)
            self._Draw_Text(DC, '' if self._Value is None else self._Value, X, Y, Width, Height, self._Get_Select_Foreground(), Popup=False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Popup_Max_Scroll(self):
        try:
            Size_Info = self._Popup_Size_Info()
            return max(0, Size_Info['Content_Height'] - Size_Info['Body_Height'])
        except Exception:
            return 0

    def _Popup_Clamp_Scroll(self):
        try:
            self._Popup_Scroll_Offset = max(0, min(int(self._Popup_Scroll_Offset), self._Popup_Max_Scroll()))
        except Exception:
            self._Popup_Scroll_Offset = 0

    def _Popup_Scrollbar_Geometry(self, Size=None):
        # Use the same track and thumb bounds for painting, clicking and dragging.
        Size_Info = self._Popup_Size_Info()
        if not Size_Info['Overflow'] or self._Popup_Panel is None:
            return None
        Size = self._Popup_Panel.GetClientSize() if Size is None else Size
        Border = Size_Info['Border_Size']
        Height = max(1, int(Size.height) - Border * 2)
        Width = min(10, max(1, int(Size.width) - Border * 2))
        Track = UI.Rect(int(Size.width) - Border - Width, Border, Width, Height)
        Ratio = max(0.08, min(1.0, Height / max(1, Size_Info['Content_Height'])))
        Thumb_Height = min(Height, max(18, int(Height * Ratio)))
        Travel = max(0, Height - Thumb_Height)
        Maximum = self._Popup_Max_Scroll()
        Offset = max(0, min(self._Popup_Scroll_Offset, Maximum))
        Thumb_Y = Border + int(Offset / max(1, Maximum) * Travel)
        return {'Track':Track, 'Thumb':UI.Rect(Track.x, Thumb_Y, Width, Thumb_Height), 'Travel':Travel, 'Maximum':Maximum}

    def _Draw_Popup_Scrollbar(self, DC, Size, Body_X, Body_Y, Body_Width, Body_Height):
        try:
            Geometry = self._Popup_Scrollbar_Geometry(Size)
            if Geometry is None:
                return 0
            Track = Geometry['Track']
            Thumb = Geometry['Thumb']
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(_Color('#e5e7eb', '#e5e7eb')))
            DC.DrawRectangle(Track)
            DC.SetBrush(UI.Brush(_Color('#9ca3af', '#9ca3af')))
            DC.DrawRectangle(Thumb)
            return Track.width
        except Exception:
            return 0

    def _Draw_Popup_Border(self, DC, Size, Border_Size):
        try:
            Border_Size = max(0, int(Border_Size))
            if Border_Size <= 0:
                return False
            Color = _Color(self._Get_Popup_Border_Color(), '#000000')
            Width = max(1, int(Size.width))
            Height = max(1, int(Size.height))
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(Color))
            DC.DrawRectangle(0, 0, Width, Border_Size)
            DC.DrawRectangle(0, max(0, Height - Border_Size), Width, Border_Size)
            DC.DrawRectangle(0, 0, Border_Size, Height)
            DC.DrawRectangle(max(0, Width - Border_Size), 0, Border_Size, Height)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Popup_Border -> {E}')
            return False

    def _Draw_Popup(self, DC, Size):
        try:
            self._Popup_Clamp_Scroll()
            Size_Info = self._Popup_Size_Info()
            Border_Size = Size_Info['Border_Size']
            DC.SetBackground(UI.Brush(_Color(self._Get_Popup_Border_Color(), '#000000') if Border_Size > 0 else _Color(self._Base_Background(), '#ffffff')))
            DC.Clear()
            Body_X = Border_Size
            Body_Y = Border_Size
            Body_Width = max(1, int(Size.width) - Border_Size * 2)
            Body_Height = max(1, int(Size.height) - Border_Size * 2)
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(_Color(self._Base_Background(), '#ffffff')))
            DC.DrawRectangle(int(Body_X), int(Body_Y), int(Body_Width), int(Body_Height))
            Scrollbar = self._Draw_Popup_Scrollbar(DC, Size, Body_X, Body_Y, Body_Width, Body_Height)
            Text_Width = max(1, Body_Width - Scrollbar)
            Row_Height = Size_Info['Row_Height']
            Start = max(0, int(self._Popup_Scroll_Offset / Row_Height))
            Offset = self._Popup_Scroll_Offset - Start * Row_Height
            Stop = min(len(self._Values), Start + int(math.ceil((Body_Height + Offset) / Row_Height)) + 1)
            DC.SetClippingRegion(int(Body_X), int(Body_Y), max(1, int(Text_Width)), max(1, int(Body_Height)))
            for Index in range(Start, Stop):
                Row_Y = Body_Y + (Index - Start) * Row_Height - Offset
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.SetBrush(UI.Brush(_Color(self._Popup_Row_Background(Index), self._Base_Background())))
                DC.DrawRectangle(int(Body_X), int(Row_Y), int(Text_Width), int(Row_Height))
                self._Draw_Text(DC, self._Values[Index], Body_X, Row_Y, Text_Width, Row_Height, self._Popup_Row_Foreground(Index), Popup=True)
            DC.DestroyClippingRegion()
            self._Draw_Popup_Border(DC, Size, Border_Size)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Popup -> {E}')
            return False

    def _Popup_Index_At(self, Event):
        try:
            if self._Popup_Panel is None:
                return None
            Size = self._Popup_Panel.GetClientSize()
            Size_Info = self._Popup_Size_Info()
            Border_Size = Size_Info['Border_Size']
            Geometry = self._Popup_Scrollbar_Geometry(Size)
            Scrollbar = Geometry['Track'].width if Geometry is not None else 0
            X = Event.GetX()
            Y = Event.GetY()
            if X < Border_Size or X >= Size.width - Border_Size - Scrollbar or Y < Border_Size or Y >= Size.height - Border_Size:
                return None
            Index = int((Y - Border_Size + self._Popup_Scroll_Offset) / max(1, Size_Info['Row_Height']))
            if 0 <= Index < len(self._Values):
                return Index
            return None
        except Exception:
            return None

    def _Popup_Motion(self, Event=None):
        try:
            if self._Popup_Scroll_Drag is not None:
                if Event is None or not Event.LeftIsDown():
                    self._Popup_Release()
                    return
                Geometry = self._Popup_Scrollbar_Geometry()
                if Geometry is None or Geometry['Travel'] == 0:
                    self._Popup_Release()
                    return
                Position = Event.GetY() - Geometry['Track'].y - self._Popup_Scroll_Drag
                self._Popup_Scroll_Offset = round(Position * Geometry['Maximum'] / Geometry['Travel'])
                self._Popup_Clamp_Scroll()
                self._Popup_Panel.Refresh()
                return
            Index = self._Popup_Index_At(Event)
            if Index != self._Popup_Hover_Index:
                self._Popup_Hover_Index = Index
                if self._Popup_Panel is not None:
                    self._Popup_Panel.Refresh()
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Popup_Motion -> {E}')

    def _Popup_Clear_Hover(self, Event=None):
        try:
            if self._Popup_Hover_Index is not None:
                self._Popup_Hover_Index = None
                if self._Popup_Panel is not None:
                    self._Popup_Panel.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Popup_Clear_Hover -> {E}')
            self._Popup_Hover_Index = None
            return False

    def _Popup_Mouse_Wheel(self, Event=None):
        try:
            Amount = _Wheel_Amount(self, Event, Scale=self._Popup_Row_Height() * 3)
            if Amount == 0:
                return
            self._Popup_Scroll_Offset -= Amount
            self._Popup_Clamp_Scroll()
            if self._Popup_Panel is not None:
                self._Popup_Panel.Refresh()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Popup_Mouse_Wheel -> {E}')

    def _Popup_Click(self, Event=None):
        try:
            Geometry = self._Popup_Scrollbar_Geometry()
            if Event is not None and Geometry is not None and Geometry['Track'].Contains(Event.GetPosition()):
                self._Popup_Clear_Hover()
                if Geometry['Thumb'].Contains(Event.GetPosition()):
                    if not self._Popup_Panel.HasCapture():
                        self._Popup_Panel.CaptureMouse()
                    self._Popup_Scroll_Drag = Event.GetY() - Geometry['Thumb'].y
                else:
                    self._Popup_Scroll_Offset += -Geometry['Track'].height if Event.GetY() < Geometry['Thumb'].y else Geometry['Track'].height
                    self._Popup_Clamp_Scroll()
                    self._Popup_Panel.Refresh()
                return True
            Index = self._Popup_Index_At(Event)
            if Index is not None:
                return self._Popup_Select(Index)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Popup_Click -> {E}')

    def _Popup_Release(self, Event=None):
        # Always release capture before closing or destroying the popup.
        self._Popup_Scroll_Drag = None
        Panel = self._Popup_Panel
        if Panel is not None and Panel.HasCapture():
            Panel.ReleaseMouse()

    def _Popup_Capture_Lost(self, Event=None):
        if Event is None or Event.GetEventObject() is self._Popup_Panel:
            self._Popup_Scroll_Drag = None
        if Event is not None:
            Event.Skip()

    def _Popup_Select(self, Index=None):
        try:
            if Index is None:
                if self._Popup_Hover_Index is not None:
                    Index = int(self._Popup_Hover_Index)
                elif self._Value in self._Values:
                    Index = self._Values.index(self._Value)
            if Index is None:
                return False
            Index = int(Index)
            if 0 <= Index < len(self._Values):
                Value = self._Values[Index]
                self._Close_Popup()
                self._Handle_Change(Value)
            return 'break'
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Popup_Select -> {E}')
            return False

    def _Popup_Update_Layout(self):
        try:
            if self._Popup is None or self._Widget is None:
                return False
            Size_Info = self._Popup_Size_Info()
            Width = max(1, int(self._Widget.GetClientSize().width))
            Height = max(1, int(Size_Info['Height']))
            Position = self._Widget.ClientToScreen((0, self._Widget.GetClientSize().height))
            X = int(Position.x)
            Y = int(Position.y)
            try:
                Display_Index = UI.Display.GetFromPoint(UI.Point(X, Y))
                if Display_Index == UI.NOT_FOUND:
                    Display_Index = 0
                Geometry = UI.Display(Display_Index).GetGeometry()
                if Y + Height > Geometry.y + Geometry.height:
                    Top_Position = self._Widget.ClientToScreen((0, 0))
                    Y = max(Geometry.y, int(Top_Position.y) - Height)
                if X + Width > Geometry.x + Geometry.width:
                    X = max(Geometry.x, Geometry.x + Geometry.width - Width)
                if X < Geometry.x:
                    X = Geometry.x
            except Exception:
                pass
            self._Popup.SetClientSize((Width, Height))
            self._Popup.SetPosition((X, Y))
            if self._Popup_Panel is not None:
                self._Popup_Panel.SetSize(self._Popup.GetClientSize())
            self._Popup.Layout()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Popup_Update_Layout -> {E}')
            return False

    def _Build_Popup(self):
        try:
            if self._Popup is not None:
                return True
            Parent = self._Get_Parent()
            if Parent is not None and not isinstance(Parent, UI.Window):
                Parent = None
            try:
                self._Popup = UI.PopupWindow(Parent, UI.BORDER_NONE)
            except Exception:
                self._Popup = UI.Frame(Parent, style=UI.FRAME_NO_TASKBAR | UI.BORDER_NONE)
            self._Popup.SetBackgroundColour(_Color(self._Base_Background(), '#ffffff'))
            self._Popup_Panel = _Select_Popup_Panel(self._Popup, self)
            Sizer = UI.BoxSizer(UI.VERTICAL)
            Sizer.Add(self._Popup_Panel, 1, UI.EXPAND)
            self._Popup.SetSizer(Sizer)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Build_Popup -> {E}')
            return False

    def _Open_Popup(self, Event=None):
        try:
            if self._Disable:
                return False
            if self._Popup_Visible:
                self._Close_Popup()
                return True
            self._Build_Popup()
            self._Popup_Update_Layout()
            self._Ensure_Popup_Value_Visible()
            self._Popup_Update_Layout()
            if isinstance(self._Popup, UI.PopupWindow):
                self._Popup.Show(True)
            elif hasattr(self._Popup, 'ShowWithoutActivating'):
                self._Popup.ShowWithoutActivating()
            else:
                self._Popup.Show(True)
            self._Popup_Visible = True
            self._Install_Click_Away()
            if self._Popup_Panel is not None:
                self._Popup_Panel.Refresh()
            if Event is not None:
                return 'break'
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Open_Popup -> {E}')
            return False

    def _Close_Popup(self, Event=None):
        try:
            self._Popup_Release()
            self._Popup_Clear_Hover()
            self._Popup_Visible = False
            self._Restore_Click_Away()
            if self._Popup is not None:
                try:
                    self._Popup.Destroy()
                except Exception:
                    pass
            self._Popup = None
            self._Popup_Panel = None
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Close_Popup -> {E}')
            return False

    def _Ensure_Popup_Value_Visible(self):
        try:
            if self._Value in self._Values:
                Index = self._Values.index(self._Value)
                Size_Info = self._Popup_Size_Info()
                Top = Index * Size_Info['Row_Height']
                Bottom = Top + Size_Info['Row_Height']
                if Top < self._Popup_Scroll_Offset:
                    self._Popup_Scroll_Offset = Top
                elif Bottom > self._Popup_Scroll_Offset + Size_Info['Body_Height']:
                    self._Popup_Scroll_Offset = Bottom - Size_Info['Body_Height']
                self._Popup_Clamp_Scroll()
            return True
        except Exception:
            return False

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
            if hasattr(self._GUI, '_Frame') and self._GUI._Frame is not None:
                return self._GUI._Frame
            return self._Main
        except Exception:
            return None

    def _Point_Inside_Rect(self, Window, X, Y):
        try:
            if Window is None:
                return False
            Position = Window.GetScreenPosition()
            Size = Window.GetSize()
            return X >= Position.x and X <= Position.x + Size.width and Y >= Position.y and Y <= Position.y + Size.height
        except Exception:
            return False

    def _Point_Inside_Select(self, X, Y):
        try:
            return self._Point_Inside_Rect(self._Widget, X, Y) or self._Point_Inside_Rect(self._Popup, X, Y)
        except Exception:
            return False

    def _Install_Click_Away(self):
        try:
            self._Restore_Click_Away()
            self._Click_Away_Ready_Time = int(time.time() * 1000) + 260
            Root = UI.GetTopLevelParent(self._Widget)
            self._Bind_Click_Away(Root)
            Handler = self._Popup_Panel._Key
            Root.Bind(UI.EVT_CHAR_HOOK, Handler)
            self._Root_Binds.append((Root, UI.EVT_CHAR_HOOK, Handler))
            self._Schedule_Focus_Watch()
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
            for Child in Widget.GetChildren():
                self._Bind_Click_Away(Child)
            return True
        except Exception:
            return False

    def _Schedule_Focus_Watch(self):
        try:
            if not self._Popup_Visible:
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
            if not self._Popup_Visible:
                return False
            Now = int(time.time() * 1000)
            Position = UI.GetMousePosition()
            Mouse = UI.GetMouseState()
            if self._Popup_Scroll_Drag is None and Now >= self._Click_Away_Ready_Time and (Mouse.LeftIsDown() or Mouse.RightIsDown()) and not self._Point_Inside_Select(Position.x, Position.y):
                self._Close_Popup()
                return True
            self._Schedule_Focus_Watch()
            return True
        except Exception:
            try:
                self._Schedule_Focus_Watch()
            except Exception:
                pass
            return False

    def _Root_Mouse_Down(self, Event=None):
        try:
            if int(time.time() * 1000) < self._Click_Away_Ready_Time:
                if Event is not None:
                    Event.Skip()
                return None
            Source = Event.GetEventObject() if Event is not None else None
            Position = Source.ClientToScreen(Event.GetPosition()) if Source else UI.GetMousePosition()
            if self._Popup_Scroll_Drag is None and not self._Point_Inside_Select(Position.x, Position.y):
                self._Close_Popup()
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

    def _Restore_Click_Away(self):
        try:
            if self._Focus_Timer is not None:
                try:
                    self._Focus_Timer.Stop()
                except Exception:
                    pass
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

    def _Handle_Change(self, Value):
        try:
            self._Value = Value
            self._Current = self._Values.index(Value) if Value in self._Values else None
            if self._Widget is not None:
                self._Widget.Refresh()
            if self._On_Change:
                self._On_Change(SimpleNamespace(value=self._Value, sender=self, current=self._Current))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Change -> {E}')

    def _Apply_Value(self):
        try:
            self._Value = self._Safe_Value(self._Value)
            self._Current = self._Values.index(self._Value) if self._Value in self._Values else None
            if self._Widget is not None:
                self._Widget.Refresh()
            if self._Popup_Panel is not None:
                self._Popup_Update_Layout()
                self._Popup_Panel.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def On_Hover_In(self, E=None):
        try:
            if getattr(self, '_Disable', False):
                return False
            self._Hover_Active = True
            if self._Widget is not None:
                self._Widget.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> On_Hover_In -> {E}')
            return False

    def On_Hover_Out(self, E=None):
        try:
            self._Hover_Active = False
            if self._Widget is not None:
                self._Widget.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> On_Hover_Out -> {E}')
            return False

    def Clear(self):
        try:
            self._Values = []
            self._Value = None
            self._Current = None
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')

    def Refresh(self, Value=False):
        try:
            if Value is not False:
                self.Set(Value)
            else:
                self._Apply()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')

    def Add(self, Value):
        try:
            Values = self._Values_From_Input(Value)
            for Each in Values:
                if Each not in self._Values:
                    self._Values.append(Each)
            self._Value = self._Safe_Value(self._Value)
            self._Current = self._Values.index(self._Value) if self._Value in self._Values else None
            self._Apply()
            return self._Values
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add -> {E}')

    def Get(self):
        try:
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Remove(self, Value):
        try:
            Values = self._Values_From_Input(Value)
            for Each in Values:
                if Each in self._Values:
                    self._Values.remove(Each)
            self._Value = self._Safe_Value(self._Value)
            self._Current = self._Values.index(self._Value) if self._Value in self._Values else None
            self._Apply()
            return self._Values
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove -> {E}')

    def Set(self, Value):
        try:
            if isinstance(Value, int):
                if 0 <= Value < len(self._Values):
                    self._Value = self._Values[Value]
                    self._Current = Value
                else:
                    self._Value = self._Safe_Value(None)
                    self._Current = self._Values.index(self._Value) if self._Value in self._Values else None
            else:
                if Value in self._Values:
                    self._Value = Value
                    self._Current = self._Values.index(Value)
                else:
                    self._Value = self._Safe_Value(Value)
                    self._Current = self._Values.index(self._Value) if self._Value in self._Values else None
            self._Apply()
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Open(self):
        try:
            return self._Open_Popup()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Open -> {E}')

    def Sort(self):
        try:
            Current = self._Value
            self._Values = sorted(self._Values, key=lambda X: str(X))
            if Current in self._Values:
                self._Value = Current
                self._Current = self._Values.index(Current)
            else:
                self._Value = self._Safe_Value(None)
                self._Current = self._Values.index(self._Value) if self._Value in self._Values else None
            self._Apply()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Sort -> {E}')

    def Delete(self):
        try:
            self._Close_Popup()
            Base_Widget.Delete(self)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')
