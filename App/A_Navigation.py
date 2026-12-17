"""Source navigation and symbol-aware review without running project code."""
import ast
import re
from copy import deepcopy
from difflib import unified_diff
from App.A_Code_Picker import Catalog, Focus_Code
from App.A_Matches import Hit, Replace_Text
from Lib.L_Project import Project_Sources, Require_Identifier, Widget_Paths

def References(Index, Target):
    Hits = []
    for File,Source in Index._Files.items():
        if File in Index._Templates and File!=Target.File:
            continue
        Positions = set()
        for Item in Source._Items:
            if (Item.File,Item.Scope,Item.Name)!=(Target.File,Target.Scope,Target.Name):
                continue
            if Source._Lines[Item.Line-1].startswith(Item.Name,Item.Column):
                Positions.add((Item.Line,Item.Column))
        for Scope,Node in Source._Uses:
            if Node.id!=Target.Name:
                continue
            Item = Index.Lookup(File,Node.lineno,Node.id)
            if Item and (Item.File,Item.Scope)==(Target.File,Target.Scope):
                Positions.add((Node.lineno,Source.Position(Node)-Source._Offsets[Node.lineno-1]))
        if Target.Kind in ("attribute","method","property") or Target.Scope in Index._Files[Target.File]._Classes:
            for Node in ast.walk(Source._Tree):
                if not isinstance(Node,ast.Attribute) or Node.attr!=Target.Name or not isinstance(Node.value,ast.Name):
                    continue
                if Target in Index.Members(File,Node.lineno,Node.value.id):
                    Line = Source._Lines[Node.end_lineno-1]
                    Column = len(Line.encode()[:Node.end_col_offset].decode())-len(Node.attr)
                    Positions.add((Node.end_lineno,Column))
        for Line,Column in sorted(Positions):
            Start = Source._Offsets[Line-1]+Column
            Hits.append(Hit(File,Start,Start+len(Target.Name),Line,Column,Source._Lines[Line-1].strip(),Target.Name,""))
    return Hits

class Navigation:
    def _Code_Location(self):
        if self._Code:
            return self._Active_File,self._Code._Editor.GetSelection()

    def _Remember_Jump(self):
        Location = self._Code_Location()
        if Location and not getattr(self,"_Returning",False):
            if not self._Back or self._Back[-1]!=Location:
                self._Back = self._Back[-99:]+[Location]
            self._Forward.clear()

    def _Travel(self, Forward=False):
        Source,Destination = (self._Forward,self._Back) if Forward else (self._Back,self._Forward)
        Files = Project_Sources(self._Document)
        while Source:
            File,Selection = Source.pop()
            if File in Files:
                if self._Code_Location():
                    Destination.append(self._Code_Location())
                self._Returning = True
                try:
                    self._Jump(File)
                    Length = len(Files[File]["code"])
                    Focus_Code(self._Code._Editor,*[min(Value,Length) for Value in Selection])
                finally:
                    self._Returning = False
                return

    def _Symbol(self):
        if not self._Code:
            return None
        Index = self._Index()
        Word = self._Word()
        if not Word or not Index:
            return None
        Text = self._Code.Get()
        Start = self._Code._Editor.GetSelection()[0]
        Line = Text.count("\n",0,Start)+1
        Prefix = re.search(r"((?:\w+\.)*)\w*$",Text[:Start])[1]
        if Prefix:
            return next((Item for Item in Index.Members(self._Active_File,Line,Prefix[:-1]) if Item.Name==Word),None)
        return Index.Lookup(self._Active_File,Line,Word)

    def _Widget_Definition(self):
        Start = self._Code._Editor.GetSelection()[0]
        Text = self._Code.Get()
        End = Start+len(re.match(r"\w*",Text[Start:])[0])
        Match = re.search(r"\bRoot\.([\w.]+)$",Text[:End])
        if not Match:
            return False
        Target = Catalog(self._Document).get(Match[1])
        if not Target:
            return False
        for Index,Page in enumerate(self._Document["screens"]):
            if Page["id"]==Target["id"] or Target in Page["nodes"]:
                self._Navigate(Index,"Design",None if Page["id"]==Target["id"] else Target["id"])
                return True
        return False

    def _Definition(self, Peek=False):
        if not self._Code:
            return self._Outline_Project()
        if not Peek and self._Widget_Definition():
            return
        Item = self._Symbol()
        if not Item or Item.File not in Project_Sources(self._Document):
            return self._Outline_Project(self._Word())
        Index = self._Index()
        Items = Index._Globals.get(Item.Name,[]) if not Item.Scope else [Item]
        if len(Items)>1:
            return self._Menu("Definitions",[(Value.Name+Value.Signature,f"{Value.File} · {Value.Line}",lambda Target=Value:self._Jump(Target.File,Target.Line)) for Value in Items])
        Source = Index._Files[Item.File]
        Column = Item.Column
        if Peek:
            Rows = [(Text,f"{Item.File} · {Number}",lambda Row=Number:self._Jump(Item.File,Row))
                    for Number,Text in enumerate(Source._Lines[Item.Line-1:Item.Line+8],Item.Line)]
            self._Menu("Peek   "+Item.Name,Rows,"","Report")
        else:
            self._Jump(Item.File,Item.Line,Column,len(Item.Name))

    def _References(self):
        Item = self._Symbol()
        if not Item or Item.File not in Project_Sources(self._Document):
            return self._Find_Project(self._Word(),True)
        Index = self._Index()
        Hits = References(Index,Item)
        Rows = [(Hit.Preview,f"{Hit.File} · {Hit.Line}:{Hit.Column+1}",lambda Value=Hit:self._Jump(Value.File,Value.Line,Value.Column,len(Value.Value))) for Hit in Hits]
        self._Menu("References   "+Item.Name,Rows,"","Report")

    def _Inspect_Symbols(self, Mode):
        self._Open_Code()
        Index = self._Index()
        if not Index:
            return self._Log("Indexing project files. Try again shortly.")
        Rows = []
        Word = self._Word()
        for File,Source in Index._Files.items():
            if Mode=="File symbols" and File!=self._Active_File:
                continue
            if Mode=="Call hierarchy":
                for Node in ast.walk(Source._Tree):
                    if isinstance(Node,ast.Call) and isinstance(Node.func,(ast.Name,ast.Attribute)):
                        Name = ast.unparse(Node.func)
                        Caller = ".".join(Source.Scope(Node.lineno)) or File
                        if Word in (Name.split(".")[-1],Caller.split(".")[-1]):
                            Rows.append((Caller+" → "+Name,f"{File} · {Node.lineno}",lambda Name=File,Line=Node.lineno:self._Jump(Name,Line)))
            elif Mode=="TODO and FIXME":
                for Number,Text in enumerate(Source._Lines,1):
                    if re.search(r"#.*\b(?:TODO|FIXME)\b",Text,re.I):
                        Rows.append((Text.strip(),f"{File} · {Number}",lambda Name=File,Line=Number:self._Jump(Name,Line)))
            elif Mode=="Code complexity":
                for Node in ast.walk(Source._Tree):
                    if isinstance(Node,(ast.FunctionDef,ast.AsyncFunctionDef)):
                        Branches = sum(isinstance(Child,(ast.If,ast.For,ast.While,ast.ExceptHandler,ast.IfExp,ast.comprehension,ast.BoolOp)) for Child in ast.walk(Node))
                        Rows.append((Node.name+"   ·   "+str(Branches)+" branches",f"{File} · {Node.lineno}",lambda Name=File,Line=Node.lineno:self._Jump(Name,Line)))
            else:
                for Item in Source._Items:
                    Rows.append((".".join((*Item.Scope,Item.Name))+"   "+Item.Detail(),f"{File} · {Item.Line}",lambda Value=Item:self._Jump(Value.File,Value.Line)))
        self._Menu(Mode,Rows or [("No matches","",None)])

    def _Review_Changes(self, Title, Changes, Rename=None):
        self._Sync_Code()
        Before = deepcopy(self._Document)
        Sources = Project_Sources(Before)
        History = self._History
        if Rename:
            Old,New = Rename
            Definitions = [(File,Node.name) for File,Item in Sources.items() for Node in ast.parse(Item["code"]).body
                           if isinstance(Node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and Node.name in (Old,New)]
            if len(Definitions)!=1 or Definitions[0][1]!=Old or Definitions[0][0] not in Changes:
                return self._Log("Ambiguous definition. Check duplicate names before updating bindings.")
        Lines = []
        for File,Updated in Changes.items():
            Original = Sources[File]["code"]
            if Original==Updated:
                continue
            ast.parse(Updated)
            Lines.extend(unified_diff(Original.splitlines(),Updated.splitlines(),File,File,lineterm=""))
        if not Lines:
            return self._Log("No changes.")
        def _Apply():
            self._Sync_Code()
            if History is not self._History or self._Document!=Before:
                return self._Log("Project changed. Review a fresh preview.")
            if Rename:
                Old,New = Rename
                Edited = deepcopy(Before)
                for Name,Source in Project_Sources(Edited).items():
                    if Name in Changes:
                        Source["code"] = Changes[Name]
                    for Node in Source.get("nodes",[]):
                        for Key,Handler in Node["events"].items():
                            if Handler==Old:
                                Node["events"][Key] = New
                Keys = Edited.get("options",{}).get("shortcuts",{})
                for Key,Handler in Keys.items():
                    if Handler==Old:
                        Keys[Key] = New
                self._History._Document = Edited
                self._History.Commit(Before)
                self._Load_File(self._Active_File)
                self._Refresh()
            else:
                self._Apply_Buffers(Changes)
        Rows = [("Apply changes","One undo step"+(" including event bindings" if Rename else ""),_Apply),("Cancel","Close preview",lambda:None)]
        self._Menu(Title,Rows+[(Line,"",None) for Line in Lines],"Review changes before choosing Apply","Review")

    def _Scoped_Rename(self):
        Target = self._Symbol()
        if not Target or Target.Kind in ("module","import","parameter"):
            return self._Log("Select a project definition, ordinary variable or method. Imports and parameters require manual review.")
        Index = self._Index()
        if len(Index._Globals.get(Target.Name,()))>1 and not Target.Scope:
            return self._Log("Multiple declarations share this name. Review the definitions first.")
        Sources = {Name:Source._Text for Name,Source in Index._Files.items()}
        if any(isinstance(Node,(ast.Global,ast.Nonlocal)) and Target.Name in Node.names
               for Source in Index._Files.values() for Node in ast.walk(Source._Tree)):
            return self._Log("This name has global or nonlocal declarations. Review references before editing.")
        Hits = References(Index,Target)
        def _Change(New):
            Require_Identifier(New)
            if any(any(Item.Name==New for Item in Source._Items) for Source in Index._Files.values()):
                raise ValueError("That name already exists. Choose a different name.")
            if self._Snapshot()[0]!=Sources:
                raise ValueError("The project changed. Request a new rename.")
            Changes = Replace_Text(Sources,[Item._replace(Replacement=New) for Item in Hits])
            Rename = (Target.Name,New) if not Target.Scope and Target.Kind=="function" else None
            self._Review_Changes("Rename   "+Target.Name,Changes,Rename)
        self._Ask("Rename symbol",Target.Name,_Change,"Review statically resolved references. Dynamic uses need a manual check.","Preview")

    def _Selected_References(self):
        Path = Widget_Paths(self._Document)[self._Node["id"]]
        self._Find_Project("Root."+Path,True)

    def _Widget_Handlers(self):
        self._Menu("Widget handlers",[(Key,Name,lambda Handler=Name:self._Outline_Project(Handler)) for Key,Name in self._Node.get("events",{}).items() if Name] or [("No bound events","",None)])
