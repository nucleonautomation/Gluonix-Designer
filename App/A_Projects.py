"""Project tabs keep separate histories and editor state in a single workspace."""

from types import SimpleNamespace

from App import Designer_Title
from App.A_Panel import Ink, Muted, Pale, Panel, Stroke, Tint, Violet, White
from Lib.L_Project import Create_Project, Project_Sources

_Tab_State = (
    "_Closed_Screens","_Collapsed_Branches","_Explorer_Term","_Origin_File","_Last_Export","_File_Scroll",
    "_History", "_Path", "_Shell_Owner", "_Saved", "_Recovery", "_Last_Backup", "_Selected",
    "_Screen_Index", "_Screen_Views", "_Pan_X", "_Pan_Y", "_Zoom", "_Layer_Scroll",
    "_Property_Scroll", "_Events", "_Coding", "_Active_File", "_Positions", "_Hidden_Files",
    "_Watch","_Rules","_Exceptions","_Pins","_Recent_Files","_Back","_Forward","_Closed_Files","_Results", "_Query", "_Replacement", "_Case", "_Whole", "_Code_Size", "_Search_Position", "_Preview_Target", "_Device", "_Hidden", "_Locked", "_Breakpoints", "_Bookmarks", "_Warnings",
)

class Projects_Mixin:
    def _Project(self, Index):
        return self if Index == self._Project_Index else self._Projects[Index]

    def _Project_Dirty(self, Index):
        Tab = self._Project(Index)
        if Tab._Saved != Tab._History._Document:
            return True
        if Tab is self and self._Code:
            return self._Code.Get() != Project_Sources(self._Document)[self._Active_File]["code"]
        return False

    def _Sync_Title(self):
        Title = Designer_Title(self._Document)
        if self._Root.Title()!=Title:
            self._Root.Title(Title)
        for Group in self._Groups:
            if Group._Floating and Group._Frame and Group._History is self._History:
                Group._Sync_Window_Title()

    def _Project_Title(self, Index):
        Tab = self._Project(Index)
        Title = Tab._History._Document["title"]
        return Title + ("  •" if self._Project_Dirty(Index) else "")

    def _Store_Project(self):
        self._Close_Dialog()
        self._Sync_Code()
        self._Backup(Reschedule=False)
        if self._Results:
            self._Results.Unmount()
        self._Projects[self._Project_Index] = SimpleNamespace(**{Key: getattr(self, Key) for Key in _Tab_State})
        self._Close_Code()

    def _Restore_Project(self, Index):
        self._Project_Index = Index
        Tab = self._Projects[Index]
        for Key in _Tab_State:
            setattr(self, Key, getattr(Tab, Key))
        self._Projects[Index] = None
        if self._Console_Tab=="Search":
            self._Mount_Console()
        self._Tree._Filter.Set(self._Explorer_Term)
        self._Prune_Groups()
        self._Refresh()
        if self._Coding:
            self._Open_Code()
        self._Log("Active project   /   " + self._Document["title"])

    def _Activate_Project(self, Index):
        self._Close_Dialog()
        if Index == self._Project_Index:
            return True
        if not self._Apply():
            return False
        self._Store_Project()
        self._Restore_Project(Index)
        return True

    def _Add_Project(self, Document, File_Path=None, Origin=None):
        if File_Path and self._Activate_Open_Project(File_Path.resolve()):
            return
        if not self._Apply():
            return
        self._Store_Project()
        self._Project_Index = len(self._Projects)
        self._Projects.append(None)
        # A tab has no path before saving, and Save As changes its path.
        self._Shell_Owner = object()
        self._Reset(Document, File_Path, Backup=False)
        self._Origin_File = Origin

    def _Close_Project(self, Index=None, From_List=False):
        Index = self._Project_Index if Index is None else Index
        Active = Index==self._Project_Index
        Tab = self._Project(Index)
        self._Close_Dialog()
        if Active:
            self._Sync_Code()
        Pending = Active and any(Field.Get()!=Old for Field,Old in self._Fields.values())
        def _Remove():
            self._Close_Dialog()
            self._Close_Shells(Tab._Shell_Owner)
            self._Clear_Recovery(Tab._Recovery)
            if Active:
                self._Close_Code()
            if len(self._Projects)==1:
                self._Shell_Owner = object()
                self._Reset(Create_Project(),Backup=False)
                return
            self._Projects.pop(Index)
            if Active:
                self._Restore_Project(min(Index,len(self._Projects)-1))
            else:
                self._Project_Index -= int(Index<self._Project_Index)
                self._Prune_Groups()
                self._Top.Redraw()
            if From_List:
                self._Project_List()
        if not Pending and not self._Project_Dirty(Index):
            _Remove()
            return
        def _Draw(View):
            View.Draw_Box(0, 0, 458, 184, White, 8, Stroke)
            View.Text(22, 30, "Close without saving?", Ink, 18, True)
            View.Text(22, 69, Tab._History._Document["title"], Ink, 14, True, Limit=410)
            View.Text(22, 94, "Discarding also removes this tab’s recovery copy.", Muted, 13)
            View.Button(22, 130, 106, 33, "Keep open", self._Project_List if From_List else self._Close_Dialog, Pale)
            View.Button(286, 130, 150, 33, "Discard changes", _Remove, "#BC3C53", White, True)
        self._Dialog = Panel(self._Host, (self._Width - 458) // 2, (self._Height - 184) // 2, 458, 184, _Draw)

    def _Project_Tabs(self, View, Right):
        Left = self._Projects_Left
        Width = Right-Left-10
        Count = len(self._Projects)
        if Width < 138:
            View.Button(Left, 10, max(39, Width), 32, f"{Count}  v", self._Project_List, "#34415F", White, True)
            return
        Room = min(Count, max(1, (Width - 43) // 140))
        First = max(0, min(self._Project_Index - Room // 2, Count - Room))
        Step = min(213, (Width - 43) // Room)
        for Index in range(First, First + Room):
            Current = Index == self._Project_Index
            X = Left + (Index - First) * Step
            Hover = View.Action(X, 9, Step - 29, 34, lambda I=Index: self._Activate_Project(I))
            if Current or Hover:
                View.Draw_Box(X, 9, Step - 4, 34, "#394866", 6)
            View.Text(X + (Step - 29) // 2, 26, self._Project_Title(Index),
                      White if Current else "#C4CDE1", 12, Current, "mm", Step - 37)
            View.Button(X+Step-29,10,25,32,"×",lambda I=Index:self._Close_Project(I),Foreground=White,Size=16)
            if Current:
                View.Line(X + 3, 44, X + Step - 7, 44, "#948AFF", 2)
        X = Left + Room * Step
        View.Button(X, 10, 39, 32, f"{Count}   ", self._Project_List, "#273653", White, Size=12)
        View.Line(X + 24, 24, X + 28, 28, White, 2)
        View.Line(X + 28, 28, X + 32, 24, White, 2)

    def _Project_List(self):
        self._Close_Dialog()
        self._List_Page = self._Project_Index // 5
        def _Draw(View):
            View.Draw_Box(0, 0, 500, 378, White, 9, Stroke)
            View.Text(21, 27, "Open projects", Ink, 18, True)
            First = self._Pager(View, "_List_Page", len(self._Projects), 5, 14)
            for Row, Index in enumerate(range(First, min(First + 5, len(self._Projects)))):
                Y = 56 + Row * 51
                Current = Index == self._Project_Index
                Tab = self._Project(Index)
                Hover = View.Choice((16,Y,430,48),Index,lambda I=Index:self._Activate_Project(I))
                Chosen = View._Choice==Index
                View.Draw_Box(16,Y,468,48,Tint if Chosen else Pale if Hover else White,5)
                View.Text(28,Y+15,("●  " if Current else "")+self._Project_Title(Index),Violet if Current else Ink,14,True,Limit=403)
                View.Text(28,Y+34,str(Tab._Path or "Unsaved project"),Muted,12,Limit=403)
                View.Button(447,Y+7,32,32,"×",lambda I=Index:self._Close_Project(I,True),Foreground=Muted,Size=16)
            Chosen = View._Choice
            View.Button(18,328,82,32,"Cancel",self._Close_Dialog,Pale)
            View.Button(114,328,102,32,"Compare",lambda:self._Compare(Chosen),Pale)
            if Chosen is not None:
                View.Button(230,328,115,32,"Close project",lambda:self._Close_Project(Chosen,True),Pale)
                View.Button(360,328,120,32,"Open",lambda:self._Activate_Project(Chosen),Violet,White,True)
        self._Dialog = Panel(self._Host,(self._Width-500)//2,(self._Height-378)//2,500,378,_Draw)
        self._Dialog.Navigation(self._Close_Dialog)
