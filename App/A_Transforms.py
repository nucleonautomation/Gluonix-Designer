"""Previewable code actions over the open Python buffers."""
import ast
import io
import re
import shutil
import subprocess
import textwrap
import tokenize
from difflib import get_close_matches
from App.A_Code_Picker import Focus_Code
from App.A_Inspection import Inspection
from App.A_Issues import Inspect
from App.A_Navigation import Navigation, References
from Lib.L_Project import Require_Identifier, Project_Sources

def Trim(Text):
    # Preserve whitespace inside multiline literals, even when the user saves a draft.
    Protected = set()
    try:
        for Token in tokenize.generate_tokens(io.StringIO(Text).readline):
            if Token.type in (tokenize.STRING,getattr(tokenize,"FSTRING_MIDDLE",-1)):
                Protected.update(range(Token.start[0],Token.end[0]))
    except (tokenize.TokenError,IndentationError,SyntaxError):
        return Text
    return "\n".join(Line if Number in Protected else Line.rstrip(" \t") for Number,Line in enumerate(Text.split("\n"),1))

def _Import(Text, Statement):
    Tree = ast.parse(Text)
    Row = 0
    for Node in Tree.body:
        if isinstance(Node,ast.ImportFrom) and Node.module=="__future__" or isinstance(Node,ast.Expr) and isinstance(Node.value,ast.Constant) and isinstance(Node.value.value,str):
            Row = Node.end_lineno
        else:
            break
    Lines = Text.split("\n")
    while Row<len(Lines) and Lines[Row].startswith("#"):
        Row += 1
    Lines.insert(Row,Statement)
    return "\n".join(Lines)

def _Organize(Text):
    Command = shutil.which("ruff")
    if not Command:
        raise ValueError("Install Ruff to organize imports.")
    return subprocess.run([Command,"check","--isolated","--no-cache","--select","I","--fix","-"],
        input=Text,encoding="utf-8",capture_output=True,timeout=10,check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)).stdout

def _Block(Text, Line, Kinds):
    Options = [Node for Node in ast.walk(ast.parse(Text)) if isinstance(Node,Kinds) and Node.lineno<=Line<=Node.end_lineno]
    if not Options:
        raise ValueError("Place the caret in the declaration first.")
    return max(Options,key=lambda Node:Node.lineno)

def _Extract(Text, Start, End, Name, Function):
    Require_Identifier(Name)
    if Start==End or re.search(r"\b"+re.escape(Name)+r"\b",Text):
        raise ValueError("Select code and choose an unused name.")
    Beginning = Text.rfind("\n",0,Start)+1
    Indent = re.match(r"[ \t]*",Text[Beginning:])[0]
    Selection = Text[Start:End]
    if not Function:
        ast.parse(Selection.strip(),mode="eval")
        Updated = Text[:Beginning]+Indent+Name+" = "+Selection.strip()+"\n"+Text[Beginning:Start]+Name+Text[End:]
    else:
        if Text[Beginning:Start].strip() or not Selection.endswith("\n") and Text[End:].split("\n")[0].strip():
            raise ValueError("Select complete statements.")
        Body = textwrap.dedent(Text[Beginning:End]).rstrip()
        Tree = ast.parse(Body)
        if any(isinstance(Item,(ast.Global,ast.Nonlocal,ast.Return,ast.Break,ast.Continue,ast.Yield,ast.Await,ast.YieldFrom,ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef)) for Item in ast.walk(Tree)):
            raise ValueError("Control flow or nested scope requires manual extraction.")
        Stores = sorted({Node.id for Node in ast.walk(Tree) if isinstance(Node,ast.Name) and isinstance(Node.ctx,ast.Store)})
        if Stores and any(isinstance(Node,(ast.If,ast.Try,ast.For,ast.While,ast.With)) for Node in ast.walk(Tree)):
            raise ValueError("Conditional assignments require manual extraction.")
        Loads = {Node.id for Node in ast.walk(Tree) if isinstance(Node,ast.Name) and isinstance(Node.ctx,ast.Load)}
        if Loads.intersection(Stores):
            raise ValueError("Review assignments that also read the same variable.")
        Values = ", ".join(Stores)
        Definition = "def "+Name+"():\n"+textwrap.indent(Body,"    ")+("\n    return "+Values if Values else "")
        Call = (Values+" = " if Values else "")+Name+"()"
        Updated = Text[:Beginning]+textwrap.indent(Definition+"\n"+Call,Indent)+("\n" if Selection.endswith("\n") else "")+Text[End:]
    ast.parse(Updated)
    return Updated

class Transforms(Navigation,Inspection):
    def _Edit_Actions(self):
        return self._Inspection_Commands()+[("Quick fixes","Ctrl+.",self._Quick_Fixes),("Compare unsaved code","Saved version and active buffer",self._Unsaved),
                ("Expand selection","Enclosing Python expression",self._Expand),
                ("Shrink selection","Previous selection",lambda:self._Expand(True)),
                ("Select next occurrence","Ctrl+Alt+N",self._Select_Next),
                ("Select all occurrences","Ctrl+Shift+L",lambda:self._Select_Next(True)),
                ("Column selection","Edit the same columns on multiple lines",self._Column_Select),
                ("Clipboard history","Code selections copied in this workspace",self._Clips),
                ("Editor display","Folding, whitespace and overview",self._Display_Menu)]+[
                (Action,"Review Python changes",lambda Label=Action:self._Guard(lambda:self._Transform(Label))) for Action in (
                "Extract variable","Extract function","Extract constant","Inline variable","Move function","Move class","Change signature","Generate constructor","Generate property",
                "Override method","Generate docstring","Organize imports","Format selection","Trim trailing whitespace")]

    def _Unsaved(self):
        self._Open_Code()
        from difflib import ndiff
        Saved = Project_Sources(self._Saved).get(self._Active_File,{}).get("code","") if self._Saved else ""
        Lines = list(ndiff(Saved.splitlines(),self._Code.Get().splitlines()))
        self._Review("Saved and current   /   "+self._Active_File,Lines)

    def _Expand(self, Shrink=False):
        self._Open_Code()
        Text = self._Code.Get()
        Start,End = self._Code._Editor.GetSelection()
        if getattr(self,"_Selection_Text",None)!=Text:
            self._Selection_Text,self._Selections = Text,[]
        if Shrink:
            if self._Selections:
                Focus_Code(self._Code._Editor,*self._Selections.pop())
            return
        Index = self._Index()
        if not Index:
            return
        Source = Index._Files[self._Active_File]
        Bounds = [(0,len(Text))]
        for Node in ast.walk(Source._Tree):
            if getattr(Node,"end_lineno",None):
                First = Source.Position(Node)
                Last = Source._Offsets[Node.end_lineno-1]+len(Source._Lines[Node.end_lineno-1].encode()[:Node.end_col_offset].decode())
                if First<=Start and Last>=End and (First,Last)!=(Start,End):
                    Bounds.append((First,Last))
        self._Selections.append((Start,End))
        Focus_Code(self._Code._Editor,*min(Bounds,key=lambda Pair:Pair[1]-Pair[0]))

    def _Transform(self, Action):
        self._Open_Code()
        File,Text = self._Active_File,self._Code.Get()
        Start,End = self._Code._Editor.GetSelection()
        Line = Text.count("\n",0,Start)+1
        Lines = Text.splitlines(True)
        Functions = (ast.FunctionDef,ast.AsyncFunctionDef)
        def _Preview(Value):
            if self._Active_File!=File or Text!=self._Code.Get():
                raise ValueError("Buffer changed. Request a new edit.")
            self._Review_Changes(Action,{File:Value})
        if Action=="Trim trailing whitespace":
            return _Preview(Trim(Text))
        if Action=="Organize imports":
            return _Preview(_Organize(Text))
        if Action=="Format selection":
            from App.A_Development import Format_Code
            Value = Text[Start:End]
            if not Value.strip():
                raise ValueError("Select complete Python statements.")
            Prefix = re.match(r"[ \t]*",Value)[0]
            Formatted = textwrap.indent(Format_Code(textwrap.dedent(Value)).rstrip(),Prefix)
            return _Preview(Text[:Start]+Formatted+("\n" if Value.endswith("\n") else "")+Text[End:])
        if Action=="Change signature":
            from App.A_Refactor import Parameters,Reorder
            Node = _Block(Text,Line,Functions)
            Sources,Templates = self._Snapshot()
            if File in Templates or self._Function_File(Node.name)!=File:
                raise ValueError("Choose a unique shared function.")
            for Page in self._Document["screens"]+self._Document.get("components",[]):
                if any(Node.name in Item["events"].values() for Item in Page["nodes"]):
                    raise ValueError("Leave framework event signatures unchanged.")
            if Node.name.startswith("On_") or Node.name in self._Document.get("options",{}).get("shortcuts",{}).values():
                raise ValueError("Leave framework callbacks unchanged.")
            def _Order(Value):
                if self._Snapshot()!=(Sources,Templates):
                    raise ValueError("Sources changed. Review the function again.")
                Shared = {Key:Code for Key,Code in Sources.items() if Key not in Templates}
                self._Review_Changes(Action,Reorder(Shared,File,Node,Value))
            return self._Ask(Action,", ".join(Parameters(Node)),_Order,"Reorder names. Direct calls keep their evaluation order using keywords.","Review")
        if Action=="Extract constant":
            Expression = Text[Start:End]
            if not isinstance(ast.parse(Expression,mode="eval").body,ast.Constant):
                raise ValueError("Select a complete literal.")
            Tree = ast.parse(Text)
            if not any(isinstance(Node,ast.Constant) and ast.get_source_segment(Text,Node)==Expression and
                       Node.lineno==Line and Node.col_offset==len(Text[Text.rfind("\n",0,Start)+1:Start].encode())
                       for Node in ast.walk(Tree)):
                raise ValueError("Select a standalone literal.")
            Insert = 0
            for Node in Tree.body:
                if isinstance(Node,(ast.Import,ast.ImportFrom)) or Node is Tree.body[0] and isinstance(Node,ast.Expr) and isinstance(Node.value,ast.Constant):
                    Insert = Node.end_lineno
                else:
                    break
            if Insert>=Line:
                raise ValueError("Leave module documentation and imports intact.")
            Point = sum(map(len,Lines[:Insert]))
            def _Constant(Name):
                Require_Identifier(Name)
                if any(re.search(r"\b"+re.escape(Name)+r"\b",Source) for Source in self._Snapshot()[0].values()):
                    raise ValueError("Use a new constant name.")
                _Preview(Text[:Point]+Name+" = "+Expression+"\n"+Text[Point:Start]+Name+Text[End:])
            return self._Ask(Action,"",_Constant,"Unused module name","Preview")
        if Action.startswith("Extract"):
            return self._Ask(Action,"",lambda Name:_Preview(_Extract(Text,Start,End,Name,Action=="Extract function")),"Unused Python name","Preview")
        if Action=="Inline variable":
            Item = self._Symbol()
            if not Item or Item.File!=File or Item.Kind!="variable" or not Item.Scope:
                raise ValueError("Select a local variable with one literal assignment.")
            Node = _Block(Text,Item.Line,ast.Assign)
            if not isinstance(Node.value,ast.Constant) or len(Node.targets)!=1 or not isinstance(Node.targets[0],ast.Name):
                raise ValueError("Only a single literal assignment can be inlined.")
            Source = self._Index()._Files[File]
            if len(Source._Names[Item.Scope,Item.Name])!=1 or Node.end_lineno!=Node.lineno or ";" in Lines[Item.Line-1]:
                raise ValueError("This assignment requires manual review.")
            Hits = References(self._Index(),Item)
            if len(Hits)<2 or any(Hit.Line<Item.Line for Hit in Hits):
                raise ValueError("Check uses before inlining.")
            for Hit in reversed(Hits):
                if Hit.Line!=Item.Line:
                    Text_Value = repr(Node.value.value)
                    Row = Lines[Hit.Line-1]
                    Lines[Hit.Line-1] = Row[:Hit.Column]+Text_Value+Row[Hit.Column+len(Item.Name):]
            Lines[Item.Line-1] = ""
            return _Preview("".join(Lines))
        if Action in ("Move function","Move class"):
            Node = _Block(Text,Line,Functions if Action=="Move function" else ast.ClassDef)
            if Node.col_offset or File in self._Template_Files():
                raise ValueError("Choose a top-level definition in a shared file.")
            First = min([Node.lineno]+[Item.lineno for Item in Node.decorator_list])-1
            def _Move(Name, Original):
                Sources = self._Snapshot()[0]
                if Sources.get(File)!=Text or Sources.get(Name)!=Original:
                    raise ValueError("A file changed. Request a new move.")
                self._Review_Changes(Action,{File:"".join(Lines[:First]+Lines[Node.end_lineno:]),
                    Name:Original.rstrip()+"\n\n"+"".join(Lines[First:Node.end_lineno])})
            return self._Menu(Action,[(Name,Node.name,lambda Key=Name,Value=Source["code"]:_Move(Key,Value))
                for Name,Source in Project_Sources(self._Document).items() if Name!=File and Name not in self._Template_Files()])
        if Action=="Generate docstring":
            Node = _Block(Text,Line,(*Functions,ast.ClassDef))
            if ast.get_docstring(Node) is not None or Node.body[0].lineno==Node.lineno:
                raise ValueError("Use a multiline declaration without an existing docstring.")
            def _Doc(Value):
                Lines.insert(Node.body[0].lineno-1," "*Node.body[0].col_offset+repr(Value)+"\n")
                _Preview("".join(Lines))
            return self._Ask(Action,Node.name.replace("_"," "),_Doc,"Describe the public behavior.","Preview")
        Class = _Block(Text,Line,ast.ClassDef)
        def _Member(Value):
            Lines.insert(Class.end_lineno,"\n"+textwrap.indent(Value," "*(Class.col_offset+4))+"\n")
            _Preview("".join(Lines))
        if Action=="Generate constructor":
            if any(getattr(Node,"name",None)=="__init__" for Node in Class.body):
                raise ValueError("The constructor already exists.")
            def _Fields(Value):
                Names = [Require_Identifier(Field.strip()) for Field in Value.split(",")]
                if len(set(Names))!=len(Names) or "self" in Names:
                    raise ValueError("Use different parameter names.")
                _Member("def __init__(self, "+", ".join(Names)+"):\n"+"\n".join("    self."+Key+" = "+Key for Key in Names))
            return self._Ask(Action,"",_Fields,"Comma separated parameter names","Preview")
        if Action=="Generate property":
            def _Property(Value):
                Name = Require_Identifier(Value)
                _Member(f"@property\ndef {Name}(self):\n    return self._{Name}\n\n@{Name}.setter\ndef {Name}(self, Value):\n    self._{Name} = Value")
            return self._Ask(Action,"",_Property,"Property name","Preview")
        Index = self._Index()
        if not Index:
            return self._Log("Waiting for the project index.")
        Methods = Index.Members(File,Line,Class.name)
        def _Override(Name):
            _Member(f"def {Name}(self, *Arguments, **Options):\n    return super().{Name}(*Arguments, **Options)")
        self._Menu(Action,[(Item.Name,Item.Signature,lambda Key=Item.Name:_Override(Key)) for Item in Methods
                          if Item.Kind=="method" and Item.Scope!=(Class.name,) and not any(getattr(Node,"name",None)==Item.Name for Node in Class.body)])

    def _Quick_Fixes(self):
        self._Open_Code()
        Index = self._Index()
        if not Index:
            return self._Log("Waiting for the project index.")
        File,Text = self._Active_File,self._Code.Get()
        Position = self._Code._Editor.GetSelection()[0]
        Line = Text.count("\n",0,Position)+1
        Rows = []
        def _Add(Label, Value):
            Rows.append((Label,"Review edits",lambda:self._Review_Changes(Label,{File:Value}) if self._Code and self._Active_File==File and self._Code.Get()==Text else self._Log("Request a fresh fix.")))
        from App.A_Assist import Widget_Issues
        for Number,Message,Start,End,Level,Name in Inspect(Index,File)+Widget_Issues(Index,File,self._Document):
            if Line!=Number:
                continue
            if Message.startswith("Unknown widget path") and " · Try " in Message:
                Value = Message.split(" · Try ")[1]
                _Add("Change to "+Value,Text[:Start]+Value+Text[End:])
            if Message.startswith("Unresolved"):
                Imports = {"datetime":"from datetime import datetime","Path":"from pathlib import Path","Counter":"from collections import Counter",
                           "np":"import numpy as np","Image":"from PIL import Image","pd":"import pandas as pd"}
                import sys
                Statement = Imports.get(Name,"import "+Name if Name in sys.stdlib_module_names else "")
                if Statement:
                    _Add(Statement,_Import(Text,Statement))
                for Suggestion in get_close_matches(Name,[Item.Name for Item in Index.Visible(File,Line)],n=4):
                    _Add("Change to "+Suggestion,Text[:Start]+Suggestion+Text[End:])
                if Text[End:].lstrip().startswith("("):
                    _Add("Create function "+Name,Text.rstrip()+f"\n\ndef {Name}(*Arguments, **Options):\n    pass\n")
            elif Message.startswith("Unused import"):
                Lines = Text.splitlines(True)
                if not any(Key in Lines[Line-1] for Key in (",",";","(","\\")):
                    _Add("Remove unused import","".join(Lines[:Line-1]+Lines[Line:]))
            elif Message.startswith("Unknown member") and Text[End:].lstrip().startswith("("):
                Class = Message.split()[-1].partition(".")[0]
                Target = Index.Lookup(File,Line,Class)
                if Target:
                    Original = Index._Files[Target.File]._Text
                    Node = _Block(Original,Target.Line,ast.ClassDef)
                    Lines = Original.splitlines(True)
                    Lines.insert(Node.end_lineno,f"\n    def {Name}(self, *Arguments, **Options):\n        pass\n")
                    Rows.append(("Create method "+Name,Target.File,lambda Key=Target.File,Updated="".join(Lines):self._Review_Changes("Create method",{Key:Updated})))
        Rows.extend([("Organize imports","Ruff",lambda:self._Transform("Organize imports")),("Resolve imports","Project packages",self._Missing_Imports)])
        self._Menu("Quick fixes",Rows,"Choose a suggestion to review its changes.")
