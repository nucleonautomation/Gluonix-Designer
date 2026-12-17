"""Static, per-project Python name index. Keep source and installed packages inert."""
import ast
import builtins
import inspect
import keyword
import re
import sys
from bisect import bisect_left
from difflib import get_close_matches
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

_Functions = (ast.FunctionDef,ast.AsyncFunctionDef)
_Scopes = (*_Functions,ast.ClassDef)
_Types = {ast.List:"list",ast.ListComp:"list",ast.Dict:"dict",ast.DictComp:"dict",ast.Set:"set",ast.SetComp:"set",ast.Tuple:"tuple"}
_Standard = {Name:Value for Name,Value in vars(builtins).items() if not Name.startswith("_")}

class Symbol(NamedTuple):
    Name: str
    Kind: str
    Type: str = ""
    Signature: str = ""
    File: str = ""
    Line: int = 0
    Note: str = ""
    Scope: tuple = ()
    Parents: tuple = ()
    Column: int = 0

    def Detail(self):
        return self.Signature or self.Type or self.Kind

def _Describe(Name, Value, Kind):
    Signature = ""
    if callable(Value):
        try:
            Signature = str(inspect.signature(Value))
            Signature = re.sub(r"^\(self,? ?(?:/,? ?)?","(",Signature)
        except (ValueError,TypeError):
            pass
    return Symbol(Name,Kind,Name if isinstance(Value,type) else "",Signature,"Python",0,(getattr(Value,"__doc__","") or " ").split("\n")[0])

@lru_cache(maxsize=1)
def _Builtins():
    return tuple([Symbol(Name,"keyword") for Name in keyword.kwlist]+[
        _Describe(Name,Value,"class" if isinstance(Value,type) else "function" if callable(Value) else "value")
        for Name,Value in _Standard.items()])

@lru_cache(maxsize=64)
def _Members(Name):
    Target = _Standard.get(Name)
    if not isinstance(Target,type):
        return ()
    return tuple(_Describe(Key,Value,"method" if callable(Value) else "attribute")
                 for Base in Target.__mro__ for Key,Value in vars(Base).items() if not Key.startswith("_"))

def _Annotation(Node):
    return ast.unparse(Node).split("[")[0] if Node else ""

def _Type(Node):
    if isinstance(Node,ast.Constant):
        return type(Node.value).__name__
    if isinstance(Node,ast.Call):
        return ast.unparse(Node.func)+"()"
    if isinstance(Node,ast.Name):
        return "="+Node.id
    if isinstance(Node,ast.JoinedStr):
        return "str"
    return _Types.get(type(Node),"")

def _Parse(Text, Errors):
    # Mask the unfinished statement and retain enclosing scopes while typing.
    for Attempt in range(5):
        try:
            return ast.parse(Text)
        except SyntaxError as Error:
            if not Attempt:
                Errors.append((Error.lineno or 1,Error.msg))
            if not Error.lineno:
                break
            Lines = Text.split("\n")
            Row = min(len(Lines),Error.lineno)-1
            Line = Lines[Row]
            Indent = Line[:len(Line)-len(Line.lstrip())]
            Lines[Row] = "" if Line.strip()=="pass" else Indent+"pass"
            Text = "\n".join(Lines)
        except (RecursionError,ValueError,OverflowError):
            break
    return ast.Module(body=[],type_ignores=[])

class File_Index(ast.NodeVisitor):
    def __init__(self, Name, Text, Summary=None):
        self._Name = Name
        self._Text = Text
        self._Scope = ()
        self._Classes = set()
        self._Blocks,self._Items,self._Uses,self._Keys = [],[],[],set()
        self._Errors = []
        self._Lines = Text.split("\n")
        self._Offsets = [0]
        for Line in self._Lines:
            self._Offsets.append(self._Offsets[-1]+len(Line)+1)
        if Summary is None:
            self._Tree = _Parse(Text,self._Errors)
            try:
                self.visit(self._Tree)
            except RecursionError:
                pass
            self._References = {}
            for Scope,Node in self._Uses:
                self._References.setdefault(Node.id,Node.lineno)
        else:
            Items,Blocks,Classes,Keys,self._Errors,self._References = Summary
            self._Items = [Symbol(*Row[:7],tuple(Row[7]),tuple(Row[8]),Row[9]) for Row in Items]
            self._Blocks = [(Start,End,tuple(Scope)) for Start,End,Scope in Blocks]
            self._Classes = set(map(tuple,Classes))
            self._Keys = set(Keys)
            del self._Uses
        self._Globals = tuple(Item for Item in self._Items if not Item.Scope)
        self._By_Scope = {}
        for Item in self._Items:
            self._By_Scope.setdefault(Item.Scope,[]).append(Item)
        self._Starts = [Start for Start,End,Path in self._Blocks]
        self._Prior = []
        Stack = []
        for Index,(Start,End,Scope) in enumerate(self._Blocks):
            while Stack and self._Blocks[Stack[-1]][1]<Start:
                Stack.pop()
            self._Prior.append(Stack[-1] if Stack else -1)
            Stack.append(Index)
        self._Names = {}
        for Item in self._Items:
            self._Names.setdefault((Item.Scope,Item.Name),[]).append(Item)

    def Summary(self):
        return self._Items,self._Blocks,list(self._Classes),list(self._Keys),self._Errors,self._References

    def __getattr__(self, Key):
        if Key not in ("_Tree","_Uses"):
            raise AttributeError(Key)
        # Keep the heavyweight syntax tree out of cold, inactive files.
        Source = File_Index(self._Name,self._Text)
        self._Tree,self._Uses = Source._Tree,Source._Uses
        return vars(self)[Key]

    def Position(self, Node):
        return self._Offsets[Node.lineno-1]+len(self._Lines[Node.lineno-1].encode()[:Node.col_offset].decode())

    def Scope(self, Line):
        Index = bisect_left(self._Starts,Line+1)-1
        while Index>=0:
            Start,End,Path = self._Blocks[Index]
            if Line<=End:
                return Path
            Index = self._Prior[Index]
        return ()

    def _Add(self, Name, Kind, Node, Type="", Signature="", Scope=None, Parents=()):
        Note = (ast.get_docstring(Node) or "").partition("\n")[0] if isinstance(Node,_Scopes) else ""
        # Python reports UTF-8 byte offsets. Keep exact character columns for repeated names on one line.
        Row = Node.end_lineno if isinstance(Node,ast.Attribute) else Node.lineno
        Line = self._Lines[Row-1]
        Offset = Node.end_col_offset if isinstance(Node,ast.Attribute) else Node.col_offset
        Column = Offset if Line.isascii() else len(Line.encode()[:Offset].decode())
        if isinstance(Node,ast.Attribute):
            Column -= len(Name)
        elif isinstance(Node,_Scopes):
            Keyword = "class" if isinstance(Node,ast.ClassDef) else "def"
            Column = max(0,Line.find(Name,Line.find(Keyword,Column)+len(Keyword)))
        elif isinstance(Node,(ast.Import,ast.ImportFrom)):
            Column = max(0,Line.find(Name,Column))
        self._Items.append(Symbol(Name,Kind,Type,Signature,self._Name,Row,Note,self._Scope if Scope is None else Scope,Parents,Column))

    def _Block(self, Node):
        self._Scope += (Node.name,)
        self._Blocks.append((Node.lineno,Node.end_lineno,self._Scope))
        self.generic_visit(Node)
        self._Scope = self._Scope[:-1]

    def visit_ClassDef(self, Node):
        self._Classes.add(self._Scope+(Node.name,))
        self._Add(Node.name,"class",Node,Node.name,Parents=tuple(ast.unparse(Base) for Base in Node.bases))
        self._Block(Node)

    def visit_FunctionDef(self, Node):
        Method = self._Scope in self._Classes
        Signature = ast.unparse(Node.args)
        if Method:
            Signature = re.sub(r"^(?:self|cls)\b,? ?","",Signature)
        Returns = _Annotation(Node.returns)
        if not Returns:
            Returns = next((_Type(Line.value) for Line in Node.body if isinstance(Line,ast.Return)),"")
        Property = any(isinstance(Item,ast.Name) and Item.id=="property" for Item in Node.decorator_list)
        self._Add(Node.name,"property" if Property else "method" if Method else "function",Node,Returns,
                  "" if Property else "("+Signature+")"+(" → "+Returns if Returns else ""))
        self._Block(Node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_arg(self, Node):
        self._Add(Node.arg,"parameter",Node,_Annotation(Node.annotation))

    def _Assign(self, Target, Type):
        if isinstance(Target,ast.Name):
            self._Add(Target.id,"variable",Target,Type)
        elif isinstance(Target,ast.Attribute) and isinstance(Target.value,ast.Name) and Target.value.id in ("self","cls"):
            self._Add(Target.attr,"attribute",Target,Type,Scope=self._Scope[:-1])
        elif isinstance(Target,(ast.List,ast.Tuple)):
            for Item in Target.elts:
                self._Assign(Item,"")
        else:
            self.visit(Target)

    def visit_Assign(self, Node):
        for Target in Node.targets:
            self._Assign(Target,_Type(Node.value))
        self.visit(Node.value)

    def visit_AnnAssign(self, Node):
        self._Assign(Node.target,_Annotation(Node.annotation))
        if Node.value:
            self.visit(Node.value)

    def visit_Name(self, Node):
        if isinstance(Node.ctx,ast.Store):
            self._Add(Node.id,"variable",Node)
        else:
            self._Uses.append((self._Scope,Node))

    def visit_Import(self, Node):
        for Alias in Node.names:
            Module = Alias.name if Alias.asname else Alias.name.split(".")[0]
            self._Add(Alias.asname or Module,"module",Node,Module)

    def visit_ImportFrom(self, Node):
        for Alias in Node.names:
            self._Add(Alias.asname or Alias.name,"import",Node,(Node.module or "")+"."+Alias.name)

    def visit_Subscript(self, Node):
        if isinstance(Node.value,ast.Attribute) and Node.value.attr=="State" and isinstance(Node.slice,ast.Constant) and isinstance(Node.slice.value,str):
            self._Keys.add(Node.slice.value)
        self.generic_visit(Node)

@lru_cache(maxsize=48)
def _Library(Name):
    # Only read source and stubs. Importing a package can run arbitrary initializers.
    if not all(Part.isidentifier() for Part in Name.split(".")):
        return ()
    for Root in sys.path:
        if not Root or not Path(Root).is_absolute():
            continue
        Base = Path(Root).joinpath(*Name.split("."))
        for File in (Base.with_suffix(".pyi"),Base/"__init__.pyi",Base.with_suffix(".py"),Base/"__init__.py"):
            try:
                if File.is_file() and File.stat().st_size<1200000:
                    return tuple(File_Index(Name,File.read_text(encoding="utf-8-sig"))._Items)
            except (OSError,UnicodeError,ValueError,RecursionError):
                continue
    Module = sys.modules.get(Name) if Name in sys.stdlib_module_names else None
    if Module and getattr(Module,"__spec__",None) and (Module.__spec__.origin in ("built-in","frozen") or Name in ("math","cmath","itertools","time","sys","datetime")):
        return tuple(_Describe(Key,Value,"function") for Key,Value in vars(Module).items() if not Key.startswith("_"))
    return ()

def Ranked(Items, Term):
    Prefix = Term.casefold()
    Result = []
    for Order,Item in enumerate(Items):
        Name = Item.Name.casefold()
        if Name==Prefix:
            Rank = 0
        elif Name.startswith(Prefix):
            Rank = 1
        elif Prefix in Name:
            Rank = 2
        elif len(Term)>1 and Name.startswith(Prefix[:1]) and _Subsequence(Prefix,Name):
            Rank = 3
        else:
            continue
        Result.append((Rank,Order,Item))
    if not Result and len(Term)>=3:
        Near = get_close_matches(Prefix,[Item.Name.casefold() for Item in Items],n=8,cutoff=.68)
        return [Item for Item in Items if Item.Name.casefold() in Near]
    Strong = any(Rank<2 for Rank,Order,Item in Result)
    return [Item for Rank,Order,Item in sorted(Result) if not Strong or Rank<3]

def _Subsequence(Prefix, Name):
    Letters = iter(Name)
    return all(Letter in Letters for Letter in Prefix)

class Project_Index:
    def __init__(self):
        self._Files = {}
        self._Globals = {}
        self._Templates = set()
        self._Sorted = []
        self._Revision = 0

    def Update(self, Sources, Templates=(), Report=None):
        Templates = set(Templates)
        Changed = Rebuild = self._Templates!=Templates or tuple(self._Files)!=tuple(Sources)
        Files = {}
        Reused = 0
        Prepared = {}
        if Report and hasattr(self,"_Priority"):
            Pending = {Key:Value for Key,Value in Sources.items() if Key not in self._Files or self._Files[Key]._Text!=Value}
            if sum(map(len,Pending.values()))>=96000 or len(Pending)>=24:
                from App.A_Index_Worker import Prepare
                Prepared = Prepare(Pending,self._Priority,Report,len(Sources),getattr(self,"_Pool",None))
                Reused = sum(Hit for Source,Hit in Prepared.values())
        for Name,Text in Sources.items():
            Old = self._Files.get(Name)
            if not Old or Old._Text!=Text:
                if Report and not Prepared:
                    Report("Reading Python",Name,len(Files),len(Sources),Reused)
                New = Prepared[Name][0] if Name in Prepared else File_Index(Name,Text)
                Rebuild = Rebuild or not Old or Old._Globals!=New._Globals
                Old = New
                Changed = True
            else:
                Reused += 1
            Files[Name] = Old
        if Report:
            Report("Updating symbols","",len(Files),len(Sources),Reused)
        if Changed:
            self._Revision += 1
            self._Templates = Templates
            self._Files = Files
        if Rebuild:
            self._Globals = {}
            for Name,Source in Files.items():
                if Name not in Templates:
                    for Item in Source._Globals:
                        self._Globals.setdefault(Item.Name,[]).append(Item)
            self._Sorted = sorted((Name.casefold(),Name) for Name in self._Globals)
        return self

    def Visible(self, File, Line, Term=""):
        Source = self._Files[File]
        Scope = Source.Scope(Line)
        Local = []
        while Scope:
            Local.extend(Source._By_Scope.get(Scope,()))
            Scope = Scope[:-1]
        Local.extend(Source._Globals)
        Prefix = Term.casefold()
        Keys = self._Sorted
        if Prefix:
            Start = bisect_left(Keys,(Prefix,))
            End = bisect_left(Keys,(Prefix+chr(0x10ffff),))
            if len(Keys)>4000:
                if Start==End:
                    Start = bisect_left(Keys,(Prefix[:1],))
                    End = bisect_left(Keys,(Prefix[:1]+chr(0x10ffff),))
                Keys = Keys[Start:min(End,Start+1200)]
        elif len(Keys)>4000:
            Keys = Keys[:1200]
        Others = [Item for Key,Name in Keys for Item in self._Globals[Name] if Item.File!=File]
        return Local+Others+list(_Builtins())

    def Lookup(self, File, Line, Name):
        Source = self._Files[File]
        Scope = Source.Scope(Line)
        while True:
            Matches = Source._Names.get((Scope,Name))
            if Matches:
                return next((Item for Item in reversed(Matches) if Item.Line<=Line),Matches[0])
            if not Scope:
                break
            Scope = Scope[:-1]
        return next(iter(self._Globals.get(Name,())),None)

    def Members(self, File, Line, Receiver):
        Source = self._Files[File]
        Scope = Source.Scope(Line)
        Parts = Receiver.split(".")
        First = Parts.pop(0)
        Base = First.removesuffix("()")
        Item = self.Lookup(File,Line,Base)
        if First in ("self","cls","super()") and Scope:
            Base = Scope[0]
            if First=="super()":
                Parent = self.Lookup(File,Line,Base)
                Base = Parent.Parents[0] if Parent and Parent.Parents else ""
        elif Item and Item.Kind=="module":
            Library = Item.Type
            while Parts and any(Value.Name==Parts[0] and Value.Kind=="module" for Value in _Library(Library)):
                Library += "."+Parts.pop(0)
            Values = _Library(Library)
            if not Parts:
                return [Value for Value in Values if not Value.Scope and not Value.Name.startswith("_")]
            Base = Parts.pop(0).removesuffix("()")
            Members = [Value for Value in Values if Value.Scope==(Base,)]
            if not Parts:
                return Members
        elif Item:
            Base = Item.Type
        for Step in range(12):
            if Base.startswith("="):
                Alias = self.Lookup(File,Line,Base[1:])
                Base = Alias.Type if Alias else ""
                continue
            Base = Base.removesuffix("()")
            Definition = self.Lookup(File,Line,Base)
            if Definition and Definition.Kind=="function":
                Base = Definition.Type
                continue
            if Definition and Definition.Kind=="import":
                Base = Definition.Type
            if "." in Base:
                Library,Name = Base.rsplit(".",1)
                Values = [Member for Member in _Library(Library) if Member.Scope==(Name,)]
            else:
                Values = self._Class(File,Line,Base,set())
            if not Parts:
                return Values
            Key = Parts.pop(0).removesuffix("()")
            Member = next((Value for Value in Values if Value.Name==Key),None)
            if not Member:
                return []
            Base = Member.Type
        return []

    def _Class(self, File, Line, Name, Seen):
        if Name in Seen:
            return []
        Seen.add(Name)
        Values = list(_Members(Name))
        Target = self.Lookup(File,Line,Name)
        if Target and Target.Kind=="class":
            Source = self._Files[Target.File]
            Values.extend(Source._By_Scope.get(Target.Scope+(Name,),()))
            for Parent in Target.Parents:
                Values.extend(self._Class(Target.File,Target.Line,Parent,Seen))
        return Values

    def Signature(self, File, Line, Name):
        Prefix,Dot,Key = Name.rpartition(".")
        if Dot:
            return next((Item for Item in self.Members(File,Line,Prefix) if Item.Name==Key),None)
        Item = self.Lookup(File,Line,Name)
        if Item and Item.Kind=="class":
            Initializer = next((Value for Value in self.Members(File,Line,Name) if Value.Name=="__init__"),None)
            if Initializer:
                return Item._replace(Signature=Initializer.Signature)
        return Item or next((Value for Value in _Builtins() if Value.Name==Name),None)
