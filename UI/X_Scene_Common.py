from types import SimpleNamespace
from concurrent.futures import Future

import numpy as np
from .X_Platform import Toolkit as UI, Base as _Base

from . import X_Scene_Geometry as Scene_Geometry
from .X_Scene_Geometry import State, Poly, Array
from . import X_Scene_Kernels as CPU

from .X_Scene_Surface import GL, GL_Surface


if _Base == 'TK':
    from . import X_Scene_Render as Render_Engine

class Window(State):
    def __init__(self, Canvas):
        super().__init__()
        self._Canvas = Canvas
        self._Renderers = []

    def AddRenderer(self, Renderer):
        Renderer._Window = self
        if Renderer not in self._Renderers:
            self._Renderers.append(Renderer)

    def RemoveRenderer(self, Renderer):
        if Renderer in self._Renderers:
            self._Renderers.remove(Renderer)

    def GetSize(self):
        Size = self._Canvas.GetClientSize()
        Scale = self._Canvas.GetContentScaleFactor()
        return (max(1, int(Size.width * Scale)), max(1, int(Size.height * Scale)))

    def Render(self):
        if self._Canvas.IsShownOnScreen():
            self._Canvas.Render()

    def Finalize(self):
        if _Base == 'WB':
            self._Canvas._Closed = True
            self._Canvas._GPU_Cache.clear()
            self._Canvas._Geometry_Cache.clear()
        else:
            if self._Canvas._Program is not None:
                self._Canvas.SetCurrent(self._Canvas._Context)
                Render_Engine.Release(self._Canvas)
            self._Canvas._On_Destroy(SimpleNamespace(GetEventObject=lambda:self._Canvas,Skip=lambda:None))


class Interactor(State):
    def __init__(self, Canvas):
        super().__init__()
        self._Canvas = Canvas
        self._Values["EnableRender"] = (True,)

    def GetInitialized(self):
        if _Base == 'WB':
            return not self._Canvas._Closed
        else:
            return self._Canvas._Program is not None

    def Initialize(self):
        if _Base == 'WB':
            self._Canvas.Render()
        else:
            self._Canvas._Initialize()

    def GetSize(self):
        return self._Canvas.GetRenderWindow().GetSize()

    def ConfigureEvent(self):
        return None


class SceneCanvas(GL_Surface):
    def GetRenderWindow(self):
        return self._Window

    def _Report_GL_Error(self, Message):
        self._Owner._GUI.Error("Direct OpenGL rendering failed: " + str(Message))
        return False

    def SetInteractorStyle(self, Value):
        self._Style = Value

    def AddObserver(self, Name, Callback, *Args):
        Tag = len(self._Observers) + 1
        self._Observers[Tag] = (Name, Callback)
        return Tag

    def RemoveObserver(self, Tag):
        self._Observers.pop(Tag, None)

    def Disable(self):
        return None

    def Matrix(self):
        Camera = self._Owner._Renderer._Camera
        Width, Height = self._Size
        return Camera.GetCompositeProjectionTransformMatrix(Width / Height, -1, 1)._Data

    def _Prepare_Pick_Index(self, Data, Points, Pending):
        Renderer = self._Owner._Renderer
        if (
            self._Closed
            or Renderer is None
            or not any(
                Actor.GetMapper() is not None and Actor.GetMapper().GetInput() is Data for Actor in Renderer._Actors
            )
        ):
            Pending.cancel()
            return
        from .X_Scene_Picking import Scene_Pick_Index

        Data._Pick_Future = self._Owner._LOD_Pool().submit(
            lambda: Scene_Pick_Index(np.array(Points, dtype=np.float32, copy=True))
        )

    def _Geometry(self, Actor):
        if getattr(Actor, "_Text", False):
            Text = str(Actor._Values.get("Input", ("",))[0])
            Style = Actor.GetTextProperty()
            Size = int(Style._Values.get("FontSize", (12,))[0])
            Position = Actor.GetPosition()
            Renderer = self._Active_Renderer
            Key = (
                Text,
                Size,
                Position,
                Style.GetMTime(),
                tuple(Actor.GetMatrix()._Data.ravel()),
                tuple(Renderer.Matrix().ravel()),
                Renderer.GetViewport(),
                self._Window.GetSize(),
            )
            Cached = self._Geometry_Cache.get(Actor)
            if Cached is not None and Cached[0] == Key:
                return Cached[1]
            from .X_Scene_Text import Quad as Text_Quad, Geometry as Text_Pixels

            Pixel_Text = False
            World_Text = isinstance(Actor, Scene_Geometry.Billboard) and not getattr(Actor, "_Caption", False)
            if Pixel_Text:
                Points, Colors = Text_Pixels(Actor, Renderer, self._Window)
            else:
                Points, UV, Pixels = Text_Quad(Actor, Renderer, self._Window)
                Colors = np.array([1, 1, 1, 1], np.float32)
            if not len(Points):
                return None
            Data = Poly()
            Data._Points._Array = Array(Points)
            if not Pixel_Text:
                Data._Glyph_UV = UV
                Data._Glyph_Pixels = Pixels
            Data._Glyph_World = World_Text
            Actor._Screen = not World_Text
            Result = (
                Points,
                Colors,
                GL.GL_POINTS if Pixel_Text else GL.GL_TRIANGLES,
                np.arange(len(Points), dtype=np.uint32),
                Data,
            )
            self._Geometry_Cache[Actor] = (Key, Result)
            return Result
        Mapper = Actor.GetMapper()
        if Mapper is None:
            return None
        Data = Mapper.GetInput()
        if Data is None or not Data.GetNumberOfPoints():
            return None
        if (
            not self._Owner._Adaptive_Rendering
            and not Data._Polys._Cells
            and not Data._Lines._Cells
            and Data.GetNumberOfPoints() >= 50000
            and not hasattr(Data, "_Pick_Future")
        ):
            Pending = Future()
            Data._Pick_Future = Pending
            UI.CallLater(1000, self._Prepare_Pick_Index, Data, Data.GetPoints().GetData()._Data, Pending)
        Key = (
            id(Data),
            Data.GetMTime(),
            Data.GetPoints().GetMTime(),
            Actor.GetProperty().GetMTime(),
            Mapper.GetMTime(),
            id(Data.GetPointData().GetScalars()),
        )
        Coordinate = Mapper._Values.get("TransformCoordinate", (None,))[0]
        if isinstance(Actor, Scene_Geometry.Actor2D) and Coordinate is not None:
            Key += (self._Window.GetSize(), self._Active_Renderer.GetViewport())
        Cached = self._Geometry_Cache.get(Actor)
        if Cached is not None and Cached[0] == Key:
            return Cached[1]
        Points = np.asarray(Data.GetPoints().GetData()._Data)
        if isinstance(Actor, Scene_Geometry.Actor2D) and Coordinate is not None:
            Points = Points.copy()
            W, H = self._Window.GetSize()
            Viewport = np.asarray(self._Active_Renderer.GetViewport())
            if Coordinate._Values.get("CoordinateSystem") == ("NormalizedViewport",):
                Points[:, :2] = np.floor(
                    Points[:, :2] * [W * (Viewport[2] - Viewport[0]), H * (Viewport[3] - Viewport[1])] + 0.5
                ) + Viewport[:2] * [W, H]
            else:
                Points[:, :2] = np.floor(Points[:, :2] + 0.5)
        Mode = GL.GL_POINTS
        Ids = np.arange(len(Points), dtype=np.uint32)
        Property = Actor.GetProperty()
        Color = list(Property.GetColor()) + [Property.GetOpacity()]
        Colors = np.array(Color, dtype=np.float32)
        Scalars = Data.GetPointData().GetScalars()
        if Mapper.GetScalarVisibility() and Scalars is not None and Property.GetOpacity() == 1:
            Values = Scalars._Data
            if Values.ndim == 2 and Values.shape[1] >= 3 and Values.dtype == np.uint8:
                Colors = CPU.RGB_RGBA(Values)
            elif Values.ndim == 1 and "LookupTable" in Mapper._Values:
                Table = Mapper.GetLookupTable()
                Low, High = Mapper.GetScalarRange()
                Table_Colors = np.clip(np.rint(Table._Table * 255), 0, 255).astype(np.uint8)
                Missing = np.clip(np.rint(np.array(Table.GetNanColor()) * 255), 0, 255).astype(np.uint8)
                Colors = CPU.Scalar_RGBA(Values, Table_Colors, Missing, Low, High)
        if Mapper.GetScalarVisibility() and Scalars is not None and Colors.ndim == 1:
            Colors = np.broadcast_to(np.asarray(Color, np.float32), (len(Points), 4)).copy()
            Values = Scalars._Data
            if Values.ndim == 2 and Values.shape[1] >= 3:
                Colors[:, :3] = Values[:, :3] / 255 if np.issubdtype(Values.dtype, np.integer) else Values[:, :3]
            elif Values.ndim == 1 and "LookupTable" in Mapper._Values:
                Table = Mapper.GetLookupTable()
                Low, High = Mapper.GetScalarRange()
                Valid = np.isfinite(Values)
                Indices = np.clip(np.nan_to_num((Values - Low) / (High - Low)) * 256, 0, 255).astype(int)
                Colors[:, :3] = Table._Table[Indices, :3]
                Colors[~Valid, :3] = Table.GetNanColor()[:3]
        if Data._Polys._Cells:
            from .X_Scene_Triangulate import Polygon_Triangles

            Faces = getattr(Data, "_Primitive_Triangles", None)
            if Faces is None:
                Faces = []
                for Polygon in Data._Polys._Cells:
                    Faces.extend(Polygon_Triangles(Points, Polygon))
            Ids = np.asarray(Faces, dtype=np.uint32).ravel()
            Mode = GL.GL_TRIANGLES
            if Property.GetRepresentation() == "Wireframe":
                Edges = []
                for Polygon in Data._Polys._Cells:
                    Edges.extend(zip(Polygon, Polygon[1:] + Polygon[:1]))
                Ids = np.asarray(Edges, dtype=np.uint32).ravel()
                Mode = GL.GL_LINES
        elif Data._Lines._Cells:
            Segments = []
            for Line in Data._Lines._Cells:
                Segments.extend(zip(Line[:-1], Line[1:]))
            Ids = np.asarray(Segments, dtype=np.uint32).ravel()
            Mode = GL.GL_LINES
            Cell_Colors = Data.GetCellData().GetScalars()
            if Mapper.GetScalarVisibility() and Cell_Colors is not None:
                Colors = np.empty((len(Ids), 4), np.float32)
                Offset = 0
                for Index, Line in enumerate(Data._Lines._Cells):
                    Count = (len(Line) - 1) * 2
                    Colors[Offset : Offset + Count, :3] = Cell_Colors._Data[Index, :3] / 255
                    Colors[Offset : Offset + Count, 3] = Property.GetOpacity()
                    Offset += Count
                Result = (Points[Ids], Colors, Mode, Ids, Data)
                self._Geometry_Cache[Actor] = (Key, Result)
                return Result
        Draw_Points = Points if Mode == GL.GL_POINTS else Points[Ids]
        Result = (Draw_Points, Colors if Colors.ndim == 1 or Mode == GL.GL_POINTS else Colors[Ids], Mode, Ids, Data)
        self._Geometry_Cache[Actor] = (Key, Result)
        return Result
