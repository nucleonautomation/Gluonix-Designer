"""One activity list per Designer session. Workers only publish small immutable updates."""
from threading import Lock
from time import monotonic
from typing import NamedTuple
from App.A_Panel import Panel, Ink, Muted, Pale, Stroke, Tint, Violet, White, Green

class Progress(NamedTuple):
    Stage: str
    File: str = ""
    Done: int = 0
    Total: int = 0
    Cached: int = 0

    def Percent(self):
        return 100*self.Done//self.Total if self.Total else None

    def Counts(self):
        if not self.Total:
            return ""
        Label = "file" if self.Total==1 else "files"
        Cache = f"   ·   {self.Cached} cached" if self.Cached else ""
        return f"{self.Done:,} / {self.Total:,} {Label}   ·   {self.Total-self.Done:,} left"+Cache

def Elapsed(Duration):
    Minutes,Seconds = divmod(int(Duration),60)
    return f"{Minutes//60}:{Minutes%60:02d}:{Seconds:02d}" if Minutes>=60 else f"{Minutes:02d}:{Seconds:02d}"

class Activity:
    def __init__(self, Title, Project, Stage, Foreground, Cancel):
        self._Title,self._Project = Title,Project
        self._Foreground,self._Cancel = Foreground,Cancel
        self._Started,self._Ended = monotonic(),None
        self._State = "Running"
        self._Progress = Progress(Stage)
        self._Lock = Lock()

    def Report(self, Stage, File="", Done=0, Total=0, Cached=0):
        if not 0<=Cached<=Done<=Total:
            raise ValueError("Invalid file counts.")
        with self._Lock:
            if self._State=="Running":
                self._Progress = Progress(Stage,File,Done,Total,Cached)

    def Finish(self, Error=None, Cancelled=False):
        with self._Lock:
            if self._Ended is not None:
                return
            if Cancelled or self._State=="Stopping":
                self._State = "Cancelled"
            elif Error:
                self._State = "Failed"
                self._Progress = self._Progress._replace(Stage=str(Error)[:240])
            else:
                self._State = "Completed"
            self._Cancel = None
            self._Ended = monotonic()

    def Stop(self):
        with self._Lock:
            Action = self._Cancel
            if not Action or self._State!="Running":
                return
            self._State = "Stopping"
        try:
            Action()
        except Exception:
            with self._Lock:
                if self._Ended is None:
                    self._State = "Running"
            raise

    def Duration(self):
        return (self._Ended or monotonic())-self._Started

    def Visible(self):
        return self._Foreground or self._State=="Failed" or self.Duration()>=.5

    def Color(self):
        return {"Failed":"#AB3548","Completed":"#096C5A","Cancelled":Muted,"Stopping":"#905809"}.get(self._State,Violet)

    def Bar(self, View, Left, Top, Width, Height=5, Dark=False):
        Progress_Value = self._Progress
        Color = Green if Dark else self.Color()
        View.Draw_Box(Left,Top,Width,Height,"#414C68" if Dark else Stroke,Height//2)
        if Progress_Value.Total or self._State=="Completed":
            Size = round(Width*Progress_Value.Done/Progress_Value.Total) if Progress_Value.Total else Width
            if Size:
                View.Draw_Box(Left,Top,Size,Height,Color,Height//2)
                # A full file bar can still be linking or packaging.
                if Size==Width and self._Ended is None:
                    Offset = round((Width-Width//5)*abs(self.Duration()%2-1))
                    View.Draw_Box(Left+Offset,Top,Width//5,Height,"#B2A5FF",Height//2)
        elif self._Ended is None:
            Size = max(6,Width//4)
            Offset = round((Width-Size)*abs(self.Duration()%2-1))
            View.Draw_Box(Left+Offset,Top,Size,Height,Color,Height//2)

class Activities:
    def __init__(self, Owner):
        self._Owner = Owner
        self._Items = []
        self._Popup = None
        self._Timer = False
        self._Last_Output = None
        self._First = 0

    def Start(self, Title, Stage="", Foreground=False, Cancel=None, Project=None):
        Item = Activity(Title,Project or self._Owner._Document["title"],Stage,Foreground,Cancel)
        self._Items.insert(0,Item)
        if not self._Timer:
            self._Timer = True
            self._Owner._Root.After(100,self._Tick)
        return Item

    def _Rows(self):
        # Keep long operations visible even while short editor updates finish.
        Items = [Item for Item in self._Items if Item.Visible()]
        return sorted(Items,key=lambda Item:(Item._Ended is not None,not Item._Foreground if Item._Ended is None else False,-(Item._Ended or Item._Started)))

    def _Tick(self):
        Host = self._Owner
        if not Host._Host or not Host._Host._Widget:
            self._Timer = False
            return
        Rows = self._Rows()
        Active = [Item for Item in self._Items if Item._Ended is None]
        History = [Item for Item in Rows if Item._Ended is not None][:12]
        self._Items = Active+History
        if Rows or self._Popup:
            Host._Status.Redraw()
            if Host._Console_Tab=='Tasks':
                Host._Output.Redraw()
            for Group in Host._Groups:
                if Group._Kind=='Tasks' and getattr(Group,'_Tool',None):
                    Group._Tool.Redraw()
            Item = self._Recent(True)
            # Avoid repainting the entire console unless its visible information changed.
            Key = (Item,Item._Progress,Item._State,int(Item.Duration())) if Item else None
            if Key!=self._Last_Output or Item and not Item._Progress.Total and not Item._Ended:
                self._Last_Output = Key
                if Host._Console_Tab=="Output":
                    Host._Output.Redraw()
            for Group in Host._Groups:
                for Editor in (Group,Group._Peer):
                    Task = getattr(Editor,"_Index_Task",None)
                    if Task and Task.Visible() and (not Task._Ended or monotonic()-Task._Ended<.5) and Editor._Surface:
                        Editor._Header.Redraw()
            if self._Popup and Host._Dialog is self._Popup:
                self._Popup.Redraw()
            else:
                self._Popup = None
        self._Timer = bool(Active or any(monotonic()-Item._Ended<4 for Item in History))
        if self._Timer:
            Host._Root.After(220,self._Tick)

    def _Recent(self, Foreground=False):
        return next((Item for Item in self._Rows() if (not Foreground or Item._Foreground)
                     and (Item._Ended is None or monotonic()-Item._Ended<3)),None)

    def Footer(self, View):
        Item = self._Recent()
        if not Item:
            return False
        Left = 360 if View._Canvas_Width>850 else 136
        Width = View._Canvas_Width-Left-12
        Data = Item._Progress
        Count = sum(Other._Ended is None and Other.Visible() for Other in self._Items)
        More = f"   +{Count-1}" if Count>1 else ""
        State = Data.Stage if Item._State=="Running" else Item._State
        Percent = f"Files {Data.Percent()}%   " if Data.Total else ""
        Time = Percent+Elapsed(Item.Duration())+More+"    ›"
        Over = View.Action(Left,0,Width,26,self.Open)
        if Over:
            View.Draw_Box(Left,2,Width,22,"#394661",5)
        Space = max(50,Width-(304 if Width>370 else 177))
        Label = Item._Title+"   ·   "+State
        if Width>670 and Data.Total:
            Label += f"   ·   {Data.Done:,}/{Data.Total:,}   ·   {Data.Total-Data.Done:,} left"
        View.Text(Left+9,13,Label,White,12,True,Limit=Space)
        if Width>370:
            Item.Bar(View,Left+Width-282,11,100,5,True)
        View.Text(Left+Width-8,13,Time,White,12,Anchor="rm",Mono=True)
        return True

    def Output(self, View):
        Item = self._Recent(True)
        Width = View._Canvas_Width
        if not Item or View._Canvas_Height<123 or Width<285:
            return 0
        Data = Item._Progress
        View.Draw_Box(8,31,Width-16,72,Pale,7,Stroke)
        View.Action(9,32,Width-18,70,self.Open)
        Stage = Data.Stage if Item._State=="Running" else Item._State
        View.Text(20,47,Item._Title+"   ·   "+Stage,Ink,13,True,Limit=Width-175)
        Meter = f"Files {Data.Percent()}%    " if Data.Total else ""
        View.Text(Width-20,47,Meter+Elapsed(Item.Duration()),Item.Color(),12,True,Anchor="rm")
        Item.Bar(View,20,61,Width-40)
        Label = Data.Counts() or Item._Project
        if Data.File:
            Label += "   ·   "+Data.File
        View.Text(20,84,Label,Muted,12,Limit=Width-124)
        View.Text(Width-20,84,"Details  ›",Violet,12,True,Anchor="rm")
        return 77

    def Open(self):
        Host = self._Owner
        Host._Close_Dialog()
        self._First = 0
        self._Page = min(4,max(1,len(self._Rows())),max(1,(Host._Height-145)//112))
        Width = min(534,Host._Width-20)
        Height = 86+self._Page*112
        self._Popup = Host._Dialog = Panel(Host._Host,Host._Width-Width-10,Host._Height-Height-34,Width,Height,self._Draw)
        self._Popup.Navigation(Host._Close_Dialog)

    def _Scroll(self, Step):
        self._First = max(0,min(len(self._Rows())-self._Page,self._First+Step))
        self._Popup.Redraw()

    def _Draw(self, View):
        Host = self._Owner
        Rows = self._Rows()
        Width,Height = View._Canvas_Width,View._Canvas_Height
        View.Draw_Box(0,0,Width,Height,White,9,"#AEB9D3")
        View.Text(19,24,"Background tasks",Ink,17,True)
        View.Text(185,25,f"{sum(Item._Ended is None for Item in Rows)} running",Muted,12)
        View.Button(Width-42,10,30,27,"×",Host._Close_Dialog,Pale,Size=17,Tip="Hide tasks")
        if not Rows:
            View.Text(Width//2,Height//2,"No recent long-running tasks",Muted,13,Anchor="mm")
        self._First = max(0,min(self._First,len(Rows)-self._Page))
        for Index,Item in enumerate(Rows[self._First:self._First+self._Page]):
            Top = 47+Index*112
            Data = Item._Progress
            View.Draw_Box(12,Top,Width-24,104,Pale,8,Stroke)
            View.Text(25,Top+19,Item._Title,Ink,14,True,Limit=Width-230)
            View.Text(Width-112,Top+19,Item._State,Item.Color(),12,True,Anchor="rm")
            View.Text(Width-25,Top+19,Elapsed(Item.Duration()),Muted,12,Anchor="rm",Mono=True)
            Detail = "   ·   ".join(Value for Value in (Data.Stage,Data.File,Item._Project if Data.Total else "") if Value)
            View.Text(25,Top+42,Detail,Muted,12,Limit=Width-50)
            Item.Bar(View,25,Top+59,Width-50,6)
            Counts = f"{Data.Percent()}%   ·   "+Data.Counts() if Data.Total else Item._Project
            View.Text(25,Top+84,Counts,Item.Color(),12,True,Limit=Width-112)
            if Item._Cancel and Item._State=="Running":
                View.Button(Width-94,Top+71,70,25,"Cancel",lambda Task=Item:Host._Guard(Task.Stop),White,"#AB3548",True,Stroke,12)
        View.Button(14,Height-35,108,25,"Show output",lambda:(Host._Close_Dialog(),Host._Show_Output()),Tint,Violet,True,Size=12)
        if len(Rows)>self._Page:
            View.Text(Width-96,Height-22,f"{self._First+1}–{min(self._First+self._Page,len(Rows))} of {len(Rows)}",Muted,12,Anchor="rm")
            View.Button(Width-84,Height-35,30,25,"↑",lambda:self._Scroll(-self._Page),Pale,Violet)
            View.Button(Width-48,Height-35,30,25,"↓",lambda:self._Scroll(self._Page),Pale,Violet)
