"""In-editor member completion from the project hierarchy, without running user code."""

import re

from App.A_Code_Picker import Catalog, Code_Prefix, Focus_Code, Members, _Suggestion
from UI.X_Platform import Toolkit

from App.A_Assist import Assistance

class Completion_Mixin(Assistance):
    def _Class_Path(self, Tail=""):
        Paths = [Key for Key,Node in Catalog(self._Document).items() if Node.get("template",{}).get("file")==self._Active_File]
        if Paths:
            return Paths[0]+("."+Tail if Tail else "")

    def _Relative_Path(self, Before, Tail):
        Functions = re.findall(r"(?m)^def\s+(\w+)\s*\(", Before)
        if not Functions:
            return None
        Targets = [(Path, Node) for Path, Node in Catalog(self._Document).items()
                   if Functions[-1] in Node["events"].values()]
        if not Targets:
            return None
        Path = next((Path for Path, Node in Targets if Node["id"] in self._Selected), Targets[0][0])
        for Part in Tail.split(".") if Tail else []:
            Path = Path.rpartition(".")[0] if Part == "Parent" else Path + "." + Part
        return Path

    def _Dismiss_Hints(self, Event=None):
        self._Language_Ticket = None
        if Event:
            Event.Skip()
        if self._Hints:
            self._Context = None
            self._Hint_Source = None
            self._Hints.Delete()
            self._Hints = None
            if self._Backend == "WB" and self._Code:
                self._Code._Editor.extra["completion"] = False
                self._Code._Editor.dirty()

    def _Suggest(self, Event):
        if Event:
            Event.Skip()
        if not self._Code or getattr(self._Code,"_Multiple",None) or self._Dialog or Event and (Event.ControlDown() or Event.AltDown()):
            return
        Key = Event.GetKeyCode() if Event else 0
        if Key in (Toolkit.WXK_UP, Toolkit.WXK_DOWN, Toolkit.WXK_RETURN, Toolkit.WXK_TAB, Toolkit.WXK_ESCAPE):
            return
        Editor = self._Code._Editor
        Start, End = Editor.GetSelection()
        Text = Editor.GetValue()
        if Start!=End or not 0<=Start<=len(Text):
            self._Dismiss_Hints()
            return
        Before = Text[:Start]
        Match = Code_Prefix(Before) if "." in Before[-256:] else None
        if not Match or Match[1] not in ("Root","Widget","self") or Match[1]=="self" and not self._Class_Path():
            return self._Python_Suggest(Text,Start,Manual=Event is None)
        Receiver, Chain, Term = Match.groups()
        Path = Chain.rstrip(".")
        # Filter the current receiver as the user types without rebuilding the entire project tree.
        Prefix = Before[Match.start():Start - len(Term)]
        if self._Hints and self._Hint_Source[0] == Prefix:
            self._Filter_Hints(Text, Match.start(), Start, Term)
            return
        if Receiver=="self":
            Path = self._Class_Path(Path)
        if Receiver == "Widget":
            Path = self._Relative_Path(Before, Path)
        Catalog_By_Path = Catalog(self._Document)
        Target = Catalog_By_Path.get(Path)
        if Path != "" and not Target:
            self._Dismiss_Hints()
            return
        Rows = []
        for Full, Node in Catalog_By_Path.items():
            if Full.rpartition(".")[0] == Path:
                Rows.append((Node["name"], "Screen" if "nodes" in Node else Node["kind"], "child"))
        if Target:
            Rows.extend((Name, Signature, "method") for Name, Signature in Members(self._Document,Target,"Methods")
                        if Name not in ("Parent", "Children", "Name", "Path", "Root", "Control"))
            if "template" in Target:
                from Lib.L_Template import Contract
                Rows.extend((Name,"Template property","property") for Name in Contract(self._Document,Target)[0])
            Rows.extend((Name, "Navigation", "property") for Name in ("Parent", "Children", "Name", "Path", "Root", "Control"))
            Rows.extend([("Bind", "Browse events", "picker"), ("Config", "Browse options", "picker")])
        else:
            Rows.extend([("State", "Application data", "property"), ("Show", "(Name)", "root"),
                         ("After", "(Delay, Function)", "root"), ("Close", "()", "root")])
        self._Hint_Source = Prefix, Target, Rows
        self._Filter_Hints(Text, Match.start(), Start, Term)

    def _Filter_Hints(self, Text, Beginning, Start, Term):
        Prefix, Target, Rows = self._Hint_Source
        Seen = set()
        self._Candidates = []
        for Row in Rows:
            if Row[0] not in Seen and Row[0].casefold().startswith(Term.casefold()):
                self._Candidates.append(Row)
                Seen.add(Row[0])
        if not self._Candidates:
            self._Dismiss_Hints()
            return
        self._Present(Text,Beginning,Start,Term,self._Candidates)

    def _Hint_Key(self, Key):
        if not self._Candidates:
            self._Dismiss_Hints()
            return Key==Toolkit.WXK_ESCAPE
        if Key in (Toolkit.WXK_UP, Toolkit.WXK_DOWN):
            self._Hint_Index = (self._Hint_Index + (1 if Key == Toolkit.WXK_DOWN else -1)) % len(self._Candidates)
            self._Hints.Redraw()
        elif Key in (Toolkit.WXK_RETURN, Toolkit.WXK_TAB):
            self._Accept_Hint(self._Hint_Index)
        elif Key == Toolkit.WXK_ESCAPE:
            self._Dismiss_Hints()
        else:
            return False
        return True

    def _Accept_Hint(self, Index):
        Text, Start, End, Reference, Target = self._Context
        Name, Detail, Kind = self._Candidates[Index][:3]
        self._Dismiss_Hints()
        Editor = self._Code._Editor
        if self._Code.Get() != Text or Editor.GetSelection() != (End, End):
            return
        if Kind == "method":
            Code, First, Last, Note = _Suggestion(Target, "Methods", Name, Detail, Reference[:-1])
        else:
            Code = Reference + Name
            if Kind == "root":
                Code += {"Show": "(" + repr(self._Page["name"]) + ")", "After": "(1000, lambda: None)", "Close": "()"}[Name]
            First = Last = len(Code)
        self._Sync_Code()
        Editor.Replace(Start, End, Code)
        Focus_Code(Editor, Start + First, Start + Last)
        self._Sync_Code()
        if Kind == "picker":
            self._Open_Picker(Target["id"])
