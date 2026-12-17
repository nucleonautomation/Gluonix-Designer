"""Persistent, paged results for the main console and linked editors."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from App.A_Matches import Search, Options, Replace_Text, Hit
from App.A_Progress import Elapsed
from App.A_Panel import Panel, Create_Entry, Ink, Pale, Violet, Tint, Muted, Stroke, White
from Lib.L_Project import Project_Sources
from UI.X_Platform import Toolkit

_Workers = ThreadPoolExecutor(max_workers=2,thread_name_prefix="Designer search")

def Minimum(Owner):
    return max(1,min(12,int(Owner._Preferences.get("completion_length",3))))

class Results:
    def __init__(self, Host):
        self._Host = Host
        self._Owner = getattr(Host,"_Owner",Host)
        self._History = Host._History
        self._Settings = Options("")
        self._View = self._Cancel = self._Bounds = self._Prior = None
        self._Scope = "Project"
        self._Excluded,self._Closed = set(),set()
        self._Hits,self._Rows,self._Recent = [],[],[]
        self._Current,self._Offset = -1,0
        self._Status = "Enter a search"
        self._Sources = {}
        self._Resume = None
        self._Review = False
        self._Search_Task = None
        self._Generation = 0

    def _Active(self):
        return self._History is self._Host._History and self._View and self._View._Widget

    def _Stop_Search(self):
        self._Generation += 1
        if self._Cancel:
            self._Cancel.set()
        if self._Search_Task:
            self._Search_Task.Finish(Cancelled=True)
            self._Search_Task = None
        self._Status = "Search cancelled"
        self._Redraw()

    def Unmount(self):
        if self._View and self._View._Widget:
            self._View.Delete()
        self._View = None
        self._Marks([])

    def Mount(self, Parent, Top, Width, Height):
        self.Unmount()
        self._Space = max(72,Width-(300 if Width>=430 else 129))
        self._View = Panel(Parent,0,Top,Width,max(1,Height),self._Draw)
        self._View.Bind(On_Mouse_Wheel=lambda Event:self.Scroll(-3 if Event.event.GetWheelRotation()>0 else 3))
        Space = self._Space
        Size = Space//2 if self._Settings.Replace else Space
        self._Find = Create_Entry(self._View,6,4,Size,27,self._Settings.Query,"Search Python files")
        self._Replace = Create_Entry(self._View,10+Size,4,Size-4,27,self._Settings.Replacement,"Replace with") if self._Settings.Replace else None
        for Field in (self._Find,self._Replace):
            if Field:
                Field.Bind(On_Change=self._Changed)
                Field._Input.Bind(Toolkit.EVT_KEY_DOWN,self._Key)
                if self._Owner._Backend=="WB":
                    Field._Input.extra["designer_keys"] = True
        self._Space = Space
        self.Mark()

    def Open(self, Query=None, Replace=False, Scope="Project", References=False, Bounds=None, Settings=None):
        self._Scope = Scope
        self._File = self._Host._Active_File
        self._Bounds = Bounds
        self._Prior = None
        self._Settings = Settings or self._Settings._replace(Query=self._Settings.Query if Query is None else Query,Replace=Replace)
        if References:
            self._Settings = Options(Query,Case=True,Whole=True)
        self._Show()
        if not self._Active():
            return self._Owner._Log("Expand the bottom panel to search.")
        self._Find._Input.SetFocus()
        self._Find._Input.SetSelection(0,-1)
        self.Refresh(Force=bool(Query))

    def _Show(self):
        if self._Host is self._Owner:
            self._Owner._Panel_Tab("Search")
        else:
            self._Host._Show_Results()

    def _Changed(self, Event=None):
        if not self._Active():
            return
        self._Resume = None
        self._Settings = self._Settings._replace(Query=self._Find.Get(),Replacement=self._Replace.Get() if self._Replace else self._Settings.Replacement)
        self.Refresh()

    def _Key(self, Event):
        Key = Event.GetKeyCode()
        if Key==Toolkit.WXK_ESCAPE:
            self.Close()
        elif Key in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER,Toolkit.WXK_F3):
            if self._Hits:
                self.Next(Event.ShiftDown())
            else:
                self.Refresh(True,True)
        elif Key==Toolkit.WXK_TAB and self._Replace:
            Field = self._Replace if not Event.ShiftDown() else self._Find
            Field._Input.SetFocus()
        elif Event.ControlDown() and Key==ord("H"):
            self._Mode()
        else:
            Event.Skip()

    def Close(self):
        if self._Search_Task:
            self._Stop_Search()
        if self._Host is self._Owner:
            self._Owner._Show_Output()
        else:
            self._Host._Hide_Results()
        if self._Host._Code:
            self._Host._Code._Editor.SetFocus()

    def _Mode(self):
        self._Settings = self._Settings._replace(Replace=not self._Settings.Replace)
        self._Show()
        if not self._Active():
            return
        (self._Replace or self._Find)._Input.SetFocus()
        self.Refresh()

    def _Collect(self):
        Host = self._Host
        Host._Sync_Code()
        Sources = {Name:Item["code"] for Name,Item in Project_Sources(self._History._Document).items()}
        if self._Scope=="File":
            Sources = {Name:Text for Name,Text in Sources.items() if Name==self._File}
        elif self._Scope=="Open":
            Open = set(self._Host._Tab()._Hidden_Files if Host is not self._Owner else Host._Hidden_Files)
            Sources = {Name:Text for Name,Text in Sources.items() if Name not in Open}
        elif self._Scope=="Results":
            Sources = {Name:Text for Name,Text in Sources.items() if Name in self._Prior}
        return Sources

    def Refresh(self, Force=False, Jump=False):
        if self._Search_Task:
            self._Stop_Search()
        self._Generation += 1
        Generation = self._Generation
        if self._Cancel:
            self._Cancel.set()
        self._Cancel = Cancel = Event()
        self._Review = False
        self._Hits,self._Rows = [],[]
        self._Current,self._Offset = -1,0
        self._Excluded.clear()
        self._Closed.clear()
        self._Marks([])
        Settings = self._Settings._replace(Budget=self._Owner._Preferences.get("search_budget",128))
        Limit = Minimum(self._Owner)
        Ready = Settings.Query and (Force or self._Scope in ("File","Selection") or len(Settings.Query)>=Limit)
        self._Status = "Searching…" if Ready else f"Type {Limit} characters or press Enter"
        self._Redraw()
        if not Ready:
            return
        def _Start():
            if Generation!=self._Generation or not self._Active():
                return
            Sources = self._Collect()
            if self._Scope=="Results" and any(self._Prior.get(Name)!=Text for Name,Text in Sources.items()):
                self._Status = "Files changed. Start a new search."
                self._Redraw()
                return
            Bounds = self._Bounds
            Task = self._Search_Task = self._Owner._Activities.Start("Find in "+self._Scope.lower(),"Queued",
                Cancel=self._Stop_Search,Project=self._Host._Document["title"])
            Previous = self._Previous_Lines if self._Scope=="Results" else None
            def _Search():
                if sum(map(len,Sources.values()))>=180000 and not Settings.Regex:
                    Rows = self._Owner._Workers.Submit("Search",(Sources,Settings,Bounds),2,Task.Report,Cancel).result()
                    Hits = [Hit(*Row) for Row in Rows]
                else:
                    Hits = Search(Sources,Settings,Bounds,Cancel,Task.Report)
                if Previous is not None:
                    Hits = [Item for Item in Hits if (Item.File,Item.Line) in Previous]
                # Assemble the virtual rows off the UI thread for very dense searches.
                Groups,By_File,Locations,Rows = {},{},{},[]
                for Index,Item in enumerate(Hits):
                    if Cancel.is_set():
                        break
                    if Item.File not in Groups:
                        Rows.append(Item.File)
                        Groups[Item.File],By_File[Item.File] = [],[]
                    Groups[Item.File].append(Index)
                    By_File[Item.File].append((Item.Start,Item.End,Item.Line))
                    Locations[Index] = len(Rows)
                    Rows.append(Index)
                return Hits,Groups,By_File,Locations,Rows
            Job = _Workers.submit(_Search)
            def _Finish():
                if Generation!=self._Generation or not self._Active():
                    Cancel.set()
                    Task.Finish(Cancelled=True)
                    if self._Search_Task is Task:
                        self._Search_Task = None
                        self._Status = "Search cancelled"
                    return
                if not Job.done():
                    if Task.Visible():
                        self._Redraw()
                    self._Owner._Root.After(160 if Task.Visible() else 24,_Finish)
                    return
                self._Search_Task = None
                try:
                    Hits,Groups,By_File,Locations,Rows = Job.result()
                except Exception as Error:
                    Task.Finish(Error)
                    self._Status = str(Error) or "Search timed out"
                    self._Redraw()
                    return
                if self._Collect()!=Sources:
                    Task.Finish(Cancelled=True)
                    return self.Refresh(Force,Jump)
                self._Sources = Sources
                self._Recent = [Settings]+[Item for Item in self._Recent if Item!=Settings][:19]
                self._Hits,self._Groups,self._By_File,self._Locations,self._Rows = Hits,Groups,By_File,Locations,Rows
                self._Status = f"{len(Hits)} match{'es' if len(Hits)!=1 else ''} · {len(Groups)} file{'s' if len(Groups)!=1 else ''}"
                Task.Finish()
                if Task.Visible():
                    self._Status += "   ·   "+Elapsed(Task.Duration())
                self.Scroll(0)
                self.Mark()
                if Jump:
                    self.Next()
                elif Hits and self._Resume:
                    File,Point = self._Resume
                    self._Resume = None
                    Order = list(Sources)
                    if File in Sources:
                        Next = next((Number for Number,Hit in enumerate(Hits) if (Hit.File==File and Hit.Start>=Point)
                                     or Order.index(Hit.File)>Order.index(File)),0)
                        self._Select(Next)
            _Finish()
        self._Owner._Root.After(1 if Force else 135,_Start)

    def _Rebuild(self):
        self._Rows = []
        self._Locations = {}
        for File,Indices in self._Groups.items():
            self._Rows.append(File)
            if File not in self._Closed:
                for Index in Indices:
                    self._Locations[Index] = len(self._Rows)
                    self._Rows.append(Index)
        self.Scroll(0)

    def _Redraw(self):
        if self._Active():
            self._View.Redraw()

    def Scroll(self, Delta):
        if self._Active():
            self._Page = max(1,(self._View._Canvas_Height-66)//22)
            self._Offset = min(max(0,len(self._Rows)-self._Page),max(0,self._Offset+Delta))
            self._Redraw()

    def _Marks(self, Ranges):
        if self._History is self._Host._History and self._Host._Code and not self._Host._Find_Bar:
            self._Host._Code.Mark_Search(Ranges)

    def Mark(self):
        if self._Active() and self._Host._Code:
            Name = self._Host._Active_File
            Valid = self._Hits and self._Host._Code.Get()==self._Sources.get(Name)
            if self._Hits and not Valid and Name in self._Sources:
                self.Refresh()
                return
            self._Marks(self._By_File.get(Name,[]) if Valid else [])

    def Next(self, Back=False):
        if self._Hits:
            self._Select((self._Current-1 if Back and self._Current>=0 else -1 if Back else self._Current+1)%len(self._Hits))

    def _Valid(self):
        if self._Collect()==self._Sources:
            return True
        self._Review = False
        self.Refresh(True)
        self._Status = "Files changed. Refreshing…"
        return False

    def _Select(self, Index):
        if not self._Valid():
            return
        Item = self._Hits[Index]
        self._Current = Index
        if Item.File in self._Closed:
            self._Closed.remove(Item.File)
            self._Rebuild()
        Row = self._Locations[Index]
        if not self._Offset<=Row<self._Offset+self._Page:
            self._Offset = max(0,Row-1)
        self._Host._Jump(Item.File,Item.Line,Item.Column,Item.End-Item.Start)
        self.Mark()
        self._Redraw()

    def _Toggle(self, Row):
        if isinstance(Row,str):
            self._Closed.symmetric_difference_update([Row])
            self._Rebuild()
        else:
            self._Excluded.symmetric_difference_update([Row])
            self._Review = False
            self._Redraw()

    def _Check(self, File):
        Indices = self._Groups[File]
        if all(Index in self._Excluded for Index in Indices):
            self._Excluded.difference_update(Indices)
        else:
            self._Excluded.update(Indices)
        self._Review = False
        self._Redraw()

    def _Apply(self, Single=False):
        if not self._Hits or not self._Settings.Replace or not self._Valid():
            return
        if Single and self._Current<0:
            return self.Next()
        if Single and self._Current in self._Excluded:
            return self.Next()
        if not Single and not self._Review:
            self._Review = True
            self._Redraw()
            return
        Items = [self._Hits[self._Current]] if Single else [Item for Index,Item in enumerate(self._Hits) if Index not in self._Excluded]
        if not Items:
            return
        if len(Items)>1500 or sum(map(len,self._Sources.values()))>250000:
            Generation = self._Generation
            Excluded = self._Excluded.copy()
            def _Ready(Changes):
                if self._Active() and self._Generation==Generation and Excluded==self._Excluded and self._Valid():
                    self._Commit_Replace(Changes,Items,Single)
                else:
                    self._Owner._Log("Search changed. Review replacements again.")
            return self._Owner._Dispatch_Work("Replace",(self._Sources,Items),_Ready,1)
        self._Commit_Replace(Replace_Text(self._Sources,Items),Items,Single)

    def _Commit_Replace(self, Changes, Items, Single):
        if self._Scope=="Selection":
            File = Items[0].File
            Start,End = self._Bounds[File]
            self._Bounds[File] = Start,End+len(Changes[File])-len(self._Sources[File])
        self._Host._Apply_Buffers(Changes)
        if Single:
            self._Resume = Items[0].File,Items[0].Start+len(Items[0].Replacement)
        self._Owner._Log(f"Replaced {len(Items)} matches in {len(Changes)} files. Undo restores the batch.")
        if self._Scope=="Results":
            self._Scope = "Project"
        self.Refresh(True)

    def _Option(self, **Changes):
        self._Settings = self._Settings._replace(**Changes)
        self.Refresh()

    def _Choose_Scope(self, Scope):
        Host = self._Host
        if Scope=="Results":
            self._Prior = self._Sources
            self._Previous_Lines = {(Item.File,Item.Line) for Item in self._Hits}
        if Scope in ("File","Selection"):
            if not Host._Code:
                return
            self._File = Host._Active_File
            if Scope=="Selection":
                Start,End = Host._Code._Editor.GetSelection()
                if Start==End:
                    self._Status = "Select text first"
                    self._Redraw()
                    return
                self._Bounds = {self._File:(Start,End)}
        if Scope!="Selection":
            self._Bounds = None
        self._Scope = Scope
        self.Refresh()

    def _More(self):
        from App.A_Forms import Settings
        Current = self._Settings
        Rows = [("Scope","Search in",self._Scope,("Project","Open","File","Selection","Results")),
                ("Region","Python text",Current.Region,("All","Comments","Code","Skip comments")),
                ("Filter","File filters",Current.Filter,"*.py, !Screens/*")]
        Rows.extend((Key,Label,bool(getattr(Current,Key)),None) for Key,Label in (
            ("Case","Match case"),("Whole","Whole word"),("Regex","Regular expression"),
            ("Preserve","Preserve case on replace"),("Multiline",r"Multiline · use \n for line breaks")))
        def _Save(Draft):
            Scope = Draft.pop("Scope")
            if Scope!=self._Scope and Scope in ("File","Selection"):
                if not self._Host._Code:
                    raise ValueError("Open a Python file first.")
                Start,End = self._Host._Code._Editor.GetSelection()
                if Scope=="Selection" and Start==End:
                    raise ValueError("Select text in the editor first.")
            self._Settings = Current._replace(**Draft)
            if Scope==self._Scope:
                self.Refresh()
            else:
                self._Choose_Scope(Scope)
        Settings(self._Host,"Search options","Separate file patterns with commas. Start an exclusion with !",
                 Rows,_Save,"Apply",("Search history",self._History_Menu))

    def _History_Menu(self):
        self._Host._Menu("Search history",[(Item.Query,Item.Replacement if Item.Replace else "Find",lambda Value=Item:self.Open(Settings=Value)) for Item in self._Recent])

    def _Draw(self, View):
        Width = View._Canvas_Width
        Settings = self._Settings
        Left = self._Space+10
        Buttons = (("Aa",31,lambda:self._Option(Case=not Settings.Case),Settings.Case),
                    ("Word",45,lambda:self._Option(Whole=not Settings.Whole),Settings.Whole),
                    (".*",29,lambda:self._Option(Regex=not Settings.Regex),Settings.Regex),
                    (self._Scope+" ...",81,self._More,False),("↑",28,lambda:self.Next(True),False),("↓",28,self.Next,False),
                    ("×",28,self.Close,False))
        if Width<430:
            Buttons = (("...",30,self._More,False),*Buttons[-3:])
        for Label,Size,Action,Active in Buttons:
            View.Button(Left,5,Size,25,Label,Action,Tint if Active else Pale,Violet if Active else Ink,Size=12)
            Left += Size+2
        View.Line(0,61,Width,61,Stroke)
        Count = len(self._Hits)-len(self._Excluded)
        Status = self._Status if not self._Review else f"Confirm {Count} replacements"
        Right = Width-6
        Actions = [("Find" if Settings.Replace else "Replace…",74,self._Mode),("Refresh",61,lambda:self.Refresh(True))]
        if Settings.Replace:
            Actions += [("Replace",64,lambda:self._Apply(True)),("Apply selected" if self._Review else "Replace all",103,self._Apply)]
        if Width<490:
            Actions = [("Find" if Settings.Replace else "Replace…",59,self._Mode)]
            if Settings.Replace:
                Actions += [("One",42,lambda:self._Apply(True)),("Apply" if self._Review else "All…",48,self._Apply)]
        Task = self._Search_Task
        if Task and Task.Visible():
            Data = Task._Progress
            Status = (f"{Data.Percent()}%   " if Data.Total else "")+Elapsed(Task.Duration())+"   ·   "+Data.Counts()
            Actions = [("Cancel",65,Task.Stop)]
            Task.Bar(View,5,59,Width-10,3)
            View.Text(10,83,Data.Stage+"   "+Data.File,Muted,12,Limit=Width-20)
        for Label,Size,Action in Actions:
            Right -= Size
            View.Button(Right,34,Size-2,23,Label,Action,Violet if Label.startswith("Apply") else Pale,White if Label.startswith("Apply") else Ink,Size=11)
        View.Text(10,46,Status,Violet if self._Hits else Muted,12,True,Limit=max(1,Right-15))
        self._Page = max(1,(View._Canvas_Height-66)//22)
        for Position,Row in enumerate(self._Rows[self._Offset:self._Offset+self._Page]):
            Top = 63+Position*22
            File = isinstance(Row,str)
            Current = Row==self._Current
            Left = 7
            if Settings.Replace:
                Checked = Row not in self._Excluded if not File else not all(Index in self._Excluded for Index in self._Groups[Row])
                View.Button(Left,Top+1,20,20,"x" if Checked else " ",lambda Key=Row:self._Check(Key) if isinstance(Key,str) else self._Toggle(Key),Tint if Checked else Pale,Violet,True,Stroke,12)
                Left += 25
            Over = View.Action(Left,Top,Width-Left,22,lambda Key=Row:self._Toggle(Key) if isinstance(Key,str) else self._Select(Key))
            if Current or Over or File:
                View.Draw_Box(Left,Top,Width-Left,22,Tint if Current or Over else Pale)
            if File:
                View.Text(Left+6,Top+11,("+  " if Row in self._Closed else "−  ")+Row+"   ·   "+str(len(self._Groups[Row])),Ink,12,True,Limit=Width-Left-12)
            else:
                Item = self._Hits[Row]
                View.Text(Left+12,Top+11,f"{Item.Line}:{Item.Column+1}",Muted,11,Mono=True)
                Label = Item.Value.replace("\n","↵") or "∅"
                if Settings.Replace:
                    Label += " → "+(Item.Replacement.replace("\n","↵") or "∅")
                Size = min(Width//2,17+len(Label)*8)
                View.Text(Left+92,Top+11,Label,Violet,12,True,Limit=Size-4,Mono=True)
                View.Text(Left+94+Size,Top+11,Item.Preview,Ink,12,Limit=max(1,Width-Left-102-Size),Mono=True)
