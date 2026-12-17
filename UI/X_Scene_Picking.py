import numpy as np
from . import X_Scene_Kernels as CPU
from .X_Scene_LOD import _Scene_Cloud_Index

class Subset_Pick_Index:
    def __init__(self,Index,Ids):
        self._Index=Index
        self._Ids=Ids
    def Select(self,Matrix,Size,Budget,Spacing=1.4,Click=None):
        Global=self._Index.Select(Matrix,Size,Budget,Spacing,Click)
        Local=np.searchsorted(self._Ids,Global)
        Valid=Local<len(self._Ids)
        Local=Local[Valid]
        Global=Global[Valid]
        return Local[self._Ids[Local]==Global]

class Native_ROI_Pick_Index:
    def __init__(self,Index,Click):
        self._Index=Index
        self._Click=Click
    def Select(self,Matrix,Size,Budget,Spacing=1.4,Click=None):
        return self._Index.Select(Matrix,Size,Budget,Spacing,Click,Also=self._Click)

def Pick_View(Index):
    View=getattr(Index,'_Direct_Pick_View',None)
    if View is None:
        View=Scene_Pick_Index.__new__(Scene_Pick_Index)
        View.__dict__.update(Index.__dict__)
        Index._Direct_Pick_View=View
    return View

def Subset_Index(Index,Ids):
    return Subset_Pick_Index(Pick_View(Index),Ids)

class Scene_Pick_Index(_Scene_Cloud_Index):
    def Select(self,Matrix,Size,Budget,Spacing=1.4,Click=None,Also=None):
        if Click is None:
            return super().Select(Matrix,Size,Budget,Spacing)
        if not len(self._Leaves):
            return np.empty(0,dtype=np.int64)
        Key=np.asarray(Matrix).tobytes()
        if getattr(self,'_Pick_Matrix_Key',None)!=Key:
            self._Pick_Centers=np.einsum('ij,kj->ik',self._Centers,Matrix[:,:3],optimize=False)+Matrix[:,3]
            self._Pick_Radii=np.einsum('ij,kj->ik',self._Radii,np.abs(Matrix[:,:3]),optimize=False)
            self._Pick_Matrix_Key=Key
        Centers,Radii=self._Pick_Centers,self._Pick_Radii
        W=Centers[:,3]
        Visible=W+Radii[:,3]>0
        for Axis,(Low,High) in enumerate([*Click,(-1,1)]):
            Visible&=Centers[:,Axis]-Low*W+Radii[:,Axis]+abs(Low)*Radii[:,3]>=0
            Visible&=High*W-Centers[:,Axis]+Radii[:,Axis]+abs(High)*Radii[:,3]>=0
        if Also is not None:
            for Axis,(Low,High) in enumerate(Also):
                Visible&=Centers[:,Axis]-Low*W+Radii[:,Axis]+abs(Low)*Radii[:,3]>=0
                Visible&=High*W-Centers[:,Axis]+Radii[:,Axis]+abs(High)*Radii[:,3]>=0
        Leaves=np.flatnonzero(Visible)
        return np.sort(np.concatenate([self._Leaves[Index] for Index in Leaves]),kind='stable') if len(Leaves) else np.empty(0,dtype=np.int64)
    def __init__(self,Points):
        Valid,self._Low,self._High,Cells,Keys,Combined=CPU.Cloud_Layout(Points,False)
        if not len(Valid):
            self._Low=self._High=np.zeros(3)
            self._Centers=self._Radii=np.empty((0,3))
            self._Leaves=[]
            return
        Extent=np.maximum(self._High-self._Low,1e-6)
        Order=np.argsort(Keys,kind='stable')
        Starts=np.r_[0,np.flatnonzero(np.diff(Keys[Order]))+1]
        Ends=np.r_[Starts[1:],len(Order)]
        self._Leaves=[Valid[Order[Start:End]] for Start,End in zip(Starts,Ends)]
        Centers=Cells[Order[Starts]]+.5
        self._Centers=self._Low+Centers*Extent/64
        self._Radii=np.broadcast_to(Extent/128+Extent*1e-7,self._Centers.shape)
