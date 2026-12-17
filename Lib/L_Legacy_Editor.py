"""Editable adapter copied into projects using a 7.x shape canvas."""

def _Legacy_Copy(Template, Parent=None):
    from types import SimpleNamespace
    Control = Template.Control.Copy(Main=Parent or False)
    if not Template.Children:
        Control.Show()
        return Control
    Result = SimpleNamespace(Control=Control, Show=Control.Show, Move=Control.Move, Delete=Control.Delete)
    for Name, Child in Template.Children.items():
        setattr(Result, Name, _Legacy_Copy(Child, Control))
    return Result

class _Legacy_Editor:
    def __init__(self, Canvas):
        self._Canvas = Canvas
        self._Kinds = ("Rectangle", "Circle", "Quadrilateral", "Line", "Polyline", "Polygon")

    def Load(self, Path):
        self._Canvas.Set(Path)

    def Callback(self, Function):
        def _Moved(Event):
            if Event.shape and Event.shape["Type"] in self._Kinds:
                Function(dict(Type=Event.shape["Type"], ID=Event.index, Data=self._Get(Event.index)))
        self._Canvas.Bind(On_Move=_Moved)

    def Clear(self):
        self._Canvas.Clear_Shapes()

    def __getattr__(self, Method):
        Action, Separator, Kind = Method.partition("_")
        if Kind in self._Kinds:
            if Action == "Get":
                return self._Get
            if Action == "Update":
                return lambda ID, **Data: self._Canvas.Shape_Update(ID, self._Shape(Kind, Data))
            if Action == "Add":
                def _Add(Fill="", Transparent=True, **Data):
                    Data.update(Fill=Fill, Transparent=Transparent)
                    return self._Canvas.Shape_Add(self._Shape(Kind, Data))
                return _Add
        raise AttributeError(Method)

    def _Shape(self, Kind, Data):
        X, Y = Data.get("X", 160), Data.get("Y", 140)
        if Kind == "Rectangle":
            Points = [[X, Y], [X + Data.get("Width", 180), Y + Data.get("Height", 120)]]
        elif Kind == "Circle":
            Radius = Data.get("Radius", 80)
            Points = [[X - Radius, Y - Radius], [X + Radius, Y + Radius]]
        else:
            Corners = [[100, 80], [280, 100], [250, 210], [80, 200]]
            if Kind == "Quadrilateral":
                Points = [Data.get("P" + str(Index), Point) for Index, Point in enumerate(Corners, 1)]
            else:
                Points = Data.get("Points", Corners[:2 if Kind == "Line" else 3])
        Fill = Data.get("Fill") or "#3484F0"
        return dict(Type=Kind, Points=Points, Angle=Data.get("Angle", 0), Color=Data.get("Color") or "#F05236",
                    Thickness=Data.get("Thickness", 2), Fill_Color=Fill, Fill_Alpha=0 if Data.get("Transparent") else 1)

    def _Get(self, ID):
        Shape = self._Canvas.Shapes()[ID]
        Kind, Points = Shape["Type"], Shape["Points"]
        Data = dict(Color=Shape["Color"], Angle=Shape.get("Angle", 0), Thickness=Shape["Thickness"],
                    Fill=Shape.get("Fill_Color", ""), Transparent=not Shape.get("Fill_Alpha"))
        if Kind in ("Rectangle", "Circle"):
            (X, Y), (Right, Bottom) = Points[:2]
            if Kind == "Rectangle":
                Data.update(X=X, Y=Y, Width=Right-X, Height=Bottom-Y)
            else:
                Data.update(X=(X+Right)/2, Y=(Y+Bottom)/2, Radius=abs(Right-X)/2)
        elif Kind == "Quadrilateral":
            Data.update({"P" + str(Index): Point for Index, Point in enumerate(Points, 1)})
        else:
            Data["Points"] = Points
        return Data
