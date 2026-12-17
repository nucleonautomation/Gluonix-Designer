"""Disposable Git integration. Run explicitly in an isolated Docker filesystem."""

import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from T_Docker import Require_Container
from App.A_Repository import Repository
from App.A_Git_Review import _Both, _Replace
from Lib.L_Project import Create_Project, Save_Project, Read_Project

def Require_Sandbox():
    Require_Container("GLUONIX_GIT_SANDBOX")
    os.environ.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_AUTHOR_NAME="Alex Rivera",
                      GIT_AUTHOR_EMAIL="alex@example.invalid",GIT_COMMITTER_NAME="Alex Rivera",GIT_COMMITTER_EMAIL="alex@example.invalid")

def Fixture(Folder):
    Require_Sandbox()
    Project = Folder/"Orbit"
    File = Project/"Main.py"
    Save_Project(Create_Project(True),File)
    Repo = Repository(Project)
    assert Repo.Inspect() is None
    Run = Repo.Run
    Run("init","-b","main")
    assert Repo.Inspect()["unborn"]
    assert Repo.Graph(100)==([],False)
    Run("config","--local","user.name","Alex Rivera")
    Run("config","--local","user.email","alex@example.invalid")
    Run("add","--",".")
    Run("commit","-m","Create the Orbit dashboard")
    Run("tag","v1.0")
    Run("switch","-c","feature/sidebar")
    Note = Project/"Workspace notes.txt"
    Note.write_text("Sidebar\n",encoding="utf-8")
    Run("add","--",Note.name)
    Run("commit","-m","Add workspace navigation")
    Run("switch","main")
    File.write_text(File.read_text()+"\n# Capture application events\n",encoding="utf-8",newline="\n")
    Run("commit","-am","Connect the dashboard actions")
    Run("merge","--no-ff","--no-edit","feature/sidebar")
    Run("switch","-c","theme")
    Document = Read_Project(File)
    Document["screens"][0]["nodes"][0]["props"]["Left"] += 1
    Save_Project(Document,File,True)
    Run("commit","-am","Align the primary button")
    Run("switch","main")
    Note.write_text("Sidebar\nToolbar\n",encoding="utf-8")
    Run("commit","-am","Document the toolbar layout")
    Run("merge","--no-ff","theme","-m","Merge the layout refinements")
    Run("tag","-a","v1.1","-m","Design review")
    Run("branch","release")
    Note.write_text("Draft\n",encoding="utf-8")
    Run("stash","push","-m","Try compact spacing")
    return File,Repo

def Verify(Folder):
    File,Repo = Fixture(Folder)
    Run = Repo.Run
    Rows,More = Repo.Graph(4)
    assert More and len(Rows)==4 and len(Rows[0]["parents"])==2
    All,More = Repo.Graph(100)
    assert Rows==All[:4] and not More
    assert Repo.Graph(100,"HEAD","Main.py")[0]
    for Row in All:
        Message,Changes,Parent = Repo.Details(Row["commit"])
        assert Message and Changes,(Row,Changes)
        assert Repo.Patch(Changes[0][-1],"Commit",Row["commit"],Parent)
    assert Repo.Details(All[0]["commit"],All[-1]["commit"])[1]
    assert Repo.Revision(All[-1]["commit"],File.name)[0]["title"]
    Root = File.parent
    Note = Root/"Workspace notes.txt"
    Run("stash","apply","stash@{0}")
    assert Note.read_text()=="Draft\n"
    Run("restore","--",Note.name)
    Run("stash","pop")
    Run("restore","--",Note.name)
    Name = "--東京 a.txt"
    (Root/Name).write_text("ü\n",encoding="utf-8")
    assert "ü" in Repo.Patch(Name,"Untracked")
    Run("add","--",Name)
    assert "ü" in Repo.Patch(Name,"Staged")
    Run("restore","--staged","--",Name)
    try:
        Repo.Update(Root,[["switch","theme"]],True)
        raise AssertionError("dirty tree switched")
    except ValueError:
        pass
    Run("add","--",Name)
    Run("commit","-m","Unicode\n\nBody")
    Run("switch","-c","incoming")
    Note.write_text("Incoming\n",encoding="utf-8")
    Run("commit","-am","Incoming")
    Run("switch","main")
    Note.write_text("Current\n",encoding="utf-8")
    Run("commit","-am","Current")
    try:
        Run("merge","--no-edit","incoming")
        raise AssertionError("expected conflict")
    except ValueError:
        pass
    Data,Sides,Text = Repo.Conflict(Note.name)
    assert Sides==["Current\n","Incoming\n"]
    _Replace(Note,Data,_Both(Text).encode())
    Run("add","--",Note.name)
    Run("merge","--continue")
    assert Note.read_text()=="Current\nIncoming\n"
    Origin = Folder/"Origin.git"
    Run("init","--bare","-b","main",str(Origin))
    Run("remote","add","origin",str(Origin))
    Run("push","-u","origin","HEAD")
    Run("push","origin","--tags")
    Run("clone",str(Origin),str(Folder/"Peer"))
    Peer = Repository(Folder/"Peer")
    (Folder/"Peer"/"peer.txt").write_text("Peer\n",encoding="utf-8")
    Peer.Run("add","--",".")
    Peer.Run("commit","-m","Peer change")
    Peer.Run("push")
    Run("fetch","--all","--prune")
    assert "behind 1" in Repo.Inspect()["branch"]
    Repo.Update(Root,[["pull","--ff-only"]],True)
    assert (Root/"peer.txt").exists()
    Run("switch","-c","check")
    Run("commit","--allow-empty","-m","Temporary")
    Run("reset","--soft","HEAD~1")
    Run("switch","main")
    Run("branch","-d","check")
    Run("switch","-c","pick")
    Extra = Root/"extra.txt"
    Extra.write_text("Pick",encoding="utf-8")
    Run("add","--",Extra.name)
    Run("commit","-m","Pick")
    Tip = Run("rev-parse","HEAD").strip()
    Run("switch","main")
    Run("cherry-pick",Tip)
    assert Extra.exists()
    Run("revert","--no-edit","HEAD")
    assert not Extra.exists()
    Run("branch","-m","pick","old-pick")
    Run("branch","-D","old-pick")
    Run("switch","-c","replay")
    Run("commit","--allow-empty","-m","Replay")
    Run("switch","main")
    Run("commit","--allow-empty","-m","Base")
    Run("switch","replay")
    Run("rebase","main")
    Run("switch","main")
    Run("merge","--ff-only","replay")
    Run("push","-u","origin","HEAD")
    Run("fetch","--all","--prune")
    Run("remote","rename","origin","upstream")
    Run("remote","rename","upstream","origin")
    Run("tag","temporary")
    Run("tag","-d","temporary")
    Run("commit","--amend","--allow-empty","-m","Reword")
    Run("push","--force-with-lease","origin","HEAD")
    assert not Repo.Inspect()["files"]
    with patch("shutil.which",return_value=None):
        try:
            Repository(Root)
            raise AssertionError("Git missing fallback")
        except FileNotFoundError:
            pass
    print("PASS isolated graph, design review, changes, stash, conflict, tracking, cherry-pick, revert, rebase, lease, local bare remote, missing Git")

if __name__=="__main__":
    Require_Sandbox()
    with tempfile.TemporaryDirectory(dir="Temp") as Directory:
        Verify(Path(Directory).resolve())
