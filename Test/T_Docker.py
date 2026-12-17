"""Check the disposable container and explicit opt-in before modifying test data."""

from pathlib import Path
import os
import sys

def _Windows_Container():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SYSTEM\CurrentControlSet\Control") as Control:
            return winreg.QueryValueEx(Control,"ContainerType")[0] in (1,2)
    except OSError:
        return False

def Require_Container(Flag):
    if sys.platform=="win32":
        Container = _Windows_Container()
        Roots = (Path("C:/studio"),Path("C:/pack"))
    else:
        Container = sys.platform=="linux" and Path("/.dockerenv").is_file()
        Roots = (Path("/studio"),Path("/final"),Path("/pack"))
    if not Container or os.environ.get(Flag)!="1" or Path.cwd() not in Roots or Path(__file__).resolve().parents[1]!=Path.cwd():
        raise RuntimeError(f"Use a disposable Docker test copy in studio or pack with {Flag}=1.")
    if not __debug__:
        raise RuntimeError("Enable Python assertions for verification.")
    (Path.cwd()/"Temp").mkdir(exist_ok=True)
