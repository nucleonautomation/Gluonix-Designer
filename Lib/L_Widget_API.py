"""Shared widget metadata for the code picker and the SDK reference."""

import ast
import inspect
import textwrap

def _Signature(Function):
    Signature = inspect.signature(Function)
    Arguments = list(Signature.parameters.values())
    if Arguments and Arguments[0].name in ("self", "cls", "Class"):
        Arguments.pop(0)
    return str(Signature.replace(parameters=Arguments))

def _Defaults(Widget_Class, Root):
    if Widget_Class.__name__ == "GUI":
        return Root._Config
    if hasattr(Widget_Class, "_Config_Default"):
        return {**getattr(Widget_Class, "_Base_Config_Default", {}), **Widget_Class._Config_Default}
    Tree = ast.parse(textwrap.dedent(inspect.getsource(Widget_Class.__init__)))
    for Node in ast.walk(Tree):
        if (
            isinstance(Node, ast.Assign)
            and isinstance(Node.targets[0], ast.Attribute)
            and Node.targets[0].attr == "_Config"
            and isinstance(Node.value, ast.Dict)
        ):
            Result = {}
            for Key_Name, Current_Value in zip(Node.value.keys, Node.value.values):
                try:
                    Value = ast.literal_eval(Current_Value)
                except ValueError:
                    Value = ast.unparse(Current_Value)
                Result[Key_Name.value] = Value
            return Result
    return {}

def Describe_Widget(Widget_Class, Root=None):
    Methods = {}
    for Name, Function in inspect.getmembers(Widget_Class, inspect.isfunction):
        if Name.startswith("_") or not Function.__module__.startswith("UI."):
            continue
        Methods[Name] = [_Signature(Function), Function.__qualname__.split(".")[0]]
    return dict(
        constructor=_Signature(Widget_Class.__init__),
        config={Key_Name: repr(Current_Value) for Key_Name, Current_Value in _Defaults(Widget_Class, Root).items()},
        methods=Methods,
    )
