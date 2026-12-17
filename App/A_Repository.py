"""Git command boundary. No repository discovery or network activity on import."""

from collections import deque
from threading import Lock
from time import monotonic
from App.A_Git_History import History_Mixin
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit
import zipfile

from Lib.L_Preview import Temporary_Root
from Lib.L_Project import Read_Project

def Require_Remote(Value):
    Address = Value.strip()
    Parsed = urlsplit(Address)
    if Parsed.scheme!="https" or not Parsed.hostname or Parsed.username is not None or Parsed.query or Parsed.fragment or any(Letter.isspace() for Letter in Address):
        raise ValueError("Use an HTTPS repository URL without credentials, query or fragment.")
    return Address

def _Safe_Error(Text):
    if re.search(r"authentication|permission denied|could not read username|403|401|repository not found|could not read password|terminal prompts disabled",Text,re.I):
        return "Remote access failed. Check the URL, permissions and Sign in options."
    return _Redact(Text.strip())[:500] or "Git failed. Review the repository in a terminal."

def _Status(Text):
    Parts = Text.split("\0")
    Heading = Parts.pop(0).removeprefix("## ")
    Files = [(Line[:2],Line[3:]) for Line in Parts if len(Line)>3]
    return Heading,Files

_Locks = {}

def _Redact(Text):
    Text = re.sub(r"(?i)(?:https?|ssh)://\S+|(?:gh[pousr]_|github_pat_|glpat-)\S+", "[hidden]", Text)
    return re.sub(r"(?i)(?:authorization|password|token|secret|bearer)\b.*", "[hidden]", Text)

class Repository(History_Mixin):
    def __init__(self, Folder, Executable=None):
        self._Folder = Path(Folder).resolve()
        self._Output = deque(maxlen=160)
        self._Git = Executable or shutil.which("git")
        if not self._Git:
            raise FileNotFoundError("Git is not installed on this host.")

    def _Run(self, Arguments, Optional=False, Login=False, Program=None):
        Environment = dict(os.environ,GIT_EDITOR="true",GIT_TERMINAL_PROMPT="0",GCM_INTERACTIVE="always" if Login else "never",GH_PROMPT_DISABLED="1")
        for Key in ("GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE","GIT_COMMON_DIR","GIT_OBJECT_DIRECTORY","GIT_ASKPASS","SSH_ASKPASS"):
            Environment.pop(Key,None)
        Prefix = [Program] if Program else [self._Git,"--no-optional-locks","--no-pager","--literal-pathspecs","-c","core.fsmonitor=false"]
        Start = monotonic()
        try:
            Result = subprocess.run([*Prefix,*Arguments],cwd=self._Folder,env=Environment,
                stdin=subprocess.DEVNULL,capture_output=True,encoding="utf-8",errors="replace",
                timeout=180 if Login or Arguments[0] in ("clone","fetch","push","pull") else 30,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except subprocess.TimeoutExpired:
            raise ValueError("Git timed out. Check repository status before retrying.") from None
        if not Optional and not Program and not Login:
            # Exclude payloads, commit messages, file contents and account information.
            End = Arguments.index("--") if "--" in Arguments else len(Arguments)
            Flags = [Item for Item in Arguments[1:End] if re.fullmatch(r"--?[a-zA-Z-]+",Item)]
            Command = " ".join(["git",Arguments[0],*Flags]) if Arguments[0] not in ("commit","config","stash","tag") else "git "+Arguments[0]
            Summary = _Safe_Error(Result.stderr) if Result.returncode else ""
            if not Result.returncode and Arguments[0] in ("switch","fetch","merge","rebase","pull","push","restore","reset","add","commit","cherry-pick","revert","init","clone"):
                Summary = _Redact((Result.stdout+" "+Result.stderr).strip())[:380]
            self._Output.appendleft((_Redact(Command),Result.returncode,round((monotonic()-Start)*1000),Summary))
        if Result.returncode:
            if Optional:
                return None
            if Login:
                raise ValueError("Sign-in cancelled or failed. Use Sign in for instructions.")
            raise ValueError(_Safe_Error(Result.stderr))
        return Result.stdout

    def Run(self, *Arguments):
        return self._Run(Arguments)

    def Snapshot(self):
        Status = self._Run(["status","--porcelain","--branch","-z","--untracked-files=all","--","."],True)
        return Status,self._Run(["show-ref","--head"],True)

    def Inspect(self):
        Root = self._Run(["rev-parse","--show-toplevel"],True)
        if not Root:
            if any((Folder/".git").exists() for Folder in (self._Folder,*self._Folder.parents)):
                raise ValueError("Git could not open the existing repository. Check ownership and access.")
            return None
        Branch,Files = _Status(self.Run("status","--porcelain=v1","-z","--branch","--no-renames","--untracked-files=all","--","."))
        # Porcelain paths are relative to the repository root, while actions run in the project.
        Prefix = self.Run("rev-parse","--show-prefix").rstrip("\n")
        Files = [(State,Name.removeprefix(Prefix)) for State,Name in Files if Name.startswith(Prefix)]
        Identity = all((self._Run(["config","--get","user."+Key],True) or "").strip() for Key in ("name","email"))
        Remote = (self._Run(["remote","get-url","origin"],True) or "").strip()
        Access = "No origin" if not Remote else "Authentication unverified"
        if Remote.lower().startswith("https://github.com/"):
            Accounts = self._Run(["credential-manager","github","list","--no-ui"],True)
            if Accounts is not None:
                Access = "GitHub account saved in GCM" if Accounts.strip() else "GitHub signed out in GCM • Sign in"
        return dict(branch=Branch,files=Files,identity=Identity,access=Access,root=Root.strip(),
                    unborn=self._Run(["rev-parse","--verify","HEAD"],True) is None)

    def Update(self, Root, Commands, Clean=False):
        Lock_File = _Locks.setdefault(Path(Root).resolve(),Lock())
        if not Lock_File.acquire(False):
            raise ValueError("Another Designer session is changing this repository.")
        try:
            if Commands[0][0]!="init":
                Current = self.Run("rev-parse","--show-toplevel").strip()
                if Path(Current).resolve()!=Path(Root).resolve():
                    raise ValueError("Repository changed. Refresh Source Control.")
            if Clean and self.Run("status","--porcelain","-z","--untracked-files=normal"):
                raise ValueError("Commit or stash all repository changes first.")
            for Arguments in Commands:
                self.Run(*Arguments)
        finally:
            Lock_File.release()

    def Login(self):
        self._Run(["credential-manager","github","login","--browser"],Login=True)
        return "Complete. Refresh to see the saved account."

    def Check_Login(self):
        Program = shutil.which("gh")
        if not Program:
            return "GitHub CLI unavailable. Use Git Credential Manager or your provider's sign-in instructions."
        Result = self._Run(["auth","status","--hostname","github.com"],True,Program=Program)
        return "GitHub CLI authenticated" if Result is not None else "GitHub CLI sign-in unverified. Check your connection or run gh auth login --web."

    def Revision(self, Commit, Filename):
        if not re.fullmatch("[a-f0-9]{40,64}",Commit):
            raise ValueError("Choose a commit from history.")
        Temporary_Root.mkdir(parents=True,exist_ok=True)
        Work = Path(tempfile.mkdtemp(dir=Temporary_Root,prefix="Git_Review_"))
        Archive = Work/"Revision.zip"
        self.Run("archive","--format=zip","--output="+str(Archive),Commit,"--",".")
        Folder = Work/"Project"
        try:
            with zipfile.ZipFile(Archive) as Source:
                if sum(Item.file_size for Item in Source.infolist())>128*1024*1024:
                    raise ValueError("Review this large revision in a separate checkout.")
                for Item in Source.infolist():
                    if Item.is_dir() or (Item.external_attr>>28)==10:
                        continue
                    Target = Folder/Item.filename
                    if not Target.resolve().is_relative_to(Folder.resolve()) or ":" in Item.filename or "\\" in Item.filename:
                        raise ValueError("Invalid revision path.")
                    Target.parent.mkdir(parents=True,exist_ok=True)
                    with Source.open(Item) as Input, Target.open("xb") as Output:
                        shutil.copyfileobj(Input,Output)
            return Read_Project(Folder/Filename),Folder
        finally:
            Archive.unlink(missing_ok=True)
