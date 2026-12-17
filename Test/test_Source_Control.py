"""Exercise Git routing without changing repositories or authenticating."""

from pathlib import Path
from unittest.mock import Mock, patch
import os
import subprocess
import unittest

from App.A_Git import Git_Mixin
from App.A_Repository import Repository, Require_Remote, _Safe_Error, _Status
from UI.X_Shell import Session, Require_Shell

class Source_Control(unittest.TestCase):
    def test_Paths(self):
        Heading,Changes = _Status("## main...origin/main [ahead 2]\0 M A B.py\0?? 空\n白\0")
        self.assertIn("ahead 2",Heading)
        self.assertEqual(Changes,[(" M","A B.py"),("??","空\n白")])

    def test_No_Git(self):
        with patch("shutil.which",return_value=None):
            with self.assertRaises(FileNotFoundError):
                Repository(Path.cwd())

    def test_Login(self):
        Repo = Repository(Path.cwd(),"git")
        with patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,"","")) as Run:
            Repo.Login()
            self.assertEqual(Run.call_args.args[0][-4:],["credential-manager","github","login","--browser"])
            self.assertEqual(Run.call_args.kwargs["env"]["GCM_INTERACTIVE"],"always")
        with patch("shutil.which",return_value="gh"),patch("subprocess.run",return_value=subprocess.CompletedProcess([],1,"","")):
            self.assertIn("gh auth login",Repo.Check_Login())

    def test_Identity_And_Authentication(self):
        Repo = Repository(Path.cwd(),"git")
        for Account, Expected in [("", "signed out"),("example","account saved"),(None,"unverified")]:
            def _Reply(Arguments,Optional=False):
                return {"rev-parse":"/project" if Arguments[1]=="--show-toplevel" else "",
                        "status":"## main\0","config":"Example","remote":"https://github.com/example/test",
                        "credential-manager":Account}[Arguments[0]]
            with patch.object(Repo,"_Run",side_effect=_Reply):
                State = Repo.Inspect()
                self.assertTrue(State["identity"])
                self.assertIn(Expected,State["access"])

    def test_Remote(self):
        self.assertEqual(Require_Remote("https://example.org/team/project"),"https://example.org/team/project")
        for Address in ("--upload-pack","file:///tmp","https://user:token@example.org/a","https://example.org/a?token=x"):
            with self.assertRaises(ValueError):
                Require_Remote(Address)
        self.assertNotIn("secret",_Safe_Error("Unable to access https://user:secret@example.org/test"))
        self.assertIn("Sign in",_Safe_Error("Authentication failed"))

    def test_Commit_Confirmation(self):
        View = Git_Mixin()
        View._Git_Text = Mock()
        View._Git_Drafts = {}
        View._Path = Path("Main.py")
        View._Git_Write = Mock()
        View._Git_Commit()
        View._Git_Write.assert_not_called()
        Submit = View._Git_Text.call_args.args[4]
        with self.assertRaises(ValueError):
            Submit("  ")
        Submit("Review design")
        View._Git_Write.assert_called_once_with(["commit","-m","Review design"])

    def test_Remote_Confirmation(self):
        View = Git_Mixin()
        View._Close_Dialog = Mock()
        View._Command_List = Mock()
        View._Menu = Mock()
        View._Git_Write = Mock()
        View._Preferences = {}
        View._Repository = Mock()
        View._Git_Path = View._Path = Path("Main.py")
        View._Git_State = {"branch":"main"}
        View._History_Menu = Mock()
        View._Git_Actions()
        Rows = View._Command_List.call_args.args[1]
        for Name,Arguments in (("Fetch",["fetch"]),("Pull",["pull","--ff-only"]),("Push",["push","-u","origin","HEAD"])):
            View._Git_Write.reset_mock()
            next(Action for Label,Detail,Action in Rows if Label==Name)()
            View._Git_Write.assert_not_called()
            self.assertEqual(View._Menu.call_args.args[3],"Review")
            View._Menu.call_args.args[1][1][2]()
            View._Git_Write.assert_called_once_with(Arguments)

    def test_Alternate_Screen(self):
        import pyte
        from UI.X_Shell import _Screen_Type
        Screen = _Screen_Type(pyte.HistoryScreen)(40,10)
        Stream = pyte.Stream(Screen)
        Stream.feed("before\x1b[?1049hvisual")
        self.assertIn("visual",Screen.display[0])
        Stream.feed("\x1b[?1049l")
        self.assertEqual(Screen.display[0].strip(),"before")

    def test_Command_Prompt_Reflow(self):
        import pyte
        from UI.X_Shell import _Screen_Type
        Prompt = "C:\\studio\\Temp\\tmp437hfzma\\Projects\\Console>"
        for Width, Split in [(71,34),(39,19),(19,19)]:
            with self.subTest(Width=Width):
                Console = Session("Python")
                Console._Arguments = ["cmd.exe"]
                Console._Process = Mock()
                Screen = Console._Screen = _Screen_Type(pyte.HistoryScreen)(Width,8)
                Stream = pyte.Stream(Screen)
                Stream.feed("\x1b[7;1H"+Prompt)
                with patch.object(Console,"Running",return_value=True):
                    for Rows, Columns in [(8,Split),(28,Split),(8,Split),(8,max(Width,39))]:
                        Console.Resize(Rows,Columns)
                Stream.feed("\x1b[6;")
                Stream.feed(f"{len(Prompt)%Screen.columns+1}Hecho OK\r\nOK\r\n")
                self.assertEqual(Console.Lines()[6:8],["OK",""])
                self.assertEqual("".join(Console.Lines()[4:6]),Prompt+"echo OK")

    def test_No_Implicit_Shell(self):
        with self.assertRaises(ValueError):
            Require_Shell("Not an installed shell")
        with patch("subprocess.Popen") as Process:
            Console = Session("Python",Path.cwd())
            self.assertFalse(Console.Running())
            Process.assert_not_called()

    def test_Nested_Path_Arguments(self):
        Repo = Repository(Path.cwd(),"git")
        with patch.dict(os.environ,GIT_DIR="outside"),patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,"","")) as Run:
            Repo.Run("add","--","--file with spaces")
            self.assertNotIn("GIT_DIR",Run.call_args.kwargs["env"])
            self.assertIn("--literal-pathspecs",Run.call_args.args[0])
            self.assertEqual(Run.call_args.args[0][-3:],["add","--","--file with spaces"])
