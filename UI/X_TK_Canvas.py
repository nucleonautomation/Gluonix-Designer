"""Direct OpenGL Scene canvas; existing Scene handlers own all UI gestures."""
import ctypes
import os
import traceback
import numpy as np
from . import X_Tk as UI
from .X_Scene_Surface import Camera as _Camera_View
from OpenGL import GL
from OpenGL.raw.GL.VERSION.GL_2_0 import glVertexAttribPointer as _Vertex_Attrib_Pointer
from . import X_Scene_Geometry as Scene_Geometry
from . import X_Scene_Kernels as CPU
from . import X_Scene_Render as Render_Engine

from .X_Scene_Common import Window, Interactor, SceneCanvas

class Canvas(SceneCanvas):
    def __init__(self,Parent,Owner,*Args,**Options):
        super().__init__(Parent)
        self._Owner=Owner
        self._Window=Window(self)
        self._Iren=Interactor(self)
        self._Actor_Map={}
        self._GPU_Cache={}
        self._Geometry_Cache={}
        self._Observers={}
        self._Overlay_Count=0
        # Native's existing bindings own all navigation, manipulation and pick gestures.
        for Event in (UI.EVT_LEFT_DOWN,UI.EVT_LEFT_UP,UI.EVT_MOTION,UI.EVT_MOUSEWHEEL):
            self.Unbind(Event)

    def _Initialize(self):
        super()._Initialize()
        if not getattr(self,'_Swap_Configured',False):
            self._Swap_Configured=True
            if os.name=='nt':
                try:
                    from OpenGL.WGL.EXT.swap_control import wglGetSwapIntervalEXT,wglSwapIntervalEXT
                    Before=wglGetSwapIntervalEXT()
                    Changed=bool(wglSwapIntervalEXT(0))
                    self._Driver['Swap_Interval']={'Before':Before,'Set_Zero':Changed,'After':wglGetSwapIntervalEXT()}
                except Exception as Error:
                    self._Driver['Swap_Interval_Error']=str(Error)

    def Pick(self,X,Y):
        self.Render()
        Render_Engine.Selection(self)
        return super().Pick(X,Y)

    def _Small_Fingerprint(self,Points,Colors,Ids,Data):
        Values=(np.ascontiguousarray(Points,dtype=np.float32).tobytes(),np.ascontiguousarray(Colors).tobytes(),np.asarray(Ids,dtype=np.uint32).tobytes())
        if hasattr(Data,'_Glyph_Pixels'):
            Values+=(Data._Glyph_Pixels.shape,Data._Glyph_Pixels.tobytes(),Data._Glyph_UV.tobytes())
        return Values

    def _Update_Small_Geometry(self,Object,Points,Colors,Ids,Data,Fingerprint):
        if Object.get('Uploaded_Fingerprint')==Fingerprint:
            return
        Glyph_Changed=hasattr(Data,'_Glyph_Pixels') and Object.get('Uploaded_Fingerprint',(None,None,None))[3:]!=Fingerprint[3:]
        GL.glBindVertexArray(Object['VAO'])
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER,Object['Buffers'][0])
        Values=np.ascontiguousarray(Points,dtype=np.float32)
        if Object.get('Vertex_Stride',12)!=12:
            GL.glBufferData(GL.GL_ARRAY_BUFFER,Values.nbytes,Values,GL.GL_DYNAMIC_DRAW)
        else:
            GL.glBufferSubData(GL.GL_ARRAY_BUFFER,0,Values.nbytes,Values)
        _Vertex_Attrib_Pointer(0,3,GL.GL_FLOAT,False,12,ctypes.c_void_p(0))
        Object['Vertex_Stride']=12
        Object['Points']=Values
        Object['Ids']=np.ascontiguousarray(Ids,dtype=np.uint32)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER,Object['Buffers'][1])
        GL.glBufferSubData(GL.GL_ARRAY_BUFFER,0,Object['Ids'].nbytes,Object['Ids'])
        Render_Engine.Point_Colors(Object,Colors)
        if Glyph_Changed:
            Render_Engine.Glyph_Texture(self,Object,Data._Glyph_UV,Data._Glyph_Pixels)
        Object['Uploaded_Fingerprint']=Fingerprint

    def Render(self,Width=None,Height=None):
        try:
            return self._Render_Checked(Width,Height)
        except Exception:
            return self._Report_GL_Error(traceback.format_exc())

    def _Render_Checked(self,Width=None,Height=None):
        if self._Owner._Renderer is None:
            return
        self._Initialize()
        W,H=self._Window.GetSize()
        self._Target_Create(int(Width or W),int(Height or H))
        self._Clear_Color=list(self._Owner._Renderer.GetBackground())+[1]
        GL.glEnablei(GL.GL_BLEND,0)
        GL.glBlendFunc(GL.GL_SRC_ALPHA,GL.GL_ONE_MINUS_SRC_ALPHA)
        Active=set()
        Actors=[]
        for Renderer in self._Window._Renderers:
            for Actor in Renderer._Actors:
                Actors.append((Renderer,Actor))
                Mapper=Actor.GetMapper()
                Data=Mapper.GetInput() if Mapper is not None else None
                if Data is not None and Data._Polys._Cells and Data._Lines._Cells:
                    Child=getattr(Actor,'_Line_Child',None)
                    if Child is None:
                        Child=Scene_Geometry.Actor2D() if isinstance(Actor,Scene_Geometry.Actor2D) else Scene_Geometry.Actor()
                        Child._Parent_Actor=Actor
                        Child.SetMapper(Scene_Geometry.Mapper())
                        Child.GetMapper().SetInputData(Scene_Geometry.Poly())
                        Actor._Line_Child=Child
                    Child_Data=Child.GetMapper().GetInput()
                    Child_Data._Points=Data._Points
                    Child_Data._Point_Data=Data._Point_Data
                    Child_Data._Cell_Data=Data._Cell_Data
                    Child_Data._Lines=Data._Lines
                    Child_Data._Time=Data.GetMTime()
                    Child.GetMapper()._Values=dict(Mapper._Values)
                    Child._Property=Actor._Property
                    Child.SetVisibility(Actor.GetVisibility())
                    Child.SetPickable(Actor.GetPickable())
                    Child.SetUserMatrix(Actor.GetMatrix())
                    Actors.append((Renderer,Child))
                if isinstance(Actor,Scene_Geometry.Axes):
                    Actor.GetMapper()
                    Actors.extend((Renderer,Caption) for Caption in Actor.Captions())
        for Renderer,Actor in Actors:
            self._Active_Renderer=Renderer
            Geometry=self._Geometry(Actor)
            if Geometry is None:
                continue
            Points,Colors,Mode,Ids,Data=Geometry
            Key=(self._Geometry_Cache[Actor][0],Mode)
            Cached=self._GPU_Cache.get(Actor)
            Point_Key=(id(Data),id(Data.GetPoints().GetData()),Data.GetPoints().GetMTime(),Mode,len(Points)) if Mode==GL.GL_POINTS else None
            Small=Mode!=GL.GL_POINTS and not isinstance(Actor,Scene_Geometry.Axes) and len(Points)<50000 and bool(np.isfinite(Points).all())
            Fingerprint=self._Small_Fingerprint(Points,Colors,Ids,Data) if Small else None
            if Cached is not None and Cached[0]!=Key and Point_Key is not None and self._Objects[Cached[1]].get('Point_Source_Key')==Point_Key:
                Object_Id=Cached[1]
                Render_Engine.Point_Colors(self._Objects[Object_Id],Colors)
                self._GPU_Cache[Actor]=(Key,Object_Id)
            elif Cached is not None and Cached[0]!=Key and Small and self._Objects[Cached[1]]['Mode']==Mode and len(self._Objects[Cached[1]]['Points'])==len(Points):
                Object_Id=Cached[1]
                self._Update_Small_Geometry(self._Objects[Object_Id],Points,Colors,Ids,Data,Fingerprint)
                self._GPU_Cache[Actor]=(Key,Object_Id)
            elif Cached is None or Cached[0]!=Key:
                if Cached is not None:
                    self.Delete_Object(Cached[1])
                    self._Actor_Map.pop(Cached[1],None)
                Object_Id=self.Add(Points,Colors,Mode,Actor.GetMatrix()._Data,Ids)
                if hasattr(Data,'_Glyph_Pixels'):
                    Render_Engine.Glyph_Texture(self,self._Objects[Object_Id],Data._Glyph_UV,Data._Glyph_Pixels)
                if isinstance(Actor,Scene_Geometry.Axes) and Data.GetPointData().GetNormals() is not None:
                    Render_Engine.Normal_Buffer(self._Objects[Object_Id],Data.GetPointData().GetNormals()._Data[Ids])
                self._GPU_Cache[Actor]=(Key,Object_Id)
                self._Actor_Map[Object_Id]=getattr(Actor,'_Parent_Actor',Actor)
            else:
                Object_Id=Cached[1]
            Object=self._Objects[Object_Id]
            if Small:
                Object['Uploaded_Fingerprint']=Fingerprint
            Object['Point_Source_Key']=Point_Key
            Object['Visible']=bool(Actor.GetVisibility()) and Actor.GetProperty().GetOpacity()>0
            Object['Pickable']=bool(Actor.GetPickable())
            Object['Matrix']=Actor.GetMatrix()._Data
            Object['Size']=Actor.GetProperty().GetPointSize()
            Object['Line_Width']=Actor.GetProperty().GetLineWidth()
            Object['Layer']=Renderer._Values.get('Layer',(0,))[0]
            Object['Screen']=bool(getattr(Actor,'_Screen',False)) and (not getattr(Actor,'_Text',False) or isinstance(Actor,Scene_Geometry.Actor2D) or getattr(Actor,'_Caption',False))
            Color_Key=(Key,id(Colors))
            if Object.get('Translucent_Source_Key')!=Color_Key:
                Object['Translucent']=(bool(Colors[3]<.999) if Colors.ndim==1 else CPU.Color_Translucent(Colors)) or hasattr(Data,'_Glyph_Pixels')
                Object['Translucent_Source_Key']=Color_Key
            Object['Lighting']=isinstance(Actor,Scene_Geometry.Axes)
            if Object['Lighting']:
                Camera=Renderer.GetActiveCamera()
                View_Matrix=_Camera_View(np.array(Camera.GetPosition()),Camera.GetFocalPoint(),Camera.GetViewUp())
                Object['Normal_Matrix']=np.linalg.inv((View_Matrix@Object['Matrix'])[:3,:3]).T
            if getattr(Actor,'_Screen',False):
                W,H=self._Window.GetSize()
                Object['Clip_Matrix']=np.array([[2/W,0,0,-1],[0,2/H,0,-1],[0,0,1,0],[0,0,0,1]])
            else:
                Left,Bottom,Right,Top=Renderer.GetViewport()
                W,H=self._Window.GetSize()
                VP_Size=np.floor(np.array([W*(Right-Left),H*(Top-Bottom)])+.5)
                VP_Origin=np.floor(np.array([W*Left,H*Bottom])+.5)
                VP_Scale=VP_Size/[W,H]
                VP_Offset=(2*VP_Origin+VP_Size)/[W,H]-1
                Viewport=np.array([[VP_Scale[0],0,0,VP_Offset[0]],[0,VP_Scale[1],0,VP_Offset[1]],[0,0,1,0],[0,0,0,1]])
                Transform=np.eye(4) if getattr(Data,'_Glyph_World',False) else Object['Matrix']
                Object['Clip_Matrix']=Viewport@Renderer._Camera.GetCompositeProjectionTransformMatrix(VP_Size[0]/max(VP_Size[1],1e-9),-1,1)._Data@Transform
            Active.add(Actor)
        for Actor in list(self._GPU_Cache):
            if Actor not in Active:
                Object_Id=self._GPU_Cache.pop(Actor)[1]
                self.Delete_Object(Object_Id)
                self._Actor_Map.pop(Object_Id,None)
                self._Geometry_Cache.pop(Actor,None)
        return super().Render(Width,Height)

    def Delete_Object(self,Object_Id):
        Object=self._Objects[Object_Id]
        if 'Glyph_Texture' in Object:
            GL.glDeleteTextures([Object['Glyph_Texture']])
        if len(Object['Buffers'])>2:
            GL.glDeleteBuffers(len(Object['Buffers'])-2,Object['Buffers'][2:])
            Object['Buffers']=Object['Buffers'][:2]
        return super().Delete_Object(Object_Id)
