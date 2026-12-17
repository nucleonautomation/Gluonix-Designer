import base64
import io
import math
import os
import urllib.parse
from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Color_Text, PIL_Image, _PIL_Alpha_Safe_Resize, _PIL_To_Surface_Bitmap
from .X_Image_Frame import _Image_Frame, _Frame_Source
from .X_Tooltip import _Tooltip_Default, _Tooltip_Widget

class Image(_Image_Frame, _Tooltip_Widget, Base_Widget):

    _Config_Default = {
        **_Tooltip_Default,
        'Name': False,
        'Background': False,
        'Foreground': False,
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
        'Path': False,
        'Path_Initial': False,
        'Transparent': True,
        'Rotate': 0,
        'Aspect_Ratio': True,
        'Align': 'center',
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

    def __init__(self, Main, *args, **kwargs):
        super().__init__(Main, *args, **kwargs)
        self._Image_Object = None
        self._Image_Raw = None
        self._Bitmap = None
        self._Render_Cache_Key = None
        self._Render_Cache = None
        self._Angle = 0
        self._Is_Gif = False
        self._Gif_Frames = []
        self._Gif_Durations = []
        self._Gif_Loop = 1
        self._Gif_Index = 0
        self._Gif_Running = False
        self._Gif_After = None
        self._Image_Source_Key = None
        self._Display_Offset_X = 0.0
        self._Display_Offset_Y = 0.0
        self._Display_Width = 1.0
        self._Display_Height = 1.0
        self._Fit_Scale_X = 1.0
        self._Fit_Scale_Y = 1.0
        self._Fit_Scale = 1.0
        self._Rendered_Source_Width = 1.0
        self._Rendered_Source_Height = 1.0
        self._Frame_Init()

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
        Widget.Bind(UI.EVT_WINDOW_DESTROY, self._Frame_Destroy)
        return Widget

    def _Number(self, Value, Default=0):
        try:
            if Value is None or Value is False:
                return Default
            Text = str(Value).strip()
            if Text.endswith('px'):
                Text = Text[:-2]
            if Text.endswith('%'):
                Text = Text[:-1]
            return float(Text)
        except Exception:
            return Default

    def _Empty_Path(self, Value):
        try:
            if Value is None or Value is False:
                return True
            if isinstance(Value, str) and Value == '':
                return True
            return False
        except Exception:
            return False

    def _Get_Foreground(self):
        try:
            if self._Foreground in [None, False, '']:
                return False
            return _Color_Text(self._Foreground, '#000000')
        except Exception:
            return False

    def _Transparent_Enabled(self):
        try:
            if isinstance(self._Transparent, str):
                return self._Transparent.strip().lower() not in ['false', '0', 'no', 'off', 'none', '']
            return bool(self._Transparent)
        except Exception:
            return False

    def _Reset_Gif(self):
        try:
            self._Is_Gif = False
            self._Gif_Frames = []
            self._Gif_Durations = []
            self._Gif_Loop = 1
            self._Gif_Index = 0
            self._Gif_Running = False
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Reset_Gif -> {E}')
            return False

    def _Normalize_Image(self, Image_Object):
        try:
            if Image_Object is None:
                return None
            if self._Transparent_Enabled():
                if Image_Object.mode == 'P' and 'transparency' in getattr(Image_Object, 'info', {}):
                    return Image_Object.convert('RGBA')
                return Image_Object.copy()
            Has_Transparency = Image_Object.mode in ['RGBA', 'LA'] or 'transparency' in getattr(Image_Object, 'info', {})
            if Has_Transparency:
                Image_RGBA = Image_Object.convert('RGBA')
                Background = PIL_Image.new('RGBA', Image_RGBA.size, self._Get_Background())
                Background.alpha_composite(Image_RGBA)
                return Background.convert('RGB')
            if Image_Object.mode == 'RGB':
                return Image_Object.copy()
            return Image_Object.convert('RGB')
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Normalize_Image -> {E}')
            return Image_Object

    def _Extract_Image_Copy(self, Image_Source):
        try:
            if getattr(Image_Source, 'is_animated', False):
                self._Is_Gif = True
                try:
                    self._Gif_Loop = int(getattr(Image_Source, 'info', {}).get('loop', 1))
                except Exception:
                    self._Gif_Loop = 1
                Frame_Count = getattr(Image_Source, 'n_frames', 0) or 0
                Frame_Index = 0
                while True:
                    try:
                        Image_Source.seek(Frame_Index)
                        Frame_Image = self._Normalize_Image(Image_Source.convert('RGBA'))
                        Duration = int(getattr(Image_Source, 'info', {}).get('duration', 100))
                        self._Gif_Frames.append(Frame_Image)
                        self._Gif_Durations.append(max(1, Duration))
                        Frame_Index += 1
                        if Frame_Count and Frame_Index >= Frame_Count:
                            break
                    except EOFError:
                        break
                if self._Gif_Frames:
                    return self._Gif_Frames[0].copy()
                self._Is_Gif = False
            return self._Normalize_Image(Image_Source)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Extract_Image_Copy -> {E}')
            return None

    def _Open_Image_Copy(self):
        try:
            if PIL_Image is None:
                return None
            self._Reset_Gif()
            Value = self._Path
            if self._Empty_Path(Value):
                return None
            if isinstance(Value, os.PathLike):
                Value = os.fspath(Value)
            if isinstance(Value, PIL_Image.Image):
                return self._Extract_Image_Copy(Value)
            if isinstance(Value, (bytes, bytearray, memoryview)):
                with PIL_Image.open(io.BytesIO(bytes(Value))) as Image_Source:
                    return self._Extract_Image_Copy(Image_Source)
            Module_Name = getattr(type(Value), '__module__', '')
            if Module_Name.startswith('numpy'):
                Array = Value
                if getattr(Array, 'ndim', 0) == 2:
                    return self._Normalize_Image(PIL_Image.fromarray(Array))
                if getattr(Array, 'ndim', 0) == 3:
                    if Array.shape[2] == 3:
                        return self._Normalize_Image(PIL_Image.fromarray(Array[:, :, ::-1]))
                    if Array.shape[2] == 4:
                        return self._Normalize_Image(PIL_Image.fromarray(Array[:, :, [2, 1, 0, 3]]))
                    return self._Normalize_Image(PIL_Image.fromarray(Array))
            if isinstance(Value, str):
                if Value.startswith('data:') and ',' in Value:
                    Header, Encoded = Value.split(',', 1)
                    Data = base64.b64decode(Encoded) if ';base64' in Header else urllib.parse.unquote_to_bytes(Encoded)
                    with PIL_Image.open(io.BytesIO(Data)) as Image_Source:
                        return self._Extract_Image_Copy(Image_Source)
                Parsed = urllib.parse.urlparse(Value)
                if Parsed.scheme == 'file':
                    Local_Path = urllib.parse.unquote(Parsed.path or '')
                    if os.name == 'nt' and Local_Path.startswith('/'):
                        Local_Path = Local_Path[1:]
                    if os.path.exists(Local_Path):
                        with PIL_Image.open(Local_Path) as Image_Source:
                            return self._Extract_Image_Copy(Image_Source)
                Value = self._GUI._Asset_Path(Value)
                if os.path.exists(Value):
                    with PIL_Image.open(Value) as Image_Source:
                        return self._Extract_Image_Copy(Image_Source)
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Open_Image_Copy -> {E}')
            return None

    def _Foreground_Image(self, Image_Object):
        try:
            Foreground = self._Get_Foreground()
            if Foreground in [None, False, '']:
                return Image_Object
            Image_Object = Image_Object.convert('RGBA')
            Alpha = Image_Object.getchannel('A')
            Result = PIL_Image.new('RGBA', Image_Object.size, Foreground)
            Result.putalpha(Alpha)
            if self._Transparent_Enabled():
                return Result
            Background = PIL_Image.new('RGBA', Result.size, self._Get_Background())
            Background.alpha_composite(Result)
            return Background.convert('RGB')
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Foreground_Image -> {E}')
            return Image_Object

    def _Align_Ratio(self):
        try:
            Value = str(self._Align).strip().lower().replace('_', '-').replace(' ', '-')
            Map = {'center':(0.5,0.5),'c':(0.5,0.5),'middle':(0.5,0.5),'top':(0.5,0.0),'n':(0.5,0.0),'north':(0.5,0.0),'bottom':(0.5,1.0),'s':(0.5,1.0),'south':(0.5,1.0),'left':(0.0,0.5),'w':(0.0,0.5),'west':(0.0,0.5),'right':(1.0,0.5),'e':(1.0,0.5),'east':(1.0,0.5),'top-left':(0.0,0.0),'nw':(0.0,0.0),'north-west':(0.0,0.0),'top-right':(1.0,0.0),'ne':(1.0,0.0),'north-east':(1.0,0.0),'bottom-left':(0.0,1.0),'sw':(0.0,1.0),'south-west':(0.0,1.0),'bottom-right':(1.0,1.0),'se':(1.0,1.0),'south-east':(1.0,1.0)}
            return Map.get(Value, (0.5, 0.5))
        except Exception:
            return (0.5, 0.5)

    def _Align_Anchor(self):
        try:
            Value = str(self._Align).strip().lower().replace('_', '-').replace(' ', '-')
            Map = {'center':'center','c':'center','middle':'center','top':'n','n':'n','north':'n','bottom':'s','s':'s','south':'s','left':'w','w':'w','west':'w','right':'e','e':'e','east':'e','top-left':'nw','nw':'nw','north-west':'nw','top-right':'ne','ne':'ne','north-east':'ne','bottom-left':'sw','sw':'sw','south-west':'sw','bottom-right':'se','se':'se','south-east':'se'}
            return Map.get(Value, 'center')
        except Exception:
            return 'center'

    def _Inner_Inset(self, Size=None):
        try:
            Border = int(self._Number(self._Border_Size))
            Pad = int(self._Number(self._Padding))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(math.ceil(Radius * (1 - (2 ** -0.5)))) if Radius > 0 else 0
            Inset = max(0, Border + Pad + Corner)
            if Size is not None:
                if Size.width > 1:
                    Inset = min(Inset, max(0, int((Size.width - 2) / 2)))
                if Size.height > 1:
                    Inset = min(Inset, max(0, int((Size.height - 2) / 2)))
            return max(0, int(Inset))
        except Exception:
            return 0

    def _Get_Display_Box(self, Canvas_Width, Canvas_Height, Image_Width, Image_Height):
        try:
            Canvas_Width = max(1, float(Canvas_Width))
            Canvas_Height = max(1, float(Canvas_Height))
            Image_Width = max(1, float(Image_Width))
            Image_Height = max(1, float(Image_Height))
            if self._Aspect_Ratio:
                Scale = min(Canvas_Width / Image_Width, Canvas_Height / Image_Height)
                Render_Width = Image_Width * Scale
                Render_Height = Image_Height * Scale
            else:
                Scale = 1.0
                Render_Width = Canvas_Width
                Render_Height = Canvas_Height
            Align_X, Align_Y = self._Align_Ratio()
            X = (Canvas_Width - Render_Width) * Align_X
            Y = (Canvas_Height - Render_Height) * Align_Y
            return X, Y, Render_Width, Render_Height, Scale
        except Exception:
            return 0, 0, Canvas_Width, Canvas_Height, 1.0

    def _Prepare_Image(self):
        try:
            self._Render_Cache_Key = None
            self._Render_Cache = None
            if isinstance(self._Path, _Frame_Source):
                self._Frame_Source = self._Path
                self._Frame_Request()
                if self._Widget is not None:
                    self._Widget.Refresh(False)
                return True
            self._Frame_Cancel(True)
            self.Stop(False)
            Image_Object = self._Open_Image_Copy()
            self._Image_Object = Image_Object
            self._Image_Raw = Image_Object.copy() if Image_Object is not None else None
            if self._Widget is not None:
                self._Widget.Refresh()
            if self._Display:
                self.Run()
            return Image_Object is not None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Prepare_Image -> {E}')
            return False

    def _Bitmap_From_Image(self, Image_Object):
        try:
            if Image_Object is None:
                return None
            return _PIL_To_Surface_Bitmap(Image_Object)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Bitmap_From_Image -> {E}')
            return None

    def _Source_For_Draw(self):
        try:
            if self._Image_Object is None and not self._Empty_Path(self._Path):
                self._Prepare_Image()
            if self._Image_Object is None:
                return None
            Image_Object = self._Image_Object.copy()
            Image_Object = self._Foreground_Image(Image_Object)
            Angle = float(self._Rotate or 0) + float(self._Angle or 0)
            if Angle != 0:
                Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
                Image_Object = Image_Object.rotate(-Angle, expand=True, resample=Resampling.BICUBIC)
            return Image_Object
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Source_For_Draw -> {E}')
            return None

    def _Draw_No_Image(self, DC, Size):
        try:
            Text = 'No Image'
            Font = UI.Font(14, UI.FONTFAMILY_DEFAULT, UI.FONTSTYLE_NORMAL, UI.FONTWEIGHT_BOLD, False, 'Helvetica')
            DC.SetFont(Font)
            DC.SetTextForeground(_Color('#64748b', '#64748b'))
            Width, Height = DC.GetTextExtent(Text)
            DC.DrawText(Text, max(0, int((Size.width - Width) / 2)), max(0, int((Size.height - Height) / 2)))
            return True
        except Exception:
            return False

    def _Rendered_Bitmap(self, Canvas_Width, Canvas_Height):
        # Cache only the current still image; GIF and frame updates keep their existing paths.
        Key = (id(self._Image_Object), Canvas_Width, Canvas_Height, str(self._Get_Foreground()), str(self._Get_Background()), self._Transparent_Enabled(), str(self._Rotate), str(self._Angle), bool(self._Aspect_Ratio))
        if not self._Is_Gif and self._Image_Object is not None and Key == self._Render_Cache_Key:
            return self._Render_Cache
        Image_Object = self._Source_For_Draw()
        if Image_Object is None:
            self._Render_Cache_Key = None
            self._Render_Cache = None
            return None
        Source_Width, Source_Height = Image_Object.size
        X, Y, Width, Height, Scale = self._Get_Display_Box(Canvas_Width, Canvas_Height, Source_Width, Source_Height)
        Width, Height = max(1, int(round(Width))), max(1, int(round(Height)))
        Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
        Image_Object = _PIL_Alpha_Safe_Resize(Image_Object, (Width, Height), Resampling.LANCZOS)
        Bitmap = self._Bitmap_From_Image(Image_Object)
        Result = (Bitmap, float(Source_Width), float(Source_Height)) if Bitmap is not None else None
        self._Render_Cache_Key = Key if Result is not None and not self._Is_Gif else None
        self._Render_Cache = Result if self._Render_Cache_Key is not None else None
        return Result

    def _Draw_Content(self, DC, Size):
        try:
            if self._Frame_Source is not None:
                self._Render_Cache_Key = None
                self._Render_Cache = None
                return self._Frame_Draw(DC, Size)
            Inset = self._Inner_Inset(Size)
            Canvas_Width = max(1, int(Size.width) - Inset * 2)
            Canvas_Height = max(1, int(Size.height) - Inset * 2)
            Prepared = self._Rendered_Bitmap(Canvas_Width, Canvas_Height)
            if Prepared is None:
                self._Draw_No_Image(DC, Size)
                return False
            Bitmap, Source_Width, Source_Height = Prepared
            X, Y, Render_Width, Render_Height, Scale = self._Get_Display_Box(Canvas_Width, Canvas_Height, Source_Width, Source_Height)
            Render_Width = max(1, int(round(Render_Width)))
            Render_Height = max(1, int(round(Render_Height)))
            Draw_X = Inset + int(round(X))
            Draw_Y = Inset + int(round(Y))
            self._Display_Offset_X = float(Draw_X)
            self._Display_Offset_Y = float(Draw_Y)
            self._Display_Width = float(Render_Width)
            self._Display_Height = float(Render_Height)
            self._Fit_Scale_X = float(Render_Width) / max(1.0, Source_Width)
            self._Fit_Scale_Y = float(Render_Height) / max(1.0, Source_Height)
            self._Fit_Scale = min(self._Fit_Scale_X, self._Fit_Scale_Y)
            self._Rendered_Source_Width = Source_Width
            self._Rendered_Source_Height = Source_Height
            DC.DrawBitmap(Bitmap, Draw_X, Draw_Y, True)
            self._Bitmap = Bitmap
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Apply_Value(self):
        try:
            if self._Widget is not None:
                self._Widget.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Value -> {E}')
            return self

    def Create(self):
        try:
            super().Create()
            self._Prepare_Image()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Create -> {E}')
            return self

    def Delete(self):
        try:
            self._Render_Cache_Key = None
            self._Render_Cache = None
            self._Bitmap = None
            self._Frame_Cancel(True)
            self._Image_Object = self._Image_Raw = None
            if isinstance(self._Path, _Frame_Source):
                self._Path = False
            if isinstance(self._Path_Initial, _Frame_Source):
                self._Path_Initial = False
            self.Stop(False)
            return super().Delete()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Show(self):
        try:
            super().Show()
            self.Run()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show -> {E}')

    def Hide(self):
        try:
            self._Frame_Cancel()
            self.Stop(False)
            return super().Hide()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide -> {E}')

    def Run(self):
        try:
            if not self._Is_Gif or len(self._Gif_Frames) == 0:
                return False
            if self._Gif_Running:
                return True
            self._Gif_Running = True
            self._Gif_Index = max(0, min(int(self._Gif_Index), len(self._Gif_Frames) - 1))
            Loops = {'Value': 0}
            def Step():
                try:
                    if not self._Gif_Running:
                        return
                    if self._Widget is None:
                        self._Gif_Running = False
                        return
                    Frame = self._Gif_Frames[self._Gif_Index]
                    self._Image_Object = Frame.copy()
                    self._Image_Raw = Frame.copy()
                    self._Widget.Refresh()
                    Duration = self._Gif_Durations[self._Gif_Index] if self._Gif_Index < len(self._Gif_Durations) else 100
                    self._Gif_Index = (self._Gif_Index + 1) % len(self._Gif_Frames)
                    if self._Gif_Index == 0:
                        Loops['Value'] += 1
                        if self._Gif_Loop != 0 and Loops['Value'] >= self._Gif_Loop:
                            self._Gif_Running = False
                            return
                    self._Gif_After = UI.CallLater(max(1, int(Duration)), Step)
                except Exception as E:
                    self._Gif_Running = False
                    self._GUI.Error(f'{self._Type} -> Run.Step -> {E}')
            Step()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Run -> {E}')
            return False

    def Stop(self, Render=True):
        try:
            self._Gif_Running = False
            if self._Gif_After is not None:
                try:
                    self._Gif_After.Stop()
                except Exception:
                    pass
            self._Gif_After = None
            self._Gif_Index = 0
            if self._Is_Gif and len(self._Gif_Frames) > 0:
                self._Image_Object = self._Gif_Frames[0].copy()
                self._Image_Raw = self._Image_Object.copy()
                if Render and self._Widget is not None:
                    self._Widget.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Stop -> {E}')
            return False

    def Refresh(self):
        try:
            self.Stop(False)
            self._Prepare_Image()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')

    def Set(self, Path):
        try:
            self._Frame_Cancel(True)
            self.Stop(False)
            self._Path = Path
            if self._Empty_Path(self._Path_Initial):
                self._Path_Initial = Path
            if self._Initialized:
                self._Prepare_Image()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Initial(self):
        try:
            if not self._Empty_Path(self._Path_Initial):
                self.Set(self._Path_Initial)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Initial -> {E}')

    def Reset(self):
        try:
            self.Stop(False)
            self._Angle = 0
            if not self._Empty_Path(self._Path_Initial):
                self._Path = self._Path_Initial
            self._Prepare_Image()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Reset -> {E}')

    def Rotate(self, Angle=0):
        try:
            self._Angle = self._Angle + self._Number(Angle)
            if self._Widget is not None:
                self._Widget.Refresh()
            return self._Angle
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Rotate -> {E}')

    def Config(self, **Input):
        try:
            Input = self._Tooltip_Config(Input)
            if not Input:
                return self
            Run = False
            Name_Changed = False
            Rebuild = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    Value = Input[Each]
                    if str(Value).lower() in ['transparent', 'transparency'] and Each != 'Transparent':
                        if Each == 'Background':
                            Value = False
                        else:
                            Value = '#000000'
                    setattr(self, '_' + Each, Value)
                    Run = True
                    if Each in ['Path', 'Transparent']:
                        Rebuild = True
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                if Rebuild:
                    self._Prepare_Image()
                self._Apply()
                if self._On_Change:
                    self._On_Change()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
