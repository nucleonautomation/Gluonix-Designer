"""Project Python files, shared editor and per-file navigation."""

import re
from copy import deepcopy

import UI
from UI.X_Base import _Wheel_Amount
from App.A_Code_Picker import Code_Picker, Focus_Code
from App.A_Completion import Completion_Mixin
from App.A_Panel import Create_Entry, Ink, Muted, Pale, Panel, Stroke, Tint, Violet, White
from App.A_Search import Search_Popup
from Lib.L_Project import Project_Sources, Require_Script_Name
from UI.X_Platform import Syntax, Toolkit

from App.A_Selections import Selections

def Bind_Breakpoint_Gutter(Editor, Toggle):
    def _Click(Event):
        Text = Editor.native
        Index = Text.index("@0,"+str(Event.y))
        Line = Text.dlineinfo(Index)
        if Line and Line[1]<=Event.y<Line[1]+Line[3]:
            Text.focus_set()
            Text.tag_remove("sel","1.0","end")
            Text.mark_set("insert",Index+" linestart")
            Toggle()
    Editor.gutter.configure(cursor="hand2")
    Editor.gutter.bind("<Button-1>",_Click,add="+")

class Editor_Mixin(Completion_Mixin,Selections):
    def _Reset_Editor(self):
        self._Back,self._Forward,self._Closed_Files = [],[],[]
        self._Rules,self._Exceptions,self._Breakpoints = {},False,{}
        self._Pins,self._Recent_Files,self._Watch = [],[],[]
        self._Results = None
        self._Typing_Timer = None
        self._Active_File = "main.py"
        self._Bookmarks = set()
        self._Hidden_Files = set()
        self._Closed_Screens = set()
        self._Collapsed_Branches = set()
        self._Explorer_Term = ""
        self._Origin_File = self._Last_Export = None
        self._File_Scroll = {}
        self._Positions = {}
        self._File_Tabs = self._Find_Bar = None
        self._Search_Position = None
        self._Query = self._Replacement = ""
        self._Case = self._Whole = False
        self._Code_Size = 15
        self._Hints = None

    def _Results_Panel(self):
        from App.A_Results import Results
        if not self._Results or self._Results._History is not self._History:
            self._Results = Results(self)
        return self._Results

    def _Apply_Buffers(self, Changes):
        self._Sync_Code()
        if self._History.Edit_Code(Changes):
            if self._Code:
                self._Load_File(self._Active_File)
            self._Broadcast(self._History,self)
            self._Top.Redraw()

    def _File_Names(self):
        Files = [Name for Name in Project_Sources(self._Document) if Name not in self._Hidden_Files]
        return sorted(Files,key=lambda Name:Name not in getattr(self,"_Pins",()))

    def _Pin_File(self, Name):
        if Name in self._Pins:
            self._Pins.remove(Name)
        else:
            self._Pins.append(Name)
        self._File_Tabs.Redraw()
        self._Remember_Workspace()

    def _Switch_Recent(self, Reverse=False):
        Names = [Name for Name in self._Recent_Files if Name in self._File_Names()]
        if len(Names)>1:
            self._Choose_File(Names[-1 if Reverse else 1])

    def _Tab_Actions(self):
        self._Open_Code()
        File = self._Active_File
        Names = self._File_Names()
        def _Close(Items):
            for Name in Items:
                if Name!=File and Name not in self._Pins:
                    self._Hide_File(Name)
        Rows = [("Unpin tab" if File in self._Pins else "Pin tab",File,lambda:self._Pin_File(File)),
                ("Close other tabs","Keep pinned files",lambda:_Close(Names)),
                ("Close tabs to the right","Keep pinned files",lambda:_Close(Names[Names.index(File)+1:])),
                ("Previous file","Recent tabs",self._Switch_Recent)]
        Rows.extend((Name,"Recent",lambda Key=Name:self._Choose_File(Key)) for Name in self._Recent_Files if Name in Project_Sources(self._Document))
        self._Menu("File tabs",Rows,File,"Cards",None,[("Actions",Rows[:4]),("Recent files",Rows[4:])])

    def _Remember_Position(self):
        if self._Code:
            Editor = self._Code._Editor
            self._Positions[self._Active_File] = Editor.GetSelection()
            if hasattr(Editor,"GetFirstVisibleLine"):
                self._File_Scroll[self._Active_File] = Editor.GetFirstVisibleLine()

    def _Cancel_Typing_Timer(self):
        if self._Typing_Timer:
            self._Typing_Timer.Stop()
            self._Typing_Timer = None

    def _Sync_Code(self):
        self._Cancel_Typing_Timer()
        if self._Code:
            self._Remember_Position()
            Source = Project_Sources(self._Document)[self._Active_File]
            Value = self._Code.Get()
            if Value != Source["code"]:
                self._History.Edit_Code({self._Active_File:Value})

    def _Close_Code(self):
        self._Unfold()
        self._Cancel_Typing_Timer()
        self._Dismiss_Hints()
        if self._Code:
            self._Close_Search()
            if getattr(self,"_Code_Map",None):
                self._Code_Map.Delete()
                self._Code_Map = None
            self._Code.Delete()
            self._Code = None
            self._File_Tabs.Delete()
            self._File_Tabs = None
            if self._Code_Host:
                if getattr(self,"_Split_Bar",None) and self._Split_Bar._Widget:
                    self._Split_Bar.Delete()
                self._Code_Host.Delete()
                self._Code_Host = None
                self._Stage.Config(Width=self._Canvas_Width)
                self._Stage._Canvas_Width = self._Canvas_Width
            self._Arrange_Tabs()

    def _Open_Code(self):
        if self._Code:
            return
        self._Coding = True
        if self._Empty_View:
            self._Empty_View.Delete()
            self._Empty_View = None
        Host = self._Stage
        if self._Split_Code:
            if self._Canvas_Width < 720 and not self._Docked:
                self._Reflow()
                return
            Left = round(self._Canvas_Width*self._Preferences.get("code_split",.5))
            self._Split_Bar = UI.Splitter(self._Host,Left=self._Canvas_X+Left-2,Top=134+self._Main_Offset,
                Width=5,Height=self._Stage._Canvas_Height,Split=Left,Minimum=1,Divider_Only=True,
                Orientation="Horizontal",**self._Theme.Workbench_Colors()).Create()
            self._Track_Divider(self._Split_Bar,round(self._Canvas_Width*.3),round(self._Canvas_Width*.7))
            def _Divide(Event):
                self._Preferences["code_split"] = min(.7,max(.3,Event.value/self._Canvas_Width))
                self._Root.After(1,lambda:self._Reflow(Resize=True))
            self._Split_Bar.Bind(On_Change=_Divide)
            self._Stage.Config(Width=Left-2)
            self._Stage._Canvas_Width = Left-2
            self._Design()
            self._Code_Host = Host = Panel(self._Host, self._Canvas_X+Left+3, 134+self._Main_Offset, self._Canvas_Width-Left-3,
                                           self._Stage._Canvas_Height, lambda View: None)
        elif self._Board:
            self._Board.Delete()
            self._Board = None
        if self._Active_File not in Project_Sources(self._Document):
            self._Active_File = "main.py"
        self._File_Tabs = Panel(self._Tabs,0,0,Host._Canvas_Width,39,self._Draw_Files,Pale)
        self._Arrange_Tabs()
        Map = 92 if self._Preferences.get("editor_map") and Host._Canvas_Width>=480 else 0
        self._Code = UI.Code(
            Host, Left=0, Top=0, Editing_Aids=True, Width=Host._Canvas_Width-Map if Map else "100%", Height=Host._Canvas_Height,
            Language="Python", Font_Size=self._Code_Size,
            Line_Number_Width=44, Font_Family=self._Preferences.get("editor_font","Consolas"),
            **self._Theme.Editor_Colors(self._Preferences.get("editor_theme")),
            Value=Project_Sources(self._Document)[self._Active_File]["code"],
        ).Create()
        self._Code_Map = Panel(Host,Host._Canvas_Width-Map,0,Map,Host._Canvas_Height,self._Draw_Code_Map,Pale) if Map else None
        Editor = self._Code._Editor
        if self._Backend == "WB":
            Editor.extra["designer_keys"] = True
            Editor.extra["bound_keys"] = list(self._Preferences.get("editor_shortcuts",{}))
        else:
            Bind_Breakpoint_Gutter(Editor,self._Breakpoint)
        Editor.Bind(Toolkit.EVT_MOUSEWHEEL,self._Editor_Wheel)
        Editor.Bind(Toolkit.EVT_KEY_DOWN, self._Code_Key)
        Editor.Bind(Toolkit.EVT_KEY_UP, self._Suggest)
        Editor.Bind(Toolkit.EVT_LEFT_DOWN, self._Dismiss_Hints)
        Editor.Bind(Toolkit.EVT_LEFT_DOWN,self._End_Ranges)
        Editor.Bind(Toolkit.EVT_LEFT_UP,self._Click_Name)
        for Event_Type in (Toolkit.EVT_KEY_UP, Toolkit.EVT_LEFT_UP, Syntax.EVT_STC_UPDATEUI):
            Editor.Bind(Event_Type, self._Caret_Moved)
        self._Code.Bind(On_Change=self._Text_Changed)
        self._Load_File(self._Active_File)
        self._Tabs.Redraw()
        self._Log("Choose On_Start or open a handler, then press Ctrl+Space to insert widget code.")

    def _Click_Name(self, Event):
        Event.Skip()
        if Event.ControlDown():
            self._Root.After(45,lambda:self._Definition() if self._Code else None)

    def _Caret_Moved(self, Event):
        Event.Skip()
        if self._Code:
            self._Status.Redraw()
            self._Queue_Marks()

    def _Text_Changed(self, Event=None):
        from time import monotonic
        self._Workers._Last_Input = monotonic()
        if getattr(self,"_Inline",None) and self._Code.Get()!=self._Inline._Source:
            self._Unfold()
        if hasattr(self,"_Storage"):
            self._Journal_Edit()
        if self._Groups and not self._Broadcasting and self._Code and self._Active_File in Project_Sources(self._Document):
            self._Sync_Code()
            self._Broadcast(self._History,self)
        elif self._Backend=="WB" and self._Code and not self._Broadcasting:
            # Group typing by pauses so undo cannot discard an entire editing session.
            Pending = self._Typing_Timer is not None
            self._Cancel_Typing_Timer()
            Source = Project_Sources(self._Document).get(self._Active_File)
            if Source and Source["code"]!=self._Code.Get():
                # A replacement before the timer fires must preserve the preceding typed text.
                if Pending and getattr(Event,"sender",None) is self._Code and abs(len(Event.old_value)-len(Event.value))!=1:
                    self._History.Edit_Code({self._Active_File:Event.old_value})
                self._Typing_Timer = Toolkit.CallLater(650,self._Sync_Code)
        self._Queue_Index()
        self._Queue_Marks()
        # Project and file tabs only reflect the transition to or from saved text.
        Refresh_Tabs = True
        if Event is not None and getattr(Event,"sender",None) is self._Code and hasattr(Event,"old_value") and not self._Groups:
            Saved = Project_Sources(self._Saved).get(self._Active_File,{}).get("code") if self._Saved else None
            Refresh_Tabs = Event.old_value==Saved or Event.value==Saved
        if Refresh_Tabs:
            self._Top.Redraw()
            if self._File_Tabs:
                self._File_Tabs.Redraw()
        self._Status.Redraw()
        if self._Find_Bar:
            self._Find_Bar.Refresh()
        elif self._Results:
            self._Results.Mark()

    def _Load_File(self, Name):
        self._Unfold()
        self._End_Ranges()
        self._Dismiss_Hints()
        Sources = Project_Sources(self._Document)
        Name = Name if Name in Sources else "main.py"
        self._Recent_Files = [Name]+[Key for Key in self._Recent_Files if Key!=Name][:29]
        self._Hidden_Files.discard(Name)
        self._Hidden_Files.intersection_update(Sources)
        Text = Sources[Name]["code"]
        Changed = self._Active_File != Name
        self._Active_File = Name
        if Changed and getattr(self,"_Code_Map",None):
            self._Code_Map._Map_Key = None
            self._Code_Map.Redraw()
        if Changed or self._Code.Get() != Text:
            self._Code.Set(Text)
        Start, End = self._Positions.get(Name, (0, 0))
        Focus_Code(self._Code._Editor, min(Start, len(Text)), min(End, len(Text)))
        if Name in self._File_Scroll and hasattr(self._Code._Editor,"SetFirstVisibleLine"):
            self._Code._Editor.SetFirstVisibleLine(self._File_Scroll[Name])
        self._Toolbar.Redraw()
        self._File_Tabs.Redraw()
        self._Tree.Redraw()
        self._Text_Changed()
        self._Debug_Note()

    def _Restore_File(self, Before):
        Sources = Project_Sources(self._Document)
        Previous = Project_Sources(Before)
        Changes = [Name for Name, Item in Sources.items()
                   if Name not in Previous or Previous[Name]["code"] != Item["code"]]
        File = self._Active_File if not Changes or self._Active_File in Changes else Changes[0]
        self._Close_Dialog()
        self._Load_File(File if File in Sources else self._Screen_File())

    def _Choose_File(self, Name):
        self._Close_Dialog()
        self._Sync_Code()
        self._Show_File(Name)

    def _Reopen_Code(self):
        while self._Closed_Files:
            Name = self._Closed_Files.pop()
            if Name in self._Hidden_Files and Name in Project_Sources(self._Document):
                self._Choose_File(Name)
                return

    def _Hide_File(self, Name):
        self._Sync_Code()
        Names = self._File_Names()
        if Name not in Names:
            return
        if Name in self._Pins:
            self._Pins.remove(Name)
        self._Closed_Files.append(Name)
        self._Hidden_Files.add(Name)
        if len(Names)==1:
            self._Close_Code()
            self._Coding = self._Split_Code = False
            self._Refresh()
            return
        if Name==self._Active_File:
            Index = Names.index(Name)
            Names.remove(Name)
            self._Show_File(Names[max(0,Index-1)])
        self._File_Tabs.Redraw()
        self._Log(Name + " closed. It still runs with this project. Reopen it from Files.")

    def _Draw_Files(self, View):
        Names = self._File_Names()
        Width = View._Canvas_Width
        if Width<311:
            View.Button(Width-62,5,56,28,"Files",self._File_List,White,Ink,True,Stroke,12)
            if Width>=154:
                View.Button(Width-151,5,24,28,"×",lambda:self._Hide_File(self._Active_File),Foreground=Muted)
                View.Button(Width-123,5,56,28,"Find",self._Search_Code,Tint,Violet,True,Size=12)
                View.Text(8,19,"Main.py" if self._Active_File=="main.py" else self._Active_File,Violet,12,True,Limit=max(1,Width-163))
            return
        Limit = max(1, (Width - 183) // 130)
        First = Names.index(self._Active_File) // Limit * Limit
        Saved = Project_Sources(self._Saved) if self._Saved else {}
        Sources = Project_Sources(self._Document)
        View.Line(0, 38, Width, 38)
        for Index, Name in enumerate(Names[First:First + Limit]):
            X = 6 + Index * 130
            Active = Name == self._Active_File
            Text = self._Code.Get() if Active and self._Code else Sources[Name]["code"]
            Dirty = Text != Saved.get(Name, {}).get("code")
            Over = View.Action(X, 2, 126, 35, None, lambda Mode,Event,File=Name:self._File_Drag(Mode,Event,File))
            if Active or Over:
                View.Draw_Box(X, 2, 126, 36, White if Active else Tint, 4)
            if Active:
                View.Draw_Box(X, 1, 126, 3, Violet)
            if Dirty:
                View._Drawing.ellipse((X + 8, 18, X + 14, 24), fill="#DB821F")
            Label = "Main.py" if Name=="main.py" else Name
            View._Tips[(X,2,126,35)] = Label
            View.Text(X+(17 if Dirty else 6),21,Label,Violet if Active else Ink,11 if Name.startswith("Screens/") else 13,Active,Limit=87 if Dirty else 98)
            if Name in self._Pins:
                View.Button(X+102,8,23,24,"P",lambda File=Name:self._Pin_File(File),Foreground=Violet,Size=13,Tip="Unpin tab")
            else:
                View.Button(X+102,8,23,24,"×",lambda File=Name:self._Hide_File(File),Foreground=Muted,Size=15)
        X = Width - (178 if len(Names) > Limit else 130)
        Hover = View.Action(X, 5, 32, 28, self._Search_Code)
        Active_Search = self._Find_Bar is not None
        View.Draw_Box(X, 5, 32, 28, Tint if Active_Search or Hover else White, 5, Stroke)
        Color = Violet if Active_Search or Hover else Ink
        View._Drawing.ellipse((X + 8, 11, X + 19, 22), outline=View._Designer_Theme.Foreground(Color), width=2)
        View.Line(X + 18, 21, X + 23, 26, Color, 2)
        if len(Names) > Limit:
            View.Button(Width - 140, 5, 22, 28, "‹", lambda: self._Choose_File(Names[First - 1]), Size=18)
            View.Button(Width - 117, 5, 22, 28, "›", lambda: self._Choose_File(Names[(First + Limit) % len(Names)]), Size=18)
        View.Button(Width - 92, 5, 29, 28, "+", self._File_Prompt, Tint, Violet, True, Size=17,Tip="New Python file")
        View.Button(Width - 60, 5, 54, 28, "Files", self._File_List, White, Ink, True, Stroke, 12)

    def _File_List(self):
        self._Close_Dialog()
        self._Sync_Code()
        Names = list(Project_Sources(self._Document))
        self._Option_Page = Names.index(self._Active_File) // 6
        def _Draw(View):
            View.Draw_Box(0, 0, 482, 352, White, Edge="#AEB9D3")
            View.Text(20, 25, "Python files", Ink, 17, True)
            First = self._Pager(View, "_Option_Page", len(Names), 6, 13)
            View.Text(20, 53, "All files run in this order, including closed tabs.", Muted, 12)
            for Index, Name in enumerate(Names[First:First + 6]):
                Y = 73 + Index * 36
                Hover = View.Choice((18,Y,253,31),Name,lambda File=Name:self._Choose_File(File))
                View.Draw_Box(18,Y,253,31,Tint if Name==View._Choice else Pale if Hover else White,4)
                View.Text(29, Y + 16, "Main.py" if Name == "main.py" else Name, Ink, Limit=185)
                if Name in self._Hidden_Files:
                    View.Text(260, Y + 16, "Closed", Muted, 11, Anchor="rm")
                if Name=="main.py" or Name.startswith(("Screens/","Components/")):
                    Role = "Application startup" if Name=="main.py" else "Screen" if Name.startswith("Screens/") else "Component"
                    View.Text(291,Y+16,Role,Muted,12)
                else:
                    View.Button(284, Y, 86, 31, "Rename", lambda File=Name: self._File_Prompt(File))
                    View.Button(377, Y, 86, 31, "Delete", lambda File=Name: self._File_Prompt(File, True), Foreground="#B33342")
            View.Line(16, 295, 466, 295)
            View.Button(18, 305, 92, 32, "Close", self._Close_Dialog, Pale)
            if View._Choice:
                View.Button(218,305,112,32,"Open",lambda:self._Choose_File(View._Choice),Violet,White,True)
            View.Button(344, 305, 120, 32, "+ New file", self._File_Prompt, Violet, White, True)
        self._Dialog = Panel(self._Host, (self._Width - 482) // 2, (self._Height - 352) // 2, 482, 352, _Draw)
        self._Dialog.Navigation(self._Close_Dialog)

    def _File_Prompt(self, Name=None, Delete=False):
        self._Close_Dialog()
        Title = "Delete file" if Delete else "Rename file" if Name else "New Python file"
        Error = ""
        def _Accept():
            nonlocal Error
            try:
                self._Edit_File(Name, None if Delete else Field.Get())
            except ValueError as Problem:
                Error = str(Problem)
                self._Dialog.Redraw()
        def _Key(Event):
            if Event.GetKeyCode() == Toolkit.WXK_RETURN:
                _Accept()
            elif Event.GetKeyCode() == Toolkit.WXK_ESCAPE:
                self._Close_Dialog()
            else:
                Event.Skip()
        def _Draw(View):
            View.Draw_Box(0, 0, 440, 190, White, Edge="#AEB9D3")
            View.Text(20, 27, Title, Ink, 17, True)
            if Delete:
                View.Text(20, 66, Name, Ink, 14, True, Limit=400)
                View.Text(20, 91, "Remove this file and its code from the project?", Muted)
            else:
                View.Text(20, 54, "Files share the same functions and variables as main.py.", Muted, 12)
            View.Text(20, 120, Error, "#B33342", 12, Limit=407)
            View.Button(20, 140, 89, 32, "Cancel", self._Close_Dialog, Pale)
            View.Button(305, 140, 115, 32, "Delete" if Delete else "Rename" if Name else "Create", _Accept,
                        "#B33342" if Delete else Violet, White, True)
        self._Dialog = Panel(self._Host, (self._Width - 440) // 2, (self._Height - 190) // 2, 440, 190, _Draw)
        if not Delete:
            Field = Create_Entry(self._Dialog, 20, 71, 400, 33, Name or "", "Helpers.py")
            Field._Input.Bind(Toolkit.EVT_KEY_DOWN, _Key)
            Field.Focus()

    def _Edit_File(self, Name, Value, Reviewed=None):
        self._Sync_Code()
        Sources = Project_Sources(self._Document)
        if Name == "main.py" or Name and (Name not in Sources or Name.startswith(("Screens/", "Components/"))):
            raise ValueError("Choose an additional file from Files.")
        Before = deepcopy(self._Document)
        if Value is None:
            if Name in self._Template_Files():
                raise ValueError("Remove this class’s template instances before deleting its script.")
            self._Document["scripts"].remove(Sources[Name])
            if not self._Document["scripts"]:
                self._Document.pop("scripts")
            self._Positions.pop(Name, None)
            Target = "main.py" if self._Active_File == Name else self._Active_File
        else:
            Value = Value.strip()
            Target = Require_Script_Name(Value if Value.endswith(".py") else Value + ".py")
            if any(Other != Name and Target.casefold() == Other.casefold() for Other in Sources):
                raise ValueError("A file with this name already exists.")
            if Name:
                if Reviewed is None and Target!=Name:
                    from App.A_Refactor import Imports
                    from difflib import unified_diff
                    try:
                        Changes = Imports({Key:Item["code"] for Key,Item in Sources.items()},Name,Target)
                    except SyntaxError as Error:
                        raise ValueError("Fix syntax in a referencing file before renaming.") from Error
                    if Changes:
                        History = self._History
                        def _Confirm():
                            self._Sync_Code()
                            if self._History is not History or self._Document!=Before:
                                raise ValueError("The project changed. Review the rename again.")
                            self._Edit_File(Name,Target,Changes)
                        Rows = [("Rename and update imports","Review dynamic imports separately",_Confirm),("Cancel","",lambda:None)]
                        for Key,Code in Changes.items():
                            Rows.extend((Line,"",None) for Line in unified_diff(Sources[Key]["code"].splitlines(),Code.splitlines(),Key,Key,lineterm=""))
                        return self._Menu("Review file rename",Rows,"","Review")
                for Key,Code in (Reviewed or {}).items():
                    Sources[Key]["code"] = Code
                Sources[Name]["name"] = Target
                for Page in self._Document["screens"]+self._Document.get("components",[]):
                    for Node in Page["nodes"]:
                        if Node.get("template",{}).get("file")==Name:
                            Node["template"]["file"] = Target
                self._Positions[Target] = self._Positions.pop(Name, (0, 0))
            else:
                self._Document.setdefault("scripts", []).append(dict(name=Target, code=""))
        if Name and Name!=Target:
            for Items in (self._Pins,self._Recent_Files,self._Closed_Files):
                Items[:] = [Target if Key==Name else Key for Key in Items if Value is not None or Key!=Name]
            self._Hidden_Files.discard(Name)
            for Mapping in (self._Breakpoints,self._File_Scroll):
                if Name in Mapping:
                    Entry = Mapping.pop(Name)
                    if Value is not None:
                        Mapping[Target] = Entry
            for Key in list(self._Rules):
                if Key.rpartition("#")[0]==Name:
                    Rule = self._Rules.pop(Key)
                    if Value is not None:
                        self._Rules[Target+"#"+Key.rpartition("#")[2]] = Rule
            self._Publish_Debug()
        self._History.Commit(Before)
        self._Close_Dialog()
        self._Open_Code()
        self._Load_File(Target)

    def _Function_File(self, Name):
        Pattern = re.compile(r"(?m)^def\s+" + re.escape(Name) + r"\s*\(")
        Sources,Templates = self._Snapshot()
        for File,Text in reversed(Sources.items()):
            if File not in Templates and Pattern.search(Text):
                return File
        return None

    def _Code_Key(self, Event):
        Key = Event.GetKeyCode()
        if self._Multi_Key(Event,Key):
            return
        if self._Hints and self._Hint_Key(Key):
            return
        if Key==getattr(Toolkit,"WXK_F1",340):
            return self._Context_Help()
        if Event.ControlDown() and Key==48:
            return self._Font_Step(15-self._Code_Size)
        # Browser text history does not include changes made by the Python picker.
        if Event.ControlDown() and Key in (ord("Z"),ord("Y")):
            return self._Step(Key==ord("Y") or Event.ShiftDown())
        if self._Python_Key(Event, Key):
            return
        if Event.ControlDown() and Key == Toolkit.WXK_SPACE:
            self._Suggest(None) if Event.ShiftDown() else self._Open_Picker()
        elif Event.ControlDown() and Key in (ord("F"), ord("H"), ord("G")):
            self._Search_Code({ord("F"): "Find", ord("H"): "Replace", ord("G"): "Line"}[Key])
        elif Event.ControlDown() and Key == ord("S"):
            self._Save()
        elif Key==Toolkit.WXK_F3 and not self._Find_Bar and self._Results and self._Results._Active():
            self._Results.Next(Event.ShiftDown())
        elif Key==Toolkit.WXK_ESCAPE and not self._Find_Bar and self._Results and self._Results._Active():
            self._Results.Close()
        elif Key == Toolkit.WXK_F3:
            if not self._Find_Bar:
                self._Search_Code("Find", False)
            self._Find_Bar.Next(Event.ShiftDown())
        elif Key == Toolkit.WXK_ESCAPE and self._Find_Bar:
            self._Close_Search()
        else:
            Event.Skip()

    def _Open_Picker(self, Name=""):
        if self._Code:
            self._Close_Dialog()
            self._Dialog = Code_Picker(self, Name)

    def _Search_Code(self, Mode="Find", Use_Selection=True):
        self._Close_Dialog()
        Previous = self._Find_Bar
        self._Close_Search()
        if Use_Selection and not Previous and Mode != "Line":
            Start, End = self._Code._Editor.GetSelection()
            Text = self._Code.Get()[Start:End]
            if Text and "\n" not in Text:
                self._Query = Text
        self._Find_Bar = Search_Popup(self, Mode)
        self._File_Tabs.Redraw()

    def _Close_Search(self):
        if self._Find_Bar:
            Bar = self._Find_Bar
            self._Find_Bar = None
            Bar.Delete()
            self._Code.Mark_Search([])
            self._File_Tabs.Redraw()
            self._Code._Editor.SetFocus()

    def _Check_Python(self):
        self._Sync_Code()
        self._Close_Search()
        self._Close_Dialog()
        Sources = Project_Sources(self._Document)
        for File, Source in Sources.items():
            Name = "Main.py" if File == "main.py" else File
            Text = Source["code"]
            try:
                # Compile in memory to catch errors such as a return outside a function. Never run it.
                compile(Text, Name, "exec", dont_inherit=True)
            except SyntaxError as Error:
                Line = max(1, Error.lineno or 1)
                Lines = Text.split("\n")
                Start = sum(len(Row) + 1 for Row in Lines[:Line - 1])
                self._Positions[File] = (Start, Start + len(Lines[min(Line, len(Lines)) - 1]))
                self._Load_File(File)
                self._Log(f"{Name}  /  line {Line}, column {Error.offset or 1}  /  {Error.msg}")
                return False
        self._Log(f"Python syntax OK in {len(Sources)} files.")
        self._Code._Editor.SetFocus()
        return True

    def _Editor_Wheel(self, Event):
        if not Event.ControlDown():
            Event.Skip()
            return
        Steps = _Wheel_Amount(self._Code,Event,Key="Designer_Font")
        if Steps:
            self._Font_Step(Steps)

    def _Font_Step(self, Change):
        Size = min(48,max(6,self._Code_Size+Change))
        if Size==self._Code_Size:
            return
        self._Code_Size = Size
        self._Code.Font(Size=self._Code_Size)
        self._Toolbar.Redraw()

