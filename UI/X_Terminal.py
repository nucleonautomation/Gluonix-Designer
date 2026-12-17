"""Interactive terminal view. Creating a widget never starts a shell by default."""

import os
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from .X_Base import _Event, _PIL_To_Surface_Bitmap, _Wheel_Amount
from .X_Frame import Frame
from .X_Platform import Base, Toolkit
from .X_Shell import Session

_Colors = dict(zip("black red green brown blue magenta cyan white brightblack brightred brightgreen brightbrown brightblue brightmagenta brightcyan brightwhite".split(),
    "#161d2b #ff7378 #72d6a5 #f0c877 #84a9ff #dba4ff #67d8e3 #dce5f5 #8292ac #ff9496 #94edbf #ffe093 #a9c4ff #e7c2ff #96f1fc #ffffff".split()))

def _Color(Value, Default):
    if Value in _Colors:
        return _Colors[Value]
    if len(Value)==6 and all(Letter in "0123456789abcdefABCDEF" for Letter in Value):
        return "#"+Value
    return Default

@lru_cache(maxsize=20)
def _Typeface(Size, Bold):
    for Name in (("consolab","DejaVuSansMono-Bold") if Bold else ("consola","DejaVuSansMono")):
        try:
            return ImageFont.truetype(Name+".ttf",Size)
        except OSError:
            pass
    return ImageFont.load_default(size=Size)

class Terminal(Frame):
    _Config_Default = dict(Frame._Config_Default, Background="#111827",Foreground="#e2e8f0",
                           Font_Size=14,Height=250,Shell="",Directory=None,Scrollback=10000,Auto_Start=False)

    def __init__(self, Main, *args, **kwargs):
        self._Session = None
        self._Owned = False
        self._Scroll_Offset = 0
        self._Selection = None
        self._Origin = None
        self._Generation = 0
        super().__init__(Main,*args,**kwargs)

    def _Create_Widget(self, Parent):
        Widget = super()._Create_Widget(Parent)
        if Base=="WB":
            Widget.extra.update(terminal_input=True,precise_wheel=True)
        # Keep input separate from replaceable public Bind callbacks.
        Widget.Bind(Toolkit.EVT_KEY_DOWN,self._Key)
        Widget.Bind(Toolkit.EVT_LEFT_DOWN,self._Click)
        Widget.Bind(Toolkit.EVT_MOTION,self._Drag)
        Widget.Bind(Toolkit.EVT_MOUSEWHEEL,self._Wheel)
        Widget.Bind(Toolkit.EVT_WINDOW_DESTROY,self._Destroyed)
        return Widget

    def Create(self):
        New = self._Widget is None
        super().Create()
        if New and self._Widget and self._Auto_Start:
            self.Start()
        return self

    def _Destroyed(self, Event):
        if self._Owned and Event.GetEventObject() is self._Widget:
            self.Stop()
        Event.Skip()

    def _Attach(self, Connection, Owned=False):
        if self._Owned and self._Session is not Connection:
            self.Stop()
        self._Session = Connection
        self._Owned = Owned
        self._Generation += 1
        self._Offset_Reset()
        if Owned:
            self._Poll(self._Generation)

    def _Poll(self, Generation):
        if self._Widget and self._Session and Generation==self._Generation:
            if self._Session.Poll():
                self._Widget.Refresh(False)
            if not self._Session._Closed.is_set() or not self._Session._Queue.empty():
                self._GUI.After(40,lambda:self._Poll(Generation))
            else:
                self.Stop()

    def Start(self):
        if not self._Widget:
            raise ValueError("Create the terminal before starting it.")
        if self.Running():
            return
        if Base=="WB" and os.environ.get("GLUONIX_ALLOW_TERMINAL")!="1":
            raise PermissionError("The host must explicitly enable GLUONIX_ALLOW_TERMINAL=1 for trusted web sessions.")
        Connection = Session(self._Shell,self._Directory,self._Scrollback)
        Connection.Start(*self._Dimensions(self._Widget.GetClientSize()))
        self._Attach(Connection,True)
        self._Widget.SetFocus()

    def Stop(self):
        if self._Session:
            self._Session.Stop()
        self._Generation += 1
        if self._Widget:
            self._Widget.Refresh(False)

    def Restart(self):
        self.Stop()
        self.Start()

    def Running(self):
        return bool(self._Session and self._Session.Running())

    def Delete(self):
        if self._Owned:
            self.Stop()
        self._Session = None
        super().Delete()

    def Send(self, Text):
        if not self.Running():
            raise ValueError("Start the terminal first.")
        Line = str(Text)
        if "\r" in Line or "\n" in Line:
            raise ValueError("Send one line at a time.")
        self._Offset_Reset()
        self._Session.Write(Line+"\r")

    def Interrupt(self):
        if self.Running():
            self._Session.Write("\x03")

    def _Offset_Reset(self):
        self._Scroll_Offset = 0
        self._Selection = None
        self._Origin = None
        if self._Widget:
            self._Widget.Refresh(False)

    def Clear(self):
        if self._Session:
            self._Session._Screen.reset()
            self._Offset_Reset()

    def _Visible(self):
        Screen = self._Session._Screen
        Count = min(self._Scroll_Offset,len(Screen.history.top))
        Rows = [Screen.buffer[Row] for Row in range(Screen.lines)]
        if Count:
            from itertools import islice
            Prior = list(islice(reversed(Screen.history.top),max(0,Count-Screen.lines),Count))
            Rows = (Prior[::-1]+Rows)[:Screen.lines]
        return Rows

    def Copy(self, Name=False, Main=False):
        if Name or Main:
            return super().Copy(Name,Main)
        if not self._Session:
            return ""
        Columns = self._Session._Screen.columns
        First, Last = sorted(self._Selection) if self._Selection else (0,Columns*self._Session._Screen.lines-1)
        Parts = []
        for Row,Cells in enumerate(self._Visible()):
            Start, End = max(0,First-Row*Columns),min(Columns,Last-Row*Columns+1)
            if End>Start:
                Parts.append("".join(Cells[Index].data for Index in range(Start,End)).rstrip())
        Text = "\n".join(Parts).rstrip()
        if Toolkit.TheClipboard.Open():
            try:
                Toolkit.TheClipboard.SetData(Toolkit.TextDataObject(Text))
            finally:
                Toolkit.TheClipboard.Close()
        return Text

    def Paste(self):
        if self.Running() and Toolkit.TheClipboard.Open():
            try:
                Data = Toolkit.TextDataObject()
                if Toolkit.TheClipboard.GetData(Data):
                    # Never execute a pasted newline or control sequence.
                    self._Offset_Reset()
                    self._Session.Write(" ".join("".join(Char for Char in Line if Char.isprintable()) for Line in Data.GetText().splitlines()))
            finally:
                Toolkit.TheClipboard.Close()

    def _Position(self, Input):
        Screen = self._Session._Screen
        if not hasattr(self,"_Row_Size"):
            self._Dimensions(self._Widget.GetClientSize())
        Row = min(Screen.lines-1,max(0,(Input.y-5)//self._Row_Size))
        return Row*Screen.columns+min(Screen.columns-1,max(0,(Input.x-8)//self._Cell_Size))

    def _Click(self, Event):
        self._Widget.SetFocus()
        if self._Session:
            self._Selection = None
            self._Origin = self._Position(_Event(self._Widget,Event))
            self._Widget.Refresh(False)
        Event.Skip()

    def _Drag(self, Event):
        if self._Session and self._Origin is not None and Event.Dragging() and Event.LeftIsDown():
            self._Selection = self._Origin,self._Position(_Event(self._Widget,Event))
            self._Widget.Refresh(False)
        Event.Skip()

    def _Wheel(self, Event):
        if self._Session:
            Amount = _Wheel_Amount(self,Event,3,Key="Terminal")
            if not Amount:
                return
            Limit = len(self._Session._Screen.history.top)
            self._Scroll_Offset = min(Limit,max(0,self._Scroll_Offset+Amount))
            self._Selection = self._Origin = None
            self._Widget.Refresh(False)

    def _Key(self, Event):
        if not self.Running():
            Event.Skip()
            return
        Key = Event.GetKeyCode()
        if Event.ControlDown() and not Event.AltDown():
            if Key==67 and (self._Selection or Event.ShiftDown()):
                return self.Copy()
            if Key==86:
                return self.Paste()
            Text = chr(Key-64) if 65<=Key<=90 else getattr(Event,"char","")
        else:
            Keys = {8:"\x7f",9:"\t",13:"\r",27:"\x1b",127:"\x1b[3~",312:"\x1b[F",313:"\x1b[H",
                    314:"\x1b[D",315:"\x1b[A",316:"\x1b[C",317:"\x1b[B",Toolkit.WXK_NUMPAD_ENTER:"\r",
                    Toolkit.WXK_PAGEUP:"\x1b[5~",Toolkit.WXK_PAGEDOWN:"\x1b[6~"}
            if 340<=Key<=351:
                Text = ("\x1bO"+chr(80+Key-340)) if Key<344 else "\x1b["+str((15,17,18,19,20,21,23,24)[Key-344])+"~"
            else:
                Text = Keys.get(Key,getattr(Event,"char",""))
        if Text:
            self._Offset_Reset()
            self._Session.Write(Text)
        else:
            Event.Skip()

    def _Dimensions(self, Size):
        self._Point_Size = max(9,min(36,int(self._Font_Size)))
        self._Cell_Size = round(_Typeface(self._Point_Size,False).getlength("M"))
        self._Row_Size = self._Point_Size+4
        return max(2,(Size.height-10)//self._Row_Size),max(5,(Size.width-16)//self._Cell_Size)

    def _Draw_Content(self, DC, Size):
        if min(Size.width,Size.height)<2:
            return
        Rows, Columns = self._Dimensions(Size)
        Bitmap = Image.new("RGB",(Size.width,Size.height),self._Background)
        Draw = ImageDraw.Draw(Bitmap)
        if self._Session:
            self._Session.Resize(Rows,Columns)
            Screen = self._Session._Screen
            First, Last = sorted(self._Selection) if self._Selection else (-1,-1)
            for Row,Cells in enumerate(self._Visible()):
                Y = 5+Row*self._Row_Size
                for Column in range(min(Columns,Screen.columns)):
                    Cell = Cells.get(Column,Screen.default_char)
                    X = 8+Column*self._Cell_Size
                    Foreground, Background = _Color(Cell.fg,self._Foreground),_Color(Cell.bg,self._Background)
                    if Cell.reverse:
                        Background,Foreground = Foreground,Background
                    if First<=Row*Screen.columns+Column<=Last:
                        Background = "#465a88"
                    if Background!=self._Background:
                        Draw.rectangle((X,Y,X+self._Cell_Size-1,Y+self._Row_Size-1),fill=Background)
                    if Cell.data.strip():
                        Draw.text((X,Y+self._Row_Size//2),Cell.data,fill=Foreground,font=_Typeface(self._Point_Size,Cell.bold),anchor="lm")
                    if Cell.underscore:
                        Draw.line((X,Y+self._Row_Size-2,X+self._Cell_Size,Y+self._Row_Size-2),fill=Foreground)
            if self.Running() and not self._Scroll_Offset and not Screen.cursor.hidden:
                X,Y = 8+Screen.cursor.x*self._Cell_Size,5+Screen.cursor.y*self._Row_Size
                Draw.rectangle((X,Y,X+1,Y+self._Row_Size-1),fill="#67d8e3")
        else:
            Draw.text((12,10),"Terminal ready",font=_Typeface(self._Point_Size,False),fill=self._Foreground)
        DC.DrawBitmap(_PIL_To_Surface_Bitmap(Bitmap.convert("RGBA")),0,0)
