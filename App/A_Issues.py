"""Conservative static diagnostics for project Python. Positions are Unicode offsets."""
import ast
import builtins

def Inspect(Index, File):
    Source = Index._Files[File]
    Problems = []
    Used = set()
    Runtime = {"Root","App","Widget","Event","Theme","Template","__file__","__name__"}
    def _Mark(Node, Name, Message, Level="warning"):
        Position = Source.Position(Node)
        Row = Node.lineno
        End = Source._Offsets[Row]
        Offset = Source._Text.find(Name,Position,End)
        if Offset<0:
            Offset = Position
        Problems.append((Row,Message,Offset,Offset+len(Name),Level,Name))
    Unknown = any(isinstance(Node,ast.ImportFrom) and any(Item.name=="*" for Item in Node.names) for Node in Source._Tree.body)
    Extra = {Item.name for Item in ast.walk(Source._Tree) if isinstance(Item,ast.ExceptHandler) and Item.name}
    for Scope,Node in Source._Uses:
        Name = Node.id
        Used.add(Name)
        if Name in Runtime or Name in Extra or hasattr(builtins,Name):
            continue
        Item = Index.Lookup(File,Node.lineno,Name)
        if not Item and not Unknown:
            _Mark(Node,Name,"Unresolved name "+Name)
        elif Item and not Scope and Item.File!=File and list(Index._Files).index(Item.File)>list(Index._Files).index(File):
            _Mark(Node,Name,"May run before "+Item.File+" defines "+Name)
    for Item in Source._Items:
        if Item.Name.startswith("_"):
            continue
        Message = ""
        if Item.Kind in ("class","function") and not Item.Scope and len(Index._Globals.get(Item.Name,[]))>1:
            Message = "Duplicate definition "+Item.Name
        elif Item.Scope and Item.Kind=="variable" and Item.Name not in Used:
            Message = "Unused variable "+Item.Name
        elif Item.Kind in ("module","import") and Item.Name not in Used and not any(
                Item.Name in Other._Text for Other in Index._Files.values() if Other is not Source):
            Message = "Unused import "+Item.Name
        elif Item.Scope and Item.Kind in ("variable","parameter") and Item.Name in Index._Globals:
            Message = "Shadows project name "+Item.Name
        if Message:
            Start = Source._Offsets[Item.Line-1]+Item.Column
            if Source._Text.startswith(Item.Name,Start):
                Problems.append((Item.Line,Message,Start,Start+len(Item.Name),"warning",Item.Name))
    for Node in ast.walk(Source._Tree):
        if isinstance(Node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            for Before,After in zip(Node.body,Node.body[1:]):
                if isinstance(Before,(ast.Return,ast.Raise)):
                    _Mark(After,Source._Lines[After.lineno-1].strip()[:32],"Unreachable statement")
        if isinstance(Node,ast.Attribute) and isinstance(Node.value,ast.Name) and isinstance(Node.ctx,ast.Load):
            Receiver = Index.Lookup(File,Node.lineno,Node.value.id)
            if Receiver and Receiver.Type.endswith("()"):
                Target = Index.Lookup(File,Node.lineno,Receiver.Type[:-2])
                if Target and Target.Kind=="class" and not Target.Parents:
                    Members = Index.Members(File,Node.lineno,Node.value.id)
                    if not Node.attr.startswith("_") and not any(Item.Name in (Node.attr,"__getattr__") for Item in Members):
                        _Mark(Node,Node.attr,"Unknown member "+Target.Name+"."+Node.attr)
        if not isinstance(Node,ast.Call) or not isinstance(Node.func,ast.Name):
            continue
        Target = Index.Lookup(File,Node.lineno,Node.func.id)
        if not Target or Target.Kind!="function" or any(isinstance(Arg,ast.Starred) for Arg in Node.args) or any(not Key.arg for Key in Node.keywords):
            continue
        Definition = next((Item for Item in Index._Files[Target.File]._Tree.body if isinstance(Item,(ast.FunctionDef,ast.AsyncFunctionDef)) and Item.lineno==Target.Line),None)
        if not Definition or Definition.decorator_list:
            continue
        Args = Definition.args
        Positional = Args.posonlyargs+Args.args
        Names = {Arg.arg for Arg in Positional[:len(Node.args)]}|{Key.arg for Key in Node.keywords}
        Required = {Arg.arg for Arg in Positional[:len(Positional)-len(Args.defaults)]}
        Required.update(Arg.arg for Arg,Default in zip(Args.kwonlyargs,Args.kw_defaults) if Default is None)
        Unexpected = Names-{Arg.arg for Arg in Positional+Args.kwonlyargs}
        if Required-Names or Unexpected and not Args.kwarg or len(Node.args)>len(Positional) and not Args.vararg:
            _Mark(Node,Target.Name,"Check arguments for "+Target.Name+Target.Signature,"error")
        for Argument,Parameter in zip(Node.args,Positional):
            if isinstance(Argument,ast.Constant) and isinstance(Parameter.annotation,ast.Name):
                Kind = Parameter.annotation.id
                if Kind in ("str","int","bytes","list","dict","bool") and type(Argument.value).__name__!=Kind:
                    _Mark(Node,Target.Name,"Expected "+Kind+" for "+Parameter.arg)
    return Problems
