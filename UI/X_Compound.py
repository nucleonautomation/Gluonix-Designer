import base64
import io
import math
import os
import urllib.parse
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Text, PIL_Image, _PIL_Alpha_Safe_Resize, _PIL_To_Surface_Bitmap
from .X_Tooltip import _Tooltip_Default, _Tooltip_Widget

class Compound(_Tooltip_Widget, Base_Widget):

    _Config_Default = {
        **_Tooltip_Default,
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
        'Height': None,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Font_Size': 12,
        'Font_Weight': 'normal',
        'Font_Family': 'Helvetica',
        'Align': 'center',
        'Value': '',
        'Path': False,
        'Rotate': 0,
        'Transparent': True,
        'Compound': 'center',
        'Aspect_Ratio': True,
        'Gap': 8,
        'Padding': 8,
        'Margin': 0,
        'Image_Width': None,
        'Image_Height': None,
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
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
        self._Bitmap = None
        self._Image_Source = None
        self._Image_Source_Key = None
        self._Render_Cache_Key = None
        self._Render_Cache_Bitmap = None
        self._Rendered_Image_Width = 0
        self._Rendered_Image_Height = 0
        self._Hover_Active = False

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
        return Widget

    def _Get_Background(self):
        try:
            if getattr(self, '_Hover_Active', False) and self._Hover_Background not in [None, False, '']:
                Original = self._Background
                try:
                    self._Background = self._Hover_Background
                    return super()._Get_Background()
                finally:
                    self._Background = Original
            return super()._Get_Background()
        except Exception:
            return super()._Get_Background()

    def _Get_Foreground(self):
        try:
            if getattr(self, '_Hover_Active', False) and self._Hover_Foreground not in [None, False, '']:
                Original = self._Foreground
                try:
                    self._Foreground = self._Hover_Foreground
                    return super()._Get_Foreground()
                finally:
                    self._Foreground = Original
            return super()._Get_Foreground()
        except Exception:
            return super()._Get_Foreground()

    def _Get_Border_Color(self):
        try:
            if getattr(self, '_Hover_Active', False) and self._Hover_Border_Color not in [None, False, '']:
                Original = self._Border_Color
                try:
                    self._Border_Color = self._Hover_Border_Color
                    return super()._Get_Border_Color()
                finally:
                    self._Border_Color = Original
            return super()._Get_Border_Color()
        except Exception:
            return super()._Get_Border_Color()

    def On_Hover_In(self, E=None):
        try:
            self._Hover_Active = True
            self._Apply_Style()
            self._Apply_Value()
            try:
                E.Skip()
            except Exception:
                pass
        except Exception as Error:
            self._GUI.Error(f'{self._Type} -> On_Hover_In -> {Error}')

    def On_Hover_Out(self, E=None):
        try:
            self._Hover_Active = False
            self._Apply_Style()
            self._Apply_Value()
            try:
                E.Skip()
            except Exception:
                pass
        except Exception as Error:
            self._GUI.Error(f'{self._Type} -> On_Hover_Out -> {Error}')

    def _Number(self, Value, Default=0):
        if Value is None or Value is False:
            return Default
        try:
            Text = str(Value).strip()
            if Text.endswith('px'):
                Text = Text[:-2]
            if Text.endswith('%'):
                return float(Text[:-1])
            return float(Text)
        except Exception:
            return Default

    def _Compound_Mode(self):
        try:
            Value = str(self._Compound).strip().lower()
            if Value not in ['left', 'right', 'top', 'bottom', 'center', 'none']:
                Value = 'center'
            return Value
        except Exception:
            return 'center'

    def _Align_Values(self):
        try:
            Value = str(self._Align).strip().lower()
            Map = {
                'left': ['w', 'left'],
                'w': ['w', 'left'],
                'west': ['w', 'left'],
                'right': ['e', 'right'],
                'e': ['e', 'right'],
                'east': ['e', 'right'],
                'top': ['n', 'center'],
                'n': ['n', 'center'],
                'north': ['n', 'center'],
                'bottom': ['s', 'center'],
                's': ['s', 'center'],
                'south': ['s', 'center'],
                'nw': ['nw', 'left'],
                'wn': ['nw', 'left'],
                'northwest': ['nw', 'left'],
                'top-left': ['nw', 'left'],
                'left-top': ['nw', 'left'],
                'ne': ['ne', 'right'],
                'en': ['ne', 'right'],
                'northeast': ['ne', 'right'],
                'top-right': ['ne', 'right'],
                'right-top': ['ne', 'right'],
                'sw': ['sw', 'left'],
                'ws': ['sw', 'left'],
                'southwest': ['sw', 'left'],
                'bottom-left': ['sw', 'left'],
                'left-bottom': ['sw', 'left'],
                'se': ['se', 'right'],
                'es': ['se', 'right'],
                'southeast': ['se', 'right'],
                'bottom-right': ['se', 'right'],
                'right-bottom': ['se', 'right'],
                'center': ['center', 'center'],
                'middle': ['center', 'center'],
                'c': ['center', 'center'],
            }
            return Map.get(Value, Map['center'])
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Align_Values -> {E}')
            return ['center', 'center']

    def _Inner_Inset(self, Size=None, Line_Height=0):
        try:
            Border = int(self._Number(self._Border_Size))
            Pad = int(self._Number(self._Padding))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(math.ceil(Radius * (1 - (2 ** -0.5)))) if Radius > 0 else 0
            Inset = max(0, Border + Pad + Corner)
            if Size is not None and Size.width > 1:
                Inset = min(Inset, max(0, int((Size.width - 2) / 2)))
            if Size is not None and Size.height > 1:
                Inset = min(Inset, max(0, int((Size.height - max(8, int(Line_Height))) / 2)))
            return max(0, int(Inset))
        except Exception:
            return max(0, int(self._Number(self._Padding)))

    def _Image_Source_Key_Value(self):
        try:
            Value = self._Path
            if PIL_Image is not None and isinstance(Value, PIL_Image.Image):
                return f'pil:{id(Value)}:{Value.size}:{Value.mode}'
            if isinstance(Value, (bytes, bytearray, memoryview)):
                Data = bytes(Value)
                return f'bytes:{len(Data)}:{hash(Data[:64])}'
            return str(Value)
        except Exception:
            return str(id(self._Path))

    def _Open_Image_Copy(self):
        try:
            if PIL_Image is None:
                return None
            Value = self._Path
            if Value in [False, None, '']:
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
                    if Array.shape[2] == 3:
                        return PIL_Image.fromarray(Array[:, :, ::-1]).copy()
                    if Array.shape[2] == 4:
                        return PIL_Image.fromarray(Array[:, :, [2, 1, 0, 3]]).copy()
                    return PIL_Image.fromarray(Array).copy()
            if isinstance(Value, bytes):
                with PIL_Image.open(io.BytesIO(Value)) as Image_Value:
                    return Image_Value.copy()
            if isinstance(Value, str):
                if Value.startswith('data:') and ',' in Value:
                    Header, Encoded = Value.split(',', 1)
                    if ';base64' in Header:
                        Data = base64.b64decode(Encoded)
                    else:
                        Data = urllib.parse.unquote_to_bytes(Encoded)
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

    def _Image_Limit_Size(self, Size):
        try:
            Box = self._Current_Box()
            Width = int(Size.width if Size.width > 1 else Box['Width'])
            Height = int(Size.height if Size.height > 1 else Box['Height'])
            Inset = self._Inner_Inset(UI.Size(Width, Height)) * 2
            Available_Width = max(1, Width - Inset)
            Available_Height = max(1, Height - Inset)
            Mode = self._Compound_Mode()
            if Mode in ['left', 'right']:
                Available_Width = max(1, min(Available_Width, Available_Height))
            elif Mode in ['top', 'bottom']:
                Available_Height = max(1, min(Available_Height, int(Available_Height * 0.55)))
            return Available_Width, Available_Height
        except Exception:
            return 64, 64

    def _Image_Size(self, Image, Size):
        try:
            Source_Width, Source_Height = Image.size
            Limit_Width, Limit_Height = self._Image_Limit_Size(Size)
            Width = self._Number(self._Image_Width) if self._Image_Width not in [None, False, ''] else None
            Height = self._Number(self._Image_Height) if self._Image_Height not in [None, False, ''] else None
            if Width is None and Height is None:
                Width = min(float(Source_Width), float(Limit_Width))
                Height = min(float(Source_Height), float(Limit_Height))
            elif Width is None and Height is not None:
                Width = Height * float(Source_Width) / max(1, float(Source_Height))
            elif Height is None and Width is not None:
                Height = Width * float(Source_Height) / max(1, float(Source_Width))
            if self._Aspect_Ratio:
                if self._Image_Width not in [None, False, ''] and self._Image_Height not in [None, False, '']:
                    Box_Width = max(1.0, float(Width))
                    Box_Height = max(1.0, float(Height))
                    Source_Ratio = float(Source_Width) / max(1.0, float(Source_Height))
                    Box_Ratio = Box_Width / Box_Height
                    if Box_Ratio > Source_Ratio:
                        Width = Box_Height * Source_Ratio
                    else:
                        Height = Box_Width / Source_Ratio
                Scale = min(float(Limit_Width) / max(1.0, float(Width)), float(Limit_Height) / max(1.0, float(Height)), 1.0)
                Width = max(1, int(round(float(Width) * Scale)))
                Height = max(1, int(round(float(Height) * Scale)))
            else:
                Width = max(1, int(round(min(float(Width), float(Limit_Width)))))
                Height = max(1, int(round(min(float(Height), float(Limit_Height)))))
            return int(Width), int(Height)
        except Exception:
            return 32, 32

    def _PIL_Color(self, Value, Default='#000000'):
        try:
            Color = _Color(Value, Default)
            return Color.GetAsString(UI.C2S_HTML_SYNTAX)
        except Exception:
            return Default

    def _Foreground_Image(self, Image, Foreground=None):
        try:
            if Foreground in [None, False, '']:
                return Image
            Image = Image.convert('RGBA')
            Alpha = Image.getchannel('A')
            Result = PIL_Image.new('RGBA', Image.size, self._PIL_Color(Foreground, '#000000'))
            Result.putalpha(Alpha)
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Foreground_Image -> {E}')
            return Image

    def _Prepare_Image(self, Size, Foreground=None):
        try:
            if PIL_Image is None or self._Path in [False, None, '']:
                self._Bitmap = None
                self._Rendered_Image_Width = 0
                self._Rendered_Image_Height = 0
                return None
            Key = self._Image_Source_Key_Value()
            if self._Image_Source is None or self._Image_Source_Key != Key:
                self._Image_Source = self._Open_Image_Copy()
                self._Image_Source_Key = Key
            if self._Image_Source is None:
                self._Bitmap = None
                self._Rendered_Image_Width = 0
                self._Rendered_Image_Height = 0
                return None
            Image = self._Image_Source.copy()
            if Image.mode not in ['RGB', 'RGBA']:
                Image = Image.convert('RGBA')
            Image = self._Foreground_Image(Image, Foreground)
            if not bool(self._Transparent) and Image.mode == 'RGBA':
                Background = PIL_Image.new('RGBA', Image.size, self._PIL_Color(self._Get_Background(), '#ffffff'))
                Background.alpha_composite(Image)
                Image = Background.convert('RGB')
            if self._Rotate not in [0, 0.0, '0', '0px', None, False, '']:
                Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
                Image = Image.rotate(float(self._Number(self._Rotate)), expand=True, resample=Resampling.BICUBIC)
            Width, Height = self._Image_Size(Image, Size)
            self._Rendered_Image_Width = int(Width)
            self._Rendered_Image_Height = int(Height)
            Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
            return _PIL_Alpha_Safe_Resize(Image, (Width, Height), Resampling.LANCZOS)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Prepare_Image -> {E}')
            self._Bitmap = None
            self._Rendered_Image_Width = 0
            self._Rendered_Image_Height = 0
            return None

    def _Bitmap_From_Image(self, Image):
        try:
            if Image is None:
                return None
            return _PIL_To_Surface_Bitmap(Image)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Bitmap_From_Image -> {E}')
            return None

    def _Rendered_Bitmap(self, Size, Foreground):
        # Reuse one prepared icon while its decoded source and display settings match.
        Source = self._Path
        Cacheable = isinstance(Source, bytes) or (isinstance(Source, str) and Source.startswith('data:')) or (PIL_Image is not None and isinstance(Source, PIL_Image.Image))
        if not Cacheable:
            self._Render_Cache_Key = None
            self._Render_Cache_Bitmap = None
            return self._Bitmap_From_Image(self._Prepare_Image(Size, Foreground))
        Source_Key = self._Image_Source_Key_Value()
        Background = self._Get_Background() if not bool(self._Transparent) else None
        Settings = (Source_Key, self._Image_Limit_Size(Size), str(self._Image_Width), str(self._Image_Height), str(self._Rotate), bool(self._Transparent), bool(self._Aspect_Ratio), str(Foreground), str(Background))
        Key = (id(self._Image_Source), Settings)
        if self._Image_Source is not None and Key == self._Render_Cache_Key:
            return self._Render_Cache_Bitmap
        Bitmap = self._Bitmap_From_Image(self._Prepare_Image(Size, Foreground))
        self._Render_Cache_Key = (id(self._Image_Source), Settings) if Bitmap is not None else None
        self._Render_Cache_Bitmap = Bitmap
        return Bitmap

    def _Minimum_Wrap_Length(self):
        try:
            Font_Size = self._GUI.Font_Size_Value(self._Font_Size)
            return max(90, int(round(float(Font_Size) * 7)))
        except Exception:
            return 90

    def _Break_Word(self, DC, Word, Width):
        try:
            Return = []
            Current = ''
            for Char in Word:
                Test = Current + Char
                if Current and DC.GetTextExtent(Test)[0] > Width:
                    Return.append(Current)
                    Current = Char
                else:
                    Current = Test
            if Current:
                Return.append(Current)
            return Return or [Word]
        except Exception:
            return [Word]

    def _Wrap_Line(self, DC, Line, Width):
        try:
            if Width <= 0 or DC.GetTextExtent(Line)[0] <= Width:
                return [Line]
            Words = Line.split(' ')
            Lines = []
            Current = ''
            for Word in Words:
                Pieces = self._Break_Word(DC, Word, Width)
                for Piece in Pieces:
                    Test = Piece if Current == '' else Current + ' ' + Piece
                    if Current and DC.GetTextExtent(Test)[0] > Width:
                        Lines.append(Current)
                        Current = Piece
                    else:
                        Current = Test
            if Current or not Lines:
                Lines.append(Current)
            return Lines
        except Exception:
            return [Line]

    def _Wrap_Text(self, DC, Text, Width):
        try:
            Lines = []
            for Line in str(Text).split('\n'):
                Lines.extend(self._Wrap_Line(DC, Line, Width))
            return Lines
        except Exception:
            return str(Text).split('\n')

    def _Measure_Lines(self, DC, Lines):
        try:
            if not Lines:
                return [], 0, 0, 0
            Extents = [DC.GetTextExtent(Line) for Line in Lines]
            Width = max([Item[0] for Item in Extents] + [0])
            Line_Height = max([DC.GetTextExtent('Ag')[1]] + [Item[1] for Item in Extents] + [1])
            Height = Line_Height * len(Lines)
            return Extents, Width, Height, Line_Height
        except Exception:
            return [], 0, 0, 1

    def _Draw_Text(self, DC, Lines, Extents, X, Y, Width, Line_Height, Justify):
        try:
            for Index, Line in enumerate(Lines):
                Line_Width = Extents[Index][0] if Index < len(Extents) else DC.GetTextExtent(Line)[0]
                if Justify == 'right':
                    Line_X = X + max(0, Width - Line_Width)
                elif Justify == 'center':
                    Line_X = X + max(0, int((Width - Line_Width) / 2))
                else:
                    Line_X = X
                DC.DrawText(Line, int(Line_X), int(Y + Index * Line_Height))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Text -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            Gap = int(self._Number(self._Gap))
            Text = _Text(self._Value)
            Font = _Font(self._Font_Size, self._Font_Weight, self._Font_Family)
            DC.SetFont(Font)
            Foreground = self._Get_Foreground()
            DC.SetTextForeground(_Color(Foreground, '#000000'))
            Base_Line_Height = max(1, DC.GetTextExtent('Ag')[1])
            Inset = self._Inner_Inset(Size, Base_Line_Height)
            Content_Left = Inset
            Content_Top = Inset
            Content_Width = max(1, Size.width - Inset * 2)
            Content_Height = max(1, Size.height - Inset * 2)
            Bitmap = self._Rendered_Bitmap(Size, Foreground)
            Image_Width = Bitmap.GetWidth() if Bitmap is not None else 0
            Image_Height = Bitmap.GetHeight() if Bitmap is not None else 0
            Mode = self._Compound_Mode()
            if Mode == 'none' and Bitmap is not None:
                Text = ''
            Wrap_Width = Content_Width
            if Mode in ['left', 'right'] and Image_Width and Text:
                Wrap_Width = max(1, Content_Width - Image_Width - Gap)
            if Wrap_Width < self._Minimum_Wrap_Length():
                Wrap_Width = 0
            Lines = self._Wrap_Text(DC, Text, Wrap_Width) if Text not in ['', None, False] else []
            Extents, Text_Width, Text_Height, Line_Height = self._Measure_Lines(DC, Lines)
            if Mode in ['left', 'right']:
                Content_Width = Image_Width + (Gap if Image_Width and Text_Width else 0) + Text_Width
                Content_Height = max(Image_Height, Text_Height)
            elif Mode in ['top', 'bottom']:
                Content_Width = max(Image_Width, Text_Width)
                Content_Height = Image_Height + (Gap if Image_Height and Text_Height else 0) + Text_Height
            else:
                Content_Width = max(Image_Width, Text_Width)
                Content_Height = max(Image_Height, Text_Height)
            Anchor, Justify = self._Align_Values()
            if Anchor in ['w', 'nw', 'sw']:
                X = Content_Left
            elif Anchor in ['e', 'ne', 'se']:
                X = Content_Left + max(0, int((Size.width - Inset * 2) - Content_Width))
            else:
                X = Content_Left + max(0, int(((Size.width - Inset * 2) - Content_Width) / 2))
            if Anchor in ['n', 'nw', 'ne']:
                Y = Content_Top
            elif Anchor in ['s', 'sw', 'se']:
                Y = Content_Top + max(0, int((Size.height - Inset * 2) - Content_Height))
            else:
                Y = Content_Top + max(0, int(((Size.height - Inset * 2) - Content_Height) / 2))
            Image_X = X
            Image_Y = Y
            Text_X = X
            Text_Y = Y
            if Mode == 'left':
                Image_Y = Y + int((Content_Height - Image_Height) / 2)
                Text_X = X + Image_Width + (Gap if Image_Width else 0)
                Text_Y = Y + int((Content_Height - Text_Height) / 2)
            elif Mode == 'right':
                Text_Y = Y + int((Content_Height - Text_Height) / 2)
                Image_X = X + Text_Width + (Gap if Text_Width else 0)
                Image_Y = Y + int((Content_Height - Image_Height) / 2)
            elif Mode == 'top':
                Image_X = X + int((Content_Width - Image_Width) / 2)
                Text_X = X + int((Content_Width - Text_Width) / 2)
                Text_Y = Y + Image_Height + (Gap if Image_Height else 0)
            elif Mode == 'bottom':
                Text_X = X + int((Content_Width - Text_Width) / 2)
                Image_X = X + int((Content_Width - Image_Width) / 2)
                Image_Y = Y + Text_Height + (Gap if Text_Height else 0)
            else:
                Image_X = X + int((Content_Width - Image_Width) / 2)
                Image_Y = Y + int((Content_Height - Image_Height) / 2)
                Text_X = X + int((Content_Width - Text_Width) / 2)
                Text_Y = Y + int((Content_Height - Text_Height) / 2)
            if Bitmap is not None:
                DC.DrawBitmap(Bitmap, Image_X, Image_Y, True)
                self._Bitmap = Bitmap
            if Lines:
                self._Draw_Text(DC, Lines, Extents, Text_X, Text_Y, Text_Width, Line_Height, Justify)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Apply_Value(self):
        try:
            if self._Widget_Alive():
                self._Widget.Refresh(False)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def Clear(self):
        try:
            self._Render_Cache_Key = None
            self._Render_Cache_Bitmap = None
            self._Path = False
            self._Value = ''
            self._Bitmap = None
            self._Image_Source = None
            self._Image_Source_Key = None
            self._Rendered_Image_Width = 0
            self._Rendered_Image_Height = 0
            self._Apply()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')

    def Get(self):
        try:
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value='', Path=''):
        try:
            Changed = Value != self._Value or (Path not in ['', None, False] and Path != self._Path)
            self._Value = '' if Value is None else str(Value)
            if Path not in ['', None, False]:
                self._Path = Path
                self._Bitmap = None
                self._Image_Source = None
                self._Image_Source_Key = None
                self._Render_Cache_Key = None
                self._Render_Cache_Bitmap = None
            self._Apply()
            if Changed and self._On_Change:
                self._On_Change()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Path(self, Value=None):
        try:
            if Value is not None:
                self._Path = Value
                self._Bitmap = None
                self._Image_Source = None
                self._Image_Source_Key = None
                self._Render_Cache_Key = None
                self._Render_Cache_Bitmap = None
                self._Apply()
            return self._Path
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Path -> {E}')

    def Compound(self, Value=None):
        try:
            if Value is not None:
                self._Compound = Value
                self._Apply()
            return self._Compound
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Compound -> {E}')

    def Align(self, Value=None):
        try:
            if Value is not None:
                self._Align = Value
                self._Apply()
            return self._Align
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Align -> {E}')

    def Config(self, **Input):
        try:
            Input = self._Tooltip_Config(Input)
            if not Input:
                return self
            Run = False
            Name_Changed = False
            Image_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    if str(Input[Each]).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Input[Each] = False
                        else:
                            Input[Each] = '#000000'
                    if Each in ['Path', 'Rotate', 'Transparent']:
                        Image_Changed = True
                    setattr(self, '_' + Each, Input[Each])
                    Run = True
            if Image_Changed:
                self._Bitmap = None
                self._Image_Source = None
                self._Image_Source_Key = None
                self._Render_Cache_Key = None
                self._Render_Cache_Bitmap = None
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
                if self._On_Change:
                    self._On_Change()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
