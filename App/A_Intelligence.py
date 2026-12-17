"""Local symbol and signature hints using only parsed project text."""

import ast
import keyword
import re
from Lib.L_Project import Project_Sources
from App.A_Code_Picker import Focus_Code

Functions = (ast.FunctionDef,ast.AsyncFunctionDef)

def _Scope(Tree, Line):
    Matches = [Node for Node in ast.walk(Tree) if isinstance(Node,Functions) and Node.lineno<=Line<=Node.end_lineno]
    return max(Matches,key=lambda Item:Item.lineno) if Matches else Tree

def _Locals(Scope):
    for Item in ast.iter_child_nodes(Scope):
        if isinstance(Item,(ast.ClassDef,*Functions)):
            yield Item.name,ast.unparse(Item.args) if isinstance(Item,Functions) else "class"
        elif isinstance(Item,ast.arg):
            yield Item.arg,ast.unparse(Item.annotation) if Item.annotation else "parameter"
        elif isinstance(Item,ast.AnnAssign) and isinstance(Item.target,ast.Name):
            yield Item.target.id,ast.unparse(Item.annotation)
        elif isinstance(Item,ast.Assign) and isinstance(Item.value,ast.Constant):
            for Target in Item.targets:
                if isinstance(Target,ast.Name):
                    yield Target.id,type(Item.value.value).__name__
        elif isinstance(Item,ast.Name) and isinstance(Item.ctx,ast.Store):
            yield Item.id,"local"
        elif not isinstance(Item,(ast.Lambda,ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp)):
            yield from _Locals(Item)

def Symbols(Document, File, Line):
    Items = {}
    for Name,Source in Project_Sources(Document).items():
        try:
            Tree = ast.parse(Source["code"])
        except SyntaxError:
            continue
        for Node in Tree.body:
            if isinstance(Node,Functions):
                Result = " -> "+ast.unparse(Node.returns) if Node.returns else ""
                Items[Node.name] = "("+ast.unparse(Node.args)+")"+Result
            elif isinstance(Node,ast.ClassDef):
                Items[Node.name] = "class"
        if Name==File:
            Items.update(_Locals(_Scope(Tree,Line)))
    return Items

def Rename_Local(Text, Line, Old, New):
    if not Old or not New.isidentifier() or keyword.iskeyword(New):
        raise ValueError("Choose a valid Python name.")
    Scope = _Scope(ast.parse(Text),Line)
    if not isinstance(Scope,Functions) or Old not in dict(_Locals(Scope)):
        raise ValueError("Select a local variable or parameter inside a function.")
    if any(isinstance(Node,(ast.Global,ast.Nonlocal,ast.Lambda,ast.comprehension,ast.ClassDef,*Functions))
           for Node in ast.walk(Scope) if Node is not Scope):
        raise ValueError("Nested or shared scopes require a manual review.")
    if any(isinstance(Node,ast.Name) and Node.id==New for Node in ast.walk(Scope)) or New in dict(_Locals(Scope)):
        raise ValueError("The new name already occurs in this scope.")
    Lines = Text.encode("utf-8").splitlines(True)
    Positions = []
    for Statement in Scope.body:
        for Node in ast.walk(Statement):
            if isinstance(Node,ast.Name) and Node.id==Old:
                Positions.append((Node.lineno-1,Node.col_offset))
    if any(Arg.arg==Old for Arg in ast.walk(Scope.args) if isinstance(Arg,ast.arg)):
        raise ValueError("Parameters can be passed by keyword. Review callers before renaming them.")
    if not Positions or not any(isinstance(Node,ast.Name) and isinstance(Node.ctx,ast.Store) and Node.id==Old for Node in ast.walk(Scope)):
        raise ValueError("Select a local assignment.")
    for Row,Column in sorted(Positions,reverse=True):
        Value = Lines[Row]
        Lines[Row] = Value[:Column]+New.encode()+Value[Column+len(Old.encode()):]
    Changed = b"".join(Lines).decode()
    ast.parse(Changed)
    return Changed

class Intelligence_Mixin:
    def _Intelligence_Commands(self):
        return [("Complete Python name","Ctrl+Shift+Space",self._Manual_Completion),
                ("File tab actions","Pin, close others and recent files",self._Tab_Actions),
                ("Editor preferences","Suggestions, diagnostics and performance",self._Editor_Preferences),
                ("Parameter hints and type","Current function call or identifier",lambda:self._Complete_Name(True)),
                ("Rename local variable","Only in this function",self._Rename_Local)]

    def _Manual_Completion(self):
        self._Open_Code()
        self._Code._Editor.SetFocus()
        self._Suggest(None)

    def _Editor_Preferences(self, Section=None):
        from App.A_Results import Minimum
        from App.A_Forms import Settings, Require_Number
        Values = self._Preferences
        def _Save(Draft):
            Draft["completion_length"] = Require_Number(Draft["completion_length"],"Minimum characters",1,12)
            Draft["search_budget"] = Require_Number(Draft["search_budget"],"Search memory",8,512)
            Seconds = Draft["autosave_seconds"]
            Draft["autosave_seconds"] = 0 if Seconds=="0" else Require_Number(Seconds,"Automatic save interval",10,3600)
            Values.update(Draft)
            self._Remember_Workspace()
            self._Reflow()
            self._Queue_Index()
        Rows = [("editor_font","Editor font",Values.get("editor_font","Consolas"),("Consolas","Cascadia Mono","Courier New")),
                ("editor_theme","Color scheme",Values.get("editor_theme","Follow Designer"),("Follow Designer","Dark","Light")),
                ("completion_length","Minimum characters",Minimum(self),"1–12"),
                ("search_budget","Search memory (MiB)",Values.get("search_budget",128),"8–512"),
                ("autosave_seconds","Automatic save (sec)",Values.get("autosave_seconds",0),"10–3600 or 0 to turn off")]
        Rows.extend((Key,Label,bool(Values.get(Key)),None) for Key,Label in (
            ("editor_map","Live code map and scope"),("light_editor","Lightweight editor"),
            ("format_save","Format the active file with Ruff on save"),("trim_save","Trim trailing whitespace on save")))
        Settings(self,"Editor preferences","Minimum characters applies to search and suggestions. Set automatic save to 0 to turn it off.",
                 Rows,_Save,Extra=None if Section else ("Editor shortcuts",self._Assign_Key),Section=Section)

    def _Assign_Key(self):
        Bindings = self._Preferences.setdefault("editor_shortcuts",{})
        def _Choose(Name):
            def _Set(Value):
                Key = Value.strip().upper()
                if Key and (not re.fullmatch("[A-Z]",Key) or Key in ("N","G")):
                    raise ValueError("Choose A–Z except N and G, or clear to remove.")
                if Key and Key in Bindings and Bindings[Key]!=Name:
                    raise ValueError("Already bound to "+Bindings[Key])
                for Letter,Label in list(Bindings.items()):
                    if Label==Name:
                        del Bindings[Letter]
                if Key:
                    Bindings[Key] = Name
                if self._Backend=="WB" and self._Code:
                    self._Code._Editor.extra["bound_keys"] = list(Bindings)
                    self._Code._Editor.dirty()
                self._Remember_Workspace()
            self._Ask(Name,"",_Set,"Ctrl+Alt plus one letter. Leave empty to remove.")
        Rows = [(Label,next(("Ctrl+Alt+"+Key for Key,Action in Bindings.items() if Action==Label),Hint),lambda Name=Label:_Choose(Name))
                for Label,Hint,Action in self._Studio(List_Only=True)]
        self._Menu("Additional editor shortcuts",Rows)

    def _Complete_Name(self, Information=False):
        self._Open_Code()
        self._Sync_Code()
        Editor = self._Code._Editor
        Start = Editor.GetSelection()[0]
        Before = self._Code.Get()[:Start]
        Index = self._Index()
        if not Index:
            return self._Log("Indexing project files.")
        Names = {}
        for Item in Index.Visible(self._Active_File,Before.count("\n")+1):
            Names.setdefault(Item.Name,Item.Detail())
        Prefix = re.search(r"\w*$",Before).group()
        if Information:
            Call = re.search(r"(\w+)\([^()]*$",Before)
            Word = Call[1] if Call else self._Word()
            return self._Log(Word+"   "+Names.get(Word,"No static type or signature found."))
        def _Insert(Name):
            Editor.Replace(Start-len(Prefix),Start,Name)
            End = Start-len(Prefix)+len(Name)
            Focus_Code(Editor,End,End)
            self._Sync_Code()
        Rows = [(Name,Detail,lambda N=Name:_Insert(N)) for Name,Detail in sorted(Names.items()) if Name.startswith(Prefix)]
        self._Menu("Python names",Rows or [("No matching names","Check syntax in this file",None)])

    def _Rename_Local(self):
        self._Open_Code()
        Text = self._Code.Get()
        Word = self._Word()
        Line = Text.count("\n",0,self._Code._Editor.GetSelection()[0])+1
        def _Rename(Name):
            if Text!=self._Code.Get():
                raise ValueError("File changed. Select the identifier again.")
            Updated = Rename_Local(Text,Line,Word,Name)
            self._Sync_Code()
            self._Code.Set(Updated)
            self._Sync_Code()
            self._Close_Dialog()
        self._Ask("Rename local variable",Word,_Rename,"Only ordinary assignments within this function are changed.")
