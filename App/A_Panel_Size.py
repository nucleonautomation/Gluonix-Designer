"""Resize the live workspace without tearing down its controls or losing input state."""

from App.A_Geometry import Place_Box

def Resize_List(View, Width, Height):
    Rows = View._List
    Available = max(1,Height-Rows._Top-Rows._Footer_Height)
    if not Place_Box(Rows,0,Rows._Top,Width,Available):
        return
    Content = Rows._Content
    if Content:
        Inner = Rows.Measure(Content._Canvas_Height)
        Place_Box(Content,0,-Rows._Offset,Inner,Content._Canvas_Height)
        for Field in Content._Child_Widget:
            if getattr(Field,"_Type",None)=="Entry":
                Place_Box(Field,Field._Left,Field._Top,Inner-124,Field._Height)
        Content.Redraw()
    Rows.Redraw()

def Resize_Tool(View, Kind, Width, Height):
    Place_Box(View,View._Left,View._Top,Width,Height)
    if getattr(View,"_List",None):
        Resize_List(View,Width,Height)
    Field = getattr(View,"_Filter",None)
    if Field:
        Margin = {"Toolbox":42,"Explorer":40,"Terminal":164,"Help":164}.get(Kind,90)
        Place_Box(Field,Field._Left,Field._Top,max(40,Width-Margin),Field._Height)
    View.Redraw()

class Panel_Size_Mixin:
    def _Layout_Structure(self):
        return (bool(self._Left),bool(self._Right),self._Columns,bool(self._Output_Height),
                bool(self._Coding and self._Split_Code),tuple(self._Docked))

    def _Resize_Inspector(self):
        Width = self._Right or 286
        Inspector = self._Dock_Inspector
        if self._Columns:
            Place_Box(self._Tree,self._Inspector_X,94,self._Explorer_Width,self._Full_Height)
            Place_Box(Inspector,self._Width-self._Properties_Width,94,self._Properties_Width,self._Full_Height)
        else:
            Dock = self._Inspector_Host
            Dock._Split = self._Split-3
            Dock._Collapsed = bool(self._Docks.get("collapsed_tree"))
            Dock._Preview_Limits = 131,self._Full_Height-203
            Place_Box(Dock,self._Inspector_X,94,Width,self._Full_Height)
            Dock._Arrange()
            Place_Box(self._Tree,0,0,Width,self._Split-3)
            Place_Box(Inspector,0,0,Width,self._Full_Height-7-Dock.Get())
        Resize_Tool(self._Tree,"Explorer",self._Tree._Width,self._Tree._Height)
        Resize_Tool(Inspector,"Properties",Inspector._Width,Inspector._Height)

    def _Resize_Stage(self):
        X,Y = self._Canvas_X,134+self._Main_Offset
        Width,Height = self._Canvas_Width,self._Canvas_Height-41-self._Output_Height
        Place_Box(self._Tabs,X,Y-40,Width,39)
        Design_Width = Width
        if self._Code_Host:
            Left = round(Width*self._Preferences.get("code_split",.5))
            Design_Width = Left-2
            self._Split_Bar._Split = Left
            self._Split_Bar._Preview_Limits = round(Width*.3),round(Width*.7)
            Place_Box(self._Split_Bar,X+Left-2,Y,5,Height)
            Place_Box(self._Code_Host,X+Left+3,Y,Width-Left-3,Height)
        Place_Box(self._Stage,X,Y,Design_Width,Height)
        self._Arrange_Tabs()
        if self._Code:
            Host = self._Code_Host or self._Stage
            Map = 92 if getattr(self,"_Code_Map",None) else 0
            Place_Box(self._Code,0,0,max(1,Host._Width-Map),Height)
            if getattr(self,"_Inline",None):
                Place_Box(self._Inline,0,0,Host._Width,Height)
                Place_Box(self._Inline._Folded,0,29,Host._Width,max(1,Height-29))
            if Map:
                Place_Box(self._Code_Map,Host._Width-Map,0,Map,Height)
        if self._Board:
            self._Design()
        elif self._Empty_View:
            Place_Box(self._Empty_View,0,0,Design_Width,Height)
        self._Tabs.Redraw()

    def _Resize_Groups(self):
        if self._Docked:
            Pane = self._Group_Pane
            Place_Box(Pane,*self._Group_Rect)
            Columns = 1 if len(self._Docked)<2 or Pane._Width<540 else 2
            Pane.Tile([Group._Frame for Group in self._Docked],Columns)
            for Group in self._Docked:
                Group._Resize_Surface(Group._Frame._Width,Group._Frame._Height)
            if not self._Maximized_Group:
                self._Group_Divider(*self._Group_Rect,Existing=self._Group_Bar)
        Hidden = [Group for Group in self._Groups if Group._Auto_Hide]
        if Hidden:
            Width = min(self._Width-180,113*len(Hidden))
            Place_Box(self._Rail,self._Width-Width,self._Height-25,Width,25)

    def _Resize_Panels(self):
        Width,Height = self._Width,self._Height
        Place_Box(self._Host,0,0,Width,Height)
        Place_Box(self._Top,0,0,Width,52)
        Place_Box(self._Toolbar,0,52,Width,41)
        Place_Box(self._Status,0,Height-26,Width,26)
        Resize_Tool(self._Palette,"Toolbox",self._Left or 200,self._Full_Height)
        Place_Box(self._Search,12,40,(self._Left or 200)-42,31)
        self._Resize_Inspector()
        self._Resize_Stage()
        self._Resize_Groups()
        Place_Box(self._Output,self._Canvas_X,94+self._Main_Offset+self._Canvas_Height-self._Output_Height,
                  self._Canvas_Width,self._Output_Height or 53)
        self._Dividers(Reuse=True)
        self._Mount_Results()
        if self._Terminal_Views:
            Width = self._Canvas_Width//len(self._Terminal_Views)
            for Index,View in enumerate(self._Terminal_Views):
                Place_Box(View,Index*Width,57,Width-1,self._Output_Height-57)
        self._Status.Redraw()
        self._Output.Redraw()
        self._Toolbar.Redraw()
