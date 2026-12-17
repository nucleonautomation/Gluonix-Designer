"""Window hosts, movable document tabs and equal editor groups for TK and WB."""

import sys
from .X_Frame import Frame
from .X_Tabs import Tabs
from .X_Platform import Toolkit, Base

class Document_Tabs(Tabs):
    """Tabs that report a Drop outside the strip without deleting the document."""

    def _Release(self, Event):
        Size = self._Widget.GetClientSize()
        if self._Held and self._Held[0]=="Select" and not (0<=Event.x<Size.width and 0<=Event.y<Size.height):
            Name = self._Held[1]
            self._Held = None
            if self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self._Changed("Drop",Name,x_root=Event.x_root,y_root=Event.y_root)
        else:
            super()._Release(Event)

class Workspace(Frame):
    """A frame that tiles child frames without replacing their content."""

    def Tile(self, Frames, Columns=2, Gap=5):
        if type(Columns) is not int or Columns<1 or Gap<0:
            raise ValueError("Choose at least one column and a non-negative gap.")
        Frames = list(Frames)
        if any(Item._Main is not self for Item in Frames):
            raise ValueError("Tile direct children of the workspace.")
        Size = self._Widget.GetClientSize()
        Rows = max(1,(len(Frames)+Columns-1)//Columns)
        for Index,Item in enumerate(Frames):
            Row, Column = divmod(Index,Columns)
            Count = min(Columns,len(Frames)-Row*Columns)
            Width, Height = (Size.width+Gap)/Count,(Size.height+Gap)/Rows
            X,Y = round(Column*Width),round(Row*Height)
            Item.Config(Left=X,Top=Y,Width=max(1,round((Column+1)*Width)-Gap-X),
                        Height=max(1,round((Row+1)*Height)-Gap-Y))
        return self

def _Visible_Title(Window, Position):
    X,Y = map(int,Position)
    if sys.platform=="win32":
        import ctypes
        from ctypes import wintypes
        Area = wintypes.RECT(X,Y,X+135,Y+32)
        return bool(ctypes.windll.user32.MonitorFromRect(ctypes.byref(Area),0))
    return 0<=X<Window.native.winfo_screenwidth()-60 and 0<=Y<Window.native.winfo_screenheight()-20

class Dock_Manager(Frame):
    """One pinnable document host. A floating host remains in the same UI session."""

    def Float(self, Title="Window", On_Dock=None, On_Resize=None, Topmost=False, Position=None):
        if self._Widget:
            raise ValueError("Float before Create. Use a new host to change parents.")
        self._On_Dock = On_Dock
        self._On_Resize = On_Resize
        self._Window = None
        Width, Height = int(self._Width or 640),int(self._Height or 400)
        self.Config(Width=Width,Height=Height)
        if Base!="WB":
            Style = Toolkit.DEFAULT_FRAME_STYLE | Toolkit.RESIZE_BORDER
            if Topmost:
                Style |= Toolkit.STAY_ON_TOP
            Window = self._Window = Toolkit.Frame(self._Get_Parent(),title=Title,style=Style)
            if self._GUI._Icon_Objects:
                Window.SetIcons(self._GUI._Icon_Objects[-1])
            Window.SetSize((Width,Height))
            Window.native.minsize(300,190)
            if Position and _Visible_Title(Window,Position):
                Window.SetPosition(Position)
            else:
                Window.Centre()
            Window.Bind(Toolkit.EVT_CLOSE,lambda Event:self.Dock())
            Window.Bind(Toolkit.EVT_SIZE,self._Window_Size)
            Window.Show()
            self._Main = Window
        self.Config(Left=0,Top=0)
        self.Create()
        if Base=="WB":
            self._Widget._Float_Event = self._Browser_Window
            self._Widget.extra["portal"] = Title
            self._Widget.Refresh(False)
        return self

    def _Window_Size(self, Event):
        Event.Skip()
        if self._Widget and self._Window:
            Size = self._Window.GetClientSize()
            self._Resize_Host(Size.width,Size.height)

    def _Browser_Window(self, Width, Height):
        if Width and Height:
            self._Resize_Host(Width,Height)
        else:
            self.Dock()

    def _Resize_Host(self, Width, Height):
        if Width<80 or Height<60 or (Width,Height)==(self._Width,self._Height):
            return
        self.Config(Width=Width,Height=Height)
        if self._On_Resize:
            self._On_Resize(Width,Height)

    def Pin(self, Enable=True):
        if getattr(self,"_Window",None):
            self._Window.native.attributes("-topmost",bool(Enable))
            return True
        return False

    def Dock(self):
        Action = getattr(self,"_On_Dock",None)
        if Action:
            Action()
        else:
            self.Delete()

    def Delete(self):
        Window = getattr(self,"_Window",None)
        self._Window = None
        super().Delete()
        if Window:
            Window.Destroy()
