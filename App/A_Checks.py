"""Static layout checks and shared style commands. No user Python is evaluated."""

from App.A_Arrange import Scope
from Lib.L_Runtime import Layout_Geometry
from Lib.L_Project import Require_Identifier

Style_Keys = ("Background","Foreground","Font_Size","Font_Weight","Font_Family","Border_Color","Border_Size","Border_Radius","Padding")

def Layout_Issues(Document):
    for Index,Page in enumerate(Document["screens"]):
        Boxes,Origins,Hidden = Layout_Geometry(Page)
        Seen = {}
        for Node in Page["nodes"]:
            Key, Name = Node["id"],Node["name"]
            if Key in Hidden or not Node["props"].get("Display",True):
                continue
            X,Y,W,H = Boxes[Key]
            A,B,Width,Height = Origins[Key]
            def _Issue(Message):
                return Message,Page["name"]+" / "+Name,0,(Index,Key)
            if X<A or Y<B or X+W>A+Width or Y+H>B+Height:
                yield _Issue("Clipped by parent")
            if X>=A+Width or Y>=B+Height or X+W<=A or Y+H<=B:
                yield _Issue("Outside visible area")
            if Node["kind"] in ("Button","Entry","Check","Switch") and min(W,H)<20:
                yield _Issue("Small interaction target")
            if Node["props"].get("Foreground") and Node["props"].get("Foreground")==Node["props"].get("Background"):
                yield _Issue("Matching text and background colors")
            Others = Seen.setdefault(Scope(Node),[])
            for Other,Left,Top,Right,Bottom in Others:
                if X<Right and X+W>Left and Y<Bottom and Y+H>Top:
                    yield _Issue("Overlaps "+Other)
                    break
            Others.append((Name,X,Y,X+W,Y+H))

class Checks_Mixin:
    def _Check_Layout(self):
        Issues = list(Layout_Issues(self._Document))
        Rows = [(Reason,Path,lambda P=Position:self._Locate_Widget(*P)) for Reason,Path,Line,Position in Issues]
        self._Menu("Layout review   /   "+str(len(Issues)),Rows or [("No layout warnings","Design dimensions",None)],"","Report")

    def _Styles(self):
        def _Save(Name):
            Name = Require_Identifier(Name.strip())
            if not self._Selected:
                raise ValueError("Select the reference control first.")
            def _Write():
                Options = self._Document.setdefault("options",{})
                Values = {Key:Value for Key,Value in self._Node["props"].items() if Key in Style_Keys}
                Options.setdefault("styles",{})[Name] = Values
                self._Node["style"] = Name
                for Page in self._Document["screens"]:
                    for Node in Page["nodes"]:
                        if Node.get("style")==Name:
                            _Set(Node,Name)
            self._Change_Design(_Write)
            self._Close_Dialog()
        def _Set(Node, Name):
            if not Name:
                Node.pop("style",None)
                return
            Node["style"] = Name
            for Key, Value in self._Document["options"]["styles"][Name].items():
                if Key in Style_Keys and Key in Node["props"]:
                    Node["props"][Key] = Value
                    if "tokens" in Node:
                        Node["tokens"].pop(Key,None)
        def _Apply_Style(Name):
            if not self._Selected:
                raise ValueError("Select controls to style.")
            def _Assign():
                for Node in self._Page["nodes"]:
                    if Node["id"] in self._Selected:
                        _Set(Node,Name)
            self._Change_Design(_Assign)
        Rows = [("Create or update style","Copy appearance from the reference control",
                lambda:self._Ask("Style name",self._Node.get("style","Primary"),_Save,"An existing name updates linked controls throughout this project.")),
                ("Detach style","Keep the current appearance",lambda:_Apply_Style(None))]
        for Name in self._Document.get("options",{}).get("styles",{}):
            Rows.append(("Apply "+Name,"Link selected controls",lambda N=Name:_Apply_Style(N)))
        self._Menu("Shared widget styles",Rows,"","Cards")
