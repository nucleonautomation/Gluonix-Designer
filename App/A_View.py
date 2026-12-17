"""Zoom the view around the pointer without changing project dimensions or history."""

from Lib.L_Runtime import Layout_Geometry
from UI.X_Base import _Wheel_Amount
from UI.X_Platform import Toolkit

class View_Mixin:
    def _Bind_Canvas_Wheel(self, Widget):
        # Native input controls consume wheel events before their parent receives them.
        Widget.Bind(Toolkit.EVT_MOUSEWHEEL,self._Canvas_Wheel)
        if self._Backend=="WB":
            Widget.extra["canvas_zoom"] = True
        for Child in Widget.GetChildren():
            self._Bind_Canvas_Wheel(Child)

    def _Canvas_Wheel(self, Event):
        if not Event.ControlDown() or not self._Board or self._Dialog:
            Event.Skip()
            return
        if self._Gesture or getattr(self,"_Pan",None) or getattr(self,"_Marquee",None):
            return
        Steps = _Wheel_Amount(self,Event,Key="Canvas")
        if not Steps:
            return
        Pointer = Event.GetEventObject().ClientToScreen(Event.GetPosition())
        Point = self._Stage._Widget.ScreenToClient(Pointer)
        # Coalesce rapid wheel events before rebuilding the visual controls.
        Board = self._Board
        if getattr(self,"_Wheel_Board",None) is not Board:
            self._Wheel_Board = Board
            self._Wheel_Steps = 0
            def _Draw():
                if self._Wheel_Board is Board:
                    self._Wheel_Board = None
                    if Board is self._Board and self._Wheel_Steps and not self._Gesture and not getattr(self,"_Marquee",None):
                        self._Zoom_By(self._Wheel_Steps/10,self._Wheel_Point)
            self._Root.After(32,_Draw)
        self._Wheel_Steps += Steps
        self._Wheel_Point = Point.x,Point.y

    def _Zoom_By(self, Step, Point=None):
        if not self._Board:
            return
        Zoom = max(0.1,min(6,round(self._Zoom+Step,4))) if Step else 1
        if Step and Zoom==self._Zoom:
            return
        if not Step:
            self._Pan_X = self._Pan_Y = 0
        else:
            Width, Height = self._Stage._Canvas_Width,self._Stage._Canvas_Height
            X,Y = Point or (Width//2,Height//2+8)
            Ratio = Zoom/self._Zoom
            Props = self._Displayed_Page()["props"]
            New_Width = max(1,round(Props["Width"]*self._Scale*Ratio))
            New_Height = max(1,round(Props["Height"]*self._Scale*Ratio))
            self._Pan_X = round(X-(X-self._Bounds[0])*Ratio)-(Width-New_Width)//2
            self._Pan_Y = round(Y-(Y-self._Bounds[1])*Ratio)-(Height-New_Height)//2-8
        self._Zoom = Zoom
        self._Redraw_View()

    def _Redraw_View(self):
        # Leave pending inspector edits, code selections and undo history alone.
        self._Design()
        self._Toolbar.Redraw()
        self._Status.Redraw()

    def _Zoom_Selection(self):
        if not self._Board:
            return self._Log("Open a design or split view first.")
        Page = self._Displayed_Page()
        Boxes, Origins, Hidden = Layout_Geometry(Page)
        Visible = [Boxes[Key] for Key in self._Selected if Key in Boxes and Key not in Hidden]
        if not Visible:
            return self._Log("Select a visible control.")
        Left, Top = min(X for X,Y,W,H in Visible),min(Y for X,Y,W,H in Visible)
        Right, Bottom = max(X+W for X,Y,W,H in Visible),max(Y+H for X,Y,W,H in Visible)
        Scale = min((self._Stage._Canvas_Width-64)/(Right-Left),(self._Stage._Canvas_Height-64)/(Bottom-Top))
        Base = self._Scale/self._Zoom
        self._Zoom = max(0.1,min(6,Scale/Base))
        Scale = Base*self._Zoom
        self._Pan_X = round((Page["props"]["Width"]-Left-Right)*Scale/2)
        self._Pan_Y = round((Page["props"]["Height"]-Top-Bottom)*Scale/2)-8
        self._Redraw_View()
