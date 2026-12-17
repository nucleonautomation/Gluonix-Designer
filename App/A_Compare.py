"""Side-by-side screen comparison using the shared Designer renderer."""

from copy import deepcopy
from difflib import SequenceMatcher
from itertools import zip_longest

from App.A_Panel import Create_Frame, Ink, Muted, Navy, Pale, Panel, Stroke, Tint, Violet, White
from Lib.L_Project import Project_Sources
from Lib.L_Runtime import Render_Screen
from Lib.L_Transfer import Compare_Pages, Copy_Properties, Copy_Python, Transfer

_Colors = {
    "Changed": ("#FFF1D7", "#905809"), "Same": ("#EEF1F6", Muted),
    "Source only": ("#DDF7ED", "#096C5A"), "Target only": ("#E8E9FF", "#5342C6"),
}

def _Code_Diff(Left, Right):
    A, B = Left.splitlines(keepends=True), Right.splitlines(keepends=True)
    Rows = []
    for Tag, I, J, K, L in SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        for First, Second in zip_longest(range(I, J), range(K, L)):
            Rows.append((Tag, First, A[First] if First is not None else "",
                         Second, B[Second] if Second is not None else ""))
    return Rows

class Compare_Mixin:
    def _Compare_Revision(self, Document, Folder, Label):
        if not self._Apply():
            return
        self._Revision_Source = Document,Folder,Label
        Index = next((Number for Number,Page in enumerate(Document["screens"]) if Page["name"]==self._Page["name"]),0)
        self._Sides = [(-2,Index),(self._Project_Index,self._Screen_Index)]
        self._Compare_Code = self._Changes_Only = False
        self._Compare_File = "main.py"
        self._Comparing = True
        self._Reset_Compare()

    def _Compare(self, Selected=None):
        self._Revision_Source = None
        self._Close_Dialog()
        if not self._Apply():
            return
        Active = self._Project_Index
        self._Sides = [(Active, self._Screen_Index)] * 2
        if len(self._Projects) > 1:
            Other = Selected if Selected is not None and Selected!=Active else (Active-1)%len(self._Projects)
            self._Sides[0] = (Other, self._Project(Other)._Screen_Index)
        elif len(self._Document["screens"]) > 1:
            self._Sides[0] = (Active, (self._Screen_Index - 1) % len(self._Document["screens"]))
        elif self._Saved:
            self._Sides[0] = (-1, 0)
        else:
            self._Log("Open a second project or add a screen to compare.")
            return self._Open()
        self._Compare_Code = self._Changes_Only = False
        self._Compare_File = "main.py"
        self._Comparing = True
        self._Reset_Compare()

    def _Reset_Compare(self):
        self._Marked = set()
        self._Details = {}
        self._Compare_Page = 0
        self._Compare_Error = ""
        self._Show_Compare()

    def _Side(self, Side):
        Project, Index = self._Sides[Side]
        if Project==-2:
            Document,Folder,Label = self._Revision_Source
            return Document,Document["screens"][Index],Folder
        Tab = self if Project == -1 else self._Project(Project)
        Document = self._Saved if Project == -1 else Tab._History._Document
        return Document, Document["screens"][Index], Tab._Path.parent if Tab._Path else self._Folder

    def _Show_Compare(self):
        self._Close_Dialog()
        self._Selector = None
        Left, First, Folder = self._Side(0)
        Right, Second, Destination = self._Side(1)
        if self._Compare_Code:
            Sources, Targets = Project_Sources(Left), Project_Sources(Right)
            self._Compare_Files = list(dict.fromkeys([*Sources, *Targets]))
            if self._Compare_File not in self._Compare_Files:
                self._Compare_File = "main.py"
            A = Sources.get(self._Compare_File, {}).get("code", "")
            B = Targets.get(self._Compare_File, {}).get("code", "")
            self._Diff = []
            self._Changed_Lines = 0
            Columns = max(18, (self._Width // 2 - 82) // 8)
            for Tag, I, Line, J, Other in _Code_Diff(A, B):
                self._Changed_Lines += int(Tag != "equal")
                Line, Other = Line.rstrip("\r\n").expandtabs(4), Other.rstrip("\r\n").expandtabs(4)
                for Offset in range(0, max(1, len(Line), len(Other)), Columns):
                    self._Diff.append((Tag, I, Line[Offset:Offset + Columns], J, Other[Offset:Offset + Columns]))
            self._Can_Copy_File = self._Compare_File in Sources and self._Sides[0][0] != self._Sides[1][0]
        else:
            self._Diff = Compare_Pages(First, Second)
        self._Compare_Y = max(274, min(self._Height - 266, int(self._Height * 0.58)))
        self._Dialog = Panel(self._Host, 0, 0, self._Width, self._Height, self._Draw_Compare, Pale)
        self._Dialog.Bind(On_Mouse_Wheel=lambda Event: self._Wheel(Event, "_Compare_Page", self._Dialog))
        if not self._Compare_Code:
            for Side, Page, Directory in ((0, First, Folder), (1, Second, Destination)):
                from Lib.L_Design import Theme_Page, Responsive_Page
                Page = Theme_Page(Left if Side == 0 else Right, Page)
                W, H = Page["props"]["Width"], Page["props"]["Height"]
                Page = Responsive_Page(Page,(W,H))
                Scale = min(1, (self._Width // 2 - 76) / W, (self._Compare_Y - 161) / H)
                Width, Height = max(1, round(W * Scale)), max(1, round(H * Scale))
                X = self._Width * (1 + 2 * Side) // 4 - Width // 2
                Y = 124 + (self._Compare_Y - 147 - Height) // 2
                Board = Create_Frame(self._Dialog, X, Y, Width, Height, Page["props"]["Background"])
                Items = Render_Screen(Page, Board, Scale, True, Directory)
                for Key, Item in Items.items():
                    Item.Bind(On_Click=lambda Event, ID=Key, I=Side: self._Preview_Select(ID, I))

    def _End_Compare(self):
        self._Comparing = False
        self._Close_Dialog()
        self._Selector = None
        self._Refresh()

    def _Compare_Mode(self, Code):
        if self._Compare_Code != Code:
            self._Compare_Code = Code
            self._Changes_Only = False
            self._Reset_Compare()

    def _Swap(self):
        self._Sides.reverse()
        self._Reset_Compare()

    def _Compare_Choices(self, Side):
        Choices = []
        if Side == 2:
            for Name in self._Compare_Files:
                Left = Project_Sources(self._Side(0)[0]).get(Name)
                Right = Project_Sources(self._Side(1)[0]).get(Name)
                Status = "Target only" if not Left else "Source only" if not Right else "Same" if Left["code"] == Right["code"] else "Changed"
                Choices.append((Name, Name, Status))
        else:
            Projects = list(range(len(self._Projects)))
            if not Side and self._Saved:
                Projects.append(-1)
            if not Side and getattr(self,"_Revision_Source",None):
                Document,Folder,Label = self._Revision_Source
                Choices.extend(((-2,Index),Label+"   /   "+Page["name"],"Earlier revision") for Index,Page in enumerate(Document["screens"]))
            for Index in Projects:
                Tab = self if Index == -1 else self._Project(Index)
                Document = self._Saved if Index == -1 else Tab._History._Document
                Label = "Saved copy" if Index == -1 else f"Tab {Index + 1}"
                for I, Page in enumerate(Document["screens"]):
                    Key = (Index, I)
                    if Key != self._Sides[1 - Side]:
                        Choices.append((Key, Document["title"] + "   /   " + Page["name"],
                                        Label + "   ·   " + str(Tab._Path or "Unsaved project")))
        return Choices

    def _Choose_Side(self, Side):
        Choices = self._Compare_Choices(Side)
        self._Choice_Page = 0
        def _Close():
            if self._Selector:
                self._Selector.Delete()
                self._Selector = None
        def _Choose(Key):
            if Side == 2:
                self._Compare_File = Key
            else:
                self._Sides[Side] = Key
            self._Reset_Compare()
        def _Draw(View):
            View.Draw_Box(0, 0, 494, 360, White, 8, "#ACB7D2")
            View.Text(22, 28, ("Source screen", "Target screen", "Python file")[Side], Ink, 17, True)
            First = self._Pager(View, "_Choice_Page", len(Choices), 5, 15)
            for I, (Key, Title, Detail) in enumerate(Choices[First:First + 5]):
                Y = 52 + I * 50
                Hover = View.Choice((14,Y,465,48),Key,lambda Value=Key:_Choose(Value)) or View._Choice==Key
                View.Draw_Box(14, Y, 465, 48, Tint if Hover else Pale, 5)
                View.Text(25, Y + 15, Title, Ink, 13, True, Limit=440)
                View.Text(25, Y + 34, Detail, Muted, 11, Limit=440)
            View.Button(17,311,90,32,"Cancel",_Close,Pale)
            if View._Choice is not None:
                View.Button(360,311,112,32,"Open",lambda:_Choose(View._Choice),Violet,White,True)
        _Close()
        self._Selector = Panel(self._Dialog, (self._Width - 494) // 2, (self._Height - 360) // 2, 494, 360, _Draw)
        self._Selector.Navigation(_Close)

    def _Compare_Limit(self):
        if self._Compare_Code:
            return max(1, (self._Height - 235) // 23)
        return max(1, (self._Height - self._Compare_Y - 142) // 31)

    def _Visible_Rows(self):
        if not self._Changes_Only:
            return self._Diff
        if self._Compare_Code:
            return [Row for Row in self._Diff if Row[0] != "equal"]
        return [Row for Row in self._Diff if Row[3] != "Same"]

    def _Filter_Compare(self):
        self._Changes_Only = not self._Changes_Only
        self._Compare_Page = 0
        self._Dialog.Redraw()

    def _Preview_Select(self, ID, Side):
        for Index, Row in enumerate(self._Diff):
            if Row[1 + Side] and Row[1 + Side]["id"] == ID:
                if self._Changes_Only and Row[3] == "Same":
                    self._Changes_Only = False
                self._Compare_Page = self._Visible_Rows().index(Row) // self._Compare_Limit()
                if Row[1]:
                    self._Mark(Row[1]["id"])
                self._Dialog.Redraw()
                return

    def _Mark(self, ID):
        self._Marked.symmetric_difference_update([ID])
        self._Compare_Error = ""
        self._Dialog.Redraw()

    def _Next_Detail(self, Name, Count):
        self._Details[Name] = (self._Details.get(Name, 0) + 1) % Count
        self._Dialog.Redraw()

    def _Draw_Compare(self, View):
        Width, Height = self._Width, self._Height
        Middle = Width // 2
        View.Draw_Box(0, 0, Width, 57, Navy)
        View.Text(24, 29, "Compare", White, 19, True)
        for I, Title in enumerate(("Design", "Python")):
            Active = self._Compare_Code == bool(I)
            View.Button(145 + I * 88, 12, 84, 33, Title, lambda Code=bool(I): self._Compare_Mode(Code),
                        "#404E70" if Active else None, White if Active else "#BCC6DD", True)
        self._Theme_Button(View, Width - 127, 12)
        View.Button(Width - 114, 12, 90, 33, "Done", self._End_Compare, "#384662", White, True)
        for Side in range(2):
            Document, Page, Folder = self._Side(Side)
            X = 22 if not Side else Middle + 48
            Width_Box = Middle - 70
            Project = self._Sides[Side][0]
            Label = self._Revision_Source[2] if Project==-2 else "SAVED" if Project == -1 else "SOURCE" if not Side else "TARGET"
            Hover = View.Action(X, 70, Width_Box, 41, lambda I=Side: self._Choose_Side(I))
            View.Draw_Box(X, 70, Width_Box, 41, Tint if Hover else White, 7, Stroke)
            View.Text(X + 14, 91, Label, Violet if not Side else "#117767", 10, True)
            Title = Document["title"] + ("    /    " + Page["name"] if not self._Compare_Code else "")
            View.Text(X + 85, 91, Title, Ink, 14, True, Limit=Width_Box - 122)
            View.Line(X + Width_Box - 24, 89, X + Width_Box - 19, 94, Muted, 2)
            View.Line(X + Width_Box - 19, 94, X + Width_Box - 14, 89, Muted, 2)
            if not self._Compare_Code:
                View.Draw_Box(22 if not Side else Middle + 6, 122, Middle - 28, self._Compare_Y - 144, "#E7ECF5", 7, Stroke)
                View.Text(Middle // 2 + Middle * Side, self._Compare_Y - 10,
                          f'{Page["props"]["Width"]} × {Page["props"]["Height"]} px    ·    {len(Page["nodes"])} controls',
                          Muted, 11, Anchor="mm")
        if self._Sides[0][0] >= 0:
            View.Button(Middle - 35, 73, 70, 35, "Swap", self._Swap, Tint, Violet, True, Size=12)
        Rows = self._Visible_Rows()
        Y = 121 if self._Compare_Code else self._Compare_Y + 4
        View.Draw_Box(0, Y, Width, Height - Y, White)
        View.Line(0, Y, Width, Y)
        if self._Compare_Code:
            View.Button(22, Y + 7, 198, 30, self._Compare_File + "    ›", lambda: self._Choose_Side(2), Pale, Ink, True)
            Count = self._Changed_Lines
            Summary = f"{Count} differing " + ("line" if Count == 1 else "lines")
            View.Text(236, Y + 22, Summary, Muted, 12)
        else:
            View.Text(23, Y + 23, "Screen differences", Ink, 15, True)
            X = 194
            for Status in ("Changed", "Source only", "Target only"):
                Count = sum(Row[3] == Status for Row in self._Diff)
                Fill, Color = _Colors[Status]
                View.Draw_Box(X, Y + 10, 113, 25, Fill, 6)
                View.Text(X + 56, Y + 23, f"{Count}  {Status}", Color, 12, True, "mm")
                X += 120
        View.Button(Width - 269, Y + 8, 146, 29, "Show all" if self._Changes_Only else "Changes only",
                    self._Filter_Compare, Tint if self._Changes_Only else Pale, Violet, True, Size=12)
        Limit = self._Compare_Limit()
        First = self._Pager(View, "_Compare_Page", len(Rows), Limit, Y + 10)
        if self._Compare_Code:
            self._Draw_Lines(View, Rows, First, Limit, Y + 46)
        else:
            self._Draw_Differences(View, Rows, First, Limit, Y + 46)
        if not Rows:
            View.Text(Middle, Y + 100, "No differences to display.", Muted, 14, Anchor="mm")
        self._Compare_Footer(View)


    def _Draw_Differences(self, View, Rows, First, Limit, Y):
        Width = self._Width
        A, B, C = int(Width * .34), int(Width * .54), int(Width * .76)
        View.Draw_Box(0, Y, Width, 27, Pale)
        for X, Label in [(25, "CONTROL"), (A, "PROPERTY"), (B, "SOURCE VALUE"), (C, "TARGET VALUE")]:
            View.Text(X, Y + 14, Label, Muted, 10, True)
        for I, (Name, Source, Target, Status, Changes) in enumerate(Rows[First:First + Limit]):
            Top = Y + 27 + 31 * I
            Marked = Source and Source["id"] in self._Marked
            if Source and Name:
                Hover = View.Action(13, Top, Width - 27, 30, lambda ID=Source["id"]: self._Mark(ID))
                if Hover or Marked:
                    View.Draw_Box(13, Top, Width - 27, 31, Tint if Marked else Pale, 3)
                View.Draw_Box(24, Top + 8, 15, 15, Violet if Marked else White, 4, Violet if Marked else "#AFBAD2")
                if Marked:
                    View.Line(27, Top + 16, 30, Top + 19, White, 2)
                    View.Line(30, Top + 19, 36, Top + 12, White, 2)
            View.Text(50, Top + 16, Name or "Screen", Ink, 12, True, Limit=A - 168)
            Fill, Color = _Colors[Status]
            View.Draw_Box(A - 106, Top + 5, 91, 21, Fill, 5)
            View.Text(A - 61, Top + 16, Status, Color, 11, True, "mm")
            if Changes:
                Index = self._Details.get(Name, 0)
                Key, Left, Right = Changes[Index]
                if len(Changes) > 1:
                    View.Button(B - 74, Top + 3, 63, 25, f"{Index+1}/{len(Changes)}  ›",
                                lambda Key=Name, Count=len(Changes): self._Next_Detail(Key, Count), Pale, Violet, Size=11)
            else:
                Key = "Type"
                Left = Source.get("kind", "Screen") if Source else "—"
                Right = Target.get("kind", "Screen") if Target else "—"
            View.Text(A, Top + 16, Key, Muted, 12, Limit=B - A - (80 if len(Changes) > 1 else 15))
            for X, Value in ((B, Left), (C, Right)):
                View.Text(X, Top + 16, Value, Ink, 12, Limit=C - B - 12, Mono=True)
            View.Line(20, Top + 30, Width - 20, Top + 30)

    def _Draw_Lines(self, View, Rows, First, Limit, Y):
        Width = self._Width // 2
        for I, (Tag, A, Left, B, Right) in enumerate(Rows[First:First + Limit]):
            Top = Y + 23 * I
            for X, Number, Text in ((0, A, Left), (Width, B, Right)):
                if Tag != "equal":
                    View.Draw_Box(X, Top, Width, 23, Pale if Number is None else "#F0EDFF" if X else "#E5F7EE")
                if Number is not None:
                    View.Text(X + 45, Top + 12, Number + 1, Muted, 11, Anchor="rm", Mono=True)
                    View.Text(X + 61, Top + 12, Text.rstrip("\r\n").expandtabs(4), Ink, 12, Limit=Width - 80, Mono=True)
        View.Line(Width, Y, Width, self._Height - 62)

    def _Compare_Footer(self, View):
        W, Y = self._Width, self._Height - 60
        View.Line(0, Y, W, Y)
        if self._Compare_Code:
            Text = "A new Python tab runs with the project. Review shared names and imports."
            View.Button(W - 215, Y + 12, 192, 36, "Copy as new file  →",
                        self._Copy_Compared if self._Can_Copy_File else None, Violet if self._Can_Copy_File else Pale, White, True)
            Limit = W - 252
        else:
            Text = f"{len(self._Marked)} selected    ·    Copy includes children and bound handlers."
            View.Button(W - 369, Y + 12, 149, 36, "Copy screen  →", lambda: self._Copy_Compared(True), Tint, Violet, True)
            View.Button(W - 208, Y + 12, 185, 36, "Copy selected  →",
                        self._Copy_Compared if self._Marked else None, Violet if self._Marked else Pale, White, True)
            Applicable = [Row for Row in self._Diff if Row[1] and Row[1]["id"] in self._Marked]
            if Applicable and all(Row[2] and Row[1]["kind"] == Row[2]["kind"] for Row in Applicable):
                View.Button(W - 550, Y + 12, 169, 36, "Apply properties  →", self._Apply_Compared, Pale, Violet, True)
                Text = f"{len(self._Marked)} selected    ·    Apply keeps existing events."
                Limit = W - 585
            else:
                Limit = W - 410
        View.Text(23, Y + 31, self._Compare_Error or Text, "#AB3548" if self._Compare_Error else Muted, 13, Limit=Limit)

    def _Apply_Compared(self):
        Source, Page, Folder = self._Side(0)
        Target, Other, Destination = self._Side(1)
        Tab, Index = self._Sides[1]
        try:
            Result = Copy_Properties(Page, self._Marked, Folder, Target, Index, Destination)
        except Exception as Error:
            self._Compare_Error = str(Error)
            self._Dialog.Redraw()
            return
        self._Commit_Transfer(Tab, Result)

    def _Copy_Compared(self, Whole=False):
        Source, First, Folder = self._Side(0)
        Target, Second, Destination = self._Side(1)
        Tab, Index = self._Sides[1]
        try:
            if self._Compare_Code:
                Document = deepcopy(Target)
                Name = Copy_Python(Source, Document, self._Compare_File, Folder, Destination)
                Result = Document, Index, [], "Review " + Name + " before running the project."
            else:
                Result = Transfer(Source, self._Sides[0][1], self._Marked, Folder, Target, Index,
                                  Destination, Whole=Whole, Match=True, Same_Project=self._Sides[0][0] == Tab)
        except Exception as Error:
            self._Compare_Error = str(Error)
            self._Dialog.Redraw()
            return
        self._Commit_Transfer(Tab, Result)
        if self._Compare_Code:
            self._Open_Code()
            self._Choose_File(Name)

    def _Commit_Transfer(self, Index, Result):
        Document, Page_Index, Selected, Message = Result
        self._Comparing = False
        if not self._Activate_Project(Index):
            return
        self._Sync_Code()
        self._Close_Code()
        self._Coding = False
        Before = self._Document
        self._History._Document = Document
        self._History.Commit(Before)
        self._Screen_Index = Page_Index
        self._Selected = Selected
        self._Property_Scroll = self._Pan_X = self._Pan_Y = 0
        self._Zoom = 1
        self._Events = False
        self._Layer_Scroll = self._Selection_Scroll()
        self._Refresh()
        self._Log("Copied into " + Document["title"] + ". Undo to reverse this transfer.")
        if Message:
            self._Log(Message)

