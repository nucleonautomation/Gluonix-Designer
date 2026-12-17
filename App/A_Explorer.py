"""Project hierarchy shared by the Inspector and detached Explorer panels."""

from time import monotonic
from App.A_Scrolling import Scroll_List
from App.A_Panel import Create_Entry, Ink, Muted, Pale, Tint, Violet
from Lib.L_Project import Project_Sources, Tree_Rows

class Explorer_Mixin:
    def _Build_Explorer(self, View, Width):
        Field = Create_Entry(View,9,35,Width-40,27,self._Explorer_Term,"Search project")
        View._Filter = Field
        def _Filter(Event=None):
            self._Explorer_Term = Field.Get()
            self._Layer_Scroll = 0
            View.Redraw()
            self._Tree.Redraw()
        Field.Bind(On_Change=_Filter)
        Rows = Scroll_List(self,View,"_Layer_Scroll",66,2,self._Explorer_Items)
        Rows.Bind_Wheel(Field._Frame,Field._Input)
        Rows.Bind(On_Right_Click=lambda Event:self._Explorer_Context(Rows,Event))
        def _Clear():
            Field.Set("")
            _Filter()
        Rows._Clear_Filter = View._Clear_Filter = _Clear

    def _Asset_Files(self):
        if not self._Path:
            return ()
        Folder = self._Path.parent
        Previous,When,Files = getattr(self,"_Asset_Cache",(None,0,()))
        # Mouse hover repaints the tree. Avoid a disk walk on every row change.
        if Folder!=Previous or monotonic()-When>2:
            Assets = Folder/"Assets"
            Files = () if Assets.is_symlink() else tuple(File.relative_to(Folder).as_posix()
                    for File in Assets.rglob("*") if File.is_file() and not File.is_symlink())
            self._Asset_Cache = Folder,monotonic(),Files
        return Files

    def _Project_Rows(self):
        Rows = []
        def _Add(Key,Parent,Label,Kind,Value=None):
            Rows.append((Key,Parent,Label,Kind,Value))
        _Add("Pages","","Pages","Group")
        for Index,Page in enumerate(self._Document["screens"]):
            _Add(Page["id"],"Pages",Page["name"],"Screen",Index)
            for Item in Tree_Rows(Page):
                _Add(Item["id"],Item["parent_id"] or Page["id"],Item["name"],Item["kind"],Index)
        Assets = set(self._Document.get("code_assets",[]))
        Assets.update(Item["props"]["Path"] for Page in self._Document["screens"] for Item in Page["nodes"] if Item["props"].get("Path"))
        Assets.update(self._Asset_Files())
        for Group,Names,Kind in (("Files",Project_Sources(self._Document),"File"),("Assets",Assets,"Asset")):
            _Add(Group,"",Group,"Group")
            Folders = set()
            for Name in sorted(Names,key=str.casefold):
                Parts = Name.replace("\\","/").split("/")
                if Group=="Assets" and Parts[0]=="Assets":
                    Parts = Parts[1:]
                Parent = Group
                for Part in Parts[:-1]:
                    Key = Parent+"/"+Part
                    if Key not in Folders:
                        _Add(Key,Parent,Part,"Folder")
                        Folders.add(Key)
                    Parent = Key
                _Add(Group+"/"+Name,Parent,"Main.py" if Name=="main.py" else Parts[-1],Kind,Name)
        return Rows

    def _Visible_Explorer_Rows(self, Rows):
        Parents = {Key:Parent for Key,Parent,Label,Kind,Value in Rows}
        Term = self._Explorer_Term.strip().casefold()
        Paths = {"":""}
        Keep = set()
        for Key,Parent,Label,Kind,Value in Rows:
            Paths[Key] = (Paths[Parent]+"/"+Label).lstrip("/")
            if Term and (Term in Label.casefold() or Term in Kind.casefold() or "/" in Term and Term in Paths[Key].casefold()):
                while Key:
                    Keep.add(Key)
                    Key = Parents[Key]
            elif not Term and (not Parent or Parent in Keep and Parent not in self._Collapsed_Branches):
                Keep.add(Key)
        return [Row for Row in Rows if Row[0] in Keep],Paths

    def _Selection_Scroll(self, Reveal=True):
        Rows = self._Project_Rows()
        Parents = {Key:Parent for Key,Parent,Label,Kind,Value in Rows}
        Target = self._Node["id"]
        Key = Parents.get(Target)
        while Key and Reveal and not self._Explorer_Term:
            self._Collapsed_Branches.discard(Key)
            Key = Parents.get(Key)
        Visible,Paths = self._Visible_Explorer_Rows(Rows)
        Height = self._Tree._List._Canvas_Height
        Position = next((Index*24 for Index,Row in enumerate(Visible) if Row[0]==Target),None)
        if Position is None or not Reveal:
            return self._Layer_Scroll
        return max(0,min(Position,max(self._Layer_Scroll,Position+24-Height)))

    def _Fold(self, View, Keys, Expand=False):
        if self._Explorer_Term:
            View._Clear_Filter()
        if Expand:
            self._Collapsed_Branches.difference_update(Keys)
        else:
            self._Collapsed_Branches.update(Keys)
        View.Redraw()
        self._Tree.Redraw()

    def _Explorer_Context(self, View, Event):
        Row = View._Explorer_Rows.get((Event.y+View._Offset)//24)
        if not Row:
            return
        Key,Parent,Label,Kind,Value = Row
        if Kind=="Screen":
            self._Screen_Menu(Event,Value)
        elif Kind=="File":
            Actions = {"Open":lambda:self._Show_File(Value),"Close Tab":lambda:self._Hide_File(Value) if self._Code else self._Hidden_Files.add(Value)}
            if Value!="main.py" and not Value.startswith(("Screens/","Components/")):
                Actions.update({"Rename":lambda:self._File_Prompt(Value),"Delete File":lambda:self._File_Prompt(Value,True)})
            self._Popup_Menu(Event,Actions)
        elif isinstance(Value,int):
            if self._Coding and not self._Code_Host or Value!=self._Screen_Index or not self._Board:
                self._Navigate(Value,"Design",Key)
            if self._Board and Value==self._Screen_Index:
                self._Context_Actions(Key,Event)

    def _Explore_Row(self, View, Row, Mode, Event):
        Key,Parent,Label,Kind,Value = Row
        if Mode=="start":
            self._Tree_Start = Event.y_root
        if Mode!="end":
            return
        if abs(Event.y_root-self._Tree_Start)>=6:
            Target = View._Explorer_Rows.get((Event.y+View._Offset)//24)
            if Target and Target[0]!=Key and Kind!="Screen" and Value==self._Screen_Index==Target[4]:
                Owner = next((Item for Item in self._Page["nodes"] if Item["id"]==Target[0]),None)
                self._Guard(lambda:self._Change_Design(lambda:self._Reparent(Key,Owner)))
            return
        if Kind in ("Group","Folder"):
            self._Fold(View,[Key],Key in self._Collapsed_Branches)
        elif Kind=="File":
            self._Show_File(Value)
        elif Kind=="Asset":
            self._Asset_Options(Value)
        elif Kind=="Screen":
            self._Navigate(Value,"Design")
            self._Set_Selection([])
        elif self._Coding and not self._Code_Host:
            self._Open_Picker(Key)
        elif Value!=self._Screen_Index or not self._Board:
            self._Navigate(Value,"Design",Key)
        else:
            self._Select(Key,Event.event.ControlDown() or Event.event.ShiftDown())

    def _Layers(self, View):
        Width = View._Canvas_Width
        View.Text(10,18,"Explorer",Ink,14,True)
        def _All(Expand):
            self._Fold(View,{Row[1] for Row in self._Project_Rows()},Expand)
        View.Button(82,5,23,25,"+",lambda:_All(True),Pale,Violet,Size=16,Tip="Expand all")
        View.Button(108,5,23,25,"−",lambda:_All(False),Pale,Violet,Size=16,Tip="Collapse all")
        if Width>=195:
            View.Button(Width-37,5,30,25,"",self._Toggle_Columns,Pale,Violet,Icon="Design" if self._Columns else "Split",
                        Tip="Stack Explorer and Properties" if self._Columns else "Split Explorer and Properties")
        if hasattr(View,"_Clear_Filter"):
            View.Button(Width-29,35,24,26,"×",View._Clear_Filter,Pale,Muted,Size=15)

    def _Explorer_Items(self, View):
        Rows = self._Project_Rows()
        Branches = {Row[1] for Row in Rows}
        Visible,Paths = self._Visible_Explorer_Rows(Rows)
        Width = View.Measure(len(Visible)*24)
        View._Explorer_Rows = dict(enumerate(Visible))
        Term = self._Explorer_Term.strip().casefold()
        for Y,Row in View.Visible(Visible,24):
            Key,Parent,Label,Kind,Value = Row
            X = 9+min(6,Paths[Key].count("/"))*13
            Active = Key in self._Selected or (Kind=="Screen" and Value==self._Screen_Index and not self._Selected and Key not in self._Closed_Screens)
            if Kind=="File":
                Active = self._Coding and Value==self._Active_File
            Over = View.Action(5,Y,Width-10,24,None,lambda Mode,Event,Item=Row:self._Explore_Row(View,Item,Mode,Event))
            View._Tips[(5,Y,Width-10,24)] = Paths[Key]
            if Active or Over:
                View.Draw_Box(5,Y,Width-10,24,Tint if Active else Pale,4)
            if Key in Branches:
                Open = bool(Term) or Key not in self._Collapsed_Branches
                View.Action(X-4,Y,19,23,lambda Item=Key,State=Open:self._Fold(View,[Item],not State))
                Points = [(0,0),(8,0),(4,5)] if Open else [(1,-2),(1,6),(6,2)]
                View._Drawing.polygon([(X+A,Y+10+B) for A,B in Points],fill=self._Theme.Foreground(Muted))
            View.Icon(X+18,Y+4,{"Group":"Folder","Screen":"Design","Asset":"Image"}.get(Kind,Kind),Violet if Active else Muted)
            Mark = "★" if Kind=="Screen" and Value==0 else "Locked" if Key in self._Locked else "Hidden" if Key in self._Hidden else ""
            Color = Violet if Active or Term and Term in Label.casefold() else Ink
            View.Text(X+40,Y+12,Label,Color,12,Active or Kind=="Group" or bool(Term and Term in Label.casefold()),Limit=Width-X-(96 if Mark else 53))
            if Mark=="★":
                View.Icon(Width-26,Y+4,"Startup",Violet)
            elif Mark:
                View.Text(Width-13,Y+12,Mark,Muted,11,Anchor="rm")
            if Key in ("Pages","Files"):
                View.Button(Width-31,Y,24,23,"+",self._Add_Screen if Key=="Pages" else self._New_Script,Foreground=Violet,Size=16)
        if not Visible:
            View.Text(15,16,"No matches",Muted)
