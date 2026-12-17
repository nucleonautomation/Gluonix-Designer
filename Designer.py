"""Open Designer or run an application with --service."""

import argparse
import secrets
import sys
import tempfile
import traceback
from pathlib import Path

Source_Root = Path(__file__).resolve().parent

from App import Designer_Icon
import UI
from Lib.L_Preview import Temporary_Root, Workspace_Root
from Lib.L_Runtime import Start
from Lib.L_Source import Is_Source
from Lib.L_Version import Version

def _Manual_Files():
    # Only allow generated topics and their static assets on the Designer origin.
    Folder = Source_Root / "Help"
    Files = {}
    for Pattern, Type in (
        ("index.html", "text/html"),
        ("html/*.html", "text/html"),
        ("assets/Manual.js", "text/javascript"),
        ("assets/Search.js", "text/javascript"),
        ("assets/Manual.css", "text/css"),
        ("assets/images/*.png", "image/png"),
    ):
        for File in Folder.glob(Pattern):
            if File.is_file() and File.resolve() == File:
                Key = "/_designer_help/" + File.relative_to(Folder).as_posix()
                Files[Key] = (File, Type)
    return Files

def Launch(Backend="TK", Folder=None, File_Path=None, Port=0, Browser=True, On_Build=None):
    # Keep web file-dialog staging and other session scratch in the project.
    Temporary_Root.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(Temporary_Root)
    Folder = Folder or Workspace_Root / "Projects"
    Root = UI.GUI(
        Base=Backend,
        Title="Gluonix Designer",
        Icon=str(Designer_Icon),
        App_User_Model_ID="NucleonAutomation.Gluonix.Designer",
        Background="#E9EDF6",
        Error_Log=False,
        Width="100%" if Backend == "WB" else "90%",
        Height="100%" if Backend == "WB" else "88%",
        Min_Width=920,
        Min_Height=580,
        IP="127.0.0.1",
        HTTPS=False,
        Port=Port,
        Scroll=False,
        Use_Client_Area=True,
    )
    if Backend == "WB":
        Root._Manual_Files = _Manual_Files()
    from App.A_Workspace import Workspace
    def _Build():
        try:
            if Backend == "WB":
                # Track the browser viewport even when the initial size already fills it.
                Root.Maximize(Auto=False)
            Workspace_View = Workspace(Root, Backend, Folder, File_Path, Browser)
            if On_Build:
                On_Build(Workspace_View)
        except Exception:
            traceback.print_exc()
            raise
    Root.Page(_Build)
    Start(Root, Backend, Browser, "/" + secrets.token_urlsafe(20))

def Main():
    # Only an explicit first argument may switch from editing to executing project code.
    if sys.argv[1:2] == ["--service"]:
        from Lib.L_Runtime import Main as Run_Service
        del sys.argv[1]
        return Run_Service(Program=Path(sys.argv[0]).name + " --service")
    Parser = argparse.ArgumentParser(description="Open Gluonix Designer for desktop or web.",
                                     epilog="To run a project, use %(prog)s --service PROJECT [--base TK|WB].")
    Parser.add_argument("--version", action="version", version=f"Gluonix Designer {Version}")
    Backend = Parser.add_mutually_exclusive_group()
    Backend.add_argument("--base", choices=["TK", "WB"], type=str.upper, default="TK")
    Backend.add_argument("--web", dest="base", action="store_const", const="WB", help="Open Designer in the browser")
    Parser.add_argument("--port", type=int, default=0)
    Parser.add_argument("--no-browser", action="store_true")
    Parser.add_argument("--projects", type=Path, default=Workspace_Root / "Projects")
    Parser.add_argument("--size", help="Target screen size for 7.x import, e.g. 1280x720")
    Parser.add_argument("--reference", default="1920x1080", help="Original monitor size for percentage displays")
    Parser.add_argument("--convert", action="store_true", help="Convert 7.x and exit without opening Designer")
    Parser.add_argument("project", type=Path, nargs="?")
    Arguments = Parser.parse_args()
    if Arguments.project and Is_Source(Arguments.project) and Arguments.project.is_dir():
        Arguments.project /= "Main.py"
    if Arguments.convert or Arguments.size or (Arguments.project and Arguments.project.suffix.lower() not in (".gluonix", ".json") and not Is_Source(Arguments.project)):
        from Lib.L_Legacy import Convert_Legacy
        if not Arguments.project:
            Parser.error("Choose a 7.x design or runtime folder.")
        def _Dimensions(Value):
            Width, Height = Value.lower().split("x")
            return int(Width), int(Height)
        try:
            Arguments.project = Convert_Legacy(Arguments.project, Arguments.projects,
                _Dimensions(Arguments.size) if Arguments.size else None, _Dimensions(Arguments.reference))
        except Exception as Error:
            Parser.error(str(Error))
        if Arguments.convert:
            from Lib.L_Project import Read_Project
            print(Arguments.project)
            for Issue in Read_Project(Arguments.project)["migration"]["warnings"]:
                print(Issue)
            Parser.exit()
    Launch(
        Arguments.base,
        Arguments.projects.resolve(),
        Arguments.project.resolve() if Arguments.project else None,
        Arguments.port,
        not Arguments.no_browser,
    )

if __name__ == "__main__":
    Main()
