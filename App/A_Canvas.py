"""Designer canvas commands and event handlers."""

from copy import deepcopy
import UI

from App.A_Panel import (
    Create_Frame, Panel, White,
    Violet,
)
from Lib.L_Project import (
    Container_Kinds, Set_Pane, Create_Screen,
    Create_Widget,
    Geometry_Keys,
    Unique_Name,
)
from Lib.L_Runtime import Layout_Geometry, Render_Screen
from UI.X_Regions import Containers as Pane_Containers, Regions
from Lib.L_Transfer import Transfer
from Lib.L_Deletion import Deletion
from UI.X_Platform import Toolkit

from App.A_Geometry import Design_Shape, Place_Box, Place_Items
from App.A_View import View_Mixin
from App.A_Selection import Selection_Mixin

class Canvas_Mixin(Selection_Mixin, View_Mixin):
    def _Refresh(self, Geometry=False):
        self._Sync_Title()
        if self._Console_Project is not self._Shell_Owner:
            self._Mount_Console()
        self._Screen_Index = min(self._Screen_Index, len(self._Document["screens"]) - 1)
        Names = {Node["id"] for Node in self._Page["nodes"]}
        self._Selected = [Key_Name for Key_Name in self._Selected if Key_Name in Names]
        if not self._Coding or self._Code_Host:
            self._Design()
        self._Sync_Screen_Tabs()
        if Geometry:
            self._Update_Coordinates()
        else:
            self._Rebuild_Fields()
        for View in (self._Top, self._Tree, self._Tabs, self._Toolbar, self._Status, self._Output):
            View.Redraw()
        self._Broadcast(self._History,self,True)
        self._Refresh_Tools()
        if getattr(self,"_Live_Properties",False) and getattr(self,"_Running_Tab",None)==self._Recovery:
            self._Guard(lambda:self._Runner.Update_Properties(self._Document))

    def _Design(self):
        self._Cancel_Box()
        if getattr(self,"_Empty_View",None):
            self._Empty_View.Delete()
            self._Empty_View = None
        if self._Page["id"] in getattr(self,"_Closed_Screens",set()):
            return self._Empty_Design()
        Page = self._Displayed_Page()
        Shape = Design_Shape(Page,self._Path)
        Previous_Scale = getattr(self,"_Scale",None)
        Properties = Page["props"]
        Stage_Width, Stage_Height = self._Stage._Canvas_Width, self._Stage._Canvas_Height
        self._Scale = (
            max(0.04, min(1, (Stage_Width - 54) / Properties["Width"], (Stage_Height - 84) / Properties["Height"]))
            * self._Zoom
        )
        Width, Height = [max(1, round(Properties[Key_Name] * self._Scale)) for Key_Name in ("Width", "Height")]
        X, Y = (Stage_Width - Width) // 2 + self._Pan_X, (Stage_Height - Height) // 2 + 8 + self._Pan_Y
        self._Bounds = X, Y, Width, Height
        self._Stage.Redraw()
        if self._Board:
            self._Clear_Guides()
            if self._Board._Main is self._Stage and Shape==self._Rendered_Shape:
                Place_Box(self._Board,*self._Bounds)
                Place_Items(self._Items,Page,self._Scale,Previous_Scale!=self._Scale)
                self._Outline()
                return
            self._Board.Delete()
        self._Rendered_Shape = Shape
        self._Board = Create_Frame(self._Stage, X, Y, Width, Height, Properties["Background"])
        self._Board.Bind(On_Key=self._Key_Press,On_Click=self._Box_Start,
                         On_Drag=self._Box_Move,On_Release=self._Box_End,
                         On_Right_Click=lambda Event:self._Context_Actions("",Event))
        self._Items = Render_Screen(
            Page, self._Board, self._Scale, True, self._Path.parent if self._Path else self._Folder
        )
        self._Handles = []
        self._Handle_Keys = []
        for Name, Item in self._Items.items():
            for Frame in getattr(Item,"_Panes",{}).values():
                Frame.Bind(On_Key=self._Key_Press,On_Click=lambda Event,Key=Name:self._Body_Click(Event,Key),
                           On_Right_Click=lambda Event,Key=Name:self._Context_Actions(Key,Event))
            Item.Bind(
                On_Key=self._Key_Press,
                On_Click=lambda Input_Event, Key_Name=Name: self._Surface_Press(Input_Event, Key_Name),
                On_Right_Click=lambda Event, Key=Name: self._Context_Actions(Key,Event),
            )
        self._Bind_Canvas_Wheel(self._Board._Widget)
        self._Outline()

    def _Surface_Press(self, Event, Key):
        Item = self._Items[Key]
        if isinstance(Item,(UI.Tabs,UI.Accordion)):
            Hit = Item._Hit(Event)
            Page = Hit[1] if isinstance(Hit,tuple) else Hit
            if Page and Page!=Item.Get():
                self._Select(Key)
                self._Change_Design(lambda:self._Node["props"].update(Active=Page))
                return
        self._Body_Click(Event,Key)

    def _Body_Click(self, Event, Key):
        if self._Box_Inside(Event,Key):
            return
        self._Stage._Widget.SetFocus()
        self._Select(Key,Event.event.ControlDown() or Event.event.ShiftDown())

    def _Context_Actions(self, Key, Event):
        if Key not in self._Selected:
            self._Select(Key)
        Owner = getattr(self,"_Owner",self)
        Available = bool(self._Selected) and not self._Device and not self._Locked.intersection(self._Selected)
        def _Templates():
            if Owner is not self:
                Owner._Inspect_Group(self)
            Owner._Browse_Templates()
        def _Capture():
            if Owner is not self:
                Owner._Inspect_Group(self)
            Owner._Capture_Template()
        Actions = {"Undo       Ctrl+Z":self._Step if self._History._Past else None,
                   "Redo       Ctrl+Y":(lambda:self._Step(True)) if self._History._Future else None,
                   "S1":None,"Cut          Ctrl+X":self._Cut if Available else None,
                   "Copy       Ctrl+C":self._Copy if self._Selected else None,
                   "Paste      Ctrl+V":self._Paste if Owner._Clipboard and not self._Device else None,
                   "Duplicate   Ctrl+D":self._Duplicate if Available else None,
                   "Delete        Del":self._Delete if Available else None,"S2":None,
                   "Templates":{"Browse templates":_Templates,"Manage templates":Owner._Template_Menu,
                   "Save frame as template":_Capture if len(self._Selected)==1 and self._Node.get("kind")=="Frame" else None}}
        if Available:
            def _Inspect(Action):
                if Owner is not self:
                    Owner._Inspect_Group(self)
                Action()
            if len(self._Selected)==1:
                Actions["Go to widget code"] = lambda:_Inspect(Owner._Widget_Code)
            Actions["Find code references"] = lambda:_Inspect(Owner._Selected_References)
            Actions["Bound handlers"] = lambda:_Inspect(Owner._Widget_Handlers)
        Owner._Popup_Menu(Event,Actions,self._Board)

    def _Outline_Parts(self, Layout=None):
        Boxes, Origins, Hidden = Layout or Layout_Geometry(self._Displayed_Page())
        Visible = [Key for Key in self._Selected if Key in Boxes and Key not in Hidden]
        if not Visible:
            return
        Rectangles = {Key:tuple(round(Value*self._Scale) for Value in Boxes[Key]) for Key in Visible}
        for Key,(X,Y,Width,Height) in Rectangles.items():
            Color = Violet if Key==Visible[-1] else "#16879C"
            for Edge in ((X-2,Y-2,Width+4,2),(X-2,Y+Height,Width+4,2),(X-2,Y,2,Height),(X+Width,Y,2,Height)):
                yield Key,"Border",Edge,Color
            for Across, Down in ((0,0),(1,0),(0,1),(1,1)):
                yield Key,(Across,Down),(X+Width*Across-5,Y+Height*Down-5,10,10),Color
        Left = min(Box[0] for Box in Rectangles.values())
        Right = max(Box[0]+Box[2] for Box in Rectangles.values())
        Top = min(Box[1] for Box in Rectangles.values())
        Bottom = max(Box[1]+Box[3] for Box in Rectangles.values())
        if len(Visible)>1:
            for Edge in ((Left-4,Top-4,Right-Left+8,1),(Left-4,Bottom+3,Right-Left+8,1),
                         (Left-4,Top-4,1,Bottom-Top+8),(Right+3,Top-4,1,Bottom-Top+8)):
                yield Visible[-1],"Border",Edge,Violet
        # Keep the grip inside the viewport even on a full-size container.
        Board_X,Board_Y,Width,Height = self._Bounds
        X = max(0,-Board_X,min((Left+Right)//2-12,Width-24,self._Stage._Canvas_Width-Board_X-24))
        Start = max(0,-Board_Y)
        Y = Top-24 if Top-24>=Start else Top+6
        Y = max(Start,min(Y,Height-20,self._Stage._Canvas_Height-Board_Y-20))
        yield Visible[-1],None,(X,Y,24,20),Violet

    def _Outline(self):
        if not self._Board:
            return
        Parts = list(self._Outline_Parts())
        Keys = [(Key,Corner,Color) for Key,Corner,Box,Color in Parts]
        if Keys==self._Handle_Keys:
            self._Follow_Selection(Parts)
            return
        for Handle in self._Handles:
            Handle.Delete()
        self._Handles = []
        self._Handle_Keys = Keys
        self._Board._Designer_Theme = self._Theme
        for Key,Corner,Box,Color in Parts:
            if Corner is None:
                Handle = Panel(self._Board,*Box,lambda View:View.Icon(4,2,"Move",White),Color)
            else:
                Handle = Create_Frame(self._Board,*Box,Color)
            Handle.Bind(On_Right_Click=lambda Event,Name=Key:self._Context_Actions(Name,Event))
            if Corner!="Border":
                Handle.Bind(On_Click=lambda Event,Name=Key,Point=Corner:self._Press(Event,Name,Point),
                            On_Drag=self._Move,On_Release=self._Release,On_Key=self._Key_Press)
                # TK replaces the second press with a double-click when a grip is reused.
                if self._Backend=="TK":
                    Handle.Bind(On_Double_Click=lambda Event,Name=Key,Point=Corner:self._Press(Event,Name,Point))
            self._Handles.append(Handle)
            self._Bind_Canvas_Wheel(Handle._Widget)

    def _Follow_Selection(self, Parts):
        # The active handle owns mouse capture. Keep it alive until release.
        for Handle,(Key,Corner,Box,Color) in zip(self._Handles,Parts):
            Place_Box(Handle,*Box)

    def _Select(self, Name, Multi=False):
        if self._Coding and not self._Code_Host:
            self._Switch(self._Screen_Index)
        if Multi:
            from App.A_Arrange import Scope
            Scopes = {Item["id"]:Scope(Item) for Item in self._Page["nodes"]}
            self._Selected = [Key for Key in self._Selected if Scopes.get(Key)==Scopes.get(Name)]
            if Name in self._Selected:
                self._Selected.remove(Name)
            else:
                self._Selected.append(Name)
        else:
            self._Selected = [Name] if Name else []
        self._Set_Selection(self._Selected)

    def _Press(self, Input_Event, Name, Corner=None):
        if Name not in self._Selected or self._Locked.intersection(self._Selected) or self._Device:
            return
        if self._Gesture:
            self._End_Capture()
        Sender = getattr(Input_Event.sender, "_Widget", None) or Input_Event.sender
        self._Stage._Widget.SetFocus()
        Sender.CaptureMouse()
        self._Last_Delta = None
        self._Initial_Layout = Layout_Geometry(self._Page)
        self._Gesture = (Sender, Input_Event.x_root, Input_Event.y_root, deepcopy(self._Document), Name, Corner)

    def _Key_Press(self, Input_Event):
        if self._Dialog or self._Coding and not self._Code_Host:
            return
        Key = Input_Event.event.GetKeyCode()
        if Key == getattr(Toolkit, "WXK_F1", 340):
            self._Context_Help()
            return
        if Key==Toolkit.WXK_ESCAPE:
            if getattr(self,"_Marquee",None):
                self._Cancel_Box()
            elif self._Gesture:
                Before = self._Gesture[3]
                self._End_Capture()
                self._History._Document = Before
                self._Refresh(Geometry=True)
            else:
                self._Set_Selection([])
            return
        if Input_Event.event.ControlDown():
            Function = {
                65: self._Select_Siblings,
                48: lambda:self._Zoom_By(0),
                83: self._Save,
                90: self._Step,
                89: lambda: self._Step(True),
                88: self._Cut,
                67: self._Copy,
                86: self._Paste,
                68: self._Duplicate,
            }.get(Key)
            if Function:
                self._Root.After(1, Function)
            return
        if Key == Toolkit.WXK_DELETE and self._Selected:
            self._Root.After(1, self._Delete)
        Step = 10 if Input_Event.event.ShiftDown() else 1
        Direction = {
            Toolkit.WXK_LEFT: ("Left", -Step),
            Toolkit.WXK_RIGHT: ("Left", Step),
            Toolkit.WXK_UP: ("Top", -Step),
            Toolkit.WXK_DOWN: ("Top", Step),
        }.get(Key)
        if Direction and self._Selected and not self._Device:
            Property, Delta = Direction
            if self._Locked.intersection(self._Selected):
                return self._Log("Unlock the selection to move it.")
            Before = deepcopy(self._Document)
            Boxes,Origins,Hidden = Layout_Geometry(self._Page)
            Nodes = self._Moving_Roots(self._Page,Hidden)
            Axis = 0 if Property=="Left" else 1
            Delta = self._Limit_Shift(Nodes,Boxes,Origins,Axis,Delta)
            for Key in Nodes:
                Props = Nodes[Key]["props"]
                Props.update(Left=Boxes[Key][0]-Origins[Key][0],Top=Boxes[Key][1]-Origins[Key][1],Mode="Place")
                Props[Property] += Delta
            self._History.Commit(Before)
            self._Refresh(Geometry=True)
            self._Stage._Widget.SetFocus()

    def _Moving_Roots(self, Page, Hidden):
        Nodes = {Node["id"]:Node for Node in Page["nodes"]}
        Moving = {}
        for Key in self._Selected:
            if Key not in Nodes or Key in Hidden:
                continue
            Parent = Nodes[Key]["parent_id"]
            while Parent and Parent not in self._Selected:
                Parent = Nodes[Parent]["parent_id"]
            if not Parent:
                Moving[Key] = Nodes[Key]
        return Moving

    def _Limit_Shift(self, Nodes, Boxes, Origins, Axis, Delta):
        # One shared translation keeps the selected controls spaced at a boundary.
        for Key in Nodes:
            Start = Boxes[Key][Axis]-Origins[Key][Axis]
            Room = Origins[Key][Axis+2]-Boxes[Key][Axis+2]-Start
            Delta = min(max(0,Room),max(min(0,-Start),Delta))
        return Delta

    def _Move(self, Input_Event):
        if getattr(self,"_Marquee",None):
            return self._Box_Move(Input_Event)
        if not self._Gesture:
            return
        Sender, X, Y, Before, Name, Corner = self._Gesture
        Delta_X, Delta_Y = (
            round((Input_Event.x_root - X) / self._Scale),
            round((Input_Event.y_root - Y) / self._Scale),
        )
        if self._Snap:
            Delta_X, Delta_Y = round(Delta_X / 4) * 4, round(Delta_Y / 4) * 4
        if self._Last_Delta==(Delta_X,Delta_Y):
            return
        self._Last_Delta = Delta_X,Delta_Y
        Old = Before["screens"][self._Screen_Index]
        Boxes, Origins, Hidden = self._Initial_Layout
        Moving = self._Moving_Roots(Old,Hidden)
        if not Corner:
            Delta_X = self._Limit_Shift(Moving,Boxes,Origins,0,Delta_X)
            Delta_Y = self._Limit_Shift(Moving,Boxes,Origins,1,Delta_Y)
        for Node, Original in zip(self._Page["nodes"], Old["nodes"]):
            Key_Name = Node["id"]
            if (not Corner and Key_Name not in Moving) or (Corner and Key_Name != Name):
                continue
            Properties = Node["props"]
            Box_Left, Box_Top, Width, Height = [Original["props"][Key] for Key in Geometry_Keys]
            Parent = Node["parent_id"]
            Parent_Width, Parent_Height = (
                Origins[Key_Name][2:]
            )
            if Original["props"]["Mode"]=="Flow":
                Parent_X,Parent_Y = Origins[Key_Name][:2]
                Box_Left,Box_Top = Boxes[Key_Name][0]-Parent_X,Boxes[Key_Name][1]-Parent_Y
            if Corner:
                if Corner[0]:
                    Width = max(6, min(Parent_Width - Box_Left, Width + Delta_X))
                else:
                    Right = Box_Left + Width
                    Box_Left = max(0, min(Right - 6, Box_Left + Delta_X))
                    Width = Right - Box_Left
                if Corner[1]:
                    Height = max(6, min(Parent_Height - Box_Top, Height + Delta_Y))
                else:
                    Bottom = Box_Top + Height
                    Box_Top = max(0, min(Bottom - 6, Box_Top + Delta_Y))
                    Height = Bottom - Box_Top
            elif Parent not in self._Selected:
                Box_Left = max(0, min(Parent_Width - Width, Box_Left + Delta_X))
                Box_Top = max(0, min(Parent_Height - Height, Box_Top + Delta_Y))
            Properties.update(Left=Box_Left, Top=Box_Top, Width=Width, Height=Height, Mode="Place")
        # Converting a flow item to absolute placement also moves its following siblings.
        Layout = Place_Items(self._Items,self._Displayed_Page(),self._Scale)
        self._Follow_Selection(self._Outline_Parts(Layout))
        self._Align_Guides(Name,Layout[0])
        self._Status.Redraw()

    def _End_Capture(self):
        self._Clear_Guides()
        Sender = self._Gesture[0]
        if Sender.HasCapture():
            Sender.ReleaseMouse()
        self._Gesture = self._Initial_Layout = None

    def _Release(self, Input_Event):
        if getattr(self,"_Marquee",None):
            return self._Box_End(Input_Event)
        if self._Gesture:
            # The last queued motion can be coalesced with release on a fast drag.
            Before = self._Gesture[3]
            if (Input_Event.x_root,Input_Event.y_root)!=self._Gesture[1:3] or Before!=self._Document:
                self._Move(Input_Event)
            self._End_Capture()
            if Before != self._Document:
                self._History.Commit(Before)
                self._Refresh(Geometry=True)

    def _Pan_Start(self, Input_Event):
        self._Pan = (Input_Event.x_root, Input_Event.y_root, self._Pan_X, self._Pan_Y)
        self._Stage._Widget.CaptureMouse()

    def _Pan_Move(self, Input_Event):
        if getattr(self, "_Pan", None):
            X, Y, Parent_X, Parent_Y = self._Pan
            self._Pan_X, self._Pan_Y = Parent_X + Input_Event.x_root - X, Parent_Y + Input_Event.y_root - Y
            Width, Height = self._Bounds[2:]
            Left, Top = (
                (self._Stage._Canvas_Width - Width) // 2 + self._Pan_X,
                (self._Stage._Canvas_Height - Height) // 2 + 8 + self._Pan_Y,
            )
            Place_Box(self._Board,Left,Top,Width,Height)
            self._Bounds = Left, Top, Width, Height
            self._Stage.Redraw()

    def _Pan_End(self, Input_Event):
        if getattr(self, "_Pan", None):
            self._Stage._Widget.ReleaseMouse()
            self._Pan = None

    def _Palette_Drag(self, Mode, Input_Event, Kind):
        if Mode!="start":
            return
        Source = Input_Event.event.GetEventObject()
        View = getattr(Source,"_Palette_View",self._Palette)
        if not self._Board or self._Coding and not self._Code_Host:
            if not self._Apply():
                return
            self._Switch(self._Screen_Index)
        if not self._Board:
            return
        if isinstance(Kind,tuple):
            from Lib.L_Template_Library import Require_Panel
            Document,File = self._Template_Source(Kind[0])
            Props = Require_Panel(Document)["props"]
            Label = Kind[0].lstrip("@").replace("_"," ")
        else:
            Props = Create_Widget(Kind,"Preview",0,0)["props"]
            Label = Kind.replace("_"," ")
        Width = max(12,round(Props["Width"]*self._Scale))
        Height = max(10,round(Props["Height"]*self._Scale))
        def _Paint(View):
            View.Draw_Box(0,0,Width,Height,"#EFEEFF",4,Violet)
            View.Draw_Box(1,1,Width-2,Height-2,"#EFEEFF",4,Violet)
            if Height>=16:
                View.Text(Width//2,Height//2,Label,Violet,12,True,"mm",Width-6)
        Board = self._Board
        def _Drop(Event):
            self._Ghost_Source = None
            Data = Event.args
            if Data["Status"]=="Cancel" or self._Board is not Board:
                return
            if not Data["Moved"] and abs(Data["Delta_X"])+abs(Data["Delta_Y"])<6:
                self._Insert(Kind)
            elif Data["Drop_Match"]:
                self._Insert(Kind,round(Data["Drop_X"]/self._Scale),round(Data["Drop_Y"]/self._Scale))
        # Hand capture to GUI.Ghost. A release must never trigger a second insertion.
        View._Current = None
        Source.SetFocus()
        if Source.HasCapture():
            Source.ReleaseMouse()
        self._Ghost_Source = View
        View._Drag_Preview = Panel(self._Host,-Width,-Height,Width,Height,_Paint)
        if not self._Root.Ghost(Input_Event.event,View,_Drop,Board,Width=Width,Height=Height,Anchor="Center"):
            View._Drag_Preview.Delete()
            self._Ghost_Source = View._Drag_Preview = None
            self._Log("Could not start the drag preview.")

    def _Insert(self, Kind, X=None, Y=None):
        if Kind=="Scene" and not self._Scene_Available():
            return self._Manager()
        Before = deepcopy(self._Document)
        Parent, Pane = "", None
        Boxes, Origins, Hidden = Layout_Geometry(self._Page)
        Frames = {Node["id"]:Node for Node in self._Page["nodes"] if Node["kind"] in Container_Kinds and Node["id"] not in Hidden}
        if X is None:
            if self._Selected and self._Selected[-1] in Frames:
                Parent = self._Selected[-1]
        else:
            for Key in reversed(Frames):
                Box_Left, Box_Top, Width, Height = Boxes[Key]
                if Box_Left<=X<Box_Left+Width and Box_Top<=Y<Box_Top+Height:
                    Parent = Key
                    X,Y = X-Box_Left,Y-Box_Top
                    break
        Target = Frames.get(Parent)
        Parent_Width,Parent_Height = Boxes[Parent][2:] if Parent else (self._Page["props"]["Width"],self._Page["props"]["Height"])
        if Target and Target["kind"] in Pane_Containers:
            Areas, Visible, Headers = Regions(Target["kind"],Target["props"],Parent_Width,Parent_Height)
            Pane = next(Key for Key in Areas if Key in Visible)
            if X is not None:
                for Key,(A,B,W,H) in Areas.items():
                    if Key in Visible and A<=X<A+W and B<=Y<B+H:
                        Pane = Key
                        break
                X,Y = X-Areas[Pane][0],Y-Areas[Pane][1]
            Parent_Width,Parent_Height = Areas[Pane][2:]
        if isinstance(Kind,tuple):
            return self._Guard(lambda:self._Drop_Template(Kind,Parent,Pane,Parent_Width,Parent_Height,X,Y))
        Name = Unique_Name(Kind,self._History.Names(self._Page,Parent))
        Node = Create_Widget(Kind,Name,0,0,Parent=Target["name"] if Target else "")
        Node["parent_id"] = Parent
        Set_Pane(Node,Target,Pane)
        Properties = Node["props"]
        Width, Height = min(Parent_Width, Properties["Width"]), min(Parent_Height, Properties["Height"])
        if X is None:
            X, Y = (Parent_Width - Width) // 2, (Parent_Height - Height) // 2
            Taken = {(A["props"]["Left"], A["props"]["Top"]) for A in self._Page["nodes"] if A["parent_id"] == Parent}
            while (X, Y) in Taken and Y + Height + 12 < Parent_Height:
                Y += 12
        else:
            X, Y = X - Width // 2, Y - Height // 2
        if self._Snap:
            X, Y = round(X / 4) * 4, round(Y / 4) * 4
        Properties.update(
            Left=max(0, min(X, Parent_Width - Width)),
            Top=max(0, min(Y, Parent_Height - Height)),
            Width=Width,
            Height=Height,
        )
        self._Page["nodes"].append(Node)
        self._Selected = [Node["id"]]
        self._Layer_Scroll = self._Selection_Scroll()
        self._Events = False
        self._Finish(Before)

    def _Toggle_Snap(self):
        self._Snap = not self._Snap
        self._Toolbar.Redraw()

    def _Finish(self, Before):
        self._History.Commit(Before)
        self._Property_Scroll = 0
        self._Refresh()

    def _Step(self, Redo=False):
        self._Sync_Code()
        Before = self._Document
        Stack = self._History._Future if Redo else self._History._Past
        Changes = Stack[-1][0] if Stack and isinstance(Stack[-1],tuple) else {}
        if self._History.Step(Redo):
            self._Screen_Index = min(self._Screen_Index,len(self._Document["screens"])-1)
            if self._Code:
                if Changes:
                    self._Load_File(self._Active_File if self._Active_File in Changes else next(iter(Changes)))
                else:
                    self._Restore_File(Before)
            self._Refresh()

    def _Cut(self):
        if self._Selected and not self._Device and not self._Locked.intersection(self._Selected) and self._Copy():
            self._Delete(Cut=True)

    def _Copy(self):
        if not self._Selected:
            return False
        if not self._Apply():
            return False
        self._Clipboard = deepcopy(self._History.Branch(self._Page, self._Selected))
        self._Copied_From = self._Recovery
        self._Copied_Page = self._Screen_Index
        self._Copied_Document = deepcopy(self._Document)
        self._Copied_Folder = self._Path.parent if self._Path else self._Folder
        self._Log(f"Copied {len(self._Clipboard)} controls.")
        return True

    def _Paste(self, Duplicate=False):
        if not self._Clipboard:
            return self._Log("Copy a control first.")
        if not self._Apply():
            return
        if not self._Board and not self._Coding:
            self._Switch(self._Screen_Index)
        if self._Copied_From != self._Recovery:
            def _Transfer():
                Parent = self._Node["id"] if self._Node.get("kind") in Container_Kinds else ""
                Result = Transfer(self._Copied_Document, self._Copied_Page, [Item["id"] for Item in self._Clipboard],
                                  self._Copied_Folder, self._Document, self._Screen_Index,
                                  self._Path.parent if self._Path else self._Folder, Parent=Parent)
                self._Commit_Transfer(self._Project_Index, Result)
            return self._Guard(_Transfer)
        Before = deepcopy(self._Document)
        Destination = "" if not Duplicate and not self._Selected else None
        if not Duplicate and self._Node.get("kind") in Container_Kinds:
            if all(Item["id"] != self._Node["id"] for Item in self._Clipboard):
                Destination = self._Node["id"]
        Start = len(self._Page["nodes"])
        self._Selected = self._History.Paste(self._Page, self._Clipboard, Destination)
        from Lib.L_Template import Copy_Classes
        Added = [Item for Item in self._Page["nodes"][Start:] if not Item.get("component") and not Item.get("part")]
        # A cut leaves its class in the project. Reuse it on the first paste.
        Owned = {Item["template"]["file"] for Page in Before["screens"]+Before.get("components",[])
                 for Item in Page["nodes"] if "template" in Item}
        Copies = [Item for Item in Added if "template" in Item and Item["template"]["file"] in Owned]
        Moved = [Item for Item in Added if "template" in Item and Item["template"]["file"] not in Owned]
        if Copies:
            Copy_Classes(self._Copied_Document,self._Document,Copies)
        if Moved:
            Copy_Classes(self._Copied_Document,self._Document,Moved,Share=True)
        self._Layer_Scroll = self._Selection_Scroll()
        self._Finish(Before)

    def _Duplicate(self):
        if self._Copy():
            self._Paste(True)

    def _Delete(self, Cut=False):
        if self._Device or self._Locked.intersection(self._Selected):
            return
        if not self._Selected:
            return self._Log("Select a control to delete.")
        if not self._Apply():
            return
        Owner = getattr(self,"_Owner",self)
        Model,Screen,Selection = self._History,self._Page["id"],self._Selected[:]
        if Owner._History is Model:
            Owner._Sync_Code()
        Branch = Model.Branch(self._Page,Selection)
        if not Branch or any(Item["id"] in self._Locked for Item in Branch):
            return self._Log("Unlock the selected controls and their children before deleting.")
        Before = deepcopy(self._Document)
        Plan = Deletion(Before,Branch,Cut)
        def _Commit(Cleanup):
            if Owner._History is Model:
                Owner._Sync_Code()
            if (Model is not self._History or self._Document!=Before or Screen!=self._Page["id"] or
                    Selection!=self._Selected or self._Locked.intersection(Plan._Removed)):
                return self._Log("The selection or project changed. Review the deletion again.")
            Plan.Apply(self._Document,self._Page,Cleanup)
            Model.Commit(Before)
            self._Selected = []
            self._Events = False
            self._Property_Scroll = 0
            if Cleanup and self._Code and Plan._Changes:
                File = self._Active_File
                self._Load_File(self._Screen_File() if Plan._Changes.get(File,False) is None else File)
            self._Refresh()
            if Cleanup and Plan._Changes:
                self._Log("Cleaned up "+", ".join(Plan._Changes)+". Undo restores controls and code.")
        if not Plan._Review and not Plan._Warnings:
            return _Commit(True)
        from App.A_Deletion import Review_Deletion
        Label = Branch[0]["name"] if len(Branch)==1 else f"{len(Branch)} controls"
        Review_Deletion(self,Label,Cut,Plan,_Commit)

    def _Switch(self, I, Remember=True):
        self._Close_Dialog()
        if Remember:
            if not self._Apply():
                return
            self._Screen_Views[self._Page["id"]] = (self._Zoom, self._Pan_X, self._Pan_Y, self._Selected[:])
        self._Close_Code()
        self._Coding = False
        self._Screen_Index = I
        self._Closed_Screens.discard(self._Page["id"])
        self._Zoom, self._Pan_X, self._Pan_Y, Selection = self._Screen_Views.get(self._Page["id"], (1, 0, 0, []))
        self._Selected = Selection[:]
        self._Events = False
        self._Property_Scroll = 0
        self._Layer_Scroll = self._Selection_Scroll()
        self._Refresh()

    def _Add_Screen(self):
        if not self._Apply():
            return
        Before = deepcopy(self._Document)
        self._Document["screens"].append(Create_Screen(Unique_Name("Screen", self._History.Names())))
        self._History.Commit(Before)
        self._Navigate(len(self._Document["screens"]) - 1)
