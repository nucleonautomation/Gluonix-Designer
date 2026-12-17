"""Designer settings navigation and section-specific controls."""

from App.A_Delivery import Switch
from App.A_Panel import Panel, Create_Entry, Ink, Muted, Pale, Stroke, Tint, Violet, White
from UI.X_Platform import Toolkit
from UI.X_Shell import Shells

class Settings_Window(Panel):
    def __init__(self, Editor):
        self._Editor = Editor
        self._Content = self._Question = None
        self._Sections = [
            ("General","Settings",self._General),
            ("Appearance","Appearance",self._Appearance),
            ("Editor","Code",lambda:Editor._Editor_Preferences(Section=self)),
            ("Application","Native",lambda:Editor._Application_Settings(Section=self)),
            ("Python Environment","Python",self._Python),
            ("Tools & Dependencies","Build",lambda:Editor._Manager(Section=self)),
            ("Terminal","Shell",self._Terminal),
            ("Run & Debug","Run",lambda:Editor._Debug_Preferences(Section=self)),
            ("Performance","Speed",lambda:Editor._Performance_Settings(Section=self)),
            ("Keyboard Shortcuts","Keys",self._Shortcuts)]
        self._Selected_Index = 0
        Width,Height = min(Editor._Width-12,1004),568
        self._Sidebar_Width = Width-782
        super().__init__(Editor._Host,(Editor._Width-Width)//2,(Editor._Height-Height)//2,Width,Height,self._Paint)
        Editor._Dialog = self
        self.Navigation(self._Dismiss)
        self._General()

    def _Dismiss(self):
        if self._Question:
            self._Continue()
        else:
            self.Leave(self._Editor._Close_Dialog)

    def Bind_Escape(self, Fields):
        def _Key(Event):
            if Event.GetKeyCode()==Toolkit.WXK_ESCAPE:
                self._Dismiss()
            else:
                Event.Skip()
        for Field in Fields:
            Field._Input.Bind(Toolkit.EVT_KEY_DOWN,_Key)

    def _Continue(self):
        self._Question.Delete()
        self._Question = None
        self._Content.Show()
        self._Content._Widget.SetFocus()

    def Leave(self, Action):
        if self._Question:
            return
        if not getattr(self._Content,"_Pending",lambda:False)():
            return Action()
        def _Discard():
            self._Continue()
            Action()
        def _Draw(View):
            View.Text(40,77,"Discard unsaved changes?",Ink,19,True)
            View.Text(40,116,"Your edits on this settings page have not been applied.",Muted,14)
            View.Button(40,154,154,36,"Keep editing",self._Continue,Tint,Violet,True,Tip="Keep editing")
            View.Button(208,154,118,36,"Discard",_Discard,"#B33342",White,True,Tip="Discard")
        self._Content.Hide()
        self._Question = Panel(self,self._Sidebar_Width,1,780,566,_Draw)
        self._Question.Navigation(self._Continue)

    def _Select(self, Index):
        if Index==self._Selected_Index:
            return
        def _Open():
            self._Selected_Index = Index
            self._Sections[Index][2]()
            self.Redraw()
        self.Leave(_Open)

    def _Paint(self, View):
        Width,Height = self._Canvas_Width,self._Canvas_Height
        Side = self._Sidebar_Width
        View.Draw_Box(0,0,Width,Height,White,4,"#AEB9D3")
        View.Draw_Box(1,1,Side-1,Height-2,Pale,8)
        View.Line(Side-1,1,Side-1,Height-2)
        View.Text(17,29,"Settings",Ink,19,True)
        for Index,(Name,Icon,Open) in enumerate(self._Sections):
            Top = 62+Index*44
            Box = (8,Top,Side-16,39)
            Hover = View.Action(*Box,lambda Number=Index:self._Select(Number))
            View._Tips[Box] = Name
            Active = Index==self._Selected_Index
            if Active or Hover:
                View.Draw_Box(*Box,Tint if Active else White,6)
            if Active:
                View.Draw_Box(8,Top+7,3,25,Violet,1)
            Color = Violet if Active else Ink
            if Side>=202:
                View.Icon(18,Top+11,Icon,Color if Active else Muted)
                View.Text(43,Top+20,Name,Color,13,Active,Limit=Side-54)
            else:
                Words = {"Python Environment":("Python","Environment"),"Tools & Dependencies":("Tools &","Dependencies"),
                         "Keyboard Shortcuts":("Keyboard","Shortcuts")}.get(Name,(Name,))
                for Number,Label in enumerate(Words):
                    View.Text(17,Top+(12 if len(Words)>1 else 20)+16*Number,Label,Color,12,Active,Limit=Side-26)
        View.Line(14,514,Side-14,514)
        View.Button(10,523,Side-20,33,"Help",self._Editor._Open_Help,Pale,Violet,Icon="Help",Tip="Help")

    def Page(self, Width, Draw):
        if self._Content:
            self._Content.Delete()
        def _Paint(View):
            View.Text(24,28,self._Sections[self._Selected_Index][0],Ink,18,True)
            View.Button(Width-53,12,32,32,"×",self._Dismiss,Pale,Muted,Size=18,Tip="Close")
            View.Line(24,55,Width-24,55)
            View.Line(24,504,Width-24,504)
            Draw(View)
        self._Content = Panel(self,self._Sidebar_Width+(780-Width)//2,1,Width,566,_Paint)
        self._Content.Navigation(self._Dismiss)
        return self._Content

    def _Done(self, View):
        View.Button(641,518,115,34,"Done",self._Dismiss,Violet,White,True,Tip="Done")

    def _General(self):
        Editor = self._Editor
        Details = ("Show missing Python modules as you edit.","Remove Scene from the toolbox when its dependencies are missing.",
                   "Look for newer Gluonix packages when Designer opens.","Keep Source Control up to date while you work.")
        def _Toggle(Key,Value):
            Editor._Set_Feature(Key,Value)
            self._Content.Redraw()
        def _Draw(View):
            View.Text(24,81,"Designer preferences",Ink,14,True)
            View.Text(756,81,"Changes take effect immediately",Muted,12,Anchor="rm")
            for Index,(Key,Label,Default) in enumerate(Editor._Feature_Options()):
                Top = 102+Index*67
                Checked = Editor._Preferences.get(Key,Default)
                Switch(View,19,Top,738,Label,Checked,lambda Name=Key,Value=Checked:_Toggle(Name,not Value))
                View.Text(24,Top+42,Details[Index],Muted,12)
                View.Line(24,Top+60,756,Top+60)
            View.Text(24,399,"Workspace",Ink,14,True)
            for Index,(Label,Action) in enumerate((("Panel settings",Editor._Panel_Settings),("Workspace presets",Editor._Presets),
                                                   ("System diagnostics",Editor._Diagnostics))):
                View.Button(24+Index*248,424,236,37,Label,Action,Pale,Violet,True,Tip=Label)
            self._Done(View)
        self.Page(780,_Draw)

    def _Appearance(self):
        Editor = self._Editor
        def _Choose(Dark):
            if Dark!=Editor._Theme.Dark:
                Editor._Toggle_Theme()
                self._Content._Widget.SetFocus()
        def _Draw(View):
            View.Text(24,85,"Designer theme",Ink,14,True)
            View.Text(24,111,"Choose how Designer looks on this computer. Your project keeps its own theme.",Muted,13)
            for Index,Name in enumerate(("Light","Dark")):
                Left = 24+Index*374
                Selected = Editor._Theme.Dark==bool(Index)
                Box = (Left,144,358,188)
                Hover = View.Action(*Box,lambda Dark=bool(Index):_Choose(Dark))
                View._Tips[Box] = Name
                View.Draw_Box(*Box,Tint if Selected else Pale,9,Violet if Selected or Hover else Stroke)
                Base,Side,Line = ("#101827","#25324B","#7083A5") if Index else ("#F2F4FC",White,"#C0CBE0")
                View.Draw_Box(Left+15,159,328,119,Base,5,Stroke,Swatch=True)
                View.Draw_Box(Left+15,159,328,21,"#17213A",4,Swatch=True)
                View.Draw_Box(Left+27,166,52,6,"#AAB8DE",3,Swatch=True)
                View.Draw_Box(Left+296,164,36,10,Violet,3,Swatch=True)
                for X in (Left+16,Left+270):
                    View.Draw_Box(X,181,72,96,Side,Swatch=True)
                    for Row in range(5):
                        View.Draw_Box(X+10,194+Row*15,48-Row%2*14,4,Line,2,Swatch=True)
                View.Draw_Box(Left+117,195,124,68,Side,4,Stroke,Swatch=True)
                View.Draw_Box(Left+130,208,85,6,Line,3,Swatch=True)
                View.Draw_Box(Left+130,221,66,4,Line,2,Swatch=True)
                View.Draw_Box(Left+130,235,45,14,Violet,3,Swatch=True)
                View.Text(Left+18,304,Name,Ink,14,True)
                if Selected:
                    View.Icon(Left+319,296,"Check")
            View.Button(24,384,220,37,"Application themes",Editor._Themes,Pale,Violet,True,Tip="Application themes")
            View.Button(256,384,220,37,"Editor preferences",lambda:self._Select(2),Pale,Violet,True,Tip="Editor preferences")
            self._Done(View)
        self.Page(780,_Draw)

    def _Python(self):
        Editor = self._Editor
        if Editor._Path:
            return Editor._Environment(Section=self)
        def _Draw(View):
            View.Text(24,95,"Current interpreter",Ink,14,True)
            View.Text(24,125,Editor._Interpreter(),Muted,13,Limit=724)
            View.Text(24,185,"Save your project to choose a project interpreter or manage its packages.",Ink,13)
            View.Button(24,212,149,35,"Save project",Editor._Save,Violet,White,True,Tip="Save project")
            self._Done(View)
        self.Page(780,_Draw)

    def _Terminal(self):
        Editor = self._Editor
        Installed = Shells()
        def _Set(Name):
            Editor._Set_Default_Shell(Name)
            self._Content.Redraw()
        def _Draw(View):
            View.Text(24,83,"Default shell",Ink,14,True)
            View.Text(24,108,"Choose a shell for new terminals. Existing sessions keep running.",Muted,13)
            Default = Editor._Preferences.get("shell") or next(iter(Installed),None)
            for Index,(Name,File) in enumerate(Installed.items()):
                Y = 137+Index*53
                Active = Name==Default
                Box = (24,Y,732,47)
                Hover = View.Action(*Box,lambda Value=Name:_Set(Value))
                View._Tips[Box] = Name
                View.Draw_Box(*Box,Tint if Active else Pale if Hover else White,6,Violet if Active else Stroke)
                View.Draw_Box(39,Y+15,16,16,White,8,Violet if Active else Muted)
                if Active:
                    View.Draw_Box(43,Y+19,8,8,Violet,4)
                View.Text(68,Y+24,Name,Ink,13,True,Limit=174)
                View.Text(254,Y+24,Editor._Interpreter() if Name=="Python" else File,Muted,12,Limit=484)
            if Editor._Terminal_Allowed():
                View.Button(24,518,165,34,"New terminal",Editor._Shell_Menu,Pale,Violet,Tip="New terminal")
                View.Button(201,518,165,34,"Terminal sessions",Editor._Session_Menu,Pale,Violet,Tip="Terminal sessions")
            else:
                View.Text(24,535,"Terminal execution is disabled on this web host.",Muted,12)
            self._Done(View)
        self.Page(780,_Draw)

    def _Shortcuts(self):
        Editor = self._Editor
        Rows = [(Label,Keys) for Label,Keys,Action in Editor._Shortcut_Rows()]
        Rows += [(Name,"Ctrl+Alt+"+Letter) for Letter,Name in Editor._Preferences.get("editor_shortcuts",{}).items()]
        Rows = sorted(set(Rows))
        Page = 0
        def _Move(Step):
            nonlocal Page
            Page += Step
            View.Redraw()
        def _Filter(Event):
            nonlocal Page
            Page = 0
            View.Redraw()
        def _Draw(View):
            View.Button(563,70,193,34,"Assign shortcut",Editor._Assign_Key,Pale,Violet,True,Tip="Assign shortcut")
            Terms = Search.Get().casefold().split()
            Matches = [(Name,Keys) for Name,Keys in Rows if all(Word in (Name+" "+Keys).casefold() for Word in Terms)]
            for Index,(Name,Keys) in enumerate(Matches[Page*9:Page*9+9]):
                Y = 119+Index*41
                View.Text(25,Y+20,Name,Ink,13,Limit=359)
                View.Text(754,Y+20,Keys,Violet,12,True,Anchor="rm",Limit=352)
                View.Line(24,Y+40,756,Y+40)
            if not Matches:
                View.Text(24,150,"No matching shortcuts",Muted)
            View.Button(24,518,89,34,"Previous",(lambda:_Move(-1)) if Page else None,Pale,Tip="Previous")
            View.Text(158,535,f"{Page+1} / {max(1,(len(Matches)+8)//9)}",Muted,12,Anchor="mm")
            View.Button(203,518,76,34,"Next",(lambda:_Move(1)) if (Page+1)*9<len(Matches) else None,Pale,Tip="Next")
            self._Done(View)
        View = self.Page(780,_Draw)
        Search = Create_Entry(View,24,70,523,34,"","Find a command or key combination")
        Search.Bind(On_Change=_Filter)
        self.Bind_Escape((Search,))
        Search.Focus()
