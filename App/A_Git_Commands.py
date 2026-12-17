"""One command list for Studio, the Git footer and commit actions."""

from pathlib import Path
from App.A_Git_History import Require_Name
from UI.X_Platform import Toolkit

class Git_Commands_Mixin:
    def _Git_Copy(self, Value):
        if not Toolkit.TheClipboard.Open():
            raise ValueError("Clipboard unavailable.")
        try:
            Toolkit.TheClipboard.SetData(Toolkit.TextDataObject(Value))
        finally:
            Toolkit.TheClipboard.Close()

    def _Git_Commands(self):
        def _Run(Action):
            if self._Git_Path!=self._Path or not self._Git_State:
                self._Git(Action)
            else:
                Action()
        Rows = [("Git clone","Trusted HTTPS repository",self._Git_Clone),
                ("Git initialize repository","Confirm in project folder",self._Git_Initialize),
                ("Git refresh","Inspect saved files",self._Git),
                ("Git graph","Ctrl+Alt+G",lambda:self._Git_Tab("Graph")),
                ("Git actions","Browse commands",self._Git_Actions)]
        Rows.extend(("Git "+Label,Description,lambda A=Action:_Run(A)) for Label,Description,Action in self._Repository_Actions())
        return Rows

    def _Git_Choose_Commit(self, Action):
        Repo = self._Repository
        def _Show(Result):
            Rows = [(Row["subject"],Row["commit"][:10]+" · "+Row["author"],lambda R=Row:Action(R)) for Row in Result[0]]
            self._Menu("Choose a commit",Rows or [("No commits yet","",None)])
        self._Git_Job(lambda:Repo.Graph(100),_Show)

    def _Git_Suggest(self):
        def _Insert(Command):
            from UI.X_Shell import Shells
            self._Start_Terminal(next(iter(Shells())))
            self._Active_Shell()._Shell.Write(Command)
        Commands = ("git status --short --branch","git log --oneline --graph --decorate --all","git diff","git diff --staged","git branch -vv","git remote")
        self._Menu("Insert in a new project terminal",[(Command,"Review and press Enter to run",lambda C=Command:_Insert(C)) for Command in Commands])

    def _Git_Initialize(self):
        if not self._Path:
            raise ValueError("Save a project first.")
        def _Check():
            if self._Git_State:
                raise ValueError("This project already belongs to a repository.")
            self._Confirm_Git(["init"],str(self._Directory()))
        self._Git(_Check,_Check)

    def _Git_Pick(self, Title, Arguments, Action, Description="Choose a name"):
        def _Show(Text):
            Choices = [Line for Line in Text.splitlines() if Line and not Line.endswith("/HEAD")]
            self._Menu(Title,[(Name,Description,lambda N=Name:Action(Require_Name(N))) for Name in Choices] or [("No choices available","",None)])
        self._Git_Read(Arguments,_Show)

    def _Git_Select(self, Title, Action, Kind="branch"):
        Arguments = {"branch":["branch","--format=%(refname:short)"],"remote":["remote"],"tag":["tag","--list"],
                     "tracking":["branch","-r","--format=%(refname:short)"],"all":["branch","-a","--format=%(refname:short)"]}
        self._Git_Pick(Title,Arguments[Kind],Action)

    def _Git_Named(self, Title, Prefix, Suffix=None):
        def _Submit(Text):
            Name = Require_Name(Text)
            self._Confirm_Git([*Prefix,Name,*(Suffix or [])],Title+" · "+Name)
        self._Ask(Title,"",_Submit)

    def _Git_Remote_URL(self, Name=None):
        from App.A_Repository import Require_Remote
        def _Address(Remote):
            def _Save(URL):
                self._Confirm_Git(["remote","set-url" if Name else "add",Require_Name(Remote),Require_Remote(URL)],"Configure "+Remote)
            self._Ask("Trusted remote URL","https://",_Save,"HTTPS only. Omit passwords and tokens.")
        if Name:
            _Address(Name)
        else:
            self._Ask("Add remote","origin",_Address)

    def _Git_Tag(self, Commit="HEAD", Annotated=False):
        if Annotated:
            def _Tag(Name):
                Tag = Require_Name(Name)
                self._Ask("Tag description","",lambda Message:self._Confirm_Git(["tag","-a",Tag,Commit,"-m",Message],"Create annotated tag "+Tag))
            self._Ask("Annotated tag","",_Tag)
        else:
            self._Git_Named("Create tag",["tag"],[Commit])

    def _Git_File_Picker(self, Mode):
        def _Show(Text):
            def _Choose(File):
                if Mode=="File history":
                    self._Git_Filter("All",File)
                else:
                    self._Git_Read(["blame","--date=short","--",File],lambda Data:self._Review(File,Data.splitlines()))
            self._Menu(Mode,[(File,"Tracked file",lambda F=File:_Choose(F)) for File in Text.split("\0") if File] or [("No tracked files","",None)])
        self._Git_Read(["ls-files","-z","--","."],_Show)

    def _Git_Stash(self, Name):
        def _Change(Verb):
            self._Confirm_Git(["stash",Verb,Name],Verb.title()+" "+Name)
        self._Menu(Name,[("Review patch","Stashed changes",lambda:self._Git_Read(["stash","show","--no-ext-diff","--no-textconv","-p",Name],lambda Text:self._Review(Name,Text.splitlines()))),
                         ("Apply","Retain stash",lambda:_Change("apply")),("Pop","Remove after successful apply",lambda:_Change("pop")),
                         ("Branch from stash","Switch and apply",lambda:self._Git_Named("Branch from stash",["stash","branch"],[Name])),
                         ("Drop","Permanently remove this entry",lambda:_Change("drop"))])

    def _Git_Danger(self, Arguments, Detail):
        def _Confirmed(Text):
            if Text!="CONFIRM":
                raise ValueError("Type CONFIRM to proceed.")
            self._Git_Write(Arguments)
        self._Ask("Type CONFIRM · "+Arguments[0],"",_Confirmed,Detail,"Run Git action")

    def _Git_Reset(self, Commit):
        Rows = [("Soft","Move HEAD, retain index and working files",lambda:self._Confirm_Git(["reset","--soft",Commit],"Move HEAD to "+Commit[:12])),
                ("Mixed","Move HEAD and unstage changes",lambda:self._Confirm_Git(["reset","--mixed",Commit],"Reset index to "+Commit[:12])),
                ("Hard","Replace tracked files in the repository",lambda:self._Git_Danger(["reset","--hard",Commit],"Lose tracked changes and move HEAD to "+Commit[:12]))]
        self._Menu("Reset current branch",Rows,"","Cards")

    def _Git_Commit_Menu(self, Row):
        Commit = Row["commit"]
        Short = Commit[:10]
        Repo = self._Repository
        File = self._Path.name
        def _Pin():
            self._Git_Base = Commit
            self._Git_Message = "Compare from "+Short+" · choose another commit"
            self._Output.Redraw()
        Rows = [("Changes","Files and commit message",lambda:self._Git_Details(Row)),
                ("Compare designs","This revision and the open project",lambda:self._Git_Job(
                    lambda:Repo.Revision(Commit,File),lambda Pair:self._Compare_Revision(*Pair,Short))),
                ("Select for comparison","Choose a second commit",_Pin),
                ("Copy commit hash",Commit,lambda:self._Git_Copy(Commit)),
                ("Copy message",Row["subject"],lambda:self._Git_Read(["show","-s","--format=%B",Commit],self._Git_Copy)),
                ("Create branch here",Short,lambda:self._Git_Named("Create branch",["branch"],[Commit])),
                ("Create tag here",Short,lambda:self._Git_Tag(Commit)),
                ("Annotated tag",Short,lambda:self._Git_Tag(Commit,True)),
                ("Switch detached",Short,lambda:self._Confirm_Git(["switch","--detach",Commit],"Detached HEAD at "+Short)),
                ("Cherry-pick",Short,lambda:self._Confirm_Git(["cherry-pick",Commit],"Apply "+Short+" to current branch")),
                ("Revert",Short,lambda:self._Confirm_Git(["revert","--no-edit",Commit],"Create inverse commit for "+Short)),
                ("Reset current branch",Short,lambda:self._Git_Reset(Commit))]
        if self._Git_Base:
            Rows.insert(0,("Compare commits",self._Git_Base[:10]+" → "+Short,lambda:self._Git_Details(Row,self._Git_Base)))
        Rows.append(("Copy commit link","GitHub, GitLab.com or Bitbucket Cloud HTTPS origin",lambda:self._Git_Commit_Link(Commit)))
        self._Menu(Short+"   /   "+Row["subject"][:48],Rows)

    def _Git_Commit_Link(self, Commit):
        from urllib.parse import urlsplit
        from App.A_Repository import Require_Remote
        def _Copy(Address):
            Base = Require_Remote(Address).rstrip("/").removesuffix(".git")
            Segment = {"github.com":"/commit/","gitlab.com":"/-/commit/","bitbucket.org":"/commits/"}.get(urlsplit(Base).hostname)
            if not Segment:
                raise ValueError("Choose a supported HTTPS origin.")
            self._Git_Copy(Base+Segment+Commit)
        self._Git_Read(["remote","get-url","origin"],_Copy)

    def _Git_Ignore(self):
        File = self._Directory()/".gitignore"
        if File.is_symlink():
            raise ValueError("Cannot edit a linked ignore file.")
        Data = File.read_bytes() if File.exists() else None
        def _Save(Text):
            if File.is_symlink() or (File.read_bytes() if File.exists() else None)!=Data:
                raise ValueError("File changed on disk. Open it again.")
            File.write_bytes(Text.encode("utf-8"))
            self._Git()
        self._Git_Text("Project .gitignore",(Data or b"").decode("utf-8"),"One pattern per line. Save changes to disk.","Save",_Save)

    def _Repository_Actions(self):
        Rows = [("Changes","Ctrl+Shift+G",lambda:self._Git_Tab("Changes")),
                ("Stashes","Review, apply, pop, drop or branch",lambda:self._Git_Tab("Stashes")),
                ("Output","Recent Git commands",lambda:self._Git_Tab("Output")),
                ("Commit staged changes","All staged files",self._Git_Commit),
                ("Commit all project changes","Stage this project, commit the whole index",lambda:self._Git_Commit("All")),
                ("Amend commit","Replace the tip with the staged changes",lambda:self._Git_Commit("Amend")),
                ("Commit and push","Commit the index and push to upstream",lambda:self._Git_Commit("Push")),
                ("Branches","Create or switch",self._Git_Branches),("History","Review or compare designs",self._Git_History),
                ("Remotes","View names, fetch or add origin",self._Remotes),
                ("New branch","Create and switch",lambda:self._Git_Named("Create and switch",["switch","-c"])),
                ("Add remote","Named HTTPS remote",self._Git_Remote_URL),
                ("Edit .gitignore","Project folder",self._Git_Ignore),
                ("Create tag","At HEAD",self._Git_Tag),("Annotated tag","At HEAD",lambda:self._Git_Tag(Annotated=True)),
                ("Reflog","Recent HEAD movements",lambda:self._Git_Read(["reflog","-100"],lambda Text:self._Review("HEAD reflog",Text.splitlines()))),
                ("Repository terminal","New shell at the Git root",lambda:self._Start_Terminal(Directory=Path(self._Git_State["root"]))),
                ("Insert terminal command","Start a project shell without submitting the command",self._Git_Suggest),
                ("Cherry-pick","Apply a single commit",lambda:self._Git_Choose_Commit(lambda Row:self._Confirm_Git(["cherry-pick",Row["commit"]],"Apply "+Row["commit"][:12]))),
                ("Revert commit","Create an inverse commit",lambda:self._Git_Choose_Commit(lambda Row:self._Confirm_Git(["revert","--no-edit",Row["commit"]],"Revert "+Row["commit"][:12]))),
                ("Reset current branch","Soft, mixed or hard",lambda:self._Git_Choose_Commit(lambda Row:self._Git_Reset(Row["commit"]))),
                ("Commit actions","Compare designs, compare commits, detach, branch or tag",lambda:self._Git_Choose_Commit(self._Git_Commit_Menu)),
                ("Copy status command","Paste in a terminal to run",lambda:self._Git_Copy("git status --short --branch")),
                ("Set remote URL","Change HTTPS address",lambda:self._Git_Select("Remote",self._Git_Remote_URL,"remote")),
                ("Rename branch","Local branch",lambda:self._Git_Select("Rename",lambda Name:self._Git_Named("Rename "+Name,["branch","-m",Name]))),
                ("Rename remote","Change name",lambda:self._Git_Select("Rename",lambda Name:self._Git_Named("Rename "+Name,["remote","rename",Name]),"remote")),
                ("Delete remote branch","Remove from server",lambda:self._Git_Select("Remote branch",self._Git_Delete_Remote,"tracking")),
                ("Force push with lease","Rewrite upstream only with lease",lambda:self._Git_Danger(["push","--force-with-lease","origin","HEAD"],"Rewrite origin HEAD branch if tracking information matches.")),
                ("Sync","Fast-forward then push",lambda:self._Confirm_Git(["pull","--ff-only"],"Pull then push to upstream",["push"]))]
        for Verb in ("apply","pop","drop","branch"):
            def _Choose(V=Verb):
                def _Show(Text):
                    def _Run(Name):
                        if V=="branch":
                            self._Git_Named("Branch from stash",["stash","branch"],[Name])
                        else:
                            self._Confirm_Git(["stash",V,Name],V.title()+" "+Name)
                    self._Menu("Stash "+V,[(Line.split("\t")[0],Line.partition("\t")[2],lambda N=Line.split("\t")[0]:_Run(N)) for Line in Text.splitlines()] or [("No stashes","",None)])
                self._Git_Read(["stash","list","--format=%gd%x09%gs"],_Show)
            Rows.append(("Stash "+Verb,"Choose a saved entry",_Choose))
        for Mode in ("File history","Blame"):
            Rows.append((Mode,"Choose a tracked file",lambda M=Mode:self._Git_File_Picker(M)))
        for Mode,Flag in [("all","--include-untracked"),("staged","--staged"),("tracked","")]:
            def _Save(Option=Flag):
                self._Ask("Stash message","",lambda Text:self._Confirm_Git(["stash","push",*([Option] if Option else []),"-m",Text],"Stash repository changes "+Option))
            Rows.append(("Stash "+Mode,"Repository scope",_Save))
        for Title,Kind,Prefix in [
                ("Switch branch","branch",["switch","--"]),("Track remote branch","tracking",["switch","--track"]),
                ("Set upstream","tracking",["branch","--set-upstream-to"]),
                ("Merge","all",["merge","--no-edit"]),("Merge without commit","all",["merge","--no-ff","--no-commit"]),
                ("Squash merge","all",["merge","--squash"]),("Delete merged branch","branch",["branch","-d"]),("Rebase","all",["rebase"]),
                ("Delete local tag","tag",["tag","-d"]),("Push tag","tag",["push","origin","tag"]),
                ("Remove remote","remote",["remote","remove"]),("Fetch remote","remote",["fetch","--"]),
                ("Publish branch","remote",["push","-u"]),("Push to remote","remote",["push"])]:
            def _Pick(T=Title,K=Kind,P=Prefix):
                self._Git_Select(T,lambda Name:self._Confirm_Git([*P,Name,*(["HEAD"] if T in ("Publish branch","Push to remote") else [])],T+" · "+Name),K)
            Rows.append((Title,"Choose "+("a local or tracking branch" if Kind=="all" else Kind),_Pick))
        for Title,Command,Hint in [
                ("Fetch","fetch","Contact configured remote"),("Fetch all and prune","fetch --all --prune","Remove stale tracking references"),
                ("Pull","pull --ff-only","Update working tree from upstream"),("Pull with rebase","pull --rebase","Replay local commits"),
                ("Push","push -u origin HEAD","Publish HEAD to origin and set upstream"),("Push all tags","push origin --tags","Publish tags to origin"),
                ("Stage all","add -A -- .","Saved project files only"),("Unstage all","reset -- .","Project index only"),
                ("Undo last commit","reset --soft HEAD~1","Keep changes staged"),("Unset upstream","branch --unset-upstream","Current branch"),
                ("Merge continue","merge --continue","After resolving conflicts"),("Merge abort","merge --abort","Discard merge progress"),
                ("Rebase continue","rebase --continue","After resolving conflicts"),("Rebase skip","rebase --skip","Skip current patch"),
                ("Rebase abort","rebase --abort","Discard rebase progress"),("Cherry-pick continue","cherry-pick --continue","After resolving conflicts"),
                ("Cherry-pick abort","cherry-pick --abort","Discard cherry-pick progress"),("Revert continue","revert --continue","After resolving conflicts"),
                ("Revert abort","revert --abort","Discard revert progress")]:
            Rows.append((Title,Hint,lambda C=Command,H=Hint:self._Confirm_Git(C.split(),H)))
        for Title,Flag in [("Review staged changes",["--cached"]),("Review working changes",["--","."])]:
            Rows.append((Title,"Saved files",lambda T=Title,F=Flag:self._Git_Read(["diff","--no-ext-diff","--no-textconv",*F],lambda Data:self._Review(T,Data.splitlines()))))
        return Rows

    def _Git_Delete_Remote(self, Name):
        Remote, Separator, Branch = Name.partition("/")
        if not Separator:
            raise ValueError("Choose a remote branch.")
        self._Git_Danger(["push",Require_Name(Remote),"--delete",Require_Name(Branch)],"Delete "+Name+" on the server.")
