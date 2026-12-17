"""Local templates, assets, project navigation and private save history."""

import difflib
import hashlib
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from Lib.L_Preview import Source_Root
from App.A_Sharing import Sharing_Mixin
from Lib.L_Project import Read_Project, Save_Project, Project_Sources

def Asset_Index(Document, Folder):
    Used = {Name: ["Python"] for Name in Document.get("code_assets", [])}
    for Page in Document["screens"]:
        for Node in Page["nodes"]:
            File = Node["props"].get("Path")
            if File:
                Used.setdefault(File, []).append(Page["name"]+" / "+Node["name"])
    for File in (Folder / "Assets").glob("**/*"):
        if File.is_file():
            Used.setdefault(File.relative_to(Folder).as_posix(), [])
    Seen, Rows = {}, []
    for Name, References in Used.items():
        File = (Folder / Name).resolve()
        Detail = ", ".join(References) or "No tracked references"
        if not File.is_relative_to(Folder.resolve()) or not File.is_file():
            Detail = "Missing   ·   "+Detail
        else:
            Key = hashlib.sha256(File.read_bytes()).digest()
            if Key in Seen:
                Detail = "Duplicate of "+Seen[Key]
            Seen[Key] = Name
        Rows.append((Name, Detail))
    return Rows

class Library_Mixin(Sharing_Mixin):
    def _Explorer(self):
        self._Sync_Code()
        Rows = [("New Python file", "Add script", self._New_Script), ("Assets", "Inspect image references", self._Assets)]
        Rows += self._Folder_Actions()
        Tools = Rows
        Rows = [(Page["name"], "Screen   ·   Design", lambda I=Index: self._Switch(I))
                 for Index, Page in enumerate(self._Document["screens"])]
        Rows += [(Name, f"Python   ·   {len(Item['code'].splitlines())} lines", lambda N=Name: self._Jump(N))
                 for Name, Item in Project_Sources(self._Document).items()]
        self._Menu("Project Explorer   /   "+self._Document["title"],Rows,"","Browse",None,
                   [("Screens and files",Rows),("Project tools",Tools)])

    def _New_Script(self):
        if self._Apply():
            self._File_Prompt()

    def _Welcome(self):
        Rows = [("New project", "Empty screen", self._New), ("Open project", "Browse folders or import", self._Open),
                ("Restore workspace", "Last closed session", self._Restore_Workspace)]
        for Folder in (Source_Root / "Program", self._Folder / "Templates"):
            for File in sorted(Folder.glob("*/Main.py")):
                Rows.append((File.parent.name, "New from template", lambda F=File: self._Template(F)))
        Examples = Rows[3:]
        Rows += [(Path(Name).parent.name, "Recent   ·   "+Name, lambda N=Name: self._Open_File(Path(N)))
                 for Name in self._Preferences.get("recent", []) if Path(Name).is_file()]
        Recent = Rows[3+len(Examples):]
        self._Menu("Welcome to Gluonix",Rows,"","Cards",None,[("Start",Rows[:3]),("Examples",Examples),("Recent",Recent)])

    def _Template(self, File):
        from Lib.L_Transfer import _Images
        from Lib.L_Preview import Copy_Code_Assets
        Document = Read_Project(File)
        _Images([Node for Page in Document["screens"]+Document.get("components", []) for Node in Page["nodes"]],
                File.parent, self._Folder)
        Copy_Code_Assets(Document, File.parent, self._Folder)
        self._Add_Project(Document)

    def _History_Directory(self):
        if not self._Path:
            raise ValueError("Save the project to start local history.")
        Name = hashlib.sha256(str(self._Path.resolve()).casefold().encode()).hexdigest()
        return self._Settings.parent / "History" / Name

    def _Checkpoint(self, Saved):
        if Saved and Saved != self._Document:
            File = self._History_Directory() / (datetime.now().strftime("%Y-%m-%d %H-%M-%S.%f")+".gluonix")
            Save_Project(deepcopy(Saved), File)
            for Old in sorted(File.parent.glob("*.gluonix"))[:-30]:
                Old.unlink()

    def _New_Checkpoint(self):
        self._Directory()
        if not self._Apply():
            return
        def _Save(Name, Assets):
            if not Name.strip() or len(Name)>90:
                raise ValueError("Enter a name up to 90 characters.")
            Folder = self._History_Directory()/"Named"/datetime.now().strftime("%Y-%m-%d %H-%M-%S.%f")
            File = Folder/("Source/Main.py" if Assets else "Design.gluonix")
            Save_Project(deepcopy(self._Document),File,Resources=self._Directory() if Assets else None)
            (Folder/"Name.txt").write_text(Name.strip(),encoding="utf-8")
            self._Log("Checkpoint saved   /   "+Name.strip())
        self._Menu("New checkpoint",[(Title,"Kept outside automatic rotation",lambda A=Assets:self._Ask("Checkpoint name","",lambda Name:_Save(Name,A)))
                                      for Title,Assets in (("Design and Python",False),("Include referenced assets",True))],"","Cards")

    def _History_Menu(self):
        self._Sync_Code()
        Rows = [(File.stem, "Compare or restore", lambda F=File: self._Revision(F))
                for File in sorted(self._History_Directory().glob("*.gluonix"), reverse=True)]
        Named = [("New checkpoint","Design and Python, optionally with referenced assets",self._New_Checkpoint)]
        for Label in sorted((self._History_Directory()/"Named").glob("*/Name.txt"),reverse=True):
            File = Label.parent/"Source/Main.py"
            if not File.is_file():
                File = Label.parent/"Design.gluonix"
            Named.append((Label.read_text(encoding="utf-8"),"Checkpoint   /   "+Label.parent.name[:19],lambda F=File:self._Revision(F)))
        self._Menu("Local history",Named+Rows)

    def _Revision(self, File):
        Saved = Read_Project(File)
        Now = Project_Sources(self._Document)
        Prior = Project_Sources(Saved)
        def _Restore(Name=None):
            Before = deepcopy(self._Document)
            if Name:
                Now[Name]["code"] = Prior[Name]["code"]
            else:
                self._History._Document = Saved
            self._History.Commit(Before)
            if self._Code:
                self._Load_File(Name or self._Active_File)
            self._Refresh()
            self._Log("Restored in memory. Save to keep or Undo to return.")
        Rows = [("Restore entire project", "Design and Python   ·   Undo available", _Restore)]
        Assets = File.name=="Main.py"
        Folder = File.parent if Assets else self._Directory()
        Rows.insert(0,("Compare designs","Revision and current project",lambda:self._Compare_Revision(Saved,Folder,"History")))
        if Assets:
            def _Copy(Target):
                Save_Project(Saved,Target/"Main.py",Resources=Folder)
                self._Open_File(Target)
            Rows[1] = ("Restore with assets","Open a new copy",lambda:self._Location("Restore checkpoint","Restore","Restored","project_folder",_Copy))
        for Name in sorted(Prior.keys() | Now.keys()):
            Earlier = Prior.get(Name, {}).get("code", "")
            Current = Now.get(Name, {}).get("code", "")
            if Now.get(Name) == Prior.get(Name):
                continue
            if Name in Now and Name in Prior and Earlier != Current:
                Rows.append(("Restore code   /   "+Name, "Only this file", lambda N=Name: _Restore(N)))
            if Name != "main.py" and Earlier == Current:
                Rows.append((Name, "Design or settings changed", None))
            Rows.extend((Line, Name, None) for Line in list(difflib.unified_diff(Current.splitlines(), Earlier.splitlines(), n=1))[2:])
        self._Menu("Earlier save   /   "+File.stem, Rows, "Minus removes current lines. Plus restores earlier lines.","Report")

    def _Assets(self):
        Rows = [("Import image", "Browse files", self._Import_Image)]
        Folder = self._Path.parent if self._Path else self._Folder
        for Name, Detail in Asset_Index(self._Document, Folder):
            Rows.append((Name, Detail, lambda N=Name: self._Asset_Options(N)))
        self._Menu("Assets",Rows,"Choose an image to see its uses or assign it to the selection.","Cards")

    def _Asset_Options(self, Name):
        Rows = [("Replace tracked image", "All visual uses", lambda: self._Import_Image(Name))]
        if "Path" in self._Node["props"]:
            Rows.append(("Assign to "+self._Node["name"], "Selected image", lambda: self._Assign_Asset(Name)))
        for Index, Page in enumerate(self._Document["screens"]):
            for Node in Page["nodes"]:
                if Node["props"].get("Path") == Name:
                    Rows.append((Page["name"]+" / "+Node["name"], "Show on screen",
                                 lambda I=Index,K=Node["id"]: self._Locate_Widget(I,K)))
        self._Menu(Name, Rows,"","Cards")

    def _Assign_Asset(self, Name):
        Before = deepcopy(self._Document)
        self._Node["props"]["Path"] = Name
        self._Finish(Before)

    def _Import_Image(self, Replace=None):
        Source = self._Root.File(Accept="image/*" if self._Backend == "WB" else "*.*")
        if not Source:
            return
        File = Path(Source)
        from PIL import Image
        with Image.open(File) as Bitmap:
            Bitmap.verify()
        Data = File.read_bytes()
        Folder = self._Path.parent if self._Path else self._Folder
        Name = "Assets/"+hashlib.sha256(Data).hexdigest()[:24]+File.suffix.lower()
        Target = Folder / Name
        if not Target.resolve().is_relative_to(Folder.resolve()):
            raise ValueError("Invalid image folder.")
        Target.parent.mkdir(parents=True, exist_ok=True)
        if not Target.exists():
            with Target.open("xb") as Stream:
                Stream.write(Data)
        if Replace:
            Before = deepcopy(self._Document)
            for Page in self._Document["screens"]+self._Document.get("components", []):
                for Node in Page["nodes"]:
                    if Node["props"].get("Path") == Replace:
                        Node["props"]["Path"] = Name
            self._Finish(Before)
        elif "Path" in self._Node["props"]:
            self._Assign_Asset(Name)
        self._Assets()
