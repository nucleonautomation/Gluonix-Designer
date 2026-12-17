"""Shared surfaces and real child frames for compound layout widgets."""

from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from .X_Frame import Frame
from .X_Base import _Event, _Maybe_Call, _PIL_To_Surface_Bitmap
from .X_Platform import Toolkit
from .X_Regions import Names, Regions, Require_Layout

@lru_cache(maxsize=48)
def _Font(Size, Bold, Wide=False):
    Families = ["seguisb.ttf","DejaVuSans-Bold.ttf"] if Bold else ["segoeui.ttf","DejaVuSans.ttf"]
    if Wide:
        # Pillow does not substitute a font when the selected face lacks a glyph.
        Families = (["msyhbd.ttc","NotoSansCJK-Bold.ttc"] if Bold else ["msyh.ttc","NotoSansCJK-Regular.ttc"]) + ["wqy-zenhei.ttc","unifont.otf"] + Families
    for Family in Families:
        try:
            return ImageFont.truetype(Family,Size)
        except OSError:
            pass
    return ImageFont.load_default(size=Size)

def _Wide_Text(Text):
    return any(0x3000 <= ord(Char) <= 0x9fff or 0xac00 <= ord(Char) <= 0xd7af for Char in Text)

def Inside(Box, X, Y):
    Left, Top, Width, Height = Box
    return Left <= X < Left+Width and Top <= Y < Top+Height

class Surface(Frame):
    _Config_Default = dict(Frame._Config_Default, Background="#FFFFFF", Foreground="#202941", Accent="#5549E8",
                           Muted="#65718B", Surface_Color="#F3F5FB", Highlight="#EFEEFF", Font_Size=13,
                           Header_Size=34, Design_Mode=False)

    def __init__(self, Main, **Options):
        self._Panes = {}
        self._Headers = {}
        self._Boxes = {}
        self._Visible = set()
        self._Hover_Key = None
        self._Bounds_Key = None
        self._Held = None
        super().__init__(Main, **Options)

    def Config(self, **Input):
        Values = {Key:getattr(self,"_"+Key) for Key in self._Config}
        if self._Type in ("Tabs","Document_Tabs","Accordion") and "Choices" in Input:
            Keys = Names(Input["Choices"])
            if "Active" not in Input and self._Active not in Keys:
                Input["Active"] = Keys[0] if Keys else ""
        Require_Layout(self._Type, {**Values,**Input})
        # A host resize or color change is independent of a user's selection.
        Listener = self._On_Change
        self._On_Change = False
        try:
            return super().Config(**Input)
        finally:
            self._On_Change = Listener

    def _Create_Widget(self, Parent):
        Widget = super()._Create_Widget(Parent)
        Widget.Bind(Toolkit.EVT_SIZE,self._Sized)
        return Widget

    def Create(self):
        Fresh = self._Widget is None
        super().Create()
        if Fresh and self._Widget and not self._Design_Mode:
            from .X_Custom import _Create_Wrapped_Handler
            for Kind, Handler in ((Toolkit.EVT_LEFT_DOWN,self._Press),(Toolkit.EVT_LEFT_UP,self._Release),
                                  (Toolkit.EVT_MOTION,self._Pointer),(Toolkit.EVT_LEAVE_WINDOW,self._Leave),
                                  (Toolkit.EVT_KEY_DOWN,self._Key)):
                self._Widget.Bind(Kind,_Create_Wrapped_Handler(self._Widget,Handler))
        return self

    def _Sized(self, Event):
        Event.Skip()
        if self._Widget:
            self._Arrange()

    def _Apply_Value(self):
        if self._Widget:
            self._Arrange()
        return self

    def _Options(self):
        return {Key:getattr(self,"_"+Key) for Key in self._Config}

    def _Arrange(self):
        Size = self._Widget.GetClientSize()
        Width, Height = max(1,Size.width),max(1,Size.height)
        self._Boxes, self._Visible, self._Headers = Regions(self._Type,self._Options(),Width,Height)
        if getattr(self,"_Header_Only",False) or getattr(self,"_Divider_Only",False):
            self._Boxes = {}
        for Name in list(self._Panes):
            if Name not in self._Boxes:
                self._Panes.pop(Name).Delete()
        for Name, (X,Y,W,H) in self._Boxes.items():
            Box = dict(Left=X,Top=Y,Width=max(1,W),Height=max(1,H),Background=self._Background)
            Show = Name in self._Visible and min(W,H)>0
            if Name not in self._Panes:
                self._Panes[Name] = Frame(self,Display=Show,Mode="Place",**Box).Create()
            Pane = self._Panes[Name]
            if any(getattr(Pane,"_"+Key)!=Value for Key,Value in Box.items()):
                Pane.Config(**Box)
            if Pane._Display != Show:
                Pane.Show() if Show else Pane.Hide()
        self._Widget.Refresh(False)

    def _Changed(self, Action, Value, **Details):
        if self._On_Change:
            _Maybe_Call(self._On_Change,_Event(self,Value=Value,Args=dict(action=Action,**Details)))

    def _Draw_Content(self, DC, Size):
        if min(Size.width,Size.height)<1:
            return
        Bitmap = Image.new("RGBA",(Size.width,Size.height),self._Get_Background())
        self._Drawing = ImageDraw.Draw(Bitmap)
        self._Paint(Size.width,Size.height)
        self._Drawing = None
        DC.DrawBitmap(_PIL_To_Surface_Bitmap(Bitmap),0,0)

    def _Box(self, Box, Color, Radius=0):
        X,Y,W,H = Box
        if W>0 and H>0:
            self._Drawing.rounded_rectangle((X,Y,X+W-1,Y+H-1),Radius,fill=Color)

    def _Text(self, X,Y,Label,Limit,Color=None,Bold=False,Size=None,Anchor="lm"):
        Text = str(Label).replace("\n"," ")[:max(0,int(Limit))]
        Wide = _Wide_Text(Text)
        Font = _Font(max(1,int(Size or self._Font_Size)),Bold,Wide)
        if Font.getlength(Text)>Limit:
            Low, High = 0,len(Text)
            while Low<High:
                Middle = (Low+High+1)//2
                if Font.getlength(Text[:Middle]+"…")<=Limit:
                    Low = Middle
                else:
                    High = Middle-1
            Text = Text[:Low]+"…" if Low else ""
        self._Drawing.text((X,Y),Text,font=Font,fill=Color or self._Foreground,anchor=Anchor)

    def _Hit(self, Event):
        return next((Key for Key,Box in self._Headers.items() if Inside(Box,Event.x,Event.y)),None)

    def _Pointer(self, Event):
        if self._Held is not None and Event.event.LeftIsDown():
            self._Drag(Event)
        else:
            self._Motion(Event)

    def _Motion(self, Event):
        Key = self._Hit(Event)
        if Key != self._Hover_Key:
            self._Hover_Key = Key
            self._Widget.SetCursor(Toolkit.Cursor(Toolkit.CURSOR_HAND if Key is not None else Toolkit.CURSOR_ARROW))
            self._Widget.Refresh(False)

    def _Leave(self, Event):
        self._Hover_Key = None
        self._Widget.Refresh(False)

    def _Press(self, Event):
        self._Held = self._Hit(Event)
        if self._Held is not None:
            self._Widget.SetFocus()
            self._Widget.CaptureMouse()

    def _Release(self, Event):
        Held, self._Held = self._Held, None
        if self._Widget.HasCapture():
            self._Widget.ReleaseMouse()
        if Held is not None and Held == self._Hit(Event):
            self._Choose(Held)

    def _Drag(self, Event):
        self._Motion(Event)

    def _Key(self, Event):
        Event.event.Skip()

    def Clear(self):
        for Pane in self._Panes.values():
            Pane.Clear()
        return self

    def Delete(self):
        if self._Widget and self._Widget.HasCapture():
            self._Widget.ReleaseMouse()
        self._Held = self._Hover_Key = None
        # Final geometry callbacks during native destruction can still look up existing panes.
        super().Delete()
        self._Boxes.clear()
        self._Panes.clear()
        self._Headers.clear()

class Container(Surface):
    def Pane(self, Name):
        """Return the persistent UI.Frame for this page or side."""
        if Name not in self._Panes:
            raise ValueError("Unknown pane "+str(Name)+". Create the container first.")
        return self._Panes[Name]

    def Panes(self):
        return list(self._Boxes)
