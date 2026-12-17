"""Source control views painted on the existing resizable console panel."""

from App.A_Git_History import Conflicted
from App.A_Panel import Ink, Muted, Pale, Tint, Violet, White
from UI.X_Base import _Wheel_Amount
from UI.X_Platform import Toolkit

_Colors = (Violet,"#009E83","#DF8236","#368FE0","#D55992","#879635")

def _Connections(View, Row, Y, Width):
    def _X(Index):
        return min(Width-7,17+Index*14)
    def _Color(Index):
        return _Colors[Index%len(_Colors)]
    Lane = Row["lane"]
    X = _X(Lane)
    for Start,End in Row["edges"]:
        View.Line(_X(Start),Y-13,_X(End),Y+13,_Color(Start),2)
    if Row["incoming"]:
        View.Line(X,Y-13,X,Y,_Color(Lane),2)
    for End in Row["outgoing"]:
        View.Line(X,Y,_X(End),Y+13,_Color(End),2)
    View.Draw_Box(X-5,Y-5,11,11,_Color(Lane),6)
    if len(Row["parents"])>1 or "HEAD" in Row["labels"]:
        View.Draw_Box(X-2,Y-2,5,5,White,3)

class Git_Graph_Mixin:
    def _Git_Key(self, Event):
        if self._Console_Tab!="Git" or self._Dialog or self._Git_Busy or self._Git_Path!=self._Path or not self._Git_State:
            Event.Skip()
            return
        Key = Event.GetKeyCode()
        if Key==Toolkit.WXK_ESCAPE and self._Git_Diff:
            self._Git_Diff_Tools()[0][1]()
        elif Key==Toolkit.WXK_ESCAPE and self._Git_Selected:
            self._Git_Selected = None
            self._Output.Redraw()
        elif Key in (Toolkit.WXK_UP,Toolkit.WXK_DOWN):
            self._Git_Move(1 if Key==Toolkit.WXK_DOWN else -1)
        elif Key==Toolkit.WXK_RETURN and self._Git_View=="Graph" and not self._Git_Diff:
            Rows = self._Git_Rows()
            if self._Git_Scroll<len(Rows):
                self._Guard(lambda:self._Git_Details(Rows[self._Git_Scroll]))
        else:
            Event.Skip()

    def _Git_Wheel(self, Event):
        from App.A_Workbench import Panels
        if self._Console_Tab in Panels:
            return self._List_Wheel(self._Output,Event)
        if self._Console_Tab!="Git":
            Event.Skip()
            return
        self._Git_Move(-3*_Wheel_Amount(self,Event,Key="Git"))

    def _Git_Move(self, Amount):
        self._Git_Scroll = max(0,self._Git_Scroll+Amount)
        self._Output.Redraw()

    def _Git_Filter(self, Scope, File=""):
        self._Git_Scope = Scope
        self._Git_Filter_File = File
        self._Git_Limit = 100
        self._Git_Tab("Graph")

    def _Git_Filters(self):
        Rows = [(Name,"Show history",lambda N=Name:self._Git_Filter(N)) for Name in ("All","HEAD","Local","Remote")]
        Rows.extend([("Local branch","Choose a tip",lambda:self._Git_Select("Graph from branch",self._Git_Filter)),
                     ("File history","Choose tracked file",lambda:self._Git_File_Picker("File history"))])
        self._Menu("History scope",Rows)

    def _Git_Find(self):
        def _Search(Value):
            self._Git_Query = Value.strip()
            self._Git_Scroll = 0
            self._Output.Redraw()
        self._Ask("Find in "+self._Git_View,self._Git_Query,_Search,"Filter loaded rows by message, date, author, hash or label. Clear to reset.","Filter")

    def _Git_Details(self, Row, Base=""):
        Repo = self._Repository
        def _Show(Data):
            self._Git_Selected = Row,Data
            self._Git_Offset = 0
            self._Output.Redraw()
        self._Git_Job(lambda:Repo.Details(Row["commit"],Base),_Show)

    def _Git_Groups(self):
        Groups = {"Conflicts":[],"Staged":[],"Changes":[],"Untracked":[]}
        for Status,File in self._Git_State["files"]:
            if Conflicted(Status):
                Groups["Conflicts"].append((Status,File))
            elif Status=="??":
                Groups["Untracked"].append(("?",File))
            else:
                if Status[0]!=" ":
                    Groups["Staged"].append((Status[0],File))
                if Status[1]!=" ":
                    Groups["Changes"].append((Status[1],File))
        Rows = []
        for Name,Files in Groups.items():
            Matches = [(Name,Status,File) for Status,File in Files if self._Git_Query.casefold() in File.casefold()]
            if Matches:
                Rows.extend([(Name,len(Matches),""),*Matches])
        return Rows

    def _Git_Rows(self):
        Query = self._Git_Query.casefold()
        if self._Git_Diff:
            return self._Git_Diff[1]
        if self._Git_View=="Graph":
            return [Row for Row in self._Git_Graph if not Query or any(Query in Row[Key].casefold() for Key in ("commit","subject","labels","author","date"))]
        if self._Git_View=="Changes":
            return self._Git_Groups()
        Items = self._Git_Stashes if self._Git_View=="Stashes" else list(self._Repository._Output)
        return [Item for Item in Items if Query in str(Item).casefold()]

    def _Git_More_Rows(self):
        self._Git_Limit += 100
        self._Git()

    def _Git_Control(self, View, X, Y, Width, Text, Action, Active=False):
        View.Button(X,Y,Width,23,Text,lambda:self._Guard(Action) if not self._Git_Busy else None,
                    Violet if Active else Pale,White if Active else Ink,Active,Size=11,Tip=Text)

    def _Draw_Git(self, View):
        Width,Height = View._Canvas_Width,View._Canvas_Height
        Current = self._Git_Path==self._Path
        State = self._Git_State if Current else None
        def _Button(X,Y,W,Label,Action,Active=False):
            self._Git_Control(View,X,Y,W,Label,Action,Active)
        _Button(Width-116,4,54,"Refresh",self._Git)
        Message = self._Git_Message if Current else "Refresh to inspect the active project."
        if not State:
            Items = [("Actions",self._Git_Actions),("Sign in",self._Git_Login),("Local history",self._History_Menu)]
            if Current and self._Repository and Message.startswith("No repository"):
                Items += [("Initialize",lambda:self._Confirm_Git(["init"],str(self._Directory()))),("Clone",self._Git_Clone)]
            Step = min(106,(Width-12)//len(Items))
            for Index,(Label,Action) in enumerate(Items):
                _Button(6+Step*Index,33,Step-4,Label,Action)
            View.Text(12,77,"Reading Git…" if self._Git_Busy else Message,Muted,12,Limit=Width-24)
            View.Text(12,102,"Use Actions for setup and repository options.",Ink,12,Limit=Width-24)
            return
        Mode = self._Git_View
        Labels = ["Changes","Graph","Stashes","Output"]
        Step = min(85,(Width-8)//6)
        for Index,Name in enumerate(Labels):
            Count = {"Changes":len(State["files"]),"Stashes":len(self._Git_Stashes)}.get(Name)
            Label = Name+(" "+str(Count) if Count and Step>=68 else "")
            _Button(5+Index*Step,32,Step-3,Label,lambda N=Name:self._Git_Tab(N),Name==Mode)
        _Button(5+4*Step,32,Step-3,"Actions  ▾",self._Git_Actions)
        _Button(5+5*Step,32,Step-3,"Sign in",self._Git_Login)
        if Width>6*Step+88:
            _Button(6*Step+6,32,Width-6*Step-12,State["branch"].split("...")[0]+"  ▾",self._Git_Branches)
        Rows = self._Git_Rows()
        Capacity = max(1,(Height-87)//26)
        self._Git_Scroll = min(self._Git_Scroll,max(0,len(Rows)-Capacity))
        Start = self._Git_Scroll
        Tools = [("Find" if not self._Git_Query else "Filtered",self._Git_Find)]
        if self._Git_Diff:
            Tools = self._Git_Diff_Tools()
        elif Mode=="Graph":
            Tools.append((self._Git_Filter_File or self._Git_Scope+"  ▾",self._Git_Filters))
            if self._Git_More:
                Tools.append(("More",self._Git_More_Rows))
        elif Mode=="Changes":
            Tools.append(("Commit",self._Git_Commit))
        elif Mode=="Output":
            Tools.append(("Clear",lambda:(self._Repository._Output.clear(),View.Redraw())))
        Info = State["branch"]+"   ·   "+State["access"]+("" if State["identity"] else "   ·   Set identity")
        if self._Git_Diff:
            Info = self._Git_Diff[0]
        if self._Git_Busy:
            Info = "Working…"
        Right = Width-5
        if len(Rows)>Capacity:
            for Label,Move in (("›",Capacity),("‹",-Capacity)):
                Right -= 25
                _Button(Right,60,23,Label,lambda M=Move:self._Git_Move(M))
            Right -= 68
            View.Text(Right+61,72,f"{Start+1}/{len(Rows)}",Muted,11,Anchor="rm")
        for Label,Action in reversed(Tools):
            Right -= min(68,max(42,len(Label)*7+12))
            _Button(Right,60,min(68,max(42,len(Label)*7+12))-3,Label,Action)
        if Right>36:
            View.Text(11,72,Message or Info,Muted,12,Limit=Right-16)
        View.Line(0,86,Width,86)
        if not Rows:
            Empty = {"Changes":"Working tree clean","Graph":"No commits in this scope","Stashes":"No stashed changes","Output":"No Git activity"}
            View.Text(13,105,"No matching rows" if self._Git_Query else Empty[Mode],Muted,12)
        End = Width
        if Mode=="Graph" and self._Git_Selected and not self._Git_Diff:
            End = int(Width*.56) if Width>=670 else 0
            self._Draw_Git_Details(View,End,Width-End,Capacity)
        Visible = Rows[Start:Start+Capacity]
        if Mode=="Graph" and not self._Git_Diff:
            Maximum = max((max([Row["lane"],*Row["outgoing"],*(Item for Edge in Row["edges"] for Item in Edge)]) for Row in Visible),default=1)
            self._Git_Lane_Width = min(130,46+max(0,Maximum-1)*14)
        for Index,Row in enumerate(Visible):
            Y = 100+26*Index
            if self._Git_Diff:
                self._Draw_Git_Line(View,Row,Y,Width)
            elif Mode=="Graph" and End:
                self._Draw_Git_Commit(View,Row,Y,End)
            elif Mode=="Changes":
                self._Draw_Git_File(View,Row,Y,Width)
            elif Mode=="Stashes":
                Name,Separator,Subject = Row.partition("\t")
                View.Button(7,Y-11,99,23,Name,lambda N=Name:self._Git_Stash(N),Tint,Violet,Size=12)
                View.Text(116,Y,Subject,Ink,12,Limit=Width-125)
            elif Mode=="Output":
                Command,Code,Time,Summary = Row
                View.Text(10,Y,f"{Code}   {Time} ms",Violet if not Code else "#DC645D",11,Mono=True)
                View.Text(114,Y,Command+"   "+Summary.replace("\n"," "),Ink,12,Limit=Width-166)
                View.Button(Width-47,Y-11,42,22,"Copy",lambda R=Row:self._Git_Copy(str(R)),Pale,Size=11)

    def _Draw_Git_Commit(self, View, Row, Y, Width):
        Hover = View.Action(3,Y-13,Width-40,26,lambda:self._Guard(lambda:self._Git_Details(Row)))
        if Hover or self._Git_Selected and self._Git_Selected[0]["commit"]==Row["commit"]:
            View.Draw_Box(3,Y-12,Width-6,25,Tint,4)
        Lane = self._Git_Lane_Width
        if not self._Git_Query and not self._Git_Filter_File:
            _Connections(View,Row,Y,Lane)
        else:
            View.Draw_Box(14,Y-4,8,8,Violet,4)
        Right = Width-38
        if Width>600:
            Right -= 94
            View.Text(Right,Y,Row["date"],Muted,11)
            Right -= 102
            View.Text(Right,Y,Row["author"],Muted,12,Limit=95)
        if Width>310:
            Right -= 70
            View.Text(Right,Y,Row["commit"][:8],Muted,11,Mono=True)
        if Row["labels"] and Right-Lane>130:
            Size = min(205,(Right-Lane)//2,len(Row["labels"])*7+19)
            View.Draw_Box(Lane,Y-10,Size,20,"#DDF7ED" if "HEAD" in Row["labels"] else Tint,5)
            View.Text(Lane+6,Y,Row["labels"],Ink,11,True,Limit=Size-10)
            Lane += Size+7
        View.Text(Lane,Y,Row["subject"] or "(no subject)",Ink,12,Limit=Right-Lane-4)
        View.Button(Width-34,Y-11,28,22,"…",lambda:self._Git_Commit_Menu(Row),Pale,Tip="Commit actions")

    def _Draw_Git_Details(self, View, X, Width, Capacity):
        Row,(Record,Files,Before) = self._Git_Selected
        View.Line(X,87,X,View._Canvas_Height)
        def _Close():
            self._Git_Selected = None
            View.Redraw()
        def _Move():
            self._Git_Offset += max(1,Capacity-2)
            if self._Git_Offset>=len(Files):
                self._Git_Offset = 0
            View.Redraw()
        View.Text(X+10,100,Row["commit"][:8]+"   "+Record.split("\n")[0],Violet,11,True,Limit=Width-108)
        View.Button(X+Width-32,89,25,22,"×",_Close,Pale)
        View.Button(X+Width-62,89,25,22,"…",lambda:self._Git_Commit_Menu(Row),Pale)
        if len(Files)>max(1,Capacity-2):
            View.Button(X+Width-92,89,25,22,"›",_Move,Pale)
        if Capacity>=3:
            View.Button(X+6,114,Width-12,23,Row["subject"],lambda:self._Review("Commit",Record.splitlines()),Pale,Size=12,Tip=Record)
        if not Files:
            View.Text(X+10,151,"No project files changed",Muted,12)
        for Index,(Added,Deleted,File) in enumerate(Files[self._Git_Offset:self._Git_Offset+max(1,Capacity-2)]):
            Y = (152 if Capacity>=3 else 126)+Index*26
            if View.Action(X+4,Y-12,Width-8,24,lambda F=File:self._Guard(lambda:self._Git_Patch(F,"Commit",Row["commit"],Before))):
                View.Draw_Box(X+4,Y-12,Width-8,24,Tint,4)
            View.Text(X+10,Y,"+"+Added+"  −"+Deleted,Violet,11,Mono=True)
            View.Text(X+88,Y,File,Ink,12,Limit=Width-98)

    def _Draw_Git_File(self, View, Row, Y, Width):
        Name,Status,File = Row
        if not File:
            View.Draw_Box(5,Y-11,Width-10,23,Pale,4)
            View.Text(14,Y,Name+"    "+str(Status),Violet,12,True)
            return
        Action = self._Git_Resolve if Name=="Conflicts" else lambda F:self._Git_Patch(F,Name)
        if View.Action(5,Y-12,Width-92,24,lambda:self._Guard(lambda:Action(File))):
            View.Draw_Box(5,Y-12,Width-92,24,Tint,4)
        View.Text(16,Y,Status,Violet,12,True)
        View.Text(50,Y,File,Ink,12,Limit=Width-145)
        if Name!="Conflicts":
            View.Button(Width-80,Y-11,33,22,"−" if Name=="Staged" else "+",lambda:self._Guard(lambda:self._Git_Stage(File,Name)),Pale)
        View.Button(Width-42,Y-11,34,22,"…",lambda:self._Git_File(File,Name),Pale,Tip="File actions")
