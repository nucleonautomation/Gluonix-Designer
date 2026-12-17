"""Responsive controls, linked frames and layout actions."""

import ast
from copy import deepcopy

from Lib.L_Design import Themes, Require_Themes, Theme_Page, Responsive_Page, Create_Component, Insert_Component, Detach
from Lib.L_Project import Create_Widget, Unique_Name, Container_Kinds
from Lib.L_Design import Local_Layout, Resolve_Layouts
from App.A_Arrange import Alignment, Sizing, Spacing, Arrange
from App.A_Presets import Layout_Sample, Device_Sample, Theme_Sample
from App.A_Layers import Layers_Mixin, Update_Paths

class Design_Tools_Mixin(Layers_Mixin):
    def _Displayed_Page(self):
        Page = Theme_Page(self._Document, self._Page)
        Size = self._Device or (Page["props"]["Width"], Page["props"]["Height"])
        if self._Device or any(Node.get("layout") for Node in Page["nodes"]):
            Page = Responsive_Page(Page, Size)
        if self._Hidden:
            Hidden = {Item["id"] for Item in self._History.Branch(Page, self._Hidden)}
            Page = dict(Page, nodes=[Node for Node in Page["nodes"] if Node["id"] not in Hidden])
        return Page

    def _Change_Design(self, Action):
        if not self._Apply():
            return
        Before = deepcopy(self._Document)
        try:
            Action()
            Update_Paths(Before,self._Document)
            self._Displayed_Page()
            self._Finish(Before)
            if self._File_Tabs:
                self._Load_File(self._Active_File)
        except Exception:
            self._History._Document = Before
            self._Refresh()
            raise

    def _Components(self):
        def _Create(Name):
            self._Change_Design(lambda: Create_Component(self._Document, self._Page, self._Node, Name))
        def _Insert(Name):
            Frame = Insert_Component(self._Document, self._Page, Name)
            self._Selected = [Frame["id"]]
        def _Detach():
            from Lib.L_Template import Copy_Classes
            Frame = self._Node
            Detach(self._Page,Frame)
            if "template" in Frame:
                Copy_Classes(self._Document,self._Document,[Frame])
        Rows = [("Create from selected frame", "Children stay linked", lambda: self._Ask("New component", "Card", _Create, "Choose a Python class name.")),
                ("Detach selected frame", "Keep its children", lambda: self._Change_Design(_Detach))]
        for Definition in self._Document.get("components", []):
            Name = Definition["name"]
            Rows.append(("Insert "+Name, "Reusable frame", lambda N=Name: self._Change_Design(lambda: _Insert(N))))
            Rows.append(("Edit "+Name, "Components/"+Name+".py", lambda N=Name: self._Jump("Components/"+N+".py")))
        self._Menu("Components", Rows,"","Cards")

    def _Design_Selection(self):
        Selected = set(self._Selected)
        return [Item for Item in self._Page["nodes"] if Item["id"] in Selected]

    def _Themes(self):
        Targets = self._Design_Selection() or [self._Page]
        Selection = self._Node["name"] if len(Targets) == 1 else f"{len(Targets)} selected"
        Options = self._Document.get("options", {})
        Palettes = Options.get("themes", Themes)
        Active = Options.get("theme", "Light")
        Can_Follow = "Auto" not in Palettes and {"Light","Dark"}.issubset(Palettes)
        Following = Can_Follow and Active=="Auto"
        Standard = Options.get("theme_defaults",Following)
        Preview = "Light" if Following else Active
        def _Set(Name, Values=Palettes):
            Settings = self._Document.setdefault("options", {})
            Settings.update(theme=Name, themes=deepcopy(Require_Themes(Values)))
            if Name=="Auto" and "Auto" not in Values:
                Settings.setdefault("theme_defaults",True)
            elif Following:
                Settings.setdefault("theme_defaults",Standard)
        def _Defaults():
            self._Document.setdefault("options", {})["theme_defaults"] = not Standard
        def _Bind(Key, Token):
            if Token:
                _Set(Active)
            for Target in Targets:
                if Token:
                    Target.setdefault("tokens", {})[Key] = Token
                elif Target.get("tokens"):
                    Target["tokens"].pop(Key, None)
        def _Pick(Key):
            Rows = [("Use literal property", "Remove binding", lambda: self._Change_Design(lambda: _Bind(Key,None)))]
            Rows.extend((Token, str(Value), lambda T=Token: self._Change_Design(lambda: _Bind(Key,T)))
                        for Token, Value in Palettes[Preview].items() if (Key=="Font_Size") == Token.startswith("Font_"))
            self._Menu(Selection+"   /   "+Key,Rows,"Choose a theme token or return to the property value.","Gallery",Theme_Sample({}))
        def _Edit(Text):
            Values = Require_Themes(ast.literal_eval(Text))
            Keep = Active in Values or Following and {"Light","Dark"}.issubset(Values)
            self._Change_Design(lambda: _Set(Active if Keep else next(iter(Values)), Values))
        Rows = [("Use "+Name, "Active" if Name == Active else "Application theme",
                 lambda N=Name: self._Change_Design(lambda: _Set(N))) for Name in Palettes]
        if Can_Follow:
            Rows.insert(0,("Use Auto", "Active · light design preview" if Following else "Follow each device or browser",
                           lambda: self._Change_Design(lambda: _Set("Auto"))))
        Palettes_Count = len(Rows)
        Rows.append(("Use bound colors only" if Standard else "Adapt standard colors",
                     "Keep literal colors" if Standard else "Switch standard colors with the palette",
                     lambda: self._Change_Design(_Defaults)))
        Rows += [("Bind "+Key, self._Node.get("tokens", {}).get(Key, Selection) if len(Targets) == 1 else Selection, lambda K=Key: _Pick(K))
                 for Key in ("Background","Foreground","Font_Size") if all(Key in Item["props"] for Item in Targets)]
        Rows.append(("Edit or copy palettes", "Python dictionary", lambda: self._Ask("Application palettes", repr(Palettes), _Edit, "Copy or paste named palettes here. Use #RRGGBB colors and integer Font_ sizes.")))
        self._Menu("Application themes",Rows,"Current theme   ·   "+Active+"       Selection   ·   "+Selection,
                   "Gallery",Theme_Sample(Palettes),[("Palettes",Rows[:Palettes_Count]),("Bindings and defaults",Rows[Palettes_Count:])])

    def _Child_Command(self):
        Containers = [Item for Item in self._Design_Selection() if Item["kind"] in Container_Kinds]
        if not Containers:
            return []
        Target = Containers[0]["name"] if len(Containers) == 1 else f"{len(Containers)} containers"
        return [("Child layout", Target + "  /  Inherit, scale or arrange children", self._Child_Layout)]

    def _Child_Layout(self):
        Containers = [Item for Item in self._Design_Selection() if Item["kind"] in Container_Kinds]
        if not Containers:
            raise ValueError("Select one or more containers first.")
        Target = Containers[0]["name"] if len(Containers) == 1 else f"{len(Containers)} containers"
        Modes = {Item.get("layout", {}).get("children", "auto") for Item in Containers}
        def _Set(Mode):
            for Item in Containers:
                if Mode == "auto":
                    Item.get("layout", {}).pop("children", None)
                    if not Item.get("layout"):
                        Item.pop("layout", None)
                else:
                    Item.setdefault("layout", {})["children"] = Mode
        Rows = []
        for Mode, Label, Hint in [
                ("direct", "Direct children inherit", "Use the container rule one level down"),
                ("all", "All descendants inherit", "Use the container rule at every level"),
                ("scale_direct", "Scale direct children", "Scale positions and sizes one level down"),
                ("scale_all", "Scale all descendants", "Scale positions and sizes at every level"),
                ("row", "Row", "Arrange direct children horizontally"),
                ("column", "Column", "Arrange direct children vertically"),
                ("grid", "Grid", "Two columns, one at 600 px or less"),
                ("none", "Independent children", "Stop inherited rules here"),
                ("auto", "Default child layout", "Follow any ancestor setting")]:
            Detail = ("Active  /  " if Modes == {Mode} else "") + Hint
            Rows.append((Label, Detail, lambda Value=Mode: self._Change_Design(lambda: _Set(Value))))
        def _Clear(Items):
            for Item in Items:
                Item.pop("layout", None)
        Parents = {Item["id"] for Item in Containers}
        Direct, Descendants = [], []
        Branch = Parents.copy()
        for Node in self._Page["nodes"]:
            if Node["parent_id"] in Branch:
                Branch.add(Node["id"])
                if Node.get("layout"):
                    Descendants.append(Node)
                    if Node["parent_id"] in Parents and Local_Layout(Node):
                        Direct.append(Node)
        if Direct:
            Rows.append(("Clear direct overrides", f"Remove {len(Direct)} rules, keep nested policies",
                         lambda: self._Change_Design(lambda: self._Set_Layout(Direct, {}))))
        if Descendants:
            Rows.append(("Clear all descendant overrides", f"Remove {len(Descendants)} rules including nested policies",
                         lambda: self._Change_Design(lambda: _Clear(Descendants))))
        Rules = Resolve_Layouts(self._Page)[0]
        Status = "Mixed settings" if len(Modes) > 1 else "Local overrides take priority"
        if all(Rules[Item["id"]] in ({}, {"anchor":"lt"}) for Item in Containers):
            Status = "Fixed size  /  Set Responsive layout to resize"
        self._Menu("Child layout   /   "+Target,Rows,Status,"Cards",None,
                   [("Inheritance and scaling",Rows[:4]),("Arrange",Rows[4:7]),("Defaults and overrides",Rows[7:])])

    def _Set_Layout(self, Items, Rule):
        if not isinstance(Rule, dict) or "children" in Rule:
            raise ValueError("Enter a layout dictionary. Set children separately in Child layout.")
        for Item in Items:
            New = deepcopy(Rule)
            if "children" in Item.get("layout", {}):
                New["children"] = Item["layout"]["children"]
            if New:
                Item["layout"] = New
            else:
                Item.pop("layout", None)

    def _Responsive(self):
        Items = self._Design_Selection()
        if not Items:
            raise ValueError("Select one or more widgets first.")
        Effective, Inherited = Resolve_Layouts(self._Page)
        Target = Items[0]["name"] if len(Items) == 1 else f"{len(Items)} selected"
        def _Set(Rule):
            self._Change_Design(lambda: self._Set_Layout(Items, Rule))
        def _Custom(Value):
            _Set(ast.literal_eval(Value))
        Current = Effective[self._Node["id"]]
        Default = Current if Current and not Current.get("scale") else {"width":"50%"}
        Rows = self._Child_Command()
        if any(Item["parent_id"] for Item in Items):
            Rows.append(("Use inherited layout", "Remove each local rule and follow the parent", lambda: _Set({})))
        Rows.append(("Custom layout", "Edit Python dictionary", lambda: self._Ask("Layout rules  /  "+Target, repr(Default), _Custom, "Use anchor, width, height, aspect, breakpoint, compact, flow or gap.")))
        Fixed = dict(anchor="lt") if Items[0]["parent_id"] else {}
        Presets = [("Fixed", Fixed), ("Stretch width", dict(anchor="lrt")), ("Stretch both", dict(anchor="ltrb")),
                            ("Bottom right", dict(anchor="rb")), ("Scale proportionally", dict(width="50%",aspect=True)),
                            ("Half to full", dict(width="50%",left=0,compact=dict(width="100%"))),
                            ("Row", dict(flow="row")), ("Column", dict(flow="column")),
                            ("Grid", dict(flow="grid",columns=2,compact=dict(columns=1)))]
        Hints = ("Keep position and size","Pin the left and right edges","Pin all four edges","Pin to the bottom right",
                 "Half width, preserve proportions","Full width on compact screens","Arrange horizontally","Arrange vertically","Two columns or one on compact screens")
        Rows = [(Label,Hint,lambda Value=Rule:_Set(Value)) for (Label,Rule),Hint in zip(Presets,Hints)]+Rows
        Rule = Effective[Items[0]["id"]]
        Follows_Parent = Items[0]["id"] in Inherited
        Status = next((Label for Label, Value in Presets if Rule == Value), "Custom" if Rule else "Fixed")
        if Rule == {"anchor":"lt"}:
            Status = "Fixed"
        if Follows_Parent:
            Status = "Inherited scale" if Rule.get("scale") else "Inherited " + Status
        if any(Effective[Item["id"]] != Rule or (Item["id"] in Inherited) != Follows_Parent for Item in Items):
            Status = "Mixed settings"
        self._Menu("Responsive layout   /   "+Target,Rows,"Current layout   ·   "+Status,"Layouts",Layout_Sample,
                   [("Size and position",Rows[:6]),("Flow and custom rules",Rows[6:])])

    def _Devices(self):
        def _Set(Size):
            if Size and (len(Size)!=2 or not all(1 <= Value <= 8192 for Value in Size)):
                raise ValueError("Enter two dimensions from 1 to 8192.")
            self._Device = Size
            self._Zoom, self._Pan_X, self._Pan_Y = 1, 0, 0
            self._Refresh()
        Rows = [(Name, f"{Size[0]} × {Size[1]}" if Size else "Reset", lambda S=Size: _Set(S)) for Name, Size in
                (("Design size", None), ("Desktop",(1920,1080)), ("Laptop",(1366,768)), ("Tablet",(768,1024)), ("Mobile",(390,844)))]
        def _Custom():
            from App.A_Forms import Settings, Require_Number
            Width,Height = self._Device or (800,600)
            def _Apply(Draft):
                _Set(tuple(Require_Number(Draft[Key],Key,1,8192) for Key in ("Width","Height")))
            Settings(self,"Custom preview","Enter dimensions from 1 to 8192 pixels.",
                     [("Width","Width (px)",Width,""),("Height","Height (px)",Height,"")],_Apply,"Preview",Back=self._Devices)
        Rows.append(("Custom","Width and height",_Custom))
        self._Menu("Preview size",Rows,"Try another screen size without changing the saved design.","Gallery",Device_Sample)

    def _Alignment_Menu(self):
        self._Command_List("Align and match size",self._Arrangement_Actions()[:len(Alignment+Sizing)])

    def _Arrangement_Actions(self):
        def _Items(Actions, Description):
            return [(Name,Description,lambda Key=Key:self._Align(Key)) for Name,Key in Actions]
        return (_Items(Alignment+Sizing,"Reference is the last selection")+
                _Items(Spacing,"Preserve selection order")+
                [("Select siblings","Ctrl+A on canvas",self._Select_Siblings),
                 ("Clear selection","Esc on canvas",lambda:self._Select(""))])

    def _Arrange_Actions(self):
        return self._Arrangement_Actions()+[(Name, "Selection", lambda A=Action: self._Arrange_Do(A)) for Name, Action in (
            ("Lock movement","lock"), ("Unlock all","unlock"), ("Hide in Designer","hide"), ("Show all","show"),
            ("Group in frame","group"), ("Ungroup frame","ungroup"), ("Bring to front","front"), ("Send to back","back"),
            ("Zoom to selection","zoom"))]

    def _Arrange(self):
        self._Command_List("Arrange selection", self._Arrange_Actions())

    def _Align(self, Key):
        if self._Device:
            return self._Log("Choose Design size before arranging controls.")
        if not self._Apply():
            return
        Before = deepcopy(self._Document)
        try:
            Arrange(self._Page,self._Selected,self._Locked,Key)
            self._Finish(Before)
        except ValueError as Error:
            self._Log(str(Error))

    def _Arrange_Do(self, Action):
        if Action=="zoom":
            return self._Zoom_Selection()
        if Action in ("Left","Top"):
            return self._Align("Distribute_X" if Action=="Left" else "Distribute_Y")
        if not self._Apply():
            return
        if Action == "unlock":
            self._Locked.clear()
        elif Action == "show":
            self._Hidden.clear()
        elif not self._Selected:
            raise ValueError("Select widgets first.")
        elif Action == "lock":
            self._Locked.update(self._Selected)
        elif Action == "hide":
            self._Hidden.update(self._Selected)
            self._Selected = []
        else:
            return self._Change_Design(lambda: self._Arrange_Nodes(Action))
        self._Refresh()

    def _Arrange_Nodes(self, Action):
        Nodes = self._Page["nodes"]
        Chosen = [Node for Node in Nodes if Node["id"] in self._Selected]
        if len({(Node["parent_id"],Node["props"].get("Pane")) for Node in Chosen}) != 1:
            raise ValueError("Choose siblings under one parent.")
        First = Chosen[0]
        Owner = First["parent_id"]
        if Action in ("front","back"):
            Branch = self._History.Branch(self._Page, self._Selected)
            Nodes[:] = [Node for Node in Nodes if Node not in Branch]
            Index = len(Nodes) if Action=="front" else next((I+1 for I,N in enumerate(Nodes) if N["id"]==Owner),0)
            Nodes[Index:Index] = Branch
        elif Action == "group":
            Values = [N["props"] for N in Chosen]
            X, Y = min(P["Left"] for P in Values), min(P["Top"] for P in Values)
            W, H = max(P["Left"]+P["Width"] for P in Values)-X, max(P["Top"]+P["Height"] for P in Values)-Y
            Frame = Create_Widget("Frame",Unique_Name("Group",self._History.Names(self._Page,Owner)),X,Y,W,H,First["parent"])
            Frame["parent_id"] = Owner
            if "Pane" in First["props"]:
                Frame["props"]["Pane"] = First["props"]["Pane"]
            Nodes.insert(Nodes.index(First),Frame)
            for Node in Chosen:
                Node.update(parent=Frame["name"],parent_id=Frame["id"])
                Node["props"].pop("Pane",None)
                Props = Node["props"]
                Props.update(Left=Props["Left"]-X,Top=Props["Top"]-Y)
            self._Selected = [Frame["id"]]
        elif Action == "ungroup":
            if len(Chosen)!=1 or First["kind"]!="Frame" or First.get("component"):
                raise ValueError("Choose a single detached frame.")
            self._Selected = []
            for Node in Nodes:
                if Node["parent_id"] == First["id"]:
                    Node.update(parent=First["parent"],parent_id=Owner)
                    if "Pane" in First["props"]:
                        Node["props"]["Pane"] = First["props"]["Pane"]
                    Props = Node["props"]
                    Props.update(Left=Props["Left"]+First["props"]["Left"], Top=Props["Top"]+First["props"]["Top"])
                    self._Selected.append(Node["id"])
            Nodes.remove(First)
