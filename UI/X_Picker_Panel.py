"""Calendar, clock and HSV views for the shared picker window."""

import calendar
import colorsys
import datetime
from functools import lru_cache

from PIL import Image, ImageDraw
from .X_Base import _PIL_To_Surface_Bitmap
from .X_Entry import Entry
from .X_Workbench import Surface
from .X_Picker_Values import Require_Value

_Swatches = ("#EF4444","#EA580C","#F59E0B","#65A30D","#16A34A","#0D9488","#0891B2","#2563EB",
             "#5146DE","#9333EA","#DB2777","#9F1239","#111827","#64748B","#CBD5E1","#FFFFFF")

def _Hex(Hue, Saturation, Light):
    return "#" + "".join(f"{round(255*Value):02X}" for Value in colorsys.hsv_to_rgb(Hue, Saturation, Light))

@lru_cache(maxsize=16)
def _Spectrum(Hue):
    Picture = Image.new("RGB", (144, 48))
    Picture.putdata([tuple(round(255*Channel) for Channel in colorsys.hsv_to_rgb(Hue/360, X/143, 1-Y/47))
                     for Y in range(48) for X in range(144)])
    return Picture.resize((288, 96), Image.Resampling.BILINEAR)

def _Contrast(Color):
    Red, Green, Blue = bytes.fromhex(Color[1:])
    return "#111827" if 299*Red+587*Green+114*Blue>150000 else "#FFFFFF"

class Picker_Panel(Surface):
    _Config_Default = dict(Surface._Config_Default, Border_Color="#CCD4E2")

    def __init__(self, Window, Owner, **Options):
        self._Owner = Owner
        self._Kind = Owner._Kind
        self._Hex_Field = None
        self._Invalid = False
        self._Clock = self._Kind == "Time_Picker"
        self._Current = datetime.datetime.now().replace(second=0, microsecond=0)
        Value = Owner._Value
        if self._Kind == "Color_Picker":
            self._Load_Color(Value or "#5146DE")
        elif Value:
            if self._Kind == "Time_Picker":
                self._Current = datetime.datetime.combine(self._Current.date(), datetime.time.fromisoformat(Value))
            else:
                self._Current = datetime.datetime.fromisoformat(Value)
        self._Month = self._Current.date().replace(day=1)
        super().__init__(Window, **Options)

    def _Load_Color(self, Color):
        self._Hue, self._Saturation, self._Light = colorsys.rgb_to_hsv(*(Value/255 for Value in bytes.fromhex(Color[1:])))
        self._Color = Color

    def _Arrange(self):
        Size = self._Widget.GetClientSize()
        if self._Kind == "Color_Picker":
            Box = dict(Left=round(60*Size.width/320), Top=round(241*Size.height/340),
                       Width=max(1,round(244*Size.width/320)), Height=max(1,round(34*Size.height/340)))
            if not self._Hex_Field:
                self._Hex_Field = Entry(self, **Box, Value=self._Color, Background=self._Surface_Color,
                                        Foreground=self._Foreground, Border_Color=self._Border_Color, Border_Size=1,
                                        Border_Radius=5, Font_Family="Segoe UI", Font_Size=11, Align="left", Padding=8).Create()
                self._Hex_Field.Bind(On_Key_Release=self._Typed)
            else:
                self._Hex_Field.Config(**Box)
        self._Widget.Refresh(False)

    def _Typed(self, Event=None):
        try:
            Color = Require_Value("Color_Picker", self._Hex_Field.Get())
            self._Invalid = not Color
            if Color:
                self._Load_Color(Color)
        except ValueError:
            self._Invalid = True
        self._Widget.Refresh(False)
        return not self._Invalid

    def _Draw_Content(self, DC, Size):
        if min(Size.width, Size.height)<1:
            return
        Bitmap = Image.new("RGBA",(320,340),self._Background)
        self._Drawing = ImageDraw.Draw(Bitmap)
        self._Headers = {}
        self._Drawing.rectangle((0,0,319,339),outline=self._Border_Color,width=1)
        if self._Kind == "Color_Picker":
            self._Colors(Bitmap)
        elif self._Clock:
            self._Time()
        else:
            self._Calendar()
        self._Box((16,287,288,1),self._Border_Color)
        Combined = self._Kind == "Date_Time_Picker"
        self._Button("Back" if Combined and self._Clock else "Clear", (12,296,69,33),
                     "Back" if Combined and self._Clock else "Clear", Quiet=True)
        self._Button("Cancel",(133,296,78,33),"Cancel", Quiet=True)
        self._Button("Apply",(218,296,86,33),"Next" if Combined and not self._Clock else "Apply", Selected=True)
        if (Size.width,Size.height) != Bitmap.size:
            Bitmap = Bitmap.resize((Size.width,Size.height),Image.Resampling.LANCZOS)
            self._Headers = {Key:tuple(round(V*Ratio) for V,Ratio in zip(Box,(Size.width/320,Size.height/340)*2))
                             for Key,Box in self._Headers.items()}
        DC.DrawBitmap(_PIL_To_Surface_Bitmap(Bitmap),0,0)

    def _Button(self, Key, Box, Label, Selected=False, Quiet=False, Size=13):
        self._Headers[Key] = Box
        X,Y,W,H = Box
        Color = self._Accent if Selected else self._Highlight if self._Hover_Key == Key else self._Background if Quiet else self._Surface_Color
        self._Box(Box,Color,6)
        self._Text(X+W//2,Y+H//2,Label,W-3,_Contrast(self._Accent) if Selected else self._Foreground,
                   Selected or not Quiet,Size,"mm")

    def _Calendar(self):
        Year, Month = self._Month.year, self._Month.month
        self._Text(16,27,self._Month.strftime("%B %Y"),146,Bold=True,Size=17)
        for Index, Step in enumerate((-12,-1,1,12)):
            self._Button(("Month",Step),(165+Index*36,11,32,32),("«","‹","›","»")[Index],Size=20)
        for Index, Label in enumerate(("Mo","Tu","We","Th","Fr","Sa","Su")):
            self._Text(37+Index*41,62,Label,36,self._Muted,True,12,"mm")
        Today = datetime.date.today()
        for Row, Week in enumerate(calendar.Calendar().monthdayscalendar(Year,Month)):
            for Column, Day in enumerate(Week):
                if Day:
                    Date = self._Month.replace(day=Day)
                    X,Y = 18+Column*41,77+Row*28
                    self._Button(("Day",Day),(X,Y,38,27),Day,Date==self._Current.date(),True)
                    if Date == Today:
                        self._Box((X+14,Y+24,10,2),self._Accent if Date!=self._Current.date() else _Contrast(self._Accent))
        self._Button("Today",(16,251,76,28),"Today")
        self._Text(303,265,self._Current.strftime("%a, %d %b %Y"),200,self._Muted,True,13,"rm")

    def _Time(self):
        self._Text(16,27,"Time",167,Bold=True,Size=17)
        self._Button("Today",(234,12,70,30),"Now")
        Hour, Minute = self._Current.hour, self._Current.minute
        Full = self._Owner._Format_24
        for Index, Value in enumerate((Hour if Full else Hour%12 or 12, Minute)):
            X = (64 if Full else 22)+Index*104
            Unit = 60 if not Index else 1
            self._Button(("Step",Unit),(X,55,86,30),"+",Size=18)
            self._Text(X+43,112,f"{Value:02d}",86,Bold=True,Size=34,Anchor="mm")
            self._Button(("Step",-Unit),(X,140,86,30),"−",Size=19)
        self._Text(159 if Full else 117,110,":",18,self._Muted,True,24,"mm")
        if not Full:
            for Index, Period in enumerate(("AM","PM")):
                self._Button(("Period",Index),(231,70+Index*46,67,40),Period,Hour//12==Index)
        self._Text(16,196,"Minutes",260,self._Muted,True,12)
        for Index in range(12):
            self._Button(("Minute",Index*5),(16+49*(Index%6),212+35*(Index//6),43,30),f"{Index*5:02d}",Minute==Index*5)

    def _Colors(self, Bitmap):
        self._Text(16,25,"Color",130,Bold=True,Size=17)
        self._Text(304,25,"Use #RRGGBB" if self._Invalid else self._Color,150,self._Muted,True,13,"rm")
        Bitmap.paste(_Spectrum(round(360*self._Hue)),(16,46))
        self._Headers["Spectrum"] = (16,46,288,96)
        for Index in range(288):
            self._Box((16+Index,151,1,12),_Hex(Index/287,1,1))
        self._Headers["Hue"] = (16,147,288,20)
        for X,Y in ((16+round(287*self._Saturation),46+round(95*(1-self._Light))),(16+round(287*self._Hue),157)):
            self._Drawing.ellipse((X-6,Y-6,X+6,Y+6),outline="#202842",width=3)
            self._Drawing.ellipse((X-5,Y-5,X+5,Y+5),outline="white",width=2)
        for Index, Color in enumerate(_Swatches):
            Box = (16+37*(Index%8),176+30*(Index//8),29,25)
            self._Headers[("Color", Color)] = Box
            self._Box(Box,self._Border_Color,6)
            self._Box((Box[0]+1,Box[1]+1,27,23),Color,5)
        self._Box((16,241,36,34),self._Border_Color,6)
        self._Box((17,242,34,32),self._Color,5)

    def _Press(self, Event):
        super()._Press(Event)
        self._Drag(Event)

    def _Drag(self, Event):
        if self._Held not in ("Spectrum","Hue"):
            return
        X,Y,W,H = self._Headers[self._Held]
        Ratio = min(1,max(0,(Event.x-X)/max(1,W-1)))
        if self._Held == "Hue":
            self._Hue = Ratio
        else:
            self._Saturation = Ratio
            self._Light = 1-min(1,max(0,(Event.y-Y)/max(1,H-1)))
        self._Set_Color(_Hex(self._Hue,self._Saturation,self._Light))

    def _Set_Color(self, Color):
        self._Color, self._Invalid = Color, False
        self._Hex_Field.Set(Color)
        self._Widget.Refresh(False)

    def _Choose(self, Key):
        if Key == "Cancel":
            return self._Owner.Close()
        if Key == "Clear":
            return self._Owner.Commit("")
        if Key == "Back":
            self._Clock = False
        if Key == "Today":
            Now = datetime.datetime.now().replace(second=0,microsecond=0)
            if self._Clock:
                self._Current = self._Current.replace(hour=Now.hour,minute=Now.minute)
            else:
                self._Current = datetime.datetime.combine(Now.date(),self._Current.time())
                self._Month = Now.date().replace(day=1)
        if isinstance(Key,tuple):
            Action, Value = Key
            if Action == "Month":
                Number = (self._Month.year-1)*12+self._Month.month-1+Value
                if 0<=Number<9999*12:
                    self._Month = datetime.date(Number//12+1,Number%12+1,1)
            if Action == "Day":
                self._Current = datetime.datetime.combine(self._Month.replace(day=Value), self._Current.time())
            if Action == "Step":
                Minutes = self._Current.hour*60+self._Current.minute+Value
                self._Current = self._Current.replace(hour=Minutes//60%24,minute=Minutes%60)
            if Action == "Minute":
                self._Current = self._Current.replace(minute=Value)
            if Action == "Period":
                self._Current = self._Current.replace(hour=self._Current.hour%12+12*Value)
            if Action == "Color":
                self._Load_Color(Value)
                self._Set_Color(Value)
        if Key == "Apply":
            if self._Kind=="Color_Picker":
                if self._Typed():
                    return self._Owner.Commit(self._Color)
            elif self._Kind=="Date_Time_Picker" and not self._Clock:
                self._Clock = True
            else:
                return self._Owner.Commit(Require_Value(self._Kind,self._Current))
        self._Widget.Refresh(False)
