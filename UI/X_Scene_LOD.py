from . import X_Scene_Geometry as Scene_Geometry
from .X_Scene_Geometry import _Array_From_Numpy, _Array_To_Numpy
from . import X_Scene_Kernels as CPU
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import math
import time
import numpy as np

def _Matrix(Value):
    return np.array([[Value.GetElement(Row, Column) for Column in range(4)] for Row in range(4)])

def _Corners(Low, High):
    return np.asarray([np.where(Bits, High, Low) for Bits in product([0, 1], repeat=3)])

def _Spread_Bits(Values):
    Values = Values.astype(np.uint32) & np.uint32(31)
    Values = (Values | (Values << 8)) & np.uint32(0x0000F00F)
    Values = (Values | (Values << 4)) & np.uint32(0x000C30C3)
    return (Values | (Values << 2)) & np.uint32(0x00249249)

def _Progressive_Ids(Ids):
    # Nested spatial prefixes avoid random clumps and fixed power-of-two scan-line patterns.
    if not len(Ids):
        return Ids.copy()
    Phase = (int(Ids[0]) * 0.7548776662466927) % 1.0
    Priority = (np.arange(len(Ids), dtype=np.float64) * 0.6180339887498949 + Phase) % 1.0
    return Ids[np.argsort(Priority, kind='stable')]

def _Allocate_Points(Targets, Budget, Minimums=None):
    # Keep a point per occupied block when possible, then spend the coverage budget.
    Budget = max(0, int(Budget))
    Base = (Targets > 0).astype(np.int64) if Budget >= np.count_nonzero(Targets) else np.zeros(len(Targets), dtype=np.int64)
    if Minimums is not None and np.floor(Minimums).sum() <= Budget:
        Base = np.floor(Minimums).astype(np.int64)
    Extra = np.maximum(0, Targets - Base)
    Extra *= min(1.0, max(0, Budget - Base.sum()) / max(1.0, Extra.sum()))
    Counts = Base + np.floor(Extra).astype(np.int64)
    Remaining = min(Budget, int(np.floor(Targets.sum()))) - int(Counts.sum())
    if Remaining > 0:
        Order = np.argsort(-(Extra - np.floor(Extra)), kind='stable')
        Counts[Order[:Remaining]] += 1
    return Counts

class _Scene_Cloud_Index:
    def __init__(self, Points):
        # Spatially ordered blocks retain every original point ID for nested display samples.
        Started=time.perf_counter()
        Valid,self._Low,self._High,Cells,Keys,Combined=CPU.Cloud_Layout(Points,True)
        if not len(Valid):
            self._Centers=self._Radii=np.empty((0,3))
            self._Leaves=[]
            self._Seconds=time.perf_counter()-Started
            return
        Order=np.argsort(Combined,kind='stable')
        Ordered=Valid[Order]
        Starts=np.r_[0,np.flatnonzero(np.diff(Keys[Order]))+1]
        Ends=np.r_[Starts[1:],len(Order)]
        self._Leaves=[_Progressive_Ids(Ordered[Start:End]) for Start,End in zip(Starts,Ends)]
        self._Centers,self._Radii=CPU.Leaf_Bounds(Points,Ordered,Starts,Ends)
        self._Seconds=time.perf_counter()-Started

    def _Visible(self, Matrix, Margin=0.35, Click=None):
        Centers = self._Centers @ Matrix[:, :3].T + Matrix[:, 3]
        Radii = self._Radii @ np.abs(Matrix[:, :3]).T
        W = Centers[:, 3]
        Visible = W + Radii[:, 3] > 0
        Limits = [(-1 - Margin, 1 + Margin), (-1 - Margin, 1 + Margin), (-1, 1)]
        if Click is not None:
            Limits[0], Limits[1] = Click
        for Axis, (Low, High) in enumerate(Limits):
            Visible &= Centers[:, Axis] - Low * W + Radii[:, Axis] + abs(Low) * Radii[:, 3] >= 0
            Visible &= High * W - Centers[:, Axis] + Radii[:, Axis] + abs(High) * Radii[:, 3] >= 0
        Denominator = np.maximum(W - Radii[:, 3], 1e-6)
        Screen_Radius = (Radii[:, :2] + np.abs(Centers[:, :2] / np.maximum(W[:, None], 1e-6)) * Radii[:, 3:4]) / Denominator[:, None]
        return np.flatnonzero(Visible), Screen_Radius

    def Select(self, Matrix, Size, Budget, Spacing=1.4, Click=None):
        if Click is not None:
            Visible, Radii = self._Visible(Matrix, Click=Click)
            return np.sort(np.concatenate([self._Leaves[Index] for Index in Visible])) if len(Visible) else np.empty(0, dtype=np.int64)
        Visible, Targets, Minimums = self._Targets(Matrix, Size, Spacing)
        return self._Sample(Visible, _Allocate_Points(Targets, Budget, Minimums))

    def _Targets(self, Matrix, Size, Spacing=0.6):
        Visible, Radii = self._Visible(Matrix)
        if not len(Visible):
            return Visible, np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64)
        Counts = np.array([len(self._Leaves[Index]) for Index in Visible])
        # Isotropic footprint avoids lowering detail merely because a block rotates edge-on.
        Centers = self._Centers[Visible] @ Matrix[3, :3] + Matrix[3, 3]
        Radius = np.linalg.norm(self._Radii[Visible], axis=1)
        Scale = np.linalg.norm(Matrix[:2, :3], axis=1) * np.asarray(Size)
        Footprint = Radius[:, None] * Scale / np.maximum(Centers[:, None], 1e-6)
        Areas = np.maximum(1, Footprint[:, 0]) * np.maximum(1, Footprint[:, 1])
        Targets = np.minimum(Counts, np.maximum(1, Areas / (Spacing * Spacing)))
        # Reserve projected line coverage so sparse narrow features are not starved by surfaces.
        Extents = np.sort(self._Radii[Visible], axis=1)
        Narrow = Extents[:, 1] <= Extents[:, 2] * 0.1
        Minimums = np.where(Narrow, np.minimum(Targets, np.maximum(1, np.ceil(Footprint.max(axis=1) / Spacing))), 1.0)
        return Visible, Targets, Minimums

    def _Sample(self, Visible, Counts):
        return np.concatenate([self._Leaves[Index][:Count] for Index, Count in zip(Visible, Counts)]) if len(Visible) else np.empty(0, dtype=np.int64)

class _Scene_Cloud_Prepared:
    def __init__(self, Points):
        # Own a stable snapshot so callers may reuse acquisition buffers after preparation.
        self._Points = np.array(Points, dtype=np.float32, order='C', copy=True).reshape((-1, 3))
        self._Index = _Scene_Cloud_Index(self._Points)

def _Select_Clouds(Sequence, Items, Size, Budget, Moving):
    # Prepare complete immutable display buffers off the UI thread, at one quality level.
    Coverage = [Index._Targets(Matrix, Size) if Visible else (np.empty(0, dtype=np.int64), np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64)) for Object_Id, Index, Matrix, Visible, Points, Scalars, Previous in Items]
    Counts = _Allocate_Points(np.concatenate([Item[1] for Item in Coverage]), Budget, np.concatenate([Item[2] for Item in Coverage])) if Coverage else np.empty(0, dtype=np.int64)
    Results = []
    Offset = 0
    for (Object_Id, Index, Matrix, Visible, Points, Scalars, Previous), (Visible_Blocks, Targets, Minimums) in zip(Items, Coverage):
        Ids = Index._Sample(Visible_Blocks, Counts[Offset:Offset + len(Targets)])
        Offset += len(Targets)
        Buffers = None if Previous is not None and np.array_equal(Ids, Previous) else (np.ascontiguousarray(Points[Ids]), np.ascontiguousarray(Scalars[Ids]) if Scalars is not None else None, np.arange(len(Ids) + 1, dtype=np.int64))
        Results.append((Object_Id, Ids, Buffers))
    return Sequence, Results

class Scene_LOD_Mixin:
    @staticmethod
    def Prepare_Point_Cloud(Points):
        # Prepare full geometry and its reusable spatial index on the caller's worker thread.
        return Points if isinstance(Points, _Scene_Cloud_Prepared) else _Scene_Cloud_Prepared(Points)

    def _LOD_Init(self):
        self._LOD_Clouds = {}
        self._LOD_Executor = None
        self._LOD_Future = None
        self._LOD_Timer = None
        self._LOD_Generation = 0
        self._LOD_Request = 0
        self._LOD_Fingerprint = None
        self._LOD_Applied = None
        self._LOD_Last_Change = 0.0
        self._LOD_Closed = False

    def _LOD_Config_Validate(self, Input):
        # Validate the whole adaptive option group before Config changes any values.
        if 'Adaptive_Rendering' in Input and not isinstance(Input['Adaptive_Rendering'], (bool, np.bool_)):
            raise ValueError('Adaptive_Rendering must be True or False')
        for Name in ('Render_Max_Points', 'Render_Moving_Points'):
            Minimum = 1 if Name == 'Render_Max_Points' else 1000
            if Name in Input and (isinstance(Input[Name], (bool, np.bool_)) or not isinstance(Input[Name], (int, np.integer)) or Input[Name] < Minimum):
                raise ValueError(Name + ' must be an integer of at least ' + str(Minimum))

    def _LOD_Pool(self):
        if self._LOD_Executor is None:
            self._LOD_Executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='Native_Scene')
        return self._LOD_Executor

    def _LOD_Initial(self, Points, Colors):
        Prepared = Points if isinstance(Points, _Scene_Cloud_Prepared) else None
        Data = Prepared._Points if Prepared is not None else np.ascontiguousarray(np.asarray(Points, dtype=np.float32).reshape((-1, 3)), dtype=np.float32)
        Color_Data = None
        if Colors is not None:
            Color_Data = np.asarray(Colors)
            if Color_Data.ndim != 2 or Color_Data.shape[0] != len(Data) or Color_Data.shape[1] < 3:
                raise ValueError('Colors must have one RGB triplet per point')
            if Color_Data.size and Color_Data.max() <= 1.0:
                Color_Data = Color_Data * 255.0
            Color_Data = np.asarray(np.clip(Color_Data[:, :3], 0, 255), dtype=np.uint8)
        Ids = None
        if self._Adaptive_Rendering and Prepared is not None:
            # Present the first complete view atomically instead of growing a coarse preview.
            Ids = np.empty(0, dtype=np.int64)
        Display_Points = Data if Ids is None else Data[Ids]
        Display_Colors = Color_Data if Color_Data is None or Ids is None else Color_Data[Ids]
        Poly = self._Point_Cloud_Poly_Data(Display_Points)
        if Poly is not None and Display_Colors is not None:
            Scalars = _Array_From_Numpy(np.ascontiguousarray(Display_Colors), deep=True)
            Scalars.SetName('Colors')
            Poly.GetPointData().SetScalars(Scalars)
        return Data, Color_Data, Poly, Prepared, Ids

    def _LOD_Register(self, Object_Id, Prepared=None, Ids=None):
        Object = self._Objects[Object_Id]
        Record = {'Index': Prepared._Index if Prepared is not None else None, 'Preparing': None, 'Bounds': None, 'Ids': Ids, 'Scalars': Object['Data'].get('Colors'), 'Scalar_Name': 'Colors', 'Failed': False, 'Pending': Ids is not None, 'Display_Buffers': None}
        self._LOD_Clouds[Object_Id] = Record
        if Record['Pending']:
            Object['Actor'].SetVisibility(False)
        self._LOD_Generation += 1
        if self._Adaptive_Rendering:
            if Record['Index'] is not None:
                self._LOD_Create_Bounds(Object_Id)
            else:
                Record['Preparing'] = self._LOD_Pool().submit(_Scene_Cloud_Index, Object['Data']['Points'])
        self._LOD_Wake()

    def _LOD_Create_Bounds(self, Object_Id):
        Record = self._LOD_Clouds[Object_Id]
        if Record['Bounds'] is not None or Record['Index'] is None or not Record['Index']._Leaves:
            return
        Index = Record['Index']
        Mapper = Scene_Geometry.Mapper()
        Mapper.SetInputData(self._Point_Cloud_Poly_Data(_Corners(Index._Low, Index._High)))
        Actor = Scene_Geometry.Actor()
        Actor.SetMapper(Mapper)
        Actor.GetProperty().SetOpacity(0.0)
        Actor.PickableOff()
        self._Renderer.AddActor(Actor)
        Record['Bounds'] = Actor
        self._LOD_Sync_Bounds()

    def _LOD_Sync_Bounds(self):
        for Object_Id, Record in self._LOD_Clouds.items():
            if Record['Bounds'] is not None and Object_Id in self._Objects:
                Actor = self._Objects[Object_Id]['Actor']
                Record['Bounds'].SetUserMatrix(Actor.GetMatrix())
                Record['Bounds'].SetVisibility(self._Objects[Object_Id]['Visible'] if Record['Pending'] else Actor.GetVisibility())

    def _LOD_Object_Bounds(self, Object_Id):
        Record = self._LOD_Clouds.get(Object_Id)
        if Record is not None and Record['Bounds'] is not None:
            self._LOD_Sync_Bounds()
            return Record['Bounds'].GetBounds()
        Actor = self._Objects.get(Object_Id, {}).get('Actor')
        return Actor.GetBounds() if Actor is not None else None

    def _LOD_Local_Center(self, Actor):
        for Object_Id, Record in self._LOD_Clouds.items():
            if self._Objects[Object_Id]['Actor'] is Actor and Record['Index'] is not None and Record['Index']._Leaves:
                return ((Record['Index']._Low + Record['Index']._High) * 0.5).tolist()
        return None

    def _LOD_Scalars(self, Object_Id, Values, Name):
        Record = self._LOD_Clouds.get(Object_Id)
        if Record is None:
            return Values
        Record['Scalars'] = Values
        Record['Scalar_Name'] = Name
        self._LOD_Generation += 1
        return Values if Record['Ids'] is None else Values[Record['Ids']]

    def _LOD_Apply(self, Object_Id, Ids, Buffers=None):
        Record = self._LOD_Clouds[Object_Id]
        Object = self._Objects[Object_Id]
        if not Record['Pending'] and Ids is not None and Record['Ids'] is not None and np.array_equal(Ids, Record['Ids']):
            return
        Points = Object['Data']['Points']
        if Buffers is None:
            Poly = self._Point_Cloud_Poly_Data(Points if Ids is None else Points[Ids])
        else:
            GL_Points = Scene_Geometry.Points()
            GL_Points.SetData(_Array_From_Numpy(Buffers[0], deep=False))
            Cells = Scene_Geometry.Cells()
            Cells.SetData(_Array_From_Numpy(Buffers[2], deep=False), _Array_From_Numpy(Buffers[2][:-1], deep=False))
            Poly = Scene_Geometry.Poly()
            Poly.SetPoints(GL_Points)
            Poly.SetVerts(Cells)
        if Poly is None:
            raise RuntimeError('Could not prepare cloud display geometry')
        if Record['Scalars'] is not None:
            Values = Buffers[1] if Buffers is not None else Record['Scalars'] if Ids is None else Record['Scalars'][Ids]
            Scalars = _Array_From_Numpy(np.ascontiguousarray(Values), deep=Buffers is None)
            Scalars.SetName(Record['Scalar_Name'])
            Poly.GetPointData().SetScalars(Scalars)
        Object['Actor'].GetMapper().SetInputData(Poly)
        Record['Ids'] = Ids
        Record['Display_Buffers'] = Buffers
        if Record['Pending']:
            Object['Actor'].SetVisibility(Object['Visible'])
            Record['Pending'] = False

    def _LOD_Config_Changed(self):
        if self._LOD_Closed:
            return
        self._LOD_Generation += 1
        self._LOD_Fingerprint = None
        self._LOD_Applied = None
        for Object_Id, Record in self._LOD_Clouds.items():
            if self._Adaptive_Rendering:
                if Record['Index'] is not None:
                    self._LOD_Create_Bounds(Object_Id)
                elif Record['Preparing'] is None and not Record['Failed']:
                    Record['Preparing'] = self._LOD_Pool().submit(_Scene_Cloud_Index, self._Objects[Object_Id]['Data']['Points'])
            elif Record['Ids'] is not None:
                self._LOD_Apply(Object_Id, None)
        self._LOD_Wake()

    def _LOD_Visible(self):
        if self._LOD_Closed or self._Destroyed or not self._Display or self._Renderer is None or self._Render_Window is None:
            return False
        try:
            return self._Frame is not None and self._Frame.IsShownOnScreen()
        except Exception:
            return False

    def _LOD_Wake(self):
        if self._LOD_Timer is None and not self._LOD_Closed and self._Adaptive_Rendering and self._LOD_Clouds:
            self._LOD_Timer = self._Wx_Call_Later(16, self._LOD_Tick)

    def _LOD_Snapshot(self):
        self._LOD_Sync_Bounds()
        Size = tuple(self._Render_Window.GetSize())
        Camera = self._Renderer.GetActiveCamera()
        Projection = _Matrix(Camera.GetCompositeProjectionTransformMatrix(Size[0] / max(1, Size[1]), -1, 1))
        Items = []
        for Object_Id, Record in self._LOD_Clouds.items():
            if Record['Index'] is not None:
                Actor = self._Objects[Object_Id]['Actor']
                Visible = self._Objects[Object_Id]['Visible'] if Record['Pending'] else bool(Actor.GetVisibility())
                Items.append((Object_Id, Record['Index'], Projection @ _Matrix(Actor.GetMatrix()), Visible, self._Objects[Object_Id]['Data']['Points'], Record['Scalars'], Record['Ids']))
        Fingerprint = (Size, Projection.tobytes(), self._LOD_Generation, int(self._Render_Max_Points), int(self._Render_Moving_Points), tuple((Item[0], Item[2].tobytes(), Item[3]) for Item in Items))
        return Fingerprint, Items, Size

    def _LOD_Tick(self):
        self._LOD_Timer = None
        if not self._LOD_Visible() or not self._Adaptive_Rendering:
            return
        try:
            for Object_Id, Record in self._LOD_Clouds.items():
                Future = Record['Preparing']
                if Future is not None and Future.done():
                    Record['Preparing'] = None
                    try:
                        Record['Index'] = Future.result()
                        self._LOD_Create_Bounds(Object_Id)
                        self._LOD_Generation += 1
                    except Exception as Error:
                        Record['Failed'] = True
                        self._GUI.Error('Scene -> adaptive index -> ' + str(Error))
            Fingerprint, Items, Size = self._LOD_Snapshot()
            Now = time.perf_counter()
            if Fingerprint != self._LOD_Fingerprint:
                self._LOD_Request += 1
                self._LOD_Fingerprint = Fingerprint
                self._LOD_Last_Change = Now
            Moving = False
            Desired = (self._LOD_Request, Moving, self._LOD_Generation)
            if self._LOD_Future is not None and self._LOD_Future.done():
                Future, self._LOD_Future = self._LOD_Future, None
                Sequence, Results = Future.result()
                if Sequence[2] == self._LOD_Generation:
                    for Object_Id, Ids, Buffers in Results:
                        self._LOD_Apply(Object_Id, Ids, Buffers)
                    self._LOD_Applied = Sequence
                    self._Render_Soon()
            if self._LOD_Future is None and self._LOD_Applied != Desired and Items:
                Budget = int(self._Render_Max_Points)
                self._LOD_Future = self._LOD_Pool().submit(_Select_Clouds, Desired, Items, Size, Budget, Moving)
        except Exception as Error:
            self._GUI.Error('Scene -> adaptive display -> ' + str(Error))
            self._LOD_Applied = (self._LOD_Request, False, self._LOD_Generation)
        finally:
            self._LOD_Wake()

    def _LOD_Pick_Begin(self, X, Y):
        # Preserve the existing GL pickers, using full-resolution nearby source candidates.
        Saved, Mapping = [], {}
        if not self._Adaptive_Rendering or not self._LOD_Clouds:
            return Saved, Mapping
        Fingerprint, Items, Size = self._LOD_Snapshot()
        Tolerance = 0.015 * math.hypot(*Size) * 2
        Click = [((X - Tolerance) * 2 / max(1, Size[0]) - 1, (X + Tolerance) * 2 / max(1, Size[0]) - 1), ((Y - Tolerance) * 2 / max(1, Size[1]) - 1, (Y + Tolerance) * 2 / max(1, Size[1]) - 1)]
        try:
            for Object_Id, Index, Matrix, Visible, Points, Scalars, Previous in Items:
                Object = self._Objects[Object_Id]
                if not Visible or not Object['Actor'].GetPickable() or self._LOD_Clouds[Object_Id]['Ids'] is None:
                    continue
                Ids = Index.Select(Matrix, Size, 1, Click=Click)
                Mapper = Object['Actor'].GetMapper()
                Saved.append((Mapper, Mapper.GetInput()))
                Mapping[Object_Id] = Ids
                Mapper.SetInputData(self._Point_Cloud_Poly_Data(Object['Data']['Points'][Ids]))
            return Saved, Mapping
        except Exception:
            self._LOD_Pick_End(Saved)
            raise

    def _LOD_Pick_End(self, Saved):
        for Mapper, Poly in Saved:
            Mapper.SetInputData(Poly)

    def _LOD_Remove(self, Object_Id):
        Record = self._LOD_Clouds.pop(Object_Id, None)
        if Record is not None:
            if Record['Preparing'] is not None:
                Record['Preparing'].cancel()
            if Record['Bounds'] is not None and self._Renderer is not None:
                self._Renderer.RemoveActor(Record['Bounds'])
            self._LOD_Generation += 1
        if not self._LOD_Clouds:
            self._Wx_Cancel_Timer(self._LOD_Timer)
            self._LOD_Timer = None
            if self._LOD_Future is not None:
                self._LOD_Future.cancel()
                self._LOD_Future = None

    def _LOD_Clear(self):
        for Object_Id in list(self._LOD_Clouds):
            self._LOD_Remove(Object_Id)
        self._LOD_Applied = None
        self._LOD_Fingerprint = None

    def _LOD_Close(self):
        self._LOD_Closed = True
        self._LOD_Clear()
        self._Wx_Cancel_Timer(self._LOD_Timer)
        self._LOD_Timer = None
        if self._LOD_Executor is not None:
            self._LOD_Executor.shutdown(wait=False, cancel_futures=True)
            self._LOD_Executor = None
