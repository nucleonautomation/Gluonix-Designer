"""Designer layout commands and event handlers."""

import webbrowser
import UI
from copy import deepcopy
from pathlib import Path

from App.A_Scrolling import Scroll_List
from App.A_Panel import (
    Green,
    Panel,
    Refresh_Theme,
    Stroke,
    Ink,
    Muted,
    Pale,
    Tint,
    Violet,
    White,
)
from Lib.L_Project import (
    Geometry_Keys,
    Widget_Groups,
    Tree_Rows,
    Widget_Paths,
)

class Command_Error(str):
    """Keep full details with the one-line summary until it leaves Output."""
    def __new__(Class, Message, Details):
        Summary = super().__new__(Class,"Error   /   "+Message.splitlines()[0])
        Summary._Details = Details
        return Summary

class Layout_Mixin:
    def _Footer(self, Panel_View):
        Panel_View._Drawing.ellipse((14, 10, 20, 16), fill=Green)
        if getattr(self, "_Agent", None):
            Panel_View.Button(25,2,102,22,"MCP " + self._Agent._Mode,self._Agent_Menu,Foreground=White,Size=11,Tip="Manage agent access")
        else:
            Panel_View.Text(28, 13, self._Backend_Name + " designer", White, 12)
        if self._Activities.Footer(Panel_View):
            if Panel_View._Canvas_Width>850:
                self._Branch_Status(Panel_View)
            return
        self._Branch_Status(Panel_View)
        self._Selection_Status(Panel_View)

    def _Branch_Status(self, Panel_View):
        State = self._Git_State if self._Git_Path==self._Path else None
        Branch = State["branch"] if State else "Git"
        Environment = Path(self._Interpreter()).parent.name
        Panel_View.Button(133,2,220,22,Branch[:22]+"  ·  "+Environment[:10],lambda:self._Guard(self._Git),Foreground=White,Size=11,Tip=Branch+"   /   "+self._Interpreter())

    def _Selection_Status(self, Panel_View):
        if self._Coding and self._Code:
            Editor = self._Code._Editor
            Start, End = Editor.GetSelection()
            Text = Editor.GetValue()
            Line = Text.count("\n", 0, Start) + 1
            Column = Start - Text.rfind("\n", 0, Start)
            Status = f"Ln {Line}    Col {Column}    Sel {End - Start}    {len(Text)} characters"
            Panel_View.Text(365, 13, "Main.py" if self._Active_File == "main.py" else self._Active_File, "#CBCFE9", 12, Limit=max(20,Panel_View._Canvas_Width - 710))
            Panel_View.Text(Panel_View._Canvas_Width - 16, 13, Status, White, 12, Anchor="rm", Mono=True)
            return
        Panel_View.Text(
            365,
            13,
            (f"{len(self._Selected)} selected   /   " if len(self._Selected)>1 else "")+Widget_Paths(self._Document)[self._Node["id"]],
            "#CBCFE9",
            12,
            Limit=max(20,Panel_View._Canvas_Width - 710),
        )
        Node = self._Node["props"]
        Panel_View.Text(
            Panel_View._Canvas_Width - 16,
            13,
            getattr(self,"_Gap_Text","") or "  ".join(Key_Name + " " + str(Node[Key_Name]) for Key_Name in Geometry_Keys if Key_Name in Node),
            "#DBE2FA",
            12,
            Anchor="rm",
            Mono=True,
        )

    def _Open_Help(self):
        Manual = Path(__file__).resolve().parents[1] / "Help" / "index.html"
        if not Manual.is_file():
            self._Log("Missing Help/index.html. Run Docs/Build_Help.py.")
        elif self._Backend == "WB":
            self._Root._App.ops.append(["designer-help", self._Theme.Name])
        else:
            webbrowser.open(Manual.as_uri() + "?theme=" + self._Theme.Name)

    def _Toggle_Theme(self):
        self._Theme.Toggle()
        self._Host.Config(Background=self._Theme.Surface(Stroke))
        Refresh_Theme(self._Host)
        for Group in self._Groups:
            if Group._Surface:
                Group._Surface.Config(Background=self._Theme.Surface(Pale))
                Refresh_Theme(Group._Surface)
            if Group._Code:
                Group._Code.Config(Value=Group._Code.Get(),**self._Theme.Editor_Colors())
        if self._Code:
            self._Code.Config(Value=self._Code.Get(), **self._Theme.Editor_Colors(self._Preferences.get("editor_theme")))
            self._Code._Editor.SetFocus()
            self._Last_Mark = None
            self._Mark_Editor()
        try:
            self._Theme.Save()
        except OSError as Error:
            self._Log("Could not remember the theme. " + str(Error))

    def _Theme_Button(self, View, Right, Top):
        Width = 34
        Left = Right - Width
        Hover = View.Action(Left, Top, Width, 32, self._Toggle_Theme)
        View._Tips[(Left,Top,Width,32)] = "Switch to light theme" if self._Theme.Dark else "Switch to dark theme"
        Fill = "#394661" if Hover else "#273653"
        View.Draw_Box(Left, Top, Width, 32, Fill, 6)
        X, Y = Left + 17, Top + 16
        Drawing = View._Drawing
        if self._Theme.Dark:
            Color = "#FFD38A"
            Drawing.ellipse((X - 4, Y - 4, X + 4, Y + 4), fill=Color)
            for A, B in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1)):
                Start, End = (5, 6) if A and B else (7, 9)
                View.Line(X + A * Start, Y + B * Start, X + A * End, Y + B * End, Color, 1)
        else:
            Drawing.ellipse((X - 7, Y - 7, X + 7, Y + 7), fill="#D4CEFF")
            Drawing.ellipse((X - 2, Y - 9, X + 9, Y + 2), fill=self._Theme.Surface(Fill))
        return Left

    def _Header(self, Panel_View):
        Panel_View.Action(8, 5, 130, 42, self._Studio)
        Panel_View.Brand()
        Panel_View.Text(53, 18, "Gluonix", White, 15, True)
        Panel_View.Text(53, 35, "Designer", "#C6CDFA", 12, True)
        Panel_View.Line(140, 15, 140, 37, "#414B65")
        Width = Panel_View._Canvas_Width
        X = 148
        for Label,Function in [("New",self._New),("Open",self._Open),("Save",self._Save),("Export",self._Export),
                               ("Save as",lambda:self._Save(True)),("Help",self._Open_Help),("Settings",self._Open_Settings)]:
            Size = (69 if len(Label)<5 else 83) if Width>=1160 else 42
            if Label=="Settings":
                Size = 90 if Width>=920 else 42
            Panel_View.Button(X,10,Size-1,32,Label if Size>42 else "",Function,Foreground=White,Icon=Label,Size=12)
            X += Size
        if Width>=1310:
            Panel_View.Button(X,10,68,32,"Build",lambda:self._Guard(self._Build_Menu),Foreground=White,Icon="Build",Size=12,Tip="Build application")
            X += 69
        self._Projects_Left = X+5
        Running = self._Runner.Running()
        Play_Left = Width-55
        Theme_Left = self._Theme_Button(Panel_View,Play_Left-(52 if Running else 10),10)
        self._Project_Tabs(Panel_View,Theme_Left)
        Icon,Tip,Action = "Run","Play · "+self._Target_Label(),self._Run
        if Running:
            if self._Runner._Preparing:
                Tip,Action = "Preparing preview",None
            elif self._Runner.Suspended():
                Tip,Action = "Resume preview",self._Resume_Preview
            elif getattr(self,"_Paused",False):
                Tip,Action = "Continue debugging",lambda:self._Debug_Send("continue")
            else:
                Icon,Tip,Action = "Pause","Pause preview",self._Pause_Preview
            Panel_View.Button(Play_Left-42,9,38,34,"",self._Stop_Preview,"#C24260",White,Icon="Stop",Tip="Stop preview")
        Panel_View.Button(Play_Left,9,38,34,"",Action,Violet if Action else "#394661",White,Icon=Icon,Tip=Tip)

    def _Draw_Tools(self, Panel_View):
        if self._Coding:
            Panel_View.Button(12,5,113,31,"Insert code",self._Open_Picker,Violet,White,True,Icon="Code",Tip="Insert code   Ctrl+Space")
            Panel_View.Button(130,5,96,31,"Widget code",self._Widget_Code,Tint,Violet,True,Size=12,Tip="Go to selected widget code")
            Panel_View.Line(230, 10, 230, 31)
            Panel_View.Button(241, 5, 60, 31, "Undo", self._Step,Size=11,Icon="Undo")
            Panel_View.Button(302, 5, 60, 31, "Redo", lambda: self._Step(True),Size=11,Icon="Redo")
            Panel_View.Line(374, 10, 374, 31)
            Panel_View.Button(389, 5, 104, 31, "On_Start", self._Startup, Tint, Violet, True,Size=12,Icon="Run")
            Panel_View.Line(507, 10, 507, 31)
            Panel_View.Button(520, 5, 34, 31, "−", lambda: self._Font_Step(-1), Pale, Size=17)
            Panel_View.Text(579, 21, str(self._Code_Size) + " px", Muted, 12, Anchor="mm")
            Panel_View.Button(604, 5, 34, 31, "+", lambda: self._Font_Step(1), Pale, Size=16)
            Panel_View.Button(652, 5, 112, 31, "Check syntax", self._Check_Python, Pale, Ink, True,Size=12,Icon="Check")
            Panel_View.Button(772,5,108,31,"Show widget",self._Show_Widget_At_Caret,Tint,Violet,True,Size=12,Tip="Show widget in Design")
            if Panel_View._Canvas_Width<990:
                return
            Panel_View.Button(888,5,96,31,"Studio  +",self._Studio,Tint,Violet,True,Size=12,Icon="Studio")
            if Panel_View._Canvas_Width<1130:
                return
            File = "Main.py" if self._Active_File == "main.py" else self._Active_File
            if Panel_View._Canvas_Width>=1260:
                Panel_View.Button(992,5,98,31,"Quick fixes",self._Quick_Fixes,Pale,Violet,Size=12,Tip="Ctrl+.")
            Index = getattr(self._History,"_Symbols",None)
            if self._Code and Index and self._Active_File in Index._Files:
                Line = self._Code.Get().count("\n",0,self._Code._Editor.GetSelection()[0])+1
                File = "   /   ".join((File,*Index._Files[self._Active_File].Scope(Line)))
            Panel_View.Text(Panel_View._Canvas_Width - 18, 21, File + "   /   Python", Muted, 12,
                            Anchor="rm", Limit=Panel_View._Canvas_Width - (1118 if Panel_View._Canvas_Width>=1260 else 1012))
            return
        X = 10
        for Label, Function in [
            ("Undo", lambda: self._Step()),
            ("Redo", lambda: self._Step(True)),
            ("Cut", self._Cut),
            ("Copy", self._Copy),
            ("Paste", self._Paste),
            ("Duplicate", self._Duplicate),
            ("Delete", self._Delete),
            ("Align  ▾", self._Alignment_Menu),
            ("Arrange", self._Arrange),
        ]:
            Compact = Panel_View._Canvas_Width<1105
            Width = 42 if Compact else 65 if len(Label)<6 else 87
            Symbol = "Alignment" if Label.startswith("Align") else "Options" if Label=="Arrange" else Label
            Panel_View.Button(X,5,Width-1,30,"" if Compact else Label,Function,Size=12,Icon=Symbol,Tip=Label)
            X += Width
            if Label in ("Redo", "Delete"):
                Panel_View.Line(X + 3, 11, X + 3, 30)
                X += 7
        Width = Panel_View._Canvas_Width
        Panel_View.Line(X + 2, 11, X + 2, 30)
        Panel_View.Button(X + 12, 6, min(104, Width - 316 - X), 29, "Compare", self._Compare, Tint, Violet, True,Icon="Compare",Size=12)
        if Width - 294 - X > 215:
            Panel_View.Button(X + 122, 6, 90, 29, "Studio  +", self._Studio, Pale, Violet, True,Icon="Studio",Size=12)
        Panel_View.Button(
            Width - 294,
            6,
            93,
            29,
            "Snap " + ("on" if self._Snap else "off"),
            self._Toggle_Snap,
            Tint if self._Snap else Pale,
            Violet,Icon="Snap",Size=12,
        )
        Panel_View.Line(Width - 190, 11, Width - 190, 30)
        Panel_View.Button(Width - 181, 5, 32, 30, "−", lambda: self._Zoom_By(-0.1), Size=18)
        Panel_View.Text(
            Width - 114, 20, f"{self._Scale:.0%}" if hasattr(self, "_Scale") else "100%", Ink, 13, True, "mm"
        )
        Panel_View.Button(Width - 82, 5, 32, 30, "+", lambda: self._Zoom_By(0.1), Size=18)
        Panel_View.Button(Width - 51, 5, 49, 30, "Fit", lambda: self._Zoom_By(0),Icon="Fit",Size=11)

    def _Wheel(self, Input_Event, Attribute, View):
        Delta = Input_Event.event.GetWheelRotation()
        self._Turn(Attribute, 1 if Delta < 0 else -1, View)

    def _Turn(self, Attribute, Delta, View):
        Current = getattr(self,Attribute)
        Target = max(0,min(getattr(View,"_Last_Page",0),Current+Delta))
        if Current==Target:
            return
        if getattr(View,"_Choices_Map",None):
            View._Choice = None
        setattr(self,Attribute,Target)
        View.Redraw()

    def _Pager(self, Panel_View, Attribute, Count, Limit, Y):
        Panel_View._Last_Page = max(0, (Count - 1) // Limit)
        Index = min(getattr(self, Attribute), Panel_View._Last_Page)
        setattr(self, Attribute, Index)
        if Panel_View._Last_Page:
            Panel_View.Button(
                Panel_View._Canvas_Width - 94,
                Y,
                24,
                25,
                "‹",
                lambda: self._Turn(Attribute, -1, Panel_View),
                Size=19,
            )
            Panel_View.Text(
                Panel_View._Canvas_Width - 48,
                Y + 12,
                f"{Index + 1}/{Panel_View._Last_Page + 1}",
                Muted,
                11,
                Anchor="mm",
            )
            Panel_View.Button(
                Panel_View._Canvas_Width - 28, Y, 24, 25, "›", lambda: self._Turn(Attribute, 1, Panel_View), Size=19
            )
        return Index * Limit

    def _Filter_Tools(self, Input_Event=None):
        self._Term = self._Search.Get()
        if self._Term:
            self._Read_Library()
        self._Tool_Scroll = 0
        self._Palette.Redraw()

    def _Build_Toolbox(self, View, Field):
        Rows = Scroll_List(self,View,"_Tool_Scroll",81,3,self._Tool_Items)
        Rows._Widget._Palette_View = Rows
        Rows.Bind_Wheel(Field._Frame,Field._Input)

    def _Toolbox(self, Panel_View):
        def _Clear():
            self._Search.Set("")
            if getattr(Panel_View,"_Filter",None):
                Panel_View._Filter.Set("")
            self._Filter_Tools()
            Panel_View.Redraw()
        Panel_View.Button(Panel_View._Canvas_Width-29,42,24,27,"×",_Clear,Pale,Muted,Size=15)
        Term = self._Search.Get().strip() if hasattr(self,"_Search") else ""
        Templates = self._Template_Mode and not Term
        if getattr(Panel_View,"_List",None):
            Panel_View._List.Set_Top(147 if Templates else 81,Panel_View)
        if Templates:
            return self._Template_Header(Panel_View)
        Panel_View.Text(15,20,"Toolbox",Ink,15,True)
        if not Term:
            Panel_View.Button(Panel_View._Canvas_Width-103,7,96,26,"Templates",self._Toggle_Templates,Pale,Violet,True,Size=11,Icon="Frame")

    def _Tool_Items(self, Panel_View):
        Term = self._Search.Get().lower().strip()
        if self._Template_Mode and not Term:
            return self._Draw_Templates(Panel_View)
        Rows = []
        for Group, Kinds in Widget_Groups.items():
            Items = [Key_Name for Key_Name in Kinds.split() if Term.replace(" ","_") in Key_Name.lower()]
            if "Scene" in Items and self._Preferences.get("hide_scene") and not self._Scene_Available():
                Items.remove("Scene")
            if Items:
                Rows.extend([("group", Group)] + [("item", Key_Name) for Key_Name in Items])
        if Term:
            from Lib.L_Patterns import Catalog
            Matches = []
            for Key in [*self._Installed,*Catalog]:
                Info = self._Installed[Key][2] if Key in self._Installed else {}
                Text = " ".join((Key,Info.get("category",Catalog.get(Key,"")),Info.get("description","")))
                if Term.replace("_"," ") in Text.lower().replace("_"," "):
                    Matches.append(("template",Key))
            if Matches:
                Rows.extend([("group","Templates"),*Matches])
        Width = Panel_View.Measure(len(Rows)*29)
        for Y,(Kind,Label) in Panel_View.Visible(Rows,29):
            if Kind == "group":
                Panel_View.Text(16, Y + 15, Label.upper(), Muted, 11, True)
            else:
                if Panel_View.Action(
                    8,
                    Y,
                    Width - 16,
                    29,
                    None,
                    lambda Mode, Input_Event, Key_Name=(Label,False) if Kind=="template" else Label: self._Palette_Drag(Mode, Input_Event, Key_Name),
                ):
                    Panel_View.Draw_Box(8, Y, Width - 16, 29, Tint, 5)
                    Panel_View.Text(Width - 26, Y + 14, "+", Violet, 16)
                Panel_View.Icon(19,Y+6,"Frame" if Kind=="template" else Label)
                if Label=="Scene" and not self._Scene_Available():
                    Panel_View.Text(44,Y+14,"Scene  ·  Setup",Muted,12,Limit=Width-53)
                else:
                    Panel_View.Text(44,Y+14,Label.lstrip("@").replace("_"," "),Limit=Width-53)
        if not Rows:
            Panel_View.Text(15, 16, "No matches", Muted)

    def _Console(self, Panel_View):
        self._Console_Tools(Panel_View)
        if self._Console_Tab != "Output":
            return
        Shift = self._Activities.Output(Panel_View)
        for I, Line in enumerate(self._Messages[-max(1,(Panel_View._Canvas_Height-32-Shift)//19):]):
            if isinstance(Line,Command_Error):
                Width = Panel_View._Canvas_Width
                Top = Shift+31+I*19
                Panel_View.Text(14,Top+9,Line,"#BC3C53",12,Limit=max(1,Width-95),Mono=True)
                Panel_View.Button(Width-74,Top,66,18,"Details",lambda Item=Line:self._Error_Details(Item),Pale,Violet,Size=11,Tip="Error details")
                continue
            Action = self._Output_Target(Line)
            if Action:
                Panel_View.Action(12, Shift + 31 + I * 19, Panel_View._Canvas_Width-24, 19, Action)
            Panel_View.Text(14, Shift + 40 + I * 19, Line, Violet if Action else Muted, 12, Limit=Panel_View._Canvas_Width - 28, Mono=True)

    def _Error_Details(self, Error):
        self._Close_Dialog()
        Width,Height = min(680,self._Width-24),min(320,self._Height-24)
        def _Draw(View):
            View.Draw_Box(0,0,Width,Height,White,8,Stroke)
            View.Text(18,25,"Error details",Ink,16,True)
            View.Button(Width-108,Height-46,90,30,"Close",self._Close_Dialog,Pale,Violet)
        View = self._Dialog = Panel(self._Host,(self._Width-Width)//2,(self._Height-Height)//2,Width,Height,_Draw)
        View._Details = UI.Text(View,Left=18,Top=48,Width=Width-36,Height=Height-106,Value=Error._Details,Disable=True,
                                Background=self._Theme.Surface(Pale),Foreground=self._Theme.Foreground(Ink)).Create()
        View.Navigation(self._Close_Dialog)

    def _Clear_Log(self):
        self._Messages.clear()
        self._Output.Redraw()

    def _Background(self, Panel_View):
        Grid = self._Theme.Foreground("#B7C2DB")
        for Y in range(10, Panel_View._Canvas_Height, 16):
            for X in range(10, Panel_View._Canvas_Width, 16):
                Panel_View._Drawing.point((X, Y), fill=Grid)
        if hasattr(self, "_Bounds"):
            X, Y, Width, Height = self._Bounds
            Panel_View.Draw_Box(X + 3, Y + 5, Width + 1, Height + 1, "#D6DCEA", 2)
            Panel_View.Draw_Box(X - 1, Y - 1, Width + 2, Height + 2, "#CDD4E6", 1)
            Properties = self._Displayed_Page()["props"]
            Panel_View.Text(X, Y - 15, self._Page["name"], Muted, 12, True)
            Panel_View.Text(
                X + Width, Y - 15, f"{Properties['Width']} × {Properties['Height']}", Muted, 12, Anchor="rm"
            )
