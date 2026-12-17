"""Public entry point for running a saved application from Python."""

from pathlib import Path
import sys

def Run(Project, Base="TK", Port=0, Browser=True):
    """Run a project folder or Main.py without consuming the calling program's arguments."""
    from Lib.L_Project import Read_Project
    from Lib.L_Runtime import Run as Start
    Backend = str(Base).upper()
    if Backend not in ("TK", "WB"):
        raise ValueError("Base must be TK or WB.")
    File = Path(Project).expanduser()
    Script = getattr(sys.modules.get("__main__"), "__file__", None)
    if Script and not File.is_absolute():
        File = Path(Script).resolve().parent / File
    File = File.resolve()
    if File.is_dir():
        File /= "Main.py"
    return Start(Read_Project(File), Backend, File.parent, Port=Port, Browser=Browser)
