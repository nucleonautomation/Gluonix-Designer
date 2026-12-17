"""Integrated reference, diagnostics, project files, terminal and review panels."""

from functools import lru_cache
import json
import textwrap
from UI.X_Platform import Toolkit
from Lib.L_Project import Project_Sources
from Lib.L_Preview import Source_Root
from App.A_Debug import Diagnostics
from App.A_Checks import Checks_Mixin, Layout_Issues
from App.A_Panel import Panel, Create_Entry, Ink, Muted, Violet, Tint, Pale
from App.A_Processes import Processes_Mixin
from App.A_Intelligence import Intelligence_Mixin

@lru_cache(maxsize=1)
def _Manual():
    Text = (Source_Root/"Help/assets/Search.js").read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(Text[Text.index("{"):])[0]["Topics"]

class Utility_Mixin(Processes_Mixin, Checks_Mixin, Intelligence_Mixin):
    def _Tool_Commands(self):
        return self._Panel_Commands()+self._Process_Commands()+self._Intelligence_Commands()+[
            ("Layout validation","Check bounds, overlaps and contrast",self._Check_Layout),
            ("Shared widget styles","Save or apply linked appearance",self._Styles),
            ("Context help","F1   /   Search the offline SDK here",self._Context_Help),
            ("Project files","Assets, nested scripts and screens",lambda:self._Add_Group("Files")),
            ("Search panel","Keep results beside the editor",lambda:self._Add_Group("Search")),
            ("Recovery drafts","Reopen a local snapshot",self._Recover_Drafts),
            ("Live properties","Toggle visual updates in a running preview",self._Toggle_Properties),
        ]

    def _Toggle_Properties(self):
        self._Live_Properties = not getattr(self,"_Live_Properties",False)
        self._Log("Live property updates "+("enabled" if self._Live_Properties else "disabled"))

    def _Recover_Drafts(self):
        Items = sorted(self._Recovery_Dir.glob("*.gluonix"),key=lambda File:File.stat().st_mtime,reverse=True)
        from datetime import datetime
        Rows = [(datetime.fromtimestamp(File.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),File.stem,
                 lambda F=File:self._Open_File(F)) for File in Items if File!=self._Recovery]
        self._Menu("Recovery drafts",Rows or [("No other recovery snapshots","",None)])

    def _Context_Help(self):
        Term = self._Word() or self._Node.get("kind","")
        Group = next((G for G in self._Groups if G._Kind=="Help"),None)
        if not Group:
            Group = self._Add_Group("Help",Build=False)
        Group._Query = Term
        Group._Article = ""
        self._Reflow()
        if Group._Floating:
            Group._Build()

    def _Review(self, Title, Lines):
        Group = self._Add_Group("Review",Side="Bottom",Build=False)
        Group._Lines = [Title,*Lines] if Lines else [Title,"No differences"]
        self._Reflow()

    def _File_Actions(self, Name):
        if Name=="main.py" or Name.startswith(("Screens/","Components/")):
            return self._Jump(Name)
        def _Prompt(Delete=False):
            self._Open_Code()
            self._File_Prompt(Name,Delete)
        self._Menu(Name,[("Open","Python",lambda:self._Jump(Name)),("Rename or move","Nested paths supported",_Prompt),
                         ("Remove from project","Review before saving",lambda:_Prompt(True))],"","Cards")

    def _Tool_Rows(self, Group):
        Query = getattr(Group,"_Query","").strip().casefold()
        if Group._Kind=="Terminal":
            return [(Line,"",None) for Line in (self._Terminal_Lines or ["Start a project terminal to run commands."])]
        if Group._Kind=="Review":
            return [(Line,"",None) for Line in getattr(Group,"_Lines",[])]
        if Group._Kind=="Help":
            if getattr(Group,"_Article",""):
                Topic = _Manual()[Group._Article]
                Columns = max(20,(int(Group._Frame._Width)-35)//8)
                return [(Topic[0],"Back",lambda:self._Read_Article(Group,""))]+[(Line,"",None) for Line in textwrap.wrap(Topic[4],Columns)]
            Matches = [(Key,Topic) for Key,Topic in _Manual().items() if Query in (Topic[0]+" "+Topic[4]).casefold()]
            Matches.sort(key=lambda Item:Query not in Item[1][0].casefold())
            return [(Topic[0],Topic[2],lambda K=Key:self._Read_Article(Group,K)) for Key,Topic in Matches]
        if Group._Kind=="Problems":
            Warnings = Diagnostics(self._Document,self._Path.parent if self._Path else self._Folder)+list(Layout_Issues(self._Document))
            for File,Item in Project_Sources(self._Document).items():
                Warnings.extend((Mark[1],File,Mark[0],None) for Mark in self._Import_Marks(Item["code"]))
            return [(Reason,Name,lambda F=Name,L=Line,P=Position:self._Locate_Widget(*P) if P else self._Jump(F,L))
                    for Reason,Name,Line,Position in Warnings if Query in (Reason+" "+Name).casefold()]
        Sources = Project_Sources(self._Document)
        if Group._Kind=="Search":
            from App.A_Results import Minimum
            import re
            Query = getattr(Group,"_Query","")
            if len(Query)<Minimum(self):
                return []
            Pattern = re.compile(re.escape(Query),re.I)
            Rows = []
            for Name,Source in Sources.items():
                for Row,Line in enumerate(Source["code"].splitlines(),1):
                    for Match in Pattern.finditer(Line):
                        Rows.append((Line.strip(),Name+" "+str(Row),lambda F=Name,R=Row,C=Match.start():self._Jump(F,R,C,len(Query))))
            return Rows
        Rows = [("+ Python file","Nested folders",lambda:self._Ask("New Python file","Helpers.py",self._Create_Named_Script)),
                ("Assets","Import and replace",self._Assets)]
        Rows.extend((Name,"Python",lambda N=Name:self._File_Actions(N)) for Name in Sources if Query in Name.casefold())
        if self._Path:
            Folder = self._Path.parent/"Assets"
            if Folder.is_dir() and not Folder.is_symlink():
                Rows.extend((File.relative_to(Folder.parent).as_posix(),"Asset",self._Assets)
                            for File in Folder.rglob("*") if File.is_file() and Query in File.name.casefold())
        return Rows

    def _Create_Named_Script(self, Name):
        self._Open_Code()
        self._Edit_File(None,Name)
        self._Refresh_Tools()

    def _Read_Article(self, Group, Key):
        Group._Article = Key
        Group._Offset = 0
        Group._Tool.Redraw()

    def _Utility_Panel(self, Group, Width, Height):
        Terminal = Group._Kind=="Terminal"
        Group._Offset = 0
        def _Scroll(Delta):
            Group._Offset = max(0,Group._Offset+Delta)
            View.Redraw()
        def _Draw(View):
            Width = View._Canvas_Width
            Limit = max(1,(View._Canvas_Height-54)//24)
            Rows = self._Tool_Rows(Group)
            Last = max(0,len(Rows)-Limit)
            Group._Offset = min(Last,Group._Offset)
            Start = Last-Group._Offset if Terminal else Group._Offset
            View.Button(Width-74,8,30,30,"‹",lambda:_Scroll(Limit if Terminal else -Limit),Pale)
            View.Button(Width-40,8,30,30,"›",lambda:_Scroll(-Limit if Terminal else Limit),Pale)
            if Terminal:
                Running = self._Active_Shell() and self._Active_Shell()._Shell.Running()
                Action = self._Stop_Terminal if Running else self._Start_Terminal
                View.Button(Width-149,8,70,30,"Stop" if Running else "Start",lambda:self._Guard(Action),Tint,Violet)
            elif Group._Kind=="Help":
                View.Button(Width-149,8,70,30,"Manual",self._Open_Help,Tint,Violet)
            for Index,(Label,Detail,Action) in enumerate(Rows[Start:Start+Limit]):
                Y = 48+Index*24
                if Action and View.Action(6,Y,Width-12,24,lambda A=Action:self._Guard(A)):
                    View.Draw_Box(6,Y,Width-12,24,Tint,4)
                Color = "#20875B" if Label.startswith("+") else "#C44852" if Label.startswith("-") else Ink
                View.Text(12,Y+12,Label,Color,12,Limit=max(1,Width-(145 if Detail else 22)),Mono=Terminal or Group._Kind=="Review")
                if Detail:
                    View.Text(Width-10,Y+12,Detail,Muted,11,Anchor="rm",Limit=122)
            if not Rows:
                View.Text(12,64,"Enter a search" if Group._Kind=="Search" else "No results",Muted,12)
        View = Group._Tool = Panel(Group._Surface,0,34,Width,Height,_Draw)
        View.Bind(On_Mouse_Wheel=lambda Event:_Scroll((-3 if Event.event.GetWheelRotation()>0 else 3)*(-1 if Terminal else 1)))
        Field = View._Filter = Create_Entry(View,9,8,max(40,Width-(164 if Terminal or Group._Kind=="Help" else 90)),30,
                             "" if Terminal else getattr(Group,"_Query",""),"Command" if Terminal else "Search")
        def _Change(Event):
            Group._Query = Field.Get()
            self._Read_Article(Group,"")
        def _Send(Event):
            if Event.event.GetKeyCode()==Toolkit.WXK_RETURN:
                self._Guard(lambda:self._Terminal_Send(Field.Get()))
                Field.Set("")
        if Terminal:
            Field.Bind(On_Key_Release=_Send)
        else:
            Field.Bind(On_Change=_Change)
