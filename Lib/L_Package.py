"""Public imports for the Gluonix package and its embedded copy."""

from pathlib import Path
import sys

# Keep the runtime's private source off the global package search path once loaded.
_Folder = Path(__file__).resolve().parent
_Source = _Folder / "Runtime" if __package__ == "Gluonix" else _Folder.parent if __package__ == "Lib" else _Folder
sys.path.insert(0, str(_Source))
try:
    import Lib
    import UI
    from Lib import Run
    from Lib.L_Version import Version
finally:
    sys.path.pop(0)

__all__ = ["Run", "UI", "Lib", "Version"]
__version__ = Version

def Main(Default=None):
    """Command-line entry point for python -m Gluonix and generated launchers."""
    from Lib.L_Runtime import Main as Start
    Start(Default)
