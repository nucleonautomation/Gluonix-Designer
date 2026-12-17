"""TK GL surface, buffer ownership and direct framebuffer access."""
import ctypes
import numpy as np
from . import X_Tk as TK
from . import X_GL as glcanvas
glcanvas.Initialize_Driver()
from OpenGL import GL
from OpenGL.raw.GL.VERSION.GL_2_0 import glVertexAttribPointer as _Vertex_Attrib_Pointer
from OpenGL.raw.GL.VERSION.GL_3_0 import glVertexAttribIPointer as _Vertex_Attrib_I_Pointer
from OpenGL.GL import shaders
from . import X_Scene_Kernels as CPU
from . import X_Scene_Render as Render_Engine

from .X_Scene_Math import Camera, Projection

class GL_Surface(glcanvas.GLCanvas):
    def __init__(self, Parent):
        super().__init__(Parent)
        self._Context = None
        self._Program = None
        self._Objects = {}
        self._Next_Id = 1
        self._Framebuffer = None
        self._Size = None
        self._Eye = np.array([0., 0., 10.])
        self._Target = np.zeros(3)
        self._Ortho_Size = 4.0
        self._Perspective = False
        self._Mouse = None
        self._Drag = None
        self._Last_Pick = None
        self._Closed = False
        self.Bind(TK.EVT_PAINT, self._On_Paint)
        self.Bind(TK.EVT_SIZE, lambda Event: (self.Refresh(False), Event.Skip()))
        self.Bind(TK.EVT_MOUSEWHEEL, self._On_Wheel)
        self.Bind(TK.EVT_LEFT_DOWN, self._On_Down)
        self.Bind(TK.EVT_LEFT_UP, self._On_Up)
        self.Bind(TK.EVT_MOTION, self._On_Move)
        self.Bind(TK.EVT_WINDOW_DESTROY, self._On_Destroy)

    def _Initialize(self):
        if self._Context is None:
            self._Context = glcanvas.GLContext(self)
            if not self._Context.IsOK():
                raise RuntimeError('OpenGL 3.3 core context unavailable')
        if not self.SetCurrent(self._Context):
            raise RuntimeError('Could not activate TK OpenGL context')
        if self._Program is not None:
            return
        Vertex = '''#version 330 core
layout(location=0) in vec3 Position;
layout(location=1) in vec4 Color;
layout(location=2) in uint Source_Id;
uniform mat4 Matrix;
uniform float Point_Size;
out vec4 Shade;
flat out uint Point_Id;
void main(){ gl_Position=Matrix*vec4(Position,1);gl_PointSize=Point_Size;Shade=Color;Point_Id=Source_Id; }
'''
        Fragment = '''#version 330 core
in vec4 Shade;
flat in uint Point_Id;
uniform uint Object_Id;
layout(location=0) out vec4 Color;
layout(location=1) out uvec2 Selection;
void main(){ Color=Shade; Selection=uvec2(Object_Id, Point_Id); }
'''
        self._Program = shaders.compileProgram(shaders.compileShader(Vertex, GL.GL_VERTEX_SHADER), shaders.compileShader(Fragment, GL.GL_FRAGMENT_SHADER))
        self._Driver = {Name: GL.glGetString(Token).decode() for Name, Token in [('Vendor', GL.GL_VENDOR), ('Renderer', GL.GL_RENDERER), ('Version', GL.GL_VERSION)]}
        GL.glEnable(GL.GL_PROGRAM_POINT_SIZE)
        GL.glEnable(GL.GL_DEPTH_TEST)

    def Add(self, Points, Colors=(1, 1, 1, 1), Mode=GL.GL_POINTS, Matrix=None, Source_Ids=None):
        self._Initialize()
        Points = np.ascontiguousarray(Points, dtype=np.float32).reshape(-1, 3)
        Byte_Colors = isinstance(Colors,np.ndarray) and Colors.dtype==np.uint8 and Colors.ndim==2
        Color_Value = np.asarray(Colors,dtype=np.uint8 if Byte_Colors else np.float32)
        Solid = Color_Value.ndim==1
        Colors = np.broadcast_to(Color_Value, (len(Points), 4))
        Source_Ids = np.arange(len(Points), dtype=np.uint32) if Source_Ids is None else np.asarray(Source_Ids, dtype=np.uint32)
        Valid,Finite_Count = CPU.Finite_Points(Points)
        All_Finite = Valid is None
        Draw_Points = Points if All_Finite else Points[Valid]
        Vertex_Array = GL.glGenVertexArrays(1)
        GL.glBindVertexArray(Vertex_Array)
        Buffer, Id_Buffer = GL.glGenBuffers(2)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, Buffer)
        GL.glBufferData(GL.GL_ARRAY_BUFFER,Draw_Points.nbytes,Draw_Points,GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(0)
        _Vertex_Attrib_Pointer(0,3,GL.GL_FLOAT,False,12,ctypes.c_void_p(0))
        GL.glDisableVertexAttribArray(1)
        Ids = np.ascontiguousarray(Source_Ids if All_Finite else Source_Ids[Valid])
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, Id_Buffer)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, Ids.nbytes, Ids, GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(2)
        _Vertex_Attrib_I_Pointer(2, 1, GL.GL_UNSIGNED_INT, 4, ctypes.c_void_p(0))
        Object_Id = self._Next_Id
        self._Next_Id += 1
        self._Objects[Object_Id] = {'Points': Draw_Points, 'Ids': Ids, 'Colors': Colors, 'Solid_Color':Color_Value if Solid else None, 'Mode': Mode, 'Matrix': np.eye(4) if Matrix is None else Matrix.copy(), 'VAO': Vertex_Array, 'Buffers': [Buffer, Id_Buffer], 'Vertex_Stride':12, 'Visible': True, 'Pickable': True, 'Size': 9.0}
        if not Solid:
            Selected_Colors=Colors if All_Finite else Colors[Valid]
            Packed=np.ascontiguousarray(Selected_Colors) if Byte_Colors else CPU.Pack_RGBA(Selected_Colors)
            Color_Buffer=GL.glGenBuffers(1)
            Object=self._Objects[Object_Id]
            Object['Color_Buffer']=Color_Buffer
            Object['Buffers'].append(Color_Buffer)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER,Color_Buffer)
            GL.glBufferData(GL.GL_ARRAY_BUFFER,Packed.nbytes,Packed,GL.GL_STATIC_DRAW)
            GL.glEnableVertexAttribArray(1)
            _Vertex_Attrib_Pointer(1,4,GL.GL_UNSIGNED_BYTE,True,4,ctypes.c_void_p(0))
        return Object_Id

    def Delete_Object(self, Object_Id):
        self._Initialize()
        Object = self._Objects.pop(Object_Id)
        GL.glDeleteBuffers(len(Object['Buffers']), Object['Buffers'])
        GL.glDeleteVertexArrays(1, [Object['VAO']])

    def Clear(self):
        for Object_Id in list(self._Objects):
            self.Delete_Object(Object_Id)

    def _Delete_Target(self):
        if self._Framebuffer is not None:
            GL.glDeleteFramebuffers(1, [self._Framebuffer])
            GL.glDeleteTextures(self._Textures)
            self._Framebuffer = None

    def _Target_Create(self, Width, Height):
        if self._Size == (Width, Height) and self._Framebuffer is not None:
            return
        self._Delete_Target()
        self._Size = (Width, Height)
        self._Framebuffer = GL.glGenFramebuffers(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._Framebuffer)
        self._Textures = [int(Value) for Value in GL.glGenTextures(3)]
        Formats = [(GL.GL_RGBA8, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, GL.GL_COLOR_ATTACHMENT0), (GL.GL_RG32UI, GL.GL_RG_INTEGER, GL.GL_UNSIGNED_INT, GL.GL_COLOR_ATTACHMENT1), (GL.GL_DEPTH_COMPONENT32F, GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT, GL.GL_DEPTH_ATTACHMENT)]
        for Texture, (Internal, Format, Type, Attachment) in zip(self._Textures, Formats):
            GL.glBindTexture(GL.GL_TEXTURE_2D, Texture)
            GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, Internal, Width, Height, 0, Format, Type, None)
            GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
            GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
            GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, Attachment, GL.GL_TEXTURE_2D, Texture, 0)
        GL.glDrawBuffers(2, [GL.GL_COLOR_ATTACHMENT0, GL.GL_COLOR_ATTACHMENT1])
        if GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) != GL.GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError('Incomplete framebuffer')

    def Matrix(self):
        Width, Height = self._Size
        return Projection(Width / Height, self._Perspective, self._Ortho_Size) @ Camera(self._Eye, self._Target)

    def Render(self, Width=None, Height=None):
        return Render_Engine.Render(self, Width, Height)

    def Pixels(self):
        GL.glReadBuffer(GL.GL_COLOR_ATTACHMENT0)
        Width, Height = self._Size
        return np.frombuffer(GL.glReadPixels(0, 0, Width, Height, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE), np.uint8).reshape(Height, Width, 4).copy()

    def Pick(self, X, Y):
        GL.glReadBuffer(GL.GL_COLOR_ATTACHMENT1)
        Selection = np.zeros(2, dtype=np.uint32)
        GL.glReadPixels(int(X), int(Y), 1, 1, GL.GL_RG_INTEGER, GL.GL_UNSIGNED_INT, Selection)
        Object_Id, Point_Id = Selection.tolist()
        if not Object_Id:
            return None
        Object = self._Objects[Object_Id]
        Local_Index = np.flatnonzero(Object['Ids'] == Point_Id)[0]
        World = Object['Matrix'] @ np.r_[Object['Points'][Local_Index], 1]
        return {'Object_Id': Object_Id, 'Point_Id': Point_Id, 'Point': World[:3].tolist()}

    def Project(self, Point, Matrix=None):
        Clip = self.Matrix() @ (np.eye(4) if Matrix is None else Matrix) @ np.r_[Point, 1]
        return ((Clip[:2] / Clip[3] + 1) * np.array(self._Size) / 2).astype(int)

    def _On_Paint(self, Event):
        DC = TK.PaintDC(self)
        if self.IsShownOnScreen() and not self._Closed:
            self.Render()

    def _On_Wheel(self, Event):
        self._Ortho_Size *= 0.85 if Event.GetWheelRotation() > 0 else 1 / 0.85
        self.Refresh(False)

    def _On_Down(self, Event):
        self._Mouse = (Event.X, Event.Y)
        self.CaptureMouse()

    def _On_Move(self, Event):
        from scipy.spatial.transform import Rotation
        if self._Mouse is None or not Event.Dragging():
            return
        DX, DY = Event.X - self._Mouse[0], Event.Y - self._Mouse[1]
        if Event.ShiftDown():
            Delta = np.array([-DX, DY, 0.]) * self._Ortho_Size * 2 / max(1, self.GetClientSize().height)
            self._Eye += Delta
            self._Target += Delta
        else:
            Turn = Rotation.from_euler('yx', [-DX * 0.4, -DY * 0.4], degrees=True)
            self._Eye = self._Target + Turn.apply(self._Eye - self._Target)
        self._Mouse = (Event.X, Event.Y)
        self.Refresh(False)

    def _On_Up(self, Event):
        if self.HasCapture():
            self.ReleaseMouse()
        self._Mouse = None
        Scale = self.GetContentScaleFactor()
        self.Render()
        self._Last_Pick = self.Pick(Event.X * Scale, self._Size[1] - 1 - int(Event.Y * Scale))

    def _On_Destroy(self, Event):
        if Event.GetEventObject() is self and not self._Closed:
            self._Closed = True
            if self._Program is not None:
                self.SetCurrent(self._Context)
                self.Clear()
                self._Delete_Target()
                GL.glDeleteProgram(self._Program)
                self._Program = None
        Event.Skip()
