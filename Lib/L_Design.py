"""Reusable frame definitions, theme tokens and responsive design calculations."""

from copy import deepcopy
import re
import uuid

from UI.X_Regions import Containers as Pane_Containers, Regions
from Lib.L_Project import Container_Kinds, Create_Screen, Create_Widget, Require_Identifier, Unique_Name

Child_Layouts = ("none", "direct", "all", "scale_direct", "scale_all", "row", "column", "grid")

Themes = {
    "Light": dict(Primary="#5146DE", Background="#FFFFFF", Surface="#F2F4FC", Foreground="#182442",
                  Success="#087963", Warning="#A55708", Error="#B33342", Font_Normal=13, Font_Title=24),
    "Dark": dict(Primary="#9387FF", Background="#101827", Surface="#202D44", Foreground="#F1F5FF",
                 Success="#55DAB6", Warning="#FFBA62", Error="#FF8DA3", Font_Normal=13, Font_Title=24),
}

def Require_Themes(Values):
    if not isinstance(Values, dict) or not Values:
        raise ValueError("Provide at least one theme.")
    for Name, Colors in Values.items():
        Require_Identifier(Name)
        if not isinstance(Colors, dict):
            raise ValueError("Expected named colors and fonts.")
        for Key, Value in Colors.items():
            Require_Identifier(Key)
            if Key.startswith("Font_"):
                if type(Value) is not int or not 1 <= Value <= 200:
                    raise ValueError("Use a font size between 1 and 200.")
            elif not isinstance(Value, str) or not re.fullmatch("#[a-fA-F0-9]{6}", Value):
                raise ValueError("Expected a six-digit color for " + Key)
    return Values

def Require_Design(Node, Options, Check_Tokens=True):
    Tokens = Node.get("tokens", {})
    if not isinstance(Tokens, dict):
        raise ValueError("Use named theme bindings.")
    for Key, Token in Tokens.items():
        if Key not in ("Background", "Foreground", "Font_Size") or not isinstance(Token, str):
            raise ValueError("Invalid theme binding.")
        if Token.startswith("Font_") != (Key == "Font_Size"):
            raise ValueError("Use a size for Font_Size and colors elsewhere.")
        if Check_Tokens and not all(Token in Palette for Palette in Options.get("themes", Themes).values()):
            raise ValueError("Missing theme value " + Token)
    Rule = Node.get("layout", {})
    if not isinstance(Rule, dict) or not isinstance(Rule.get("compact", {}), dict):
        raise ValueError("Expected a layout dictionary.")
    for Values in (Rule, Rule.get("compact", {})):
        if Values.get("flow") not in (None, "row", "column", "grid"):
            raise ValueError("Use row, column or grid flow.")
        Anchor = Values.get("anchor", "lt")
        if not isinstance(Anchor, str) or set(Anchor)-set("lrtb"):
            raise ValueError("Use l, r, t and b for anchors.")
        for Key, Value in Values.items():
            if Key in ("width","height","left","top"):
                if not re.fullmatch(r"-?\d+(?:\.\d+)?%|-?\d+",str(Value)):
                    raise ValueError("Use integer pixels or a percentage for "+Key)
                if abs(_Length(Value,8192)) > 81920:
                    raise ValueError("Layout size out of range.")
            elif Key in ("columns","gap","breakpoint","min_width","min_height","max_width","max_height"):
                if type(Value) is not int or not (0 if Key=="gap" else 1) <= Value <= 8192:
                    raise ValueError("Invalid layout number for "+Key)
            elif Key == "children":
                if Values is not Rule or Node.get("kind") not in Container_Kinds or Value not in Child_Layouts:
                    raise ValueError("Choose a child layout on a container outside compact rules.")
            elif Key not in ("anchor","flow","aspect","compact"):
                raise ValueError("Unknown layout option "+Key)
    return Node

def Theme_Page(Document, Page, Name=None):
    from Lib.L_Appearance import Automatic, Theme_Values
    Options = Document.get("options", {})
    Palettes = Options.get("themes",Themes)
    Mode = Options.get("theme","Light")
    Name = Name or Mode
    # Designer previews use a stable light canvas for Auto. Running apps pass a resolved name.
    if Automatic(Name,Palettes):
        Name = "Light"
    Defaults = Options.get("theme_defaults",Automatic(Mode,Palettes)) and Name=="Dark"
    if not Defaults and not any(Item.get("tokens") for Item in [Page,*Page["nodes"]]):
        return Page
    Copy = deepcopy(Page)
    for Item in [Copy,*Copy["nodes"]]:
        Item["props"].update(Theme_Values(Item,Palettes[Name],Name,Defaults))
    return Copy

def _Length(Value, Total):
    if isinstance(Value, str) and Value.endswith("%"):
        return round(float(Value[:-1]) * Total / 100)
    return int(Value)

def Local_Layout(Node):
    return {Key: Value for Key, Value in Node.get("layout", {}).items() if Key != "children"}

def Resolve_Layouts(Page):
    """Return effective rules and the IDs that inherit them without changing saved controls."""
    Effective, Inherited, Policies = {}, set(), {}
    for Node in Page["nodes"]:
        Key = Node["id"]
        Policy = Policies.get(Node["parent_id"])
        Rule = Local_Layout(Node)
        if Policy and not Rule:
            Rule = Policy[0]
            Inherited.add(Key)
        Effective[Key] = Rule
        Mode = Node.get("layout", {}).get("children")
        if Mode in ("direct", "all"):
            Policies[Key] = (Rule, Mode == "all")
        elif Mode in ("scale_direct", "scale_all"):
            Policies[Key] = ({"scale": True}, Mode == "scale_all")
        elif Mode in ("row", "column", "grid"):
            Flow = dict(flow=Mode)
            if Mode == "grid":
                Flow.update(columns=2, compact=dict(columns=1))
            Policies[Key] = (Flow, False)
        elif Mode is None and Policy and Policy[1]:
            # A local override affects this item only. A nested child policy replaces the branch.
            Policies[Key] = Policy
    return Effective, Inherited

def Responsive_Page(Page, Size):
    if not Size:
        return Page
    Copy = deepcopy(Page)
    Width, Height = Size
    Sizes = {"": (Page["props"]["Width"], Page["props"]["Height"], Width, Height)}
    Copy["props"].update(Width=Width, Height=Height)
    Rules = Resolve_Layouts(Page)[0]
    Counts, Positions, Pane_Sizes, Cursors = {}, {}, {}, {}
    for Node in Copy["nodes"]:
        Parent = Node["parent_id"]
        Props = Node["props"]
        Pane = Props.get("Pane")
        Old_W, Old_H, W, H = Pane_Sizes.get((Parent,Pane),Sizes[Parent])
        Parent = (Parent,Pane)
        X, Y, Original_W, Original_H = [Props[Key] for Key in ("Left", "Top", "Width", "Height")]
        Rule = Rules[Node["id"]].copy()
        if Props.get("Mode") == "Flow" and not Rule.get("flow"):
            Cursor = Cursors.get(Parent, 12)
            Cursors[Parent] = Cursor + Original_H + 8
            if Rule.get("scale"):
                X, Y = 12, Cursor
        if Rule.get("scale"):
            # Measure from the saved parent or pane every time, so rounding never accumulates.
            X, Y = round(X * W / max(1, Old_W)), round(Y * H / max(1, Old_H))
            Rule = dict(width=round(Original_W * W / max(1, Old_W)), height=round(Original_H * H / max(1, Old_H)))
            Props["Mode"] = "Place"
        if W <= int(Rule.get("breakpoint", 600)):
            Rule.update(Rule.get("compact", {}))
        A = Rule.get("anchor", "lt")
        New_W = _Length(Rule.get("width", Original_W + (W - Old_W if "l" in A and "r" in A else 0)), W)
        New_H = _Length(Rule.get("height", Original_H + (H - Old_H if "t" in A and "b" in A else 0)), H)
        New_W = min(int(Rule.get("max_width", 8192)), max(int(Rule.get("min_width", 1)), New_W))
        if Rule.get("aspect"):
            New_H = round(New_W * Original_H / Original_W)
        New_H = min(int(Rule.get("max_height", 8192)), max(int(Rule.get("min_height", 1)), New_H))
        if "r" in A and "l" not in A:
            X += W - Old_W + Original_W - New_W
        if "b" in A and "t" not in A:
            Y += H - Old_H + Original_H - New_H
        X, Y = _Length(Rule.get("left", X), W), _Length(Rule.get("top", Y), H)
        Flow = Rule.get("flow")
        if Flow:
            Count = Counts.get((Parent, Flow), 0)
            Counts[Parent, Flow] = Count + 1
            Gap = int(Rule.get("gap", 8))
            Columns = max(1, int(Rule.get("columns", 2)))
            if Flow == "grid":
                New_W = max(1, (W - (Columns + 1) * Gap) // Columns)
            Column = Count if Flow == "row" else Count % Columns if Flow == "grid" else 0
            Row = Count if Flow == "column" else Count // Columns if Flow == "grid" else 0
            X, Y = Gap + Column * (New_W + Gap), Gap + Row * (New_H + Gap)
            if Flow == "row":
                X = Positions.get((Parent, Flow), Gap)
                Positions[Parent, Flow] = X + New_W + Gap
            elif Flow == "column":
                Y = Positions.get((Parent, Flow), Gap)
                Positions[Parent, Flow] = Y + New_H + Gap
            else:
                Y = Positions.get((Parent, Flow, Row), Gap)
                Positions[Parent, Flow, Row+1] = max(Positions.get((Parent, Flow, Row+1),0), Y + New_H + Gap)
            Props["Mode"] = "Place"
        Props.update(Left=X, Top=Y, Width=max(1, New_W), Height=max(1, New_H))
        Sizes[Node["id"]] = (Original_W, Original_H, Props["Width"], Props["Height"])
        if Node["kind"] in Pane_Containers:
            Original = Regions(Node["kind"],Props,Original_W,Original_H)[0]
            New = Regions(Node["kind"],Props,Props["Width"],Props["Height"])[0]
            for Name,Box in New.items():
                Pane_Sizes[Node["id"],Name] = (*Original[Name][2:],*Box[2:])
    return Copy

def Component_Items(Page, Frame):
    Owners, Items = {Frame["id"]}, []
    for Item in Page["nodes"]:
        if Item["parent_id"] in Owners:
            Owners.add(Item["id"])
            Items.append(Item)
    return Items

def Create_Component(Document, Page, Frame, Name):
    from Lib.L_Source import Require_Screen_Name
    Require_Screen_Name(Name)
    if Frame.get("kind") != "Frame" or Frame.get("component") or Frame.get("part"):
        raise ValueError("Select an independent frame.")
    if Name.casefold() in {Item["name"].casefold() for Item in Document.get("components", [])}:
        raise ValueError("Component name already in use.")
    Definition = Create_Screen(Name)
    Document.setdefault("components", []).append(Definition)
    _Capture(Page, Frame, Definition)
    Frame["component"] = Name
    return Definition

def _Capture(Page, Frame, Definition):
    Items = Component_Items(Page, Frame)
    if any(Item.get("component") for Item in Items):
        raise ValueError("Detach nested components first.")
    Definition["props"] = deepcopy(Frame["props"])
    Definition["props"].pop("Pane",None)
    Keys = {Frame["id"]: ""}
    Definition["nodes"] = []
    for Item in Items:
        Part = Item.setdefault("part", uuid.uuid4().hex)
        Keys[Item["id"]] = Part
        Copy = deepcopy(Item)
        Copy.pop("part")
        Copy.update(id=Part, parent_id=Keys[Item["parent_id"]])
        if not Copy["parent_id"]:
            Copy["parent"] = ""
        Definition["nodes"].append(Copy)

def Expand_Component(Frame, Definition, Identities):
    Keys = {"": Frame["id"]}
    for Item in Definition["nodes"]:
        Key = Item["id"]
        Keys[Key] = Identities.get(Key) or uuid.uuid5(uuid.NAMESPACE_URL, Frame["id"] + "/" + Key).hex
        Copy = deepcopy(Item)
        Copy.update(id=Keys[Key], part=Key, parent_id=Keys[Item["parent_id"]])
        if not Item["parent_id"]:
            Copy["parent"] = Frame["name"]
        yield Copy

def Insert_Component(Document, Page, Name):
    Definition = next(Item for Item in Document["components"] if Item["name"] == Name)
    Title = Unique_Name(Name, {Item["name"] for Item in Page["nodes"]})
    Frame = Create_Widget("Frame", Title, 12, 12)
    Frame.update(component=Name, parent_id="", props=deepcopy(Definition["props"]))
    Frame["props"].update(Left=12, Top=12)
    for Other in Document["screens"]:
        Source = next((Item for Item in Other["nodes"] if Item.get("component")==Name and "template" in Item),None)
        if Source:
            Frame["template"] = deepcopy(Source["template"])
            break
    Page["nodes"].extend([Frame, *Expand_Component(Frame, Definition, {})])
    return Frame

def Detach(Page, Frame):
    if not Frame.pop("component", None):
        raise ValueError("Select a linked frame.")
    for Item in Component_Items(Page, Frame):
        Item.pop("part", None)

def Synchronize(Document, Before):
    # An edit inside one instance updates its definition and each sibling instance.
    Prior = {Item["id"]: (Page, Item) for Page in Before["screens"] for Item in Page["nodes"] if Item.get("component")}
    for Definition in Document.get("components", []):
        Instances = [(Page, Item) for Page in Document["screens"] for Item in Page["nodes"]
                     if Item.get("component") == Definition["name"]]
        Changed = None
        for Page, Frame in Instances:
            Previous = Prior.get(Frame["id"])
            if Previous and Component_Items(Page, Frame) != Component_Items(*Previous):
                Changed = (Page, Frame)
                break
        if Changed:
            _Capture(*Changed, Definition)
            for Page, Frame in Instances:
                Items = Component_Items(Page, Frame)
                Identities = {Item["part"]: Item["id"] for Item in Items if "part" in Item}
                Remove = {Item["id"] for Item in Items}
                Nodes = Page["nodes"]
                Nodes[:] = [Item for Item in Nodes if Item["id"] not in Remove]
                Index = Nodes.index(Frame) + 1
                Nodes[Index:Index] = Expand_Component(Frame, Definition, Identities)
        for Page, Frame in Instances:
            if any(Item.get("component") for Item in Component_Items(Page, Frame)):
                raise ValueError("Detach nested components first.")
