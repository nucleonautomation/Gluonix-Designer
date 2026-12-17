from copy import deepcopy
from types import SimpleNamespace
import base64
import io
import math
import os
import urllib.parse
from .X_Platform import Toolkit as UI, Base as _Base
from .X_Base import Base_Widget, Draw_Panel, _Color, _Color_Text, _Font, _Maybe_Call, _Wheel_Amount, _Wheel_Rotation
try:
    from PIL import Image as PIL_Image
    from PIL import ImageColor as PIL_ImageColor
    PIL_Image.MAX_IMAGE_PIXELS = None
except Exception:
    PIL_Image = None
    PIL_ImageColor = None

class Log(Base_Widget):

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
        'Height': 260,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Columns': [{'Heading': 'Time', 'Width': '22%'}, {'Heading': 'Level', 'Width': '14%'}, {'Heading': 'Source', 'Width': '16%'}, {'Heading': 'Message', 'Width': '48%'}],
        'Font_Size': None,
        'Font_Weight': None,
        'Font_Family': None,
        'Headings': [],
        'Column_Widths': [],
        'Column_Resize': True,
        'Column_Resize_Grip': 6,
        'Column_Min_Width': 32,
        'Column_Sort': True,
        'Cell_Height': 32,
        'Heading_Height': 32,
        'Auto_Row_Height': True,
        'Text_Wrap': True,
        'Text_Wrap_Max_Lines': 0,
        'Heading_Wrap': True,
        'Heading_Wrap_Max_Lines': 0,
        'Text_Line_Gap': 2,
        'Cell_Background': '#ffffff',
        'Cell_Foreground': '#000000',
        'Cell_Font_Size': 12,
        'Cell_Font_Weight': 'normal',
        'Cell_Font_Family': 'Helvetica',
        'Cell_Align': 'left',
        'Cell_Padding': 8,
        'Cell_Gap': 6,
        'Heading_Background': '#f3f4f6',
        'Heading_Foreground': '#000000',
        'Heading_Font_Size': 12,
        'Heading_Font_Weight': '700',
        'Heading_Font_Family': 'Helvetica',
        'Heading_Align': 'left',
        'Selected_Background': '#d0e4f5',
        'Selected_Foreground': False,
        'Hover_Background': False,
        'Tooltip': False,
        'Tooltip_Delay': 0.5,
        'Tooltip_Background': '#111827',
        'Tooltip_Foreground': '#ffffff',
        'Tooltip_Border_Color': '#374151',
        'Grid_Color': '#d9d9d9',
        'Grid_Size': 1,
        'Image_Width': 18,
        'Image_Height': 18,
        'Image_Gap': 6,
        'Image_Aspect_Ratio': True,
        'Max_Rows': 0,
        'Auto_Scroll': True,
        'Row_Drag': False,
        'Row_Drag_Threshold': 4,
        'Row_Drag_Indicator_Color': '#2563eb',
        'Row_Drag_Indicator_Size': 2,
        'Sticky_Heading': True,
        'Scrollbar_Active': True,
        'Scrollbar_X': True,
        'Scrollbar_Y': True,
        'Scrollbar_Auto_Hide': True,
        'Scrollbar_Size': 10,
        'Scrollbar_Color': '#7c8da3',
        'Scrollbar_Hover_Color': '#9fb1c4',
        'Scrollbar_Track_Color': False,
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

    def __init__(self, Main, *args, **kwargs):
        super().__init__(Main, *args, **kwargs)
        self._Rows = []
        self._Row_Styles = {}
        self._Cell_Styles = {}
        self._Heading_Styles = {}
        self._Selected_Row = None
        self._Selected_Column = None
        self._Hover_Row = None
        self._Tooltip_Window = None
        self._Tooltip_Label = None
        self._Tooltip_Timer = None
        self._Tooltip_Row = None
        self._Tooltip_Column = None
        self._Focused = False
        self._Clipboard_Text = ''
        self._Images = {}
        self._Image_Source_Cache = {}
        self._Image_Source_Cache_Sizes = {}
        self._Image_Source_Cache_Bytes = 0
        self._Image_Cache = {}
        self._Bitmap_Cache = {}
        self._Render_Block = False
        self._Canvas = None
        self._Scroll_X = 0
        self._Scroll_Y = 0
        self._Content_Width = 1
        self._Content_Height = 1
        self._Last_Area = None
        self._Layout_Revision = 0
        self._Layout_Cache_Key = None
        self._Layout_Cache = None
        self._Layout_Caches = {}
        self._Text_Layout_Cache = {}
        self._On_Select = False
        self._On_Click = False
        self._On_Double_Click = False
        self._On_Clear = False
        self._On_Row_Move = False
        self._Drag_Row = None
        self._Drag_Target_Row = None
        self._Drag_Start_X = 0
        self._Drag_Start_Y = 0
        self._Drag_Active = False
        self._Scrollbar_Drag = None
        self._Scrollbar_Drag_Offset = 0
        self._VScrollbar_Box = None
        self._HScrollbar_Box = None
        self._Column_Resize_Column = None
        self._Column_Resize_Start_X = 0
        self._Column_Resize_Start_Width = 0
        self._Column_Resize_Active = False
        self._Column_Resize_Cursor = False
        self._Header_Sort_Column = None
        self._Header_Sort_Ascending = True
        if kwargs:
            self.Config(**kwargs)

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        self._Canvas = Widget
        try:
            Widget.SetCanFocus(True)
            Widget.SetWindowStyleFlag(Widget.GetWindowStyleFlag() | UI.WANTS_CHARS)
        except Exception:
            pass
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Canvas_Button)
        Widget.Bind(UI.EVT_LEFT_UP, self._Canvas_Release)
        Widget.Bind(UI.EVT_LEFT_DCLICK, self._Canvas_Double)
        Widget.Bind(UI.EVT_MOTION, self._Canvas_Motion)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self._Canvas_Leave)
        Widget.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Canvas_Capture_Lost)
        Widget.Bind(UI.EVT_MOUSEWHEEL, self._Mouse_Wheel)
        Widget.Bind(UI.EVT_KEY_DOWN, self._Key)
        Widget.Bind(UI.EVT_SET_FOCUS, self._Canvas_Focus_In)
        Widget.Bind(UI.EVT_KILL_FOCUS, self._Canvas_Focus_Out)
        return Widget

    def _Int(self, Value, Default=0):
        try:
            return int(round(float(self._Number(Value, Default))))
        except Exception:
            return int(Default)

    def _Inner_Inset(self):
        try:
            Border = max(0, int(self._Number(self._Border_Size, 0)))
            Padding = max(0, int(self._Number(self._Padding, 0)))
            Radius = max(0, int(self._Number(self._Border_Radius, 0)))
            Corner = int(math.ceil(Radius * (1 - math.sqrt(0.5)))) if Radius > 0 else 0
            return max(0, Border + Padding + Corner)
        except Exception:
            return 0

    def _Is_Empty(self, Value):
        try:
            return Value is None or Value is False or (isinstance(Value, str) and Value == '')
        except Exception:
            return False

    def _Size_Value(self, Value, Base=0, Default=0):
        try:
            if Value in [None, False, '']:
                return int(Default)
            if isinstance(Value, str):
                Text = Value.strip()
                if Text.endswith('%'):
                    return max(1, int(round(float(Text[:-1]) * max(1, float(Base)) / 100.0)))
                if Text.endswith('px'):
                    return max(1, int(round(float(Text[:-2]))))
            return max(1, int(round(float(Value))))
        except Exception:
            return max(1, int(Default))

    def _Color_Value(self, Value, Default='#000000'):
        try:
            return _Color_Text(Value, Default)
        except Exception:
            return Default

    def _Font_Object(self, Family, Size, Weight):
        try:
            return _Font(Size, Weight, Family)
        except Exception:
            return _Font(12, 'normal', 'Helvetica')

    def _Font_Zoom_Size(self, Value, Default=12):
        try:
            Size = max(6.0, min(48.0, float(self._Number(Value, Default))))
            return int(Size) if float(Size).is_integer() else round(Size, 2)
        except Exception:
            return int(Default)

    def _Font_Zoom(self, Steps=1):
        try:
            Steps = int(Steps)
            if Steps == 0:
                return False
            Cell_Size = self._Font_Zoom_Size(self._Cell_Font_Size, 12)
            Heading_Size = self._Font_Zoom_Size(self._Heading_Font_Size, Cell_Size)
            New_Cell_Size = self._Font_Zoom_Size(float(Cell_Size) + Steps, Cell_Size)
            New_Heading_Size = self._Font_Zoom_Size(float(Heading_Size) + Steps, Heading_Size)
            if New_Cell_Size == Cell_Size and New_Heading_Size == Heading_Size:
                return False
            self._Cell_Font_Size = New_Cell_Size
            self._Heading_Font_Size = New_Heading_Size
            self._Font_Size = New_Cell_Size if New_Cell_Size == New_Heading_Size else None
            self._Tooltip_Cancel()
            self._Invalidate_Layout()
            self._Render()
            return True
        except Exception:
            return False

    def _Invalidate_Layout(self):
        try:
            self._Layout_Revision = int(getattr(self, '_Layout_Revision', 0)) + 1
            self._Layout_Cache_Key = None
            self._Layout_Cache = None
            self._Layout_Caches = {}
            self._Text_Layout_Cache = {}
            return True
        except Exception:
            return False

    def _Column_Count(self):
        try:
            Count = 1
            if isinstance(self._Columns, int):
                Count = max(Count, int(self._Columns))
            elif isinstance(self._Columns, (list, tuple)):
                Count = max(Count, len(self._Columns))
            if isinstance(self._Headings, (list, tuple)):
                Count = max(Count, len(self._Headings))
            if isinstance(self._Column_Widths, (list, tuple)):
                Count = max(Count, len(self._Column_Widths))
            if isinstance(self._Column_Widths, dict):
                for Key in self._Column_Widths:
                    try:
                        Count = max(Count, int(Key) + 1)
                    except Exception:
                        pass
            return max(1, Count)
        except Exception:
            return 1

    def _Column_Data(self, Column):
        try:
            Column = int(Column)
            Info = {}
            if isinstance(self._Columns, int):
                Info = {}
            elif isinstance(self._Columns, (list, tuple)) and 0 <= Column < len(self._Columns):
                Value = self._Columns[Column]
                Info = dict(Value) if isinstance(Value, dict) else {'Heading': Value}
            if isinstance(self._Headings, (list, tuple)) and Column < len(self._Headings):
                Info['Heading'] = self._Headings[Column]
            if isinstance(self._Column_Widths, (list, tuple)) and Column < len(self._Column_Widths):
                Info['Width'] = self._Column_Widths[Column]
            elif isinstance(self._Column_Widths, dict) and Column in self._Column_Widths:
                Info['Width'] = self._Column_Widths[Column]
            elif isinstance(self._Column_Widths, dict) and str(Column) in self._Column_Widths:
                Info['Width'] = self._Column_Widths[str(Column)]
            if 'Heading' not in Info:
                Info['Heading'] = ''
            if 'Width' not in Info:
                Info['Width'] = f'{round(100.0 / max(1, self._Column_Count()), 3)}%'
            return Info
        except Exception:
            return {'Heading': '', 'Width': 120}

    def _Column_Widths_Pixels(self, Base):
        try:
            Return = []
            for Column in range(self._Column_Count()):
                Return.append(self._Size_Value(self._Column_Data(Column).get('Width', 120), Base, 120))
            # The final column fills unused space while wider tables retain horizontal scrolling.
            Return[-1] = max(Return[-1], int(Base) - sum(Return[:-1]))
            return Return
        except Exception:
            return [120]

    def _Cell_Height_Value(self):
        try:
            Size = self._Widget.GetClientSize() if self._Widget is not None else UI.Size(800, 260)
            return self._Size_Value(self._Cell_Height, Size.height, 32)
        except Exception:
            return 32

    def _Heading_Height_Value(self):
        try:
            Size = self._Widget.GetClientSize() if self._Widget is not None else UI.Size(800, 260)
            return self._Size_Value(self._Heading_Height, Size.height, 32)
        except Exception:
            return 32

    def _Auto_Row_Height_Enabled(self):
        try:
            return bool(getattr(self, '_Auto_Row_Height', True))
        except Exception:
            return True

    def _Text_Wrap_Enabled(self, Heading=False):
        try:
            if Heading:
                return bool(getattr(self, '_Heading_Wrap', True))
            return bool(getattr(self, '_Text_Wrap', True))
        except Exception:
            return True

    def _Text_Wrap_Max_Lines_Value(self, Heading=False):
        try:
            Key = '_Heading_Wrap_Max_Lines' if Heading else '_Text_Wrap_Max_Lines'
            Value = int(self._Number(getattr(self, Key, 0), 0))
            if Value <= 0:
                return 100000
            return max(1, Value)
        except Exception:
            return 100000

    def _Text_Line_Gap_Value(self):
        try:
            return max(0, self._Int(getattr(self, '_Text_Line_Gap', 2), 2))
        except Exception:
            return 2

    def _Measure_DC(self):
        try:
            if self._Widget is not None:
                return UI.ClientDC(self._Widget)
            Bitmap = UI.Bitmap(1, 1)
            return UI.MemoryDC(Bitmap)
        except Exception:
            return UI.MemoryDC(UI.Bitmap(1, 1))

    def _Text_Line_Height(self, DC, Font):
        try:
            Size = self._Text_Measure(DC, 'Ag', Font)
            return max(1, int(Size.height))
        except Exception:
            return 16

    def _Minimum_Wrap_Width(self, DC, Font):
        try:
            return max(24, int(self._Text_Measure(DC, 'W', Font).width * 4))
        except Exception:
            return 24

    def _Wrap_Line_Text(self, DC, Text, Width, Font):
        try:
            Width = max(1, int(Width))
            Words = str(Text).split(' ')
            Lines = []
            Current = ''
            for Word in Words:
                Candidate = Word if Current == '' else Current + ' ' + Word
                if self._Text_Measure(DC, Candidate, Font).width <= Width or Current == '':
                    Current = Candidate
                else:
                    Lines.append(Current)
                    Current = Word
            if Current != '':
                Lines.append(Current)
            Return = []
            for Line in Lines:
                if self._Text_Measure(DC, Line, Font).width <= Width:
                    Return.append(Line)
                else:
                    Current = ''
                    for Character in Line:
                        Candidate = Current + Character
                        if self._Text_Measure(DC, Candidate, Font).width <= Width or Current == '':
                            Current = Candidate
                        else:
                            Return.append(Current)
                            Current = Character
                    if Current != '':
                        Return.append(Current)
            return Return if len(Return) > 0 else ['']
        except Exception:
            return [str(Text)]

    def _Wrap_Text_Lines(self, DC, Text, Width, Font, Heading=False):
        try:
            Text = '' if Text is None else str(Text)
            Width = max(1, int(Width))
            # Reuse bounded text wrapping for unchanged cells, fonts and device metrics.
            Key = None
            if self._Text_Wrap_Enabled(Heading) and len(Text) <= 4096:
                Key = (Text, Width, Font.GetNativeFontInfoDesc(), tuple(DC.GetPPI()), tuple(DC.GetUserScale()), self._Text_Wrap_Max_Lines_Value(Heading))
                if Key in self._Text_Layout_Cache:
                    return list(self._Text_Layout_Cache[Key])
            Lines = []
            if self._Text_Wrap_Enabled(Heading) and Width >= self._Minimum_Wrap_Width(DC, Font):
                for Part in Text.replace('\r', '').split('\n'):
                    Lines.extend(self._Wrap_Line_Text(DC, Part, Width, Font))
            else:
                Lines = Text.replace('\r', '').split('\n')
            if len(Lines) <= 0:
                Lines = ['']
            Max_Lines = self._Text_Wrap_Max_Lines_Value(Heading)
            if len(Lines) > Max_Lines:
                Lines = Lines[:Max_Lines]
                Last = Lines[-1]
                while len(Last) > 0 and self._Text_Measure(DC, Last + '...', Font).width > Width:
                    Last = Last[:-1]
                Lines[-1] = Last + '...'
            if Key is not None:
                self._Text_Layout_Cache[Key] = tuple(Lines)
                while len(self._Text_Layout_Cache) > 256:
                    self._Text_Layout_Cache.pop(next(iter(self._Text_Layout_Cache)))
            return Lines
        except Exception:
            return [str(Text)]

    def _Text_Block_Height(self, DC, Lines, Font):
        try:
            Count = max(1, len(Lines))
            return Count * self._Text_Line_Height(DC, Font) + max(0, Count - 1) * self._Text_Line_Gap_Value()
        except Exception:
            return 16

    def _Cell_Required_Height(self, DC, Row, Column, Width):
        try:
            if not self._Auto_Row_Height_Enabled():
                return self._Cell_Height_Value()
            Background, Foreground, Font_Size, Font_Weight, Font_Family, Align = self._Cell_Style(Row, Column)
            Font = self._Font_Object(Font_Family, Font_Size, Font_Weight)
            Cell_Data = self._Cell_Data(Row, Column)
            Text = Cell_Data.get('Text', Cell_Data.get('Value', ''))
            Text = '' if Text is None else str(Text)
            Source = Cell_Data.get('Image', Cell_Data.get('Path', Cell_Data.get('Icon', None)))
            Padding = max(0, self._Int(self._Cell_Padding, 8))
            Available = max(1, int(Width) - Padding * 2)
            Has_Image = not self._Is_Empty(Source)
            Image_Width = self._Size_Value(Cell_Data.get('Image_Width', self._Image_Width), Width, 18) if Has_Image else 0
            Image_Height = self._Size_Value(Cell_Data.get('Image_Height', self._Image_Height), Width, 18) if Has_Image else 0
            Gap = int(self._Number(Cell_Data.get('Image_Gap', self._Image_Gap), 6)) if Has_Image and Text != '' else 0
            Text_Available = max(1, Available - Image_Width - Gap)
            Lines = self._Wrap_Text_Lines(DC, Text, Text_Available, Font, False) if Text != '' else ['']
            Text_Height = self._Text_Block_Height(DC, Lines, Font) if Text != '' else 0
            return max(self._Cell_Height_Value(), int(max(Image_Height, Text_Height) + Padding * 2))
        except Exception:
            return self._Cell_Height_Value()

    def _Heading_Required_Height(self, DC, Column, Width):
        try:
            Base = self._Heading_Height_Value()
            if not self._Text_Wrap_Enabled(True):
                return Base
            Background, Foreground, Font_Size, Font_Weight, Font_Family, Align = self._Heading_Style(Column)
            Font = self._Font_Object(Font_Family, Font_Size, Font_Weight)
            Padding = max(0, self._Int(self._Cell_Padding, 8))
            Text_Width = max(1, int(Width) - Padding * 2)
            Lines = self._Wrap_Text_Lines(DC, self._Column_Data(Column).get('Heading', ''), Text_Width, Font, True)
            return max(Base, int(self._Text_Block_Height(DC, Lines, Font) + Padding * 2))
        except Exception:
            return self._Heading_Height_Value()

    def _Log_Layout(self, Base_Width=None, DC=None):
        try:
            if Base_Width is None:
                Base_Width = 800 if self._Widget is None else max(1, self._Widget.GetClientSize().width - self._Inner_Inset() * 2)
            Base_Width = max(1, int(Base_Width))
            Widths = tuple(self._Column_Widths_Pixels(Base_Width))
            Scale = self._Widget.GetDPIScaleFactor() if self._Widget is not None else 1.0
            Key = (int(getattr(self, '_Layout_Revision', 0)), Base_Width, Widths, len(self._Rows), self._Cell_Height_Value(), self._Heading_Height_Value(), Scale)
            if self._Layout_Cache_Key == Key and isinstance(self._Layout_Cache, dict):
                return self._Layout_Cache
            # Scrollbar negotiation alternates widths; keep a few layouts for this revision.
            if Key in self._Layout_Caches:
                self._Layout_Cache_Key = Key
                self._Layout_Cache = self._Layout_Caches[Key]
                return self._Layout_Cache
            DC = DC if DC is not None else self._Measure_DC()
            Heading_Height = self._Heading_Height_Value()
            for Column, Width in enumerate(Widths):
                Heading_Height = max(Heading_Height, self._Heading_Required_Height(DC, Column, Width))
            Row_Heights = []
            Row_Tops = []
            Top = 0
            for Row in range(len(self._Rows)):
                Height = self._Cell_Height_Value()
                for Column, Width in enumerate(Widths):
                    Height = max(Height, self._Cell_Required_Height(DC, Row, Column, Width))
                Row_Tops.append(Top)
                Row_Heights.append(Height)
                Top += Height
            Layout = {'Heading_Height':Heading_Height, 'Row_Heights':Row_Heights, 'Row_Tops':Row_Tops, 'Rows_Height':Top, 'Total_Height':Heading_Height + Top}
            self._Layout_Cache_Key = Key
            self._Layout_Cache = Layout
            self._Layout_Caches[Key] = Layout
            while len(self._Layout_Caches) > 4:
                self._Layout_Caches.pop(next(iter(self._Layout_Caches)))
            return Layout
        except Exception:
            Height = self._Cell_Height_Value()
            Tops = [Index * Height for Index in range(len(self._Rows))]
            return {'Heading_Height':self._Heading_Height_Value(), 'Row_Heights':[Height for Each in self._Rows], 'Row_Tops':Tops, 'Rows_Height':Height * len(self._Rows), 'Total_Height':self._Heading_Height_Value() + Height * len(self._Rows)}

    def _Table_Size(self, Base_Width=None):
        try:
            if Base_Width is None:
                Base_Width = 800 if self._Widget is None else max(1, self._Widget.GetClientSize().width - self._Inner_Inset() * 2)
            Width = sum(self._Column_Widths_Pixels(Base_Width))
            Height = self._Log_Layout(Base_Width).get('Total_Height', self._Heading_Height_Value() + len(self._Rows) * self._Cell_Height_Value())
            return max(1, int(Width)), max(1, int(Height))
        except Exception:
            return 1, 1

    def _Area(self, Size):
        try:
            Inset = self._Inner_Inset()
            Scroll_Size = max(8, self._Int(self._Scrollbar_Size, 10)) if self._Scrollbar_Active else 0
            Total_Width = max(1, int(Size.width) - Inset * 2)
            Total_Height = max(1, int(Size.height) - Inset * 2)
            Show_X = bool(self._Scrollbar_Active) and bool(self._Scrollbar_X)
            Show_Y = bool(self._Scrollbar_Active) and bool(self._Scrollbar_Y)
            Width = Total_Width
            Height = Total_Height
            for Each in range(3):
                Width = max(1, Total_Width - (Scroll_Size if Show_Y else 0))
                Height = max(1, Total_Height - (Scroll_Size if Show_X else 0))
                Content_Width, Content_Height = self._Table_Size(Width)
                if bool(self._Scrollbar_Auto_Hide):
                    New_X = bool(self._Scrollbar_Active) and bool(self._Scrollbar_X) and Content_Width > Width + 2
                    New_Y = bool(self._Scrollbar_Active) and bool(self._Scrollbar_Y) and Content_Height > Height + 2
                else:
                    New_X = bool(self._Scrollbar_Active) and bool(self._Scrollbar_X)
                    New_Y = bool(self._Scrollbar_Active) and bool(self._Scrollbar_Y)
                if New_X == Show_X and New_Y == Show_Y:
                    break
                Show_X = New_X
                Show_Y = New_Y
            Width = max(1, Total_Width - (Scroll_Size if Show_Y else 0))
            Height = max(1, Total_Height - (Scroll_Size if Show_X else 0))
            Content_Width, Content_Height = self._Table_Size(Width)
            Layout = self._Log_Layout(Width)
            self._Content_Width = Content_Width
            self._Content_Height = Content_Height
            return {'Inset': Inset, 'X': Inset, 'Y': Inset, 'Width': Width, 'Height': Height, 'Total_Width': Total_Width, 'Total_Height': Total_Height, 'Scroll_Size': Scroll_Size, 'Horizontal': Show_X, 'Vertical': Show_Y, 'Content_Width': Content_Width, 'Content_Height': Content_Height, 'Layout': Layout, 'Heading_Height': Layout.get('Heading_Height', self._Heading_Height_Value()), 'Row_Heights': Layout.get('Row_Heights', []), 'Row_Tops': Layout.get('Row_Tops', [])}
        except Exception:
            return {'Inset': 0, 'X': 0, 'Y': 0, 'Width': max(1, int(Size.width)), 'Height': max(1, int(Size.height)), 'Total_Width': max(1, int(Size.width)), 'Total_Height': max(1, int(Size.height)), 'Scroll_Size': 0, 'Horizontal': False, 'Vertical': False, 'Content_Width': 1, 'Content_Height': 1}

    def _Clamp_Scroll(self, Area=None):
        try:
            if Area is None:
                if self._Widget is None:
                    return False
                Area = self._Area(self._Widget.GetClientSize())
            Max_X = max(0, int(Area['Content_Width']) - int(Area['Width']))
            Max_Y = max(0, int(Area['Content_Height']) - int(Area['Height']))
            self._Scroll_X = max(0, min(int(self._Scroll_X), Max_X))
            self._Scroll_Y = max(0, min(int(self._Scroll_Y), Max_Y))
            return True
        except Exception:
            self._Scroll_X = 0
            self._Scroll_Y = 0
            return False

    def _Column_Box(self, Column, Area):
        try:
            Widths = self._Column_Widths_Pixels(Area['Width'])
            X = Area['X'] - self._Scroll_X
            for Each in range(int(Column)):
                X += Widths[Each]
            return X, X + Widths[int(Column)]
        except Exception:
            return 0, 120

    def _Column_Resize_Enabled(self):
        try:
            return bool(getattr(self, '_Column_Resize', True))
        except Exception:
            return True

    def _Column_Sort_Enabled(self):
        try:
            return bool(getattr(self, '_Column_Sort', True))
        except Exception:
            return True

    def _Column_Resize_Grip_Value(self):
        try:
            return max(2, self._Int(getattr(self, '_Column_Resize_Grip', 6), 6))
        except Exception:
            return 6

    def _Column_Min_Width_Value(self, Area=None):
        try:
            Base = Area['Width'] if isinstance(Area, dict) and 'Width' in Area else (self._Widget.GetClientSize().width if self._Widget is not None else 800)
            return max(12, self._Size_Value(getattr(self, '_Column_Min_Width', 32), Base, 32))
        except Exception:
            return 32

    def _Set_Column_Resize_Cursor(self, Active=False):
        try:
            Active = bool(Active)
            if self._Widget is None or getattr(self, '_Column_Resize_Cursor', False) == Active:
                return True
            self._Widget.SetCursor(UI.Cursor(UI.CURSOR_SIZEWE if Active else UI.CURSOR_ARROW))
            self._Column_Resize_Cursor = Active
            return True
        except Exception:
            return False

    def _Header_Separator_From_Position(self, X, Y):
        try:
            if not self._Column_Resize_Enabled():
                return None
            Area = self._Area_Current()
            if Area is None:
                return None
            Heading_Height = Area.get('Heading_Height', self._Heading_Height_Value())
            if X < Area['X'] or X > Area['X'] + Area['Width'] or Y < Area['Y'] or Y > Area['Y'] + Heading_Height:
                return None
            Grip = self._Column_Resize_Grip_Value()
            for Column in range(self._Column_Count()):
                X1, X2 = self._Column_Box(Column, Area)
                if X2 < Area['X'] - Grip or X2 > Area['X'] + Area['Width'] + Grip:
                    continue
                if abs(int(X) - int(X2)) <= Grip:
                    return Column
            return None
        except Exception:
            return None

    def _Update_Column_Resize_Cursor(self, Event=None):
        try:
            if self._Column_Resize_Active:
                self._Set_Column_Resize_Cursor(True)
                return self._Column_Resize_Column
            Column = self._Header_Separator_From_Position(Event.GetX(), Event.GetY()) if Event is not None else None
            self._Set_Column_Resize_Cursor(Column is not None)
            return Column
        except Exception:
            return None

    def _Set_Column_Width_Pixel(self, Column, Width):
        try:
            Column = int(Column)
            if Column < 0 or Column >= self._Column_Count():
                return False
            Width = max(self._Column_Min_Width_Value(), int(round(float(Width))))
            Width_Text = f'{Width}px'
            Columns = list(self._Columns) if isinstance(self._Columns, (list, tuple)) else [{} for Each in range(self._Column_Count())]
            while len(Columns) <= Column:
                Columns.append({})
            Info = dict(Columns[Column]) if isinstance(Columns[Column], dict) else {'Heading': Columns[Column]}
            Info['Width'] = Width_Text
            Columns[Column] = Info
            self._Columns = Columns
            if isinstance(self._Column_Widths, (list, tuple)) and len(self._Column_Widths) > 0:
                Widths = list(self._Column_Widths)
                while len(Widths) <= Column:
                    Widths.append(self._Column_Data(len(Widths)).get('Width', Width_Text))
                Widths[Column] = Width_Text
                self._Column_Widths = Widths
            elif isinstance(self._Column_Widths, dict) and len(self._Column_Widths) > 0:
                Widths = dict(self._Column_Widths)
                Widths[Column] = Width_Text
                self._Column_Widths = Widths
            self._Invalidate_Layout()
            return Width
        except Exception:
            return False

    def _Column_Resize_Start(self, Column=None, Event=None):
        try:
            Column = int(Column)
            Area = self._Area_Current()
            if Area is None or Column < 0 or Column >= self._Column_Count():
                return False
            Widths = self._Column_Widths_Pixels(Area['Width'])
            self._Column_Resize_Column = Column
            self._Column_Resize_Start_X = int(Event.GetX()) if Event is not None else 0
            self._Column_Resize_Start_Width = int(Widths[Column])
            self._Column_Resize_Active = True
            self._Column_Resize_Last_X = self._Column_Resize_Start_X
            self._Tooltip_Cancel()
            self._Set_Column_Resize_Cursor(True)
            if self._Widget is not None and not self._Widget.HasCapture():
                self._Widget.CaptureMouse()
            return True
        except Exception:
            return False

    def _Column_Resize_Motion(self, Event=None):
        try:
            if not self._Column_Resize_Active or self._Column_Resize_Column is None or Event is None:
                return False
            Delta = int(Event.GetX()) - int(self._Column_Resize_Start_X)
            self._Column_Resize_Last_X = int(Event.GetX())
            Width = self._Set_Column_Width_Pixel(self._Column_Resize_Column, int(self._Column_Resize_Start_Width) + Delta)
            # Reflowing wrapped rows for each queued pointer sample can
            # hold up the release event. Share a redraw across a drag frame.
            if _Base == 'WB':
                if getattr(self, '_Resize_Paint', None) is None:
                    self._Resize_Paint = UI.CallLater(24, self._Paint_Column_Resize)
            else:
                Area = self._Area_Current()
                if Area is not None:
                    self._Clamp_Scroll(Area)
                self._Render()
            return Width is not False
        except Exception:
            return False

    def _Paint_Column_Resize(self):
        self._Resize_Paint = None
        if self._Column_Resize_Active and self._Widget is not None:
            self._Render()

    def _Column_Resize_End(self, Event=None):
        try:
            Column = self._Column_Resize_Column
            Active = bool(self._Column_Resize_Active)
            if _Base == 'WB':
                if getattr(self, '_Resize_Paint', None) is not None:
                    self._Resize_Paint.Stop()
                    self._Paint_Column_Resize()
                if Active:
                    self._Area_Current()
            self._Column_Resize_Column = None
            self._Column_Resize_Start_X = 0
            self._Column_Resize_Start_Width = 0
            self._Column_Resize_Active = False
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self._Set_Column_Resize_Cursor(False)
            if Active and Column is not None:
                Width = self._Column_Data(Column).get('Width', '')
                self._Fire_Change(Name='column_resize', Column=Column, Value=Width, Data={'Column':Column, 'Width':Width}, Raw_Event=Event)
            return True
        except Exception:
            return False

    def _Cell_Box(self, Row, Column, Area):
        X1, X2 = self._Column_Box(Column, Area)
        Row = int(Row)
        Tops = Area.get('Row_Tops', [])
        Heights = Area.get('Row_Heights', [])
        Top = Tops[Row] if 0 <= Row < len(Tops) else Row * self._Cell_Height_Value()
        Height = Heights[Row] if 0 <= Row < len(Heights) else self._Cell_Height_Value()
        Y1 = Area['Y'] + Area.get('Heading_Height', self._Heading_Height_Value()) + Top - self._Scroll_Y
        Y2 = Y1 + Height
        return X1, Y1, X2, Y2

    def _Heading_Box(self, Column, Area):
        X1, X2 = self._Column_Box(Column, Area)
        Y1 = Area['Y'] if bool(self._Sticky_Heading) else Area['Y'] - self._Scroll_Y
        Y2 = Y1 + Area.get('Heading_Height', self._Heading_Height_Value())
        return X1, Y1, X2, Y2

    def _Align_Anchor(self, Value):
        try:
            Text = str(Value).strip().lower()
            if Text in ['right', 'e', 'east']:
                return 'e'
            if Text in ['center', 'middle', 'c']:
                return 'center'
            return 'w'
        except Exception:
            return 'w'

    def _Normalize_Cell(self, Value):
        try:
            if isinstance(Value, dict):
                Return = dict(Value)
                if 'Text' not in Return and 'Value' in Return:
                    Return['Text'] = Return.get('Value')
                if 'Value' not in Return and 'Text' in Return:
                    Return['Value'] = Return.get('Text')
                return Return
            if isinstance(Value, (list, tuple)) and len(Value) == 2:
                return {'Image': Value[0], 'Value': Value[1], 'Text': Value[1]}
            return {'Value': Value, 'Text': Value}
        except Exception:
            return {'Value': '', 'Text': ''}

    def _Row_Data(self, Row):
        try:
            if 0 <= int(Row) < len(self._Rows):
                Value = self._Rows[int(Row)]
                if isinstance(Value, dict):
                    return Value
                return {'Cells': Value}
            return {'Cells': []}
        except Exception:
            return {'Cells': []}

    def _Cell_Data(self, Row, Column):
        try:
            Row_Data = self._Row_Data(Row)
            Cells = Row_Data.get('Cells', [])
            if isinstance(Cells, dict):
                Key = str(Column)
                Heading = str(self._Column_Data(Column).get('Heading', ''))
                if Key in Cells:
                    return self._Normalize_Cell(Cells.get(Key))
                if Heading in Cells:
                    return self._Normalize_Cell(Cells.get(Heading))
                return self._Normalize_Cell('')
            if isinstance(Cells, (list, tuple)) and 0 <= int(Column) < len(Cells):
                return self._Normalize_Cell(Cells[int(Column)])
            return self._Normalize_Cell('')
        except Exception:
            return self._Normalize_Cell('')

    def _Sort_Cell_Key(self, Row, Column):
        try:
            Cell = self._Cell_Data(Row, Column)
            Value = Cell.get('Value', Cell.get('Text', ''))
            if Value is None or Value is False:
                return 'empty', None
            if isinstance(Value, str):
                Text = Value.strip()
                if Text == '':
                    return 'empty', None
                try:
                    Number = float(Text.replace(',', ''))
                    if math.isfinite(Number):
                        return 'number', Number
                except Exception:
                    pass
                return 'text', Text.casefold()
            if isinstance(Value, bool):
                return 'text', str(Value).casefold()
            try:
                Number = float(Value)
                if math.isfinite(Number):
                    return 'number', Number
            except Exception:
                pass
            Text = str(Value).strip()
            if Text == '':
                return 'empty', None
            return 'text', Text.casefold()
        except Exception:
            return 'empty', None

    def _Apply_Row_Order(self, Order):
        try:
            Map = {Old: New for New, Old in enumerate(Order)}
            self._Rows = [self._Rows[Old] for Old in Order]
            self._Row_Styles = {Map[Key]: Value for Key, Value in self._Row_Styles.items() if Key in Map}
            self._Cell_Styles = {(Map[Row], Column): Value for (Row, Column), Value in self._Cell_Styles.items() if Row in Map}
            if self._Selected_Row is not None and self._Selected_Row in Map:
                self._Selected_Row = Map[self._Selected_Row]
            elif self._Selected_Row is not None:
                self._Selected_Row = None
                self._Selected_Column = None
            if self._Hover_Row is not None and self._Hover_Row in Map:
                self._Hover_Row = Map[self._Hover_Row]
            else:
                self._Hover_Row = None
            return True
        except Exception:
            return False

    def _Sort_By_Column(self, Column=0, Ascending=None, Raw_Event=None):
        try:
            Column = int(Column)
            if Column < 0 or Column >= self._Column_Count():
                return False
            if Ascending is None:
                Ascending = False if self._Header_Sort_Column == Column and bool(self._Header_Sort_Ascending) else True
            Ascending = bool(Ascending)
            Numbers = []
            Texts = []
            Empty = []
            for Row in range(len(self._Rows)):
                Kind, Value = self._Sort_Cell_Key(Row, Column)
                if Kind == 'number':
                    Numbers.append((Value, Row))
                elif Kind == 'text':
                    Texts.append((Value, Row))
                else:
                    Empty.append(Row)
            Numbers.sort(key=lambda Item: Item[0], reverse=not Ascending)
            Texts.sort(key=lambda Item: Item[0], reverse=not Ascending)
            Order = [Row for Value, Row in Numbers] + [Row for Value, Row in Texts] + Empty
            if len(Order) == len(self._Rows):
                self._Apply_Row_Order(Order)
            self._Header_Sort_Column = Column
            self._Header_Sort_Ascending = Ascending
            self._Invalidate_Layout()
            self._Render()
            self._Fire_Change(Name='sort', Column=Column, Value=Ascending, Data={'Column':Column, 'Ascending':Ascending, 'Heading':self._Column_Data(Column).get('Heading', '')}, Raw_Event=Raw_Event)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Sort_By_Column -> {E}')
            return False

    def _Cell_Style(self, Row, Column):
        try:
            Column_Info = self._Column_Data(Column)
            Column_Align = Column_Info.get('Cell_Align', Column_Info.get('Align', self._Cell_Align))
            Row_Data = self._Row_Data(Row)
            Row_Style = dict(Row_Data.get('Style', {})) if isinstance(Row_Data.get('Style', {}), dict) else {}
            Row_Style.update(dict(self._Row_Styles.get(int(Row), {})))
            Cell_Data = self._Cell_Data(Row, Column)
            Cell_Style = dict(self._Cell_Styles.get((int(Row), int(Column)), {}))
            for Key in ['Background', 'Foreground', 'Font_Size', 'Font_Weight', 'Font_Family', 'Align']:
                if Key in Cell_Data:
                    Cell_Style[Key] = Cell_Data[Key]
            Background = Cell_Style.get('Background', Row_Style.get('Background', self._Cell_Background))
            Foreground = Cell_Style.get('Foreground', Row_Style.get('Foreground', self._Cell_Foreground))
            Font_Size = Cell_Style.get('Font_Size', Row_Style.get('Font_Size', self._Cell_Font_Size))
            Font_Weight = Cell_Style.get('Font_Weight', Row_Style.get('Font_Weight', self._Cell_Font_Weight))
            Font_Family = Cell_Style.get('Font_Family', Row_Style.get('Font_Family', self._Cell_Font_Family))
            Align = Cell_Style.get('Align', Row_Style.get('Align', Column_Align))
            if int(Row) == self._Selected_Row:
                Background = self._Selected_Background
                if self._Selected_Foreground not in [None, False, '']:
                    Foreground = self._Selected_Foreground
            elif self._Hover_Background not in [None, False, ''] and int(Row) == self._Hover_Row:
                Background = self._Hover_Background
            return self._Color_Value(Background, '#ffffff'), self._Color_Value(Foreground, '#000000'), Font_Size, Font_Weight, Font_Family, Align
        except Exception:
            return '#ffffff', '#000000', 12, 'normal', 'Helvetica', 'left'

    def _Heading_Style(self, Column):
        try:
            Info = self._Column_Data(Column)
            Style = dict(self._Heading_Styles.get(int(Column), {}))
            for Key in ['Heading_Background', 'Heading_Foreground', 'Heading_Font_Size', 'Heading_Font_Weight', 'Heading_Font_Family']:
                if Key in Info:
                    Style[Key.replace('Heading_', '')] = Info[Key]
            for Key in ['Background', 'Foreground', 'Font_Size', 'Font_Weight', 'Font_Family']:
                if Key in Info:
                    Style[Key] = Info[Key]
            if 'Heading_Align' in Info:
                Style['Align'] = Info['Heading_Align']
            elif 'Align' in Info:
                Style['Align'] = Info['Align']
            Background = Style.get('Background', self._Heading_Background)
            Foreground = Style.get('Foreground', self._Heading_Foreground)
            Font_Size = Style.get('Font_Size', self._Heading_Font_Size)
            Font_Weight = Style.get('Font_Weight', self._Heading_Font_Weight)
            Font_Family = Style.get('Font_Family', self._Heading_Font_Family)
            Align = Style.get('Align', self._Heading_Align)
            return self._Color_Value(Background, '#f3f4f6'), self._Color_Value(Foreground, '#000000'), Font_Size, Font_Weight, Font_Family, Align
        except Exception:
            return '#f3f4f6', '#000000', 12, 'bold', 'Helvetica', 'left'

    def _Image_Record(self, Value):
        try:
            Seen = set()
            while isinstance(Value, str) and Value in self._Images and Value not in Seen:
                Seen.add(Value)
                Record = self._Images.get(Value)
                if isinstance(Record, dict) and 'Source' in Record:
                    return Record
                Value = Record
            return {'Source': Value, 'Color': None}
        except Exception:
            return {'Source': Value, 'Color': None}

    def _Image_Source(self, Value):
        try:
            return self._Image_Record(Value).get('Source')
        except Exception:
            return Value

    def _Image_Color(self, Value):
        try:
            Record = self._Image_Record(Value)
            Color = Record.get('Color', None)
            if Color in [None, False, '']:
                Source = Record.get('Source')
                if isinstance(Source, str) and Source in self._Images:
                    return self._Image_Color(Source)
            return Color
        except Exception:
            return None

    def _Image_Key_Value(self, Value):
        try:
            Value = self._Image_Source(Value)
            if self._Is_Empty(Value):
                return ''
            if PIL_Image is not None and isinstance(Value, PIL_Image.Image):
                return f'pil:{id(Value)}:{Value.size}:{Value.mode}'
            if isinstance(Value, bytes):
                return f'bytes:{len(Value)}:{hash(Value[:64])}'
            return str(Value)
        except Exception:
            return str(id(Value))

    def _Is_SVG_Value(self, Value):
        try:
            if isinstance(Value, os.PathLike):
                Value = os.fspath(Value)
            if not isinstance(Value, str):
                return False
            Text = Value.strip().lower().split('?', 1)[0]
            return Text.startswith('data:image/svg') or Text.endswith('.svg')
        except Exception:
            return False

    def _SVG_To_Image_Copy(self, Value):
        try:
            import cairosvg
            if isinstance(Value, str) and Value.startswith('data:image/svg'):
                Header, Encoded = Value.split(',', 1)
                Data = base64.b64decode(Encoded) if ';base64' in Header else urllib.parse.unquote_to_bytes(Encoded)
                PNG_Data = cairosvg.svg2png(bytestring=Data)
            else:
                PNG_Data = cairosvg.svg2png(url=os.fspath(Value))
            with PIL_Image.open(io.BytesIO(PNG_Data)) as Image_Value:
                return Image_Value.copy()
        except Exception:
            return None

    def _Tint_Image(self, Image_Obj, Foreground=False):
        try:
            if Foreground in [None, False, ''] or PIL_ImageColor is None:
                return Image_Obj
            Red, Green, Blue = PIL_ImageColor.getrgb(str(Foreground))[:3]
            Temp = Image_Obj.copy()
            if Temp.mode != 'RGBA':
                Temp = Temp.convert('RGBA')
            Alpha = Temp.getchannel('A') if 'A' in Temp.getbands() else PIL_Image.new('L', Temp.size, 255)
            Tinted = PIL_Image.new('RGBA', Temp.size, (Red, Green, Blue, 0))
            Tinted.putalpha(Alpha)
            return Tinted
        except Exception:
            return Image_Obj

    def _Open_Image_Copy(self, Value):
        try:
            if PIL_Image is None:
                return None
            Value = self._Image_Source(Value)
            if self._Is_Empty(Value):
                return None
            if isinstance(Value, os.PathLike):
                Value = os.fspath(Value)
            if isinstance(Value, (bytearray, memoryview)):
                Value = bytes(Value)
            if isinstance(Value, PIL_Image.Image):
                return Value.copy()
            Module_Name = getattr(type(Value), '__module__', '')
            if Module_Name.startswith('numpy'):
                Array = Value
                if getattr(Array, 'ndim', 0) == 2:
                    return PIL_Image.fromarray(Array).copy()
                if getattr(Array, 'ndim', 0) == 3:
                    return PIL_Image.fromarray(Array).copy()
            if isinstance(Value, bytes):
                with PIL_Image.open(io.BytesIO(Value)) as Image_Value:
                    return Image_Value.copy()
            if isinstance(Value, str):
                if self._Is_SVG_Value(Value):
                    Image = self._SVG_To_Image_Copy(Value)
                    if Image is not None:
                        return Image
                if Value.startswith('data:'):
                    Header, Encoded = Value.split(',', 1)
                    Data = base64.b64decode(Encoded) if ';base64' in Header else urllib.parse.unquote_to_bytes(Encoded)
                    with PIL_Image.open(io.BytesIO(Data)) as Image_Value:
                        return Image_Value.copy()
                Parsed = urllib.parse.urlparse(Value)
                if Parsed.scheme == 'file':
                    Local_Path = urllib.parse.unquote(Parsed.path or '')
                    if os.name == 'nt' and Local_Path.startswith('/'):
                        Local_Path = Local_Path[1:]
                    if os.path.exists(Local_Path):
                        with PIL_Image.open(Local_Path) as Image_Value:
                            return Image_Value.copy()
                Value = self._GUI._Asset_Path(Value)
                if os.path.exists(Value):
                    with PIL_Image.open(Value) as Image_Value:
                        return Image_Value.copy()
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Open_Image_Copy -> {E}')
            return None

    def _Bitmap(self, Source, Width=None, Height=None, Foreground=None):
        try:
            if PIL_Image is None or self._Is_Empty(Source):
                return None
            Width = self._Size_Value(Width if Width not in [None, False, ''] else self._Image_Width, self._Widget.GetClientSize().width if self._Widget is not None else 800, 18)
            Height = self._Size_Value(Height if Height not in [None, False, ''] else self._Image_Height, self._Widget.GetClientSize().height if self._Widget is not None else 260, 18)
            Color = self._Image_Color(Source) if Foreground in [None, False, ''] else Foreground
            Key = f'{self._Image_Key_Value(Source)}:{Width}:{Height}:{Color}:{self._Image_Aspect_Ratio}'
            if Key in self._Bitmap_Cache:
                return self._Cache_Image(self._Bitmap_Cache, Key, self._Bitmap_Cache.pop(Key))
            Source_Key = self._Image_Key_Value(Source)
            Image = self._Image_Source_Cache.pop(Source_Key) if Source_Key in self._Image_Source_Cache else self._Open_Image_Copy(Source)
            self._Cache_Image(self._Image_Source_Cache, Source_Key, Image)
            if Image is None:
                return None
            Image = Image.copy()
            if Image.mode not in ['RGB', 'RGBA']:
                Image = Image.convert('RGBA')
            Image = self._Tint_Image(Image, Color)
            if self._Image_Aspect_Ratio:
                Source_Width, Source_Height = Image.size
                Scale = min(float(Width) / max(1, float(Source_Width)), float(Height) / max(1, float(Source_Height)))
                Width = max(1, int(round(float(Source_Width) * Scale)))
                Height = max(1, int(round(float(Source_Height) * Scale)))
            Image = Image.resize((Width, Height), PIL_Image.Resampling.LANCZOS).convert('RGBA')
            Bitmap = UI.Bitmap.FromBufferRGBA(Width, Height, Image.tobytes())
            self._Cache_Image(self._Bitmap_Cache, Key, Bitmap)
            return Bitmap
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Bitmap -> {E}')
            return None

    def _Cache_Image(self, Cache, Key, Value):
        # Retain recent render variants without keeping every historical row image.
        Source = Cache is self._Image_Source_Cache
        if Source:
            Size = int(Value.width) * int(Value.height) * max(4, len(Value.getbands())) if Value is not None else 0
            self._Image_Source_Cache_Bytes -= self._Image_Source_Cache_Sizes.pop(Key, 0)
            if Size > 16 * 1024 * 1024:
                Cache.pop(Key, None)
                return Value
            self._Image_Source_Cache_Sizes[Key] = Size
            self._Image_Source_Cache_Bytes += Size
        Cache[Key] = Value
        while len(Cache) > 256 or (Source and self._Image_Source_Cache_Bytes > 16 * 1024 * 1024):
            Oldest = next(iter(Cache))
            Cache.pop(Oldest)
            if Source:
                self._Image_Source_Cache_Bytes -= self._Image_Source_Cache_Sizes.pop(Oldest, 0)
        return Value

    def _Clear_Image_Cache(self):
        self._Image_Source_Cache = {}
        self._Image_Source_Cache_Sizes = {}
        self._Image_Source_Cache_Bytes = 0
        self._Image_Cache = {}
        self._Bitmap_Cache = {}

    def _Text_Measure(self, DC, Text, Font):
        try:
            DC.SetFont(Font)
            return DC.GetTextExtent(str(Text))
        except Exception:
            return UI.Size(len(str(Text)) * 7, 16)

    def _Trim_Text(self, DC, Text, Width, Font):
        try:
            Text = '' if Text is None else str(Text)
            if self._Text_Measure(DC, Text, Font).width <= Width:
                return Text
            Suffix = '...'
            while len(Text) > 0 and self._Text_Measure(DC, Text + Suffix, Font).width > Width:
                Text = Text[:-1]
            return Text + Suffix if Text != '' else ''
        except Exception:
            return str(Text)

    def _Draw_Text(self, DC, X1, Y1, X2, Y2, Text, Fill, Font, Align='left', Offset=0):
        try:
            DC.SetFont(Font)
            DC.SetTextForeground(_Color(Fill, '#000000'))
            Padding = max(0, self._Int(self._Cell_Padding, 8))
            Text_Width = max(1, int(X2 - X1 - Offset - Padding * 2))
            Value = self._Trim_Text(DC, Text, Text_Width, Font)
            Size = self._Text_Measure(DC, Value, Font)
            Anchor = self._Align_Anchor(Align)
            if Anchor == 'e':
                Text_X = X2 - Padding - Size.width
            elif Anchor == 'center':
                Text_X = X1 + Offset + int((X2 - X1 - Offset - Size.width) / 2)
            else:
                Text_X = X1 + Offset + Padding
            Text_Y = Y1 + int((Y2 - Y1 - Size.height) / 2)
            DC.DrawText(Value, int(Text_X), int(Text_Y))
            return True
        except Exception:
            return False

    def _Draw_Text_Lines(self, DC, X1, Y1, X2, Y2, Lines, Fill, Font, Align='left', Offset=0):
        try:
            DC.SetFont(Font)
            DC.SetTextForeground(_Color(Fill, '#000000'))
            Padding = max(0, self._Int(self._Cell_Padding, 8))
            Width = max(1, int(X2 - X1 - Offset - Padding * 2))
            Line_Height = self._Text_Line_Height(DC, Font)
            Gap = self._Text_Line_Gap_Value()
            Count = max(1, len(Lines))
            Block_Height = Count * Line_Height + max(0, Count - 1) * Gap
            Text_Y = Y1 + int((Y2 - Y1 - Block_Height) / 2)
            Anchor = self._Align_Anchor(Align)
            for Line in Lines:
                Line = self._Trim_Text(DC, Line, Width, Font)
                Size = self._Text_Measure(DC, Line, Font)
                if Anchor == 'e':
                    Text_X = X2 - Padding - Size.width
                elif Anchor == 'center':
                    Text_X = X1 + Offset + int((X2 - X1 - Offset - Size.width) / 2)
                else:
                    Text_X = X1 + Offset + Padding
                DC.DrawText(Line, int(Text_X), int(Text_Y))
                Text_Y += Line_Height + Gap
            return True
        except Exception:
            return False

    def _Draw_Cell_Content(self, DC, X1, Y1, X2, Y2, Cell_Data, Foreground, Font, Align):
        try:
            Text = Cell_Data.get('Text', Cell_Data.get('Value', ''))
            Text = '' if Text is None else str(Text)
            Source = Cell_Data.get('Image', Cell_Data.get('Path', Cell_Data.get('Icon', None)))
            Width = Cell_Data.get('Image_Width', self._Image_Width)
            Height = Cell_Data.get('Image_Height', self._Image_Height)
            Image_Foreground = Cell_Data.get('Image_Color', Cell_Data.get('Image_Foreground', None))
            Bitmap = None if self._Is_Empty(Source) else self._Bitmap(Source, Width, Height, Image_Foreground)
            Padding = max(0, self._Int(self._Cell_Padding, 8))
            Available = max(1, int(X2 - X1 - Padding * 2))
            Gap = int(self._Number(Cell_Data.get('Image_Gap', self._Image_Gap), 6)) if Bitmap is not None and Text != '' else 0
            Image_Width = int(Bitmap.GetWidth()) if Bitmap is not None else 0
            Image_Height = int(Bitmap.GetHeight()) if Bitmap is not None else 0
            Text_Available = max(1, Available - Image_Width - Gap)
            Lines = self._Wrap_Text_Lines(DC, Text, Text_Available, Font, False) if Text != '' else []
            Text_Width = max([self._Text_Measure(DC, Line, Font).width for Line in Lines], default=0)
            Text_Height = self._Text_Block_Height(DC, Lines, Font) if len(Lines) > 0 else 0
            Total_Width = Image_Width + Gap + Text_Width
            Total_Height = max(Image_Height, Text_Height)
            Anchor = self._Align_Anchor(Align)
            if Bitmap is None:
                if self._Text_Wrap_Enabled(False) or '\n' in Text:
                    self._Draw_Text_Lines(DC, X1, Y1, X2, Y2, Lines if len(Lines) > 0 else [''], Foreground, Font, Align, 0)
                else:
                    self._Draw_Text(DC, X1, Y1, X2, Y2, Text, Foreground, Font, Align, 0)
                return True
            if Anchor == 'e':
                Start_X = X2 - Padding - Total_Width
            elif Anchor == 'center':
                Start_X = X1 + (X2 - X1 - Total_Width) / 2
            else:
                Start_X = X1 + Padding
            Start_X = max(X1 + Padding, min(Start_X, X2 - Padding - max(1, Total_Width)))
            Group_Y = Y1 + int((Y2 - Y1 - Total_Height) / 2)
            Image_Y = Group_Y + int((Total_Height - Image_Height) / 2)
            DC.DrawBitmap(Bitmap, int(Start_X), int(Image_Y), True)
            if len(Lines) > 0:
                DC.SetFont(Font)
                DC.SetTextForeground(_Color(Foreground, '#000000'))
                Text_X = Start_X + Image_Width + Gap
                Text_Y = Group_Y + int((Total_Height - Text_Height) / 2)
                Line_Height = self._Text_Line_Height(DC, Font)
                Gap_Y = self._Text_Line_Gap_Value()
                for Line in Lines:
                    Line = self._Trim_Text(DC, Line, Text_Available, Font)
                    DC.DrawText(Line, int(Text_X), int(Text_Y))
                    Text_Y += Line_Height + Gap_Y
            return True
        except Exception:
            return False

    def _Draw_Rect(self, DC, X1, Y1, X2, Y2, Background, Outline=False, Width=0):
        try:
            DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
            DC.SetPen(UI.Pen(_Color(Outline, '#000000'), max(0, int(Width))) if Width > 0 else UI.TRANSPARENT_PEN)
            DC.DrawRectangle(int(X1), int(Y1), max(0, int(X2 - X1)), max(0, int(Y2 - Y1)))
            return True
        except Exception:
            return False

    def _Draw_Cell(self, DC, Row, Column, Area):
        try:
            X1, Y1, X2, Y2 = self._Cell_Box(Row, Column, Area)
            Background, Foreground, Font_Size, Font_Weight, Font_Family, Align = self._Cell_Style(Row, Column)
            Cell_Data = self._Cell_Data(Row, Column)
            Grid_Size = max(0, self._Int(self._Grid_Size, 1))
            self._Draw_Rect(DC, X1, Y1, X2, Y2, Background, self._Color_Value(self._Grid_Color, '#d9d9d9'), Grid_Size)
            Font = self._Font_Object(Font_Family, Font_Size, Font_Weight)
            self._Draw_Cell_Content(DC, X1, Y1, X2, Y2, Cell_Data, Foreground, Font, Align)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Cell -> {E}')
            return False

    def _Draw_Heading(self, DC, Column, Area):
        try:
            X1, Y1, X2, Y2 = self._Heading_Box(Column, Area)
            Background, Foreground, Font_Size, Font_Weight, Font_Family, Align = self._Heading_Style(Column)
            Text = self._Column_Data(Column).get('Heading', '')
            Grid_Size = max(0, self._Int(self._Grid_Size, 1))
            self._Draw_Rect(DC, X1, Y1, X2, Y2, Background, self._Color_Value(self._Grid_Color, '#d9d9d9'), Grid_Size)
            Font = self._Font_Object(Font_Family, Font_Size, Font_Weight)
            if self._Text_Wrap_Enabled(True) or '\n' in str(Text):
                Padding = max(0, self._Int(self._Cell_Padding, 8))
                Lines = self._Wrap_Text_Lines(DC, Text, max(1, int(X2 - X1 - Padding * 2)), Font, True)
                self._Draw_Text_Lines(DC, X1, Y1, X2, Y2, Lines, Foreground, Font, Align, 0)
            else:
                self._Draw_Text(DC, X1, Y1, X2, Y2, Text, Foreground, Font, Align, 0)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Heading -> {E}')
            return False

    def _Visible_Rows(self, Area):
        try:
            Tops = Area.get('Row_Tops', [])
            Heights = Area.get('Row_Heights', [])
            Heading_Height = Area.get('Heading_Height', self._Heading_Height_Value())
            Top = max(0, int(self._Scroll_Y) - self._Cell_Height_Value() * 2)
            Bottom = int(self._Scroll_Y) + max(1, int(Area['Height']) - int(Heading_Height)) + self._Cell_Height_Value() * 2
            Start = 0
            End = len(self._Rows)
            for Row in range(len(self._Rows)):
                Row_Top = Tops[Row] if Row < len(Tops) else Row * self._Cell_Height_Value()
                Row_Height = Heights[Row] if Row < len(Heights) else self._Cell_Height_Value()
                if Row_Top + Row_Height >= Top:
                    Start = Row
                    break
            for Row in range(Start, len(self._Rows)):
                Row_Top = Tops[Row] if Row < len(Tops) else Row * self._Cell_Height_Value()
                if Row_Top > Bottom:
                    End = Row + 1
                    break
            return Start, End
        except Exception:
            return 0, len(self._Rows)

    def _Draw_Drag_Indicator(self, DC, Area):
        try:
            if not bool(self._Row_Drag) or not self._Drag_Active or self._Drag_Target_Row is None:
                return False
            Row = max(0, min(int(self._Drag_Target_Row), len(self._Rows) - 1))
            Tops = Area.get('Row_Tops', [])
            Heights = Area.get('Row_Heights', [])
            Top = Tops[Row] if Row < len(Tops) else Row * self._Cell_Height_Value()
            Height = Heights[Row] if Row < len(Heights) else self._Cell_Height_Value()
            Y = Area['Y'] + Area.get('Heading_Height', self._Heading_Height_Value()) + Top - self._Scroll_Y
            if self._Drag_Row is not None and int(self._Drag_Row) < Row:
                Y += Height
            DC.SetPen(UI.Pen(_Color(self._Row_Drag_Indicator_Color, '#2563eb'), max(1, self._Int(self._Row_Drag_Indicator_Size, 2))))
            DC.DrawLine(int(Area['X']), int(Y), int(Area['X'] + Area['Width']), int(Y))
            return True
        except Exception:
            return False

    def _Draw_Scrollbars(self, DC, Area):
        try:
            self._VScrollbar_Box = None
            self._HScrollbar_Box = None
            if not bool(self._Scrollbar_Active):
                return False
            Scroll_Size = Area['Scroll_Size']
            Track = self._Color_Value(getattr(self, '_Scrollbar_Track_Color', False), self._Get_Background())
            Thumb = self._Color_Value(getattr(self, '_Scrollbar_Color', False), self._Get_Border_Color())
            if Area['Vertical']:
                X = Area['X'] + Area['Width']
                Y = Area['Y']
                Height = Area['Height']
                self._Draw_Rect(DC, X, Y, X + Scroll_Size, Y + Height, Track, False, 0)
                Ratio = max(0.08, min(1.0, Area['Height'] / max(1, Area['Content_Height'])))
                Thumb_Height = max(18, int(Height * Ratio))
                Thumb_Range = max(1, Height - Thumb_Height)
                Thumb_Y = Y + int((self._Scroll_Y / max(1, Area['Content_Height'] - Area['Height'])) * Thumb_Range)
                self._Draw_Rect(DC, X, Thumb_Y, X + Scroll_Size, Thumb_Y + Thumb_Height, Thumb, False, 0)
                self._VScrollbar_Box = {'X': X, 'Y': Y, 'Width': Scroll_Size, 'Height': Height, 'Thumb_Y': Thumb_Y, 'Thumb_Height': Thumb_Height}
            if Area['Horizontal']:
                X = Area['X']
                Y = Area['Y'] + Area['Height']
                Width = Area['Width']
                self._Draw_Rect(DC, X, Y, X + Width, Y + Scroll_Size, Track, False, 0)
                Ratio = max(0.08, min(1.0, Area['Width'] / max(1, Area['Content_Width'])))
                Thumb_Width = max(18, int(Width * Ratio))
                Thumb_Range = max(1, Width - Thumb_Width)
                Thumb_X = X + int((self._Scroll_X / max(1, Area['Content_Width'] - Area['Width'])) * Thumb_Range)
                self._Draw_Rect(DC, Thumb_X, Y, Thumb_X + Thumb_Width, Y + Scroll_Size, Thumb, False, 0)
                self._HScrollbar_Box = {'X': X, 'Y': Y, 'Width': Width, 'Height': Scroll_Size, 'Thumb_X': Thumb_X, 'Thumb_Width': Thumb_Width}
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Scrollbars -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            Area = self._Area(Size)
            self._Clamp_Scroll(Area)
            Area = self._Area(Size)
            self._Last_Area = Area
            Heading_Height = Area.get('Heading_Height', self._Heading_Height_Value())
            Row_Y = Area['Y'] + Heading_Height if bool(self._Sticky_Heading) else Area['Y']
            DC.SetClippingRegion(Area['X'], Row_Y, Area['Width'], max(1, Area['Height'] - (Heading_Height if bool(self._Sticky_Heading) else 0)))
            Start, End = self._Visible_Rows(Area)
            for Row in range(Start, End):
                for Column in range(self._Column_Count()):
                    self._Draw_Cell(DC, Row, Column, Area)
            DC.DestroyClippingRegion()
            DC.SetClippingRegion(Area['X'], Area['Y'], Area['Width'], Area['Height'])
            for Column in range(self._Column_Count()):
                self._Draw_Heading(DC, Column, Area)
            self._Draw_Drag_Indicator(DC, Area)
            DC.DestroyClippingRegion()
            self._Draw_Scrollbars(DC, Area)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Render(self):
        try:
            if self._Widget is not None and not self._Render_Block:
                self._Widget.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render -> {E}')
            return False

    def _Area_Current(self):
        try:
            if self._Widget is None:
                return None
            Area = self._Area(self._Widget.GetClientSize())
            self._Clamp_Scroll(Area)
            return self._Area(self._Widget.GetClientSize())
        except Exception:
            return None

    def _Cell_At(self, X, Y):
        try:
            Area = self._Area_Current()
            if Area is None:
                return None
            Heading_Height = Area.get('Heading_Height', self._Heading_Height_Value())
            if X < Area['X'] or X > Area['X'] + Area['Width'] or Y < Area['Y'] + Heading_Height or Y > Area['Y'] + Area['Height']:
                return None
            Column = None
            Local_X = float(X - Area['X'] + self._Scroll_X)
            Current_X = 0
            Widths = self._Column_Widths_Pixels(Area['Width'])
            for Each, Width in enumerate(Widths):
                Next_X = Current_X + Width
                if Current_X <= Local_X < Next_X:
                    Column = Each
                    break
                Current_X = Next_X
            if Column is None:
                return None
            Local_Y = float(Y - Area['Y'] - Heading_Height) + float(self._Scroll_Y)
            Tops = Area.get('Row_Tops', [])
            Heights = Area.get('Row_Heights', [])
            for Row in range(len(self._Rows)):
                Top = Tops[Row] if Row < len(Tops) else Row * self._Cell_Height_Value()
                Height = Heights[Row] if Row < len(Heights) else self._Cell_Height_Value()
                if Top <= Local_Y < Top + Height:
                    return Row, Column
            return None
        except Exception:
            return None

    def _Heading_From_Position(self, X, Y):
        try:
            Area = self._Area_Current()
            if Area is None:
                return None
            if X < Area['X'] or X > Area['X'] + Area['Width'] or Y < Area['Y'] or Y > Area['Y'] + Area.get('Heading_Height', self._Heading_Height_Value()):
                return None
            Local_X = float(X - Area['X'] + self._Scroll_X)
            Current_X = 0
            for Each, Width in enumerate(self._Column_Widths_Pixels(Area['Width'])):
                Next_X = Current_X + Width
                if Current_X <= Local_X < Next_X:
                    return Each
                Current_X = Next_X
            return None
        except Exception:
            return None

    def _Make_Event(self, Row=None, Column=None, Value=None, Name=None, Data=None, Raw_Event=None, **Extra):
        try:
            Event = SimpleNamespace(sender=self, row=Row, column=Column, value=Value, name=Name, data=Data, selected=self.Selected(), event=Raw_Event, raw_event=Raw_Event, wx_event=Raw_Event, widget=self._Widget)
            if Raw_Event is not None:
                try:
                    Event.x = Raw_Event.GetX()
                    Event.y = Raw_Event.GetY()
                    Event.X = Raw_Event.GetX()
                    Event.Y = Raw_Event.GetY()
                except Exception:
                    pass
                try:
                    Position = UI.GetMousePosition()
                    Event.x_root = Position.x
                    Event.y_root = Position.y
                    Event.root_x = Position.x
                    Event.root_y = Position.y
                except Exception:
                    pass
            for Key, Value in Extra.items():
                setattr(Event, Key, Value)
            return Event
        except Exception:
            return SimpleNamespace(sender=self)

    def _Fire_Select(self, Raw_Event=None):
        try:
            if self._On_Select:
                _Maybe_Call(self._On_Select, self._Make_Event(Row=self._Selected_Row, Column=self._Selected_Column, Value=self.Get(self._Selected_Row, self._Selected_Column), Name='select', Raw_Event=Raw_Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire_Select -> {E}')
            return False

    def _Fire_Click(self, Row=None, Column=None, Name='click', Raw_Event=None):
        try:
            Data = deepcopy(self._Rows[int(Row)]) if Row is not None and 0 <= int(Row) < len(self._Rows) else None
            Value = self.Get(Row, Column) if Row is not None and Column is not None else None
            if self._On_Click:
                _Maybe_Call(self._On_Click, self._Make_Event(Row=Row, Column=Column, Value=Value, Name=Name, Data=Data, Raw_Event=Raw_Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire_Click -> {E}')
            return False

    def _Fire_Double_Click(self, Row=None, Column=None, Name='double_click', Raw_Event=None):
        try:
            Data = deepcopy(self._Rows[int(Row)]) if Row is not None and 0 <= int(Row) < len(self._Rows) else None
            Value = self.Get(Row, Column) if Row is not None and Column is not None else None
            if self._On_Double_Click:
                _Maybe_Call(self._On_Double_Click, self._Make_Event(Row=Row, Column=Column, Value=Value, Name=Name, Data=Data, Raw_Event=Raw_Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire_Double_Click -> {E}')
            return False

    def _Fire_Change(self, Name='change', Row=None, Column=None, Value=None, Data=None, Raw_Event=None):
        try:
            if self._On_Change:
                _Maybe_Call(self._On_Change, self._Make_Event(Row=Row, Column=Column, Value=Value, Name=Name, Data=Data, Raw_Event=Raw_Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire_Change -> {E}')
            return False

    def _Fire_Row_Move(self, From_Row=None, To_Row=None, Data=None, Raw_Event=None):
        try:
            if self._On_Row_Move:
                _Maybe_Call(self._On_Row_Move, self._Make_Event(Row=To_Row, Column=None, Value=None, Name='row_move', Data=Data, Raw_Event=Raw_Event, from_row=From_Row, to_row=To_Row, From_Row=From_Row, To_Row=To_Row, rows=self.Rows(), Rows=self.Rows()))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire_Row_Move -> {E}')
            return False

    def _Tooltip_Text(self, Row, Column=None):
        try:
            Lines = []
            for Each in range(self._Column_Count()):
                Heading = self._Column_Data(Each).get('Heading', '')
                Heading = str(Heading) if Heading not in [None, False, ''] else 'Column ' + str(Each + 1)
                Cell_Data = self._Cell_Data(Row, Each)
                if 'Tooltip' in Cell_Data:
                    Value = Cell_Data.get('Tooltip')
                else:
                    Value = Cell_Data.get('Text', Cell_Data.get('Value', ''))
                if Value in [None, False]:
                    Value = ''
                Lines.append(Heading + ': ' + str(Value))
            return '\n'.join(Lines)
        except Exception:
            return ''

    def _Tooltip_Cancel(self):
        try:
            if self._Tooltip_Timer is not None:
                try:
                    self._Tooltip_Timer.Stop()
                except Exception:
                    pass
            self._Tooltip_Timer = None
            self._Tooltip_Row = None
            self._Tooltip_Column = None
            if self._Tooltip_Window is not None:
                try:
                    self._Tooltip_Window.Destroy()
                except Exception:
                    pass
            self._Tooltip_Window = None
            self._Tooltip_Label = None
            return True
        except Exception:
            return False

    def _Tooltip_Schedule(self, Event, Row, Column):
        try:
            if not bool(self._Tooltip) or self._Widget is None:
                return False
            Text = self._Tooltip_Text(Row, Column)
            if Text == '':
                return False
            Position = self._Widget.ClientToScreen(UI.Point(int(Event.GetX()) + 14, int(Event.GetY()) + 18))
            Delay = max(0, int(float(self._Tooltip_Delay) * 1000))
            self._Tooltip_Row = int(Row)
            self._Tooltip_Column = int(Column)
            self._Tooltip_Timer = UI.CallLater(Delay, self._Tooltip_Show, Text, int(Position.x), int(Position.y), Row, Column)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Tooltip_Schedule -> {E}')
            return False

    def _Tooltip_Show(self, Text, X, Y, Row, Column):
        try:
            if not bool(self._Tooltip) or self._Widget is None:
                return False
            if self._Tooltip_Row != int(Row):
                return False
            if self._Tooltip_Window is not None:
                try:
                    self._Tooltip_Window.Destroy()
                except Exception:
                    pass
            Window = UI.PopupWindow(self._Widget, UI.BORDER_NONE)
            Border_Color = _Color(self._Tooltip_Border_Color, '#374151')
            Background = _Color(self._Tooltip_Background, '#111827')
            Foreground = _Color(self._Tooltip_Foreground, '#ffffff')
            Outer = UI.Panel(Window)
            Outer.SetBackgroundColour(Border_Color)
            Inner = UI.Panel(Outer)
            Inner.SetBackgroundColour(Background)
            Label = UI.StaticText(Inner, label=str(Text))
            Label.SetForegroundColour(Foreground)
            Label.SetBackgroundColour(Background)
            Label.SetFont(_Font(self._Cell_Font_Size, self._Cell_Font_Weight, self._Cell_Font_Family))
            Inner_Sizer = UI.BoxSizer(UI.VERTICAL)
            Inner_Sizer.Add(Label, 0, UI.ALL, 7)
            Inner.SetSizer(Inner_Sizer)
            Outer_Sizer = UI.BoxSizer(UI.VERTICAL)
            Outer_Sizer.Add(Inner, 1, UI.ALL | UI.EXPAND, 1)
            Outer.SetSizer(Outer_Sizer)
            Outer_Sizer.Fit(Outer)
            Size = Outer.GetBestSize()
            Window.SetSize(Size)
            Outer.SetSize(Size)
            Window.Position(UI.Point(int(X), int(Y)), UI.Size(0, 0))
            Window.Show(True)
            self._Tooltip_Window = Window
            self._Tooltip_Label = Label
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Tooltip_Show -> {E}')
            return False

    def _Select_Cell(self, Row, Column, Fire=True, Raw_Event=None):
        try:
            Row = int(Row)
            Column = int(Column)
            if 0 <= Row < len(self._Rows) and 0 <= Column < self._Column_Count():
                self._Selected_Row = Row
                self._Selected_Column = Column
                self._Render()
                if Fire:
                    self._Fire_Select(Raw_Event=Raw_Event)
                return True
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Select_Cell -> {E}')
            return False

    def _Scrollbar_Hit(self, X, Y):
        try:
            Box = self._VScrollbar_Box
            if Box is not None and Box['X'] <= X <= Box['X'] + Box['Width'] and Box['Y'] <= Y <= Box['Y'] + Box['Height']:
                return 'Y'
            Box = self._HScrollbar_Box
            if Box is not None and Box['X'] <= X <= Box['X'] + Box['Width'] and Box['Y'] <= Y <= Box['Y'] + Box['Height']:
                return 'X'
            return None
        except Exception:
            return None

    def _Scrollbar_Drag_Start(self, Axis, X, Y):
        try:
            self._Scrollbar_Drag = Axis
            if Axis == 'Y' and self._VScrollbar_Box is not None:
                Box = self._VScrollbar_Box
                if not Box['Thumb_Y'] <= Y <= Box['Thumb_Y'] + Box['Thumb_Height']:
                    Range = max(1, Box['Height'] - Box['Thumb_Height'])
                    self._Scroll_Y = int(((Y - Box['Y'] - Box['Thumb_Height'] / 2) / Range) * max(1, self._Content_Height - self._Last_Area['Height']))
                    self._Clamp_Scroll(self._Last_Area)
                    self._Render()
                    self._Scrollbar_Drag_Offset = Box['Thumb_Height'] // 2
                else:
                    self._Scrollbar_Drag_Offset = Y - Box['Thumb_Y']
            if Axis == 'X' and self._HScrollbar_Box is not None:
                Box = self._HScrollbar_Box
                if not Box['Thumb_X'] <= X <= Box['Thumb_X'] + Box['Thumb_Width']:
                    Range = max(1, Box['Width'] - Box['Thumb_Width'])
                    self._Scroll_X = int(((X - Box['X'] - Box['Thumb_Width'] / 2) / Range) * max(1, self._Content_Width - self._Last_Area['Width']))
                    self._Clamp_Scroll(self._Last_Area)
                    self._Render()
                    self._Scrollbar_Drag_Offset = Box['Thumb_Width'] // 2
                else:
                    self._Scrollbar_Drag_Offset = X - Box['Thumb_X']
            if self._Widget is not None and not self._Widget.HasCapture():
                self._Widget.CaptureMouse()
            return True
        except Exception:
            return False

    def _Scrollbar_Drag_Motion(self, X, Y):
        try:
            if self._Scrollbar_Drag == 'Y' and self._VScrollbar_Box is not None and self._Last_Area is not None:
                Box = self._VScrollbar_Box
                Range = max(1, Box['Height'] - Box['Thumb_Height'])
                Thumb_Y = max(Box['Y'], min(Box['Y'] + Range, Y - self._Scrollbar_Drag_Offset))
                self._Scroll_Y = int(((Thumb_Y - Box['Y']) / Range) * max(1, self._Content_Height - self._Last_Area['Height']))
                self._Clamp_Scroll(self._Last_Area)
                self._Render()
                return True
            if self._Scrollbar_Drag == 'X' and self._HScrollbar_Box is not None and self._Last_Area is not None:
                Box = self._HScrollbar_Box
                Range = max(1, Box['Width'] - Box['Thumb_Width'])
                Thumb_X = max(Box['X'], min(Box['X'] + Range, X - self._Scrollbar_Drag_Offset))
                self._Scroll_X = int(((Thumb_X - Box['X']) / Range) * max(1, self._Content_Width - self._Last_Area['Width']))
                self._Clamp_Scroll(self._Last_Area)
                self._Render()
                return True
            return False
        except Exception:
            return False

    def _Scrollbar_Drag_End(self):
        try:
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self._Scrollbar_Drag = None
            self._Scrollbar_Drag_Offset = 0
            return True
        except Exception:
            return False

    def _Canvas_Capture_Lost(self, Event=None):
        try:
            self._Scrollbar_Drag = None
            self._Scrollbar_Drag_Offset = 0
            self._Column_Resize_Column = None
            self._Column_Resize_Start_X = 0
            self._Column_Resize_Start_Width = 0
            self._Column_Resize_Active = False
            self._Set_Column_Resize_Cursor(False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Canvas_Capture_Lost -> {E}')
            return False

    def _Row_Drag_Start(self, Row=None, Event=None):
        try:
            if not bool(self._Row_Drag) or Row is None:
                return False
            Row = int(Row)
            if Row < 0 or Row >= len(self._Rows):
                return False
            self._Drag_Row = Row
            self._Drag_Target_Row = Row
            self._Drag_Start_X = int(Event.GetX()) if Event is not None else 0
            self._Drag_Start_Y = int(Event.GetY()) if Event is not None else 0
            self._Drag_Active = False
            return True
        except Exception:
            return False

    def _Row_Drag_Target_From_Event(self, Event):
        try:
            Cell = self._Cell_At(Event.GetX(), Event.GetY())
            if Cell is None:
                return None
            return max(0, min(int(Cell[0]), len(self._Rows) - 1))
        except Exception:
            return None

    def _Row_Drag_Motion(self, Event):
        try:
            if not bool(self._Row_Drag) or self._Drag_Row is None or Event is None or not Event.Dragging():
                return False
            Distance_X = abs(int(Event.GetX()) - int(self._Drag_Start_X))
            Distance_Y = abs(int(Event.GetY()) - int(self._Drag_Start_Y))
            Threshold = max(0, self._Int(self._Row_Drag_Threshold, 4))
            if not self._Drag_Active and max(Distance_X, Distance_Y) < Threshold:
                return False
            Target = self._Row_Drag_Target_From_Event(Event)
            if Target is None:
                return False
            Changed = self._Drag_Target_Row != Target or not self._Drag_Active
            self._Drag_Active = True
            self._Drag_Target_Row = Target
            if Changed:
                self._Tooltip_Cancel()
                self._Render()
            return True
        except Exception:
            return False

    def _Row_Drag_End(self, Event=None):
        try:
            if not bool(self._Row_Drag):
                return False
            From_Row = self._Drag_Row
            To_Row = self._Drag_Target_Row
            Active = bool(self._Drag_Active)
            self._Drag_Row = None
            self._Drag_Target_Row = None
            self._Drag_Active = False
            if Active and From_Row is not None and To_Row is not None and int(From_Row) != int(To_Row):
                return self.Move_Row(From_Row, To_Row, Fire=True, Raw_Event=Event)
            if Active:
                self._Render()
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Row_Drag_End -> {E}')
            return False

    def _Canvas_Button(self, Event):
        try:
            self._Tooltip_Cancel()
            self.Focus()
            Axis = self._Scrollbar_Hit(Event.GetX(), Event.GetY())
            if Axis is not None:
                self._Scrollbar_Drag_Start(Axis, Event.GetX(), Event.GetY())
                return
            Resize_Column = self._Header_Separator_From_Position(Event.GetX(), Event.GetY())
            if Resize_Column is not None:
                self._Column_Resize_Start(Resize_Column, Event)
                return
            Heading = self._Heading_From_Position(Event.GetX(), Event.GetY())
            if Heading is not None:
                self.Deselect()
                self._Fire_Click(None, Heading, 'heading_click', Raw_Event=Event)
                return
            Cell = self._Cell_At(Event.GetX(), Event.GetY())
            if Cell is not None:
                if bool(self._Row_Drag):
                    self._Row_Drag_Start(Cell[0], Event)
                self._Select_Cell(Cell[0], Cell[1], True, Raw_Event=Event)
                self._Fire_Click(Cell[0], Cell[1], 'click', Raw_Event=Event)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Canvas_Button -> {E}')

    def _Canvas_Release(self, Event):
        try:
            if self._Column_Resize_Active:
                # A browser may coalesce the last move before releasing capture.
                # Apply its final position before emitting the resize callback.
                if _Base == 'WB' and Event is not None and Event.GetX() != self._Column_Resize_Last_X:
                    self._Column_Resize_Motion(Event)
                self._Column_Resize_End(Event)
                return
            if self._Scrollbar_Drag is not None:
                self._Scrollbar_Drag_End()
                return
            self._Row_Drag_End(Event)
        except Exception:
            pass

    def _Canvas_Double(self, Event):
        try:
            self._Tooltip_Cancel()
            self.Focus()
            Resize_Column = self._Header_Separator_From_Position(Event.GetX(), Event.GetY())
            if Resize_Column is not None:
                return
            Heading = self._Heading_From_Position(Event.GetX(), Event.GetY())
            if Heading is not None:
                self.Deselect()
                if self._Column_Sort_Enabled():
                    self._Sort_By_Column(Heading, Raw_Event=Event)
                self._Fire_Double_Click(None, Heading, 'heading_double_click', Raw_Event=Event)
                return
            Cell = self._Cell_At(Event.GetX(), Event.GetY())
            if Cell is not None:
                self._Select_Cell(Cell[0], Cell[1], True, Raw_Event=Event)
                self._Fire_Double_Click(Cell[0], Cell[1], 'double_click', Raw_Event=Event)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Canvas_Double -> {E}')

    def _Canvas_Motion(self, Event):
        try:
            if self._Column_Resize_Active:
                self._Column_Resize_Motion(Event)
                return
            if self._Scrollbar_Drag is not None:
                self._Scrollbar_Drag_Motion(Event.GetX(), Event.GetY())
                return
            if self._Row_Drag_Motion(Event):
                return
            Resize_Column = self._Update_Column_Resize_Cursor(Event)
            if Resize_Column is not None:
                if self._Hover_Row is not None:
                    self._Hover_Row = None
                    if self._Hover_Background not in [None, False, '']:
                        self._Render()
                self._Tooltip_Cancel()
                return
            Cell = self._Cell_At(Event.GetX(), Event.GetY())
            Row = Cell[0] if Cell is not None else None
            Column = Cell[1] if Cell is not None else None
            if Row != self._Hover_Row:
                self._Hover_Row = Row
                if self._Hover_Background not in [None, False, '']:
                    self._Render()
            if Cell is None:
                if self._Tooltip_Row is not None or self._Tooltip_Window is not None:
                    self._Tooltip_Cancel()
            elif self._Tooltip_Row != Row:
                self._Tooltip_Cancel()
                self._Tooltip_Schedule(Event, Row, Column)
        except Exception:
            pass

    def _Canvas_Leave(self, Event=None):
        try:
            if self._Scrollbar_Drag is not None:
                return
            if self._Column_Resize_Active:
                return
            self._Set_Column_Resize_Cursor(False)
            self._Tooltip_Cancel()
            if self._Hover_Row is not None:
                self._Hover_Row = None
                if self._Hover_Background not in [None, False, '']:
                    self._Render()
        except Exception:
            pass

    def _Mouse_Wheel(self, Event):
        try:
            if self._Widget is None:
                return
            Delta = _Wheel_Rotation(Event, Horizontal=True)
            if Delta == 0:
                return
            if Event.ControlDown():
                Steps = _Wheel_Amount(self, Event, Key='Font')
                if Steps:
                    self._Font_Zoom(Steps)
                return
            Amount = _Wheel_Amount(self, Event, Scale=max(1, self._Cell_Height_Value()) * 3, Horizontal=True)
            if Amount == 0:
                return
            if Event.ShiftDown() or Event.GetWheelAxis() == UI.MOUSE_WHEEL_HORIZONTAL:
                self._Scroll_X -= Amount
            else:
                self._Scroll_Y -= Amount
            Area = self._Area(self._Widget.GetClientSize())
            self._Clamp_Scroll(Area)
            self._Tooltip_Cancel()
            self._Render()
        except Exception:
            pass

    def _Canvas_Focus_In(self, Event=None):
        self._Focused = True
        try:
            Event.Skip()
        except Exception:
            pass

    def _Canvas_Focus_Out(self, Event=None):
        self._Focused = False
        try:
            Event.Skip()
        except Exception:
            pass

    def _Key(self, Event):
        try:
            Control = bool(Event.ControlDown())
            Key = Event.GetKeyCode()
            if Control and Key in [ord('C'), ord('c')]:
                self.Copy_Selected()
                return
            if Key == UI.WXK_UP:
                self.Select(max(0, int(self._Selected_Row or 0) - 1), self._Selected_Column or 0)
                return
            if Key == UI.WXK_DOWN:
                self.Select(min(len(self._Rows) - 1, int(self._Selected_Row or 0) + 1), self._Selected_Column or 0)
                return
            if Key == UI.WXK_HOME:
                self.Select(0, self._Selected_Column or 0)
                return
            if Key == UI.WXK_END:
                self.Select(max(0, len(self._Rows) - 1), self._Selected_Column or 0)
                return
            Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Key -> {E}')

    def _Selection_Text(self):
        try:
            if self._Selected_Row is None:
                return ''
            Values = []
            for Column in range(self._Column_Count()):
                Values.append(str(self.Get(self._Selected_Row, Column)))
            return '\t'.join(Values)
        except Exception:
            return ''

    def _Write_Clipboard(self, Text):
        try:
            Text = '' if Text is None else str(Text)
            Data = UI.TextDataObject(Text)
            if UI.TheClipboard.Open():
                UI.TheClipboard.SetData(Data)
                UI.TheClipboard.Close()
                self._Clipboard_Text = Text
                return True
            return False
        except Exception:
            return False

    def _Apply_Style(self):
        Base_Widget._Apply_Style(self)
        try:
            self._Render()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def Create(self):
        Base_Widget.Create(self)
        self._Render()
        return self

    def Copy(self):
        try:
            Instance = type(self)(self._Main)
            for Key in self._Config:
                if hasattr(self, '_' + Key):
                    setattr(Instance, '_' + Key, deepcopy(getattr(self, '_' + Key)))
            Instance._Images = dict(self._Images)
            Instance.Import(self.Export())
            Instance.Create()
            return Instance
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Copy -> {E}')

    def Delete(self):
        try:
            self._Tooltip_Cancel()
            Base_Widget.Delete(self)
            self._Canvas = None
            self._Clear_Image_Cache()
            self._Invalidate_Layout()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')
            return False

    def Clear(self):
        try:
            self._Tooltip_Cancel()
            self._Rows = []
            self._Row_Styles = {}
            self._Cell_Styles = {}
            self._Clear_Image_Cache()
            self._Selected_Row = None
            self._Selected_Column = None
            self._Scroll_X = 0
            self._Scroll_Y = 0
            self._Invalidate_Layout()
            self._Render()
            if self._On_Clear:
                _Maybe_Call(self._On_Clear, self._Make_Event(Name='clear'))
            self._Fire_Change(Name='clear')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')
            return False

    def Show(self):
        try:
            Base_Widget.Show(self)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show -> {E}')
            return self

    def Hide(self):
        try:
            self._Tooltip_Cancel()
            Base_Widget.Hide(self)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide -> {E}')
            return self

    def Animate(self, Widget=None, Hide=False, Thread=True):
        return Base_Widget.Animate(self, Widget=Widget, Hide=Hide, Thread=Thread)

    def Animate_Cancel(self):
        return Base_Widget.Animate_Cancel(self)

    def Focus(self):
        try:
            if self._Widget is not None:
                self._Widget.SetFocus()
            self._Focused = True
            return True
        except Exception:
            return False

    def Widget(self):
        return self._Widget

    def Add(self, Cells=None, Style=None, Select=False, **Input):
        try:
            if Cells is None:
                if 'Cells' in Input:
                    Cells = Input.get('Cells')
                elif Input:
                    Cells = {Key: Value for Key, Value in Input.items()}
                else:
                    Cells = []
            Row_Data = {'Cells': deepcopy(Cells)}
            if Style is not None:
                Row_Data['Style'] = deepcopy(Style)
            self._Rows.append(Row_Data)
            Max_Rows = int(self._Number(self._Max_Rows, 0))
            if Max_Rows > 0 and len(self._Rows) > Max_Rows:
                Remove_Count = len(self._Rows) - Max_Rows
                self._Rows = self._Rows[Remove_Count:]
                self._Row_Styles = {Key - Remove_Count: Value for Key, Value in self._Row_Styles.items() if Key >= Remove_Count}
                self._Cell_Styles = {(Row - Remove_Count, Column): Value for (Row, Column), Value in self._Cell_Styles.items() if Row >= Remove_Count}
                if self._Selected_Row is not None:
                    self._Selected_Row = self._Selected_Row - Remove_Count if self._Selected_Row >= Remove_Count else None
            Row = len(self._Rows) - 1
            if Select:
                self._Selected_Row = Row
                self._Selected_Column = 0
            self._Invalidate_Layout()
            self._Render()
            if bool(self._Auto_Scroll):
                self.Scroll_To_End()
            self._Fire_Change(Name='add', Row=Row, Data=Row_Data)
            return Row
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add -> {E}')
            return False

    def Append(self, Cells=None, Style=None, Select=False, **Input):
        return self.Add(Cells=Cells, Style=Style, Select=Select, **Input)

    def Insert(self, Row=0, Cells=None, Style=None):
        try:
            Row = max(0, min(int(Row), len(self._Rows)))
            Row_Data = {'Cells': deepcopy([] if Cells is None else Cells)}
            if Style is not None:
                Row_Data['Style'] = deepcopy(Style)
            self._Rows.insert(Row, Row_Data)
            self._Row_Styles = {Key + 1 if Key >= Row else Key: Value for Key, Value in self._Row_Styles.items()}
            self._Cell_Styles = {(Cell_Row + 1 if Cell_Row >= Row else Cell_Row, Column): Value for (Cell_Row, Column), Value in self._Cell_Styles.items()}
            self._Invalidate_Layout()
            self._Render()
            self._Fire_Change(Name='insert', Row=Row, Data=Row_Data)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Insert -> {E}')
            return False

    def Remove(self, Row=0):
        try:
            Row = int(Row)
            if Row < 0 or Row >= len(self._Rows):
                return False
            Data = self._Rows.pop(Row)
            self._Row_Styles = {Key - 1 if Key > Row else Key: Value for Key, Value in self._Row_Styles.items() if Key != Row}
            self._Cell_Styles = {(Cell_Row - 1 if Cell_Row > Row else Cell_Row, Column): Value for (Cell_Row, Column), Value in self._Cell_Styles.items() if Cell_Row != Row}
            if self._Selected_Row == Row:
                self._Selected_Row = None
                self._Selected_Column = None
            elif self._Selected_Row is not None and self._Selected_Row > Row:
                self._Selected_Row -= 1
            self._Invalidate_Layout()
            self._Render()
            self._Fire_Change(Name='remove', Row=Row, Data=Data)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove -> {E}')
            return False

    def Move_Row(self, From_Row=0, To_Row=0, Fire=True, Raw_Event=None):
        try:
            Count = len(self._Rows)
            From_Row = int(From_Row)
            To_Row = int(To_Row)
            if Count <= 0 or From_Row < 0 or From_Row >= Count:
                return False
            To_Row = max(0, min(To_Row, Count - 1))
            if From_Row == To_Row:
                return False
            Order = list(range(Count))
            Item = Order.pop(From_Row)
            Order.insert(To_Row, Item)
            Map = {Old: New for New, Old in enumerate(Order)}
            self._Rows = [self._Rows[Old] for Old in Order]
            self._Row_Styles = {Map[Key]: Value for Key, Value in self._Row_Styles.items() if Key in Map}
            self._Cell_Styles = {(Map[Row], Column): Value for (Row, Column), Value in self._Cell_Styles.items() if Row in Map}
            if self._Selected_Row is not None and self._Selected_Row in Map:
                self._Selected_Row = Map[self._Selected_Row]
            Data = deepcopy(self._Rows[To_Row])
            self._Invalidate_Layout()
            self._Render()
            if Fire:
                self._Fire_Row_Move(From_Row=From_Row, To_Row=To_Row, Data=Data, Raw_Event=Raw_Event)
                self._Fire_Change(Name='row_move', Row=To_Row, Data=Data, Raw_Event=Raw_Event)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Move_Row -> {E}')
            return False

    def Get(self, Row=0, Column=0):
        try:
            if isinstance(Row, str):
                Text = Row.strip().lower()
                if Text in ['all', 'rows', 'data']:
                    return self.Rows()
                if Text in ['selected', 'selection', 'current']:
                    return self.Selected()
            if Row is None:
                return self.Rows()
            if Column is None:
                Row = int(Row)
                if 0 <= Row < len(self._Rows):
                    return deepcopy(self._Rows[Row])
                return None
            Cell = self._Cell_Data(int(Row), int(Column))
            return Cell.get('Value', Cell.get('Text', ''))
        except Exception:
            return ''

    def Set(self, Value='', Row=0, Column=0):
        try:
            Row = int(Row)
            Column = int(Column)
            if Row < 0 or Row >= len(self._Rows) or Column < 0 or Column >= self._Column_Count():
                return False
            Row_Data = self._Row_Data(Row)
            Cells = Row_Data.get('Cells', [])
            if isinstance(Cells, dict):
                Heading = str(self._Column_Data(Column).get('Heading', Column))
                Cells[Heading] = Value
            else:
                Cells = list(Cells)
                while len(Cells) <= Column:
                    Cells.append('')
                Cells[Column] = Value
                Row_Data['Cells'] = Cells
            self._Rows[Row] = Row_Data
            self._Invalidate_Layout()
            self._Render()
            self._Fire_Change(Name='set', Row=Row, Column=Column, Value=Value)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return False

    def Rows(self, Data=None):
        try:
            if Data is None:
                return deepcopy(self._Rows)
            self._Clear_Image_Cache()
            self._Rows = []
            for Each in Data:
                if isinstance(Each, dict) and 'Cells' in Each:
                    self._Rows.append(deepcopy(Each))
                else:
                    self._Rows.append({'Cells': deepcopy(Each)})
            self._Selected_Row = None
            self._Selected_Column = None
            self._Scroll_X = 0
            self._Scroll_Y = 0
            self._Invalidate_Layout()
            self._Render()
            self._Fire_Change(Name='rows', Data=self._Rows)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Rows -> {E}')
            return self

    def Scroll_Position(self):
        try:
            Area = self._Area_Current()
            if Area is None:
                return {'X':0.0, 'Y':0.0, 'X_Fraction':0.0, 'Y_Fraction':0.0, 'Row':0}
            Row = 0
            Tops = Area.get('Row_Tops', [])
            Heights = Area.get('Row_Heights', [])
            for Index in range(len(self._Rows)):
                Top = Tops[Index] if Index < len(Tops) else Index * self._Cell_Height_Value()
                Height = Heights[Index] if Index < len(Heights) else self._Cell_Height_Value()
                if Top <= self._Scroll_Y < Top + Height:
                    Row = Index
                    break
            return {'X':float(self._Scroll_X), 'Y':float(self._Scroll_Y), 'Width':Area['Content_Width'], 'Height':Area['Content_Height'], 'X_Fraction':float(self._Scroll_X / max(1, Area['Content_Width'])), 'Y_Fraction':float(self._Scroll_Y / max(1, Area['Content_Height'])), 'Row':Row}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Scroll_Position -> {E}')
            return {'X':0.0, 'Y':0.0, 'X_Fraction':0.0, 'Y_Fraction':0.0, 'Row':0}

    def Restore_Scroll(self, Position=None, Delta_Rows=0):
        try:
            if not isinstance(Position, dict):
                return False
            self._Scroll_X = int(float(Position.get('X', 0.0) or 0.0))
            self._Scroll_Y = int(float(Position.get('Y', 0.0) or 0.0) + float(Delta_Rows or 0) * float(self._Cell_Height_Value()))
            Area = self._Area_Current()
            self._Clamp_Scroll(Area)
            self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Restore_Scroll -> {E}')
            return False

    def Selected(self):
        try:
            if self._Selected_Row is None:
                return None
            return {'Row': self._Selected_Row, 'Column': self._Selected_Column, 'Value': self.Get(self._Selected_Row, self._Selected_Column), 'Data': deepcopy(self._Rows[self._Selected_Row])}
        except Exception:
            return None

    def Select(self, Row=0, Column=0):
        try:
            Result = self._Select_Cell(Row, Column, True)
            if Result:
                self.Scroll_To_Row(Row)
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Select -> {E}')
            return False

    def Deselect(self):
        try:
            self._Selected_Row = None
            self._Selected_Column = None
            self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Deselect -> {E}')
            return False

    def Set_Heading(self, Value='', Column=0):
        try:
            Column = int(Column)
            Columns = list(self._Columns) if isinstance(self._Columns, (list, tuple)) else [{} for Each in range(self._Column_Count())]
            while len(Columns) <= Column:
                Columns.append({})
            if isinstance(Columns[Column], dict):
                Columns[Column]['Heading'] = Value
            else:
                Columns[Column] = {'Heading': Value}
            self._Columns = Columns
            self._Invalidate_Layout()
            self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Heading -> {E}')
            return False

    def Get_Heading(self, Column=0):
        try:
            return self._Column_Data(int(Column)).get('Heading', '')
        except Exception:
            return ''

    def Config_Column(self, Column=0, Heading=None, Width=None, Background=None, Foreground=None, Font_Size=None, Font_Weight=None, Font_Family=None, Align=None, Cell_Align=None, Heading_Align=None):
        try:
            Column = int(Column)
            Columns = list(self._Columns) if isinstance(self._Columns, (list, tuple)) else [{} for Each in range(self._Column_Count())]
            while len(Columns) <= Column:
                Columns.append({})
            Info = dict(Columns[Column]) if isinstance(Columns[Column], dict) else {'Heading': Columns[Column]}
            if Heading is not None:
                Info['Heading'] = Heading
            if Width is not None:
                Info['Width'] = Width
            if Background is not None:
                Info['Background'] = Background
            if Foreground is not None:
                Info['Foreground'] = Foreground
            if Font_Size is not None:
                Info['Font_Size'] = Font_Size
            if Font_Weight is not None:
                Info['Font_Weight'] = Font_Weight
            if Font_Family is not None:
                Info['Font_Family'] = Font_Family
            if Align is not None:
                Info['Align'] = Align
            if Cell_Align is not None:
                Info['Cell_Align'] = Cell_Align
            if Heading_Align is not None:
                Info['Heading_Align'] = Heading_Align
            Columns[Column] = Info
            self._Columns = Columns
            self._Invalidate_Layout()
            self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Column -> {E}')
            return False

    def Config_Row(self, Row=0, Background=None, Foreground=None, Font_Size=None, Font_Weight=None, Font_Family=None, Align=None):
        try:
            Row = int(Row)
            if Row < 0 or Row >= len(self._Rows):
                return False
            Style = dict(self._Row_Styles.get(Row, {}))
            if Background is not None:
                Style['Background'] = Background
            if Foreground is not None:
                Style['Foreground'] = Foreground
            if Font_Size is not None:
                Style['Font_Size'] = Font_Size
            if Font_Weight is not None:
                Style['Font_Weight'] = Font_Weight
            if Font_Family is not None:
                Style['Font_Family'] = Font_Family
            if Align is not None:
                Style['Align'] = Align
            self._Row_Styles[Row] = Style
            self._Invalidate_Layout()
            self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Row -> {E}')
            return False

    def Add_Image(self, Name, Source, Color=None):
        try:
            Name = str(Name)
            self._Images[Name] = {'Source': Source, 'Color': Color}
            self._Clear_Image_Cache()
            self._Render()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Image -> {E}')
            return self

    def Remove_Image(self, Name):
        try:
            Name = str(Name)
            if Name in self._Images:
                del self._Images[Name]
            self._Clear_Image_Cache()
            self._Render()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove_Image -> {E}')
            return self

    def Clear_Images(self):
        try:
            self._Images = {}
            self._Clear_Image_Cache()
            self._Render()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear_Images -> {E}')
            return self

    def Images(self):
        try:
            return list(self._Images.keys())
        except Exception:
            return []

    def Config_Cell(self, Row=0, Column=0, Background=None, Foreground=None, Font_Size=None, Font_Weight=None, Font_Family=None, Align=None, Image=None, Path=None):
        try:
            Row = int(Row)
            Column = int(Column)
            if Row < 0 or Row >= len(self._Rows) or Column < 0 or Column >= self._Column_Count():
                return False
            Style = dict(self._Cell_Styles.get((Row, Column), {}))
            if Background is not None:
                Style['Background'] = Background
            if Foreground is not None:
                Style['Foreground'] = Foreground
            if Font_Size is not None:
                Style['Font_Size'] = Font_Size
            if Font_Weight is not None:
                Style['Font_Weight'] = Font_Weight
            if Font_Family is not None:
                Style['Font_Family'] = Font_Family
            if Align is not None:
                Style['Align'] = Align
            self._Cell_Styles[(Row, Column)] = Style
            if Image is not None or Path is not None:
                Cell = self._Cell_Data(Row, Column)
                if Image is not None:
                    Cell['Image'] = Image
                if Path is not None:
                    Cell['Path'] = Path
                self.Set(Cell, Row, Column)
            else:
                self._Invalidate_Layout()
                self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Cell -> {E}')
            return False

    def Copy_Selected(self):
        try:
            Text = self._Selection_Text()
            self._Write_Clipboard(Text)
            return Text
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Copy_Selected -> {E}')
            return ''

    def Scroll_To_Row(self, Row=0):
        try:
            if self._Widget is None:
                return False
            Row = max(0, min(int(Row), max(0, len(self._Rows) - 1)))
            Area = self._Area_Current()
            if Area is None:
                return False
            Tops = Area.get('Row_Tops', [])
            Heights = Area.get('Row_Heights', [])
            Top = Tops[Row] if Row < len(Tops) else Row * self._Cell_Height_Value()
            Height = Heights[Row] if Row < len(Heights) else self._Cell_Height_Value()
            Bottom = Top + Height
            View_Height = max(1, Area['Height'] - Area.get('Heading_Height', self._Heading_Height_Value()))
            if Top < self._Scroll_Y:
                self._Scroll_Y = Top
            elif Bottom > self._Scroll_Y + View_Height:
                self._Scroll_Y = Bottom - View_Height
            self._Clamp_Scroll(Area)
            self._Render()
            return True
        except Exception:
            return False

    def Scroll_To_End(self):
        try:
            if self._Widget is None:
                return False
            Area = self._Area_Current()
            if Area is None:
                return False
            self._Scroll_Y = max(0, int(Area['Content_Height']) - int(Area['Height']))
            self._Clamp_Scroll(Area)
            self._Render()
            return True
        except Exception:
            return False

    def Jump(self, Value='Bottom'):
        try:
            if self._Widget is None:
                return False
            Text = str(Value).strip().lower()
            if Text in ['top', 'start', 'first', 'up']:
                self._Scroll_Y = 0
                self._Render()
                return True
            if Text in ['bottom', 'end', 'last', 'down']:
                return self.Scroll_To_End()
            return self.Scroll_To_Row(int(Value))
        except Exception:
            return False

    def Export(self):
        try:
            return {'Type': self._Type, 'Version': 1, 'Columns': deepcopy(self._Columns), 'Rows': deepcopy(self._Rows), 'Row_Styles': deepcopy(self._Row_Styles), 'Cell_Styles': {f'{Key[0]},{Key[1]}': deepcopy(Value) for Key, Value in self._Cell_Styles.items()}, 'Heading_Styles': deepcopy(self._Heading_Styles)}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export -> {E}')
            return {}

    def Import(self, Data):
        try:
            if not isinstance(Data, dict):
                return False
            if 'Columns' in Data:
                self._Columns = deepcopy(Data.get('Columns', self._Columns))
            self._Rows = deepcopy(Data.get('Rows', []))
            self._Row_Styles = deepcopy(Data.get('Row_Styles', {}))
            self._Heading_Styles = deepcopy(Data.get('Heading_Styles', {}))
            self._Cell_Styles = {}
            for Key, Value in Data.get('Cell_Styles', {}).items():
                Parts = str(Key).split(',')
                if len(Parts) >= 2:
                    self._Cell_Styles[(int(float(Parts[0])), int(float(Parts[1])))] = deepcopy(Value)
            self._Invalidate_Layout()
            self._Render()
            self._Fire_Change(Name='import', Data=Data)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Import -> {E}')
            return False

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if 'On_Select' in Input:
                self._On_Select = Input['On_Select']
                del Input['On_Select']
            if 'On_Click' in Input:
                self._On_Click = Input['On_Click']
                del Input['On_Click']
            if 'On_Double_Click' in Input:
                self._On_Double_Click = Input['On_Double_Click']
                del Input['On_Double_Click']
            if 'On_Double' in Input:
                self._On_Double_Click = Input['On_Double']
                del Input['On_Double']
            if 'On_Dbl_Click' in Input:
                self._On_Double_Click = Input['On_Dbl_Click']
                del Input['On_Dbl_Click']
            if 'On_Change' in Input:
                self._On_Change = Input['On_Change']
                del Input['On_Change']
            if 'On_Clear' in Input:
                self._On_Clear = Input['On_Clear']
                del Input['On_Clear']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            if 'On_Row_Move' in Input:
                self._On_Row_Move = Input['On_Row_Move']
                del Input['On_Row_Move']
            if 'On_Row_Drop' in Input:
                self._On_Row_Move = Input['On_Row_Drop']
                del Input['On_Row_Drop']
            if 'On_Row_Reorder' in Input:
                self._On_Row_Move = Input['On_Row_Reorder']
                del Input['On_Row_Reorder']
            self._Bind_Input.update(Input)
            if self._Widget is not None and len(Input) > 0:
                from .X_Custom import Event_Bind
                Event_Bind(self._Widget, **Input)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')

    def Config_Get(self, *Input):
        try:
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
            Run = False
            Name_Changed = False
            Image_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    Value = Input[Each]
                    if Each == 'Font_Size':
                        self._Cell_Font_Size = Value
                        self._Heading_Font_Size = Value
                    if Each == 'Font_Weight':
                        self._Cell_Font_Weight = Value
                        self._Heading_Font_Weight = Value
                    if Each == 'Font_Family':
                        self._Cell_Font_Family = Value
                        self._Heading_Font_Family = Value
                    if str(Value).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Value = False
                        else:
                            Value = '#000000'
                    if Each in ['Image_Width', 'Image_Height', 'Image_Aspect_Ratio']:
                        Image_Changed = True
                    setattr(self, '_' + Each, Value)
                    Run = True
            if 'Tooltip' in Input and not bool(self._Tooltip) and hasattr(self, '_Tooltip_Timer'):
                self._Tooltip_Cancel()
            if Image_Changed:
                if hasattr(self, '_Image_Cache'):
                    self._Image_Cache = {}
                if hasattr(self, '_Bitmap_Cache'):
                    self._Bitmap_Cache = {}
            if Name_Changed:
                self._Sync_Name()
            if Run:
                self._Invalidate_Layout()
            if self._Initialized and Run:
                self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')

    def Pack(self, **Input):
        return Base_Widget.Pack(self, **Input)
