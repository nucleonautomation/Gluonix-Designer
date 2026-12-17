"""Explicit saved-project tools and inspectable editor hints."""
import json
import tempfile
from pathlib import Path
from App.A_Panel import Ink, Muted, Panel, Pale, Violet, Tint, Stroke
from Lib.L_Preview import Temporary_Root
from Lib.L_Project import Project_Sources

def _Source_Name(Name):
    return "Main.py" if Name=="main.py" else Name if Name.startswith(("Screens/","Components/")) else "Scripts/"+Name

def _Line_Offset(Path_Name):
    Text = Path_Name.read_text(encoding="utf-8-sig")
    Before,Marker,After = Text.partition("# --- Custom Python ---\n")
    return Before.count("\n")+1 if Marker and "Scripts" not in Path_Name.parts else 0

class Inspection:
    def _Inspection_Commands(self):
        return [("Project tests","Discover saved unittest files",self._Project_Tests),
                ("Git line history","Author and date for this saved line",self._Line_History),
                ("Compare code side by side","Saved and unsaved buffers",self._Side_By_Side),
                ("Coverage report","Last measured project test coverage",self._Coverage_View)]

    def _Line_History(self):
        self._Open_Code()
        if not self._Saved or self._Code.Get()!=Project_Sources(self._Saved).get(self._Active_File,{}).get("code"):
            return self._Log("Save the active file before requesting Git line history.")
        Name = _Source_Name(self._Active_File)
        Row = self._Code.Get().count("\n",0,self._Code._Editor.GetSelection()[0])+1+_Line_Offset(self._Directory()/Name)
        def _Show(Text):
            Fields = dict(Line.split(" ",1) for Line in Text.splitlines() if " " in Line)
            from datetime import datetime
            Date = datetime.fromtimestamp(int(Fields.get("author-time","0"))).date()
            self._Log(f"{Name} · {Fields.get('author','Unknown')} · {Date} · {Fields.get('summary','')}")
        self._Git_Read(["blame","--line-porcelain","-L",f"{Row},{Row}","--",Name],_Show)

    def _Project_Tests(self):
        Folder = self._Directory()
        Rows = []
        for Name in ("Test","Tests","tests","Scripts"):
            Directory = Folder/Name
            if not Directory.is_dir() or Directory.is_symlink() or Directory.resolve() in [Path(Row[1]) for Row in Rows]:
                continue
            Files = [File for File in Directory.glob("test*.py") if File.is_file() and not File.is_symlink()]
            if Files:
                Rows.append((f"Run {len(Files)} test files",str(Directory.resolve()),lambda Location=Directory:self._Test_Review(Location)))
                Rows.append(("Run with coverage",str(Directory.resolve()),lambda Location=Directory:self._Test_Review(Location,True)))
                Rows.extend((File.name,"Run only this saved file",lambda Target=File:self._Test_Review(Target.parent,False,Target.name)) for File in Files)
        self._Menu("Project tests",Rows or [("No saved test files","Use test*.py in Test, Tests or Scripts",None)])

    def _Test_Review(self, Directory, Measure=False, Pattern="test*.py"):
        Folder = self._Directory()
        Python = self._Interpreter()
        def _Run():
            self._Require_Tool_Host()
            if Folder!=self._Directory() or Directory.is_symlink() or Directory.resolve().parent!=Folder:
                raise ValueError("The project directory has changed.")
            if self._Project_Dirty(self._Project_Index):
                raise ValueError("Save the project before running its tests.")
            Tests = ["unittest","discover","-s",str(Directory),"-p",Pattern,"-v"]
            if not Measure:
                return self._Job([Python,"-B","-m",*Tests],Folder)
            Temporary_Root.mkdir(parents=True,exist_ok=True)
            Result = Path(tempfile.mkdtemp(dir=Temporary_Root,prefix="Coverage_"))
            Data,Report = str(Result/"data"),Result/"report.json"
            def _Ready():
                if self._Path and self._Directory()==Folder:
                    self._Coverage = Folder,Report
                    self._Coverage_View()
            def _Report():
                self._Job([Python,"-B","-m","coverage","json","--data-file",Data,"-o",str(Report)],Folder,_Ready)
            self._Job([Python,"-B","-m","coverage","run","--data-file",Data,"-m",*Tests],Folder,_Report)
        self._Menu("Run trusted project tests",[
            ("Cancel","Return to the editor",lambda:None),
            ("Run saved tests",str(Directory/Pattern),_Run),
            ("Executes project Python on this host",str(Python),None)],"","Review")

    def _Coverage_View(self):
        Folder,Report = getattr(self,"_Coverage",(None,None))
        if not self._Path or self._Directory()!=Folder or not Report:
            return self._Log("Choose Project tests and Run with coverage first.")
        Data = json.loads(Report.read_text(encoding="utf-8"))
        self._History._Coverage_Lines = {}
        Rows = []
        for Name,Source in Project_Sources(self._Document).items():
            File = _Source_Name(Name)
            Record = Data["files"].get(File) or Data["files"].get(str(Path(File)))
            if Record and (Folder/File).is_file():
                Offset = _Line_Offset(Folder/File)
                Missing = [Row-Offset for Row in Record["missing_lines"] if Row>Offset]
                self._History._Coverage_Lines[Name] = Source["code"],Missing
                Rows.append((Name,Record["summary"]["percent_covered_display"]+"% covered",lambda Key=Name:self._Jump(Key)))
                Rows.extend(("Missed   "+Name,str(Row),lambda Key=Name,Line=Row:self._Jump(Key,Line)) for Row in Missing)
        self._Last_Mark = None
        self._Queue_Marks()
        self._Menu("Last coverage run",Rows or [("No tracked project lines","See Output for the report path",None)],"","Report")

    def _Side_By_Side(self):
        self._Open_Code()
        from difflib import SequenceMatcher
        File = self._Active_File
        Left = Project_Sources(self._Saved).get(File,{}).get("code","").splitlines() if self._Saved else []
        Right = self._Code.Get().splitlines()
        Rows = []
        for Kind,First,Last,Start,End in SequenceMatcher(None,Left,Right).get_opcodes():
            for Offset in range(max(Last-First,End-Start)):
                Rows.append((Kind,Left[First+Offset] if First+Offset<Last else "",Right[Start+Offset] if Start+Offset<End else "",Start+Offset+1))
        Width,Height = self._Width-36,self._Height-150
        Visible = max(1,(Height-46)//20)
        Position = max(0,next((Number for Number,Row in enumerate(Rows) if Row[0]!="equal"),0)-3)
        def _Move(Amount):
            nonlocal Position
            Position = max(0,min(len(Rows)-Visible,Position+Amount))
            Surface.Redraw()
        def _Open(Number):
            self._Close_Dialog()
            self._Jump(File,min(len(Right),Number))
        def _Draw(View):
            Middle = Width//2
            View.Text(14,19,"Saved   /   "+File,Ink,14,True)
            View.Text(Middle+12,19,"Current buffer",Violet,14,True)
            View.Button(Width-90,4,82,28,"Close",self._Close_Dialog,Pale)
            View.Line(Middle,0,Middle,Height,Stroke)
            for Index,(Kind,Old,New,Number) in enumerate(Rows[Position:Position+Visible]):
                Top = 36+Index*20
                if Kind!="equal":
                    View.Draw_Box(5,Top,Middle-8,20,Pale)
                    View.Draw_Box(Middle+2,Top,Middle-8,20,Tint)
                View.Text(12,Top+10,Old,Muted if Kind=="equal" else "#AB3548",12,Limit=Middle-20,Mono=True)
                View.Text(Middle+9,Top+10,New,Ink if Kind=="equal" else Violet,12,Limit=Middle-20,Mono=True)
                View.Action(Middle,Top,Middle,20,lambda Row=Number:_Open(Row))
        Surface = self._Dialog = Panel(self._Host,18,110,Width,Height,_Draw)
        Surface.Bind(On_Mouse_Wheel=lambda Event:_Move(-4 if Event.event.GetWheelRotation()>0 else 4))
