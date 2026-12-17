"""Static test discovery. Test imports happen only in a separately confirmed run."""
import ast
from pathlib import Path
import re

def Discover(Folder):
    Results = []
    Seen = set()
    for Key in ("Tests","tests","Test","Scripts"):
        Directory = Folder/Key
        if Directory in Seen or not Directory.is_dir() or Directory.is_symlink():
            continue
        Seen.add(Directory)
        for File in sorted(Directory.rglob("*.py")):
            if not File.name.startswith("test") and not File.name.endswith("_test.py"):
                continue
            if File.is_symlink() or any(Parent.is_symlink() for Parent in File.parents if Parent!=Folder) or not File.resolve().is_relative_to(Folder.resolve()):
                continue
            Relative = File.relative_to(Folder).as_posix()
            try:
                if File.stat().st_size>3000000:
                    continue
                Module = ast.parse(File.read_text(encoding="utf-8-sig"))
            except (SyntaxError,ValueError,UnicodeError,OSError,RecursionError):
                continue
            for Node in Module.body:
                Group = isinstance(Node,ast.ClassDef)
                Unit = Group and any(ast.unparse(Base).endswith("TestCase") for Base in Node.bases)
                for Method in Node.body if Group else [Node]:
                    if isinstance(Method,(ast.FunctionDef,ast.AsyncFunctionDef)) and Method.name.startswith("test"):
                        Results.append((Relative,Node.name if Group else "",Method.name,Method.lineno,"unittest" if Unit else "pytest"))
    return Results

def Test_Status(Line):
    Distributed = re.match(r"^\[gw\d+\]\s+(?:\[\s*\d+%\]\s+)?(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\s+(.+?::\S+)",Line)
    if Distributed:
        return Distributed[2],Distributed[1]
    if " ... " in Line:
        Label,State = Line.rsplit(" ... ",1)
        if State.startswith(("ok","FAIL","ERROR","skipped","expected","unexpected")):
            return Label,State
    Match = re.match(r"^(.+?::\S+)\s+(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b",Line)
    return Match.groups() if Match else None

def Debug_Test(Folder, Case):
    File,Group,Name,Line,Kind = Case
    if not re.fullmatch(r"[\w./ -]+\.py",File) or Path(File).is_absolute() or ".." in Path(File).parts:
        raise ValueError("Use a local Python test path.")
    Target = Folder/File
    if Target.is_symlink() or not Target.resolve().is_relative_to(Folder.resolve()):
        raise ValueError("Invalid test path.")
    Tree = ast.parse(Target.read_text(encoding="utf-8-sig"))
    for Node in ast.walk(Tree):
        if isinstance(Node,(ast.FunctionDef,ast.AsyncFunctionDef)) and Node.name==Name and Node.lineno==Line:
            First = Node.body[0].lineno
            if First==Node.lineno:
                raise ValueError("Expand single-line tests before debugging.")
            if Kind=="unittest":
                Arguments = ["unittest","-v",".".join(filter(None,(*Path(File).with_suffix("").parts,Group,Name)))]
            else:
                Arguments = ["pytest","-s","-vv","::".join(filter(None,(File,Group,Name)))]
            return ["-B","-m","pdb","-c","break "+File+":"+str(First),"-c","continue","-m",*Arguments]
    raise ValueError("Discover tests again. The saved file changed.")

class Test_Tree:
    def _Discover_Cases(self):
        Folder = self._Directory()
        History = self._History
        def _Ready(Cases):
            if History is not self._History or not self._Path or self._Directory()!=Folder:
                return
            History._Cases = Cases
            History._Selected_Cases = set()
            self._Open_Panel("Tests")
            self._Log(f"Discovered {len(Cases)} test functions and methods.")
        self._Dispatch_Work("Tests",str(Folder),_Ready)

    def _Case_Rows(self):
        History = self._History
        Cases = getattr(History,"_Cases",[])
        Rows = [("Discover test cases","unittest and pytest",self._Discover_Cases)]
        if Cases:
            Rows += [("Run selected",str(len(History._Selected_Cases))+" selected",lambda:self._Case_Review([Cases[I] for I in sorted(History._Selected_Cases)])),
                     ("Run failed tests","Latest results",self._Failed_Cases)]
            for Index,Case in enumerate(Cases):
                File,Group,Name,Line,Kind = Case
                Mark = "[x] " if Index in History._Selected_Cases else "[ ] "
                Rows.append((Mark+".".join(filter(None,(Group,Name))),f"{File}   ·   {Line}",lambda Number=Index:self._Case_Menu(Number)))
        if getattr(History,"_Test_History",None):
            Rows.append(("Run history","Last ten runs",self._Test_History_View))
        return Rows

    def _Case_Menu(self, Number):
        History = self._History
        Case = History._Cases[Number]
        File,Group,Name,Line,Kind = Case
        def _Toggle():
            History._Selected_Cases.symmetric_difference_update([Number])
            self._Output.Redraw()
            self._Refresh_Tools()
        Rows = [("Run test",Kind,lambda:self._Case_Review([Case])),
                ("Toggle selection","Run selected",_Toggle),
                ("Inspect test source",File,lambda:self._Test_Source(File,Line)),
                ("Debug test","Pdb in Terminal",lambda:self._Debug_Case(Case))]
        if File.startswith("Scripts/"):
            Rows.append(("Open in editor","Line "+str(Line),lambda:self._Jump(File[8:],Line)))
        self._Menu(Name,Rows,File+"   ·   Line "+str(Line),"Cards")

    def _Debug_Case(self, Case):
        Folder = self._Directory()
        def _Start():
            self._Require_Tool_Host()
            if self._Directory()!=Folder or self._Project_Dirty(self._Project_Index):
                raise ValueError("Save changes and rediscover tests first.")
            self._Start_Terminal("Python",Directory=Folder,Debug_Test=Debug_Test(Folder,Case))
        self._Menu("Execute trusted Python in the debugger",[("Cancel","",lambda:None),
                   ("Debug "+Case[2],Case[0],_Start),("Pdb controls","n next   s step   c continue   q quit",None)],"","Review")

    def _Test_Source(self, File, Line):
        Folder = self._Directory()
        Target = Folder/File
        if not Target.resolve().is_relative_to(Folder) or Target.is_symlink():
            raise ValueError("Test location changed.")
        Text = Target.read_text(encoding="utf-8-sig").splitlines()
        self._Menu(File,[(str(Number+1)+"   "+Text[Number],"",None) for Number in range(max(0,Line-4),min(len(Text),Line+24))],"","Report")

    def _Failed_Cases(self):
        Failed = [Label for Label,State,Action in getattr(self._History,"_Test_Results",[]) if State.startswith(("FAIL","ERROR","unexpected"))]
        Cases = []
        for Case in getattr(self._History,"_Cases",[]):
            File,Group,Name,Line,Kind = Case
            if any((Label.startswith(Name+" ") and Path(File).stem in Label and (not Group or "."+Group in Label)) or Label.replace("\\","/").split("[",1)[0]=="::".join(filter(None,(File,Group,Name))) for Label in Failed):
                Cases.append(Case)
        self._Case_Review(Cases)

    def _Case_Review(self, Cases):
        if not Cases:
            return self._Log("No matching tests. Discover cases and select tests first.")
        Folder = self._Directory()
        Kind = "unittest" if all(Case[4]=="unittest" for Case in Cases) else "pytest"
        def _Run(Parallel=False):
            if self._Directory()!=Folder or self._Project_Dirty(self._Project_Index):
                raise ValueError("Save this project before running its tests.")
            self._Require_Tool_Host()
            for File,Group,Name,Line,Framework in Cases:
                if not (Folder/File).resolve().is_relative_to(Folder):
                    raise ValueError("Test location changed.")
            if Kind=="unittest" and not Parallel:
                Items = [".".join(filter(None,(*Path(File).with_suffix("").parts,Group,Name))) for File,Group,Name,Line,Framework in Cases]
                Arguments = ["unittest","-v",*Items]
            else:
                from App.A_Pool import Capacity
                Items = ["::".join(filter(None,(File,Group,Name))) for File,Group,Name,Line,Framework in Cases]
                Arguments = ["pytest","-vv","--durations=10",*(["-n",str(min(len(Cases),Capacity(self._Preferences)))] if Parallel else []),*Items]
            self._Job([self._Interpreter(),"-B","-m",*Arguments],Folder)
        Rows = [("Cancel","",lambda:None),("Run saved tests",f"{len(Cases)}   ·   {Kind}",_Run)]
        if len(Cases)>1:
            Rows.append(("Run independent tests in parallel","Requires pytest-xdist",lambda:_Run(True)))
        self._Menu("Execute trusted project Python",Rows+[(File,Name,None) for File,Group,Name,Line,Framework in Cases],"","Review")

    def _Test_History_View(self):
        Rows = []
        for Date,Duration,Items in reversed(self._History._Test_History):
            Rows.append((Date,f"{Duration:.2f}s",lambda Values=Items:self._Menu("Results",Values)))
        self._Menu("Test history",Rows)
