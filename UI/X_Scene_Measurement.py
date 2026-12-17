from . import X_Scene_Geometry as Scene_Geometry
from .X_Scene_Geometry import _Array_From_Numpy, _Array_To_Numpy
from . import X_Scene_Kernels as CPU
from copy import deepcopy
import math
import numpy as np

class Scene_Measurement_Mixin:
    def Measurement_Set(self, Items=None, Render=True):
        # Transient world annotations never become editable or pickable scene objects.
        Prepared = deepcopy([] if Items is None else Items)
        if not isinstance(Prepared, list):
            raise ValueError('Measurements must be a list')
        for Item in Prepared:
            if not isinstance(Item, dict):
                raise ValueError('Measurement must be a dictionary')
            Points = np.asarray(Item.get('Points', []), dtype=np.float64)
            if Points.ndim != 2 or Points.shape[1] != 3 or not len(Points) or not np.all(np.isfinite(Points)):
                raise ValueError('Measurement points must be finite world XYZ coordinates')
            for Key, Default in [('Thickness', 2), ('Font_Size', 12)]:
                Value = float(Item.get(Key, Default))
                if not math.isfinite(Value) or Value <= 0:
                    raise ValueError('Measurement ' + Key + ' must be positive')
        Actors = []
        try:
            for Item in Prepared:
                Points = np.asarray(Item['Points'], dtype=np.float64)
                Color = self._RGB(Item.get('Color', '#ffffff'))
                if len(Points):
                    Paths = [Points] if len(Points) > 1 else [np.array([Points[0] - Axis, Points[0] + Axis]) for Axis in np.eye(3) * 0.5]
                    if Item.get('Dimension', False):
                        Length = float(np.sum(np.linalg.norm(np.diff(Points, axis=0), axis=1)))
                        Size = max(Length * 0.035, 1e-9)
                        for End, Neighbors in [(Points[0], Points[1:]), (Points[-1], Points[-2::-1])]:
                            Neighbor = next((Point for Point in Neighbors if np.linalg.norm(Point - End) > 1e-12), None)
                            if Neighbor is None:
                                continue
                            Direction = Neighbor - End
                            Direction /= np.linalg.norm(Direction)
                            Axis = np.eye(3)[int(np.argmin(np.abs(Direction)))]
                            Side = np.cross(Direction, Axis)
                            Side /= np.linalg.norm(Side)
                            Paths.append(np.array([End + Size * Direction + Size * 0.4 * Side, End, End + Size * Direction - Size * 0.4 * Side]))
                            Side = np.cross(Direction, Side)
                            Paths.append(np.array([End + Size * Direction + Size * 0.4 * Side, End, End + Size * Direction - Size * 0.4 * Side]))
                    Vertices, Cells = Scene_Geometry.Points(), Scene_Geometry.Cells()
                    for Path in Paths:
                        Cells.InsertNextCell(len(Path))
                        for Point in Path:
                            Cells.InsertCellPoint(Vertices.InsertNextPoint(*Point))
                    Data = Scene_Geometry.Poly()
                    Data.SetPoints(Vertices)
                    Data.SetLines(Cells)
                    Mapper = Scene_Geometry.Mapper()
                    Mapper.SetInputData(Data)
                    Actor = Scene_Geometry.Actor()
                    Actor.SetMapper(Mapper)
                    Actor.GetProperty().SetColor(*Color)
                    Actor.GetProperty().SetLineWidth(float(Item.get('Thickness', 2)))
                    Actor.PickableOff()
                    Actors.append(Actor)
                Text = str(Item.get('Text', ''))
                if Text:
                    Label = Scene_Geometry.Billboard()
                    Label.SetInput(Text)
                    Label.SetPosition(*(np.mean(Points, axis=0) if len(Points) == 2 else Points[len(Points) // 2]))
                    Label.PickableOff()
                    Style = Label.GetTextProperty()
                    Style.SetColor(*Color)
                    Style.SetFontSize(int(Item.get('Font_Size', 12)))
                    Style.SetBold(str(Item.get('Font_Weight', 'Normal')).lower() == 'bold')
                    Style.SetBackgroundColor(*self._RGB(Item.get('Background', '#202020')))
                    Style.SetBackgroundOpacity(0.85)
                    Actors.append(Label)
            self._Measurement_Clear()
            for Actor in Actors:
                self._Renderer.AddViewProp(Actor)
            self._Measurement_Actors = Actors
            self._Measurement_Items = Prepared
            if Render:
                self.Refresh(Render=True)
            return True
        except:
            for Actor in Actors:
                self._Renderer.RemoveViewProp(Actor)
            raise

    def _Measurement_Clear(self):
        for Actor in getattr(self, '_Measurement_Actors', []):
            self._Renderer.RemoveViewProp(Actor)
        self._Measurement_Actors = []
        self._Measurement_Items = []
