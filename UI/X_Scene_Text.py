"""FreeType glyph pixels with Native text metrics, rendered directly by GL."""
from functools import lru_cache
from pathlib import Path
import math
import json
from types import SimpleNamespace
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import os
import sys

@lru_cache(maxsize=256)
def Font(Family,Size,Bold,Italic):
    # Use installed fonts; no third-party renderer font extraction is shipped.
    Family_Key = str(Family).strip().lower()
    Windows_Name = {'arial':'arial', 'courier':'cour', 'courier new':'cour', 'times':'times', 'times new roman':'times'}.get(Family_Key, 'arial')
    Suffix = ('bi' if Bold and Italic else 'bd' if Bold else 'i' if Italic else '')
    Linux_Name = 'DejaVuSansMono' if 'courier' in Family_Key else 'DejaVuSerif' if 'times' in Family_Key else 'DejaVuSans'
    Linux_Name += '-BoldOblique' if Bold and Italic else '-Bold' if Bold else '-Oblique' if Italic else ''
    Candidates = [Path(os.environ.get('WINDIR', r'C:\Windows'))/'Fonts'/(Windows_Name+Suffix+'.ttf'), Path('/usr/share/fonts/truetype/dejavu')/(Linux_Name+'.ttf'), Path('/usr/share/fonts/truetype/liberation2')/('LiberationSans-Regular.ttf')]
    for File in Candidates:
        if File.is_file():
            return ImageFont.truetype(str(File), max(1, Size), layout_engine=ImageFont.Layout.BASIC)
    return ImageFont.load_default(size=max(1, Size))

def Raster(Text,Style):
    return _Raster_Cached(Text,tuple(sorted(Style._Values.items())))

@lru_cache(maxsize=512)
def _Raster_Cached(Text,Values):
    return _Raster(Text,SimpleNamespace(_Values=dict(Values)))

def _Raster(Text,Style):
    Values=Style._Values
    Family=Values.get('FontFamily',('Arial',))[0]
    Size=int(Values.get('FontSize',(12,))[0])
    Face=Font(Family,Size,bool(Values.get('Bold',(False,))[0]),bool(Values.get('Italic',(False,))[0]))
    Lines=Text.split('\n')
    Ref=Face.getbbox('_/7Agfy',anchor='ls')
    Ascent=-Ref[1]
    Height=Ref[3]-Ref[1]
    Spacing=int((float(Values.get('LineSpacing',(1,))[0])-1)*Height)
    Logical_Width=max(1,max(int(round(Face.getlength(Line))) for Line in Lines))
    Ink_Left=min(0,min(Face.getbbox(Line,anchor='ls')[0] for Line in Lines))
    Ink_Right=max(Logical_Width,max(Face.getbbox(Line,anchor='ls')[2] for Line in Lines))
    Width=Ink_Right-Ink_Left
    Opacity=float(Values.get('BackgroundOpacity',(0,))[0])
    Pad=2 if int(Opacity*255)>0 else 0
    Total_Height=max(1,Height*len(Lines)+Spacing*(len(Lines)-1))
    Mask=Image.new('L',(Width+Pad*2,Total_Height+Pad*2))
    Draw=ImageDraw.Draw(Mask)
    for Index,Line in enumerate(Lines):
        Draw.text((Pad-Ink_Left,Pad+Ascent+Index*(Height+Spacing)),Line,font=Face,fill=255,anchor='ls')
    Coverage=np.asarray(Mask,dtype=np.float32)/255
    Foreground=np.asarray(Values.get('Color',(1,1,1)),dtype=float)
    Background=np.asarray(Values.get('BackgroundColor',(0,0,0)),dtype=float)
    Background_Alpha=int(Opacity*255)/255
    Alpha=Coverage+Background_Alpha*(1-Coverage)
    RGB=(Foreground*Coverage[:,:,None]+Background*Background_Alpha*(1-Coverage[:,:,None]))/np.maximum(Alpha[:,:,None],1e-9)
    Colors=np.dstack((RGB,Alpha)).astype(np.float32)
    X=Ink_Left-Pad
    Y=-Pad
    if Values.get('Justification')==('Center',):
        X=-int((Logical_Width+2*Pad)*.5)+Ink_Left
    if Values.get('VerticalJustification')==('Center',):
        Y=-int(Mask.height*.5)
    if Values.get('Shadow',(False,))[0]:
        Rows,Columns=np.nonzero(Colors[:,:,3]>0)
        New_Height=max(Colors.shape[0],int(Rows.max())+2) if len(Rows) else Colors.shape[0]
        New_Width=max(Colors.shape[1],int(Columns.max())+2) if len(Columns) else Colors.shape[1]
        Larger=np.zeros((New_Height,New_Width,4),np.float32)
        Shadow=np.zeros_like(Larger)
        Shadow[1:min(New_Height,Colors.shape[0]+1),1:min(New_Width,Colors.shape[1]+1),3]=Colors[:New_Height-1,:New_Width-1,3]
        Larger[:Colors.shape[0],:Colors.shape[1]]=Colors
        A=Larger[:,:,3]
        B=Shadow[:,:,3]
        Total=A+B*(1-A)
        Shadow_Color=1 if float(np.sum(Foreground))<1.5 else 0
        Larger[:,:,:3]=(Larger[:,:,:3]*A[:,:,None]+Shadow_Color*B[:,:,None]*(1-A[:,:,None]))/np.maximum(Total[:,:,None],1e-9)
        Larger[:,:,3]=Total
        Colors=Larger
        Y-=New_Height-Mask.height
    return Colors,(X,Y)

@lru_cache(maxsize=256)
def Caption_Size(Text,Width,Height):
    Width=max(10,Width)
    Height=max(10,Height)
    Result=1
    for Size in range(1,128):
        Face=Font('Arial',Size,True,False)
        Box=Face.getbbox('_/7Agfy',anchor='ls')
        Ink=Face.getbbox(Text,anchor='ls')
        H=Box[3]-Box[1]
        Text_Height=max(H,-Box[1]+Ink[3]+1)
        Text_Width=max(int(round(Face.getlength(Text))),Ink[2]+1)
        if Text_Width>Width or Text_Height>Height:
            break
        Result=Size
    return Result

def Geometry(Actor,Renderer,Window):
    Colors,Offset=Raster(str(Actor._Values.get('Input',('',))[0]),Actor.GetTextProperty())
    Position=Actor.GetPosition()
    Depth=-.999
    if not getattr(Actor,'_Native_Actor2D',False):
        World=Actor.GetMatrix()._Data@np.r_[0,0,0,1]
        Width,Height=Window.GetSize()
        Viewport=np.asarray(Renderer.GetViewport())
        Rounded_Size=np.floor(np.array([Width,Height])*(Viewport[2:]-Viewport[:2])+.5)
        Rounded_Origin=np.floor(np.array([Width,Height])*Viewport[:2]+.5)
        Aspect=Rounded_Size[0]/max(Rounded_Size[1],1e-9)
        Clip=Renderer._Camera.GetCompositeProjectionTransformMatrix(Aspect,-1,1)._Data@World
        Position=(Clip[:2]/Clip[3]+1)*.5*Rounded_Size+Rounded_Origin
        Depth=float(Clip[2]/Clip[3])
    X,Y=np.floor(np.asarray(Position[:2])+.5)+Offset
    Rows,Columns=np.nonzero(Colors[:,:,3]>0)
    Points=np.column_stack((Columns+X+.5,Colors.shape[0]-Rows-1+Y+.5,np.full(len(Rows),Depth)))
    return Points,Colors[Rows,Columns]

def Quad(Actor,Renderer,Window):
    Text=str(Actor._Values.get('Input',('',))[0])
    Style=Actor.GetTextProperty()
    Position=Actor.GetPosition()
    Depth=-.999
    Is_2D=bool(getattr(Actor,'_Native_Actor2D',False))
    if not Is_2D:
        Width,Height=Window.GetSize()
        Viewport=np.asarray(Renderer.GetViewport())
        Rounded_Size=np.floor(np.array([Width,Height])*(Viewport[2:]-Viewport[:2])+.5)
        Rounded_Origin=np.floor(np.array([Width,Height])*Viewport[:2]+.5)
        Aspect=Rounded_Size[0]/max(Rounded_Size[1],1e-9)
        World=Actor.GetMatrix()._Data@np.r_[0,0,0,1]
        Clip=Renderer._Camera.GetCompositeProjectionTransformMatrix(Aspect,-1,1)._Data@World
        Position=(Clip[:2]/Clip[3]+1)*.5*Rounded_Size+Rounded_Origin
        Depth=float(Clip[2]/Clip[3])
        if getattr(Actor,'_Caption',False):
            Position=(Clip[:2]/Clip[3]+1)*.5*Rounded_Size+Viewport[:2]*[Width,Height]
            Extent=Rounded_Size*np.array([Actor._Values.get('Width',(.12,))[0],Actor._Values.get('Height',(.12,))[0]])
            Size=np.floor(Position+Extent)-np.floor(Position)-6
            Style=SimpleNamespace(_Values=dict(Style._Values))
            Style._Values['FontSize']=(Caption_Size(Text,int(Size[0]),int(Size[1])),)
            Position=np.floor(Position)+3
            Actor._Caption_Layout={'Text':Text,'Position':Position.tolist(),'Box':Size.tolist(),'Font_Size':Style._Values['FontSize'][0],'Viewport':Viewport.tolist(),'Viewport_Size':(np.array([Width,Height])*(Viewport[2:]-Viewport[:2])).tolist()}
            Is_2D=True
        else:
            Viewport_Size=Rounded_Size
            Viewport_Origin=Rounded_Origin
            Position=(Clip[:2]/Clip[3]+1)*.5*(Viewport_Size-1)+Viewport_Origin+.5
    Colors,Offset=Raster(Text,Style)
    X,Y=(np.floor(np.asarray(Position[:2])+.5) if Is_2D else np.floor(np.asarray(Position[:2])))+Offset
    Height,Width=Colors.shape[:2]
    Texture_Width=2**int(math.ceil(math.log2(max(1,Width))))
    Texture_Height=2**int(math.ceil(math.log2(max(1,Height))))
    Pixels=np.zeros((Texture_Height,Texture_Width,4),np.uint8)
    Pixels[:Height,:Width]=np.flipud(np.clip(np.round(Colors*255),0,255).astype(np.uint8))
    Points=np.array([[X,Y,Depth],[X,Y+Height,Depth],[X+Width,Y+Height,Depth],[X,Y,Depth],[X+Width,Y+Height,Depth],[X+Width,Y,Depth]])
    U,V=Width/Texture_Width,Height/Texture_Height
    UV=np.array([[0,0],[0,V],[U,V],[0,0],[U,V],[U,0]],np.float32)
    if not Is_2D:
        W,H=Window.GetSize()
        Viewport=np.asarray(Renderer.GetViewport())
        Viewport_Size=np.floor(np.array([W,H])*(Viewport[2:]-Viewport[:2])+.5)
        Viewport_Origin=np.floor(np.array([W,H])*Viewport[:2]+.5)
        NDC=np.c_[(Points[:,:2]-Viewport_Origin-.5)/(Viewport_Size-1)*2-1,Points[:,2],np.ones(len(Points))]
        Aspect=Viewport_Size[0]/max(Viewport_Size[1],1e-9)
        Inverse=np.linalg.inv(Renderer._Camera.GetCompositeProjectionTransformMatrix(Aspect,-1,1)._Data)
        World=NDC@Inverse.T
        Points=World[:,:3]/World[:,3:4]
    return Points,UV,Pixels
