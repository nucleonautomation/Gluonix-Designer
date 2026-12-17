"""Navigation and editing tools operate on source text without importing it."""

import ast
import io
import re
import shutil
import subprocess
import tokenize
from copy import deepcopy

from App.A_Debug import Debug_Mixin
from UI.X_Platform import Toolkit
from Lib.L_Project import Project_Sources, Require_Identifier
from Lib.L_Preview import Temporary_Root

def _Symbols(Text):
    try:
        for Token in tokenize.generate_tokens(io.StringIO(Text).readline):
            if Token.type == tokenize.NAME:
                yield Token
    except (tokenize.TokenError, IndentationError):
        return

def Rename_Symbol(Document, Old, New):
    Require_Identifier(Old)
    Require_Identifier(New)
    Changed = deepcopy(Document)
    for Source in Project_Sources(Changed).values():
        Lines = Source["code"].splitlines(True)
        for Token in reversed(list(_Symbols(Source["code"]))):
            if Token.string == New:
                raise ValueError("That identifier already appears in this project.")
            if Token.string == Old:
                Row, Column = Token.start
                Line = Lines[Row-1]
                Lines[Row-1] = Line[:Column] + New + Line[Token.end[1]:]
        Source["code"] = "".join(Lines)
        for Node in Source.get("nodes", []):
            for Event, Handler in Node["events"].items():
                if Handler == Old:
                    Node["events"][Event] = New
    for Keys, Handler in Changed.get("options", {}).get("shortcuts", {}).items():
        if Handler == Old:
            Changed["options"]["shortcuts"][Keys] = New
    return Changed

def Format_Code(Text):
    Tool = shutil.which("ruff") or Temporary_Root / "Formatter/bin/ruff.exe"
    Result = subprocess.run([str(Tool), "format", "--isolated", "--no-cache", "-"], input=Text,
                            capture_output=True, encoding="utf-8", timeout=10,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if Result.returncode:
        raise ValueError(Result.stderr)
    return Result.stdout

from App.A_Transforms import Transforms

class Development_Mixin(Transforms, Debug_Mixin):
    def _Queue_Marks(self):
        if not self._Pending_Marks:
            self._Pending_Marks = True
            self._Root.After(140, self._Mark_Editor)

    def _Mark_Editor(self):
        self._Pending_Marks = False
        if not self._Code:
            return
        Name = self._Active_File
        Original = Project_Sources(self._Saved).get(Name, {}).get("code", "") if self._Saved else None
        Points = tuple(self._Breakpoints.get(Name, []))
        Key = (id(self._Code), Name, self._Code.Get(), Original, self._Code._Editor.GetSelection(), Points)
        if Key == getattr(self, "_Last_Mark", None):
            return
        self._Last_Mark = Key
        if getattr(self,"_Code_Map",None):
            self._Code_Map.Redraw()
        self._Toolbar.Redraw()
        Import_Key = (Name,Key[2],self._Interpreter(),self._Path)
        if Import_Key!=getattr(self,"_Import_Key",None):
            self._Import_Key = Import_Key
            self._Import_Issues = []
            if 24000<=len(Key[2])<=250000 and self._Preferences.get("check_imports",True):
                Folder = self._Path.parent if self._Path else self._Folder
                Ignored = self._Preferences.get("ignored_imports",{}).get(str(Folder),[])
                from pathlib import Path
                Local = [Path(Item["name"]).stem for Item in self._Document.get("scripts",[])]
                def _Finish_Imports(Marks):
                    if self._Import_Key==Import_Key and self._Code and self._Code.Get()==Key[2]:
                        self._Import_Issues = [tuple(Mark) for Mark in Marks]
                        self._Last_Mark = None
                        self._Queue_Marks()
                self._Dispatch_Work("Imports",[Key[2],str(Folder),self._Interpreter(),Ignored,Local],_Finish_Imports)
            elif len(Key[2])<24000:
                self._Import_Issues = self._Import_Marks(Key[2])
        File,Source,Issues = getattr(self,"_Static_Issues",("","",[]))
        Diagnostics = list(self._Import_Issues)
        Coverage_Text,Missed = getattr(self._History,"_Coverage_Lines",{}).get(Name,(None,[]))
        Editor = self._Code._Editor
        Missing = Missed if Coverage_Text==Key[2] else []
        if self._Backend=="TK":
            Editor._Uncovered = set(Missing)
        elif Editor.extra.get("uncovered",[])!=Missing:
            Editor.extra["uncovered"] = Missing
            Editor.dirty()
        if File==Name and Source==Key[2]:
            # Keep the actionable import problem when a second warning marks the same text.
            Import_Ranges = {Item[2:4] for Item in Diagnostics}
            Diagnostics.extend(Item for Item in Issues if Item[2:4] not in Import_Ranges)
        if 24000<=len(Key[2])<=250000:
            Code = self._Code
            Check = Key[2],Original,Code._Tab_Size_Value()
            if getattr(Code,"_Analysis_Key",None)!=Check:
                if getattr(Code,"_Waiting_Analysis",None)!=Check:
                    from threading import Event
                    if getattr(Code,"_Stop_Analysis",None):
                        Code._Stop_Analysis.set()
                    Stop = Code._Stop_Analysis = Event()
                    Code._Waiting_Analysis = Check
                    Job = self._Workers.Submit("Editor",Check,1,Cancel=Stop)
                    def _Apply():
                        if self._Code is not Code or Stop.is_set() or Job.cancelled():
                            return
                        if not Job.done():
                            self._Root.After(35,_Apply)
                            return
                        Code._Waiting_Analysis = None
                        if self._Active_File!=Name or self._Code.Get()!=Check[0]:
                            return
                        if Job.exception():
                            return self._Log("Editor analysis   "+str(Job.exception()))
                        from UI.X_Code_Tools import Changed_Lines
                        Pairs,Guides,Rows,Added,Error = Job.result()
                        Changes = Changed_Lines()
                        Changes.extend(Rows)
                        Changes._Added = Added
                        Code._Analysis = {int(K):V for K,V in Pairs.items()},Guides,Changes,Error
                        Code._Analysis_Key = Check
                        self._Last_Mark = None
                        self._Queue_Marks()
                    self._Root.After(35,_Apply)
                return
        Error = self._Code.Mark_Code(Original, Points, Diagnostics)
        if Error and Error != getattr(self, "_Last_Error", None):
            self._Log(f"{Name}   line {Error[0]}   {Error[1]}")
        self._Last_Error = Error
        self._Selection_Marks()

    def _Python_Key(self, Event, Key):
        if Event.ControlDown() and Event.AltDown() and 65<=Key<=90:
            Name = self._Preferences.get("editor_shortcuts",{}).get(chr(Key))
            for Label,Hint,Action in self._Studio(List_Only=True) if Name else ():
                if Name==Label:
                    self._Guard(Action)
                    return True
        if Event.ControlDown() and Key==9:
            self._Switch_Recent(Event.ShiftDown())
        elif Key==347:
            self._Next_Problem(Event.ShiftDown())
        elif Key == 351:
            self._References() if Event.ShiftDown() else self._Definition(Event.AltDown())
        elif Key == 348:
            self._Breakpoint()
        elif Key == 341:
            self._Scoped_Rename()
        elif Event.AltDown() and Key in (Toolkit.WXK_LEFT,Toolkit.WXK_RIGHT):
            self._Travel(Key==Toolkit.WXK_RIGHT)
        elif Event.ControlDown() and Event.ShiftDown() and Key==79:
            self._Inspect_Symbols("File symbols")
        elif Event.ControlDown() and Event.ShiftDown() and Key==84:
            self._Reopen_Code()
        elif Event.ControlDown() and Key==84:
            self._Inspect_Symbols("Project symbols")
        elif Event.ControlDown() and Key in (46,190):
            self._Quick_Fixes()
        elif Key == 70 and Event.AltDown() and Event.ShiftDown():
            self._Guard(self._Format)
        elif Key == 72 and Event.ControlDown() and Event.ShiftDown():
            self._Find_Project(Replace=True)
        elif Key == 70 and Event.ControlDown() and Event.ShiftDown():
            self._Find_Project()
        else:
            return False
        return True

    def _Python_Actions(self):
        return self._Edit_Actions()+[(Mode,"Code navigation",lambda Kind=Mode:self._Inspect_Symbols(Kind))
                for Mode in ("File symbols","Project symbols","Call hierarchy","TODO and FIXME","Code complexity")]+[
                ("Go to definition", "F12", self._Definition),
                ("Peek definition","Alt+F12",lambda:self._Definition(True)),
                ("Navigate back","Alt+Left",self._Travel),
                ("Navigate forward","Alt+Right",lambda:self._Travel(True)),
                ("Reopen closed file","Ctrl+Shift+T",self._Reopen_Code),
                ("Find widget references","Selected design control",self._Selected_References),
                ("Go to widget code","Selected widget handler or reference",self._Widget_Code),
                ("Show widget in Design","Widget path or event handler at the caret",self._Show_Widget_At_Caret),
                ("Widget handlers","Bound events",self._Widget_Handlers),
                ("Rename symbol","F2   ·   Review references",self._Scoped_Rename),
                ("Find references", "Shift+F12", self._References),
                ("Rename identifier by spelling", "All scopes, including unrelated names", self._Rename_Symbol),
                ("Project outline", "Functions, classes and docstrings", self._Outline_Project),
                ("Format current file", "Shift+Alt+F   ·   Ruff", self._Format),
                ("Folded file outline", "Expand a block or jump to a line", self._Folded),
                ("Toggle bookmark", "Current line", self._Bookmark),
                ("Go to bookmark", "This project", self._Bookmarks_Menu),
                ("Toggle breakpoint", "F9", self._Breakpoint)] + [
                    (Label, Keys, lambda A=Action: self._Edit_Selected(A)) for Label, Keys, Action in (
                        ("Toggle comment","Ctrl+/","Comment"), ("Duplicate lines","Ctrl+D","Duplicate"),
                        ("Move lines up","Alt+Up","Up"), ("Move lines down","Alt+Down","Down"))]

    def _Edit_Selected(self, Action):
        self._Open_Code()
        self._Code.Edit_Lines(Action)

    def _Python_Tools(self):
        self._Command_List("Python tools", self._Python_Actions())

    def _Jump(self, Name, Line=1, Column=0, Length=0):
        self._Remember_Jump()
        self._Sync_Code()
        Text = Project_Sources(self._Document)[Name]["code"]
        Start = sum(map(len, Text.splitlines(True)[:max(0, Line-1)])) + Column
        self._Open_Code()
        self._Positions[Name] = (Start, Start+Length)
        self._File_Scroll.pop(Name,None)
        self._Load_File(Name)

    def _Word(self):
        if self._Code:
            Start, End = self._Code._Editor.GetSelection()
            for Match in re.finditer(r"\b[A-Za-z_]\w*\b", self._Code.Get()):
                if Match.start() <= Start <= Match.end():
                    return Match.group()
        return ""

    def _Find_Project(self, Query=None, References=False, Replace=False):
        self._Close_Dialog()
        self._Close_Search()
        self._Dismiss_Hints()
        self._Results_Panel().Open(Query,Replace,References=References)

    def _Outline_Project(self, Word=""):
        self._Sync_Code()
        Rows = []
        for File, Source in Project_Sources(self._Document).items():
            try:
                Module = ast.parse(Source["code"])
            except SyntaxError:
                continue
            for Item in ast.walk(Module):
                if isinstance(Item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and (not Word or Item.name == Word):
                    Info = (ast.get_docstring(Item) or "").partition("\n")[0]
                    Rows.append((Item.name + "   " + Info, f"{File}   ·   {Item.lineno}",
                                 lambda F=File,N=Item.lineno: self._Jump(F,N)))
        if Word and len(Rows) == 1:
            Rows[0][2]()
        else:
            self._Menu("Definitions   /   "+Word if Word else "Project outline", Rows)

    def _Rename_Symbol(self):
        self._Sync_Code()
        Old = self._Word()
        if not Old:
            self._Log("Place the caret on an identifier first.")
            return
        def _Rename(New):
            Before = deepcopy(self._Document)
            self._History._Document = Rename_Symbol(Before, Old, New)
            self._History.Commit(Before)
            self._Load_File(self._Active_File)
            self._Refresh()
        self._Ask("Rename   /   "+Old, Old, _Rename, "All matching identifiers and handlers, across all scopes. Strings stay unchanged.", "Rename all")

    def _Bookmark(self):
        self._Open_Code()
        Number = self._Code.Get().count("\n", 0, self._Code._Editor.GetSelection()[0])+1
        Key = (self._Active_File, Number)
        self._Bookmarks.symmetric_difference_update({Key})
        self._Log(("Bookmarked " if Key in self._Bookmarks else "Removed bookmark ")+f"{Key[0]}   ·   {Number}")

    def _Bookmarks_Menu(self):
        self._Sync_Code()
        Sources = Project_Sources(self._Document)
        Rows = [(Name, f"Line {Line}", lambda N=Name,L=Line: self._Jump(N,L))
                for Name,Line in sorted(self._Bookmarks) if Name in Sources]
        self._Menu("Bookmarks", Rows or [("Add bookmark","Current line",self._Bookmark)])

    def _Folded(self):
        self._Sync_Code()
        File = self._Active_File
        Text = Project_Sources(self._Document)[File]["code"]
        Blocks = {Item.lineno:Item.end_lineno for Item in ast.walk(ast.parse(Text))
                  if isinstance(Item,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and Item.end_lineno>Item.lineno}
        Folded = set(Blocks)
        def _Toggle(Line):
            Folded.symmetric_difference_update({Line})
            _Render()
        def _Render():
            Rows = []
            Skip = 0
            for Number, Line in enumerate(Text.splitlines(),1):
                if Number <= Skip:
                    continue
                if Number in Blocks:
                    Closed = Number in Folded
                    Rows.append((("▸ " if Closed else "▾ ")+Line.strip(),f"{Number} – {Blocks[Number]}",lambda N=Number:_Toggle(N)))
                    if Closed:
                        Skip = Blocks[Number]
                        continue
                if Line.strip():
                    Rows.append((Line, f"Edit line {Number}", lambda N=Number:self._Jump(File,N)))
            self._Menu("Folded outline   /   "+File, Rows, "Choose a triangle to expand or collapse. Select a line to edit the original.","Report")
        _Render()

    def _Format(self):
        self._Open_Code()
        Value = Format_Code(self._Code.Get())
        if Value != self._Code.Get():
            self._Code._Editor.Replace(0, len(self._Code.Get()), Value)
            self._Sync_Code()
        self._Log("Formatted " + self._Active_File)
