from copy import deepcopy
from types import SimpleNamespace
import base64
import io
import json
import math
import os
import time
import urllib.parse
from .X_Platform import Toolkit as UI
from .X_Tooltip import _Tooltip_Default, _Tooltip_Widget
from .X_Base import Base_Widget, Draw_Panel, _Color, _Color_Text, _Font, _Wheel_Amount, _Wheel_Rotation
try:
    from PIL import Image as PIL_Image
    PIL_Image.MAX_IMAGE_PIXELS = None
except Exception:
    PIL_Image = None

class Tree(_Tooltip_Widget, Base_Widget):

    _Config_Default = {
        **_Tooltip_Default,
        'Node_Tooltip': False,
        'Name': False,
        'Auto_Dark': False,
        'Background': '#ffffff',
        'Light_Background': False,
        'Dark_Background': False,
        'Foreground': '#000000',
        'Light_Foreground': False,
        'Dark_Foreground': False,
        'Border_Color': '#000000',
        'Light_Border_Color': False,
        'Dark_Border_Color': False,
        'Border_Size': 1,
        'Border_Radius': 8,
        'Resize': True,
        'Popup': False,
        'Display': True,
        'Left': None,
        'Top': None,
        'Right': None,
        'Bottom': None,
        'Width': '100%',
        'Height': 260,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Font_Size': 13,
        'Font_Scale': 1.0,
        'Font_Weight': 'normal',
        'Font_Family': 'Helvetica',
        'Scrollbar_Size': 10,
        'Scrollbar_Active': True,
        'Scrollbar_Color': '#7c8da3',
        'Scrollbar_Hover_Color': '#9fb1c4',
        'Scrollbar_Track_Color': False,
        'Background_Selected': '#d0e4f5',
        'Foreground_Selected': '#000000',
        'Hover_Background': '#eef4fb',
        'Light_Hover_Background': False,
        'Dark_Hover_Background': False,
        'Hover_Foreground': False,
        'Light_Hover_Foreground': False,
        'Dark_Hover_Foreground': False,
        'Hover_Border_Color': False,
        'Light_Hover_Border_Color': False,
        'Dark_Hover_Border_Color': False,
        'Padding': 6,
        'Row_Padding': 0,
        'Row_Gap': 0,
        'Row_Background_Mode': 'All',
        'Row_Padding_X': 8,
        'Icon_Gap': 6,
        'Icon_Placeholder': True,
        'Text_Wrap': True,
        'Text_Wrap_Width': 0,
        'Text_Wrap_Max_Lines': 3,
        'Canvas_Tree': True,
        'Arrow_Width': 20,
        'Arrow_Gap': 6,
        'Arrow_Size': 10,
        'Arrow_Placeholder': True,
        'Text_Line_Gap': 0,
        'Margin': 0,
        'Mode': 'Flow',
        'Classes': '',
        'Style': '',
        'Z_Index': None,
        'Dense': True,
        'Multi_Select': False,
        'Editable': True,
        'Tick_Strategy': 'strict',
        'Default_Expand': False,
        'Indent': 18,
        'Image_Size': 18,
        'Icon_Size': 18,
        'Shadow_X': 0,
        'Shadow_Y': 0,
        'Shadow_Blur': 0,
        'Shadow_Spread': 0,
        'Shadow_Color': '#000000',
        'History_Limit': 100,
    }

    def __init__(self, Main, *Args, **Kwargs):
        self._Tree = None
        self._Y_Scroll = None
        self._X_Scroll = None
        self._Nodes = {}
        self._Root = []
        self._Tags = {}
        self._Focused = None
        self._Selected = []
        self._Expanded = set()
        self._Default_Expand_Done = False
        self._Next_ID = 1
        self._Undo_Stack = []
        self._Redo_Stack = []
        self._History_Block = False
        self._Image_Cache = {}
        self._Image_Refs = {}
        self._Canvas_Row_Map = {}
        self._Hover_ID = None
        self._Scroll_X = 0
        self._Scroll_Y = 0
        self._Content_Width = 1
        self._Content_Height = 1
        self._Layout_Cache = None
        self._Layout_Cache_Key = None
        self._Layout_Revision = 0
        self._Scroll_Drag = None
        self._Render_Block = False
        self._On_Select = False
        self._On_Item_Click = False
        self._On_Item_Double_Click = False
        self._On_Item_Right_Click = False
        self._On_Item_Press = False
        self._On_Expand = False
        self._On_Collapse = False
        self._On_Undo = False
        self._On_Redo = False
        self._On_Import = False
        self._On_Export = False
        super().__init__(Main, *Args, **Kwargs)
        if 'Default' not in self._Tags:
            self.Tag('Default', Foreground=self._Foreground, Background=False)

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        self._Tree = Widget
        try:
            Widget.SetCanFocus(True)
        except Exception:
            pass
        try:
            Widget.SetWindowStyleFlag(Widget.GetWindowStyleFlag() | UI.WANTS_CHARS)
        except Exception:
            pass
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Handle_Item_Press)
        Widget.Bind(UI.EVT_LEFT_UP, self._Handle_Item_Click)
        Widget.Bind(UI.EVT_LEFT_DCLICK, self._Handle_Item_Double_Click)
        Widget.Bind(UI.EVT_RIGHT_DOWN, self._Handle_Item_Right_Click)
        Widget.Bind(UI.EVT_MOTION, self._Handle_Motion)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self._Handle_Leave)
        Widget.Bind(UI.EVT_MOUSEWHEEL, self._Mouse_Wheel_Tree)
        Widget.Bind(UI.EVT_KEY_DOWN, self._Handle_Key)
        Widget.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Handle_Capture_Lost)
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

    def _Get_Selected_Background(self):
        return self._Color(getattr(self, '_Background_Selected', '#d0e4f5'), '#d0e4f5')

    def _Get_Selected_Foreground(self):
        return self._Color(getattr(self, '_Foreground_Selected', '#000000'), '#000000')

    def _Get_Hover_Background(self):
        return self._Color(getattr(self, '_Hover_Background', False), self._Get_Background())

    def _Get_Hover_Foreground(self):
        return self._Color(getattr(self, '_Hover_Foreground', False), self._Get_Foreground())

    def _Scaled_Font_Size_Value(self, Value):
        try:
            Size = self._GUI.Font_Size_Value(Value)
            Scale = float(getattr(self, '_Font_Scale', 1.0) or 1.0)
            return max(1, int(round(float(Size) * Scale)))
        except Exception:
            return max(1, self._Int(Value, 13))

    def _Font_Zoom_Size(self, Value, Default=13):
        try:
            Size = max(6.0, min(48.0, float(Value if Value not in [None, False, ''] else Default)))
            return int(Size) if float(Size).is_integer() else round(Size, 2)
        except Exception:
            return int(Default)

    def _Font_Zoom(self, Steps=1):
        try:
            Steps = int(Steps)
            if Steps == 0:
                return False
            Size = self._Font_Zoom_Size(self._GUI.Font_Size_Value(getattr(self, '_Font_Size', 13)), 13)
            New_Size = self._Font_Zoom_Size(float(Size) + Steps, Size)
            if New_Size == Size:
                return False
            self._Font_Size = New_Size
            self._Invalidate_Layout()
            self._Render()
            return True
        except Exception:
            return False

    def _Font_Weight_Value(self):
        try:
            return self._GUI.Font_Weight_Value(getattr(self, '_Font_Weight', 'normal'))
        except Exception:
            return 'normal'

    def _Text_Font_Object(self):
        try:
            Key = (self._Scaled_Font_Size_Value(getattr(self, '_Font_Size', 13)), self._Font_Weight_Value(), self._GUI.Font_Family_Value(getattr(self, '_Font_Family', 'Helvetica')))
            if Key != getattr(self, '_Text_Font_Key', None):
                self._Text_Font_Cache = _Font(*Key)
                self._Text_Font_Key = Key
            return self._Text_Font_Cache
        except Exception:
            return _Font(13, 'normal', 'Helvetica')

    def _Arrow_Font_Object(self):
        try:
            return _Font(self._Arrow_Size_Value(), 'bold', self._GUI.Font_Family_Value(getattr(self, '_Font_Family', 'Helvetica')))
        except Exception:
            return _Font(10, 'bold', 'Helvetica')

    def _Text_Measure(self, Text, Font=None):
        try:
            # Reuse text extents across filtered layouts; font/DPI changes invalidate the cache.
            Font = Font or self._Text_Font_Object()
            Scale = self._Widget.GetDPIScaleFactor() if self._Widget is not None else 1.0
            Font_Key = (self._Text_Font_Key, Scale) if Font is getattr(self, '_Text_Font_Cache', None) else (Font.GetNativeFontInfoDesc(), Scale)
            if Font_Key != getattr(self, '_Text_Measure_Font_Key', None):
                self._Text_Measure_Font_Key = Font_Key
                self._Text_Measure_Cache = {}
            Text = str(Text)
            Cache = self._Text_Measure_Cache
            if Text in Cache:
                return Cache[Text]
            Bitmap = UI.Bitmap(1, 1)
            DC = UI.MemoryDC(Bitmap)
            try:
                DC.SetFont(Font)
                Size = tuple(DC.GetTextExtent(Text))
            finally:
                DC.SelectObject(UI.NullBitmap)
            if len(Cache) >= 4096:
                Cache.clear()
            Cache[Text] = Size
            return Size
        except Exception:
            return (len(str(Text)) * self._Scaled_Font_Size_Value(self._Font_Size), self._Scaled_Font_Size_Value(self._Font_Size) + 4)

    def _Font_Line_Height(self):
        try:
            return max(1, int(self._Text_Measure('Hg', self._Text_Font_Object())[1]))
        except Exception:
            return 18

    def _Padding_Value(self):
        try:
            Value = getattr(self, '_Padding', 0)
            if isinstance(Value, str):
                Text = Value.strip()
                if ' ' in Text:
                    Text = Text.split()[0]
                if Text.endswith('px'):
                    Text = Text[:-2]
                return int(round(float(Text)))
            return int(round(float(Value)))
        except Exception:
            return 0

    def _Inner_Inset(self):
        try:
            Radius = max(0, self._Int(getattr(self, '_Border_Radius', 0)))
            Border = max(0, self._Int(getattr(self, '_Border_Size', 0)))
            Padding = max(0, self._Padding_Value())
            Corner = int(math.ceil(Radius * (1 - math.sqrt(0.5)))) if Radius > 0 else 0
            return max(Border + Padding, Border + Corner)
        except Exception:
            return 0

    def _Icon_Size_Value(self):
        try:
            return max(8, int(self._Number(self._Image_Size or self._Icon_Size or 18)))
        except Exception:
            return 18

    def _Icon_Gap_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Icon_Gap', 6))))
        except Exception:
            return 6

    def _Row_Padding_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Row_Padding', 0))))
        except Exception:
            return 0

    def _Row_Gap_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Row_Gap', 0))))
        except Exception:
            return 0

    def _Row_Padding_X_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Row_Padding_X', 8))))
        except Exception:
            return 8

    def _Indent_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Indent', 18))))
        except Exception:
            return 18

    def _Arrow_Width_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Arrow_Width', 20))))
        except Exception:
            return 20

    def _Arrow_Gap_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Arrow_Gap', 6))))
        except Exception:
            return 6

    def _Arrow_Size_Value(self):
        try:
            return max(1, int(round(float(self._Number(getattr(self, '_Arrow_Size', 10))) * float(getattr(self, '_Font_Scale', 1.0) or 1.0))))
        except Exception:
            return 10

    def _Text_Line_Gap_Value(self):
        try:
            return max(0, int(self._Number(getattr(self, '_Text_Line_Gap', 0))))
        except Exception:
            return 0

    def _Row_Background_Mode_Value(self):
        try:
            Mode = str(getattr(self, '_Row_Background_Mode', 'All') or 'All').strip().lower()
            if Mode in ['alternate', 'alternating', 'zebra']:
                return 'Alternate'
            if Mode in ['none', 'off', 'false', 'transparent']:
                return 'None'
            return 'All'
        except Exception:
            return 'All'

    def _Row_Background_Visible(self, Row_Index):
        try:
            Mode = self._Row_Background_Mode_Value()
            if Mode == 'None':
                return False
            if Mode == 'Alternate':
                return int(Row_Index) % 2 == 0
            return True
        except Exception:
            return True

    def _Text_Wrap_Enabled(self):
        try:
            return bool(getattr(self, '_Text_Wrap', False))
        except Exception:
            return False

    def _Text_Wrap_Max_Lines_Value(self):
        try:
            Value = int(self._Number(getattr(self, '_Text_Wrap_Max_Lines', 3)))
            if Value <= 0:
                return 1000
            return max(1, Value)
        except Exception:
            return 3

    def _Minimum_Text_Wrap_Width(self):
        try:
            return max(90, int(self._Text_Measure('W', self._Text_Font_Object())[0] * 10))
        except Exception:
            return 90

    def _Text_Wrap_Width_Value(self, ID=None, Area_Width=0):
        try:
            Config_Width = int(self._Number(getattr(self, '_Text_Wrap_Width', 0)))
            if Config_Width > 0:
                return Config_Width
            Width = int(Area_Width)
            if Width <= 1 and self._Widget is not None:
                Width = int(self._Widget.GetClientSize().width)
            if Width < self._Minimum_Text_Wrap_Width():
                return 0
            Depth = self._Node_Depth(ID) if ID not in [None, False, ''] else 0
            Node = self._Nodes.get(ID, {})
            Icon_Present = self._Node_Image_Value(Node) not in [False, None, ''] or bool(getattr(self, '_Icon_Placeholder', True))
            Arrow_Present = bool(Node.get('children', [])) or bool(getattr(self, '_Arrow_Placeholder', True))
            Arrow_Space = self._Arrow_Width_Value() + self._Arrow_Gap_Value()
            Icon_Space = self._Icon_Size_Value() + self._Icon_Gap_Value()
            # Preserve the wrapping margin while reclaiming omitted row columns.
            Extra = max(0, 42 - Arrow_Space) + self._Indent_Value() * Depth + (Arrow_Space if Arrow_Present else 0) + (Icon_Space if Icon_Present else 0) + self._Row_Padding_X_Value() * 2
            Width = Width - Extra
            if Width < self._Minimum_Text_Wrap_Width():
                return 0
            return int(Width)
        except Exception:
            return 120

    def _Wrap_Line_Text(self, Text, Width, Font):
        try:
            Words = str(Text).split(' ')
            Lines = []
            Current = ''
            for Word in Words:
                Candidate = Word if Current == '' else Current + ' ' + Word
                if self._Text_Measure(Candidate, Font)[0] <= Width or Current == '':
                    Current = Candidate
                else:
                    Lines.append(Current)
                    Current = Word
            if Current != '':
                Lines.append(Current)
            Return = []
            for Line in Lines:
                if self._Text_Measure(Line, Font)[0] <= Width:
                    Return.append(Line)
                else:
                    Current = ''
                    for Character in Line:
                        Candidate = Current + Character
                        if self._Text_Measure(Candidate, Font)[0] <= Width or Current == '':
                            Current = Candidate
                        else:
                            Return.append(Current)
                            Current = Character
                    if Current != '':
                        Return.append(Current)
            return Return if len(Return) > 0 else ['']
        except Exception:
            return [str(Text)]

    def _Wrap_Text_Value(self, Text, ID=None, Area_Width=0):
        try:
            Text = str(Text)
            if not self._Text_Wrap_Enabled():
                return Text, max(1, len(Text.split('\n')))
            Width = self._Text_Wrap_Width_Value(ID, Area_Width)
            if Width < self._Minimum_Text_Wrap_Width():
                return Text, max(1, len(Text.split('\n')))
            Font = self._Text_Font_Object()
            Lines = []
            for Part in Text.replace('\r', '').split('\n'):
                Lines.extend(self._Wrap_Line_Text(Part, Width, Font))
            Max_Lines = self._Text_Wrap_Max_Lines_Value()
            if len(Lines) > Max_Lines:
                Lines = Lines[:Max_Lines]
                Last = Lines[-1]
                while self._Text_Measure(Last + '...', Font)[0] > Width and len(Last) > 0:
                    Last = Last[:-1]
                Lines[-1] = Last + '...'
            return '\n'.join(Lines), max(1, len(Lines))
        except Exception:
            return str(Text), 1

    def _Display_Text_Value(self, Text, ID=None, Area_Width=0):
        try:
            return self._Wrap_Text_Value(Text, ID, Area_Width)
        except Exception:
            return str(Text), 1

    def _Image_Key(self, Value):
        try:
            if isinstance(Value, str):
                return Value
            return str(id(Value))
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

    def _Open_Image_Copy(self, Value):
        try:
            if PIL_Image is None:
                return None
            if Value in [False, None, '']:
                return None
            if isinstance(Value, os.PathLike):
                Value = os.fspath(Value)
            if isinstance(Value, PIL_Image.Image):
                return Value.copy()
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
                        if self._Is_SVG_Value(Local_Path):
                            Image = self._SVG_To_Image_Copy(Local_Path)
                            if Image is not None:
                                return Image
                        with PIL_Image.open(Local_Path) as Image_Value:
                            return Image_Value.copy()
                Value = self._GUI._Asset_Path(Value)
                if os.path.exists(Value):
                    if self._Is_SVG_Value(Value):
                        Image = self._SVG_To_Image_Copy(Value)
                        if Image is not None:
                            return Image
                    with PIL_Image.open(Value) as Image_Value:
                        return Image_Value.copy()
            Module_Name = getattr(type(Value), '__module__', '')
            if Module_Name.startswith('numpy'):
                Array = Value
                if getattr(Array, 'ndim', 0) in [2, 3]:
                    return PIL_Image.fromarray(Array).copy()
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Open_Image_Copy -> {E}')
            return None

    def _Tint_Image(self, Image, Color):
        try:
            if Color in [False, None, '']:
                return Image.convert('RGBA')
            Color_Value = self._Color(Color, self._Get_Foreground())
            Text = str(Color_Value).strip().lstrip('#')
            if len(Text) == 3:
                Text = ''.join(Each * 2 for Each in Text)
            if len(Text) < 6:
                return Image.convert('RGBA')
            R = int(Text[0:2], 16)
            G = int(Text[2:4], 16)
            B = int(Text[4:6], 16)
            Source = Image.convert('RGBA')
            Alpha = Source.getchannel('A')
            Return = PIL_Image.new('RGBA', Source.size, (R, G, B, 0))
            Return.putalpha(Alpha)
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Tint_Image -> {E}')
            return Image.convert('RGBA')

    def _PIL_To_Bitmap(self, Image):
        try:
            Source = Image.convert('RGBA')
            Width, Height = Source.size
            return UI.Bitmap.FromBufferRGBA(Width, Height, Source.tobytes())
        except Exception:
            return None

    def _Load_Tree_Bitmap(self, Value, Color=False):
        try:
            if Value in [False, None, '']:
                return None
            Size = self._Icon_Size_Value()
            Gap = self._Icon_Gap_Value()
            Key = self._Image_Key(Value) + '_' + str(Color) + '_' + str(Size) + '_' + str(Gap)
            if Key in self._Image_Refs:
                return self._Image_Refs[Key]
            Image = self._Open_Image_Copy(Value)
            if Image is None:
                return None
            Image = self._Tint_Image(Image, Color)
            Image.thumbnail((Size, Size), PIL_Image.LANCZOS)
            Canvas = PIL_Image.new('RGBA', (Size, Size), (0, 0, 0, 0))
            X = int((Size - Image.width) / 2)
            Y = int((Size - Image.height) / 2)
            Canvas.paste(Image.convert('RGBA'), (X, Y), Image.convert('RGBA'))
            Bitmap = self._PIL_To_Bitmap(Canvas)
            self._Image_Refs[Key] = Bitmap
            return Bitmap
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Load_Tree_Bitmap -> {E}')
            return None

    def _Node_Image_Value(self, Node):
        try:
            Path = Node.get('image', None)
            Icon = Node.get('icon', None)
            if Path not in [False, None, '']:
                return Path
            if Icon in [False, None, '']:
                return None
            if isinstance(Icon, (bytes, os.PathLike)):
                return Icon
            if isinstance(Icon, str):
                Text = Icon.strip().lower().split('?')[0]
                if Icon.startswith('data:') or Icon.startswith('file:'):
                    return Icon
                if os.path.exists(Icon):
                    return Icon
                if Text.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.bmp', '.ico')):
                    return Icon
            return None
        except Exception:
            return None

    def _Node_Text_Value(self, Node):
        try:
            Text = str(Node.get('text', ''))
            Description = Node.get('description', '')
            if Description not in [False, None, '']:
                Text = f'{Text}    {Description}'
            return Text
        except Exception:
            return ''

    def _Get_Tag_Style(self, Tag):
        try:
            if Tag in self._Tags:
                return self._Tags[Tag]
            return self._Tags.get('Default', {'Foreground': self._Foreground, 'Background': False})
        except Exception:
            return {'Foreground': self._Foreground, 'Background': False}

    def _Node_Color(self, ID):
        try:
            Node = self._Nodes.get(ID, {})
            Text_Color = Node.get('text_color', None)
            if Text_Color not in [False, None, '']:
                return self._Color(Text_Color, self._Get_Foreground())
            Color = Node.get('color', None)
            if Color not in [False, None, '']:
                return self._Color(Color, self._Get_Foreground())
            Tag = self._Get_Tag_Style(Node.get('tag', 'Default'))
            Text_Color = Tag.get('Text_Foreground', None)
            if Text_Color not in [False, None, '']:
                return self._Color(Text_Color, self._Get_Foreground())
            return self._Color(Tag.get('Foreground', self._Foreground), self._Get_Foreground())
        except Exception:
            return self._Get_Foreground()

    def _Node_Icon_Color(self, ID):
        try:
            Node = self._Nodes.get(ID, {})
            Icon_Color = Node.get('icon_color', None)
            if Icon_Color not in [False, None, '']:
                return self._Color(Icon_Color, self._Get_Foreground())
            Color = Node.get('color', None)
            if Color not in [False, None, '']:
                return self._Color(Color, self._Get_Foreground())
            Tag = self._Get_Tag_Style(Node.get('tag', 'Default'))
            Icon_Color = Tag.get('Icon_Foreground', None)
            if Icon_Color not in [False, None, '']:
                return self._Color(Icon_Color, self._Get_Foreground())
            Text_Color = Tag.get('Text_Foreground', None)
            if Text_Color not in [False, None, '']:
                return self._Color(Text_Color, self._Get_Foreground())
            return self._Color(Tag.get('Foreground', self._Foreground), self._Get_Foreground())
        except Exception:
            return self._Get_Foreground()

    def _Selected_Foreground(self):
        try:
            # Selected rows use their configured contrast color without changing saved row colors.
            if getattr(self, '_Foreground_Selected', None) not in [None, False, '']:
                return self._Get_Selected_Foreground()
            ID = self._Focused
            if ID not in self._Nodes and len(self._Selected) > 0:
                ID = self._Selected[-1]
            if ID in self._Nodes:
                return self._Node_Color(ID)
            return self._Get_Selected_Foreground()
        except Exception:
            return self._Get_Selected_Foreground()

    def _Node_Depth(self, ID):
        try:
            Depth = 0
            Parent = self._Nodes.get(ID, {}).get('parent', None)
            while Parent not in [None, False, ''] and Parent in self._Nodes:
                Depth += 1
                Parent = self._Nodes.get(Parent, {}).get('parent', None)
            return Depth
        except Exception:
            return 0

    def _Canvas_Node_List(self):
        try:
            Rows = []
            if self._Default_Expand and not self._Default_Expand_Done:
                self._Expanded = set(self._Nodes.keys())
                self._Default_Expand_Done = True
            def Add_Node(ID, Depth):
                if ID not in self._Nodes:
                    return
                Rows.append({'ID': ID, 'Depth': Depth})
                if ID in self._Expanded:
                    for Child_ID in self._Nodes[ID].get('children', []):
                        Add_Node(Child_ID, Depth + 1)
            for Root_ID in self._Root:
                Add_Node(Root_ID, 0)
            return Rows
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Canvas_Node_List -> {E}')
            return []

    def _Canvas_Row_Height(self, ID, Lines=1):
        try:
            Row_Padding = self._Row_Padding_Value()
            Loose_Extra = 0 if self._Dense else 8
            Line_Height = self._Font_Line_Height()
            Line_Gap = self._Text_Line_Gap_Value()
            Line_Count = max(1, int(Lines))
            Text_Height = Line_Height * Line_Count + Line_Gap * max(0, Line_Count - 1) + Row_Padding * 2 + Loose_Extra
            Icon_Height = self._Icon_Size_Value() + Row_Padding * 2 + Loose_Extra
            Arrow_Height = self._Arrow_Size_Value() + Row_Padding * 2 + Loose_Extra
            return max(1, Text_Height, Icon_Height, Arrow_Height)
        except Exception:
            return 26 if self._Dense else 34

    def _Make_Event(self, Value=None, ID=None, Name=None, Data=None):
        try:
            return SimpleNamespace(value=Value, id=ID, name=Name, data=deepcopy(Data), tree=self, sender=self)
        except Exception:
            return SimpleNamespace(value=Value, id=ID, name=Name, data=Data, tree=self, sender=self)

    def _Make_Item_Event(self, Name, ID, Source=None):
        try:
            Data = self.Get_All(ID)
            Event = self._Make_Event(Value=ID, ID=ID, Name=Name, Data=Data)
            Event.args = {}
            Event.item = ID
            Event.ID = ID
            Event.Node = Data
            if Source is not None:
                Event.x = Source.GetX()
                Event.y = Source.GetY()
                Event.X = Source.GetX()
                Event.Y = Source.GetY()
                try:
                    Position = UI.GetMousePosition()
                    Event.root_x = Position.x
                    Event.root_y = Position.y
                    Event.x_root = Position.x
                    Event.y_root = Position.y
                except Exception:
                    pass
                Event.button = None
                Event.buttons = None
                Event.native_event = Source
            return Event
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Make_Item_Event -> {E}')
            return self._Make_Event(Value=ID, ID=ID, Name=Name, Data=None)

    def _Fire(self, Name, Value=None, ID=None, Data=None, Old_Data=None, New_Data=None):
        try:
            Event = self._Make_Event(Value=Value, ID=ID, Name=Name, Data=deepcopy(Data))
            Event.old_data = deepcopy(Old_Data)
            Event.new_data = deepcopy(New_Data)
            Callback = False
            if Name == 'undo':
                Callback = self._On_Undo
            elif Name == 'redo':
                Callback = self._On_Redo
            elif Name == 'import':
                Callback = self._On_Import
            elif Name == 'export':
                Callback = self._On_Export
            if Callback:
                Callback(Event)
            if Name not in ['select', 'expand', 'collapse', 'undo', 'redo', 'export'] and self._On_Change:
                self._On_Change(Event)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire -> {E}')
            return False

    def _Generate_ID(self):
        try:
            while True:
                ID = f'tree_{self._Next_ID}'
                self._Next_ID += 1
                if ID not in self._Nodes:
                    return ID
        except Exception:
            return f'tree_{id(self)}'

    def _Snapshot(self):
        try:
            return self.Export(Fire=False)
        except Exception:
            return {}

    def _Push_Undo(self, State=None):
        try:
            if getattr(self, '_History_Block', False):
                return False
            Limit = int(self._History_Limit)
            if Limit <= 0:
                return False
            if State is None:
                State = self._Snapshot()
            self._Undo_Stack.append(deepcopy(State))
            if len(self._Undo_Stack) > Limit:
                self._Undo_Stack = self._Undo_Stack[-Limit:]
            self._Redo_Stack = []
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Push_Undo -> {E}')
            return False

    def _Import_State(self, Data):
        try:
            if not isinstance(Data, dict):
                return False
            if 'Nodes' in Data:
                self._Nodes = deepcopy(Data.get('Nodes', {}))
                self._Root = list(Data.get('Root', []))
                self._Tags = deepcopy(Data.get('Tags', {}))
                self._Focused = Data.get('Focused', None)
                self._Selected = list(Data.get('Selected', []))
                self._Expanded = set(Data.get('Expanded', []))
                self._Default_Expand_Done = 'Expanded' in Data
                self._Next_ID = int(Data.get('Next_ID', 1))
            elif 'Data' in Data:
                self._Nodes = {}
                self._Root = []
                self._Tags = deepcopy(Data.get('Tags', {}))
                Old_Data = deepcopy(Data.get('Data', {}))
                Children = deepcopy(Data.get('Children', {'': []}))
                for ID, Node in Old_Data.items():
                    Parent = Node.get('Parent', None)
                    if Parent in [False, '']:
                        Parent = None
                    self._Nodes[ID] = {'id': ID, 'text': str(Node.get('Name', '')), 'value': deepcopy(Node.get('Value', [])), 'tag': Node.get('Tag', 'Default') or 'Default', 'parent': Parent, 'children': list(Children.get(ID, [])), 'description': str(Node.get('Description', '') or ''), 'icon': Node.get('Icon', None), 'image': Node.get('Path', None), 'color': Node.get('Color', None), 'text_color': Node.get('Text_Color', None), 'icon_color': Node.get('Icon_Color', None), 'disabled': False, 'selectable': True, 'tickable': True}
                    if Node.get('Tooltip') is not None and Node.get('Tooltip') is not False:
                        self._Nodes[ID]['tooltip'] = str(Node['Tooltip'])
                self._Root = list(Children.get('', []))
                self._Focused = Data.get('Current', None)
                self._Selected = [self._Focused] if self._Focused in self._Nodes else []
                self._Expanded = set()
                self._Default_Expand_Done = False
                self._Next_ID = int(Data.get('Next_Id', 1))
            else:
                return False
            self._Invalidate_Layout(Reset_Scroll=True)
            if 'Default' not in self._Tags:
                self.Tag('Default', Foreground=self._Foreground, Background=False)
            self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Import_State -> {E}')
            return False

    def _Tooltip_At(self, Event):
        if self._Scroll_Drag is not None or self._Scrollbar_Hit(Event) is not None:
            return None, None
        ID = self._Identify_Event_Item(Event)
        if ID is None:
            return None, None
        Node = self._Nodes[ID]
        if 'tooltip' in Node:
            return ID, Node['tooltip']
        if self._Node_Tooltip or self._Tooltip is True:
            return ID, '\n'.join(str(Node[Key]) for Key in ('text', 'description') if Node.get(Key))
        return ID, self._Tooltip

    def _Reset_Hover(self):
        self._Hover_ID = None
        Manager = getattr(self._GUI, '_Tooltip_Manager', None)
        if Manager is not None and Manager._Current() is self:
            Manager._Cancel()

    def _Invalidate_Layout(self, Reset_Scroll=False):
        try:
            self._Reset_Hover()
            self._Canvas_Row_Map = {}
            self._Layout_Revision += 1
            self._Layout_Cache = None
            self._Layout_Cache_Key = None
            if Reset_Scroll:
                if self._Scroll_Drag is not None:
                    self._End_Scrollbar_Drag()
                self._Content_Width = self._Content_Height = 1
                self._Scroll_X = 0
                self._Scroll_Y = 0
            return True
        except Exception:
            return False

    def _Area(self, Size):
        Inset = self._Inner_Inset()
        Scroll_Size = max(8, self._Int(self._Scrollbar_Size, 10)) if self._Scrollbar_Active else 0
        Vertical = self._Scrollbar_Active and self._Content_Height > max(1, int(Size.height) - Inset * 2)
        Horizontal = self._Scrollbar_Active and self._Content_Width > max(1, int(Size.width) - Inset * 2 - (Scroll_Size if Vertical else 0))
        if Horizontal and not Vertical:
            Vertical = self._Scrollbar_Active and self._Content_Height > max(1, int(Size.height) - Inset * 2 - Scroll_Size)
        Width = max(1, int(Size.width) - Inset * 2 - (Scroll_Size if Vertical else 0))
        Height = max(1, int(Size.height) - Inset * 2 - (Scroll_Size if Horizontal else 0))
        return {'Inset': Inset, 'X': Inset, 'Y': Inset, 'Width': Width, 'Height': Height, 'Scroll_Size': Scroll_Size, 'Vertical': Vertical, 'Horizontal': Horizontal}

    def _Measure_Rows(self, DC, Area):
        try:
            Key = (int(self._Layout_Revision), int(Area.get('Width', 0)), bool(Area.get('Vertical', False)), bool(Area.get('Horizontal', False)))
            if self._Layout_Cache is not None and self._Layout_Cache_Key == Key:
                self._Canvas_Row_Map = self._Layout_Cache.get('Row_Map', {})
                self._Content_Width = self._Layout_Cache.get('Content_Width', 1)
                self._Content_Height = self._Layout_Cache.get('Content_Height', 1)
                return self._Layout_Cache.get('Rows', [])
            Rows = []
            self._Canvas_Row_Map = {}
            Font = self._Text_Font_Object()
            Line_Height = self._Font_Line_Height()
            Line_Gap = self._Text_Line_Gap_Value()
            Padding_X = self._Row_Padding_X_Value()
            Indent_Value = self._Indent_Value()
            Arrow_Width = self._Arrow_Width_Value()
            Arrow_Gap = self._Arrow_Gap_Value()
            Icon_Size = self._Icon_Size_Value()
            Icon_Gap = self._Icon_Gap_Value()
            Y = 0
            Max_Width = Area['Width']
            Row_Gap = self._Row_Gap_Value()
            Row_Index = 0
            for Data in self._Canvas_Node_List():
                ID = Data.get('ID')
                Depth = Data.get('Depth', 0)
                if ID not in self._Nodes:
                    continue
                Node = self._Nodes[ID]
                Image_Value = self._Node_Image_Value(Node)
                Icon_Present = Image_Value not in [False, None, ''] or bool(getattr(self, '_Icon_Placeholder', True))
                Arrow_Present = bool(Node.get('children', [])) or bool(getattr(self, '_Arrow_Placeholder', True))
                Text, Lines = self._Display_Text_Value(self._Node_Text_Value(Node), ID, Area['Width'])
                Row_Height = self._Canvas_Row_Height(ID, Lines)
                Row_Left = Padding_X + Indent_Value * int(Depth)
                Arrow_Left = Row_Left
                Arrow_Right = Arrow_Left + (Arrow_Width if Arrow_Present else 0)
                Image_X = Arrow_Right + (Arrow_Gap if Arrow_Present else 0)
                Text_X = Image_X
                if Icon_Present:
                    Text_X = Image_X + Icon_Size + Icon_Gap
                Text_Width = 0
                for Line in str(Text).split('\n'):
                    Text_Width = max(Text_Width, self._Text_Measure(Line, Font)[0])
                Row_Width = Text_X + Text_Width + Padding_X
                Max_Width = max(Max_Width, Row_Width)
                Item = {'ID': ID, 'Depth': Depth, 'Top': Y, 'Bottom': Y + Row_Height, 'Height': Row_Height, 'Text': Text, 'Lines': Lines, 'Row_Index': Row_Index, 'Arrow_Left': Arrow_Left, 'Arrow_Right': Arrow_Right, 'Image_X': Image_X, 'Text_X': Text_X, 'Icon_Present': Icon_Present, 'Image_Value': Image_Value, 'Line_Height': Line_Height, 'Line_Gap': Line_Gap}
                Rows.append(Item)
                self._Canvas_Row_Map[ID] = Item
                Y += Row_Height + Row_Gap
                Row_Index += 1
            self._Content_Width = max(1, int(Max_Width))
            self._Content_Height = max(1, int(Y))
            self._Layout_Cache = {'Rows': Rows, 'Row_Map': dict(self._Canvas_Row_Map), 'Content_Width': self._Content_Width, 'Content_Height': self._Content_Height}
            self._Layout_Cache_Key = Key
            return Rows
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Measure_Rows -> {E}')
            return []

    def _Clamp_Scroll(self, Area):
        try:
            self._Scroll_X = max(0, min(int(self._Scroll_X), max(0, int(self._Content_Width) - int(Area['Width']))))
            self._Scroll_Y = max(0, min(int(self._Scroll_Y), max(0, int(self._Content_Height) - int(Area['Height']))))
        except Exception:
            self._Scroll_X = 0
            self._Scroll_Y = 0

    def _Ensure_Layout(self):
        try:
            if self._Widget is None:
                return None
            Size = self._Widget.GetClientSize()
            Area = self._Area(Size)
            self._Measure_Rows(None, Area)
            New_Area = self._Area(Size)
            if New_Area.get('Width') != Area.get('Width') or New_Area.get('Height') != Area.get('Height') or New_Area.get('Vertical') != Area.get('Vertical') or New_Area.get('Horizontal') != Area.get('Horizontal'):
                Area = New_Area
                self._Measure_Rows(None, Area)
            else:
                Area = New_Area
            self._Clamp_Scroll(Area)
            return Area
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Ensure_Layout -> {E}')
            return None

    def _Scrollbar_Info(self, Area):
        Info = {}
        try:
            Scroll_Size = int(Area.get('Scroll_Size', 0))
            if Area.get('Vertical', False):
                X = int(Area['X'] + Area['Width'])
                Y = int(Area['Y'])
                Height = int(Area['Height'])
                Max = max(0, int(self._Content_Height) - int(Area['Height']))
                Ratio = max(0.08, min(1.0, Area['Height'] / max(1, self._Content_Height)))
                Thumb_Height = max(18, int(Area['Height'] * Ratio))
                Range = max(1, Area['Height'] - Thumb_Height)
                Thumb_Y = Y + int((self._Scroll_Y / max(1, Max)) * Range)
                Info['Vertical'] = {'Track': [X, Y, Scroll_Size, Height], 'Thumb': [X, Thumb_Y, Scroll_Size, Thumb_Height], 'Range': Range, 'Max': Max}
            if Area.get('Horizontal', False):
                X = int(Area['X'])
                Y = int(Area['Y'] + Area['Height'])
                Width = int(Area['Width'])
                Max = max(0, int(self._Content_Width) - int(Area['Width']))
                Ratio = max(0.08, min(1.0, Area['Width'] / max(1, self._Content_Width)))
                Thumb_Width = max(18, int(Area['Width'] * Ratio))
                Range = max(1, Area['Width'] - Thumb_Width)
                Thumb_X = X + int((self._Scroll_X / max(1, Max)) * Range)
                Info['Horizontal'] = {'Track': [X, Y, Width, Scroll_Size], 'Thumb': [Thumb_X, Y, Thumb_Width, Scroll_Size], 'Range': Range, 'Max': Max}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scrollbar_Info -> {E}')
        return Info

    def _Point_In_Rect(self, X, Y, Rect):
        try:
            return float(X) >= float(Rect[0]) and float(X) <= float(Rect[0]) + float(Rect[2]) and float(Y) >= float(Rect[1]) and float(Y) <= float(Rect[1]) + float(Rect[3])
        except Exception:
            return False

    def _Scrollbar_Hit(self, Event):
        try:
            if Event is None or self._Widget is None or not self._Scrollbar_Active:
                return None
            Area = self._Ensure_Layout()
            if Area is None:
                return None
            X = Event.GetX()
            Y = Event.GetY()
            Info = self._Scrollbar_Info(Area)
            if 'Vertical' in Info and self._Point_In_Rect(X, Y, Info['Vertical']['Track']):
                Kind = 'Thumb' if self._Point_In_Rect(X, Y, Info['Vertical']['Thumb']) else 'Track'
                return {'Axis': 'Y', 'Kind': Kind, 'Area': Area, 'Info': Info['Vertical']}
            if 'Horizontal' in Info and self._Point_In_Rect(X, Y, Info['Horizontal']['Track']):
                Kind = 'Thumb' if self._Point_In_Rect(X, Y, Info['Horizontal']['Thumb']) else 'Track'
                return {'Axis': 'X', 'Kind': Kind, 'Area': Area, 'Info': Info['Horizontal']}
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scrollbar_Hit -> {E}')
            return None

    def _Scroll_To(self, X=None, Y=None):
        try:
            Old_X = int(self._Scroll_X)
            Old_Y = int(self._Scroll_Y)
            if X is not None:
                self._Scroll_X = int(round(float(X)))
            if Y is not None:
                self._Scroll_Y = int(round(float(Y)))
            Area = self._Ensure_Layout()
            if Area is not None:
                self._Clamp_Scroll(Area)
            if int(self._Scroll_X) != Old_X or int(self._Scroll_Y) != Old_Y:
                self._Reset_Hover()
                self._Render()
                return True
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scroll_To -> {E}')
            return False

    def _Scroll_By(self, X=0, Y=0):
        try:
            return self._Scroll_To(self._Scroll_X + int(round(float(X))), self._Scroll_Y + int(round(float(Y))))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scroll_By -> {E}')
            return False

    def _Scrollbar_Page(self, Event, Hit):
        try:
            Info = Hit.get('Info', {})
            Area = Hit.get('Area', {})
            if Hit.get('Axis') == 'Y':
                Thumb = Info.get('Thumb', [0, 0, 0, 0])
                Direction = -1 if Event.GetY() < Thumb[1] else 1
                return self._Scroll_By(Y=Direction * max(1, int(Area.get('Height', 1)) - self._Canvas_Row_Height(self._Focused, 1)))
            Thumb = Info.get('Thumb', [0, 0, 0, 0])
            Direction = -1 if Event.GetX() < Thumb[0] else 1
            return self._Scroll_By(X=Direction * max(1, int(Area.get('Width', 1)) - 20))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Scrollbar_Page -> {E}')
            return False

    def _Begin_Scrollbar_Drag(self, Event, Hit):
        try:
            Info = Hit.get('Info', {})
            self._Scroll_Drag = {'Axis': Hit.get('Axis'), 'Mouse': Event.GetY() if Hit.get('Axis') == 'Y' else Event.GetX(), 'Scroll': self._Scroll_Y if Hit.get('Axis') == 'Y' else self._Scroll_X, 'Range': max(1, int(Info.get('Range', 1))), 'Max': max(0, int(Info.get('Max', 0)))}
            if self._Widget is not None and not self._Widget.HasCapture():
                self._Widget.CaptureMouse()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Begin_Scrollbar_Drag -> {E}')
            return False

    def _Update_Scrollbar_Drag(self, Event):
        try:
            Drag = self._Scroll_Drag
            if Drag in [None, False, '']:
                return False
            Mouse = Event.GetY() if Drag.get('Axis') == 'Y' else Event.GetX()
            Value = Drag.get('Scroll', 0) + ((Mouse - Drag.get('Mouse', Mouse)) * Drag.get('Max', 0) / max(1, Drag.get('Range', 1)))
            if Drag.get('Axis') == 'Y':
                self._Scroll_To(Y=Value)
            else:
                self._Scroll_To(X=Value)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Update_Scrollbar_Drag -> {E}')
            return False

    def _End_Scrollbar_Drag(self):
        try:
            self._Scroll_Drag = None
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            return True
        except Exception:
            return False

    def _Draw_Arrow(self, DC, X, Center_Y, Open, Color):
        try:
            Size = self._Arrow_Size_Value()
            CX = int(X + self._Arrow_Width_Value() / 2)
            CY = int(Center_Y)
            if Open:
                Points = [UI.Point(CX - Size // 2, CY - Size // 4), UI.Point(CX + Size // 2, CY - Size // 4), UI.Point(CX, CY + Size // 2)]
            else:
                Points = [UI.Point(CX - Size // 4, CY - Size // 2), UI.Point(CX - Size // 4, CY + Size // 2), UI.Point(CX + Size // 2, CY)]
            DC.SetPen(UI.Pen(_Color(Color, '#000000'), 1))
            DC.SetBrush(UI.Brush(_Color(Color, '#000000')))
            DC.DrawPolygon(Points)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Arrow -> {E}')

    def _Draw_Scrollbars(self, DC, Size, Area):
        try:
            if not self._Scrollbar_Active:
                return False
            Scroll_Size = Area['Scroll_Size']
            Track = self._Color(getattr(self, '_Scrollbar_Track_Color', False), self._Get_Background())
            Thumb = self._Color(getattr(self, '_Scrollbar_Color', False), self._Get_Border_Color())
            Info = self._Scrollbar_Info(Area)
            if 'Vertical' in Info:
                X, Y, Width, Height = Info['Vertical']['Track']
                Thumb_X, Thumb_Y, Thumb_Width, Thumb_Height = Info['Vertical']['Thumb']
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.SetBrush(UI.Brush(_Color(Track, self._Get_Background())))
                DC.DrawRectangle(int(X), int(Y), int(Width), int(Height))
                DC.SetBrush(UI.Brush(_Color(Thumb, '#7c8da3')))
                DC.DrawRectangle(int(Thumb_X), int(Thumb_Y), int(Thumb_Width), int(Thumb_Height))
            if 'Horizontal' in Info:
                X, Y, Width, Height = Info['Horizontal']['Track']
                Thumb_X, Thumb_Y, Thumb_Width, Thumb_Height = Info['Horizontal']['Thumb']
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.SetBrush(UI.Brush(_Color(Track, self._Get_Background())))
                DC.DrawRectangle(int(X), int(Y), int(Width), int(Height))
                DC.SetBrush(UI.Brush(_Color(Thumb, '#7c8da3')))
                DC.DrawRectangle(int(Thumb_X), int(Thumb_Y), int(Thumb_Width), int(Thumb_Height))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Scrollbars -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            Area = self._Area(Size)
            Rows = self._Measure_Rows(DC, Area)
            New_Area = self._Area(Size)
            if New_Area.get('Width') != Area.get('Width') or New_Area.get('Height') != Area.get('Height') or New_Area.get('Vertical') != Area.get('Vertical') or New_Area.get('Horizontal') != Area.get('Horizontal'):
                Area = New_Area
                Rows = self._Measure_Rows(DC, Area)
            else:
                Area = New_Area
            self._Clamp_Scroll(Area)
            DC.SetClippingRegion(Area['X'], Area['Y'], Area['Width'], Area['Height'])
            Font = self._Text_Font_Object()
            DC.SetFont(Font)
            for Item in Rows:
                ID = Item['ID']
                Node = self._Nodes.get(ID, {})
                Draw_Y = Area['Y'] + Item['Top'] - self._Scroll_Y
                Draw_X_Offset = Area['X'] - self._Scroll_X
                if Draw_Y + Item['Height'] < Area['Y'] or Draw_Y > Area['Y'] + Area['Height']:
                    continue
                Selected = ID in self._Selected or ID == self._Focused
                Hover = ID == self._Hover_ID
                Tag_Background = self._Get_Tag_Style(Node.get('tag', 'Default')).get('Background', False)
                Background = False
                if Selected:
                    Background = self._Get_Selected_Background()
                elif Hover and getattr(self, '_Hover_Background', False) not in [False, None, '']:
                    Background = self._Get_Hover_Background()
                elif Tag_Background not in [False, None, ''] and self._Row_Background_Visible(Item['Row_Index']):
                    Background = self._Color(Tag_Background, self._Get_Background())
                if Background not in [False, None, '']:
                    DC.SetPen(UI.TRANSPARENT_PEN)
                    DC.SetBrush(UI.Brush(_Color(Background, self._Get_Background())))
                    DC.DrawRectangle(Area['X'], int(Draw_Y), Area['Width'], int(Item['Height']))
                Foreground = self._Selected_Foreground() if Selected else self._Node_Color(ID)
                if Hover and not Selected and getattr(self, '_Hover_Foreground', False) not in [False, None, '']:
                    Foreground = self._Get_Hover_Foreground()
                Center_Y = Draw_Y + Item['Height'] / 2
                if len(Node.get('children', [])) > 0:
                    self._Draw_Arrow(DC, Draw_X_Offset + Item['Arrow_Left'], Center_Y, ID in self._Expanded, Foreground)
                if Item['Icon_Present']:
                    Icon_Color = Foreground if Selected and getattr(self, '_Foreground_Selected', None) not in [None, False, ''] else self._Node_Icon_Color(ID)
                    Bitmap = self._Load_Tree_Bitmap(Item['Image_Value'], Color=Icon_Color)
                    if Bitmap is not None and Bitmap.IsOk():
                        Icon_Y = int(Center_Y - Bitmap.GetHeight() / 2)
                        DC.DrawBitmap(Bitmap, int(Draw_X_Offset + Item['Image_X']), Icon_Y, True)
                DC.SetFont(Font)
                DC.SetTextForeground(_Color(Foreground, '#000000'))
                Text_Lines = str(Item['Text']).split('\n')
                Text_Height = Item['Line_Height'] * len(Text_Lines) + Item['Line_Gap'] * max(0, len(Text_Lines) - 1)
                Text_Y = Draw_Y + max(0, (Item['Height'] - Text_Height) / 2)
                for Index, Line in enumerate(Text_Lines):
                    DC.DrawText(str(Line), int(Draw_X_Offset + Item['Text_X']), int(Text_Y + Index * (Item['Line_Height'] + Item['Line_Gap'])))
            DC.DestroyClippingRegion()
            self._Draw_Scrollbars(DC, Size, Area)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Render(self):
        try:
            if self._Widget is not None:
                self._Widget.Refresh(False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render -> {E}')
            return False

    def _Canvas_Row_At_Position(self, X, Y):
        try:
            if self._Widget is None:
                return None
            Size = self._Widget.GetClientSize()
            Area = self._Ensure_Layout()
            if Area is None:
                Area = self._Area(Size)
            Content_Y = float(Y) - Area['Y'] + self._Scroll_Y
            if not (Area['X'] <= X < Area['X'] + Area['Width'] and Area['Y'] <= Y < Area['Y'] + Area['Height']):
                return None
            for Item in getattr(self, '_Canvas_Row_Map', {}).values():
                if Content_Y >= Item.get('Top', 0) and Content_Y <= Item.get('Bottom', 0):
                    return Item.get('ID', None)
            return None
        except Exception:
            return None

    def _Canvas_Arrow_Hit(self, Event, ID):
        try:
            if Event is None or ID not in self._Nodes:
                return False
            if len(self._Nodes[ID].get('children', [])) <= 0:
                return False
            Size = self._Widget.GetClientSize()
            Area = self._Ensure_Layout()
            if Area is None:
                Area = self._Area(Size)
            Info = self._Canvas_Row_Map.get(ID, {})
            X = float(Event.GetX()) - Area['X'] + self._Scroll_X
            return X >= Info.get('Arrow_Left', -1) and X <= Info.get('Arrow_Right', -2)
        except Exception:
            return False

    def _Canvas_Select(self, ID, Fire=True, Keep=False):
        try:
            if ID not in self._Nodes:
                return False
            if self._Multi_Select:
                if Keep:
                    if ID in self._Selected:
                        self._Selected.remove(ID)
                    else:
                        self._Selected.append(ID)
                else:
                    self._Selected = [ID]
                self._Focused = ID
                Value = list(self._Selected)
            else:
                self._Focused = ID
                self._Selected = [ID]
                Value = ID
            self._Render()
            if Fire:
                Data = self.Get_All(self._Focused)
                if self._On_Select:
                    self._On_Select(self._Make_Event(Value=Value, ID=self._Focused, Name='select', Data=Data))
                if self._On_Change:
                    self._On_Change(self._Make_Event(Value=Value, ID=self._Focused, Name='change', Data=Data))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Canvas_Select -> {E}')
            return False

    def _Canvas_Toggle(self, ID):
        try:
            if ID not in self._Nodes:
                return False
            if len(self._Nodes[ID].get('children', [])) <= 0:
                return False
            if ID in self._Expanded:
                self._Expanded.remove(ID)
                Name = 'collapse'
                Callback = self._On_Collapse
            else:
                self._Expanded.add(ID)
                Name = 'expand'
                Callback = self._On_Expand
            self._Invalidate_Layout()
            self._Render()
            if Callback:
                Callback(self._Make_Event(Value=ID, ID=ID, Name=Name, Data=self.Get_All(ID)))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Canvas_Toggle -> {E}')
            return False

    def _Identify_Event_Item(self, Event=None):
        try:
            if self._Tree is None or Event is None:
                return None
            ID = self._Canvas_Row_At_Position(Event.GetX(), Event.GetY())
            if ID in self._Nodes:
                return ID
            return None
        except Exception:
            return None

    def _Handle_Item_Click(self, Event=None):
        try:
            if self._Scroll_Drag is not None:
                return self._End_Scrollbar_Drag()
            if self._Scrollbar_Hit(Event) is not None:
                return True
            ID = self._Identify_Event_Item(Event)
            if ID in [None, False, '']:
                if Event is not None:
                    Event.Skip()
                return False
            if self._Canvas_Arrow_Hit(Event, ID):
                return self._Canvas_Toggle(ID)
            Keep = bool(self._Multi_Select and Event is not None and Event.ControlDown())
            if ID not in self._Selected:
                self._Canvas_Select(ID, Fire=True, Keep=Keep)
            if self._On_Item_Click:
                self._On_Item_Click(self._Make_Item_Event('item_click', ID, Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Item_Click -> {E}')
            return False

    def _Handle_Item_Double_Click(self, Event=None):
        try:
            ID = self._Identify_Event_Item(Event)
            if ID in [None, False, '']:
                return False
            if self._Canvas_Arrow_Hit(Event, ID):
                return self._Canvas_Toggle(ID)
            if ID not in self._Selected:
                self._Canvas_Select(ID, Fire=True)
            if self._On_Item_Double_Click:
                self._On_Item_Double_Click(self._Make_Item_Event('item_double_click', ID, Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Item_Double_Click -> {E}')
            return False

    def _Handle_Item_Right_Click(self, Event=None):
        try:
            ID = self._Identify_Event_Item(Event)
            if ID in [None, False, '']:
                return False
            if ID not in self._Selected:
                self._Canvas_Select(ID, Fire=True)
            if self._On_Item_Right_Click:
                self._On_Item_Right_Click(self._Make_Item_Event('item_right_click', ID, Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Item_Right_Click -> {E}')
            return False

    def _Handle_Item_Press(self, Event=None):
        try:
            if self._Widget is not None:
                self._Widget.SetFocus()
            Hit = self._Scrollbar_Hit(Event)
            if Hit is not None:
                if Hit.get('Kind') == 'Thumb':
                    return self._Begin_Scrollbar_Drag(Event, Hit)
                return self._Scrollbar_Page(Event, Hit)
            ID = self._Identify_Event_Item(Event)
            if ID in [None, False, '']:
                if Event is not None:
                    Event.Skip()
                return False
            if self._Canvas_Arrow_Hit(Event, ID):
                return True
            Keep = bool(self._Multi_Select and Event is not None and Event.ControlDown())
            self._Canvas_Select(ID, Fire=False, Keep=Keep)
            if self._On_Item_Press:
                self._On_Item_Press(self._Make_Item_Event('item_press', ID, Event))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Item_Press -> {E}')
            return False

    def _Handle_Motion(self, Event=None):
        try:
            if self._Scroll_Drag is not None:
                return self._Update_Scrollbar_Drag(Event)
            if self._Scrollbar_Hit(Event) is not None:
                if self._Hover_ID is not None:
                    self._Hover_ID = None
                    self._Render()
                return True
            ID = self._Identify_Event_Item(Event)
            if ID != self._Hover_ID:
                self._Hover_ID = ID
                self._Render()
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Motion -> {E}')

    def _Handle_Leave(self, Event=None):
        try:
            if self._Scroll_Drag is not None:
                return True
            if self._Hover_ID is not None:
                self._Hover_ID = None
                self._Render()
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Leave -> {E}')

    def _Mouse_Wheel_Tree(self, Event=None):
        try:
            if Event is None:
                return False
            Unit = max(12, self._Canvas_Row_Height(self._Focused, 1))
            Delta = _Wheel_Rotation(Event, Horizontal=True)
            if Delta == 0:
                return False
            if Event.ControlDown():
                Steps = _Wheel_Amount(self, Event, Key='Font')
                if Steps:
                    self._Font_Zoom(Steps)
                return True
            try:
                Lines = max(1, int(Event.GetLinesPerAction()))
            except Exception:
                Lines = 3
            Amount = _Wheel_Amount(self, Event, Scale=Unit * Lines, Horizontal=True)
            if Amount == 0:
                return True
            if Event.ShiftDown() or Event.GetWheelAxis() == UI.MOUSE_WHEEL_HORIZONTAL:
                self._Scroll_By(X=-Amount)
            else:
                self._Scroll_By(Y=-Amount)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Mouse_Wheel_Tree -> {E}')

    def _Handle_Capture_Lost(self, Event=None):
        try:
            self._Scroll_Drag = None
            if Event is not None:
                Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Capture_Lost -> {E}')

    def _Handle_Key(self, Event=None):
        try:
            Key = Event.GetKeyCode()
            Edit_Key = (Event.ControlDown() and Key in [ord('Z'), ord('z'), ord('Y'), ord('y')]) or Key in [UI.WXK_DELETE, UI.WXK_BACK]
            if not bool(getattr(self, '_Editable', True)) and Edit_Key:
                return
            if Event.ControlDown() and Key in [ord('Z'), ord('z')]:
                self.Undo()
                return
            if Event.ControlDown() and Key in [ord('Y'), ord('y')]:
                self.Redo()
                return
            if Key in [UI.WXK_DELETE, UI.WXK_BACK]:
                self.Remove_Selected()
                return
            Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Key -> {E}')

    def _Apply_Style(self):
        super()._Apply_Style()
        try:
            if self._Widget is not None:
                self._Widget.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def Create(self):
        Base_Widget.Create(self)
        self._Tree = self._Widget
        self._Render()
        return self

    def Copy(self, Name=False, Main=False):
        try:
            if not Main:
                Main = self._Main
            Instance = type(self)(Main)
            for Key in self._Config:
                if hasattr(self, '_' + Key):
                    setattr(Instance, '_' + Key, deepcopy(getattr(self, '_' + Key)))
            Instance._Nodes = deepcopy(self._Nodes)
            Instance._Root = deepcopy(self._Root)
            Instance._Tags = deepcopy(self._Tags)
            Instance._Focused = deepcopy(self._Focused)
            Instance._Selected = deepcopy(self._Selected)
            Instance._Expanded = deepcopy(self._Expanded)
            Instance._Next_ID = self._Next_ID
            if Name:
                Instance._Name = Name
            Instance.Create()
            return Instance
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Copy -> {E}')

    def Delete(self):
        try:
            super().Delete()
            self._Tree = None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Refresh(self):
        try:
            self._Apply()
            self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')
            return False

    def Clear(self, Keep_History=False):
        try:
            self.Remove_All(Push=not Keep_History)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')

    def Add(self, Name, Parent='', Index='end', Tag='Default', Value=None, ID=None, Path=None, Icon=None, Description=None, Color=False, Text_Color=False, Icon_Color=False, Push=True, Tooltip=None):
        try:
            if Push:
                self._Push_Undo()
            if ID is None:
                ID = self._Generate_ID()
            if ID in self._Nodes:
                raise Exception(f'ID already exists: {ID}')
            if Value is None:
                Value = []
            Parent_ID = Parent if Parent not in [None, ''] else None
            if Parent_ID is not None and Parent_ID not in self._Nodes:
                raise Exception(f'Parent does not exist: {Parent_ID}')
            Node = {'id': ID, 'text': str(Name), 'value': deepcopy(Value), 'tag': Tag or 'Default', 'parent': Parent_ID, 'children': [], 'description': str(Description) if Description not in [False, None] else '', 'icon': Icon if Icon not in [False, None] else None, 'image': Path if Path not in [False, None] else None, 'color': Color if Color not in [False, None] else None, 'text_color': Text_Color if Text_Color not in [False, None] else None, 'icon_color': Icon_Color if Icon_Color not in [False, None] else None, 'disabled': False, 'selectable': True, 'tickable': True}
            if Tooltip is not None and Tooltip is not False:
                Node['tooltip'] = str(Tooltip)
            self._Nodes[ID] = Node
            Target = self._Root if Parent_ID is None else self._Nodes[Parent_ID]['children']
            if Index == 'end':
                Target.append(ID)
            else:
                Target.insert(int(Index), ID)
            if self._Default_Expand and Parent_ID is not None:
                self._Expanded.add(Parent_ID)
            if self._Initialized:
                self._Invalidate_Layout()
                self._Render()
            return ID
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add -> {E}')

    def Current(self):
        try:
            return self._Focused
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Current -> {E}')

    def Edit(self, Name=False, Value=False, Tag=False, ID=False, Path=False, Icon=False, Description=False, Color=False, Text_Color=False, Icon_Color=False, Push=True, Tooltip=None):
        try:
            if Push:
                self._Push_Undo()
            if not ID:
                ID = self._Focused
            if not ID or ID not in self._Nodes:
                return
            if Tooltip is False:
                self._Nodes[ID].pop('tooltip', None)
            elif Tooltip is not None:
                self._Nodes[ID]['tooltip'] = str(Tooltip)
            if Name not in [False, None]:
                self._Nodes[ID]['text'] = str(Name)
            if Value not in [False, None]:
                self._Nodes[ID]['value'] = deepcopy(Value)
            if Tag not in [False, None]:
                self._Nodes[ID]['tag'] = Tag
            if Path not in [False, None]:
                self._Nodes[ID]['image'] = Path
            if Icon not in [False, None]:
                self._Nodes[ID]['icon'] = Icon
            if Description not in [False, None]:
                self._Nodes[ID]['description'] = str(Description)
            if Color not in [False, None]:
                self._Nodes[ID]['color'] = Color
            if Text_Color not in [False, None]:
                self._Nodes[ID]['text_color'] = Text_Color
            if Icon_Color not in [False, None]:
                self._Nodes[ID]['icon_color'] = Icon_Color
            if self._Initialized:
                self._Invalidate_Layout()
                self._Render()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Edit -> {E}')

    def Get(self, ID=False):
        try:
            if ID in [False, None, '']:
                ID = self._Focused
            if isinstance(ID, (list, tuple, set)):
                Return = []
                for Each in ID:
                    if Each in self._Nodes:
                        Return.append(deepcopy(self._Nodes[Each]['value']))
                return Return
            if not ID or ID not in self._Nodes:
                return None
            return deepcopy(self._Nodes[ID]['value'])
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Remove(self, ID, Push=True):
        try:
            if ID not in self._Nodes:
                return
            if Push:
                self._Push_Undo()
            for Child_ID in list(self._Nodes[ID]['children']):
                self.Remove(Child_ID, Push=False)
            Parent_ID = self._Nodes[ID]['parent']
            if Parent_ID is None:
                if ID in self._Root:
                    self._Root.remove(ID)
            else:
                if Parent_ID in self._Nodes and ID in self._Nodes[Parent_ID]['children']:
                    self._Nodes[Parent_ID]['children'].remove(ID)
            if ID in self._Expanded:
                self._Expanded.remove(ID)
            if ID in self._Selected:
                self._Selected.remove(ID)
            if self._Focused == ID:
                self._Focused = None
            del self._Nodes[ID]
            if self._Initialized:
                self._Invalidate_Layout()
                self._Render()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove -> {E}')

    def Remove_All(self, Push=True):
        try:
            if Push and (self._Nodes or self._Root):
                self._Push_Undo()
            self._Nodes = {}
            self._Root = []
            self._Focused = None
            self._Selected = []
            self._Expanded = set()
            self._Image_Refs.clear()
            self._Image_Cache.clear()
            self._Default_Expand_Done = False
            self._Invalidate_Layout(Reset_Scroll=True)
            if self._Initialized:
                self._Render()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove_All -> {E}')

    def RemoveAll(self, Push=True):
        """Compatibility spelling for older Tree callers."""
        return self.Remove_All(Push=Push)

    def Remove_Selected(self):
        try:
            Temp = list(self._Selected)
            if not Temp and self._Focused:
                Temp = [self._Focused]
            if len(Temp) == 0:
                return False
            self._Push_Undo()
            for Each in Temp:
                if Each in self._Nodes:
                    self.Remove(Each, Push=False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove_Selected -> {E}')
            return False

    def Select(self, ID=None, Keep=False):
        try:
            if ID is None:
                return
            if isinstance(ID, (list, tuple, set)):
                ID_List = [Each for Each in ID if Each in self._Nodes]
            else:
                ID_List = [ID] if ID in self._Nodes else []
            if not ID_List:
                return
            if self._Multi_Select:
                if Keep:
                    for Each in ID_List:
                        if Each not in self._Selected:
                            self._Selected.append(Each)
                else:
                    self._Selected = list(ID_List)
                self._Focused = self._Selected[-1]
                Fire_Value = list(self._Selected)
            else:
                self._Focused = ID_List[0]
                self._Selected = [self._Focused]
                Fire_Value = self._Focused
            Parent_ID = self.Parent(self._Focused)
            Expanded_Changed = False
            while Parent_ID:
                if Parent_ID not in self._Expanded:
                    self._Expanded.add(Parent_ID)
                    Expanded_Changed = True
                Parent_ID = self.Parent(Parent_ID)
            if Expanded_Changed:
                self._Invalidate_Layout()
            self._Render()
            Data = self.Get_All(self._Focused)
            if self._On_Select:
                self._On_Select(self._Make_Event(Value=Fire_Value, ID=self._Focused, Name='select', Data=Data))
            if self._On_Change:
                self._On_Change(self._Make_Event(Value=Fire_Value, ID=self._Focused, Name='change', Data=Data))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Select -> {E}')

    def Selected(self):
        try:
            return list(self._Selected)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Selected -> {E}')

    def Unselect(self, ID=None):
        try:
            if ID is None:
                self._Selected = []
                self._Focused = None
            else:
                if ID in self._Selected:
                    self._Selected.remove(ID)
                if self._Focused == ID:
                    self._Focused = self._Selected[0] if self._Selected else None
            self._Render()
            if self._On_Change:
                self._On_Change(self._Make_Event(Value=self._Focused, ID=self._Focused, Name='change', Data=self.Get_All(self._Focused)))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Unselect -> {E}')

    def Child(self, ID=False):
        try:
            if ID and ID in self._Nodes:
                return list(self._Nodes[ID]['children'])
            return []
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Child -> {E}')
            return []

    def Collapse(self, ID=False):
        try:
            if not ID:
                ID = self._Focused
            if ID and ID in self._Expanded:
                self._Expanded.remove(ID)
                self._Invalidate_Layout()
                self._Render()
                if self._On_Collapse:
                    self._On_Collapse(self._Make_Event(Value=ID, ID=ID, Name='collapse', Data=self.Get_All(ID)))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Collapse -> {E}')

    def Collapse_All(self):
        try:
            self._Expanded = set()
            self._Invalidate_Layout()
            self._Render()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Collapse_All -> {E}')

    def Expand(self, ID=False):
        try:
            if not ID:
                ID = self._Focused
            if ID and ID in self._Nodes:
                self._Expanded.add(ID)
                self._Invalidate_Layout()
                self._Render()
                if self._On_Expand:
                    self._On_Expand(self._Make_Event(Value=ID, ID=ID, Name='expand', Data=self.Get_All(ID)))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Expand -> {E}')

    def Expand_All(self):
        try:
            self._Expanded = set(self._Nodes.keys())
            self._Invalidate_Layout()
            self._Render()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Expand_All -> {E}')

    def Export(self, Path=False, Fire=True):
        try:
            Data = {'Type': self._Type, 'Version': 1, 'Nodes': deepcopy(self._Nodes), 'Root': list(self._Root), 'Tags': deepcopy(self._Tags), 'Focused': self._Focused, 'Selected': list(self._Selected), 'Expanded': list(self._Expanded), 'Next_ID': int(self._Next_ID)}
            if Path not in [False, None, '']:
                with open(Path, 'w', encoding='utf-8') as File_Handle:
                    json.dump(Data, File_Handle, ensure_ascii=False, indent=4, default=str)
            if Fire:
                self._Fire('export', Value=Data, Data=Data)
            return Data
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export -> {E}')
            return {}

    def Export_All(self, File, Parent='', Indent=0):
        try:
            if Parent in [False, None, '']:
                for Root_ID in self._Root:
                    self.Export_All(File, Root_ID, Indent)
                return
            if Parent not in self._Nodes:
                return
            Node = self._Nodes[Parent]
            File.write(' ' * Indent + Node['text'] + '\n')
            for Child in Node['children']:
                self.Export_All(File, Child, Indent + 4)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export_All -> {E}')

    def Export_Text(self, Path='TreeStructure.txt'):
        try:
            with open(Path, 'w', encoding='utf-8') as File_Handle:
                self.Export_All(File_Handle)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export_Text -> {E}')
            return False

    def Get_All(self, ID=False):
        try:
            if ID in [False, None, '']:
                ID = self._Focused
            if isinstance(ID, (list, tuple, set)):
                Return = []
                for Each in ID:
                    if Each in self._Nodes:
                        Return.append(deepcopy(self._Nodes[Each]))
                return Return
            if not ID or ID not in self._Nodes:
                return None
            return deepcopy(self._Nodes[ID])
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get_All -> {E}')

    def Get_Selected(self):
        try:
            Return = []
            for Each in self._Selected:
                if Each in self._Nodes:
                    Return.append(deepcopy(self._Nodes[Each]))
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get_Selected -> {E}')
            return []

    def History_Clear(self):
        try:
            self._Undo_Stack = []
            self._Redo_Stack = []
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> History_Clear -> {E}')
            return False

    def Import(self, Data):
        try:
            if isinstance(Data, str) and os.path.exists(Data):
                with open(Data, 'r', encoding='utf-8') as File_Handle:
                    Data = json.load(File_Handle)
            if not isinstance(Data, dict):
                return False
            Notify = bool(self._On_Import or self._On_Change)
            Before = self._Snapshot() if Notify or int(self._History_Limit) > 0 else None
            self._Push_Undo(Before)
            self._History_Block = True
            Result = self._Import_State(Data)
            self._History_Block = False
            if Result and Notify:
                self._Fire('import', Value=Data, Old_Data=Before, New_Data=self.Export(Fire=False), Data=Data)
            return Result
        except Exception as E:
            self._History_Block = False
            self._GUI.Error(f'{self._Type} -> Import -> {E}')
            return False

    def Index(self, Item):
        try:
            if Item not in self._Nodes:
                return None
            Parent_ID = self._Nodes[Item]['parent']
            if Parent_ID is None:
                return self._Root.index(Item)
            return self._Nodes[Parent_ID]['children'].index(Item)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Index -> {E}')

    def Level(self, Item):
        try:
            if Item not in self._Nodes:
                return 0
            Count = 0
            Parent_ID = self._Nodes[Item]['parent']
            while Parent_ID:
                Count += 1
                Parent_ID = self._Nodes[Parent_ID]['parent'] if Parent_ID in self._Nodes else None
            return Count
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Level -> {E}')
            return 0

    def Parent(self, ID=False):
        try:
            if ID and ID in self._Nodes:
                return self._Nodes[ID]['parent']
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Parent -> {E}')

    def Redo(self):
        try:
            if len(self._Redo_Stack) == 0:
                return False
            Before = self._Snapshot()
            State = self._Redo_Stack.pop()
            self._Undo_Stack.append(Before)
            self._History_Block = True
            Result = self._Import_State(State)
            self._History_Block = False
            if Result:
                self._Fire('redo', Value=State, Old_Data=Before, New_Data=State, Data={'Ok': True})
            return Result
        except Exception as E:
            self._History_Block = False
            self._GUI.Error(f'{self._Type} -> Redo -> {E}')
            return False

    def Tag(self, Name, Foreground=False, Background=False, Color=False, Text_Foreground=False, Icon_Foreground=False, Text_Color=False, Icon_Color=False):
        try:
            if Color not in [None, False]:
                Foreground = Color
            if Text_Color not in [None, False]:
                Text_Foreground = Text_Color
            if Icon_Color not in [None, False]:
                Icon_Foreground = Icon_Color
            self._Tags[Name] = {'Foreground': Foreground if Foreground not in [None, False] else self._Foreground, 'Background': Background, 'Text_Foreground': Text_Foreground if Text_Foreground not in [None, False] else Foreground if Foreground not in [None, False] else self._Foreground, 'Icon_Foreground': Icon_Foreground if Icon_Foreground not in [None, False] else Foreground if Foreground not in [None, False] else self._Foreground}
            if self._Initialized:
                self._Render()
            return Name
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Tag -> {E}')

    def Undo(self):
        try:
            if len(self._Undo_Stack) == 0:
                return False
            Before = self._Snapshot()
            State = self._Undo_Stack.pop()
            self._Redo_Stack.append(Before)
            self._History_Block = True
            Result = self._Import_State(State)
            self._History_Block = False
            if Result:
                self._Fire('undo', Value=State, Old_Data=Before, New_Data=State, Data={'Ok': True})
            return Result
        except Exception as E:
            self._History_Block = False
            self._GUI.Error(f'{self._Type} -> Undo -> {E}')
            return False

    def Update_Tree(self, Name=False, Item=False):
        try:
            if self._Initialized:
                self._Invalidate_Layout()
                self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Update_Tree -> {E}')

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
            if 'On_Select' in Input:
                self._On_Select = Input['On_Select']
                del Input['On_Select']
            if 'On_Item_Click' in Input:
                self._On_Item_Click = Input['On_Item_Click']
                del Input['On_Item_Click']
            if 'On_Item_Double_Click' in Input:
                self._On_Item_Double_Click = Input['On_Item_Double_Click']
                del Input['On_Item_Double_Click']
            if 'On_Item_Right_Click' in Input:
                self._On_Item_Right_Click = Input['On_Item_Right_Click']
                del Input['On_Item_Right_Click']
            if 'On_Item_Press' in Input:
                self._On_Item_Press = Input['On_Item_Press']
                del Input['On_Item_Press']
            if 'On_Expand' in Input:
                self._On_Expand = Input['On_Expand']
                del Input['On_Expand']
            if 'On_Collapse' in Input:
                self._On_Collapse = Input['On_Collapse']
                del Input['On_Collapse']
            if 'On_Undo' in Input:
                self._On_Undo = Input['On_Undo']
                del Input['On_Undo']
            if 'On_Redo' in Input:
                self._On_Redo = Input['On_Redo']
                del Input['On_Redo']
            if 'On_Import' in Input:
                self._On_Import = Input['On_Import']
                del Input['On_Import']
            if 'On_Export' in Input:
                self._On_Export = Input['On_Export']
                del Input['On_Export']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            self._Bind_Input.update(Input)
            if self._Widget is not None and len(Input) > 0:
                from .X_Custom import Event_Bind
                Event_Bind(self._Widget, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')

    def Config(self, **Input):
        try:
            # The built-in tag follows foreground changes. Preserve custom tag colors.
            if 'Foreground' in Input and 'Default' in self._Tags:
                Default = self._Tags['Default']
                for Key in ('Foreground', 'Text_Foreground', 'Icon_Foreground'):
                    if Default.get(Key) == self._Foreground:
                        Default[Key] = Input['Foreground']
            if 'Node_Tooltip' in Input or any(Key in Input for Key in _Tooltip_Default):
                self._Reset_Hover()
            Run = False
            Name_Changed = False
            Render = False
            for Each in self._Config:
                if Each in Input:
                    Value = Input[Each]
                    if Each == 'Name' and self._Name != Value:
                        Name_Changed = True
                    if isinstance(Value, str) and Value.strip().lower() in ['transparent', 'transparency']:
                        Value = False
                    setattr(self, '_' + Each, Value)
                    Run = True
                    if Each in ['Font_Size', 'Font_Scale', 'Font_Weight', 'Font_Family', 'Dense', 'Multi_Select', 'Background_Selected', 'Foreground_Selected', 'Image_Size', 'Icon_Size', 'Scrollbar_Size', 'Scrollbar_Active', 'Scrollbar_Color', 'Scrollbar_Hover_Color', 'Scrollbar_Track_Color', 'Default_Expand', 'Indent', 'Row_Padding', 'Row_Gap', 'Row_Background_Mode', 'Row_Padding_X', 'Icon_Gap', 'Icon_Placeholder', 'Text_Wrap', 'Text_Wrap_Width', 'Text_Wrap_Max_Lines', 'Canvas_Tree', 'Arrow_Width', 'Arrow_Gap', 'Arrow_Size', 'Arrow_Placeholder', 'Text_Line_Gap']:
                        Render = True
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
                if Render:
                    self._Invalidate_Layout()
                    self._Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return False

    def Pack(self, **Kwargs):
        try:
            self._Mode = 'Flow'
            self._Left = None
            self._Top = None
            self._Right = None
            self._Bottom = None
            if 'Classes' in Kwargs:
                self._Classes = Kwargs['Classes']
            if 'Style' in Kwargs:
                self._Style = Kwargs['Style']
            if 'Margin' in Kwargs:
                self._Margin = Kwargs['Margin']
            if 'Padding' in Kwargs:
                self._Padding = Kwargs['Padding']
            if 'Row_Padding' in Kwargs:
                self._Row_Padding = Kwargs['Row_Padding']
            if 'Row_Padding_X' in Kwargs:
                self._Row_Padding_X = Kwargs['Row_Padding_X']
            if 'Icon_Gap' in Kwargs:
                self._Icon_Gap = Kwargs['Icon_Gap']
            if 'Icon_Placeholder' in Kwargs:
                self._Icon_Placeholder = Kwargs['Icon_Placeholder']
            if 'Text_Wrap' in Kwargs:
                self._Text_Wrap = Kwargs['Text_Wrap']
            if 'Text_Wrap_Width' in Kwargs:
                self._Text_Wrap_Width = Kwargs['Text_Wrap_Width']
            if 'Text_Wrap_Max_Lines' in Kwargs:
                self._Text_Wrap_Max_Lines = Kwargs['Text_Wrap_Max_Lines']
            if 'Canvas_Tree' in Kwargs:
                self._Canvas_Tree = Kwargs['Canvas_Tree']
            if 'Arrow_Width' in Kwargs:
                self._Arrow_Width = Kwargs['Arrow_Width']
            if 'Arrow_Gap' in Kwargs:
                self._Arrow_Gap = Kwargs['Arrow_Gap']
            if 'Text_Line_Gap' in Kwargs:
                self._Text_Line_Gap = Kwargs['Text_Line_Gap']
            if 'Arrow_Size' in Kwargs:
                self._Arrow_Size = Kwargs['Arrow_Size']
            if 'Font_Scale' in Kwargs:
                self._Font_Scale = Kwargs['Font_Scale']
            self._Invalidate_Layout()
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Pack -> {E}')
