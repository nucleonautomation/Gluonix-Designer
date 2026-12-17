"""Scene-owned geometry, transforms, camera and exact source-point queries."""
from types import SimpleNamespace
import math
import numpy as np
from . import X_Scene_Kernels as CPU
from .X_Scene_Primitives import _Primitive_Asset

Unsigned_Char = 3

def Euler_Matrix(X,Y,Z):
    X,Y,Z=np.radians([X,Y,Z])
    CX,SX=math.cos(X),math.sin(X)
    CY,SY=math.cos(Y),math.sin(Y)
    CZ,SZ=math.cos(Z),math.sin(Z)
    return np.array([[CZ*CY-SZ*SX*SY,-SZ*CX,CZ*SY+SZ*SX*CY],[SZ*CY+CZ*SX*SY,CZ*CX,SZ*SY-CZ*SX*CY],[-CX*SY,SX,CX*CY]])

def Euler_Angles(Matrix):
    X=math.asin(float(np.clip(Matrix[2,1],-1,1)))
    if abs(math.cos(X))<1e-7:
        from scipy.spatial.transform import Rotation
        Y,X,Z=Rotation.from_matrix(Matrix).as_euler('yxz',degrees=True)
        return X,Y,Z
    Y=math.atan2(-Matrix[2,0],Matrix[2,2])
    Z=math.atan2(-Matrix[0,1],Matrix[1,1])
    return tuple(np.degrees([X,Y,Z]))

def Axis_Matrix(Axis,Angle):
    Axis=np.asarray(Axis,dtype=float)
    Axis/=np.linalg.norm(Axis)
    X,Y,Z=Axis
    Cross=np.array([[0,-Z,Y],[Z,0,-X],[-Y,X,0]])
    Value=math.radians(Angle)
    return np.eye(3)*math.cos(Value)+np.outer(Axis,Axis)*(1-math.cos(Value))+Cross*math.sin(Value)

def Values(Args):
    return tuple(Args[0]) if len(Args)==1 and hasattr(Args[0],'__len__') and not isinstance(Args[0],(str,bytes)) else tuple(Args)

def Ray_Candidates(Position,Start,Ray,Tolerance):
    Dominant=int(np.argmax(np.abs(Ray)))
    Main=Position[:,Dominant].astype(float)-Start[Dominant]
    Keep=np.ones(len(Position),dtype=bool)
    for Axis in range(3):
        if Axis==Dominant:
            continue
        Ratio=Ray[Axis]/Ray[Dominant]
        Offset=Position[:,Axis].astype(float)-Start[Axis]
        Roundoff=64*np.finfo(float).eps*(np.abs(Offset)+np.abs(Main*Ratio)+abs(Start[Axis])+abs(Start[Dominant]*Ratio)+1)
        Keep&=np.abs(Offset-Main*Ratio)<=Tolerance*(1+abs(Ratio))+Roundoff
    return np.flatnonzero(Keep)

class State:
    def __init__(self):
        self._Values={}
        self._Time=0
    def Modified(self):
        self._Time+=1
    def GetMTime(self):
        return self._Time
    def __getattr__(self,Name):
        if Name.startswith('Set'):
            def Set(*Args):
                Value=Values(Args)
                Previous=self._Values.get(Name[3:])
                try:
                    Same=Previous is not None and Previous==Value
                    if Same:
                        return
                except (ValueError,TypeError):
                    pass
                self._Values[Name[3:]]=Value
                self.Modified()
            return Set
        if Name.startswith('Get') and Name[3:] in self._Values:
            def Get():
                Value=self._Values[Name[3:]]
                return Value[0] if len(Value)==1 else Value
            return Get
        if Name.endswith(('On','Off')):
            def Toggle():
                Key=Name[:-2] if Name.endswith('On') else Name[:-3]
                Value=(Name.endswith('On'),)
                if self._Values.get(Key)==Value:
                    return
                self._Values[Key]=Value
                self.Modified()
            return Toggle
        raise AttributeError(type(self).__name__+'.'+Name)

class Array(State):
    def __init__(self,Data=None,**Kwargs):
        super().__init__()
        self._Data=np.asarray([] if Data is None else Data)
    def SetNumberOfComponents(self,Count):
        self._Components=Count
    def InsertNextTuple3(self,*Args):
        self._Data=np.append(self._Data,Args).reshape(-1,3)
    def GetNumberOfTuples(self):
        return len(self._Data)

def _Array_From_Numpy(Data,**Kwargs):
    return Array(np.array(Data,copy=Kwargs.get('deep',False)))

def _Array_To_Numpy(Value):
    return Value._Data


class Points(State):
    def __init__(self):
        super().__init__()
        self._Array=Array(np.empty((0,3),dtype=np.float32))
    def SetData(self,Data):
        self._Array=Data
        self.Modified()
    def GetData(self):
        return self._Array
    def InsertNextPoint(self,*Args):
        self._Array._Data=np.vstack((self._Array._Data,np.asarray(Values(Args),dtype=self._Array._Data.dtype)))
        self.Modified()
        return len(self._Array._Data)-1
    def SetNumberOfPoints(self,Count):
        self._Array=Array(np.zeros((Count,3),dtype=self._Array._Data.dtype))
    def SetPoint(self,Index,*Args):
        self._Array._Data[Index]=Values(Args)
        self.Modified()
    def GetPoint(self,Index):
        return tuple(self._Array._Data[Index])
    def GetNumberOfPoints(self):
        return len(self._Array._Data)

class Cells(State):
    def __init__(self):
        super().__init__()
        self._Cells=[]
    def InsertNextCell(self,Value):
        self._Cells.append(list(Value._Ids) if isinstance(Value,Cell) else [])
    def InsertCellPoint(self,Value):
        self._Cells[-1].append(int(Value))
    def SetData(self,Offsets,Connectivity):
        A=Offsets._Data
        self._Offsets=Offsets
        self._Connectivity=Connectivity
        self._Cells=[] if len(A)>1 and np.all(np.diff(A)==1) else [Connectivity._Data[A[Index]:A[Index+1]].tolist() for Index in range(len(A)-1)]
    def SetNumberOfCells(self,Count):
        self._Cells=[[] for Index in range(Count)]
    def Reset(self):
        self._Cells=[]

class Cell:
    def __init__(self):
        self._Ids=[]
    def GetPointIds(self):
        return self
    def SetNumberOfIds(self,Count):
        self._Ids=[0]*Count
    def SetId(self,Index,Value):
        while len(self._Ids)<=Index:
            self._Ids.append(0)
        self._Ids[Index]=Value

class Point_Data:
    def __init__(self):
        self._Scalars=None
        self._Normals=None
    def SetScalars(self,Value):
        self._Scalars=Value
    def GetScalars(self):
        return self._Scalars
    def GetNormals(self):
        return self._Normals

class Poly(State):
    def __init__(self):
        super().__init__()
        self._Points=Points()
        self._Verts=Cells()
        self._Lines=Cells()
        self._Polys=Cells()
        self._Point_Data=Point_Data()
        self._Cell_Data=Point_Data()
    def SetPoints(self,Value):
        self._Points=Value
        self.Modified()
    def GetPoints(self):
        return self._Points
    def GetPoint(self,Index):
        return self._Points.GetPoint(Index)
    def GetNumberOfPoints(self):
        return self._Points.GetNumberOfPoints()
    def GetPointData(self):
        return self._Point_Data
    def GetCellData(self):
        return self._Cell_Data
    def SetVerts(self,Value):
        self._Verts=Value
        self.Modified()
    def SetLines(self,Value):
        self._Lines=Value
        self.Modified()
    def SetPolys(self,Value):
        self._Polys=Value
        self.Modified()
    def GetBounds(self):
        Key=(self._Time,self._Points.GetMTime())
        if getattr(self,'_Bounds_Key',None)==Key:
            return self._Bounds
        Data=self._Points._Array._Data
        self._Bounds=CPU.Point_Bounds(Data)
        self._Bounds_Key=Key
        return self._Bounds

class Source(State):
    def __init__(self,Kind):
        super().__init__()
        self._Kind=Kind
        self._Values.update({'Center':(0,0,0),'XLength':(1,),'YLength':(1,),'ZLength':(1,),'Radius':(.5,),'Height':(1,),'Resolution':(24,), 'Point1':(-.5,0,0),'Point2':(.5,0,0)})
    def GetOutputPort(self):
        return self
    def Update(self):
        return self.GetOutput()
    def GetOutput(self):
        if getattr(self,'_Cached_Time',None)==self._Time:
            return self._Cached_Output
        Kind=self._Kind
        Name=Kind
        Scale=np.ones(3)
        if Kind=='Cube':
            Scale=np.array([self.GetXLength(),self.GetYLength(),self.GetZLength()])
        elif Kind=='Sphere':
            Name='Sphere_'+str(self._Values.get('PhiResolution',(24,))[0])+'_'+str(self._Values.get('ThetaResolution',(24,))[0])
            Scale[:]=self.GetRadius()
        elif Kind=='Cylinder':
            Name='Cylinder_'+str(self.GetResolution())
            Scale=np.array([self.GetRadius(),self.GetHeight(),self.GetRadius()])
        elif Kind=='Arrow':
            Name='Arrow_'+str(self._Values.get('ShaftResolution',(6,))[0])+'_'+str(self._Values.get('TipResolution',(6,))[0])
        Mesh=_Primitive_Asset(Name)
        if Mesh is not None:
            Data=np.array(Mesh['Points'],dtype=float)*Scale
            if Kind=='Arrow':
                Count=4*self._Values['ShaftResolution'][0]
                Tip_Length=self._Values.get('TipLength',(.35,))[0]
                Data[:Count,0]*=(1-Tip_Length)/.5
                Data[:Count,1:]*=self._Values.get('ShaftRadius',(.03,))[0]
                Data[Count:,0]=1-Tip_Length+(Data[Count:,0]-.5)*Tip_Length/.5
                Data[Count:,1:]*=self._Values.get('TipRadius',(.1,))[0]
            Result=Poly()
            Result._Points._Array=Array((Data+np.array(self.GetCenter())).astype(np.float32))
            Result._Polys._Cells=[Cell[:] for Cell in Mesh['Cells']]
            Result._Primitive_Triangles=Mesh['Triangles']
            if len(Mesh['Normals']):
                Normals=np.asarray(Mesh['Normals'],float)/Scale
                Normals/=np.maximum(np.linalg.norm(Normals,axis=1,keepdims=True),1e-12)
                Result._Point_Data._Normals=Array(Normals.astype(np.float32))
            self._Cached_Time=self._Time
            self._Cached_Output=Result
            return Result
        if Kind=='Line':
            Result=Poly()
            Result._Points._Array=Array(np.array([self.GetPoint1(),self.GetPoint2()]))
            Result._Lines._Cells=[[0,1]]
            self._Cached_Time=self._Time
            self._Cached_Output=Result
            return Result
        import trimesh
        if Kind=='Cube':
            Mesh=trimesh.creation.box(extents=[self.GetXLength(),self.GetYLength(),self.GetZLength()])
        elif Kind=='Sphere':
            Phi_Count=self._Values.get('PhiResolution',(24,))[0]
            Theta_Count=self._Values.get('ThetaResolution',(24,))[0]
            Phi=np.linspace(0,np.pi,Phi_Count)
            Theta=np.arange(Theta_Count)*2*np.pi/Theta_Count
            Vertices=np.array([[self.GetRadius()*np.sin(P)*np.cos(T),self.GetRadius()*np.sin(P)*np.sin(T),self.GetRadius()*np.cos(P)] for T in Theta for P in Phi])
            Faces=[]
            for T in range(Theta_Count):
                for P in range(Phi_Count-1):
                    A=T*Phi_Count+P
                    B=((T+1)%Theta_Count)*Phi_Count+P
                    Faces.extend([[A,B,B+1],[A,B+1,A+1]])
            Mesh=trimesh.Trimesh(vertices=Vertices,faces=Faces,process=False)
        elif Kind=='Cylinder':
            Mesh=trimesh.creation.cylinder(radius=self.GetRadius(),height=self.GetHeight(),sections=self.GetResolution())
            Mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[1,0,0]))
        elif Kind=='Line':
            Poly_Data=Poly()
            Poly_Data._Points._Array=Array(np.array([self.GetPoint1(),self.GetPoint2()]))
            Poly_Data._Lines._Cells=[[0,1]]
            return Poly_Data
        elif Kind=='Arrow':
            Tip_Length=self._Values.get('TipLength',(.35,))[0]
            Shaft_Length=1-Tip_Length
            Mesh=trimesh.creation.cylinder(radius=self._Values.get('ShaftRadius',(.03,))[0],height=Shaft_Length,sections=self._Values.get('ShaftResolution',(6,))[0])
            Mesh.apply_translation([0,0,Shaft_Length*.5])
            Tip=trimesh.creation.cone(radius=self._Values.get('TipRadius',(.1,))[0],height=Tip_Length,sections=self._Values.get('TipResolution',(6,))[0])
            Tip.apply_translation([0,0,Shaft_Length])
            Mesh=trimesh.util.concatenate([Mesh,Tip])
            Mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[0,1,0]))
        else:
            Mesh=trimesh.load(self._Values['FileName'][0],force='mesh')
        Mesh.apply_translation(self.GetCenter())
        Result=Poly()
        Result._Points._Array=Array(np.asarray(Mesh.vertices,dtype=np.float32))
        Result._Polys._Cells=np.asarray(Mesh.faces).tolist()
        self._Cached_Time=self._Time
        self._Cached_Output=Result
        return Result

class Mapper(State):
    def __init__(self):
        super().__init__()
        self._Input=None
        self._Values['ScalarVisibility']=(False,)
    def SetInputData(self,Value):
        self._Input=Value
        self.Modified()
    SetInputConnection=SetInputData
    def GetInput(self):
        return self._Input.GetOutput() if hasattr(self._Input,'GetOutput') else self._Input
    def GetInputAlgorithm(self):
        return self._Input
    def Update(self):
        return self.GetInput()
    def SetScalarModeToUsePointData(self):
        self._Values['ScalarMode']=('Point',)
    def SetScalarModeToUseCellData(self):
        self._Values['ScalarMode']=('Cell',)

class Matrix:
    def __init__(self,Data=None):
        self._Data=np.eye(4) if Data is None else np.asarray(Data,dtype=float).reshape(4,4)
    def Identity(self):
        self._Data=np.eye(4)
    def GetElement(self,Row,Column):
        return float(self._Data[Row,Column])
    def SetElement(self,Row,Column,Value):
        self._Data[Row,Column]=Value
    def DeepCopy(self,Value):
        self._Data=np.array(Value._Data if isinstance(Value,Matrix) else Value,dtype=float).reshape(4,4)
    def MultiplyPoint(self,Point):
        return tuple(self._Data@Point)
    def Invert(self):
        self._Data=np.linalg.inv(self._Data)

class Transform:
    def __init__(self):
        self._Matrix=Matrix()
    def SetMatrix(self,Value):
        self._Matrix.DeepCopy(Value)
    def GetMatrix(self):
        return self._Matrix
    def GetOrientation(self):
        return Euler_Angles(self._Matrix._Data[:3,:3])
    def TransformPoint(self,Point):
        return tuple((self._Matrix._Data@np.r_[Point,1])[:3])

class Property(State):
    def __init__(self):
        super().__init__()
        self._Values.update({'Color':(1,1,1),'Opacity':(1.,),'PointSize':(1.,),'LineWidth':(1.,),'Representation':('Surface',)})
    def SetRepresentationToWireframe(self):
        self.SetRepresentation('Wireframe')
    def SetRepresentationToSurface(self):
        self.SetRepresentation('Surface')
    def DeepCopy(self,Value):
        self._Values=dict(Value._Values)
    def SetFontFamilyToCourier(self):
        self._Values['FontFamily']=('Courier',)
    def SetFontFamilyToTimes(self):
        self._Values['FontFamily']=('Times',)
    def SetFontFamilyToArial(self):
        self._Values['FontFamily']=('Arial',)
    def SetJustificationToCentered(self):
        self._Values['Justification']=('Center',)
    def SetVerticalJustificationToCentered(self):
        self._Values['VerticalJustification']=('Center',)

class Actor(State):
    def __init__(self):
        super().__init__()
        self._Mapper=None
        self._Property=Property()
        self._User_Matrix=None
        self._Values.update({'Position':(0.,0.,0.),'Orientation':(0.,0.,0.),'Scale':(1.,1.,1.),'Origin':(0.,0.,0.),'Visibility':(True,),'Pickable':(True,)})
    def SetMapper(self,Value):
        self._Mapper=Value
    def GetMapper(self):
        return self._Mapper
    def GetProperty(self):
        return self._Property
    def GetUserMatrix(self):
        return self._User_Matrix
    def SetUserMatrix(self,Value):
        self._User_Matrix=Value
    def SetUserTransform(self,Value):
        self._User_Matrix=Value.GetMatrix()
    def GetMatrix(self,Output=None):
        Key=(self.GetPosition(),self.GetOrientation(),self.GetScale(),self.GetOrigin(),None if self._User_Matrix is None else self._User_Matrix._Data.tobytes())
        if getattr(self,'_Actor_Matrix_Key',None)==Key:
            Value=self._Actor_Matrix_Value
            if Output is not None:
                if isinstance(Output,Matrix):
                    Output.DeepCopy(Value)
                else:
                    Output[:]=Value._Data.ravel().tolist()
            return Value
        X,Y,Z=self.GetOrientation()
        Basis=Euler_Matrix(X,Y,Z)@np.diag(self.GetScale())
        Result=np.eye(4)
        Result[:3,:3]=Basis
        Origin=np.array(self.GetOrigin())
        Result[:3,3]=np.array(self.GetPosition())+Origin-Basis@Origin
        Value=Matrix(Result if self._User_Matrix is None else self._User_Matrix._Data@Result)
        self._Actor_Matrix_Key=Key
        self._Actor_Matrix_Value=Value
        if Output is not None:
            if isinstance(Output,Matrix):
                Output.DeepCopy(Value)
            else:
                Output[:]=Value._Data.ravel().tolist()
        return Value
    def GetBounds(self):
        from itertools import product
        Bounds=np.asarray(self._Mapper.GetInput().GetBounds()).reshape(3,2)
        Bounds_Key=(tuple(Bounds.ravel()),self.GetMatrix()._Data.tobytes())
        if getattr(self,'_Actor_Bounds_Key',None)==Bounds_Key:
            return self._Actor_Bounds_Value
        if not np.isfinite(Bounds).all():
            Order=np.array([[1,1,1],[1,0,1],[0,0,1],[0,1,1],[1,1,0],[1,0,0],[0,0,0],[0,1,0]])
            Corners=np.array([[Bounds[Axis,Flag] for Axis,Flag in enumerate(Row)] for Row in Order])
            with np.errstate(invalid='ignore',divide='ignore'):
                Homogeneous=np.c_[Corners,np.ones(len(Corners))]@self.GetMatrix()._Data.T
                World=Homogeneous[:,:3]/Homogeneous[:,3:4]
            Low=np.full(3,np.finfo(float).max)
            High=-Low.copy()
            for Point in World:
                Low=np.where(Low<Point,Low,Point)
                High=np.where(High>Point,High,Point)
            return tuple(np.column_stack((Low,High)).ravel())
        Data=np.asarray(list(product(*Bounds)))
        World=(np.column_stack((Data,np.ones(len(Data))))@self.GetMatrix()._Data.T)[:,:3]
        Value=tuple(np.column_stack((World.min(axis=0),World.max(axis=0))).ravel())
        self._Actor_Bounds_Key=Bounds_Key
        self._Actor_Bounds_Value=Value
        return Value
    def GetCenter(self):
        return tuple(np.asarray(self.GetBounds()).reshape(3,2).mean(axis=1))
    def RotateWXYZ(self,Angle,X,Y,Z):
        Axis=np.array([X,Y,Z],dtype=float)
        Axis/=np.linalg.norm(Axis)
        RX,RY,RZ=self.GetOrientation()
        New=Axis_Matrix(Axis,Angle)@Euler_Matrix(RX,RY,RZ)
        X,Y,Z=Euler_Angles(New)
        self.SetOrientation(X,Y,Z)
    def GetTextProperty(self):
        return self._Property

class Camera(State):
    def __init__(self):
        super().__init__()
        self._Values.update({'Position':(0.,0.,1.),'FocalPoint':(0.,0.,0.),'ViewUp':(0.,1.,0.),'ParallelProjection':(True,),'ParallelScale':(1.,),'ViewAngle':(30.,),'ClippingRange':(.01,10000.)})
    def GetDistance(self):
        return float(np.linalg.norm(np.array(self.GetPosition())-self.GetFocalPoint()))
    def GetDirectionOfProjection(self):
        Delta=np.array(self.GetFocalPoint())-self.GetPosition()
        return tuple(Delta/np.linalg.norm(Delta))
    def GetViewPlaneNormal(self):
        return tuple(-np.array(self.GetDirectionOfProjection()))
    def OrthogonalizeViewUp(self):
        Forward=np.array(self.GetDirectionOfProjection())
        Up=np.array(self.GetViewUp())
        Up-=Forward*np.dot(Up,Forward)
        self.SetViewUp(*(Up/np.linalg.norm(Up)))
    def GetViewTransformMatrix(self):
        Key=(self.GetPosition(),self.GetFocalPoint(),self.GetViewUp())
        if getattr(self,'_View_Key',None)==Key:
            return self._View_Value
        from .X_Scene_Surface import Camera as View
        self._View_Key=Key
        self._View_Value=Matrix(View(np.array(self.GetPosition()),self.GetFocalPoint(),self.GetViewUp()))
        return self._View_Value
    def GetCompositeProjectionTransformMatrix(self,Aspect,Near,Far):
        Key=(Aspect,Near,Far,self.GetPosition(),self.GetFocalPoint(),self.GetViewUp(),self.GetClippingRange(),self.GetParallelScale())
        if getattr(self,'_Composite_Key',None)==Key:
            return self._Composite_Value
        N,F=self.GetClippingRange()
        S=self.GetParallelScale()
        Projection=np.array([[1/(S*Aspect),0,0,0],[0,1/S,0,0],[0,0,(Near-Far)/(F-N),(F*Near-N*Far)/(F-N)],[0,0,0,1]])
        self._Composite_Key=Key
        self._Composite_Value=Matrix(Projection@self.GetViewTransformMatrix()._Data)
        return self._Composite_Value
    def Zoom(self,Value):
        self.SetParallelScale(self.GetParallelScale()/Value)
    def Roll(self,Angle):
        self.SetViewUp(*(Axis_Matrix(self.GetDirectionOfProjection(),Angle)@self.GetViewUp()))
    def Azimuth(self,Angle):
        Focal=np.array(self.GetFocalPoint())
        Turn=Axis_Matrix(self.GetViewUp(),Angle)
        self.SetPosition(*(Focal+Turn@(np.array(self.GetPosition())-Focal)))
    def Elevation(self,Angle):
        Focal=np.array(self.GetFocalPoint())
        Axis=np.cross(self.GetViewUp(),self.GetDirectionOfProjection())
        Axis/=np.linalg.norm(Axis)
        Turn=Axis_Matrix(Axis,Angle)
        self.SetPosition(*(Focal+Turn@(np.array(self.GetPosition())-Focal)))
    def DeepCopy(self,Other):
        self._Values=dict(Other._Values)

class Renderer(State):
    def __init__(self):
        super().__init__()
        self._Actors=[]
        self._Camera=Camera()
        self._Window=None
        self._Values['Background']=(0,0,0)
        self._Values['Viewport']=(0,0,1,1)
    def AddActor(self,Actor):
        if Actor not in self._Actors:
            self._Actors.append(Actor)
    AddActor2D=AddActor
    AddViewProp=AddActor
    def RemoveActor(self,Actor):
        if Actor in self._Actors:
            self._Actors.remove(Actor)
    RemoveActor2D=RemoveActor
    RemoveViewProp=RemoveActor
    def GetActiveCamera(self):
        return self._Camera
    def SetActiveCamera(self,Value):
        self._Camera=Value
    def GetRenderWindow(self):
        return self._Window
    def GetTiledAspectRatio(self):
        W,H=self._Window.GetSize()
        return W/max(H,1)
    def ResetCameraClippingRange(self):
        return None
    def ComputeVisiblePropBounds(self):
        Values=[A.GetBounds() for A in self._Actors if A.GetVisibility() and A.GetMapper() is not None and A._Values.get('UseBounds',(True,))[0] and not isinstance(A,Actor2D)]
        if not Values:
            return (1,-1,1,-1,1,-1)
        Data=np.asarray(Values).reshape(-1,3,2)
        return tuple(np.column_stack((Data[:,:,0].min(axis=0),Data[:,:,1].max(axis=0))).ravel())
    def ResetCamera(self,*Args):
        Visible=[A.GetBounds() for A in self._Actors if A.GetVisibility() and A.GetMapper() is not None and A._Values.get('UseBounds',(True,))[0] and not isinstance(A,Actor2D)]
        if not Visible:
            return
        Bounds=np.array(Visible).reshape(-1,3,2)
        Low=Bounds[:,:,0].min(axis=0)
        High=Bounds[:,:,1].max(axis=0)
        Center=(Low+High)*.5
        Direction=np.array(self._Camera.GetViewPlaneNormal())
        Radius=max(np.linalg.norm(High-Low)*.5,1e-6)
        Distance=Radius/math.sin(math.radians(self._Camera.GetViewAngle()/2))
        self._Camera.SetFocalPoint(*Center)
        self._Camera.SetPosition(*(Center+Direction*Distance))
        self._Camera.SetParallelScale(Radius)
    def Matrix(self):
        return self._Camera.GetCompositeProjectionTransformMatrix(self.GetTiledAspectRatio(),0,1)._Data
    def WorldToDisplay(self):
        Clip=self.Matrix()@self.GetWorldPoint()
        W,H=self._Window.GetSize()
        NDC=Clip[:3]/Clip[3]
        self.SetDisplayPoint((NDC[0]+1)*W/2,(NDC[1]+1)*H/2,NDC[2])
    def DisplayToWorld(self):
        X,Y,Z=self.GetDisplayPoint()
        W,H=self._Window.GetSize()
        World=np.linalg.inv(self.Matrix())@[X/W*2-1,Y/H*2-1,Z,1]
        self.SetWorldPoint(*(World/World[3]))

class Picker(State):
    def __init__(self):
        super().__init__()
        self._Actor=None
    def Pick(self,X,Y,Z,Renderer):
        self._Actor=None
        Window=Renderer.GetRenderWindow()
        Window.Render()
        Hit=Window._Canvas.Pick(X,Y)
        if Hit is None:
            return False
        self._Actor=Window._Canvas._Actor_Map[Hit['Object_Id']]
        self._Values['PointId']=(Hit['Point_Id'],)
        self._Values['PickPosition']=tuple(Hit['Point'])
        return True
    def GetActor(self):
        return self._Actor

class Point_Picker(Picker):
    def Pick(self,X,Y,Z,Renderer):
        self._Actor=None
        Width,Height=Renderer.GetRenderWindow().GetSize()
        Inverse=np.linalg.inv(Renderer.Matrix())
        Near=Inverse@np.array([X/Width*2-1,Y/Height*2-1,0,1])
        Far=Inverse@np.array([X/Width*2-1,Y/Height*2-1,1,1])
        Near/=Near[3]
        Far/=Far[3]
        Scale=Renderer.GetActiveCamera().GetParallelScale()
        Tolerance=2*Scale*math.hypot(Width/Height,1)*self._Values.get('Tolerance',(.025,))[0]
        Global_Depth=float('inf')
        for Actor in Renderer._Actors:
            Mapper=Actor.GetMapper()
            Direct_Context=Actor.__dict__.get('_Direct_Pick_Context')
            Visible=Actor.GetVisibility() if Direct_Context is None else Direct_Context.get('Visible',Actor.GetVisibility())
            if Mapper is None or not Visible or not Actor.GetPickable() or Actor.GetProperty().GetOpacity()<=0 or isinstance(Actor,Actor2D):
                continue
            Data=Mapper.GetInput()
            if Data is None:
                continue
            Matrix_Value=Actor.GetMatrix()._Data
            Local_Inverse=np.linalg.inv(Matrix_Value)
            Start=(Local_Inverse@Near)[:3]
            End=(Local_Inverse@Far)[:3]
            Ray=End-Start
            Ray_Length=float(Ray@Ray)
            Source=Data.GetPoints().GetData()._Data
            Direct_Context=Actor.__dict__.get('_Direct_Pick_Context')
            if Direct_Context is not None:
                Source=Direct_Context['Points']
            if not Ray_Length or not len(Source):
                continue
            Local_Tolerance=Tolerance*.333*sum(np.linalg.svd(Local_Inverse[:3,:3],compute_uv=False))
            Point_Ids=None
            Future=getattr(Data,'_Pick_Future',None)
            if Direct_Context is not None:
                Future=Direct_Context['Future']
            if Future is not None and Future.done() and not getattr(Future,'cancelled',lambda:False)():
                Index=Future.result()
                Projection=Renderer.GetActiveCamera().GetCompositeProjectionTransformMatrix(Width/Height,-1,1)._Data@Matrix_Value
                Pixel_Tolerance=Local_Tolerance*max(np.linalg.svd(Matrix_Value[:3,:3],compute_uv=False))*math.sqrt(3)*Height/(2*Scale)+2
                Click=[((X-Pixel_Tolerance)*2/Width-1,(X+Pixel_Tolerance)*2/Width-1),((Y-Pixel_Tolerance)*2/Height-1,(Y+Pixel_Tolerance)*2/Height-1)]
                if np.array_equal(Projection[3],[0,0,0,1]):
                    Padding=Local_Tolerance*np.sum(np.abs(Projection[:2,:3]),axis=1)+4/np.array([Width,Height])
                    Click=[(X*2/Width-1-Padding[0],X*2/Width-1+Padding[0]),(Y*2/Height-1-Padding[1],Y*2/Height-1+Padding[1])]
                    if Local_Tolerance>=1:
                        Probe_Click=[((X-.5)*2/Width-1,(X+.5)*2/Width-1),((Y-.5)*2/Height-1,(Y+.5)*2/Height-1)]
                        Probe_Ids=Index.Select(Projection,(Width,Height),1,Click=Probe_Click)
                        if len(Probe_Ids):
                            Probe_Delta=np.asarray(Source[Probe_Ids],dtype=float)-Start
                            Probe_Fractions=np.einsum('ij,j->i',Probe_Delta,Ray,optimize=False)/Ray_Length
                            Probe_Distance=np.maximum(np.maximum(np.abs(Probe_Delta[:,0]-Probe_Fractions*Ray[0]),np.abs(Probe_Delta[:,1]-Probe_Fractions*Ray[1])),np.abs(Probe_Delta[:,2]-Probe_Fractions*Ray[2]))
                            Probe_Eligible=(Probe_Fractions>=0)&(Probe_Fractions<=1)&(Probe_Distance<=Local_Tolerance)
                            if np.any(Probe_Eligible):
                                Radius=float(np.min(Probe_Distance[Probe_Eligible]))
                                Padding=Radius*np.sum(np.abs(Projection[:2,:3]),axis=1)+4/np.array([Width,Height])
                                Click=[(X*2/Width-1-Padding[0],X*2/Width-1+Padding[0]),(Y*2/Height-1-Padding[1],Y*2/Height-1+Padding[1])]
                Point_Ids=Index.Select(Projection,(Width,Height),1,Click=Click)
            if Point_Ids is not None and len(Point_Ids) and (np.min(Point_Ids)<0 or np.max(Point_Ids)>=len(Source)):
                Point_Ids=None
            Position=Source
            Selected,Nearest_Depth,Nearest_Distance=CPU.Pick_Points(Source,np.ascontiguousarray(Start,dtype=float),np.ascontiguousarray(Ray,dtype=float),Ray_Length,Local_Tolerance,Point_Ids)
            # A pending or conservative optional index must never turn a source hit into a miss.
            if Selected is None and Point_Ids is not None:
                Selected,Nearest_Depth,Nearest_Distance=CPU.Pick_Points(Source,np.ascontiguousarray(Start,dtype=float),np.ascontiguousarray(Ray,dtype=float),Ray_Length,Local_Tolerance)
            if Selected is not None and Nearest_Depth<Global_Depth:
                Global_Depth=Nearest_Depth
                self._Actor=Actor
                World=Matrix_Value@np.r_[Position[Selected],1]
                self._Values['PointId']=(Selected,)
                self._Values['PickPosition']=tuple(World[:3]/World[3])
        return self._Actor is not None

class Coordinate(State):
    def SetCoordinateSystemToNormalizedViewport(self):
        self._Values['CoordinateSystem']=('NormalizedViewport',)
    def SetCoordinateSystemToDisplay(self):
        self._System='Display'

class Lookup_Table(State):
    def __init__(self):
        super().__init__()
        self._Table=np.zeros((256,4))
    def SetNumberOfTableValues(self,Count):
        self._Table=np.zeros((Count,4))
    def SetTableValue(self,Index,*Color):
        self._Table[Index]=Color
    def Build(self):
        return None

class Actor2D(Actor):
    _Screen=True
    _Native_Actor2D=True

class TextActor(Actor2D):
    _Text=True
    def SetDisplayPosition(self,X,Y):
        self.SetPosition(X,Y,0)
    def GetDisplayPosition(self):
        return self.GetPosition()[:2]

class Billboard(Actor):
    _Text=True

class Caption_Actor(Billboard):
    _Caption=True

class Axes(Actor):
    def __init__(self):
        super().__init__()
        self._Captions=[Caption_Actor() for Index in range(3)]
        self._Values['TotalLength']=(1,1,1)
        for Caption,Text in zip(self._Captions,'XYZ'):
            Caption.SetInput(Text)
            Caption.PickableOff()
            Caption.GetTextProperty().ShadowOn()
    def SetShaftTypeToCylinder(self):
        self._Values['ShaftType']=('Cylinder',)
    def GetXAxisCaptionActor2D(self):
        return self._Captions[0]
    def GetYAxisCaptionActor2D(self):
        return self._Captions[1]
    def GetZAxisCaptionActor2D(self):
        return self._Captions[2]
    def GetMapper(self):
        if self._Mapper is None:
            Mesh=_Primitive_Asset('Axes')
            Data=Poly()
            Lengths=self.GetTotalLength()
            Data._Points._Array=Array(Mesh['Points'])
            if 'Normals' in Mesh:
                Data._Point_Data._Normals=Array(Mesh['Normals'])
            Data._Polys._Cells=Mesh['Faces'].tolist()
            Data.GetPointData().SetScalars(Array((Mesh['Colors'][:,:3]*255).astype(np.uint8)))
            self._Mapper=Mapper()
            self._Mapper.SetInputData(Data)
            self._Mapper.SetScalarModeToUsePointData()
            self._Mapper.ScalarVisibilityOn()
            self._Property.SetLineWidth(3)
            for Index,Caption in enumerate(self._Captions):
                Position=Mesh['Caption_Positions'][Index] if 'Caption_Positions' in Mesh else np.eye(3)[Index]*Lengths[Index]*1.1
                Caption.SetPosition(*Position)
        return self._Mapper
    def Captions(self):
        for Caption in self._Captions:
            Caption.SetUserMatrix(self.GetMatrix())
            Caption.SetVisibility(self.GetVisibility())
        return self._Captions

Billboard.GetCaptionTextProperty=Billboard.GetTextProperty

class Filter(State):
    def SetInputData(self,Value):
        self._Input=Value
    SetInputConnection=SetInputData
    def GetOutputPort(self):
        return self
    def GetOutput(self):
        Data=self._Input.GetOutput() if hasattr(self._Input,'GetOutput') else self._Input
        if hasattr(self,'_Transform'):
            Result=Poly()
            Source=Data.GetPoints().GetData()._Data
            Result._Points._Array=Array((np.column_stack((Source,np.ones(len(Source))))@self._Transform.GetMatrix()._Data.T)[:,:3])
            Result._Polys=Data._Polys
            Result._Lines=Data._Lines
            return Result
        return Data
    def SetTransform(self,Value):
        self._Transform=Value
    def Update(self):
        return self.GetOutput()
    def GetVolume(self):
        from scipy.spatial import ConvexHull
        return float(ConvexHull(self.GetOutput().GetPoints().GetData()._Data).volume)

def Cube_Source():
    return Source('Cube')
def Sphere_Source():
    return Source('Sphere')
def Cylinder_Source():
    return Source('Cylinder')
def Line_Source():
    return Source('Line')
def Arrow_Source():
    return Source('Arrow')
def STL_Reader():
    return Source('STL')
def OBJ_Reader():
    return Source('OBJ')
def GLTF_Reader():
    return Source('GLTF')
