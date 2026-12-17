"""Read-only Git history and line alignment shared by Designer backends."""

from pathlib import Path
import re

def Require_Name(Value):
    Name = Value.strip()
    if not Name or Name.startswith(("-", "/", ".")) or any(Token in Name for Token in ("..", "@{", "//", "/.")) or re.search(r"[\s\x00-\x1f~^:?*\\\[\]]", Name):
        raise ValueError("Choose a plain branch, tag or remote name.")
    return Name

def Require_Commit(Value):
    if not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", Value):
        raise ValueError("Select a revision from the graph.")
    return Value

def Conflicted(Status):
    return "U" in Status or Status in ("AA", "DD")

def Graph_Rows(Text):
    # The lanes name pending parents. Carry each edge to its new position after a fork or join.
    Pending = []
    Rows = []
    Fields = Text.rstrip("\0").split("\0")
    for Index in range(0, len(Fields)-5, 6):
        Commit, Parents, Date, Author, Labels, Subject = Fields[Index:Index+6]
        Before = Pending.copy()
        Lane = Pending.index(Commit) if Commit in Pending else len(Pending)
        if Lane<len(Pending):
            Pending.pop(Lane)
        Parents = Parents.split()
        New = [Parent for Parent in Parents if Parent not in Pending]
        Pending[Lane:Lane] = New
        Edges = [(Column, Pending.index(Item)) for Column, Item in enumerate(Before) if Item!=Commit]
        Rows.append(dict(commit=Commit, parents=Parents, date=Date, author=Author, labels=Labels, subject=Subject,
                         lane=Lane, incoming=Commit in Before, edges=Edges, outgoing=[Pending.index(Item) for Item in Parents]))
    return Rows

def Aligned_Diff(Text):
    Rows, Left, Right = [], [], []
    def _Flush():
        for Index in range(max(len(Left),len(Right))):
            Rows.append(("-", Left[Index] if Index<len(Left) else "", Right[Index] if Index<len(Right) else ""))
        Left.clear()
        Right.clear()
    Inside = False
    for Line in Text.split("\n"):
        if Line.startswith("diff --git "):
            _Flush()
            Inside = False
        elif Line.startswith("@@ "):
            _Flush()
            Rows.append(("@", Line, ""))
            Inside = True
        elif Line.startswith(("Binary files ", "rename ", "old mode ", "new mode ", "new file ", "deleted file ")):
            Rows.append(("@", Line, ""))
        elif Inside and Line.startswith("-"):
            Left.append(Line[1:])
        elif Inside and Line.startswith("+"):
            Right.append(Line[1:])
        elif Inside and Line.startswith(" "):
            _Flush()
            Rows.append((" ", Line[1:], Line[1:]))
        elif Inside and Line.startswith("\\"):
            (Right if Right else Left).append(Line)
    _Flush()
    return Rows

class History_Mixin:
    def Graph(self, Limit, Scope="All", File=""):
        Refs = {"All":["--branches","--remotes","--tags"], "Local":["--branches"], "Remote":["--remotes"], "HEAD":["HEAD"]}
        Arguments = Refs[Scope] if Scope in Refs else ["refs/heads/"+Require_Name(Scope)]
        Head = self._Run(["rev-parse","--verify","HEAD"],True)
        if Scope=="All" and Head:
            Arguments = [*Arguments,"HEAD"]
        if Scope=="HEAD" and not Head:
            return [], False
        Output = self.Run("log","--topo-order","--no-color","--no-show-signature","--decorate=short","-z",
                          "--max-count="+str(Limit+1),"--format=%H%x00%P%x00%as%x00%an%x00%D%x00%s",*Arguments,"--",*([File] if File else []))
        Rows = Graph_Rows(Output)
        return Rows[:Limit], len(Rows)>Limit

    def Details(self, Commit, Base=""):
        Commit = Require_Commit(Commit)
        Record = self.Run("show","-s","--no-show-signature","--format=%an · %as%n%B",Commit).strip()
        Before = Require_Commit(Base) if Base else (self._Run(["rev-parse","--verify",Commit+"^"],True) or "").strip()
        Arguments = ["diff",Before,Commit] if Before else ["diff-tree","--root","-r","--no-commit-id",Commit]
        Changes = self.Run(*Arguments,"--relative","--no-renames","--no-ext-diff","--no-textconv","--numstat","-z","--",".")
        return Record, [Item.split("\t",2) for Item in Changes.split("\0") if Item], Before

    def Patch(self, File, Mode, Commit="", Before=""):
        if Mode=="Untracked":
            Target = self.Require_File(File)
            if Target.stat().st_size>1024*1024:
                raise ValueError("Open large files in an external viewer.")
            Data = Target.read_bytes()
            if b"\0" in Data:
                return "Binary files differ"
            return "@@ New file @@\n"+"\n".join("+"+Line for Line in Data.decode("utf-8","replace").splitlines())
        Args = ["diff"]
        if Commit:
            Args = ["diff",Require_Commit(Before),Require_Commit(Commit)] if Before else ["show","--format=","--root",Require_Commit(Commit)]
        elif Mode=="Staged":
            Args.append("--cached")
        return self.Run(*Args,"--relative","--no-color","--no-ext-diff","--no-textconv","--no-renames","--",File)

    def Require_File(self, File):
        Target = self._Folder / File
        if ".git" in [Part.casefold() for Part in Path(File).parts] or Path(File).is_absolute() or ".." in Path(File).parts or Target.resolve()!=Target or Target.is_symlink() or not Target.is_file():
            raise ValueError("Choose a regular file in the project.")
        return Target

    def Ancestor(self, File):
        self.Require_File(File)
        Prefix = self.Run("rev-parse","--show-prefix").rstrip("\n")
        Name = ":1:"+Prefix+File
        try:
            if int(self.Run("cat-file","-s",Name))<=1024*1024:
                return self.Run("show",Name)
        except (RuntimeError,ValueError,OSError):
            pass
        return ""

    def Conflict(self, File):
        Target = self.Require_File(File)
        if Target.stat().st_size>1024*1024:
            raise ValueError("Resolve this large file externally.")
        Data = Target.read_bytes()
        Prefix = self.Run("rev-parse","--show-prefix").rstrip("\n")
        Sides = []
        for Number in ("2","3"):
            Object = ":"+Number+":"+Prefix+File
            if int(self.Run("cat-file","-s",Object))>1024*1024:
                raise ValueError("Resolve this large conflict externally.")
            Sides.append(self.Run("show",Object))
        if b"\0" in Data or any("\0" in Side or "\ufffd" in Side for Side in Sides):
            raise ValueError("Resolve binary conflicts externally.")
        return Data, Sides, Data.decode("utf-8").replace("\r\n","\n")
