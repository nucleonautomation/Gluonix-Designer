"""Workspace layouts and movable tool views."""

from copy import deepcopy
from App.A_Panel import Panel, Create_Entry
from App.A_Utility import Utility_Mixin
from App.A_Workbench import Panels

class Tools_Mixin(Utility_Mixin):
    def _Layout_Record(self):
        Items = []
        for Group in self._Groups:
            Window = getattr(Group._Frame,"_Window",None)
            Position = tuple(Window.GetPosition()) if Window else Group._Position
            Items.append(dict(peer=(Group._Peer._Kind,Group._Peer._Name) if Group._Peer else None,kind=Group._Kind,name=Group._Name,device=Group._Device,floating=Group._Floating,
                              hidden=Group._Auto_Hide,pinned=Group._Pinned,position=Position,size=Group._Window_Size,zoom=Group._Zoom,
                              pan=(Group._Pan_X,Group._Pan_Y),font=Group._Font_Size,
                              path=str(Group._Path) if Group._Tab() and Group._Path else ""))
        return dict(docks=deepcopy(self._Docks),split=self._Split_Code,coding=self._Coding,side=self._Group_Side,
                    ratio=self._Group_Ratio,items=Items)

    def _Restore_Layout(self, Layout):
        if not self._Apply():
            return
        self._Close_Groups(False)
        self._Docks = deepcopy(Layout.get("docks",{}))
        self._Split_Code = Layout.get("split",False)
        self._Coding = Layout.get("coding",False)
        self._Group_Side = Layout.get("side","Right")
        self._Group_Ratio = Layout.get("ratio",50)
        for Item in Layout.get("items",[]):
            Group = self._Add_Group(Item["kind"],Item.get("name",""),Floating=Item.get("floating",False),
                                    Device=Item.get("device"),Build=False)
            for Index in range(len(self._Projects)):
                Tab = self._Project(Index)
                if Tab._Path and str(Tab._Path)==Item.get("path"):
                    Group._History,Group._Hidden,Group._Locked = Tab._History,Tab._Hidden,Tab._Locked
            Group._Restore_Peer = Item.get("peer")
            Group._Window_Size = tuple(Item.get("size",(780,580)))
            Group._Position = Item.get("position")
            Group._Pinned = Item.get("pinned",False)
            Group._Auto_Hide = Item.get("hidden",False)
            Group._Zoom = Item.get("zoom",1)
            Group._Pan_X,Group._Pan_Y = Item.get("pan",(0,0))
            Group._Font_Size = Item.get("font",15)
        self._Reflow()

    def _Presets(self):
        Layouts = self._Preferences.setdefault("presets",{})
        def _Save(Name):
            if not Name.strip():
                raise ValueError("Enter a layout name.")
            Layouts[Name.strip()] = self._Layout_Record()
            self._Remember_Workspace()
            self._Close_Dialog()
            self._Log("Saved layout   /   "+Name.strip())
        Built_In = {"Designer":{},"Developer":dict(coding=True,docks=dict(left=0,right=0)),
                    "Split":dict(split=True,coding=True),"Debug":dict(coding=True,docks=dict(left=0,bottom=205)),
                    "Dual monitor":dict(items=[dict(kind="Code",floating=True)])}
        Rows = [("Save current layout","Private to this workspace",lambda:self._Ask("Save layout","My layout",_Save))]
        for Source,Label in ((Built_In,"Preset"),(Layouts,"Custom")):
            Rows.extend((Name,Label,lambda L=Layout:self._Restore_Layout(L)) for Name,Layout in Source.items())
        self._Menu("Workspace presets",Rows,"","Cards")

    def _Tool_Menu(self):
        Rows = []
        for Tool in ("Toolbox","Explorer","Properties","Events","Output",*Panels,"Terminal","Search","Help","Files"):
            for Action in ("Dock","Float"):
                Rows.append((Action+" "+Tool,"Workspace tools",lambda K=Tool,A=Action:self._Add_Group(K,Floating=A=="Float")))
        self._Menu("Panel placement",Rows,"Select a tool to open it in the chosen location.","Cards",None,
                   [("Dock",Rows[::2]),("Float",Rows[1::2])])

    def _Build_Tool(self, Group, Width, Height):
        Kind = Group._Kind
        Host = Group._Surface
        if Kind=="Toolbox":
            View = Panel(Host,0,34,Width,Height,self._Toolbox)
            Field = View._Filter = Create_Entry(View,12,40,Width-42,31,self._Search.Get(),"Search widgets")
            def _Filter(Event):
                self._Search.Set(Field.Get())
                self._Filter_Tools(Event)
                View.Redraw()
            Field.Bind(On_Change=_Filter)
            self._Build_Toolbox(View,Field)
        elif Kind=="Explorer":
            View = Panel(Host,0,34,Width,Height,self._Layers)
            self._Build_Explorer(View,Width)
        elif Kind in ("Properties","Events"):
            self._Events = Kind=="Events"
            self._Inspector = View = Panel(Host,0,34,Width,Height,self._Properties)
            self._Build_Properties(View)
            self._Rebuild_Fields()
        elif Kind in Panels:
            View = Panel(Host,0,34,Width,Height,lambda Target:self._Draw_List(Target,Kind,4))
            View.Bind(On_Mouse_Wheel=lambda Event:self._List_Wheel(View,Event.event))
        elif Kind=="Output":
            def _Draw(Panel_View):
                Current = self._Console_Tab
                self._Console_Tab = Kind
                try:
                    self._Console(Panel_View)
                finally:
                    self._Console_Tab = Current
            View = Panel(Host,0,34,Width,Height,_Draw)
        else:
            return self._Utility_Panel(Group,Width,Height)
        Group._Tool = View

    def _Refresh_Tools(self):
        for Group in self._Groups:
            Tool = getattr(Group,"_Tool",None)
            if Tool and Tool._Widget:
                Tool.Redraw()
