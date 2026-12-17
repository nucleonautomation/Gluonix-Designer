"""Entry points for the Gluonix Designer and project runtime."""

from pathlib import Path
import sys

_Package = Path(__file__).resolve().parent
_Installed = _Package / "_source"
# Setuptools maps App/Launcher to GluonixDesigner and the source tree to its _source child.
_Source = _Installed if (_Installed / "Designer.py").is_file() else _Package.parents[1]

def _Load_Source():
    # Keep the source layout private to the application instead of installing top-level UI, Lib and App.
    if not sys.path or sys.path[0] != str(_Source):
        sys.path.insert(0, str(_Source))

def Agent():
    _Load_Source()
    from App.A_MCP import Main as Start_Agent
    Start_Agent()

def Main():
    # A checkout uses its own working sources. Installed Designer shares the imported runtime.
    Library = sys.modules.get("Lib")
    if Library and _Source!=_Installed and Path(Library.__file__).resolve().parent != _Source / "Lib":
        import subprocess
        return subprocess.call([sys.executable, "-m", __name__, *sys.argv[1:]])
    _Load_Source()
    from Designer import Main as Start_Designer
    Start_Designer()

def __getattr__(Name):
    if Name in ("UI", "Lib", "Run", "Version"):
        import Gluonix
        return getattr(Gluonix, Name)
    raise AttributeError(Name)
