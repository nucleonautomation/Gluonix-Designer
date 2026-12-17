"""Move subtrees, preserve literal references and show alignment while dragging."""

import ast
from App.A_Geometry import Place_Box
from App.A_Panel import Create_Frame
from Lib.L_Project import Project_Sources, Widget_Paths, Container_Kinds, Set_Pane
from Lib.L_Runtime import Layout_Bounds, Layout_Geometry

def _Repath(Code, Paths):
    if not Code or not Paths:
        return Code
    try:
        Module = ast.parse(Code)
    except SyntaxError as Error:
        raise ValueError("Fix Python syntax before moving a widget to another parent.") from Error
    Text = Code.encode()
    Starts = [0]
    for Line in Text.splitlines(True):
        Starts.append(Starts[-1]+len(Line))
    Edits = []
    def _Visit(Node):
        if isinstance(Node, ast.Attribute):
            Parts, Parent = [], Node
            while isinstance(Parent,ast.Attribute):
                Parts.append(Parent.attr)
                Parent = Parent.value
            Key = ".".join(reversed(Parts))
            if isinstance(Parent, ast.Name) and Parent.id in ("Root","app","App") and Key in Paths:
                Edits.append((Starts[Node.lineno-1]+Node.col_offset, Starts[Node.end_lineno-1]+Node.end_col_offset,
                              (Parent.id+"."+Paths[Key]).encode()))
                return
        for Child in ast.iter_child_nodes(Node):
            _Visit(Child)
    _Visit(Module)
    for Start, End, Value in sorted(Edits,reverse=True):
        Text = Text[:Start]+Value+Text[End:]
    return Text.decode()

def Update_Paths(Before, Document):
    Old, New = Widget_Paths(Before), Widget_Paths(Document)
    Paths = {Old[Key]:New[Key] for Key in Old.keys() & New.keys() if Old[Key]!=New[Key]}
    if Paths:
        for Item in Project_Sources(Document).values():
            Item["code"] = _Repath(Item["code"],Paths)

class Layers_Mixin:
    def _Reparent(self, Key, Owner):
        Branch = self._History.Branch(self._Page,[Key])
        if Key in self._Locked or Owner and (Owner in Branch or Owner.get("kind") not in Container_Kinds):
            raise ValueError("Drop an unlocked control on a container or the screen.")
        Node = Branch[0]
        if Node.get("part") or Owner and (Owner.get("part") or Owner.get("component")):
            raise ValueError("Detach the component before moving items across its boundary.")
        Parent = Owner["id"] if Owner else ""
        Bounds = Layout_Bounds(self._Page)
        X,Y = Bounds[Key][:2]
        Node.update(parent_id=Parent,parent=Owner["name"] if Owner else "")
        Set_Pane(Node,Owner)
        self._Page["nodes"] = [Item for Item in self._Page["nodes"] if Item not in Branch]+Branch
        Left,Top,Width,Height = Layout_Geometry(self._Page)[1][Key]
        Props = Node["props"]
        Props.update(Left=max(0,min(Width-Props["Width"],X-Left)),
                     Top=max(0,min(Height-Props["Height"],Y-Top)),Mode="Place")
        self._Selected = [Key]

    def _Clear_Guides(self):
        for Guide in getattr(self,"_Guides",[]):
            Guide.Delete()
        self._Guides = []
        self._Gap_Text = ""

    def _Align_Guides(self, Name, Boxes):
        Guides = getattr(self,"_Guides",[])
        Used = 0
        X,Y,W,H = Boxes[Name]
        Gaps = {}
        Target = next(Node for Node in self._Page["nodes"] if Node["id"]==Name)
        Siblings = [Node for Node in self._Page["nodes"] if Node["parent_id"]==Target["parent_id"]
                    and Node["props"].get("Pane")==Target["props"].get("Pane")
                    and Node["id"] not in self._Selected and Node["id"] in self._Items]
        for Node in Siblings:
            A,B,Width,Height = Boxes[Node["id"]]
            if max(Y,B)<min(Y+H,B+Height):
                if A+Width<=X:
                    Gaps["Left"] = min(Gaps.get("Left",X),X-A-Width)
                if A>=X+W:
                    Gaps["Right"] = min(Gaps.get("Right",A),A-X-W)
            if max(X,A)<min(X+W,A+Width):
                if B+Height<=Y:
                    Gaps["Top"] = min(Gaps.get("Top",Y),Y-B-Height)
                if B>=Y+H:
                    Gaps["Bottom"] = min(Gaps.get("Bottom",B),B-Y-H)
        self._Gap_Text = "   ".join(f"{Key} {Value}px" for Key,Value in Gaps.items())
        for Axis, Points in enumerate(((X,X+W//2,X+W),(Y,Y+H//2,Y+H))):
            Lines = set()
            for Node in Siblings:
                Box = Boxes[Node["id"]]
                A, B = Box[Axis], Box[Axis+2]
                Lines.update(set(Points).intersection((A,A+B//2,A+B)))
            for Value in Lines:
                Offset = round(Value*self._Scale)
                Box = (0,Offset,self._Bounds[2],1) if Axis else (Offset,0,1,self._Bounds[3])
                if Used<len(Guides):
                    Place_Box(Guides[Used],*Box)
                else:
                    Guides.append(Create_Frame(self._Board,*Box,"#E44B98"))
                Used += 1
        for Line in Guides[Used:]:
            Line.Delete()
        self._Guides = Guides[:Used]
