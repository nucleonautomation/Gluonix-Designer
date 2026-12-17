import contextvars
import threading
import numpy as np
from .X_Platform import Toolkit as UI
from PIL import Image as PIL_Image
from .X_Base import _PIL_Alpha_Safe_Resize

class _Frame_Source:

    def __init__(self, Data, Color):
        self._Data = Data
        self._Color = Color

    @property
    def size(self):
        return (int(self._Data.shape[1]), int(self._Data.shape[0]))

    @property
    def width(self):
        return self.size[0]

    @property
    def height(self):
        return self.size[1]

    @property
    def mode(self):
        return 'L' if self._Data.ndim == 2 else 'RGBA' if self._Data.shape[2] == 4 else 'RGB'

    def _Array_RGB(self):
        if self._Color == 'BGR':
            return self._Data[:, :, ::-1]
        if self._Color == 'BGRA':
            return self._Data[:, :, [2, 1, 0, 3]]
        return self._Data

    def _PIL(self):
        return PIL_Image.fromarray(self._Array_RGB())

    def getpixel(self, XY):
        X, Y = map(int, XY)
        if X < 0:
            X += self.width
        if Y < 0:
            Y += self.height
        if not (0 <= X < self.width and 0 <= Y < self.height):
            raise IndexError('image index out of range')
        Value = self._Data[Y, X]
        if self._Data.ndim == 2:
            return int(Value)
        Value = tuple(map(int, Value))
        return Value[2::-1] + Value[3:] if self._Color in ['BGR', 'BGRA'] else Value

    def __getattr__(self, Name):
        return getattr(self._PIL(), Name)

def _Frame_Prepare(Context):
    # Prepare only the visible pixels; all Pillow/OpenCV work stays off the UI thread.
    Source = Context['Source']
    Dynamic = Context['Dynamic']
    Angle = Context['Angle']
    Foreground = Context['Foreground'] if not Dynamic else False
    Transparent = Context['Transparent']
    Quality = Context['Quality']
    Fast = Quality == 'Fast' and not Angle and not Foreground and Source.mode != 'RGBA'
    Image_Value = Source
    if not Fast:
        Image_Value = Source._PIL()
        if not Transparent:
            if Image_Value.mode in ['RGBA', 'LA']:
                Background = PIL_Image.new('RGBA', Image_Value.size, Context['Background'])
                Background.alpha_composite(Image_Value.convert('RGBA'))
                Image_Value = Background.convert('RGB')
            elif Image_Value.mode != 'RGB':
                Image_Value = Image_Value.convert('RGB')
        if Foreground:
            Alpha = Image_Value.convert('RGBA').getchannel('A')
            Image_Value = PIL_Image.new('RGBA', Image_Value.size, Foreground)
            Image_Value.putalpha(Alpha)
            if not Transparent:
                Background = PIL_Image.new('RGBA', Image_Value.size, Context['Background'])
                Background.alpha_composite(Image_Value)
                Image_Value = Background.convert('RGB')
        if Angle:
            Image_Value = Image_Value.rotate(-Angle, expand=True, resample=PIL_Image.Resampling.BICUBIC)
    Source_Width, Source_Height = Image_Value.size
    Width, Height = Context['Size']
    Inset = Context['Inset']
    Canvas_Width, Canvas_Height = max(1, Width - Inset * 2), max(1, Height - Inset * 2)
    if Dynamic:
        Scale = min(Canvas_Width / Source_Width, Canvas_Height / Source_Height) * Context['Zoom']
        Scale_X = Scale_Y = Scale
        Render_Width, Render_Height = Source_Width * Scale, Source_Height * Scale
        X = (Canvas_Width - Render_Width) / 2 + Context['Pan'][0] + Inset
        Y = (Canvas_Height - Render_Height) / 2 + Context['Pan'][1] + Inset
        Full = Render_Width <= Width and Render_Height <= Height
        Box = (0, 0, Source_Width, Source_Height) if Full else (max(0.0, -X / Scale), max(0.0, -Y / Scale), min(Source_Width, (Width - X) / Scale), min(Source_Height, (Height - Y) / Scale))
        Draw_X, Draw_Y = (X, Y) if Full else (max(0.0, X), max(0.0, Y))
        Draw_Width = max(1, int(round((Box[2] - Box[0]) * Scale)))
        Draw_Height = max(1, int(round((Box[3] - Box[1]) * Scale)))
    else:
        Scale = min(Canvas_Width / Source_Width, Canvas_Height / Source_Height)
        Render_Width = Source_Width * Scale if Context['Aspect'] else Canvas_Width
        Render_Height = Source_Height * Scale if Context['Aspect'] else Canvas_Height
        X = Inset + round((Canvas_Width - Render_Width) * Context['Align'][0])
        Y = Inset + round((Canvas_Height - Render_Height) * Context['Align'][1])
        Draw_X, Draw_Y = X, Y
        Draw_Width, Draw_Height = max(1, round(Render_Width)), max(1, round(Render_Height))
        Render_Width, Render_Height = Draw_Width, Draw_Height
        Scale_X, Scale_Y = Render_Width / Source_Width, Render_Height / Source_Height
        Box = (0, 0, Source_Width, Source_Height)
        Full = True
    Metrics = (float(X), float(Y), float(Render_Width), float(Render_Height), float(Scale_X), float(Scale_Y), min(Scale_X, Scale_Y), float(Source_Width), float(Source_Height), float(X), float(Y))
    if Box[2] <= Box[0] or Box[3] <= Box[1]:
        return {'Pixels':None, 'Metrics':Metrics, 'Draw':(0, 0), 'Full':Full, 'Quality':'Fast' if Fast else 'High'}
    Pixels = _Frame_Pixels(Source, Image_Value, Box, Draw_Width, Draw_Height, Fast, Dynamic)
    Preview = None
    if Dynamic and not Full and (not Context.get('Stream', False) or Context.get('Pan_Preview', False)):
        # Retain a bounded border around the viewport for immediate pan-only repaints.
        Margin = 256
        Preview_Box = (max(0.0, (-Margin - X) / Scale), max(0.0, (-Margin - Y) / Scale), min(Source_Width, (Width + Margin - X) / Scale), min(Source_Height, (Height + Margin - Y) / Scale))
        Preview_Width = max(1, int(round((Preview_Box[2] - Preview_Box[0]) * Scale)))
        Preview_Height = max(1, int(round((Preview_Box[3] - Preview_Box[1]) * Scale)))
        Preview_Pixels = _Frame_Pixels(Source, Image_Value, Preview_Box, Preview_Width, Preview_Height, Fast, Dynamic, Preview=True)
        Preview = {'Pixels':Preview_Pixels, 'Draw':(int(round(max(-Margin, X))), int(round(max(-Margin, Y))))}
    return {'Pixels':Pixels, 'Metrics':Metrics, 'Draw':(int(round(Draw_X)), int(round(Draw_Y))), 'Full':Full, 'Quality':'Fast' if Fast else 'High', 'Preview':Preview}

def _Frame_Pixels(Source, Image_Value, Box, Draw_Width, Draw_Height, Fast, Dynamic, Preview=False):
    # Keep the exact view unchanged; use the existing transient nearest-preview quality for pan.
    Source_Width, Source_Height = Image_Value.size
    if Preview and not Fast:
        return Image_Value.resize((Draw_Width, Draw_Height), PIL_Image.Resampling.NEAREST, box=Box)
    if Fast:
        import cv2
        if Box == (0, 0, Source_Width, Source_Height):
            Mode = cv2.INTER_AREA if Draw_Width <= Source_Width and Draw_Height <= Source_Height else cv2.INTER_LINEAR
            Array = cv2.resize(Source._Data, (Draw_Width, Draw_Height), interpolation=Mode)
        else:
            SX, SY = (Box[2] - Box[0]) / Draw_Width, (Box[3] - Box[1]) / Draw_Height
            Matrix = np.array([[SX, 0.0, Box[0] + SX / 2 - 0.5], [0.0, SY, Box[1] + SY / 2 - 0.5]], dtype=np.float64)
            Array = cv2.warpAffine(Source._Data, Matrix, (Draw_Width, Draw_Height), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        if Source._Color == 'BGR':
            Array = Array[:, :, ::-1]
        Pixels = PIL_Image.fromarray(Array)
    else:
        if Dynamic:
            Pixels = Image_Value.resize((Draw_Width, Draw_Height), PIL_Image.Resampling.LANCZOS, box=Box)
        else:
            Pixels = _PIL_Alpha_Safe_Resize(Image_Value, (Draw_Width, Draw_Height), PIL_Image.Resampling.LANCZOS)
    return Pixels

class _Image_Frame:

    def _Frame_Init(self):
        self._Frame_Source = None
        self._Frame_Generation = 0
        self._Frame_Cache = None
        self._Frame_Pending = None
        self._Frame_Running = False
        self._Frame_Lock = threading.Lock()
        self._Frame_Refine = None
        self._Frame_Quality = 'Auto'
        self._Frame_Run_Worker = None
        self._Frame_Run_UI = None
        self._Frame_Guard = None
        self._Frame_On_Ready = None
        self._Frame_Ready_Generation = None
        self._Frame_Ready_Source = None
        self._Frame_Active_Key = None
        self._Frame_Epoch = 0
        self._Frame_Stream = False
        self._Frame_Accepted_Generation = -1

    def _Frame_Cancel(self, Clear=False, Preserve_Stream=False):
        self._Frame_Generation += 1
        if not Preserve_Stream:
            self._Frame_Epoch += 1
        if self._Frame_Refine is not None:
            self._Frame_Refine.Stop()
        self._Frame_Refine = None
        with self._Frame_Lock:
            self._Frame_Pending = None
        if Clear:
            self._Frame_Source = None
            self._Frame_Cache = None
            self._Frame_Guard = None
            self._Frame_On_Ready = None
            self._Frame_Run_Worker = None
            self._Frame_Run_UI = None
            self._Frame_Ready_Source = None
        return True

    def _Frame_Destroy(self, Event):
        if Event.GetEventObject() is self._Widget:
            self._Frame_Cancel(True)
            self._Image_Object = self._Image_Raw = None
            if isinstance(self._Path, _Frame_Source):
                self._Path = False
        Event.Skip()

    def Set_Frame(self, Data, Copy=True, Color='RGB', Quality='Auto', Run_Worker=None, Run_UI=None, Guard=None, On_Ready=None, Stream=False):
        # Copy=False transfers an immutable detached frame; normal callers retain copy protection.
        Color = str(Color).upper()
        Quality = str(Quality).title()
        if not isinstance(Data, np.ndarray) or Data.dtype != np.uint8 or Data.ndim not in [2, 3] or 0 in Data.shape:
            raise ValueError('Data must be a nonempty uint8 mono, RGB, or RGBA array')
        Source_Data = Data
        if Data.ndim == 3 and Data.shape[2] == 1:
            Data = Data[:, :, 0]
        Channels = 1 if Data.ndim == 2 else int(Data.shape[2])
        if Channels not in [1, 3, 4] or (Channels == 1 and Data.ndim != 2):
            raise ValueError('Data must have two dimensions or three/four channels')
        if Color not in ['RGB', 'RGBA', 'BGR', 'BGRA', 'MONO'] or (Channels == 3 and Color not in ['RGB', 'BGR']) or (Channels == 4 and Color not in ['RGB', 'RGBA', 'BGRA']):
            raise ValueError('Color must match the frame channel order')
        if Quality not in ['Auto', 'Fast', 'High']:
            raise ValueError('Quality must be Auto, Fast, or High')
        if not isinstance(Stream, bool):
            raise ValueError('Stream must be True or False')
        if Run_Worker is not None and not callable(Run_Worker) or Run_UI is not None and not callable(Run_UI):
            raise ValueError('Run_Worker and Run_UI must be callable or None')
        if Guard is not None and not callable(Guard) or On_Ready is not None and not callable(On_Ready):
            raise ValueError('Guard and On_Ready must be callable or None')
        if not Copy and not Data.flags.c_contiguous:
            raise ValueError('Copy=False requires a contiguous detached array')
        Array = np.array(Data, copy=True, order='C') if Copy else Data
        Array.flags.writeable = False
        if not Copy:
            Source_Data.flags.writeable = False
        Source = self._Image_Object
        Reuse = not Copy and isinstance(Source, _Frame_Source) and Source._Color == Color and Source._Data.shape == Array.shape and Source._Data.strides == Array.strides and Source._Data.ctypes.data == Array.ctypes.data
        Continuous = Stream and self._Frame_Stream and isinstance(Source, _Frame_Source) and Source.size == (int(Array.shape[1]), int(Array.shape[0]))
        if not Continuous and getattr(self, '_Drag_Mode', '') != '':
            self._Handle_Editor_Capture_Lost()
        if not Continuous and hasattr(self, '_End_Pan_Preview'):
            self._Drag_Start = None
            self._End_Pan_Preview()
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self._Invalidate_Source_Cache()
            self._Invalidate_Background()
        self.Stop(False)
        self._Reset_Gif()
        self._Frame_Cancel(Preserve_Stream=not Reuse and Stream and self._Frame_Stream)
        if not Reuse:
            Source = _Frame_Source(Array, Color)
        self._Frame_Source = Source
        self._Path = Source
        self._Frame_Quality = Quality
        self._Frame_Stream = Stream
        self._Frame_Run_Worker = Run_Worker
        self._Frame_Run_UI = Run_UI
        self._Frame_Guard = Guard
        self._Frame_On_Ready = On_Ready
        if Reuse:
            self._Frame_Ready_Source = None
        if self._Widget is not None:
            Context = self._Frame_Context() if Reuse else None
            Cache = self._Frame_Cache
            if Context is not None and isinstance(Cache, dict) and Cache['View_Key'] == Context['View_Key'] and (Cache['Quality'] == 'High' or Quality != 'High'):
                self._Frame_Cache = dict(Cache, Key=Context['Key'], Epoch=Context['Epoch'], Guard=Context['Guard'], Generation=Context['Generation'], Stream=Context['Stream'])
                self._Frame_Accepted_Generation = Context['Generation']
                self._Frame_Metrics(Cache['Metrics'])
                self._Frame_Ready(Context, Cache['Quality'])
            else:
                self._Frame_Request()
        return self

    def _Frame_Context(self, Check_Guard=True):
        Widget = self._Widget
        if self._Frame_Source is None or Widget is None or not self._Display or not Widget.IsShownOnScreen():
            return None
        if Check_Guard and callable(self._Frame_Guard):
            try:
                if not self._Frame_Guard():
                    return None
            except Exception as E:
                self._GUI.Error(f'{self._Type} -> Set_Frame.Guard -> {E}')
                return None
        Size = Widget.GetClientSize()
        Dynamic = hasattr(self, '_Pan_Zoom')
        Zoom = max(float(self._Zoom_Min), min(float(self._Zoom_Max), float(self._Zoom))) if Dynamic and self._Pan_Zoom else 1.0
        Pan = (float(self._Pan_X), float(self._Pan_Y)) if Dynamic and self._Pan_Zoom else (0.0, 0.0)
        Context = {'Source':self._Frame_Source, 'Generation':self._Frame_Generation, 'Dynamic':Dynamic, 'Size':(int(Size.width), int(Size.height)), 'DPI':float(Widget.GetContentScaleFactor()), 'Inset':int(self._Number(self._Padding)) if Dynamic else self._Inner_Inset(Size), 'Zoom':Zoom, 'Pan':Pan, 'Angle':self._Number(self._Rotate, 0) + self._Number(self._Angle, 0), 'Foreground':self._Get_Foreground(), 'Background':self._Get_Background(), 'Transparent':self._Transparent_Enabled(), 'Aspect':bool(self._Aspect_Ratio), 'Align':self._Align_Ratio()}
        Context['View_Key'] = tuple((Key, str(Value)) for Key, Value in Context.items() if Key not in ['Source', 'Generation'])
        Context['Pan_Key'] = tuple(Item for Item in Context['View_Key'] if Item[0] != 'Pan')
        Context['Key'] = (self._Frame_Generation, Context['View_Key'])
        Context.update({'Epoch':self._Frame_Epoch, 'Stream':self._Frame_Stream, 'Guard':self._Frame_Guard, 'On_Ready':self._Frame_On_Ready, 'Run_Worker':self._Frame_Run_Worker, 'Run_UI':self._Frame_Run_UI, 'Policy':self._Frame_Quality, 'Pan_Preview':bool(getattr(self, '_Pan_Preview_Active', False))})
        return Context

    def _Frame_Valid(self, Context, Current):
        if Current is None or Context['Epoch'] != Current['Epoch'] or Context['View_Key'] != Current['View_Key'] or Context['Generation'] < self._Frame_Accepted_Generation:
            return False
        if not (Context['Stream'] and Current['Stream']) and Context['Key'] != Current['Key']:
            return False
        Guard = Context.get('Guard')
        if callable(Guard):
            try:
                return bool(Guard())
            except Exception as E:
                self._GUI.Error(f'{self._Type} -> Set_Frame.Guard -> {E}')
                return False
        return True

    def _Frame_Pan_Valid(self, Context, Current):
        if Current is None or not Current['Dynamic'] or Context.get('Pan_Key') != Current['Pan_Key']:
            return False
        # Only translation may differ; source ownership, guards and generations still apply.
        return self._Frame_Valid(dict(Context, Key=(Context['Generation'], Current['View_Key']), View_Key=Current['View_Key']), Current)

    def _Frame_Request(self, Quality=None):
        Context = self._Frame_Context()
        if Context is None:
            return False
        Context['Quality'] = Quality or ('High' if self._Frame_Quality == 'High' else 'Fast')
        Cache = self._Frame_Cache
        if isinstance(Cache, dict) and Cache['Key'] == Context['Key'] and (Cache['Quality'] == 'High' or Cache['Quality'] == Context['Quality']):
            return True
        Start = False
        with self._Frame_Lock:
            if self._Frame_Active_Key == (Context['Key'], Context['Quality']):
                return True
            Pending = self._Frame_Pending
            if Pending is None or Pending['Key'] != Context['Key'] or Pending['Quality'] != 'High':
                self._Frame_Pending = Context
            if not self._Frame_Running:
                self._Frame_Running = True
                Context = self._Frame_Pending
                self._Frame_Pending = None
                self._Frame_Active_Key = (Context['Key'], Context['Quality'])
                Start = True
        if Start:
            try:
                def Work():
                    self._Frame_Work(Context)
                if callable(Context['Run_Worker']):
                    if Context['Run_Worker'](Work) is False:
                        with self._Frame_Lock:
                            self._Frame_Running = False
                            self._Frame_Active_Key = None
                            self._Frame_Pending = None
                        return False
                else:
                    threading.Thread(target=contextvars.copy_context().run,args=(Work,), daemon=True, name='Native_Image_Frame').start()
            except Exception as E:
                with self._Frame_Lock:
                    self._Frame_Running = False
                    self._Frame_Active_Key = None
                    self._Frame_Pending = None
                self._GUI.Error(f'{self._Type} -> Set_Frame.Run_Worker -> {E}')
                return False
        return True

    def _Frame_Work(self, Context):
        try:
            Obsolete = Context['Epoch'] != self._Frame_Epoch or (not Context['Stream'] and Context['Generation'] != self._Frame_Generation)
            Result = None if Obsolete else _Frame_Prepare(Context)
            Error = None
        except Exception as E:
            Result, Error = None, str(E)
        def Apply():
            try:
                self._Frame_Apply(Context, Result, Error)
            finally:
                with self._Frame_Lock:
                    self._Frame_Running = False
                    self._Frame_Active_Key = None
                    Pending = self._Frame_Pending
                    self._Frame_Pending = None
                if Pending is not None:
                    self._Frame_Request(Pending['Quality'])
        try:
            if callable(Context['Run_UI']):
                if Context['Run_UI'](Apply) is False:
                    with self._Frame_Lock:
                        self._Frame_Running = False
                        self._Frame_Active_Key = None
                        self._Frame_Pending = None
            else:
                UI.CallAfter(Apply)
        except Exception:
            with self._Frame_Lock:
                self._Frame_Running = False
                self._Frame_Active_Key = None
                self._Frame_Pending = None

    def _Frame_Apply(self, Context, Result, Error=None):
        Current = self._Frame_Context(False)
        if not self._Frame_Valid(Context, Current) and not (getattr(self, '_Pan_Preview_Active', False) and self._Frame_Pan_Valid(Context, Current)):
            return False
        if Error is not None:
            self._GUI.Error(f'{self._Type} -> Set_Frame -> {Error}')
            return False
        Cache = self._Frame_Cache
        Quality = Result.get('Quality', Context['Quality'])
        if isinstance(Cache, dict) and Cache['Key'] == Context['Key'] and Cache['Quality'] == 'High' and Quality != 'High':
            return False
        Bitmap = self._Bitmap_From_Image(Result['Pixels']) if Result['Pixels'] is not None else None
        Preview = Result.get('Preview')
        Preview = {'Bitmap':self._Bitmap_From_Image(Preview['Pixels']), 'Draw':Preview['Draw']} if isinstance(Preview, dict) else None
        self._Frame_Cache = dict(Result, Key=Context['Key'], View_Key=Context['View_Key'], Pan_Key=Context['Pan_Key'], Pan=Context['Pan'], Preview=Preview, Quality=Quality, Bitmap=Bitmap, Source_Size=Context['Source'].size, Epoch=Context['Epoch'], Guard=Context['Guard'], Generation=Context['Generation'], Stream=Context['Stream'])
        self._Frame_Cache.pop('Pixels', None)
        self._Image_Object = self._Image_Raw = Context['Source']
        self._Frame_Accepted_Generation = Context['Generation']
        Display = self._Frame_Pan_Display(Current, self._Frame_Cache) if Context['Key'] != Current['Key'] else None
        self._Frame_Metrics(Display['Metrics'] if Display is not None else Result['Metrics'])
        self._Bitmap = Bitmap
        return self._Frame_Ready(Context, Quality)

    def _Frame_Ready(self, Context, Quality):
        # Reused and newly prepared frames publish matching metadata before repainting.
        if self._Frame_Ready_Source is not Context['Source']:
            self._Frame_Ready_Generation = Context['Generation']
            self._Frame_Ready_Source = Context['Source']
            if callable(Context['On_Ready']):
                try:
                    Context['On_Ready'](self)
                except Exception as E:
                    self._GUI.Error(f'{self._Type} -> Set_Frame.On_Ready -> {E}')
        Current = self._Frame_Context(False)
        Pan_Active = bool(getattr(self, '_Pan_Preview_Active', False))
        if not self._Frame_Valid(Context, Current) and not (Pan_Active and self._Frame_Pan_Valid(Context, Current)):
            return True
        self._Widget.Refresh(False)
        if not Pan_Active and Context['Policy'] == 'Auto' and Quality == 'Fast' and Current['Key'] == Context['Key']:
            if self._Frame_Refine is not None:
                self._Frame_Refine.Stop()
            def Refine():
                self._Frame_Refine = None
                Current = self._Frame_Context()
                if Current is not None and Current['Key'] == Context['Key']:
                    self._Frame_Request('High')
            self._Frame_Refine = UI.CallLater(140, Refine)
        return True

    def _Frame_Metrics(self, Metrics):
        self._Display_Offset_X, self._Display_Offset_Y, self._Display_Width, self._Display_Height, self._Fit_Scale_X, self._Fit_Scale_Y, self._Fit_Scale, self._Rendered_Source_Width, self._Rendered_Source_Height, self._Image_Draw_X, self._Image_Draw_Y = Metrics

    def _Frame_Pan_Display(self, Context, Cache):
        if not isinstance(Cache, dict) or Cache['Bitmap'] is None or not self._Frame_Pan_Valid(Cache, Context):
            return None
        DX, DY = Context['Pan'][0] - Cache['Pan'][0], Context['Pan'][1] - Cache['Pan'][1]
        Metrics = list(Cache['Metrics'])
        for Index in [0, 9]:
            Metrics[Index] += DX
        for Index in [1, 10]:
            Metrics[Index] += DY
        Preview = Cache.get('Preview') if not Cache['Full'] else None
        Display = Preview if isinstance(Preview, dict) and Preview.get('Bitmap') is not None else Cache
        Bitmap = Display['Bitmap']
        Draw = (int(round(Metrics[0])), int(round(Metrics[1]))) if Cache['Full'] else (int(round(Display['Draw'][0] + DX)), int(round(Display['Draw'][1] + DY)))
        Covered = bool(Cache['Full'])
        if not Covered and Bitmap is not None:
            Width, Height = Context['Size']
            X, Y, Render_Width, Render_Height = Metrics[:4]
            # Start the next worker before the retained border leaves the visible image.
            Covered = Draw[0] <= max(-128, X) + 1 and Draw[1] <= max(-128, Y) + 1 and Draw[0] + Bitmap.GetWidth() >= min(Width + 128, X + Render_Width) - 1 and Draw[1] + Bitmap.GetHeight() >= min(Height + 128, Y + Render_Height) - 1
        return {'Bitmap':Bitmap, 'Draw':Draw, 'Metrics':tuple(Metrics), 'Covered':Covered}

    def _Frame_Draw(self, DC, Size):
        Context = self._Frame_Context(False)
        if Context is None:
            return False
        Cache = self._Frame_Cache
        Display = self._Frame_Pan_Display(Context, Cache) if isinstance(Cache, dict) and Cache['Key'] != Context['Key'] else None
        if Display is not None:
            Active = bool(getattr(self, '_Pan_Preview_Active', False))
            if not Active and Cache['Full'] and Cache['Generation'] == Context['Generation']:
                self._Frame_Cache = dict(Cache, Key=Context['Key'], View_Key=Context['View_Key'], Pan=Context['Pan'], Metrics=Display['Metrics'], Draw=Display['Draw'])
                self._Frame_Ready(Context, Cache['Quality'])
            elif not Display['Covered'] or not Active or Cache['Generation'] != Context['Generation']:
                self._Frame_Request()
            self._Frame_Metrics(Display['Metrics'])
            if Display['Bitmap'] is not None:
                DC.DrawBitmap(Display['Bitmap'], Display['Draw'][0], Display['Draw'][1], True)
                self._Bitmap = Display['Bitmap']
            return True
        if not isinstance(Cache, dict) or Cache['Key'] != Context['Key']:
            self._Frame_Request()
        # Accepted pixels and their geometry stay visible until a replacement actually commits.
        if isinstance(Cache, dict):
            if Cache['Key'] == Context['Key'] and Cache['Quality'] == 'Fast' and Context['Policy'] == 'Auto' and not Context['Pan_Preview'] and self._Frame_Refine is None and self._Frame_Active_Key != (Context['Key'], 'High'):
                self._Frame_Ready(Context, Cache['Quality'])
            self._Frame_Metrics(Cache['Metrics'])
            if Cache['Bitmap'] is not None:
                DC.DrawBitmap(Cache['Bitmap'], Cache['Draw'][0], Cache['Draw'][1], True)
                self._Bitmap = Cache['Bitmap']
            return True
        return False
