"""Command strips, segmented status, paths and state indicators."""

from .X_Control import Control, Settings
from .X_Control_Values import Items, Require_States

class _Strip(Control):
    def __init__(self, Main, **Options):
        self._Offset = 0
        self._Actions = {}
        self._Selected = None
        super().__init__(Main,**Options)

    def Get(self):
        return Items(self._Choices)

    def Set(self, Values):
        self._Choices = Items(Values)
        self._Offset = 0
        self._Actions.clear()
        self._Widget.Refresh(False)
        return self

    def _Choose(self, Key):
        if isinstance(Key,str):
            self._Offset = max(0,self._Offset+(1 if Key=="Next" else -1))
            self._Widget.Refresh(False)
            return
        Values = self.Get()
        if 0<=Key<len(Values) and Values[Key]!="|":
            self._Selected = Key
            Action = self._Actions.get(Key)
            self._Changed("Choose",Values[Key],index=Key)
            if callable(Action):
                Action()

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Values = self.Get()
        Widths = [14 if Text=="|" else self._Measure(Text)+26 for Text in Values]
        Overflow = sum(Widths)+12>Width
        if not Overflow:
            self._Offset = 0
        self._Offset = max(0,min(self._Offset,len(Values)-1))
        X, End = (34,Width-34) if Overflow else (6,Width-6)
        if self._Offset:
            self._Button("Back",(4,5,26,Height-10),"‹")
        for Index in range(self._Offset,len(Values)):
            if X+Widths[Index]>End and Index>self._Offset:
                self._Button("Next",(Width-30,5,26,Height-10),"›")
                break
            Text, W = Values[Index],min(Widths[Index],End-X)
            if Text=="|":
                self._Box((X+6,8,1,Height-16),self._Border_Color)
            elif self._Type=="Breadcrumb":
                self._Button(Index,(X,5,W-14,Height-10),Text,Quiet=True)
                if Index+1<len(Values):
                    self._Text(X+W-10,Height//2,"›",14,self._Hint,True,17)
            else:
                self._Button(Index,(X,5,W-4,Height-10),Text,Quiet=True)
            X += W

class Toolbar(_Strip):
    _Config_Default = Settings("Toolbar")

    def Add(self, Label, Action=None, Icon=""):
        """Icon accepts a text glyph. The action receives no arguments."""
        Values = self.Get()
        Values.append((str(Icon)+" "+str(Label)).strip())
        self._Actions[len(Values)-1] = Action
        self._Choices = Values
        self._Widget.Refresh(False)
        return self

    def Separator(self):
        return self.Add("|")

    def Invoke(self, Index):
        if not self._Disable:
            self._Choose(int(Index))

class Status_Bar(_Strip):
    _Config_Default = Settings("Status_Bar")

    def Section(self, Index, Text=None):
        Values = self.Get()
        if Text is None:
            return Values[Index]
        Values[Index] = str(Text)
        self._Choices = Values
        self._Widget.Refresh(False)
        return self

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Values = self.Get()
        for Index, Label in enumerate(Values):
            X, Right = Width*Index//len(Values),Width*(Index+1)//len(Values)
            self._Headers[Index] = (X,1,Right-X,Height-2)
            if Index:
                self._Box((X,6,1,Height-12),self._Border_Color)
            self._Text(X+10,Height//2,Label,Right-X-20,self._Ink)

class Breadcrumb(_Strip):
    _Config_Default = Settings("Breadcrumb")

    def Get(self):
        return [Part.strip() for Part in self._Value.split("/") if Part.strip()]

    def Set(self, Path):
        self._Value = Path if isinstance(Path,str) else " / ".join(Path)
        self._Offset = 0
        self._Widget.Refresh(False)
        return self

    def _Choose(self, Key):
        if isinstance(Key,str):
            return super()._Choose(Key)
        Parts = self.Get()[:Key+1]
        self.Set(Parts)
        self._Changed("Navigate",Parts,index=Key)

class LED(Control):
    _Config_Default = Settings("LED")

    def Get(self):
        return self._Value

    def Set(self, State):
        if State not in Require_States(self._Choices):
            raise ValueError("Unknown LED state "+str(State))
        self._Value = State
        self._Widget.Refresh(False)
        return self

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Color = Require_States(self._Choices)[self._Value]
        Radius = max(2,min(9,(Height-8)//2,(Width-6)//2))
        X,Y = min(18,Width//2),Height//2
        self._Drawing.ellipse((X-Radius,Y-Radius,X+Radius,Y+Radius),fill=Color)
        self._Drawing.ellipse((X-3,Y-4,X,Y-1),fill="#FFFFFF")
        self._Text(X+Radius+8,Y,self._Value,Width-X-Radius-13,self._Ink,True)
