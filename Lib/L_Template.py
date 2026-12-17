"""Template contracts. Only the runtime instantiates project classes."""
import ast
from copy import deepcopy
from types import SimpleNamespace

from Lib.L_Project import Project_Sources, Require_Identifier, Require_Script_Name

def Require_Template(Node, Scripts):
    Info = Node["template"]
    if Node["kind"]!="Frame" or not isinstance(Info,dict) or Require_Script_Name(Info.get("file")) not in Scripts:
        raise ValueError("A template needs a frame and a matching Python file.")
    Require_Identifier(Info["class"])
    Require_Script_Name(Info["class"]+".py")
    for Key in ("category","description","author","variant","version","dependencies","license"):
        if not isinstance(Info.get(Key),str) or len(Info[Key])>4096:
            raise ValueError("Invalid template metadata for "+Key)
    if not isinstance(Info.get("values"),dict):
        raise ValueError("Invalid template properties.")
    for Key, Value in Info["values"].items():
        Require_Identifier(Key)
        if type(Value) not in (bool,str,int,float):
            raise ValueError("Use text, numbers and switches for template properties.")

def Contract(Document, Node, Strict=False):
    """Read public methods and literal declarations without importing a project."""
    Info = Node.get("template")
    if not Info:
        return {},[],{}
    try:
        Code = Project_Sources(Document)[Info["file"]]["code"]
        Definition = next(Item for Item in ast.parse(Code).body if isinstance(Item,ast.ClassDef) and Item.name==Info["class"])
        if not any(isinstance(Base,ast.Name) and Base.id=="Template" for Base in Definition.bases):
            raise ValueError("Inherit from Template.")
        Fields, Methods = {},{}
        for Item in Definition.body:
            if isinstance(Item,ast.Assign) and isinstance(Item.targets[0],ast.Name) and Item.targets[0].id in ("Properties","Events"):
                Fields[Item.targets[0].id] = ast.literal_eval(Item.value)
            elif isinstance(Item,ast.FunctionDef) and not Item.name.startswith("_") and Item.name not in ("On_Create","On_Property"):
                Arguments = Item.args
                if Arguments.args:
                    Arguments.args.pop(0)
                Methods[Item.name] = ("("+ast.unparse(Arguments)+")",ast.get_docstring(Item) or "")
        Values, Events = Fields.get("Properties",{}),Fields.get("Events",[])
        if not isinstance(Values,dict) or not isinstance(Events,(list,tuple)):
            raise ValueError("Properties must be a dictionary and Events a list.")
        Reserved = {"Config","Bind","Root","Name","Path","Parent","Control","Children","Listen","Emit","Properties","Events"}
        Children = {Child["name"] for Page in Document["screens"] for Child in Page["nodes"] if Child["parent_id"]==Node["id"]}
        if (Methods.keys() | Values.keys()) & (Reserved | Children) or Methods.keys() & Values.keys():
            raise ValueError("Method and property names must be distinct from children and runtime members.")
        for Key, Value in Values.items():
            if Require_Identifier(Key) in Node["props"] or Key=="Name" or type(Value) not in (bool,str,int,float):
                raise ValueError("Use a distinct property name with a simple default.")
        for Event in Events:
            if not Require_Identifier(Event).startswith("On_"):
                raise ValueError("Use On_ for event names.")
        return Values,list(Events),Methods
    except (SyntaxError,ValueError,KeyError,TypeError,StopIteration,AttributeError) as Error:
        if Strict:
            raise ValueError(f"Check class {Info['class']} in {Info['file']}. {Error}") from Error
        return {},[],{}

def Copy_Classes(Source, Target, Nodes, Share=False):
    Files = Project_Sources(Source)
    Used = {Name.casefold():Item for Name,Item in Project_Sources(Target).items()}
    Names = {}
    for Node in Nodes:
        Info = Node.get("template")
        if not Info:
            continue
        Original = Info["file"]
        if Original not in Names:
            Item = Files[Original]
            Name = Original
            Index = 0
            while Name.casefold() in Used and not (Share and Used[Name.casefold()]["code"]==Item["code"]):
                Index += 1
                Name = Original[:-3].split("/")[-1][:52]+"_"+str(Index)+".py"
            if Name.casefold() not in Used:
                Script = dict(name=Name,code=Item["code"])
                Target.setdefault("scripts",[]).append(Script)
                Used[Name.casefold()] = Script
            Names[Original] = Used[Name.casefold()]["name"]
        Info["file"] = Names[Original]

class Template:
    """One controller per frame per application, including separate browser sessions."""
    def __init__(self, Frame, Values):
        self._Frame = Frame
        self._Values = deepcopy(getattr(type(self),"Properties",{}))
        self._Values.update(Values)
        self._Listeners = {}

    def __getattr__(self, Key):
        if Key in self._Values:
            return self._Values[Key]
        return getattr(self._Frame,Key)

    def On_Create(self):
        pass

    def Dismiss_Panel(self, Message):
        if self._Testing:
            self.Status.Set(Message)
        else:
            self._Frame.Hide()

    def Emit(self, Name, *Arguments):
        Function = self._Listeners.get(Name)
        if Function:
            return Function(SimpleNamespace(sender=self._Frame,value=Arguments[0] if Arguments else None,args=Arguments))

    def Listen(self, Widget, Action, Event="On_Click"):
        def _Dispatch(Input=None,*Arguments):
            try:
                return Action()
            except Exception as Error:
                self._Frame.Root._Failure(Error)
        Widget.Control.Bind(**{Event:_Dispatch})

def Attach(Document, Classes, Targets):
    Instances = []
    for Page in Document["screens"]:
        for Node in Page["nodes"]:
            Info = Node.get("template")
            if Info:
                Frame = Targets[Node["id"]]
                Controller = Classes[Info["file"]].get(Info["class"])
                if not isinstance(Controller,type) or not issubclass(Controller,Template):
                    raise ValueError("Expected a Template class in "+Info["file"])
                Frame._Controller = Controller(Frame,Info["values"])
                Frame._Controller._Testing = bool(Document.get("options",{}).get("template_editor") and not Node["parent_id"])
                Instances.append(Frame._Controller)
    return Instances

