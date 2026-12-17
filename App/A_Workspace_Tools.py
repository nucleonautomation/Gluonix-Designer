"""Saved sets of project paths, workspace search and per-file checkpoints."""

from pathlib import Path
from Lib.L_Project import Project_Sources, Read_Project
from UI.X_Mesa import Background
from App.A_Design_Audit import Design_Audit

def Search_Open(Projects, Query):
    Term = Query.strip().casefold()
    if len(Term)<3:
        raise ValueError("Enter at least three characters.")
    Matches = []
    for Number,Sources in enumerate(Projects):
        for Name,Text in Sources.items():
            for Line,Content in enumerate(Text.splitlines(),1):
                if Term in Content.casefold():
                    Matches.append((Number,Name,Line,Content.strip()[:180]))
                    if len(Matches)>500:
                        return Matches[:500],True
    return Matches,False

def File_Versions(Folder, Name, Current):
    Files = [(Path_Name.stem,Path_Name) for Path_Name in Folder.glob("*.gluonix")]
    for Label in (Folder/"Named").glob("*/Name.txt"):
        Target = Label.parent/"Source/Main.py"
        Files.append((Label.parent.name,Target if Target.exists() else Label.parent/"Design.gluonix"))
    Versions,Skipped = [],0
    for Title,File in sorted(Files,reverse=True)[:100]:
        try:
            Earlier = Project_Sources(Read_Project(File)).get(Name)
            if Earlier is not None and Earlier["code"]!=Current:
                Current = Earlier["code"]
                Versions.append((Title,File,len(Current)))
        except (OSError,KeyError,TypeError,ValueError):
            Skipped += 1
    return Versions,Skipped

class Workspace_Tools(Design_Audit):
    def _Workspace_Commands(self):
        return [("Design references","Widget usage, event handlers and reviewed rename",self._Inspect_Design),
                ("Screen navigation","Browse connections and open Python calls",self._Screen_Routes),
                ("Check responsive layouts","Find overflows at four device sizes",self._Check_Layouts),
                ("File history","Compare and restore a single Python file",self._File_Versions),
                ("Project workspaces","Save and reopen a group of projects",self._Workspace_Sets),
                ("Find in open projects","Search across project tabs",self._Find_Open),
                ("Inspect selected widget","Show live values from the current preview",self._Inspect_Selected),
                ("Reload Python functions","Apply function body changes to this preview",self._Reload_Functions),
                ("Attach debugger","Trace the running project preview",self._Attach_Debug),
                ("Dependency lock","Pin and compare environment versions",self._Dependency_Lock)]

    def _Ready_Preview(self):
        if not self._Runner.Running() or self._Runner._Preparing or self._Running_Tab!=self._Recovery:
            raise ValueError("Run this project and wait for the preview to start.")
        return self._Runner

    def _Inspect_Selected(self):
        if not self._Selected:
            raise ValueError("Select a widget in the running project first.")
        self._Ready_Preview().Configure_Preview(dict(enabled=True,widget=self._Node["id"]))
        self._Monitoring,self._Monitor_Data = True,{}
        self._Panel_Tab("State")

    def _Reload_Functions(self):
        Runner,Process = self._Ready_Preview(),self._Runner._Process
        def _Reload():
            if self._Ready_Preview() is not Runner or Process is not Runner._Process or self._Debugging:
                raise ValueError("Reload requires the same non-debug preview.")
            self._Sync_Code()
            Runner.Reload({Name:Item["code"] for Name,Item in Project_Sources(self._Document).items()})
            self._Show_Output()
        self._Menu("Reload preview functions",[("Cancel","Keep running code",lambda:None),
                   ("Apply current Python","Includes unsaved bodies. Future calls use the new code.",_Reload)],"","Review")

    def _Attach_Debug(self):
        Runner = self._Ready_Preview()
        if getattr(self,"_Debugging",False):
            return self._Panel_Tab("Debug")
        Runner.Configure_Preview(self._Debug_Settings(),True)
        self._Debugging,self._Paused,self._Debug_Values,self._Pause_Data = True,False,{},{}
        self._Panel_Tab("Debug")
        self._Log("Attaching debugger to preview "+str(Runner._Process.pid))

    def _File_Versions(self):
        self._Sync_Code()
        Folder,Name,Model = self._History_Directory(),self._Active_File,self._History
        Current = Project_Sources(self._Document)[Name]["code"]
        def _Read():
            return File_Versions(Folder,Name,Current)
        def _Require_Current():
            self._Sync_Code()
            if Model is not self._History or self._Snapshot()[0].get(Name)!=Current:
                raise ValueError("Source changed. Reopen file history.")
        def _Choose(File):
            _Require_Current()
            self._Dispatch_Work("Compare file history",[str(File.resolve()),Name,Current],_Compare)
        def _Compare(Result):
            _Require_Current()
            Earlier,Lines = Result
            def _Restore():
                _Require_Current()
                self._Apply_Buffers({Name:Earlier})
            self._Menu("Restore   /   "+Name,[("Cancel","Keep current file",lambda:None),("Restore this version","One undo step",_Restore)]+
                       [(Line.rstrip("\r\n"),"",None) for Line in Lines],"","Review")
        def _Show(Result,Error):
            Task.Finish(Error)
            if Error:
                return self._Log(str(Error))
            if Model is not self._History:
                return
            Versions,Skipped = Result
            Rows = [("All checkpoints","Project history   ·   "+str(Skipped)+" unreadable",self._History_Menu)]
            Rows += [(Title,f"{Size:,} characters   ·   compare and restore",lambda F=File:_Choose(F)) for Title,File,Size in Versions]
            self._Menu("File history   /   "+Name,Rows)
        Task = self._Activities.Start("File history","Reading checkpoints")
        Background(self._Root,_Read,_Show)

    def _Workspace_Sets(self):
        Sets = self._Preferences.setdefault("project_sets",{})
        def _Save(Title):
            Title = Title.strip()
            if not Title or len(Title)>60 or Title in Sets:
                raise ValueError("Choose a new workspace name of 1 to 60 characters.")
            Paths = []
            for Index in range(len(self._Projects)):
                File = self._Project(Index)._Path
                if not File:
                    raise ValueError("Save each project before creating a workspace.")
                Paths.append(str(File.resolve()))
            Sets[Title] = Paths
            self._Remember_Workspace()
            self._Log("Saved workspace   /   "+Title)
        def _Review(Title,Files):
            def _Open():
                for File in Files:
                    Target = Path(File).resolve()
                    if self._Backend=="WB" and not Target.is_relative_to(self._Folder.resolve()):
                        raise ValueError("Web projects must stay in the workspace folder.")
                    if not Target.is_file():
                        raise ValueError("Project missing   /   "+str(Target))
                for File in Files:
                    if not self._Activate_Open_Project(Path(File).resolve()):
                        self._Open_File(File)
            def _Forget():
                Sets.pop(Title,None)
                self._Remember_Workspace()
            self._Menu(Title,[("Open projects","Keep current tabs and unsaved changes",_Open),
                              ("Forget workspace","Only remove this list of paths",_Forget)]+[(Path(File).parent.name,File,None) for File in Files],"","Cards")
        Rows = [("Save open projects","Remember these paths on this device",lambda:self._Ask("New workspace","",_Save)),
                ("Find in open projects","Includes active edits",self._Find_Open)]
        Rows += [(Title,f"{len(Files)} projects",lambda T=Title,F=Files:_Review(T,F)) for Title,Files in sorted(Sets.items())]
        self._Menu("Project workspaces",Rows)

    def _Find_Open(self):
        def _Search(Query):
            if len(Query.strip())<3:
                raise ValueError("Enter at least three characters.")
            self._Sync_Code()
            Tabs = [self._Project(Index) for Index in range(len(self._Projects))]
            Models = [Tab._History for Tab in Tabs]
            Names = [self._Project_Title(Index) for Index in range(len(Tabs))]
            Sources = [{File:Row["code"] for File,Row in Project_Sources(Model._Document).items()} for Model in Models]
            def _Visit(Number,Name,Line):
                self._Sync_Code()
                Model = Models[Number]
                Index = next((I for I in range(len(self._Projects)) if self._Project(I)._History is Model),None)
                if Index is None or Project_Sources(Model._Document).get(Name,{}).get("code")!=Sources[Number][Name]:
                    raise ValueError("Search result changed. Run the search again.")
                if self._Activate_Project(Index):
                    self._Jump(Name,Line)
            def _Show(Result):
                Matches,More = Result
                Rows = [(Line_Text,f"{Names[Number]}   /   {File}   ·   {Line}",lambda I=Number,F=File,L=Line:_Visit(I,F,L))
                        for Number,File,Line,Line_Text in Matches]
                self._Menu("Open projects   /   "+("First 500 matches" if More else str(len(Rows))+" matches"),
                           Rows or [("Search again","No matching lines",self._Find_Open)])
            self._Dispatch_Work("Search open projects",[Sources,Query],_Show)
        self._Ask("Find in open projects","",_Search,"Literal text, three or more characters","Search")
