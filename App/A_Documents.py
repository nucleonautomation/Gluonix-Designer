"""Document navigation keeps open views separate from the project model."""

from copy import deepcopy
from App.A_Panel import Panel, White, Ink, Pale, Violet, Stroke, Muted, Tint
from App.A_Geometry import Place_Box
from Lib.L_Project import Project_Sources
from Lib.L_Transfer import Transfer

class Documents_Mixin:
    def _Screen_File(self, Page=None):
        return "Screens/"+(Page or self._Page)["name"]+".py"

    def _Visible_Screens(self):
        return [Page for Page in self._Document["screens"] if Page["id"] not in self._Closed_Screens]

    def _Sync_Screen_Tabs(self):
        Names = [Page["name"] for Page in self._Visible_Screens()]
        Active = self._Page["name"] if self._Page["name"] in Names else ""
        self._Screen_Tabs.Config(Choices=Names,Active=Active)
        self._Tabs.Redraw()

    def _Navigate(self, Index, Mode=None, Key=None):
        if not self._Apply():
            return
        Mode = Mode or ("Split" if self._Code_Host else "Code" if self._Coding else "Design")
        self._Switch(Index,Remember=True)
        if Key:
            self._Select(Key)
        if Mode!="Design":
            self._Active_File = self._Screen_File()
            self._Hidden_Files.discard(self._Active_File)
            self._Split_Code = Mode=="Split"
            self._Coding = True
            self._Reflow()
        elif self._Split_Code:
            self._Split_Code = False
            self._Reflow()

    def _Show_File(self, Name):
        Index = next((Index for Index,Page in enumerate(self._Document["screens"]) if self._Screen_File(Page)==Name),None)
        if Index is not None:
            return self._Navigate(Index,"Split" if self._Code_Host else "Code")
        if not self._Apply():
            return
        self._Close_Dialog()
        self._Open_Code()
        self._Load_File(Name)

    def _Screen_Action(self, Event):
        Screens = self._Document["screens"]
        Index = next(Index for Index,Page in enumerate(Screens) if Page["name"]==Event.value)
        Page = Screens[Index]
        if Event.action=="Drop":
            if self._Receive_Tab(None,Event.x_root,Event.y_root,"Design",Screens[Index]["id"]):
                return
            Side = self._Drop_Group(None,Event.x_root,Event.y_root)
            return self._Add_Group("Design",Page["id"],None if Side=="Float" else Side,Side=="Float")
        if Event.action=="Move":
            Target = Screens.index(self._Visible_Screens()[Event.index])
            self._Manage_Screen(Index,"Move",Target)
        elif Event.action=="Close":
            self._Close_Screen(Index)
        else:
            self._Navigate(Index)
        if self._Screen_Tabs._Widget:
            self._Sync_Screen_Tabs()

    def _Close_Screen(self, Index):
        if not self._Apply():
            return
        Page = self._Document["screens"][Index]
        self._Closed_Screens.add(Page["id"])
        if Index==self._Screen_Index:
            Open = self._Visible_Screens()
            if Open:
                Target = min(Open,key=lambda Item:abs(self._Document["screens"].index(Item)-Index))
                self._Navigate(self._Document["screens"].index(Target))
            else:
                self._Close_Code()
                self._Coding = self._Split_Code = False
                self._Refresh()
        self._Sync_Screen_Tabs()
        self._Tree.Redraw()

    def _Screen_Context(self, Event):
        Hit = self._Screen_Tabs._Hit(Event)
        if Hit and Hit[1]:
            Index = next(Index for Index,Page in enumerate(self._Document["screens"]) if Page["name"]==Hit[1])
            self._Screen_Menu(Event,Index)

    def _Screen_Menu(self, Event, Index):
        Page = self._Document["screens"][Index]
        Actions = {"Open Design":lambda:self._Navigate(Index,"Design"),"Open Code":lambda:self._Navigate(Index,"Code"),
                   "Open Split View":lambda:self._Navigate(Index,"Split"),"S1":None,
                   "Rename":lambda:self._Ask("Rename screen",Page["name"],lambda Name:self._Manage_Screen(Index,"Rename",Name.strip())),
                   "Duplicate Screen":lambda:self._Manage_Screen(Index,"Duplicate"),
                   "Set as Startup Screen":(lambda:self._Manage_Screen(Index,"Move",0)) if Index else None,
                   "S2":None,"Close Tab":(lambda:self._Close_Screen(Index)) if Page in self._Visible_Screens() else None,
                   "Delete Screen":(lambda:self._Confirm_Screen(Index)) if len(self._Document["screens"])>1 else None}
        self._Popup_Menu(Event,Actions)

    def _Confirm_Screen(self, Index):
        self._Close_Dialog()
        Name = self._Document["screens"][Index]["name"]
        def _Draw(View):
            View.Draw_Box(0,0,490,200,White,8,Stroke)
            View.Text(20,29,"Delete screen "+Name+"?",Ink,17,True,Limit=445)
            View.Text(20,66,"Removes its layout, widgets and screen Python file.",Ink)
            View.Text(20,95,"Check references in other files. Undo restores this screen.",Muted)
            View.Button(20,144,100,35,"Cancel",self._Close_Dialog,Pale)
            View.Button(310,144,156,35,"Delete Screen",lambda:self._Manage_Screen(Index,"Delete"),"#BC3C53",White,True)
        self._Dialog = Panel(self._Host,(self._Width-490)//2,(self._Height-200)//2,490,200,_Draw)

    def _Manage_Screen(self, Index, Action, Value=None):
        if not self._Apply():
            return
        Screens = self._Document["screens"]
        Current = self._Page
        Page = Screens[Index]
        File = self._Screen_File(Page)
        Before = deepcopy(self._Document)
        if Action=="Rename":
            self._History.Rename(Page,Value)
            if self._Active_File==File:
                self._Active_File = self._Screen_File(Page)
        elif Action=="Delete":
            if len(Screens)==1:
                return self._Log("Keep at least one screen.")
            Screens.remove(Page)
            if Current is Page:
                Current = Screens[min(Index,len(Screens)-1)]
        elif Action=="Move":
            Screens.insert(Value,Screens.pop(Index))
        elif Action=="Duplicate":
            Folder = self._Path.parent if self._Path else self._Folder
            Result,Position,Selected,Message = Transfer(self._Document,Index,[],Folder,self._Document,Index,Folder,Whole=True,Same_Project=True)
            self._History._Document = Result
            Screens = Result["screens"]
            Current = Screens[Position]
        self._History.Commit(Before)
        self._Close_Dialog()
        self._Screen_Index = Screens.index(Current)
        self._Closed_Screens.discard(Current["id"])
        if self._Code:
            self._Load_File(self._Screen_File() if self._Active_File not in Project_Sources(self._Document) or Action=="Duplicate" else self._Active_File)
        self._Prune_Groups()
        self._Refresh()

    def _Arrange_Tabs(self):
        Width = self._Canvas_Width
        Split = bool(self._Code_Host)
        Coding = bool(self._File_Tabs)
        self._Wide_Modes = Width>=530 if not Coding else Width>=830 and not Split
        self._Tab_Space = 298 if self._Wide_Modes else 151
        End = Width-self._Tab_Space
        # Split shares one row, with the two tab groups aligned to their panes.
        if Split:
            End = min(self._Code_Host._Left-self._Canvas_X,End-205)
        if not Coding or Split:
            self._Screen_Tabs.Show()
            Place_Box(self._Screen_Tabs,5,0,End-34,39)
        else:
            self._Screen_Tabs.Hide()
        if Coding:
            Left = End if Split else 0
            Place_Box(self._File_Tabs,Left,0,Width-self._Tab_Space-Left,39)
        self._Tabs.Redraw()

    def _Tab_Bar(self, View):
        Width = View._Canvas_Width
        X = Width-self._Tab_Space
        if not self._File_Tabs or self._Code_Host:
            Edge = self._File_Tabs._Left if self._File_Tabs else X
            View.Button(Edge-28,5,26,29,"+",self._Add_Screen,Pale,Violet,True,Size=18,Tip="New screen")
        if self._Wide_Modes:
            View.Button(X,5,64,29,"View  ▾",self._Layout_Tools,Pale,Violet,True,Size=12)
            X += 66
        Active = "Split" if self._Code_Host else "Code" if self._Coding else "Design"
        for Name in ("Design","Code","Split"):
            Size = 76 if self._Wide_Modes else 49
            View.Button(X,5,Size-1,29,Name,lambda Mode=Name:self._Navigate(self._Screen_Index,Mode),
                        Tint if Name==Active else None,Violet if Name==Active else Ink,True,
                        Size=12 if self._Wide_Modes else 11,Icon=Name if self._Wide_Modes else None,Tip=Name)
            X += Size

    def _Empty_Design(self):
        if self._Board:
            self._Board.Delete()
            self._Board = None
        self._Items,self._Selected,self._Handles = {},[],[]
        def _Draw(View):
            X,Y = View._Canvas_Width//2, View._Canvas_Height//2
            View.Text(X,Y-30,"Open a page in Explorer",Ink,16,True,"mm")
            View.Button(X-65,Y,130,34,"New screen",self._Add_Screen,Violet,White,True)
        self._Empty_View = Panel(self._Stage,0,0,self._Stage._Canvas_Width,self._Stage._Canvas_Height,_Draw,Pale)
