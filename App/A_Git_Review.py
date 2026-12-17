"""Review and resolve saved text in the same Designer window."""

import ast
import os
import re
import tempfile

import UI
from App.A_Git_History import Aligned_Diff
from App.A_Panel import Panel, Ink, Muted, Pale, Stroke, Violet, White
from Lib.L_Project import Project_Sources, Read_Project

_Markers = re.compile(r"^<{7} [^\n]*\n(.*?)(?:^\|{7} [^\n]*\n(.*?))?^={7}\n(.*?)^>{7} [^\n]*(?:\n|$)",re.M|re.S)

def Merge_Section(Text, Number, Mode):
    Regions = list(_Markers.finditer(Text))
    if not Regions:
        raise ValueError("No marked sections left.")
    Match = Regions[Number%len(Regions)]
    Local,Base,Incoming = Match.groups()
    Choice = {"Ours":Local,"Theirs":Incoming,"Both":Local+Incoming,"Base":Base}[Mode]
    if Choice is None:
        raise ValueError("The conflict has no inline base. Review the ancestor pane.")
    return Text[:Match.start()]+Choice+Text[Match.end():]

def _Both(Text):
    return re.sub(r"^<{7} [^\n]*\n(.*?)(?:^\|{7} [^\n]*\n.*?)?^={7}\n(.*?)^>{7} [^\n]*(?:\n|$)",r"\1\2",Text,flags=re.M|re.S)

def _Replace(Target, Expected, Data):
    with tempfile.NamedTemporaryFile(dir=Target.parent,delete=False) as Stream:
        Stream.write(Data)
    try:
        if Target.is_symlink() or Target.read_bytes()!=Expected:
            raise ValueError("File changed on disk. Refresh before resolving.")
        os.chmod(Stream.name,Target.stat().st_mode)
        os.replace(Stream.name,Target)
    finally:
        if os.path.exists(Stream.name):
            os.unlink(Stream.name)

class Git_Review_Mixin:
    def _Git_Stage(self, File, Group):
        if Group=="Staged":
            Command = ["rm","--cached"] if self._Git_State["unborn"] else ["restore","--staged"]
        else:
            Command = ["add"]
        self._Git_Write([*Command,"--",File])

    def _Git_File(self, File, Group="Changes"):
        Name = "main.py" if File=="Main.py" else File.removeprefix("Scripts/")
        Rows = [("Copy path",File,lambda:self._Git_Copy(File))]
        if hasattr(self,"_Document") and Name in Project_Sources(self._Document):
            Rows.append(("Open project code",Name,lambda:self._Jump(Name)))
        if Group=="Conflicts":
            Rows.insert(0,("Resolve conflict","Compare stages and edit",lambda:self._Git_Resolve(File)))
        else:
            Rows[:0] = [("Side by side",Group,lambda:self._Git_Patch(File,Group)),
                        ("Unstage file" if Group=="Staged" else "Stage file",File,lambda:self._Git_Stage(File,Group))]
        if Group=="Changes":
            Rows.append(("Discard unstaged changes","Restore file from index",lambda:self._Git_Danger(["restore","--worktree","--",File],"Discard unstaged edits to "+File)))
        self._Menu(File,Rows)

    def _Git_Patch(self, File, Mode, Commit="", Before=""):
        Repo = self._Repository
        def _Show(Text):
            self._Git_Diff = (Mode+"   /   "+File,Aligned_Diff(Text) or [("@","No text differences","")],self._Git_Scroll,Text)
            self._Git_Scroll = self._Git_Offset = 0
            self._Output.Redraw()
        self._Git_Job(lambda:Repo.Patch(File,Mode,Commit,Before),_Show)

    def _Git_Diff_Tools(self):
        def _Back():
            self._Git_Scroll = self._Git_Diff[2]
            self._Git_Diff = None
            self._Git_Offset = 0
            self._Output.Redraw()
        def _Move(Step):
            self._Git_Offset = max(0,self._Git_Offset+Step)
            self._Output.Redraw()
        def _Jump(Step):
            Positions = [Index for Index,Row in enumerate(self._Git_Diff[1]) if Row[0]=="@"]
            if Positions:
                Order = Positions if Step>0 else Positions[::-1]
                self._Git_Scroll = next((Item for Item in Order if (Item-self._Git_Scroll)*Step>0),Order[0])
                self._Output.Redraw()
        return [("Back",_Back),("←",lambda:_Move(-15)),("→",lambda:_Move(15)),
                ("Prev",lambda:_Jump(-1)),("Next",lambda:_Jump(1)),("Patch",lambda:self._Review(self._Git_Diff[0],self._Git_Diff[3].splitlines()))]

    def _Draw_Git_Line(self, View, Row, Y, Width):
        Kind,Left,Right = Row
        Half = Width//2
        if Kind=="@":
            View.Draw_Box(3,Y-12,Width-6,24,Pale,3)
            View.Text(11,Y,Left,Violet,11,Mono=True,Limit=Width-22)
            return
        for X,Text,Color,Sign in [(0,Left,"#AB3548","−"),(Half,Right,"#096C5A","+")]:
            if Kind=="-":
                View.Draw_Box(X+2,Y-12,Half-4,24,"#FFF1D7" if not X else "#DDF7ED",3)
                View.Text(X+7,Y,Sign,Color,12,True)
            View.Text(X+21,Y,Text.expandtabs(4)[self._Git_Offset:],Color if Kind=="-" else Ink,12,Mono=True,Limit=Half-29)
        View.Line(Half,Y-13,Half,Y+13)

    def _Git_Resolve(self, File):
        Repo = self._Repository
        Project = self._Path
        def _Loaded(Value):
            (Data,Sides,Text),Base = Value
            def _Save(Result):
                if self._Path!=Project or self._Repository is not Repo or self._Git_Busy or any(self._Project_Dirty(Index) for Index in range(len(self._Projects))):
                    raise ValueError("Save open edits and reopen the conflict.")
                if re.search(r"^(?:<{7}|={7}|>{7}|\|{7})(?: |$)",Result,re.M):
                    raise ValueError("Remove all conflict markers before staging.")
                if File.endswith(".py"):
                    ast.parse(Result,filename=File)
                Target = Repo.Require_File(File)
                Output = Result.replace("\n","\r\n").encode() if b"\r\n" in Data else Result.encode()
                _Replace(Target,Data,Output)
                try:
                    if File=="Main.py" or File.startswith(("Screens/","Components/")):
                        Read_Project(Project)
                except Exception:
                    _Replace(Target,Output,Data)
                    raise
                self._Git_Stage(File,"Conflicts")
            self._Git_Text("Resolve   /   "+File,Text,"Choose a side for each conflict or edit the result. Review the complete file before staging.","Save and stage",_Save,Sides=Sides,Base=Base)
        self._Git_Job(lambda:(Repo.Conflict(File),Repo.Ancestor(File)),_Loaded)

    def _Git_Text(self, Title, Default, Hint, Label, Submit, Draft=False, Sides=None, Base=""):
        self._Close_Dialog()
        Width = min(self._Width-26,1040 if Sides else 670)
        Height = min(self._Height-32,690 if Sides else 345)
        Top = Height//2+32 if Sides else 80
        Project = self._Path
        Error = ""
        Current = 0
        Views = []
        def _Move(Step):
            nonlocal Current
            Items = list(_Markers.finditer(Field.Get()))
            if Items:
                Current = (Current+Step)%len(Items)
                Match = Items[Current]
                Native = getattr(Field,"_Editor",None) or Field._Textarea
                Native.SetSelection(Match.start(),Match.end())
                Native.ShowPosition(Match.start())
                for Side,Snippet in zip(Views,Match.groups()):
                    At = Side.Get().find(Snippet) if Snippet else -1
                    if At>=0:
                        Side._Textarea.SetSelection(At,At+len(Snippet))
                        Side._Textarea.ShowPosition(At)
            View.Redraw()
        def _Use(Mode):
            nonlocal Current
            Field.Set(Merge_Section(Field.Get(),Current,Mode))
            Current = min(Current,max(0,len(list(_Markers.finditer(Field.Get())))-1))
            _Move(0)
        def _Cancel():
            if Draft:
                self._Git_Drafts[Project] = Field.Get()
            self._Close_Dialog()
        def _Save():
            nonlocal Error
            try:
                if self._Path!=Project:
                    raise ValueError("The active project changed.")
                if Draft:
                    self._Git_Drafts[Project] = Field.Get()
                Submit(Field.Get())
                if self._Dialog is View:
                    self._Close_Dialog()
            except Exception as Problem:
                Error = str(Problem)
                self._Log(Error)
                View.Redraw()
        def _Draw(View):
            View.Draw_Box(0,0,Width,Height,White,8,Stroke)
            View.Text(18,24,Title,Ink,16,True,Limit=Width-35)
            View.Text(18,53,Hint,Muted,12,Limit=Width-35)
            if Sides:
                for Index,Caption in enumerate(("Ours","Theirs","Both","Base")):
                    View.Button(17+Index*82,Top-33,78,26,Caption,lambda Mode=Caption:self._Guard(lambda:_Use(Mode)),Pale)
                View.Button(353,Top-33,76,26,"Previous",lambda:_Move(-1),Pale,Size=11)
                View.Button(433,Top-33,62,26,"Next",lambda:_Move(1),Pale,Size=11)
                if hasattr(View,"_Result"):
                    Count = len(list(_Markers.finditer(View._Result.Get())))
                    View.Text(505,Top-20,(str(Current%Count+1)+" of "+str(Count) if Count else "Resolved")+"   ·   editable result",Violet,12)
                for Index,Caption in enumerate(("Current","Common ancestor","Incoming")):
                    View.Text(18+Index*((Width-28)//3),80,Caption,Ink,12,True)
            View.Text(18,Height-69,Error,"#B33342",12,Limit=Width-36)
            View.Button(18,Height-49,92,32,"Cancel",_Cancel,Pale)
            View.Button(Width-250,Height-49,232,32,Label,_Save,Violet,White,True)
        View = self._Dialog = Panel(self._Host,(self._Width-Width)//2,(self._Height-Height)//2,Width,Height,_Draw)
        def _Text(X,Y,W,H,Value,Disabled=False):
            return UI.Text(View,Left=X,Top=Y,Width=W,Height=H,Value=Value,Disable=Disabled,
                           Font_Family="Consolas",Background=self._Theme.Surface(Pale),
                           Foreground=self._Theme.Foreground(Ink),Border_Size=1,Border_Color=self._Theme.Surface(Stroke)).Create()
        if Sides:
            for Index,Value in enumerate((Sides[0],Base,Sides[1])):
                Views.append(_Text(17+Index*((Width-28)//3),94,(Width-28)//3-6,Top-134,Value,True))
        if Sides and Title.endswith(".py"):
            Field = UI.Code(View,Left=17,Top=Top,Width=Width-34,Height=Height-Top-85,Language="Python",Value=Default,**self._Theme.Editor_Colors()).Create()
        else:
            Field = _Text(17,Top,Width-34,Height-Top-85,Default)
        View._Result = Field
        if Sides:
            View._Move_Section,View._Use_Section = _Move,_Use
            Field.Bind(On_Change=lambda Event:View.Redraw())
            View.Redraw()
        View._Cancel_Git = _Cancel
        Field.Focus()
