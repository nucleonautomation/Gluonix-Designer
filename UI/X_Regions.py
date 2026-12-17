"""Pane geometry shared by the live widgets and design-time hit testing. No backend selection."""

Containers = ("Splitter", "Dock", "Tabs", "Accordion")

def Names(Choices):
    Values = Choices.split(",") if isinstance(Choices, str) else Choices
    Items = [str(Item).strip() for Item in Values if str(Item).strip()]
    if len(set(Items)) != len(Items):
        raise ValueError("Pane names must be unique.")
    return Items

def Pane_Names(Kind, Props):
    if Kind == "Splitter":
        return ["First", "Second"]
    if Kind == "Dock":
        return ["Panel", "Main"]
    return Names(Props.get("Choices", "First, Second"))

def Require_Layout(Kind, Props):
    if Kind=="Document_Tabs":
        Kind = "Tabs"
    for Key in ("Header_Size", "Font_Size", "Row_Height", "Tab_Width"):
        if Key in Props and (type(Props[Key]) is not int or Props[Key]<1):
            raise ValueError(Key+" must be a positive integer.")
    if Kind == "Splitter" and Props.get("Orientation", "Horizontal") not in ("Horizontal","Vertical"):
        raise ValueError("Orientation must be Horizontal or Vertical.")
    if Kind == "Dock" and Props.get("Side", "Left") not in ("Left","Right","Top","Bottom"):
        raise ValueError("Choose Left, Right, Top or Bottom.")
    if Kind in ("Splitter","Dock"):
        for Key in ("Minimum","Other_Minimum","Divider_Size"):
            if Key in Props and (type(Props[Key]) is not int or Props[Key]<1):
                raise ValueError(Key+" must be a positive integer.")
        Value = Props.get("Split", "50%")
        if isinstance(Value,str) and Value.endswith("%"):
            if not 0 <= float(Value[:-1]) <= 100:
                raise ValueError("Enter a percentage between 0 and 100.")
        elif isinstance(Value,bool) or not isinstance(Value,(int,str)) or int(Value)<0:
            raise ValueError("Enter a positive pane size.")
    if Kind in ("Tabs","Accordion"):
        Keys = Pane_Names(Kind,Props)
        if Props.get("Active") and Props["Active"] not in Keys:
            raise ValueError("Choose an existing page for Active.")
    return Props

def Regions(Kind, Props, Width, Height):
    if Kind=="Document_Tabs":
        Kind = "Tabs"
    Keys = Pane_Names(Kind, Props)
    Header = min(Height,max(1,int(Props.get("Header_Size",34))))
    if Kind in ("Tabs","Accordion"):
        Current = Props.get("Active") or (Keys[0] if Keys else "")
        Expanded = Props.get("Expanded", [Current])
        if Kind == "Tabs":
            Box = (0,Header,Width,max(1,Height-Header))
            return {Key:Box for Key in Keys}, {Current}, {}
        Header = min(Header,max(1,Height//max(1,len(Keys))))
        Room = max(1,(Height-Header*len(Keys))//max(1,len(Expanded)))
        Boxes, Headers, Top = {}, {}, 0
        for Key in Keys:
            Headers[Key] = (0,Top,Width,Header)
            Top += Header
            Boxes[Key] = (0,Top,Width,Room)
            if Key in Expanded:
                Top += Room
        return Boxes, set(Expanded), Headers
    Side = Props.get("Side","Left") if Kind=="Dock" else ("Top" if Props.get("Orientation")=="Vertical" else "Left")
    Horizontal = Side in ("Left","Right")
    Reverse = Side in ("Right","Bottom")
    Total = Width if Horizontal else Height
    Gap = min(Total, max(1, int(Props.get("Divider_Size",7))))
    Room = max(0,Total-Gap)
    Minimum, Other = int(Props.get("Minimum",36)), int(Props.get("Other_Minimum",36))
    Value = Props.get("Split","50%")
    Size = round(Room*float(Value[:-1])/100) if str(Value).endswith("%") else int(Value)
    Size = max(Minimum,min(Room-Other,Size)) if Room>=Minimum+Other else round(Room*Minimum/(Minimum+Other))
    Collapsed = Kind=="Dock" and Props.get("Collapsed",False)
    if Collapsed:
        Size = 0
    def _Box(Start, Length):
        return (Start,0,Length,Height) if Horizontal else (0,Start,Width,Length)
    First = _Box(Total-Size if Reverse else 0,Size)
    Second = _Box(0 if Reverse else Size+Gap,Room-Size)
    Bar = _Box(Room-Size if Reverse else Size,Gap)
    return dict(zip(Keys,(First,Second))), set(Keys[1:] if Collapsed else Keys), {"Divider": Bar}
