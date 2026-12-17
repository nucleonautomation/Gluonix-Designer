import math
from .X_Platform import Toolkit as UI
from .X_Image import Image
from .X_Base import PIL_Image, _Wheel_Rotation
from types import SimpleNamespace

class Dynamic(Image):

    _Pan_Preview_Active = False
    _Pan_Preview_Dirty = False
    _Direct_Paint_Active = False

    _Config_Default = {
        'Name': False,
        'Background': False,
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
        'Transparent': False,
        'Rotate': 0,
        'Aspect_Ratio': True,
        'Align': 'center',
        'Hover_Background': False,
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
        'Pan_Zoom': True,
        'Pan_Enabled': True,
        'Zoom_Min': 1.0,
        'Zoom_Max': 99.99,
        'Zoom_Step': 1.15,
        'Clamp_Pan': False,
    }

    def __init__(self, Main, *args, **kwargs):
        super().__init__(Main, *args, **kwargs)
        self._Zoom = 1.0
        self._Pan_X = 0.0
        self._Pan_Y = 0.0
        self._Drag_Start = None
        self._Display_Offset_X = 0.0
        self._Display_Offset_Y = 0.0
        self._Display_Width = 1.0
        self._Display_Height = 1.0
        self._Fit_Scale_X = 1.0
        self._Fit_Scale_Y = 1.0
        self._Fit_Scale = 1.0
        self._Rendered_Source_Width = 1.0
        self._Rendered_Source_Height = 1.0
        self._On_Zoom = False
        self._Background_Cache = None
        self._Prepared_Source_Cache = None
        self._Pan_Tile_Cache = None
        self._Pan_Preview_Active = False
        self._Pan_Preview_Dirty = False
        self._Direct_Paint_Active = False

    def _Invalidate_Background(self):
        self._Background_Cache = None
        self._Pan_Tile_Cache = None
        return True

    def _Invalidate_Source_Cache(self):
        self._Prepared_Source_Cache = None
        self._Pan_Tile_Cache = None
        self._Pan_Preview_Active = False
        self._Pan_Preview_Dirty = False
        self._Set_Interaction_Paint(False)
        return True

    def _Set_Interaction_Paint(self, Active=False):
        try:
            self._Direct_Paint_Active = bool(Active)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Set_Interaction_Paint -> {E}')
            return False

    def _Prepared_Source_Key(self):
        Source = self._Image_Object
        return (id(Source), getattr(Source, 'size', None), getattr(Source, 'mode', None), getattr(self, '_Image_Source_Key', None), int(getattr(self, '_Gif_Index', 0)), self._Number(self._Rotate, 0), self._Number(getattr(self, '_Angle', 0), 0))

    def _Background_Static_Key(self, Size):
        Source = self._Image_Object
        return (id(Source), getattr(Source, 'size', None), getattr(Source, 'mode', None), getattr(self, '_Image_Source_Key', None), int(getattr(self, '_Gif_Index', 0)), int(Size.width), int(Size.height), self._Number(self._Padding), self._Number(self._Rotate, 0), self._Number(getattr(self, '_Angle', 0), 0), bool(self._Pan_Zoom), bool(self._Pan_Enabled), self._Number(self._Zoom), self._Number(self._Zoom_Min), self._Number(self._Zoom_Max))

    def _Background_Key(self, Size):
        return self._Background_Static_Key(Size) + (self._Number(self._Pan_X), self._Number(self._Pan_Y))

    def _Apply_Background_Metrics(self, Metrics):
        self._Display_Offset_X, self._Display_Offset_Y, self._Display_Width, self._Display_Height, self._Fit_Scale_X, self._Fit_Scale_Y, self._Fit_Scale, self._Rendered_Source_Width, self._Rendered_Source_Height, self._Image_Draw_X, self._Image_Draw_Y = Metrics
        return True

    def _Create_Widget(self, Parent):
        Widget = super()._Create_Widget(Parent)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Handle_Press)
        Widget.Bind(UI.EVT_MOTION, self._Handle_Drag)
        Widget.Bind(UI.EVT_LEFT_UP, self._Handle_Release)
        Widget.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Handle_Capture_Lost)
        Widget.Bind(UI.EVT_MOUSEWHEEL, self._Handle_Wheel)
        return Widget

    def _Prepared_Source_Image(self):
        try:
            if self._Image_Object is None and not self._Empty_Path(self._Path):
                self._Prepare_Image()
            if self._Image_Object is None:
                return None
            Key = self._Prepared_Source_Key()
            Cache = self._Prepared_Source_Cache
            if isinstance(Cache, dict) and Cache.get('Key') == Key and Cache.get('Image') is not None:
                return Cache['Image']
            Image_Value = self._Image_Object
            Angle = self._Number(self._Rotate, 0) + self._Number(getattr(self, '_Angle', 0), 0)
            if Angle:
                Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
                Image_Value = Image_Value.rotate(-Angle, expand=True, resample=Resampling.BICUBIC)
            self._Prepared_Source_Cache = {'Key':Key, 'Image':Image_Value}
            return Image_Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Prepared_Source_Image -> {E}')
            return None

    def _Display_Metrics(self, Canvas_Width, Canvas_Height, Source_Width, Source_Height):
        try:
            Canvas_Width = max(1.0, float(Canvas_Width))
            Canvas_Height = max(1.0, float(Canvas_Height))
            Source_Width = max(1.0, float(Source_Width))
            Source_Height = max(1.0, float(Source_Height))
            Zoom = 1.0 if not self._Pan_Zoom else max(float(self._Zoom_Min), min(float(self._Zoom_Max), float(self._Zoom)))
            Fit = min(Canvas_Width / Source_Width, Canvas_Height / Source_Height)
            Scale_X = Fit * Zoom
            Scale_Y = Fit * Zoom
            Render_Width = Source_Width * Scale_X
            Render_Height = Source_Height * Scale_Y
            X = (Canvas_Width - Render_Width) / 2.0 + (self._Pan_X if self._Pan_Zoom else 0.0)
            Y = (Canvas_Height - Render_Height) / 2.0 + (self._Pan_Y if self._Pan_Zoom else 0.0)
            return X, Y, Render_Width, Render_Height, Scale_X, Scale_Y
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Display_Metrics -> {E}')
            return 0.0, 0.0, float(Canvas_Width), float(Canvas_Height), 1.0, 1.0

    def _Crop_Display_Box(self, Image_Value, Canvas_Width, Canvas_Height, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y):
        try:
            Source_Width = float(Image_Value.width)
            Source_Height = float(Image_Value.height)
            Left = max(0.0, (0.0 - X) / Scale_X)
            Top = max(0.0, (0.0 - Y) / Scale_Y)
            Right = min(Source_Width, (float(Canvas_Width) - X) / Scale_X)
            Bottom = min(Source_Height, (float(Canvas_Height) - Y) / Scale_Y)
            if Right <= Left or Bottom <= Top:
                return None, 0, 0, 0, 0
            Full_Image = Render_Width <= float(Canvas_Width) and Render_Height <= float(Canvas_Height)
            Crop_Box = (0, 0, int(Image_Value.width), int(Image_Value.height)) if Full_Image else (Left, Top, Right, Bottom)
            Draw_X = X if Full_Image else max(0.0, X)
            Draw_Y = Y if Full_Image else max(0.0, Y)
            Draw_Width = max(1, int(round((Crop_Box[2] - Crop_Box[0]) * Scale_X)))
            Draw_Height = max(1, int(round((Crop_Box[3] - Crop_Box[1]) * Scale_Y)))
            return Crop_Box, Draw_X, Draw_Y, Draw_Width, Draw_Height
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Crop_Display_Box -> {E}')
            return None, 0, 0, 0, 0

    def _Crop_Display_Image(self, Image_Value, Canvas_Width, Canvas_Height, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y):
        try:
            Crop_Box, Draw_X, Draw_Y, Draw_Width, Draw_Height = self._Crop_Display_Box(Image_Value, Canvas_Width, Canvas_Height, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y)
            if Crop_Box is None:
                return None, 0, 0
            if PIL_Image is not None:
                if self._Pan_Preview_Active:
                    # Keep zoomed drag frames cheap; release restores the high-quality background.
                    Crop = Image_Value.resize((Draw_Width, Draw_Height), PIL_Image.Resampling.NEAREST, box=Crop_Box)
                else:
                    Crop = Image_Value.resize((Draw_Width, Draw_Height), PIL_Image.Resampling.LANCZOS, box=Crop_Box)
            else:
                Crop = Image_Value.resize((Draw_Width, Draw_Height), box=Crop_Box)
            return Crop, Draw_X, Draw_Y
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Crop_Display_Image -> {E}')
            return None, 0, 0

    def _Pan_Tile_Indexes(self, Size, X, Y, Render_Width, Render_Height, Margin=0):
        try:
            Tile_Size = 512
            Columns = max(1, int(math.ceil(float(max(1, int(round(Render_Width)))) / float(Tile_Size))))
            Rows = max(1, int(math.ceil(float(max(1, int(round(Render_Height)))) / float(Tile_Size))))
            Left = max(0, int(math.floor((0.0 - float(X)) / float(Tile_Size))) - int(Margin))
            Top = max(0, int(math.floor((0.0 - float(Y)) / float(Tile_Size))) - int(Margin))
            Right = min(Columns - 1, int(math.floor((float(Size.width) - 1.0 - float(X)) / float(Tile_Size))) + int(Margin))
            Bottom = min(Rows - 1, int(math.floor((float(Size.height) - 1.0 - float(Y)) / float(Tile_Size))) + int(Margin))
            if Right < Left or Bottom < Top:
                return []
            return [(Column, Row) for Row in range(Top, Bottom + 1) for Column in range(Left, Right + 1)]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Pan_Tile_Indexes -> {E}')
            return []

    def _Pan_Tile_Create(self, Image_Value, Column, Row, Render_Width, Render_Height, Scale_X, Scale_Y, Tick=0):
        try:
            Cache = self._Pan_Tile_Cache
            Key = (int(Column), int(Row))
            if isinstance(Cache, dict) and Key in Cache.get('Tiles', {}):
                Cache['Tiles'][Key]['Used'] = int(Tick)
                return Cache['Tiles'][Key]
            Tile_Size = 512
            Tile_X = int(Column) * Tile_Size
            Tile_Y = int(Row) * Tile_Size
            Render_Pixel_Width = max(1, int(round(Render_Width)))
            Render_Pixel_Height = max(1, int(round(Render_Height)))
            Tile_Width = min(Tile_Size, max(1, Render_Pixel_Width - Tile_X))
            Tile_Height = min(Tile_Size, max(1, Render_Pixel_Height - Tile_Y))
            if Tile_X >= Render_Pixel_Width or Tile_Y >= Render_Pixel_Height:
                return None
            Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
            Transform = getattr(PIL_Image, 'Transform', PIL_Image)
            Ratio_X = float(Image_Value.width) / float(Render_Pixel_Width)
            Ratio_Y = float(Image_Value.height) / float(Render_Pixel_Height)
            # Bias exact nearest-neighbor ties consistently across independent tiles.
            Sampling_Epsilon = 0.0000001
            Matrix = (Ratio_X, 0.0, float(Tile_X) * Ratio_X - Sampling_Epsilon, 0.0, Ratio_Y, float(Tile_Y) * Ratio_Y - Sampling_Epsilon)
            Tile_Image = Image_Value.transform((Tile_Width, Tile_Height), Transform.AFFINE, Matrix, resample=Resampling.NEAREST)
            Has_Alpha = Tile_Image.mode in ['RGBA', 'LA'] or 'transparency' in getattr(Tile_Image, 'info', {})
            Source = Tile_Image if Has_Alpha or Tile_Image.mode == 'RGB' else Tile_Image.convert('RGB')
            Bitmap = self._Bitmap_From_Image(Source) if Has_Alpha else UI.Bitmap.FromBuffer(int(Source.width), int(Source.height), Source.tobytes())
            if Bitmap is None:
                return None
            Tile = {'Bitmap':Bitmap, 'X':Tile_X, 'Y':Tile_Y, 'Width':Tile_Width, 'Height':Tile_Height, 'Use_Mask':bool(Has_Alpha), 'Used':int(Tick)}
            Cache['Tiles'][Key] = Tile
            return Tile
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Pan_Tile_Create -> {E}')
            return None

    def _Prepare_Pan_Tiles(self, Image_Value, Size, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y):
        try:
            Key = self._Background_Static_Key(Size)
            Cache = self._Pan_Tile_Cache
            if not isinstance(Cache, dict) or Cache.get('Key') != Key:
                self._Pan_Tile_Cache = {'Key':Key, 'Tiles':{}, 'Tick':0}
                Cache = self._Pan_Tile_Cache
            Cache['Tick'] = int(Cache.get('Tick', 0)) + 1
            Tick = Cache['Tick']
            Indexes = self._Pan_Tile_Indexes(Size, X, Y, Render_Width, Render_Height, Margin=1)
            for Column, Row in Indexes:
                self._Pan_Tile_Create(Image_Value, Column, Row, Render_Width, Render_Height, Scale_X, Scale_Y, Tick)
            Limit = max(24, len(Indexes) + 8)
            if len(Cache['Tiles']) > Limit:
                Keep = set(Indexes)
                Items = sorted(Cache['Tiles'].items(), key=lambda Item:int(Item[1].get('Used', 0)))
                for Tile_Key, Tile in Items:
                    if len(Cache['Tiles']) <= Limit:
                        break
                    if Tile_Key not in Keep:
                        del Cache['Tiles'][Tile_Key]
            return Cache
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Prepare_Pan_Tiles -> {E}')
            return None

    def _Draw_Pan_Preview(self, DC, Image_Value, Size, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y):
        try:
            # Cache rendered image tiles so zoomed drag frames only move ready bitmaps.
            Cache = self._Prepare_Pan_Tiles(Image_Value, Size, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y)
            Indexes = self._Pan_Tile_Indexes(Size, X, Y, Render_Width, Render_Height)
            if not isinstance(Cache, dict) or len(Indexes) == 0:
                return False
            for Key in Indexes:
                Tile = Cache.get('Tiles', {}).get(Key, None)
                if not isinstance(Tile, dict) or Tile.get('Bitmap') is None:
                    return False
                DC.DrawBitmap(Tile['Bitmap'], int(round(float(X) + float(Tile['X']))), int(round(float(Y) + float(Tile['Y']))), bool(Tile.get('Use_Mask', False)))
            self._Image_Draw_X = X
            self._Image_Draw_Y = Y
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Pan_Preview -> {E}')
            return False

    def _Fit_Pan_Cache(self, Size):
        try:
            Cache = self._Background_Cache
            if not self._Pan_Preview_Active or not isinstance(Cache, dict) or not bool(Cache.get('Full_Image', False)) or Cache.get('Quality') != 'High' or Cache.get('Static_Key') != self._Background_Static_Key(Size) or Cache.get('Bitmap') is None:
                return None
            DX = float(self._Pan_X) - float(Cache.get('Pan_X', 0.0))
            DY = float(self._Pan_Y) - float(Cache.get('Pan_Y', 0.0))
            Metrics = list(Cache['Metrics'])
            for Index in [0, 9]:
                Metrics[Index] = float(Metrics[Index]) + DX
            for Index in [1, 10]:
                Metrics[Index] = float(Metrics[Index]) + DY
            return {'Bitmap':Cache['Bitmap'], 'Draw_X':int(round(float(Cache['Draw_X']) + DX)), 'Draw_Y':int(round(float(Cache['Draw_Y']) + DY)), 'Metrics':tuple(Metrics)}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fit_Pan_Cache -> {E}')
            return None

    def _Commit_Fit_Pan_Cache(self):
        try:
            if self._Widget is None:
                return False
            Size = self._Widget.GetClientSize()
            Display = self._Fit_Pan_Cache(Size)
            Cache = self._Background_Cache
            if Display is None or not isinstance(Cache, dict):
                return False
            Updated = dict(Cache)
            Updated.update(Display)
            Updated['Key'] = self._Background_Key(Size)
            Updated['Pan_X'] = float(self._Pan_X)
            Updated['Pan_Y'] = float(self._Pan_Y)
            self._Background_Cache = Updated
            self._Apply_Background_Metrics(Updated['Metrics'])
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Commit_Fit_Pan_Cache -> {E}')
            return False

    def _Begin_Pan_Preview(self):
        self._Pan_Preview_Active = True
        self._Pan_Preview_Dirty = False
        self._Set_Interaction_Paint(True)
        return True

    def _Update_Pan_Preview(self):
        self._Pan_Preview_Dirty = True
        return True

    def _End_Pan_Preview(self):
        Dirty = bool(self._Pan_Preview_Dirty)
        Committed = self._Commit_Fit_Pan_Cache() if Dirty else False
        self._Pan_Preview_Active = False
        self._Pan_Preview_Dirty = False
        self._Set_Interaction_Paint(False)
        if Dirty and not Committed:
            self._Background_Cache = None
        return Dirty

    def _Draw_Content(self, DC, Size):
        try:
            if self._Frame_Source is not None:
                return self._Frame_Draw(DC, Size)
            Display = self._Fit_Pan_Cache(Size)
            if Display is not None:
                self._Apply_Background_Metrics(Display['Metrics'])
                DC.DrawBitmap(Display['Bitmap'], Display['Draw_X'], Display['Draw_Y'], True)
                self._Bitmap = Display['Bitmap']
                return True
            Key = self._Background_Key(Size)
            Cache = self._Background_Cache
            if isinstance(Cache, dict) and Cache.get('Key') == Key and Cache.get('Bitmap') is not None:
                self._Apply_Background_Metrics(Cache['Metrics'])
                DC.DrawBitmap(Cache['Bitmap'], Cache['Draw_X'], Cache['Draw_Y'], True)
                self._Bitmap = Cache['Bitmap']
                return True
            Padding = int(self._Number(self._Padding))
            Canvas_Width = max(1, int(Size.width) - Padding * 2)
            Canvas_Height = max(1, int(Size.height) - Padding * 2)
            Image_Value = self._Prepared_Source_Image()
            if Image_Value is None:
                return False
            X, Y, Render_Width, Render_Height, Scale_X, Scale_Y = self._Display_Metrics(Canvas_Width, Canvas_Height, Image_Value.width, Image_Value.height)
            X += Padding
            Y += Padding
            self._Display_Offset_X = float(X)
            self._Display_Offset_Y = float(Y)
            self._Display_Width = float(Render_Width)
            self._Display_Height = float(Render_Height)
            self._Fit_Scale_X = float(Scale_X)
            self._Fit_Scale_Y = float(Scale_Y)
            self._Fit_Scale = min(float(Scale_X), float(Scale_Y))
            self._Rendered_Source_Width = float(Image_Value.width)
            self._Rendered_Source_Height = float(Image_Value.height)
            Full_Image = Render_Width <= float(Size.width) and Render_Height <= float(Size.height)
            if self._Pan_Preview_Active and not Full_Image and self._Draw_Pan_Preview(DC, Image_Value, Size, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y):
                return True
            Crop, Draw_X, Draw_Y = self._Crop_Display_Image(Image_Value, Size.width, Size.height, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y)
            Bitmap = self._Bitmap_From_Image(Crop)
            if Bitmap is None:
                return False
            self._Image_Draw_X = X
            self._Image_Draw_Y = Y
            DC.DrawBitmap(Bitmap, int(round(Draw_X)), int(round(Draw_Y)), True)
            self._Bitmap = Bitmap
            Metrics = (self._Display_Offset_X, self._Display_Offset_Y, self._Display_Width, self._Display_Height, self._Fit_Scale_X, self._Fit_Scale_Y, self._Fit_Scale, self._Rendered_Source_Width, self._Rendered_Source_Height, self._Image_Draw_X, self._Image_Draw_Y)
            self._Background_Cache = {'Key':self._Background_Key(Size), 'Static_Key':self._Background_Static_Key(Size), 'Bitmap':Bitmap, 'Draw_X':int(round(Draw_X)), 'Draw_Y':int(round(Draw_Y)), 'Metrics':Metrics, 'Pan_X':float(self._Pan_X), 'Pan_Y':float(self._Pan_Y), 'Full_Image':Full_Image, 'Quality':'Preview' if self._Pan_Preview_Active else 'High'}
            if not self._Pan_Preview_Active and not Full_Image and self._Pan_Zoom and self._Pan_Enabled:
                self._Prepare_Pan_Tiles(Image_Value, Size, X, Y, Render_Width, Render_Height, Scale_X, Scale_Y)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Render_Image(self, Event=None):
        try:
            if self._Widget is not None:
                self._Widget.Refresh(False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render_Image -> {E}')
            return False

    def Refresh(self):
        try:
            self._Render_Image()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')

    def _Handle_Press(self, Event=None):
        try:
            if not self._Pan_Zoom or not self._Pan_Enabled:
                return
            Position = Event.GetPosition()
            self._Drag_Start = (Position.x, Position.y, self._Pan_X, self._Pan_Y)
            self._Begin_Pan_Preview()
            self._Widget.CaptureMouse()
        except Exception:
            pass

    def _Handle_Drag(self, Event=None):
        try:
            if self._Drag_Start is None or not Event.Dragging() or not Event.LeftIsDown():
                return
            Position = Event.GetPosition()
            X, Y, Start_X, Start_Y = self._Drag_Start
            self._Pan_X = Start_X + Position.x - X
            self._Pan_Y = Start_Y + Position.y - Y
            self._Update_Pan_Preview()
            self._Render_Image()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Drag -> {E}')

    def _Handle_Release(self, Event=None):
        try:
            self._Drag_Start = None
            Dirty = self._End_Pan_Preview()
            if self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            if Dirty:
                self._Render_Image()
        except Exception:
            pass

    def _Handle_Capture_Lost(self, Event=None):
        try:
            self._Drag_Start = None
            Dirty = self._End_Pan_Preview()
            if Dirty:
                self._Render_Image()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Capture_Lost -> {E}')
            return False

    def _Make_Zoom_Event(self, Old_Zoom, New_Zoom, Source=''):
        try:
            Direction = 'In' if float(New_Zoom) > float(Old_Zoom) else 'Out' if float(New_Zoom) < float(Old_Zoom) else ''
            return SimpleNamespace(name='zoom', value=New_Zoom, zoom=New_Zoom, old_zoom=Old_Zoom, direction=Direction, source=Source, sender=self)
        except Exception:
            return SimpleNamespace(name='zoom', value=New_Zoom, zoom=New_Zoom, old_zoom=Old_Zoom, direction='', source=Source, sender=self)

    def _Fire_Zoom(self, Old_Zoom, New_Zoom, Source=''):
        if self._On_Zoom and float(Old_Zoom) != float(New_Zoom):
            self._On_Zoom(self._Make_Zoom_Event(Old_Zoom, New_Zoom, Source))

    def _Handle_Wheel(self, Event=None):
        try:
            if not self._Pan_Zoom:
                return
            Rotation = _Wheel_Rotation(Event)
            if Rotation == 0:
                return
            Position = Event.GetPosition()
            Step = float(self._Zoom_Step)
            if Step == 0:
                Step = 1.0
            self._Zoom_At_View(float(Position.x), float(Position.y), self._Zoom * math.pow(Step, Rotation))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Wheel -> {E}')

    def Bind(self, **Input):
        try:
            if 'On_Zoom' in Input:
                self._On_Zoom = Input['On_Zoom']
                del Input['On_Zoom']
            return super().Bind(**Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')

    def Pan(self, X=None, Y=None):
        self._End_Pan_Preview()
        self._Invalidate_Background()
        if X is not None:
            self._Pan_X = float(X)
        if Y is not None:
            self._Pan_Y = float(Y)
        self.Refresh()
        return [self._Pan_X, self._Pan_Y]

    def Reset_View(self):
        self._End_Pan_Preview()
        self._Invalidate_Background()
        Old_Zoom = float(self._Zoom)
        self._Zoom = 1.0
        self._Pan_X = 0.0
        self._Pan_Y = 0.0
        self._Render_Image()
        self._Fire_Zoom(Old_Zoom, self._Zoom, 'Reset_View')
        return self

    def Reset(self):
        try:
            self._Invalidate_Source_Cache()
            self._Invalidate_Background()
            self._Angle = 0
            if not self._Empty_Path(self._Path_Initial):
                self._Path = self._Path_Initial
            self._Prepare_Image()
            return self.Reset_View()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Reset -> {E}')
            return self

    def Zoom_In(self, Value=None):
        Step = float(Value) if Value is not None else float(self._Zoom_Step)
        self.Zoom_Set(self._Zoom * Step)
        return self._Zoom

    def Zoom_Out(self, Value=None):
        Step = float(Value) if Value is not None else float(self._Zoom_Step)
        if Step == 0:
            Step = 1.0
        self.Zoom_Set(self._Zoom / Step)
        return self._Zoom

    def Zoom_Set(self, Value=1.0):
        self._End_Pan_Preview()
        self._Invalidate_Background()
        Old_Zoom = float(self._Zoom)
        self._Zoom = max(float(self._Zoom_Min), min(float(self._Zoom_Max), float(Value)))
        self._Render_Image()
        self._Fire_Zoom(Old_Zoom, self._Zoom, 'Zoom_Set')
        return self._Zoom

    def _Image_Scale_X(self):
        try:
            return self._Fit_Scale_X if self._Fit_Scale_X else 1.0
        except Exception:
            return 1.0

    def _Image_Scale_Y(self):
        try:
            return self._Fit_Scale_Y if self._Fit_Scale_Y else 1.0
        except Exception:
            return 1.0

    def _View_To_Image(self, X, Y):
        try:
            return [(float(X) - self._Display_Offset_X) / self._Image_Scale_X(), (float(Y) - self._Display_Offset_Y) / self._Image_Scale_Y()]
        except Exception:
            return [float(X), float(Y)]

    def _Image_To_View(self, X, Y):
        try:
            return [self._Display_Offset_X + float(X) * self._Image_Scale_X(), self._Display_Offset_Y + float(Y) * self._Image_Scale_Y()]
        except Exception:
            return [float(X), float(Y)]

    def _Zoom_At_View(self, View_X, View_Y, Zoom_Value):
        try:
            self._End_Pan_Preview()
            self._Invalidate_Background()
            if self._Widget is None:
                return self.Zoom_Set(Zoom_Value)
            Size = self._Widget.GetClientSize()
            Image_Value = self._Prepared_Source_Image()
            if Image_Value is None:
                return self.Zoom_Set(Zoom_Value)
            Padding = int(self._Number(self._Padding))
            Width = max(1, int(Size.width) - Padding * 2)
            Height = max(1, int(Size.height) - Padding * 2)
            Old_Zoom = float(self._Zoom)
            Old_X, Old_Y, Old_W, Old_H, Old_SX, Old_SY = self._Display_Metrics(Width, Height, Image_Value.width, Image_Value.height)
            Old_X += Padding
            Old_Y += Padding
            Image_X = (float(View_X) - Old_X) / Old_SX
            Image_Y = (float(View_Y) - Old_Y) / Old_SY
            self._Zoom = max(float(self._Zoom_Min), min(float(self._Zoom_Max), float(Zoom_Value)))
            New_X, New_Y, New_W, New_H, New_SX, New_SY = self._Display_Metrics(Width, Height, Image_Value.width, Image_Value.height)
            Base_X = Padding + (float(Width) - New_W) / 2.0
            Base_Y = Padding + (float(Height) - New_H) / 2.0
            self._Pan_X = float(View_X) - Image_X * New_SX - Base_X
            self._Pan_Y = float(View_Y) - Image_Y * New_SY - Base_Y
            self._Render_Image()
            self._Fire_Zoom(Old_Zoom, self._Zoom, 'Wheel')
            return self._Zoom
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Zoom_At_View -> {E}')
            return self._Zoom

    def Delete(self):
        try:
            # Release rendered preview data even if the deleted wrapper remains referenced.
            self._Drag_Start = None
            try:
                if self._Widget is not None and self._Widget.HasCapture():
                    self._Widget.ReleaseMouse()
            except Exception:
                pass
            self._Pan_Preview_Active = False
            self._Pan_Preview_Dirty = False
            self._Set_Interaction_Paint(False)
            self._Background_Cache = None
            self._Prepared_Source_Cache = None
            self._Pan_Tile_Cache = None
            self._Bitmap = None
            return super().Delete()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Set(self, Path):
        self._Drag_Start = None
        self._End_Pan_Preview()
        if self._Widget is not None and self._Widget.HasCapture():
            self._Widget.ReleaseMouse()
        self._Invalidate_Source_Cache()
        self._Invalidate_Background()
        return super().Set(Path)

    def Rotate(self, Angle=0):
        self._Invalidate_Source_Cache()
        self._Invalidate_Background()
        return super().Rotate(Angle)

    def Config(self, **Input):
        if len(Input) > 0:
            self._Invalidate_Background()
        if any(Key in Input for Key in ['Path', 'Transparent', 'Rotate']):
            self._Invalidate_Source_Cache()
        return super().Config(**Input)
