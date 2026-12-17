"""Independent linked-window commands and optional second editor."""
from App.A_Commands import Commands_Mixin
from App.A_Geometry import Place_Box
from App.A_Issues import Inspect
from App.A_Navigation import Navigation
from App.A_Code_Picker import Focus_Code

class Window_Tools:
    _Ask = Commands_Mixin._Ask
    _Command_List = Commands_Mixin._Command_List
    _Symbol = Navigation._Symbol
    _References = Navigation._References
    _Travel = Navigation._Travel
    _Code_Location = Navigation._Code_Location
    _Remember_Jump = Navigation._Remember_Jump

    def _Guard(self, Action):
        return self._Owner._Guard(Action)

    def _Window_Menu(self, Title, Rows):
        Commands_Mixin._Menu(self,Title,Rows)

    def _Studio(self):
        Rows = [("Explorer","Screens and files",self._Window_Explorer),
                ("Show in primary editor","Full Designer controls",lambda:self._Owner._Inspect_Group(self))]
        if self._Kind=="Code":
            Rows.extend([("Find in project","Ctrl+Shift+F",self._Find_Project),
                         ("Replace in project","Ctrl+Shift+H",lambda:self._Find_Project(Replace=True)),
                         ("Problems","This file",self._Window_Problems),
                         ("Toggle breakpoint","F9",lambda:self._Python_Key(None,348)),
                         ("Debug project","Preview debugger",lambda:self._Window_Action(self._Owner._Debug_Menu)),
                         ("Navigate back","Alt+Left",self._Travel),
                         ("Navigate forward","Alt+Right",lambda:self._Travel(True))])
        if self._Kind=="Design":
            Rows.extend([("Properties","Selected control",lambda:self._Window_Fields(False)),
                         ("Events","Selected control",lambda:self._Window_Fields(True))])
        if self._Floating:
            Rows.extend([("Close split" if self._Peer else "Split this window","Second linked editor",self._Split_Window),
                         ("Full screen","F11 in the browser",self._Full_Window),
                         ("Dock","Return to workspace",lambda:self._Owner._Move_Group(self,"Dock"))])
        if self._Parent_Group:
            Rows.append(("Close split","Return to one editor",self._Parent_Group._Close_Peer))
        Rows.append(("More group options","Workspace layout",lambda:self._Owner._Group_Options(self._Parent_Group or self)))
        self._Command_List("Window tools",Rows)

    def _Window_Action(self, Action):
        self._Owner._Inspect_Group(self)
        Action()

    def _Window_Fields(self, Events):
        Target = self._Node
        Fields = Target.get("events",{}) if Events else Target["props"]
        Rows = []
        if Events:
            from App.A_Code_Picker import Members
            Keys = [Key for Key,Value in Members(self._Document,Target,"Bind")] if "kind" in Target else list(Fields)
            Rows.extend((Key,Fields.get(Key,"Create handler"),lambda Name=Key:self._Window_Action(lambda:self._Owner._Handler(Name,Target))) for Key in Keys)
        else:
            def _Edit(Key):
                def _Apply(Value):
                    self._Owner._Inspect_Group(self)
                    if Key not in self._Owner._Fields or self._Owner._Node["id"]!=Target["id"]:
                        raise ValueError("Edit this field in Properties.")
                    self._Owner._Fields[Key][0].Set(Value)
                    self._Owner._Apply()
                self._Ask("Edit "+Key,str(Fields[Key]),_Apply,"Apply to "+Target["name"])
            Rows.extend((Key,str(Value),lambda Field=Key:_Edit(Field)) for Key,Value in Fields.items())
        self._Window_Menu(Target["name"],Rows or [("No fields","",None)])

    def _Open_Tab(self, Kind, Name):
        self._End_Editor()
        self._Remember()
        self._Code = None
        self._Kind,self._Name = Kind,Name
        self._Selected = []
        self._Build()

    def _Window_Explorer(self):
        self._Window_Menu("Explorer",[(Label,Kind,lambda Mode=Kind,Key=Name:self._Open_Tab(Mode,Key)) for Label,(Kind,Name) in self._Choices().items()])

    def _Window_Problems(self):
        Index = self._Index()
        if not Index:
            return self._Log("Indexing files.")
        Source = Index._Files[self._Name]
        from App.A_Assist import Widget_Issues
        Issues = Inspect(Index,self._Name)+Widget_Issues(Index,self._Name,self._Document)+list(self._Owner._Import_Marks(Source._Text))
        Rows = [(Message,f"Line {Line}",lambda Start=First,End=Last:Focus_Code(self._Code._Editor,Start,End)) for Line,Message,First,Last,Level,Name in Issues]
        self._Window_Menu("Problems",Rows or [("No issues found",self._Name,None)])

    def _Full_Window(self):
        Window = getattr(self._Frame,"_Window",None)
        if Window:
            self._Full = not getattr(self,"_Full",False)
            Window.ShowFullScreen(self._Full)
        else:
            self._Log("Use F11 in the detached browser window.")

    def _Split_Window(self, Kind=None, Name=None):
        if self._Peer:
            return self._Close_Peer()
        from App.A_Group import Document_Group
        Peer = self._Peer = Document_Group(self._Owner,Kind or self._Kind,Name or self._Name)
        Peer._History = self._History
        Peer._Parent_Group = self
        Peer._Hidden,Peer._Locked = self._Hidden,self._Locked
        Peer._Mount(self._Frame)
        self._Resize_Surface(int(self._Frame._Width),int(self._Frame._Height))

    def _Close_Peer(self):
        if self._Peer:
            self._Peer._Unmount()
            self._Peer = None
            self._Resize_Surface(int(self._Frame._Width),int(self._Frame._Height))

    def _Pane_Width(self, Width, Height):
        if self._Peer:
            Left = max(1,Width//2)
            Right = max(1,Width-Left-2)
            Place_Box(self._Peer._Frame,Left+2,0,Right,Height)
            self._Peer._Resize_Surface(Right,Height)
            return Left
        return Width

    def _Header_Action(self, Action):
        if Action=="Options" and (self._Floating or self._Parent_Group) and self._Kind in ("Code","Design"):
            return self._Studio()
        if self._Parent_Group:
            if Action=="Close":
                return self._Parent_Group._Close_Peer()
            if Action=="Float":
                self._Owner._Activate_History(self._History)
                self._Owner._Add_Group(self._Kind,self._Name,Floating=True)
                return self._Parent_Group._Close_Peer()
            return self._Window_Explorer()
        self._Owner._Move_Group(self,Action)
