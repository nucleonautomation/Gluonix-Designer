"""Plan widget deletion against inert source text before a single history change."""
import ast
import re
from io import StringIO
from Lib.L_Project import Create_Project, Project_Sources, Widget_Paths

_Template_Header = "# Gluonix template class"
_Lifecycle = {"On_Start","on_start","On_Ready","On_Show","On_Hide","On_Resize","On_Error","On_Close","On_Theme_Change"}

def Handler_Stub(Name):
    return f"def {Name}(Root, Widget, Event):\n    # Widget.Parent is the containing frame or screen\n    pass\n"

def _Body(Text):
    try:
        return ast.parse(Text).body
    except (SyntaxError,ValueError,RecursionError):
        return None

def _Span(Lines, Node):
    Start = min([Node.lineno]+[Item.lineno for Item in Node.decorator_list])-1
    End = Node.end_lineno
    return Start,End,"".join(Lines[Start:End])

def _Lines(Text):
    # Match Python's physical lines, including strings containing Unicode separators.
    return StringIO(Text,newline="").readlines()

def _Remove(Text, Spans):
    # Slice original lines so unrelated formatting, comments and line endings survive.
    Lines = _Lines(Text)
    for Start,End in sorted(Spans,reverse=True):
        if Start>=2 and not Lines[Start-1].strip() and not Lines[Start-2].strip():
            Start -= 2
        else:
            while End<len(Lines) and not Lines[End].strip():
                End += 1
        del Lines[Start:End]
    return "".join(Lines)

def _Template_Source(Info):
    from Lib.L_Patterns import Build, Variants
    if Info["variant"] in Variants:
        try:
            return Build(Info["class"],Info["variant"])["scripts"][0]["code"]
        except (ValueError,OSError):
            pass
    return ""

def _Unchanged_Handler(Name, Text):
    if Text==Handler_Stub(Name):
        return True
    if Name in ("Add_Glass","Reset_Goal"):
        Starter = Create_Project(True)["screens"][0]["code"]
        return any(isinstance(Item,ast.FunctionDef) and Item.name==Name and _Span(_Lines(Starter),Item)[2]==Text for Item in _Body(Starter))
    return False

def _Uses_Module(File, Sources):
    Module = File[:-3].split("/")[-1]
    Pattern = re.compile(r"\b(?:from|import)\s+[^\n;]*\b"+re.escape(Module)+r"\b|['\"](?:[\w./]+[./])?"+re.escape(Module)+r"(?:\.py)?['\"]")
    return any(Pattern.search(Text) for Name,Text in Sources.items() if Name!=File)

class Deletion:
    def __init__(self, Document, Branch, Cut=False):
        self._Removed = {Node["id"] for Node in Branch}
        self._Changes = {}
        self._Details = []
        self._Warnings = []
        self._Review = False
        Sources = {Name:Item["code"] for Name,Item in Project_Sources(Document).items()}
        Pages = Document["screens"]+Document.get("components",[])
        Remaining = [Node for Page in Pages for Node in Page["nodes"] if Node["id"] not in self._Removed]
        if not Cut:
            Owned = {Node["template"]["file"]:Node["template"] for Node in Branch if "template" in Node}
            Shared = {Node["template"]["file"] for Node in Remaining if "template" in Node}
            for File,Info in Owned.items():
                if File not in Shared:
                    self._Template(File,Info,Sources)
            Bound = {Name for Node in Branch for Name in Node["events"].values()}
            Used = {Name for Node in Remaining for Name in Node["events"].values()}
            Used.update(Document.get("options",{}).get("shortcuts",{}).values())
            Names = Bound-Used-_Lifecycle
            if Names:
                self._Handlers(Names,Sources,Shared.union(Owned))
        self._References(Document,Branch,Sources)

    def _Template(self, File, Info, Sources):
        Text = Sources[File]
        if _Uses_Module(File,Sources):
            return
        Original = _Template_Source(Info)
        if not Text.strip() or Text==Original:
            self._Changes[File] = None
            self._Details.append(("Remove file",File))
            return
        Classes = [Item for Item in _Body(Text) or [] if isinstance(Item,ast.ClassDef) and Item.name==Info["class"]]
        if len(Classes)!=1 or not Text.startswith(_Template_Header+"\n"):
            self._Warnings.append(("Keep "+File,"Could not isolate the template class"))
            return
        Start,End,Code = _Span(_Lines(Text),Classes[0])
        Rest = _Remove(Text,[(Start,End)])
        if _Body(Rest) is None or re.search(r"\b"+re.escape(Info["class"])+r"\b",Rest):
            return
        # Built-in templates include a license after the class. Only discard that
        # notice when the entire remainder is the original generated boilerplate.
        Boilerplate = {_Template_Header}
        if Original:
            Definition = _Body(Original)[0]
            Boilerplate.add(_Remove(Original,[(Definition.lineno-1,Definition.end_lineno)]).strip())
        self._Changes[File] = None if Rest.strip() in Boilerplate else Rest
        self._Details.append(("Remove file" if self._Changes[File] is None else "Remove class "+Info["class"],File))
        self._Review = True

    def _Handlers(self, Names, Sources, Templates):
        Definitions = {}
        for File,Text in Sources.items():
            if File in Templates or Text.startswith(_Template_Header) or "def" not in Text:
                continue
            Lines = _Lines(Text)
            for Item in _Body(Text) or []:
                if isinstance(Item,(ast.FunctionDef,ast.AsyncFunctionDef)) and Item.name in Names:
                    Definitions.setdefault(Item.name,[]).append((File,*_Span(Lines,Item)))
        Edits = {}
        for Name,Matches in Definitions.items():
            if len(Matches)!=1:
                continue
            File,Start,End,Code = Matches[0]
            # Protect calls, callbacks passed as values and literal dynamic lookups,
            # including uses in unfinished files that cannot yet be parsed.
            Pattern = re.compile(r"\b"+re.escape(Name)+r"\b")
            if any(Pattern.search(Text if Other!=File else _Remove(Text,[(Start,End)])) for Other,Text in Sources.items()):
                continue
            Edits.setdefault(File,[]).append((Start,End))
            self._Review |= not _Unchanged_Handler(Name,Code)
            self._Details.append(("Remove "+Name,"Main.py" if File=="main.py" else File))
        for File,Spans in Edits.items():
            Text = _Remove(Sources[File],Spans)
            if _Body(Text) is None:
                raise ValueError("Cannot safely remove handlers in "+File)
            if not Text.strip() and File!="main.py" and not File.startswith(("Screens/","Components/")) and not _Uses_Module(File,Sources):
                Text = None
                self._Details.append(("Remove empty file",File))
            self._Changes[File] = Text

    def _References(self, Document, Branch, Sources):
        Paths = Widget_Paths(Document)
        Targets = {Paths[Node["id"]] for Node in Branch}
        Aliases = {Node["name"] for Node in Branch}
        # A template's self references are relative to the owning frame.
        Relative = {}
        for Page in Document["screens"]:
            for Node in Page["nodes"]:
                if "template" in Node and Node["id"] not in self._Removed:
                    Prefix = Paths[Node["id"]]+"."
                    Relative.setdefault(Node["template"]["file"],set()).update(Path[len(Prefix):] for Path in Targets if Path.startswith(Prefix))
        for File,Source in Sources.items():
            Text = self._Changes.get(File,Source) or ""
            for Match in re.finditer(r"\b(Root|App|app|self)\.([\w.]+)",Text):
                Owner,Path = Match.groups()
                Known = Relative.get(File,()) if Owner=="self" else Targets
                if not Known:
                    continue
                if (Owner!="self" and Path.partition(".")[0] in Aliases) or any(Path==Key or Path.startswith(Key+".") for Key in Known):
                    self._Warnings.append(("Check "+Match.group(),"Reference remains in "+File))
                    break
            else:
                if any(Key in Aliases for Key in re.findall(r"""\b(?:Root|App|app)\.[Ww]idgets\[['"](\w+)['"]\]""",Text)):
                    self._Warnings.append(("Check widget lookup","Reference remains in "+File))

    def Apply(self, Document, Page, Cleanup):
        Page["nodes"] = [Node for Node in Page["nodes"] if Node["id"] not in self._Removed]
        if not Cleanup:
            return
        Sources = Project_Sources(Document)
        for File,Text in self._Changes.items():
            if Text is None:
                Document["scripts"].remove(Sources[File])
                if not Document["scripts"]:
                    Document.pop("scripts")
            else:
                Sources[File]["code"] = Text
