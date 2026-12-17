
import numpy as np
from . import X_Surface as UI

from . import X_Scene_Geometry as Scene_Geometry
from . import X_Scene_Kernels as CPU

import itertools
from .X_Scene_Surface import Camera as ViewMatrix


from .X_Scene_Common import Window, Interactor, SceneCanvas

class Canvas(SceneCanvas):
    kind = "scene"

    def __init__(self, Parent, Owner, *Args, **Options):
        UI.Panel.__init__(self, Parent)
        self._Owner = Owner
        self._Window = Window(self)
        self._Iren = Interactor(self)
        self._Actor_Map = {}
        self._GPU_Cache = {}
        self._Geometry_Cache = {}
        self._Observers = {}
        self._Overlay_Count = 0

        self._Closed = False
        self._Drawn_Frames = 0
        self._Driver = {"Renderer": "WebGL 2"}
        self._Size = (1, 1)
        self.resources = set()
        self._Objects = {}
        self._ids = itertools.count(1)
        self.Bind(UI.EVT_PAINT, lambda e: self.Render())

    def Render(self, Width=None, Height=None):
        if self._Closed or self._Owner._Renderer is None:
            return False
        self._Size = self._Window.GetSize()
        self._Clear_Color = list(self._Owner._Renderer.GetBackground()) + [1]
        visible = []
        resources = set()
        Active = set()
        Actors = []
        for Renderer in self._Window._Renderers:
            for Actor in Renderer._Actors:
                Actors.append((Renderer, Actor))
                Mapper = Actor.GetMapper()
                Data = Mapper.GetInput() if Mapper is not None else None
                if Data is not None and Data._Polys._Cells and Data._Lines._Cells:
                    Child = getattr(Actor, "_Line_Child", None)
                    if Child is None:
                        Child = (
                            Scene_Geometry.Actor2D()
                            if isinstance(Actor, Scene_Geometry.Actor2D)
                            else Scene_Geometry.Actor()
                        )
                        Child._Parent_Actor = Actor
                        Child.SetMapper(Scene_Geometry.Mapper())
                        Child.GetMapper().SetInputData(Scene_Geometry.Poly())
                        Actor._Line_Child = Child
                    Child_Data = Child.GetMapper().GetInput()
                    Child_Data._Points = Data._Points
                    Child_Data._Point_Data = Data._Point_Data
                    Child_Data._Cell_Data = Data._Cell_Data
                    Child_Data._Lines = Data._Lines
                    Child_Data._Time = Data.GetMTime()
                    Child.GetMapper()._Values = dict(Mapper._Values)
                    Child._Property = Actor._Property
                    Child.SetVisibility(Actor.GetVisibility())
                    Child.SetPickable(Actor.GetPickable())
                    Child.SetUserMatrix(Actor.GetMatrix())
                    Actors.append((Renderer, Child))
                if isinstance(Actor, Scene_Geometry.Axes):
                    Actor.GetMapper()
                    Actors.extend((Renderer, Caption) for Caption in Actor.Captions())
        for Renderer, Actor in Actors:
            self._Active_Renderer = Renderer
            Geometry = self._Geometry(Actor)
            if Geometry is None:
                continue
            Points, Colors, Mode, Ids, Data = Geometry
            Key = (self._Geometry_Cache[Actor][0], Mode)
            Cached = self._GPU_Cache.get(Actor)

            if not Cached or Cached[0] != Key:
                if Cached:
                    self._Actor_Map.pop(Cached[1], None)
                    self._Objects.pop(Cached[1], None)
                oid = next(self._ids)
                self._GPU_Cache[Actor] = (Key, oid)
                self._Actor_Map[oid] = getattr(Actor, "_Parent_Actor", Actor)
                self._Objects[oid] = self._upload(Points, Colors, Mode, Ids, Data)
                if isinstance(Actor, Scene_Geometry.Axes) and Data.GetPointData().GetNormals() is not None:
                    normals = Data.GetPointData().GetNormals()._Data[Ids]
                    self._Objects[oid]["desc"]["normals"] = self._blob(
                        np.ascontiguousarray(normals, dtype="<f4").tobytes()
                    )
            oid = self._GPU_Cache[Actor][1]
            Object = self._Objects[oid]
            resources.update(
                Object["desc"][k] for k in ("points", "colors", "uv", "texture", "normals") if k in Object["desc"]
            )
            Object["Visible"] = bool(Actor.GetVisibility()) and Actor.GetProperty().GetOpacity() > 0
            Object["Pickable"] = bool(Actor.GetPickable())
            Object["Matrix"] = Actor.GetMatrix()._Data
            Object["Size"] = Actor.GetProperty().GetPointSize()
            Object["Line_Width"] = Actor.GetProperty().GetLineWidth()
            Object["Layer"] = Renderer._Values.get("Layer", (0,))[0]
            Object["Screen"] = bool(getattr(Actor, "_Screen", False)) and (
                not getattr(Actor, "_Text", False)
                or isinstance(Actor, Scene_Geometry.Actor2D)
                or getattr(Actor, "_Caption", False)
            )
            Color_Key = (Key, id(Colors))
            if Object.get("Translucent_Source_Key") != Color_Key:
                Object["Translucent"] = (
                    bool(Colors[3] < 0.999) if Colors.ndim == 1 else CPU.Color_Translucent(Colors)
                ) or hasattr(Data, "_Glyph_Pixels")
                Object["Translucent_Source_Key"] = Color_Key

            if getattr(Actor, "_Screen", False):
                W, H = self._Window.GetSize()
                Object["Clip_Matrix"] = np.array([[2 / W, 0, 0, -1], [0, 2 / H, 0, -1], [0, 0, 1, 0], [0, 0, 0, 1]])
            else:
                Left, Bottom, Right, Top = Renderer.GetViewport()
                W, H = self._Window.GetSize()
                VP_Size = np.floor(np.array([W * (Right - Left), H * (Top - Bottom)]) + 0.5)
                VP_Origin = np.floor(np.array([W * Left, H * Bottom]) + 0.5)
                VP_Scale = VP_Size / [W, H]
                VP_Offset = (2 * VP_Origin + VP_Size) / [W, H] - 1
                Viewport = np.array(
                    [[VP_Scale[0], 0, 0, VP_Offset[0]], [0, VP_Scale[1], 0, VP_Offset[1]], [0, 0, 1, 0], [0, 0, 0, 1]]
                )
                Transform = np.eye(4) if getattr(Data, "_Glyph_World", False) else Object["Matrix"]
                Object["Clip_Matrix"] = (
                    Viewport
                    @ Renderer._Camera.GetCompositeProjectionTransformMatrix(
                        VP_Size[0] / max(VP_Size[1], 1e-9), -1, 1
                    )._Data
                    @ Transform
                )
            Active.add(Actor)

            if Object["Visible"]:
                if "normals" in Object["desc"]:
                    cam = Renderer.GetActiveCamera()
                    view = ViewMatrix(np.array(cam.GetPosition()), cam.GetFocalPoint(), cam.GetViewUp())
                    Object["desc"]["normalMatrix"] = np.linalg.inv((view @ Object["Matrix"])[:3, :3]).ravel().tolist()
                visible.append(
                    dict(
                        Object["desc"],
                        id=oid,
                        matrix=Object["Clip_Matrix"].T.flatten().tolist(),
                        size=Object["Size"],
                        width=Object["Line_Width"],
                        layer=Object["Layer"],
                        overlay=Object["Screen"],
                        alpha=bool(Object["Translucent"]),
                    )
                )
        for actor in set(self._GPU_Cache) - Active:
            oid = self._GPU_Cache.pop(actor)[1]
            self._Objects.pop(oid, None)
            self._Actor_Map.pop(oid, None)
            self._Geometry_Cache.pop(actor, None)
        self.resources = resources
        visible.sort(key=lambda o: (o["layer"], o["overlay"], o["alpha"]))
        self.extra["scene"] = [self._Clear_Color, visible]
        self.dirty()
        return True

    def Delete_Object(self, Object_Id):
        self._Objects.pop(Object_Id)
        self._Actor_Map.pop(Object_Id, None)
        for actor, (_, oid) in tuple(self._GPU_Cache.items()):
            if oid == Object_Id:
                self._GPU_Cache.pop(actor)
                self._Geometry_Cache.pop(actor, None)
                break
        if "scene" in self.extra:
            bg, items = self.extra["scene"]
            self.extra["scene"] = [bg, [item for item in items if item["id"] != Object_Id]]
        self.resources = {
            item["desc"][k]
            for item in self._Objects.values()
            for k in ("points", "colors", "uv", "texture", "normals")
            if k in item["desc"]
        }
        self.dirty()
