"""Manage linked documents and layout presets for the current Designer session."""

import UI
from UI.X_Platform import Toolkit
from App.A_Panel import Panel, Violet, Tint
from Lib.L_Project import Project_Sources
from App.A_Geometry import Place_Box
from App.A_Group import Document_Group
from App.A_Panel import Stroke

class Groups_Mixin:
    def _Initialize_Groups(self):
        self._Groups = []
        self._Group_Side = "Right"
        self._Group_Ratio = 50
        self._Maximized_Group = None
        self._Broadcasting = False
        self._Group_Pane = None
        self._Revealed = None

    def _Group_Commands(self):
        return [
            ("Split editor right","Independent tabs",lambda:self._Add_Group(Side="Right")),
            ("Split editor below","Independent tabs",lambda:self._Add_Group(Side="Bottom")),
            ("Split editor left","Independent tabs",lambda:self._Add_Group(Side="Left")),
            ("Split editor above","Independent tabs",lambda:self._Add_Group(Side="Top")),
            ("New design group","Choose a screen in the new tab strip",lambda:self._Add_Group("Design")),
            ("New code group","Choose a file in the new tab strip",lambda:self._Add_Group("Code")),
            ("Detach editor","New window for this document",lambda:self._Add_Group(Floating=True)),
            ("Detach design","New window for this screen",lambda:self._Add_Group("Design",Floating=True)),
            ("Detach code","New window for this file",lambda:self._Add_Group("Code",Floating=True)),
            ("Device previews","Desktop, tablet and phone",self._Device_Groups),
            ("Editor groups","Move, pin, maximize or close",self._Group_List),
            ("Workspace presets","Save, restore and reset layouts",self._Presets),
            ("Dock panels","Move a tool to another group or window",self._Tool_Menu),
            ("Close extra views","Keep every edit in the project",self._Close_Groups),
        ]

    def _Prune_Groups(self):
        Removed = [Group for Group in self._Groups if not Group._Tab()]
        for Group in Removed:
            Group._Unmount()
            self._Groups.remove(Group)
            if self._Maximized_Group is Group:
                self._Maximized_Group = None
        if Removed:
            self._Reflow()

    def _Activate_History(self, History):
        for Index in range(len(self._Projects)):
            if self._Project(Index)._History is History:
                if not self._Activate_Project(Index):
                    raise ValueError("Apply your pending edits before switching.")
                return
        raise ValueError("This project is no longer open.")

    def _Broadcast(self, History, Source=None, Design=False):
        if self._Broadcasting or not self._Groups:
            return
        self._Broadcasting = True
        try:
            if History is self._History and Source is not self:
                if self._Code:
                    Sources = Project_Sources(self._Document)
                    if self._Active_File not in Sources:
                        self._Load_File("main.py")
                    else:
                        Text = Sources[self._Active_File]["code"]
                        if Text!=self._Code.Get():
                            Start,End = self._Code._Editor.GetSelection()
                            self._Code.Set(Text)
                            self._Code._Editor.SetSelection(min(Start,len(Text)),min(End,len(Text)))
                if Design:
                    self._Refresh()
            for Group in self._Groups:
                if Group is not Source and Group._History is History:
                    Group._Receive()
                if Group._Peer and Group._Peer is not Source and Group._Peer._History is History:
                    Group._Peer._Receive()
            self._Top.Redraw()
        finally:
            self._Broadcasting = False

    def _Add_Group(self, Kind=None, Name="", Side=None, Floating=False, Device=None, Build=True):
        if Build and not self._Apply():
            return
        Kind = Kind or ("Code" if self._Coding else "Design")
        Name = Name or (self._Active_File if Kind=="Code" else self._Page["id"])
        Group = Document_Group(self,Kind,Name,Device)
        self._Groups.append(Group)
        Group._Floating = Floating
        self._Group_Side = Side or self._Group_Side
        self._Maximized_Group = None
        if Build:
            self._Reflow()
        return Group

    def _Device_Groups(self):
        if not self._Apply():
            return
        for Size in ((1366,768),(768,1024),(390,844)):
            self._Add_Group("Design",Device=Size,Build=False)
        self._Group_Side = "Right"
        self._Reflow()

    def _Close_Groups(self, Build=True):
        for Group in self._Groups:
            Group._Unmount()
        self._Groups.clear()
        self._Maximized_Group = None
        if Build:
            self._Reflow()

    def _Group_List(self):
        Rows = [(Group._Document["title"]+"   /   "+Group._Kind,
                 Group._Name if Group._Kind=="Code" else Group._Page["name"],lambda G=Group:self._Group_Options(G))
                for Group in self._Groups]
        Tabs = [("Create",self._Group_Commands()[:7])]
        if Rows:
            Tabs.insert(0,("Open groups",Rows))
        self._Menu("Editor groups",Tabs[0][1],"","Cards",None,Tabs)

    def _Inspect_Group(self, Group):
        self._Activate_History(Group._History)
        if Group._Kind=="Design":
            self._Switch(Group._Screen_Index)
            self._Set_Selection(Group._Selected[:])
        elif Group._Kind=="Code":
            self._Open_Code()
            self._Choose_File(Group._Name)

    def _Group_Options(self, Group):
        Rows = []
        if Group._Kind in ("Design","Code"):
            Rows.append(("Show in primary editor","Use Properties and Events",lambda:self._Inspect_Group(Group)))
        else:
            Rows.append(("Auto-hide","Show from the status bar",lambda:self._Move_Group(Group,"Hide")))
        for Action in ("Right","Left","Bottom","Top","Float","Dock","Max","Pin","Close"):
            Rows.append((Action,"Editor group",lambda A=Action:self._Move_Group(Group,A)))
        if Group._Kind=="Design":
            Rows.extend([("Fit","Reset zoom",lambda:Group._Zoom_By(0)),("Zoom to selection","",Group._Zoom_Selection)])
            Rows.extend(Group._Arrangement_Actions())
        self._Menu("Group   /   "+Group._Kind,Rows,"","Cards")

    def _Move_Group(self, Group, Action):
        if Group not in self._Groups:
            return
        if Action=="Options":
            return self._Group_Options(Group)
        if Action=="Pin":
            if Group._Frame.Pin(not Group._Pinned):
                Group._Pinned = not Group._Pinned
                Group._Header.Redraw()
            else:
                self._Log("Always on top requires a detached native window.")
            return
        Group._Auto_Hide = Action=="Hide"
        Was_Maximized = self._Maximized_Group is Group
        self._Maximized_Group = None
        Group._Unmount()
        if Action=="Close":
            self._Groups.remove(Group)
        else:
            Group._Floating = Action=="Float"
            if Action=="Max" and not Was_Maximized:
                self._Maximized_Group = Group
            if Action in ("Right","Left","Bottom","Top"):
                self._Group_Side = Action
                self._Groups.remove(Group)
                self._Groups.insert(0,Group)
        self._Reflow()

    def _Receive_Tab(self, Source, X, Y, Kind, Name):
        if self._Backend!="TK":
            return False
        History = Source._History if Source else self._History
        for Window in reversed(self._Groups):
            if Window._History is not History or not Window._Floating or Window._Kind not in ("Code","Design"):
                continue
            for Target in (Window._Peer,Window):
                if not Target or Target is Source or not Target._Surface or Target._Device:
                    continue
                Point = Target._Surface._Widget.ScreenToClient((X,Y))
                if 0<=Point.x<Target._Width and 0<=Point.y<Target._Height:
                    Target._Open_Tab(Kind,Name)
                    return True
        return False

    def _Drop_Group(self, Group, X, Y):
        Point = self._Host._Widget.ScreenToClient((X,Y))
        if Group and Group._Floating:
            return self._Move_Group(Group,"Dock")
        if not (0<=Point.x<self._Width and 0<=Point.y<self._Height):
            Action = "Float"
        else:
            Distances = {"Left":Point.x,"Right":self._Width-Point.x,"Top":Point.y,"Bottom":self._Height-Point.y}
            Action = min(Distances,key=Distances.get)
        if Group:
            self._Move_Group(Group,Action)
        return Action

    def _File_Drag(self, Mode, Event, Name):
        if Mode=="start":
            self._File_Start = Event.x_root,Event.y_root
        elif Mode=="end":
            if abs(Event.y_root-self._File_Start[1])<20:
                self._Choose_File(Name)
            else:
                if self._Receive_Tab(None,Event.x_root,Event.y_root,"Code",Name):
                    return
                Side = self._Drop_Group(None,Event.x_root,Event.y_root)
                self._Add_Group("Code",Name,None if Side=="Float" else Side,Side=="Float")

    def _Reserve_Groups(self):
        self._Docked = [Group for Group in self._Groups if not Group._Floating and not Group._Auto_Hide]
        if not self._Docked:
            return
        Width,Height = self._Canvas_Width,self._Canvas_Height
        X,Y = self._Canvas_X,94
        Vertical = self._Group_Side in ("Top","Bottom")
        if self._Maximized_Group in self._Docked:
            self._Docked = [self._Maximized_Group]
        elif Vertical:
            Height = round((Height-6)*self._Group_Ratio/100)
            self._Canvas_Height -= Height+6
            if self._Group_Side=="Top":
                self._Main_Offset = Height+6
            else:
                Y += self._Canvas_Height+6
        else:
            Width = round((Width-6)*self._Group_Ratio/100)
            self._Canvas_Width -= Width+6
            if self._Group_Side=="Left":
                self._Canvas_X += Width+6
            else:
                X += self._Canvas_Width+6
        self._Group_Rect = X,Y,Width,Height

    def _Mount_Groups(self):
        if self._Docked:
            X,Y,Width,Height = self._Group_Rect
            self._Group_Pane = UI.Workspace(self._Host,Left=X,Top=Y,Width=Width,Height=Height,
                                           Background=self._Theme.Surface(Stroke)).Create()
            for Group in self._Docked:
                Group._Mount(self._Group_Pane)
            Columns = 1 if len(self._Docked)<2 or Width<540 else 2
            self._Group_Pane.Tile([Group._Frame for Group in self._Docked],Columns)
            for Group in self._Docked:
                Group._Build()
            if not self._Maximized_Group:
                self._Group_Divider(X,Y,Width,Height)
        for Group in self._Groups:
            if Group._Floating and not Group._Frame:
                Group._Mount()
            elif Group._Floating and Group._Kind in ("Properties","Events"):
                self._Inspector = Group._Tool
        self._Revealed = None
        Hidden = [Group for Group in self._Groups if Group._Auto_Hide]
        if Hidden:
            Width = min(self._Width-180,113*len(Hidden))
            def _Draw(View):
                Step = Width//len(Hidden)
                for Index,Group in enumerate(Hidden):
                    View.Button(Index*Step,0,Step-1,25,Group._Kind,lambda G=Group:self._Reveal(G),Tint,Violet,True,Size=12)
            self._Rail = Panel(self._Host,self._Width-Width,self._Height-25,Width,25,_Draw)

    def _Reveal(self, Group):
        if self._Revealed:
            self._Revealed._Unmount()
        self._Revealed = Group
        Group._Mount(self._Host)
        Width, Height = min(500,self._Width-28),min(490,self._Height-100)
        Group._Frame.Config(Left=self._Width-Width,Top=self._Height-26-Height,Width=Width,Height=Height)
        Group._Build()
        Frame = Group._Frame
        def _Check():
            if self._Revealed is not Group or Group._Frame is not Frame or not Frame._Widget:
                return
            Point = Frame._Widget.ScreenToClient(Toolkit.GetMousePosition())
            if not self._Dialog and not (-8<=Point.x<=Width and -8<=Point.y<=Height+26):
                Group._Unmount()
                self._Revealed = None
                self._Reflow()
            else:
                self._Root.After(450,_Check)
        self._Root.After(900,_Check)

    def _Group_Divider(self, X,Y,Width,Height,Existing=None):
        Vertical = self._Group_Side in ("Top","Bottom")
        Size = Height if Vertical else Width
        Total = Size+(self._Canvas_Height if Vertical else self._Canvas_Width)
        if Vertical:
            Y = Y+Height if self._Group_Side=="Top" else Y-6
            Height = 6
        else:
            X = X+Width if self._Group_Side=="Left" else X-6
            Width = 6
        if Existing:
            Existing._Split = Size
            Existing._Preview_Limits = round(Total*.3),round(Total*.7)
            Existing._Available = Total
            Place_Box(Existing,X,Y,Width,Height)
            return
        Divider = self._Group_Bar = UI.Splitter(self._Host,Left=X,Top=Y,Width=Width,Height=Height,Split=Size,Minimum=1,
                  Divider_Only=True,Orientation="Vertical" if Vertical else "Horizontal",
                  Reverse=self._Group_Side in ("Right","Bottom"),**self._Theme.Workbench_Colors()).Create()
        Divider._Available = Total
        def _Changed(Event):
            self._Group_Ratio = min(70,max(30,round(Event.value*100/Divider._Available)))
            self._Root.After(1,lambda:self._Reflow(Resize=True))
        self._Track_Divider(Divider,round(Total*.3),round(Total*.7))
        Divider.Bind(On_Change=_Changed)
