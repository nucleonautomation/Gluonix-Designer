"""Canvas selection with a visible reference widget and a drag rectangle."""

from App.A_Arrange import Scope
from App.A_Geometry import Place_Box
from App.A_Panel import Create_Frame, Violet
from Lib.L_Project import Container_Kinds
from Lib.L_Runtime import Layout_Geometry
from UI.X_Regions import Containers, Regions

class Selection_Mixin:
    def _Set_Selection(self, Names):
        self._Selected = Names
        self._Property_Scroll = 0
        self._Layer_Scroll = self._Selection_Scroll()
        if not Names:
            self._Events = False
        self._Outline()
        self._Rebuild_Fields()
        self._Tree.Redraw()
        self._Status.Redraw()

    def _Select_Siblings(self):
        if not self._Board:
            return self._Log("Open a design or split view first.")
        Target = Scope(self._Node) if self._Selected else ("",None)
        Page = self._Displayed_Page()
        Hidden = Layout_Geometry(Page)[2]
        Selected = [Node["id"] for Node in Page["nodes"] if Scope(Node)==Target
                    and Node["id"] not in Hidden and Node["id"] not in self._Locked]
        if self._Selected and self._Selected[-1] in Selected:
            Selected.remove(self._Selected[-1])
            Selected.append(self._Selected[-1])
        self._Set_Selection(Selected)
        self._Stage._Widget.SetFocus()

    def _Board_Point(self, Event):
        Point = self._Board._Widget.ScreenToClient((Event.x_root,Event.y_root))
        return max(0,min(self._Bounds[2],Point.x)),max(0,min(self._Bounds[3],Point.y))

    def _Box_Start(self, Event, Parent=""):
        if self._Dialog or self._Gesture or getattr(self,"_Marquee",None):
            return
        Keep = Event.event.ControlDown() or Event.event.ShiftDown()
        self._Stage._Widget.SetFocus()
        self._Board._Widget.CaptureMouse()
        self._Box_Pane = None
        Point = self._Board_Point(Event)
        if Parent:
            Node = next(Item for Item in self._Page["nodes"] if Item["id"]==Parent)
            if Node["kind"] in Containers:
                X,Y,Width,Height = Layout_Geometry(self._Displayed_Page())[0][Parent]
                Areas,Visible,Headers = Regions(Node["kind"],Node["props"],Width,Height)
                Left,Top = Point[0]/self._Scale-X,Point[1]/self._Scale-Y
                self._Box_Pane = next((Key for Key,(A,B,W,H) in Areas.items()
                                       if Key in Visible and A<=Left<A+W and B<=Top<B+H),None)
        self._Marquee = Point,Parent,Keep
        self._Box_Lines = []

    def _Box_Bounds(self, Event):
        Start, Parent, Keep = self._Marquee
        X,Y = self._Board_Point(Event)
        return min(Start[0],X),min(Start[1],Y),max(Start[0],X),max(Start[1],Y)

    def _Box_Move(self, Event):
        if not getattr(self,"_Marquee",None):
            return
        X,Y,Right,Bottom = self._Box_Bounds(Event)
        Width, Height = max(1,Right-X),max(1,Bottom-Y)
        Edges = ((X,Y,Width,2),(X,Bottom,Width,2),(X,Y,2,Height),(Right,Y,2,Height))
        if not self._Box_Lines:
            self._Box_Lines = [Create_Frame(self._Board,*Edge,Violet) for Edge in Edges]
        else:
            for Line, (Left,Top,W,H) in zip(self._Box_Lines,Edges):
                Place_Box(Line,Left,Top,W,H)

    def _Cancel_Box(self):
        if not getattr(self,"_Marquee",None):
            return
        self._Marquee = None
        if self._Board and self._Board._Widget.HasCapture():
            self._Board._Widget.ReleaseMouse()
        for Line in self._Box_Lines:
            Line.Delete()
        self._Box_Lines = []

    def _Box_End(self, Event):
        if not getattr(self,"_Marquee",None):
            return
        Start, Parent, Keep = self._Marquee
        Left,Top,Right,Bottom = self._Box_Bounds(Event)
        self._Cancel_Box()
        if max(Right-Left,Bottom-Top)<4:
            if Parent and Keep:
                self._Select(Parent,True)
            elif not Keep:
                self._Set_Selection([Parent] if Parent else [])
            return
        Page = self._Displayed_Page()
        Boxes, Origins, Hidden = Layout_Geometry(Page)
        Target = (Parent,self._Box_Pane)
        Eligible = {Node["id"] for Node in Page["nodes"] if Scope(Node)==Target}
        Selected = [Key for Key in self._Selected if Key in Eligible and Key not in Hidden and Key not in self._Locked] if Keep else []
        for Node in Page["nodes"]:
            Name = Node["id"]
            if Name not in Eligible or Name in Hidden or Name in self._Locked or Name in Selected:
                continue
            X,Y,W,H = (round(Value*self._Scale) for Value in Boxes[Name])
            if Left<=X and Top<=Y and X+W<=Right and Y+H<=Bottom:
                Selected.append(Name)
        self._Set_Selection(Selected)

    def _Box_Inside(self, Event, Name):
        if (Event.event.AltDown() or Event.event.ControlDown()) and any(Node["id"]==Name and Node["kind"] in Container_Kinds for Node in self._Page["nodes"]):
            self._Box_Start(Event,Name)
            return True
        return False
