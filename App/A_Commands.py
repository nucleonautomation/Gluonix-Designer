"""Searchable workbench actions and small, nonblocking input panels."""

import UI
from App.A_Icons import Icon_Paths
from App.A_Graphics import Graphics_Mixin
from App.A_Panel import Tint, Panel, Create_Entry, Ink, Muted, White, Pale, Violet, Stroke
from UI.X_Platform import Toolkit

from App.A_Workspace_Tools import Workspace_Tools

class Commands_Mixin(Graphics_Mixin,Workspace_Tools):
    def _Popup_Menu(self, Event, Actions, Parent=None):
        if getattr(self,"_Context_Menu",None):
            self._Context_Menu.Close()
        def _Draw_Icon(Drawing, Text, X, Y):
            Label = Text.split()[0]
            Name = {"Set":"Startup","Templates":"Studio","Browse":"Folder","Manage":"Studio",
                    "Rename":"Save as","Close":"Stop"}.get(Label,Label)
            for Line in Icon_Paths(Name):
                for (Left,Top),(Right,Bottom) in zip(Line,Line[1:]):
                    Drawing.DrawLine(X+Left,Y+Top,X+Right,Y+Bottom)
        self._Context_Menu = UI.Menu(Parent or self._Host,Background=self._Theme.Surface(White),
            Foreground=self._Theme.Foreground(Ink),Active_Background=self._Theme.Surface(Tint),
            Border_Color=self._Theme.Foreground("#AEB9D3"),Separator_Color=self._Theme.Surface(Stroke),
            Font_Family="Segoe UI",Icon_Size=16,Icon_Gap=8,Row_Height=29,Min_Width=192)
        self._Context_Menu._Draw_Icon = _Draw_Icon
        def _Guarded(Items):
            return {Name:_Guarded(Action) if isinstance(Action,dict) else
                    (lambda Function=Action:self._Guard(Function)) if Action else None
                    for Name,Action in Items.items()}
        self._Context_Menu.Set(_Guarded(Actions))
        self._Context_Menu.Open(Event=Event)

    def _Menu(self, Title, Rows, Hint="", Style="Browse", Preview=None, Tabs=None):
        from App.A_Choices import Choices
        self._Close_Dialog()
        self._Dialog = Choices(self,Title,list(Rows),Hint,Style,Preview,Tabs)

    def _Command_List(self, Title, Rows, Hint="Filter actions", Query="", Dynamic=None):
        self._Close_Dialog()
        self._Dismiss_Hints()
        Width = min(792, self._Width-24)
        Count = min(11, max(4, (self._Height - 206) // 37))
        Height = 153 + Count * 37
        def _Wrap(Items):
            def _Run(Action):
                self._Close_Dialog()
                self._Guard(Action)
            return [(Name,Description,(lambda A=Action:_Run(A)) if Action else None) for Name,Description,Action in Items]
        View = self._Dialog = UI.Command_Palette(
            self._Host,Left=(self._Width-Width)//2,Top=(self._Height-Height)//2,Width=Width,Height=Height,
            Title=Title,Placeholder=Hint,Home_Label="Studio",**self._Theme.Workbench_Colors()).Create()
        View._Select_First = True
        def _Open(Event):
            Hit = View._Hit(Event)
            if isinstance(Hit,int) and Hit==View._Index:
                View.Choose()
        View.Bind(On_Double_Click=_Open)
        View.Navigation(self._Close_Dialog,self._Studio)
        View.Set_Commands(_Wrap(Rows),(lambda Text:_Wrap(Dynamic(Text))) if Dynamic else None)
        if Query:
            View.Search(Query)
        View.Focus()

    def _Ask(self, Title, Default, Action, Hint="", Label="Apply"):
        self._Close_Dialog()
        Error = ""
        def _Submit():
            nonlocal Error
            try:
                Value = Field.Get()
                Action(Value)
                if self._Dialog is View:
                    self._Close_Dialog()
            except Exception as Problem:
                Error = str(Problem)
                self._Log(Error)
                if self._Dialog is View:
                    View.Redraw()
        def _Key(Event):
            if Event.GetKeyCode() == Toolkit.WXK_RETURN:
                _Submit()
            elif Event.GetKeyCode() == Toolkit.WXK_ESCAPE:
                self._Close_Dialog()
            else:
                Event.Skip()
        def _Draw(View):
            View.Draw_Box(0, 0, 610, 202, White, 8, Stroke)
            View.Text(21, 28, Title, Ink, 17, True, Limit=560)
            View.Text(21, 57, Hint, Muted, 12, Limit=568)
            View.Text(20, 131, Error, "#B33342", 12, Limit=565)
            View.Button(20, 152, 98, 32, "Cancel", self._Close_Dialog, Pale)
            View.Button(418, 152, 172, 32, Label, _Submit, Violet, White, True)
        View = self._Dialog = Panel(self._Host, (self._Width-610)//2, (self._Height-202)//2, 610, 202, _Draw)
        Field = Create_Entry(View, 20, 78, 570, 36, Default, Hint)
        Field._Input.Bind(Toolkit.EVT_KEY_DOWN, _Key)
        Field.Focus()
        Field._Input.SetSelection(0, -1)

    def _Studio(self, List_Only=False):
        if not List_Only:
            self._Sync_Code()
        Rows = [
            ("Project Explorer", "Screens, components, scripts and assets   ·   Ctrl+P", self._Explorer),
            ("Welcome and templates", "Recent projects and examples", self._Welcome),
            ("Agent access", "MCP   /   " + (self._Agent._Mode if getattr(self,"_Agent",None) else "Off"), self._Agent_Menu),
            ("Split design and code", "Toggle side by side", self._Toggle_Split),
            ("Background tasks","Progress, elapsed time and recent results",self._Activities.Open),
            ("Workspace layout", "Resize, collapse, restore", self._Layout_Tools),
            ("Panel settings", "Toolbox, Inspector and Output sizes", self._Panel_Settings),
            *self._Workspace_Commands(),
            *self._Manager_Commands(),
            ("Graphics manager", "OpenGL check, native rendering and offline Mesa packs", self._Graphics_Manager),
            ("Find in project", "Ctrl+Shift+F", self._Find_Project),
            ("Replace in project", "Ctrl+Shift+H", lambda:self._Find_Project(Replace=True)),
            ("Python tools", "Outline, references, rename and format", self._Python_Tools),
            ("Components", "Create, reuse or detach a frame", self._Components),
            ("Application themes", "Named colors and font sizes", self._Themes),
            ("Responsive layout", "Anchors, percentages, flow and breakpoints", self._Responsive),
            *self._Child_Command(),
            ("Preview size", "Desktop, laptop, tablet, mobile or custom", self._Devices),
            ("Arrange selection", "Lock, hide, group, order and space", self._Arrange),
            ("Frame library", "Save a frame for other projects", self._Frame_Library),
            ("Insert snippet", "Built-in and custom Python snippets", self._Snippets),
            ("Copy to another window", "Create a temporary transfer key", self._Share_Window),
            ("Paste from another window", "Enter a transfer key", self._Receive_Window),
            ("Assets", "Import, usage, duplicates and missing files", self._Assets),
            ("Problems", "Validate Python, handlers and images", self._Problems),
            ("Local history", "Inspect, compare and restore", self._History_Menu),
            ("Debug preview", "Breakpoints, stepping and variables", self._Debug_Menu),
            ("Compare", "Screens and Python", self._Compare),
            ("Switch Designer theme", "Light or dark", self._Toggle_Theme),
            ("Help", "Search the local manual", self._Open_Help),
        ]
        Rows = Rows + self._Folder_Actions() + self._Group_Commands() + self._Tool_Commands() + self._Python_Actions() + self._Arrange_Actions() + self._Template_Commands()
        if List_Only:
            return Rows
        self._Command_List("Studio    /    Commands",Rows,"Search commands or keyboard shortcuts")
