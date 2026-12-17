"""Conservative Python source edits for the shared script namespace."""
import ast
from pathlib import PurePosixPath
import re

def _Offset(Lines, Node):
    # CPython stores columns in UTF-8 bytes.
    return sum(map(len,Lines[:Node.lineno-1]))+len(Lines[Node.lineno-1].encode()[:Node.col_offset].decode())

def _Patch(Text, Edits):
    for First,End,Value in sorted(Edits,reverse=True):
        Text = Text[:First]+Value+Text[End:]
    ast.parse(Text)
    return Text

def Imports(Sources, Name, Target):
    Old,New = [str(PurePosixPath(Value).with_suffix("")).replace("/",".") for Value in (Name,Target)]
    if Old==New:
        return {}
    Changes = {}
    for File,Text in Sources.items():
        if Old.split(".")[-1] not in Text:
            continue
        Lines = Text.splitlines(True)
        Edits = []
        for Node in ast.walk(ast.parse(Text)):
            if isinstance(Node,ast.ImportFrom):
                if Node.module in (Old,"Scripts."+Old) and not Node.level:
                    First = _Offset(Lines,Node)
                    Prefix = re.match(r"from\s+((?:Scripts\.)?"+re.escape(Old)+r")\b",Text[First:])
                    if not Prefix:
                        raise ValueError("Review multiline imports manually before renaming.")
                    End = First+Prefix.end(1)
                    Edits.append((End-len(Old),End,New))
                elif Node.module=="Scripts" and "." not in Old and "." not in New:
                    for Alias in Node.names:
                        if Alias.name==Old:
                            First = _Offset(Lines,Alias)
                            Edits.append((First,First+len(Old),New if Alias.asname else New+" as "+Old))
            if isinstance(Node,ast.Import):
                for Alias in Node.names:
                    if Alias.name not in (Old,"Scripts."+Old):
                        continue
                    if "." in Alias.name and not Alias.asname:
                        raise ValueError("Give dotted imports an explicit alias before renaming.")
                    First = _Offset(Lines,Alias)
                    End = First+len(Alias.name)
                    if Text[End-len(Old):End]!=Old:
                        raise ValueError("Review spaced imports before renaming.")
                    Edits.append((End-len(Old),End,New if Alias.asname else New+" as "+Old))
        if Edits:
            Changes[File] = _Patch(Text,Edits)
    return Changes

def Parameters(Node):
    Args = Node.args
    if Node.col_offset or Node.decorator_list or Args.vararg or Args.kwarg or Args.kwonlyargs or Args.posonlyargs or Args.defaults or any(Item.annotation for Item in Args.args) or len(Args.args)<2:
        raise ValueError("Choose a top-level function with two or more plain required parameters.")
    return [Item.arg for Item in Args.args]

def Reorder(Sources, File, Node, Value):
    Old = Parameters(Node)
    New = [Name.strip() for Name in Value.split(",")]
    if sorted(Old)!=sorted(New):
        raise ValueError("Use the same parameter names once each.")
    Changes = {}
    for Name,Text in Sources.items():
        if Node.name not in Text:
            continue
        Tree = ast.parse(Text)
        Lines = Text.splitlines(True)
        Edits = []
        Called = {Item.func for Item in ast.walk(Tree) if isinstance(Item,ast.Call)}
        for Item in ast.walk(Tree):
            if isinstance(Item,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and Item.name==Node.name:
                if Name!=File or Item.lineno!=Node.lineno:
                    raise ValueError("Another definition shares this name.")
                for Arg,Replacement in zip(Item.args.args,New):
                    First = _Offset(Lines,Arg)
                    Edits.append((First,First+len(Arg.arg),Replacement))
            elif isinstance(Item,ast.Name) and Item.id==Node.name and Item not in Called or isinstance(Item,ast.arg) and Item.arg==Node.name or isinstance(Item,ast.alias) and (Item.asname or Item.name)==Node.name:
                raise ValueError("Another binding or indirect use needs manual review.")
            elif isinstance(Item,ast.Call) and isinstance(Item.func,ast.Name) and Item.func.id==Node.name:
                if len(Item.args)>len(Old) or any(isinstance(Arg,(ast.Starred,ast.GeneratorExp)) for Arg in Item.args) or any(Key.arg is None for Key in Item.keywords):
                    raise ValueError("Review expanded arguments manually.")
                # Preserve expression order at every call, even when arguments have side effects.
                for Arg,Parameter in zip(Item.args,Old):
                    First = _Offset(Lines,Arg)
                    Edits.append((First,First,Parameter+"="))
        if Edits:
            Changes[Name] = _Patch(Text,Edits)
    return Changes
