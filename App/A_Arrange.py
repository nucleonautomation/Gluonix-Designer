"""Selection geometry uses design pixels in one parent or named pane."""

from Lib.L_Runtime import Layout_Geometry

Alignment = (
    ("Align left", "Left"), ("Align horizontal centers", "Center_X"), ("Align right", "Right"),
    ("Align top", "Top"), ("Align vertical centers", "Center_Y"), ("Align bottom", "Bottom"),
    ("Align both centers", "Center"),
)
Sizing = (("Match width", "Width"), ("Match height", "Height"), ("Match size", "Size"))
Spacing = (
    ("Distribute horizontally", "Distribute_X"), ("Distribute vertically", "Distribute_Y"),
    ("Remove horizontal gaps", "Pack_X"), ("Remove vertical gaps", "Pack_Y"),
    ("Center horizontally in parent", "Parent_X"), ("Center vertically in parent", "Parent_Y"),
    ("Center in parent", "Parent"),
)

def Scope(Node):
    return Node["parent_id"], Node["props"].get("Pane")

def _Center(Values, Position, Length, Limit):
    Start = min(Item[Position] for Item in Values)
    End = max(Item[Position]+Item[Length] for Item in Values)
    Offset = (Limit-(End-Start))//2-Start
    for Item in Values:
        Item[Position] += Offset

def _Space(Values, Position, Length, Spread):
    if Spread and len(Values)<3:
        raise ValueError("Select at least three controls to distribute.")
    Ordered = sorted(Values, key=lambda Item:Item[Position])
    Start = Ordered[0][Position]
    Gap_Total = Ordered[-1][Position]-Start-sum(Item[Length] for Item in Ordered[:-1]) if Spread else 0
    if Gap_Total<0:
        raise ValueError("Move the outer controls apart to leave room for equal gaps.")
    # Round cumulative offsets so the last control stays fixed with fractional gaps.
    for Index, Item in enumerate(Ordered):
        Item[Position] = Start+round(Index*Gap_Total/(len(Ordered)-1))
        Start += Item[Length]

def _Align(Values, Action, Limits):
    Reference = Values[-1]
    for Axis, Position, Length, Far in (("X","Left","Width","Right"),("Y","Top","Height","Bottom")):
        if Action in {"Parent", "Parent_"+Axis}:
            _Center(Values,Position,Length,Limits[Length])
        elif Action in {"Distribute_"+Axis,"Pack_"+Axis}:
            _Space(Values,Position,Length,Action.startswith("Distribute"))
        else:
            for Item in Values[:-1]:
                if Action in {"Size",Length}:
                    Item[Length] = Reference[Length]
                elif Action==Position:
                    Item[Position] = Reference[Position]
                elif Action==Far:
                    Item[Position] = Reference[Position]+Reference[Length]-Item[Length]
                elif Action in {"Center","Center_"+Axis}:
                    Item[Position] = Reference[Position]+(Reference[Length]-Item[Length])//2

def Arrange(Page, Selected, Locked, Action):
    if Action not in {Key for Label,Key in Alignment+Sizing+Spacing}:
        raise ValueError("Unknown arrangement.")
    if not Selected or len(Selected)<2 and not Action.startswith("Parent"):
        raise ValueError("Select siblings with Ctrl-click or drag a selection box.")
    Nodes = {Node["id"]:Node for Node in Page["nodes"]}
    Chosen = [Nodes[Name] for Name in Selected if Name in Nodes]
    if len(Chosen)!=len(Selected) or len({Scope(Node) for Node in Chosen})!=1:
        raise ValueError("Choose controls in the same parent and pane.")
    if Locked.intersection(Selected):
        raise ValueError("Unlock the selected controls before arranging them.")
    if any(Node["props"]["Mode"]!="Place" for Node in Chosen):
        raise ValueError("Change Flow controls to Place before arranging them.")
    Boxes, Origins, Hidden = Layout_Geometry(Page)
    if Hidden.intersection(Selected):
        raise ValueError("Open the selected pane before arranging its controls.")
    Width, Height = Origins[Selected[-1]][2:]
    Values = [Node["props"].copy() for Node in Chosen]
    _Align(Values,Action,dict(Width=Width,Height=Height))
    # Reject the whole operation if the result would clip a control.
    for Item in Values:
        if (min(Item["Left"],Item["Top"])<0 or Item["Left"]+Item["Width"]>Width
                or Item["Top"]+Item["Height"]>Height):
            raise ValueError("The selection would extend outside its parent. Move it inward first.")
    for Node, Item in zip(Chosen,Values):
        Node["props"].update(Item)
