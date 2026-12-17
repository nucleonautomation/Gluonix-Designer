"""Update already mounted Designer controls without changing their layer or input state."""

from copy import deepcopy
from App.A_Panel import Panel
from Lib.L_Project import Geometry_Keys
from Lib.L_Runtime import Layout_Geometry, Scaled_Properties

def Place_Box(Item, Left, Top, Width, Height):
    Width, Height = max(1,Width),max(1,Height)
    Resize = (Item._Width,Item._Height)!=(Width,Height)
    if not Resize and (Item._Left,Item._Top)==(Left,Top):
        return False
    Item._Left,Item._Top,Item._Width,Item._Height = Left,Top,Width,Height
    if isinstance(Item,Panel):
        Item._Canvas_Width,Item._Canvas_Height = Width,Height
    if Resize:
        # Composite controls also lay out their input or viewport in this method.
        Item._Apply_Geometry()
    else:
        Item._Widget.SetPosition((Left,Top))
    return True

def Design_Shape(Page, Resources):
    # Order, parent, pane, kind and content are significant. Resolved rectangles can move in place.
    Items = [(Node["id"],Node["kind"],Node["parent_id"],
              {Key:Value for Key,Value in Node["props"].items() if Key not in Geometry_Keys and Key!="Mode"})
             for Node in Page["nodes"]]
    return Page["id"],Resources,Page["props"]["Background"],deepcopy(Items)

def Place_Items(Items, Page, Scale, Rescale=False):
    Boxes,Origins,Hidden = Layout_Geometry(Page)
    for Node in Page["nodes"]:
        Key = Node["id"]
        Item = Items[Key]
        X,Y,Width,Height = Boxes[Key]
        Left,Top = Origins[Key][:2]
        Properties = dict(Node["props"],Left=X-Left,Top=Y-Top,Width=Width,Height=Height)
        Values = Scaled_Properties(Node["kind"],Properties,Scale)
        Box = [Values.pop(Field) for Field in Geometry_Keys]
        if Rescale and Values:
            # Font and pane dimensions follow the same rounding as a fresh render.
            Item.Config(**dict(zip(Geometry_Keys,Box)),**Values)
        else:
            Place_Box(Item,*Box)
    return Boxes,Origins,Hidden
