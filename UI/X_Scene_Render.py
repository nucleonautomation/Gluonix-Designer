"""Direct GL rendering with screen-space strokes and weighted transparency."""
from OpenGL import GL
from OpenGL.raw.GL.VERSION.GL_2_0 import glVertexAttribPointer as _Vertex_Attrib_Pointer
from OpenGL.GL import shaders
import numpy as np
from . import X_Scene_Kernels as CPU

Vertex='''#version 330 core
layout(location=0) in vec3 Position;
layout(location=1) in vec4 Color;
layout(location=2) in uint Source_Id;
layout(location=3) in vec2 UV;
layout(location=4) in vec3 Normal;
uniform mat4 Matrix;
uniform float Point_Size;
uniform mat3 Normal_Matrix;
out vec4 Vertex_Color;
flat out uint Vertex_Id;
out vec2 Vertex_UV;
out vec3 Vertex_Normal;
void main(){gl_Position=Matrix*vec4(Position,1.0);gl_PointSize=Point_Size;Vertex_Color=Color;Vertex_Id=Source_Id;Vertex_UV=UV;Vertex_Normal=Normal_Matrix*Normal;}
'''
Geometry='''#version 330 core
layout(lines) in;
layout(triangle_strip,max_vertices=4) out;
in vec4 Vertex_Color[];
flat in uint Vertex_Id[];
in vec2 Vertex_UV[];
in vec3 Vertex_Normal[];
out vec4 Fragment_Color;
flat out uint Fragment_Id;
out vec2 Fragment_UV;
out vec3 Fragment_Normal;
uniform vec2 Viewport_Size;
uniform float Stroke_Width;
void main(){
 vec4 a=gl_in[0].gl_Position,b=gl_in[1].gl_Position;
 vec2 delta=b.xy/b.w-a.xy/a.w;
 float span=max(length(delta),0.00001);
 vec2 normal=vec2(-delta.y,delta.x)/span*Stroke_Width/Viewport_Size;
 vec2 tip=delta/span*max(0.0,length(2.0*Stroke_Width/Viewport_Size)-span)*0.25*b.w;
 a.xy-=tip;b.xy+=tip;
 Fragment_Normal=Vertex_Normal[0];Fragment_UV=Vertex_UV[0];Fragment_Color=Vertex_Color[0];Fragment_Id=Vertex_Id[0];gl_Position=a+vec4(normal*a.w,0,0);EmitVertex();
 Fragment_Color=Vertex_Color[0];Fragment_Id=Vertex_Id[0];gl_Position=a-vec4(normal*a.w,0,0);EmitVertex();
 Fragment_Color=Vertex_Color[1];Fragment_Id=Vertex_Id[1];gl_Position=b+vec4(normal*b.w,0,0);EmitVertex();
 Fragment_Color=Vertex_Color[1];Fragment_Id=Vertex_Id[1];gl_Position=b-vec4(normal*b.w,0,0);EmitVertex();EndPrimitive();
}
'''
Regular='''#version 330 core
in vec4 COLOR_INPUT;
flat in uint ID_INPUT;
in vec2 UV_INPUT;
in vec3 NORMAL_INPUT;
uniform uint Object_Id;
uniform bool Constant_Mode;
uniform vec4 Constant_Color;
uniform bool Texture_Mode;
uniform sampler2D Glyph_Image;
uniform bool Lighting;
layout(location=0) out vec4 Image_Color;
layout(location=1) out uvec2 Selection;
void main(){vec4 shade=Texture_Mode?texture(Glyph_Image,UV_INPUT):(Constant_Mode?Constant_Color:COLOR_INPUT);if(shade.a<=0.0)discard;if(Lighting)shade.rgb*=abs(normalize(NORMAL_INPUT).z);Image_Color=shade;Selection=uvec2(Object_Id,ID_INPUT);}
'''
Translucent='''#version 330 core
in vec4 COLOR_INPUT;
flat in uint ID_INPUT;
in vec2 UV_INPUT;
in vec3 NORMAL_INPUT;
uniform bool Constant_Mode;
uniform vec4 Constant_Color;
uniform bool Texture_Mode;
uniform sampler2D Glyph_Image;
uniform bool Lighting;
layout(location=0) out vec4 Accumulated;
layout(location=1) out vec4 Opacity_Sum;
void main(){vec4 shade=Texture_Mode?texture(Glyph_Image,UV_INPUT):(Constant_Mode?Constant_Color:COLOR_INPUT);float a=shade.a;if(a<=0.0)discard;if(Lighting)shade.rgb*=abs(normalize(NORMAL_INPUT).z);Accumulated=vec4(shade.rgb*a,a);Opacity_Sum=vec4(a,0,0,a);}
'''
Quad_Vertex='''#version 330 core
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.0-1.0,0,1);}
'''
Resolve='''#version 330 core
uniform sampler2D Accumulation;
uniform sampler2D Opacities;
layout(location=0) out vec4 Result;
void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec4 value=texelFetch(Accumulation,p,0);float total=texelFetch(Opacities,p,0).r;Result=vec4(value.rgb/max(total,0.01),1.0-value.a);}
'''

def Uniform_Location(Canvas,Program,Name):
    Cache=getattr(Canvas,'_Uniform_Locations',None)
    if Cache is None:
        Cache={}
        Canvas._Uniform_Locations=Cache
    Key=(Program,Name)
    if Key not in Cache:
        Cache[Key]=GL.glGetUniformLocation(Program,Name)
    return Cache[Key]

def Point_Program(Canvas,Colored,OIT,Large):
    Cache=Programs(Canvas)
    Key=('Points',Colored,OIT,Large)
    if Key in Cache:
        return Cache[Key]
    V='''#version 330 core
layout(location=0) in vec3 Position;
uniform mat4 Matrix;
uniform float Point_Size;
COLOR_DECL
void main(){gl_Position=Matrix*vec4(Position,1.0);gl_PointSize=Point_Size;COLOR_ASSIGN}
'''.replace('COLOR_DECL','layout(location=1) in vec4 Color;out vec4 Shade;' if Colored else '').replace('COLOR_ASSIGN','Shade=Color;' if Colored else '')
    if not Large:
        V=V.replace('uniform float Point_Size;','').replace('gl_PointSize=Point_Size;','')
    F='''#version 330 core
COLOR_DECL
OUTPUT_DECL
void main(){vec4 value=COLOR_VALUE;OUTPUT_ASSIGN}
'''.replace('COLOR_DECL','in vec4 Shade;' if Colored else 'uniform vec4 Constant_Color;').replace('COLOR_VALUE','Shade' if Colored else 'Constant_Color')
    if OIT:
        F=F.replace('OUTPUT_DECL','layout(location=0) out vec4 Sum;layout(location=1) out vec4 Alpha;').replace('OUTPUT_ASSIGN','Sum=vec4(value.rgb*value.a,value.a);Alpha=vec4(value.a,0,0,value.a);')
    else:
        F=F.replace('OUTPUT_DECL','layout(location=0) out vec4 Color;').replace('OUTPUT_ASSIGN','Color=value;')
    Cache[Key]=shaders.compileProgram(shaders.compileShader(V,GL.GL_VERTEX_SHADER),shaders.compileShader(F,GL.GL_FRAGMENT_SHADER))
    return Cache[Key]

def Programs(Canvas):
    if hasattr(Canvas,'_Direct_Programs'):
        return Canvas._Direct_Programs
    Result={}
    for Wide in (False,True):
        for OIT in (False,True):
            Fragment=(Translucent if OIT else Regular).replace('COLOR_INPUT','Fragment_Color' if Wide else 'Vertex_Color').replace('ID_INPUT','Fragment_Id' if Wide else 'Vertex_Id').replace('UV_INPUT','Fragment_UV' if Wide else 'Vertex_UV').replace('NORMAL_INPUT','Fragment_Normal' if Wide else 'Vertex_Normal')
            Parts=[shaders.compileShader(Vertex,GL.GL_VERTEX_SHADER)]
            if Wide:
                Parts.append(shaders.compileShader(Geometry,GL.GL_GEOMETRY_SHADER))
            Parts.append(shaders.compileShader(Fragment,GL.GL_FRAGMENT_SHADER))
            Result[(Wide,OIT)]=shaders.compileProgram(*Parts)
    Result['Resolve']=shaders.compileProgram(shaders.compileShader(Quad_Vertex,GL.GL_VERTEX_SHADER),shaders.compileShader(Resolve,GL.GL_FRAGMENT_SHADER))
    Canvas._Direct_Programs=Result
    Canvas._Quad_VAO=GL.glGenVertexArrays(1)
    return Result

def Transparency_Target(Canvas):
    if getattr(Canvas,'_OIT_Size',None)==Canvas._Size:
        return
    if hasattr(Canvas,'_OIT_Framebuffer'):
        GL.glDeleteFramebuffers(1,[Canvas._OIT_Framebuffer])
        GL.glDeleteTextures(Canvas._OIT_Textures)
    Canvas._OIT_Size=Canvas._Size
    Canvas._OIT_Framebuffer=GL.glGenFramebuffers(1)
    Canvas._OIT_Textures=[int(Item) for Item in GL.glGenTextures(2)]
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER,Canvas._OIT_Framebuffer)
    Width,Height=Canvas._Size
    for Index,(Texture,Internal,Format) in enumerate(zip(Canvas._OIT_Textures,(GL.GL_RGBA16F,GL.GL_R16F),(GL.GL_RGBA,GL.GL_RED))):
        GL.glBindTexture(GL.GL_TEXTURE_2D,Texture)
        GL.glTexImage2D(GL.GL_TEXTURE_2D,0,Internal,Width,Height,0,Format,GL.GL_HALF_FLOAT,None)
        GL.glTexParameteri(GL.GL_TEXTURE_2D,GL.GL_TEXTURE_MIN_FILTER,GL.GL_NEAREST)
        GL.glTexParameteri(GL.GL_TEXTURE_2D,GL.GL_TEXTURE_MAG_FILTER,GL.GL_NEAREST)
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER,GL.GL_COLOR_ATTACHMENT0+Index,GL.GL_TEXTURE_2D,Texture,0)
    GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER,GL.GL_DEPTH_ATTACHMENT,GL.GL_TEXTURE_2D,Canvas._Textures[2],0)
    GL.glDrawBuffers(2,[GL.GL_COLOR_ATTACHMENT0,GL.GL_COLOR_ATTACHMENT1])
    if GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER)!=GL.GL_FRAMEBUFFER_COMPLETE:
        raise RuntimeError('Transparency framebuffer incomplete')

def Draw(Canvas,Objects,OIT=False,Picking=False):
    Cache=Programs(Canvas)
    Previous=None
    for Object_Id,Object in Objects:
        if Object['Mode']==GL.GL_POINTS and not Picking and not Object.get('Lighting',False):
            Colored=Object['Solid_Color'] is None
            Large=Object['Size']>1
            Program=Point_Program(Canvas,Colored,OIT,Large)
            if Large:
                GL.glEnable(GL.GL_PROGRAM_POINT_SIZE)
            else:
                GL.glDisable(GL.GL_PROGRAM_POINT_SIZE)
                GL.glPointSize(1)
            GL.glUseProgram(Program)
            GL.glUniformMatrix4fv(Uniform_Location(Canvas,Program,'Matrix'),1,GL.GL_TRUE,np.asarray((Object['Clip_Matrix'] if 'Clip_Matrix' in Object else Canvas.Matrix()@Object['Matrix']),np.float32))
            if Large:
                GL.glUniform1f(Uniform_Location(Canvas,Program,'Point_Size'),Object['Size'])
            if not Colored:
                GL.glUniform4f(Uniform_Location(Canvas,Program,'Constant_Color'),*Object['Solid_Color'])
            if not OIT:
                GL.glDrawBuffers(1,[GL.GL_COLOR_ATTACHMENT0])
            GL.glBindVertexArray(Object['VAO'])
            GL.glDrawArrays(GL.GL_POINTS,0,len(Object['Points']))
            if not OIT:
                GL.glDrawBuffers(2,[GL.GL_COLOR_ATTACHMENT0,GL.GL_COLOR_ATTACHMENT1])
            GL.glEnable(GL.GL_PROGRAM_POINT_SIZE)
            Previous=None
            continue
        Wide=Object['Mode']==GL.GL_LINES and Object.get('Line_Width',1)>1
        Program=Cache[(Wide,OIT)]
        if Program!=Previous:
            GL.glUseProgram(Program)
            Previous=Program
        GL.glUniformMatrix4fv(Uniform_Location(Canvas,Program,'Matrix'),1,GL.GL_TRUE,np.asarray((Object['Clip_Matrix'] if 'Clip_Matrix' in Object else Canvas.Matrix()@Object['Matrix']),np.float32))
        GL.glUniform1f(Uniform_Location(Canvas,Program,'Point_Size'),Object['Size'])
        GL.glUniform1i(Uniform_Location(Canvas,Program,'Lighting'),Object.get('Lighting',False))
        GL.glUniformMatrix3fv(Uniform_Location(Canvas,Program,'Normal_Matrix'),1,GL.GL_TRUE,np.asarray(Object.get('Normal_Matrix',np.eye(3)),np.float32))
        if Wide:
            GL.glUniform2f(Uniform_Location(Canvas,Program,'Viewport_Size'),*Canvas._Size)
            GL.glUniform1f(Uniform_Location(Canvas,Program,'Stroke_Width'),Object.get('Line_Width',1))
        if not OIT:
            GL.glUniform1ui(Uniform_Location(Canvas,Program,'Object_Id'),Object_Id if Object['Pickable'] else 0)
        GL.glBindVertexArray(Object['VAO'])
        GL.glUniform1i(Uniform_Location(Canvas,Program,'Texture_Mode'),'Glyph_Texture' in Object)
        if 'Glyph_Texture' in Object:
            GL.glActiveTexture(GL.GL_TEXTURE0)
            GL.glBindTexture(GL.GL_TEXTURE_2D,Object['Glyph_Texture'])
            GL.glUniform1i(Uniform_Location(Canvas,Program,'Glyph_Image'),0)
        GL.glUniform1i(Uniform_Location(Canvas,Program,'Constant_Mode'),Object['Solid_Color'] is not None)
        if Object['Solid_Color'] is not None:
            GL.glVertexAttrib4f(1,*Object['Solid_Color'])
            GL.glUniform4f(Uniform_Location(Canvas,Program,'Constant_Color'),*Object['Solid_Color'])
        GL.glDrawArrays(Object['Mode'],0,len(Object['Points']))

def Point_Colors(Object,Colors):
    import ctypes
    Object['Colors']=Colors
    Object['Appearance_Version']=Object.get('Appearance_Version',0)+1
    GL.glBindVertexArray(Object['VAO'])
    if Colors.ndim==1:
        Object['Solid_Color']=Colors
        GL.glDisableVertexAttribArray(1)
        return
    Object['Solid_Color']=None
    Selected=Colors if len(Colors)==len(Object['Points']) else Colors[Object['Ids']]
    Packed=np.ascontiguousarray(Selected) if Selected.dtype==np.uint8 else CPU.Pack_RGBA(Selected)
    if 'Color_Buffer' not in Object:
        Object['Color_Buffer']=GL.glGenBuffers(1)
        Object['Buffers'].append(Object['Color_Buffer'])
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER,Object['Color_Buffer'])
    GL.glBufferData(GL.GL_ARRAY_BUFFER,Packed.nbytes,Packed,GL.GL_STATIC_DRAW)
    GL.glEnableVertexAttribArray(1)
    _Vertex_Attrib_Pointer(1,4,GL.GL_UNSIGNED_BYTE,True,4,ctypes.c_void_p(0))

def Glyph_Texture(Canvas,Object,UV,Pixels):
    import ctypes
    GL.glBindVertexArray(Object['VAO'])
    Buffer=Object.get('Glyph_UV_Buffer')
    if Buffer is None:
        Buffer=GL.glGenBuffers(1)
        Object['Buffers'].append(Buffer)
        Object['Glyph_UV_Buffer']=Buffer
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER,Buffer)
    GL.glBufferData(GL.GL_ARRAY_BUFFER,UV.nbytes,UV,GL.GL_STATIC_DRAW)
    GL.glEnableVertexAttribArray(3)
    _Vertex_Attrib_Pointer(3,2,GL.GL_FLOAT,False,8,ctypes.c_void_p(0))
    Texture=Object.get('Glyph_Texture')
    if Texture is None:
        Texture=GL.glGenTextures(1)
    Object['Glyph_Texture']=Texture
    GL.glActiveTexture(GL.GL_TEXTURE0)
    GL.glBindTexture(GL.GL_TEXTURE_2D,Texture)
    GL.glTexImage2D(GL.GL_TEXTURE_2D,0,GL.GL_RGBA8,Pixels.shape[1],Pixels.shape[0],0,GL.GL_RGBA,GL.GL_UNSIGNED_BYTE,Pixels)
    GL.glTexParameteri(GL.GL_TEXTURE_2D,GL.GL_TEXTURE_MIN_FILTER,GL.GL_NEAREST)
    GL.glTexParameteri(GL.GL_TEXTURE_2D,GL.GL_TEXTURE_MAG_FILTER,GL.GL_NEAREST)
    GL.glTexParameteri(GL.GL_TEXTURE_2D,GL.GL_TEXTURE_WRAP_S,GL.GL_CLAMP_TO_EDGE)
    GL.glTexParameteri(GL.GL_TEXTURE_2D,GL.GL_TEXTURE_WRAP_T,GL.GL_CLAMP_TO_EDGE)

def Normal_Buffer(Object,Normals):
    import ctypes
    Values=np.ascontiguousarray(Normals,dtype=np.float32)
    GL.glBindVertexArray(Object['VAO'])
    Buffer=GL.glGenBuffers(1)
    Object['Buffers'].append(Buffer)
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER,Buffer)
    GL.glBufferData(GL.GL_ARRAY_BUFFER,Values.nbytes,Values,GL.GL_STATIC_DRAW)
    GL.glEnableVertexAttribArray(4)
    _Vertex_Attrib_Pointer(4,3,GL.GL_FLOAT,False,12,ctypes.c_void_p(0))

def Present(Canvas,Width,Height):
    GL.glActiveTexture(GL.GL_TEXTURE0)
    GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER,Canvas._Framebuffer)
    GL.glReadBuffer(GL.GL_COLOR_ATTACHMENT0)
    GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER,0)
    try:
        GL.glBlitFramebuffer(0,0,Width,Height,0,0,Width,Height,GL.GL_COLOR_BUFFER_BIT,GL.GL_NEAREST)
        Canvas.SwapBuffers()
    finally:
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER,Canvas._Framebuffer)

def Render(Canvas,Width=None,Height=None):
    Canvas._Initialize()
    Scale=Canvas.GetContentScaleFactor()
    Width=int(Width or max(1,Canvas.GetClientSize().width*Scale))
    Height=int(Height or max(1,Canvas.GetClientSize().height*Scale))
    Canvas._Target_Create(Width,Height)
    Canvas._Selection_Dirty=True
    Visible=[(Id,Object) for Id,Object in Canvas._Objects.items() if Object['Visible']]
    Key=(Canvas._Framebuffer,Width,Height,tuple(getattr(Canvas,'_Clear_Color',[.02,.03,.05,1])),tuple((Id,Object['VAO'],Object.get('Appearance_Version',0),Object['Mode'],Object['Size'],Object.get('Layer',0),Object.get('Screen',False),Object.get('Translucent',False),Object.get('Lighting',False),Object.get('Line_Width',1),Object.get('Glyph_Texture'),tuple(Object['Solid_Color']) if Object['Solid_Color'] is not None else None,np.asarray((Object['Clip_Matrix'] if 'Clip_Matrix' in Object else Canvas.Matrix()@Object['Matrix'])).tobytes(),np.asarray(Object.get('Normal_Matrix',[])).tobytes()) for Id,Object in Visible))
    if Key==getattr(Canvas,'_Completed_Render_Key',None):
        Present(Canvas,Width,Height)
        Canvas._Reused_Frames=getattr(Canvas,'_Reused_Frames',0)+1
        return Width,Height
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER,Canvas._Framebuffer)
    GL.glDrawBuffers(2,[GL.GL_COLOR_ATTACHMENT0,GL.GL_COLOR_ATTACHMENT1])
    GL.glViewport(0,0,Width,Height)
    GL.glDepthMask(True)
    GL.glDepthFunc(GL.GL_LEQUAL)
    GL.glColorMaski(0,True,True,True,True)
    GL.glColorMaski(1,True,True,True,True)
    GL.glClearBufferfv(GL.GL_COLOR,0,np.array(getattr(Canvas,'_Clear_Color',[.02,.03,.05,1]),np.float32))
    GL.glClearBufferuiv(GL.GL_COLOR,1,np.zeros(4,np.uint32))
    GL.glClearBufferfv(GL.GL_DEPTH,0,np.array([1],np.float32))
    Layers=sorted(set(Object.get('Layer',0) for _,Object in Visible))
    for Layer in Layers:
        Objects=[(Id,Object) for Id,Object in Visible if Object.get('Layer',0)==Layer]
        if Layer!=0:
            GL.glDepthMask(True)
            GL.glClearBufferfv(GL.GL_DEPTH,0,np.array([1],np.float32))
        Screen=[Item for Item in Objects if Item[1].get('Screen',False)]
        World=[Item for Item in Objects if not Item[1].get('Screen',False)]
        Opaque=[Item for Item in World if not Item[1].get('Translucent',False)]
        Transparent=[Item for Item in World if Item[1].get('Translucent',False)]
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glDepthMask(True)
        GL.glDisablei(GL.GL_BLEND,0)
        GL.glDisablei(GL.GL_BLEND,1)
        Draw(Canvas,Opaque)
        if Transparent:
            Transparency_Target(Canvas)
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER,Canvas._OIT_Framebuffer)
            GL.glDrawBuffers(2,[GL.GL_COLOR_ATTACHMENT0,GL.GL_COLOR_ATTACHMENT1])
            GL.glClearBufferfv(GL.GL_COLOR,0,np.array([0,0,0,1],np.float32))
            GL.glClearBufferfv(GL.GL_COLOR,1,np.zeros(4,np.float32))
            GL.glDepthMask(False)
            GL.glEnablei(GL.GL_BLEND,0)
            GL.glEnablei(GL.GL_BLEND,1)
            GL.glBlendFuncSeparate(GL.GL_ONE,GL.GL_ONE,GL.GL_ZERO,GL.GL_ONE_MINUS_SRC_ALPHA)
            Draw(Canvas,Transparent,True)
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER,Canvas._Framebuffer)
            GL.glDrawBuffers(1,[GL.GL_COLOR_ATTACHMENT0])
            GL.glDisable(GL.GL_DEPTH_TEST)
            GL.glBlendFuncSeparate(GL.GL_SRC_ALPHA,GL.GL_ONE_MINUS_SRC_ALPHA,GL.GL_ONE,GL.GL_ONE_MINUS_SRC_ALPHA)
            Program=Programs(Canvas)['Resolve']
            GL.glUseProgram(Program)
            for Index,Name in enumerate(('Accumulation','Opacities')):
                GL.glActiveTexture(GL.GL_TEXTURE0+Index)
                GL.glBindTexture(GL.GL_TEXTURE_2D,Canvas._OIT_Textures[Index])
                GL.glUniform1i(Uniform_Location(Canvas,Program,Name),Index)
            GL.glBindVertexArray(Canvas._Quad_VAO)
            GL.glDrawArrays(GL.GL_TRIANGLES,0,3)
            GL.glDrawBuffers(2,[GL.GL_COLOR_ATTACHMENT0,GL.GL_COLOR_ATTACHMENT1])
            GL.glEnable(GL.GL_DEPTH_TEST)
            GL.glDepthMask(True)
            GL.glDisablei(GL.GL_BLEND,0)
            GL.glDisablei(GL.GL_BLEND,1)
            GL.glColorMaski(0,False,False,False,False)
            Draw(Canvas,[],Picking=True)
            GL.glColorMaski(0,True,True,True,True)
        if Screen:
            GL.glEnablei(GL.GL_BLEND,0)
            GL.glDisablei(GL.GL_BLEND,1)
            GL.glBlendFuncSeparate(GL.GL_SRC_ALPHA,GL.GL_ONE_MINUS_SRC_ALPHA,GL.GL_ONE,GL.GL_ONE_MINUS_SRC_ALPHA)
            GL.glColorMaski(1,False,False,False,False)
            GL.glDisable(GL.GL_DEPTH_TEST)
            GL.glDepthMask(False)
            Draw(Canvas,Screen)
            GL.glColorMaski(1,True,True,True,True)
    GL.glDepthMask(True)
    GL.glEnable(GL.GL_DEPTH_TEST)
    Present(Canvas,Width,Height)
    Canvas._Completed_Render_Key=Key
    Canvas._Drawn_Frames=getattr(Canvas,'_Drawn_Frames',0)+1
    return Width,Height

def Selection(Canvas):
    if not getattr(Canvas,'_Selection_Dirty',True):
        return
    Canvas.SetCurrent(Canvas._Context)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER,Canvas._Framebuffer)
    GL.glDrawBuffers(2,[GL.GL_COLOR_ATTACHMENT0,GL.GL_COLOR_ATTACHMENT1])
    GL.glEnable(GL.GL_DEPTH_TEST)
    GL.glDepthFunc(GL.GL_LEQUAL)
    GL.glDepthMask(True)
    GL.glColorMaski(0,False,False,False,False)
    GL.glColorMaski(1,True,True,True,True)
    GL.glDisablei(GL.GL_BLEND,0)
    GL.glDisablei(GL.GL_BLEND,1)
    GL.glClearBufferuiv(GL.GL_COLOR,1,np.zeros(4,np.uint32))
    GL.glClearBufferfv(GL.GL_DEPTH,0,np.array([1],np.float32))
    Objects=[(Id,Object) for Id,Object in Canvas._Objects.items() if Object['Visible'] and Object['Pickable'] and Object.get('Layer',0)==0 and not Object.get('Screen',False)]
    Draw(Canvas,Objects,Picking=True)
    GL.glColorMaski(0,True,True,True,True)
    Canvas._Selection_Dirty=False

def Release(Canvas):
    if hasattr(Canvas,'_OIT_Framebuffer'):
        GL.glDeleteFramebuffers(1,[Canvas._OIT_Framebuffer])
        GL.glDeleteTextures(Canvas._OIT_Textures)
        del Canvas._OIT_Framebuffer
        Canvas._OIT_Size=None
    if hasattr(Canvas,'_Direct_Programs'):
        for Program in Canvas._Direct_Programs.values():
            GL.glDeleteProgram(Program)
        GL.glDeleteVertexArrays(1,[Canvas._Quad_VAO])
        del Canvas._Direct_Programs
