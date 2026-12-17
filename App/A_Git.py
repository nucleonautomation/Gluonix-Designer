"""Explicit Source Control commands. Only inspect saved files on user request."""

from pathlib import Path
from queue import Queue, Empty
import shutil
from threading import Thread
import webbrowser

from App.A_Git_History import Require_Name
from App.A_Git_Commands import Git_Commands_Mixin
from App.A_Git_Graph import Git_Graph_Mixin
from App.A_Git_Review import Git_Review_Mixin
from App.A_Repository import Repository, Require_Remote

class Git_Mixin(Git_Commands_Mixin, Git_Graph_Mixin, Git_Review_Mixin):
    def _Prepare_Git(self):
        self._Git_Path = self._Repository = self._Git_State = None
        self._Git_Busy = False
        self._Git_Message = ""
        self._Git_Snapshot = None
        self._Git_Generation = 0
        self._Git_Checking = False
        self._Git_Drafts = {}
        self._Git_Views = {}
        self._Git_Reset_View()

    def _Git_Reset_View(self):
        self._Git_View = "Changes"
        self._Git_Scroll = self._Git_Offset = 0
        self._Git_Graph = self._Git_Stashes = []
        self._Git_More = False
        self._Git_Scope = "All"
        self._Git_Limit = 100
        self._Git_Query = self._Git_Filter_File = self._Git_Base = ""
        self._Git_Selected = self._Git_Diff = None

    def _Git_Job(self, Work, Finished, Failed=None):
        if self._Git_Busy:
            raise ValueError("Wait for the current Git action to finish.")
        self._Git_Generation += 1
        Path_At_Start = self._Path
        self._Git_Busy = True
        Task = self._Activities.Start("Git","Waiting for repository")
        Result = Queue()
        def _Work():
            try:
                Result.put((Work(),""))
            except Exception as Error:
                Result.put((None,str(Error)))
        def _Check():
            try:
                Value,Problem = Result.get_nowait()
            except Empty:
                self._Root.After(60,_Check)
                return
            self._Git_Busy = False
            Task.Finish(Problem)
            if Problem and Path_At_Start==self._Path:
                if Failed:
                    Failed()
                self._Git_Message = Problem
                self._Log(Problem)
            elif Path_At_Start==self._Path:
                self._Guard(lambda:Finished(Value))
            else:
                self._Log("Git action finished for "+str(Path_At_Start))
            self._Output.Redraw()
            self._Status.Redraw()
        self._Output.Redraw()
        Thread(target=_Work,daemon=True).start()
        self._Root.After(60,_Check)

    def _Git(self, Then=None, Missing=None):
        self._Panel_Tab("Git")
        # Reflow replaces the previously focused control, including the browser key target.
        if self._Output_Height and not self._Dialog:
            self._Output._Widget.SetFocus()
        if self._Git_Busy:
            return
        if self._Git_Path!=self._Path:
            self._Git_Views[self._Git_Path] = (self._Git_View,self._Git_Scope,self._Git_Filter_File,self._Git_Query)
            self._Git_Reset_View()
            self._Git_Snapshot = None
            if self._Path in self._Git_Views:
                self._Git_View,self._Git_Scope,self._Git_Filter_File,self._Git_Query = self._Git_Views[self._Path]
            self._Repository = self._Git_State = None
        self._Git_Path = self._Path
        self._Git_Message = ""
        Executable = self._Preferences.get("git") or shutil.which("git")
        if not Executable or not Path(Executable).is_file():
            self._Repository = self._Git_State = None
            self._Git_Message = "Git unavailable on this host. Local history is available."
            self._Output.Redraw()
            return
        if not self._Path:
            self._Git_Message = "Save or open a project, or choose Actions to clone."
            self._Output.Redraw()
            return
        if not self._Repository or self._Repository._Git!=Executable:
            self._Repository = Repository(self._Directory(),Executable)
        Repo = self._Repository
        Scope, Limit, File = self._Git_Scope,self._Git_Limit,self._Git_Filter_File
        def _Load():
            State = Repo.Inspect()
            if not State:
                return None
            Stashes = Repo.Run("stash","list","--format=%gd%x09%gs").splitlines()
            Graph,More = Repo.Graph(Limit,Scope,File) if self._Git_View=="Graph" else ([],False)
            return State,Stashes,Graph,More,Repo.Snapshot()
        def _Loaded(Data):
            if not Data:
                self._Git_State = None
                self._Git_Message = "No repository here. Local history is available."
                if Missing:
                    Missing()
                return
            self._Git_State,self._Git_Stashes,self._Git_Graph,self._Git_More,self._Git_Snapshot = Data
            if Then:
                Then()
        self._Git_Job(_Load,_Loaded)

    def _Git_Tab(self, Name):
        if self._Git_Busy:
            return
        if self._Git_Path!=self._Path:
            self._Git(lambda:self._Git_Tab(Name))
            return
        self._Git_View = Name
        self._Git_Scroll = self._Git_Offset = 0
        self._Git_Selected = self._Git_Diff = None
        self._Git_Query = ""
        if Name=="Output" and self._Repository:
            self._Panel_Tab("Git")
        else:
            self._Git()

    def _Git_Poll(self):
        if not self._Preferences.get("poll_git",True):
            return
        if self._Git_Checking or self._Git_Busy or not self._Git_State or self._Git_Path!=self._Path or self._Dialog or not self._Output_Height or self._Console_Tab not in ("Git","Terminal"):
            return
        # A periodic read must never take the write slot or steal focus from the terminal.
        self._Git_Checking = True
        Repo,Generation = self._Repository,self._Git_Generation
        Result = Queue()
        def _Read():
            try:
                Stamp = Repo.Snapshot()
                if Stamp==self._Git_Snapshot:
                    Result.put(None)
                    return
                State = Repo.Inspect()
                Stashes = Repo.Run("stash","list","--format=%gd%x09%gs").splitlines() if State else []
                Graph,More = Repo.Graph(self._Git_Limit,self._Git_Scope,self._Git_Filter_File) if State and self._Git_View=="Graph" else ([],False)
                Result.put((State,Stashes,Graph,More,Stamp))
            except Exception as Error:
                Result.put(str(Error))
        def _Done():
            try:
                Value = Result.get_nowait()
            except Empty:
                self._Root.After(80,_Done)
                return
            self._Git_Checking = False
            if not Value or Generation!=self._Git_Generation or self._Path!=self._Git_Path or self._Dialog:
                return
            if isinstance(Value,str):
                self._Git_Message = Value
            else:
                self._Git_State,self._Git_Stashes,self._Git_Graph,self._Git_More,self._Git_Snapshot = Value
                self._Git_Diff = self._Git_Selected = None
                self._Git_Message = "" if self._Git_State else "No repository here. Local history is available."
                if self._Path.is_file() and self._Last_External and not isinstance(self._Last_External,str) and self._Apply() and not self._Project_Dirty(self._Project_Index):
                    self._Guard(lambda:self._Open_File(self._Path))
            self._Output.Redraw()
            self._Status.Redraw()
        Thread(target=_Read,daemon=True).start()
        self._Root.After(80,_Done)

    def _Git_Read(self, Arguments, Finished):
        if not self._Repository or self._Path!=self._Git_Path:
            raise ValueError("Refresh Source Control for the current project.")
        Repo = self._Repository
        self._Git_Job(lambda:Repo.Run(*Arguments),Finished)

    def _Git_Write(self, Arguments, Next=None):
        if not self._Repository or self._Path!=self._Git_Path:
            raise ValueError("Refresh Git for this project.")
        Commands = [Arguments]+([Next] if Next else [])
        Verb = Arguments[0]
        Reload = Verb in ("pull","switch","merge","rebase","cherry-pick","revert","restore","stash","reset") and not (Verb=="restore" and "--staged" in Arguments) and "--soft" not in Arguments and Arguments[:2]!=["reset","--"]
        if Reload or Verb in ("add","commit"):
            if not self._Apply() or any(self._Project_Dirty(Index) for Index in range(len(self._Projects))):
                raise ValueError("Save open edits before changing saved files or committing.")
        Clean = Verb in ("pull","switch","merge","rebase","cherry-pick","revert") or Verb=="stash" and Arguments[1] in ("apply","pop","branch")
        Clean = Clean and not set(Arguments).intersection(("--continue","--abort","--skip"))
        Repo = self._Repository
        Root = (self._Git_State or {}).get("root",self._Directory())
        def _Done(Result):
            self._Log("Git "+Verb+" completed.")
            if any(Command[0]=="commit" for Command in Commands):
                self._Git_Drafts.pop(self._Path,None)
            self._Git_Diff = self._Git_Selected = None
            self._Git()
            if Reload and self._Path.is_file():
                self._Open_File(self._Path)
        def _Failed():
            self._Git_Diff = self._Git_Selected = None
            self._Git_View = "Changes"
            self._Git_Query = ""
            self._Git_Scroll = 0
            self._Git()
        self._Git_Job(lambda:Repo.Update(Root,Commands,Clean),_Done,_Failed)

    def _Confirm_Git(self, Arguments, Detail, Next=None):
        def _Run():
            if Next:
                self._Git_Write(Arguments,Next)
            else:
                self._Git_Write(Arguments)
        self._Menu("Confirm Git action",[("Cancel","Keep current state",self._Close_Dialog),
            ("Run git "+Arguments[0],Detail,_Run)],"","Review")

    def _Git_Commit(self, Mode="Staged"):
        def _Commit(Message):
            if not Message.strip():
                raise ValueError("Enter a commit message.")
            Command = ["commit",*(["--amend"] if Mode=="Amend" else []),"-m",Message.strip()]
            if Mode=="All":
                self._Git_Write(["add","-A","--","."],Command)
            elif Mode=="Push":
                self._Git_Write(Command,["push"])
            else:
                self._Git_Write(Command)
        Title = {"Staged":"Commit staged changes","All":"Stage project and commit","Amend":"Replace the last commit","Push":"Commit and push upstream"}[Mode]
        self._Git_Text(Title,self._Git_Drafts.get(self._Path,""),"Includes staged files outside this project. Repository hooks may run.",Title,_Commit,True)

    def _Git_Branches(self):
        def _New(Name):
            Name = Require_Name(Name)
            self._Confirm_Git(["switch","-c",Name.strip()],"Create and switch to "+Name.strip())
        def _Show(Text):
            Rows = [("New branch","Create and switch",lambda:self._Ask("Branch name","",_New))]
            Rows.extend((Name,"Switch branch",lambda N=Name:self._Confirm_Git(["switch","--",N],"Switch working tree to "+N))
                        for Name in Text.splitlines())
            self._Menu("Local branches",Rows)
        self._Git_Read(["branch","--format=%(refname:short)"],_Show)

    def _Git_History(self):
        def _Choose(Commit):
            File = self._Path.name
            Repo = self._Repository
            self._Menu(Commit[:12],[
                ("Compare designs","Commit and current project",lambda:self._Git_Job(
                    lambda:Repo.Revision(Commit,File),lambda Pair:self._Compare_Revision(*Pair,Commit[:8]))),
                ("Review patch","Saved project files",lambda:self._Git_Read(
                    ["show","--no-ext-diff","--no-textconv",Commit,"--","."],lambda Text:self._Review(Commit[:12],Text.splitlines())))])
        def _Show(Text):
            Rows = [(Line.partition(" ")[2],Line[:10],lambda C=Line.partition(" ")[0]:_Choose(C)) for Line in Text.splitlines()]
            self._Menu("Project commits",Rows or [("No commits yet","",None)])
        self._Git_Read(["log","-100","--format=%H %s","--","."],_Show)

    def _Remotes(self):
        def _Add(Address):
            self._Confirm_Git(["remote","add","origin",Require_Remote(Address)],"Add origin for this repository")
        def _Show(Text):
            Rows = [("Add origin","HTTPS URL without credentials",lambda:self._Ask("Remote URL","https://",_Add))]
            for Remote in Text.splitlines():
                Rows.append(("Fetch "+Remote,"Update tracking branches",lambda R=Remote:self._Confirm_Git(["fetch","--",R],"Fetch from "+R)))
            self._Menu("Remotes",Rows)
        self._Git_Read(["remote"],_Show)

    def _Git_Actions(self):
        Rows = [("Refresh","Saved files",self._Git),("Local history","Revisions and checkpoints",self._History_Menu),
                ("Sign in","Accounts and commit identity",self._Git_Login)]
        if self._Repository and self._Git_Path==self._Path:
            if self._Git_State:
                Rows += [("Graph","Ctrl+Alt+G",lambda:self._Git_Tab("Graph")),*self._Repository_Actions()]
            elif self._Git_Message.startswith("No repository"):
                Rows.append(("Initialize repository",str(self._Directory()),lambda:self._Confirm_Git(["init"],str(self._Directory()))))
        if getattr(self,"_Backend","")=="TK":
            Rows.extend([("Locate Git","Absolute path to trusted git executable",lambda:self._Ask("Git executable","",self._Locate_Git)),
                         ("Download Git","Official download page",lambda:webbrowser.open("https://git-scm.com/downloads"))])
        if self._Preferences.get("git") or shutil.which("git"):
            Rows.append(("Clone repository","Trusted HTTPS repository in a new folder",self._Git_Clone))
        self._Command_List("Source Control",Rows)

    def _Git_Clone(self):
        def _Address(Value):
            Address = Require_Remote(Value)
            def _Clone(Target):
                Repo = Repository(Target.parent,self._Preferences.get("git"))
                self._Git_Job(lambda:Repo.Run("clone","--",Address,str(Target)),
                    lambda Text:self._Open_File(Target) if (Target/"Main.py").is_file() else self._Log("Cloned to "+str(Target)))
            self._Location("Clone into new folder","Clone","Checkout","project_folder",_Clone)
        self._Ask("Clone HTTPS repository","https://",_Address,"Choose a trusted URL. Do not include a token or password.","Next")

    def _Locate_Git(self, Text):
        File = Path(Text.strip().strip('"'))
        if not File.is_absolute() or File.name.lower() not in ("git","git.exe") or not File.is_file():
            raise ValueError("Choose an absolute path to Git.")
        self._Preferences["git"] = str(File)
        self._Remember_Workspace()
        self._Git()

    def _Git_Login(self):
        Repo = self._Repository if self._Git_Path==self._Path else None
        if not Repo and self._Backend=="TK" and (self._Preferences.get("git") or shutil.which("git")):
            Repo = Repository(self._Path.parent if self._Path else Path.home(),self._Preferences.get("git"))
        def _Report(Text):
            self._Git_Message = Text
            self._Log(Text)
            self._Menu("Account status",[(Text,"Details in Output",None),("Return to Source Control","Refresh saved status",self._Git)])
        Rows = [("Commit identity","Set user.name and user.email locally. These settings do not sign you in.",None),
                ("GitHub CLI","Run gh auth login --web then gh auth setup-git on the host.",None),
                ("Web Designer","Sign in on the host outside Designer. Never share the Designer link.",None),
                ("Other providers","Use the host credential manager or your provider's SSH setup.",None),
                ("Credentials","Never paste a token or password into Designer.",None)]
        if Repo and self._Backend=="TK":
            Rows[:0] = [("Sign in with GitHub","Git Credential Manager opens the browser",lambda:self._Git_Job(Repo.Login,_Report)),
                        ("Check GitHub CLI login","Contact github.com using gh",lambda:self._Git_Job(Repo.Check_Login,_Report)),
                        ("GitHub sign-in help","Open provider instructions",lambda:webbrowser.open("https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git"))]
        if Repo and self._Git_Path==self._Path and self._Git_State:
            for Key in ("name","email"):
                def _Save(Value, Field=Key):
                    if not Value.strip():
                        raise ValueError("Enter a value.")
                    self._Git_Write(["config","--local","user."+Field,Value.strip()])
                Rows.append(("Set commit "+Key,"Only this repository",lambda K=Key,F=_Save:self._Ask("Commit "+K,"",F)))
        self._Menu("Sign in and commit identity",Rows)
