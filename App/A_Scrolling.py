"""Shared vertical scrolling for Designer lists with fixed headers and footers."""

from App.A_Panel import Panel
from UI.X_Platform import Toolkit
from UI.X_Scrollbar import _Scrollbar

class Scroll_List(Panel):
    def __init__(self, Workspace, Parent, Attribute, Top, Bottom, Paint):
        self._Workspace = Workspace
        self._Attribute = Attribute
        self._Content = None
        self._Maximum = 0
        self._Offset = 0
        self._Track = None
        self._Footer_Height = Bottom
        Height = max(1,Parent._Canvas_Height-Top-Bottom)
        super().__init__(Parent,0,Top,Parent._Canvas_Width,Height,Paint)
        Parent._List = self
        self._Scroll_Unit_Y = 16
        self._Track = _Scrollbar(self._Widget,self)
        self._Track.Hide()
        self._Track.Bind(Toolkit.EVT_SCROLL,lambda Event:self.Move_To(Event.GetPosition()))
        self.Bind_Wheel(Parent._Widget,self._Widget)

    def Bind_Wheel(self, *Widgets):
        for Widget in Widgets:
            Widget.Bind(Toolkit.EVT_MOUSEWHEEL,self._Track._Wheel)

    def Set_Top(self, Top, Parent):
        if Top!=self._Top:
            Height = max(1,Parent._Canvas_Height-Top-self._Footer_Height)
            self._Canvas_Height = Height
            self.Config(Top=Top,Height=Height)
            self.Redraw()

    def Measure(self, Length):
        Height = self._Canvas_Height
        Width = self._Canvas_Width
        self._Maximum = max(0,Length-Height)
        self._Offset = max(0,min(self._Maximum,getattr(self._Workspace,self._Attribute)))
        setattr(self._Workspace,self._Attribute,self._Offset)
        if self._Track:
            self._Track.SetScrollbar(self._Offset,Height,Length,Height)
            if self._Maximum:
                self._Track.SetPosition((Width-13,0))
                self._Track.SetSize((13,Height))
                self._Track.Raise()
            self._Track.Show(bool(self._Maximum))
        return Width-13 if self._Maximum else Width

    def Move_To(self, Offset):
        Offset = max(0,min(self._Maximum,int(Offset)))
        if Offset==self._Offset:
            return
        self._Offset = Offset
        setattr(self._Workspace,self._Attribute,Offset)
        self._Track.SetScrollbar(Offset,self._Canvas_Height,self._Maximum+self._Canvas_Height,self._Canvas_Height)
        if self._Content:
            self._Content._Widget.SetPosition((0,-Offset))
            self._Content._Top = -Offset
        else:
            self._Hover = None
            self.Redraw()

    def Reveal(self, Top, Height):
        if Top<self._Offset:
            self.Move_To(Top)
        elif Top+Height>self._Offset+self._Canvas_Height:
            self.Move_To(Top+Height-self._Canvas_Height)

    def Visible(self, Rows, Step):
        # Only draw rows inside the clip, including the partial rows at either end.
        First = self._Offset//Step
        End = (self._Offset+self._Canvas_Height+Step-1)//Step
        for Index in range(First,min(End,len(Rows))):
            yield Index*Step-self._Offset,Rows[Index]
