"""Optional feature catalogue, package checks and platform-specific setup."""

import importlib.metadata as Metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import urllib.request

Groups = {
    "Native Scene":("PyOpenGL>=3.1","trimesh>=4","scipy>=1.11"),
    "Web Scene":("trimesh>=4","scipy>=1.11"),
    "PyInstaller":("pyinstaller>=6",),
    "cx_Freeze":("cx-Freeze>=7",),
    "Cython":("Cython>=3.1","setuptools>=77"),
    "PyCeler":("PyCeler>=0.5","Cython>=3.1","setuptools>=77"),
    "Bandit":("bandit>=1.8",),
    "Python language server":("basedpyright",),
    "Performance monitoring":("psutil",),
    "Python test tools":("pytest","pytest-xdist","coverage"),
}
Core = ("GluonixDesigner","Gluonix","Pillow","numpy","opencv-python","websockets","ruff","pyte",
        "pywinpty" if os.name=="nt" else "ptyprocess")

def Package_Name(Requirement):
    return Requirement.split(">")[0].split("=")[0]

def Require_Package(Value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:(?:==|>=)[A-Za-z0-9_.+-]+(?:,<\d+(?:\.\d+)*)?)?",Value):
        raise ValueError("Use a package name, name>=version or name==version.")
    return Value

def Installed(Package):
    try:
        return Metadata.version(Package_Name(Package))
    except Metadata.PackageNotFoundError:
        return ""

def Ready(Package):
    return Satisfies(Package,Installed(Package))

def Satisfies(Package, Current):
    if not Current:
        return False
    if "==" in Package:
        return Current==Package.split("==")[1]
    if ">=" not in Package:
        return True
    Lower,Separator,Upper = Package.split(">=")[1].partition(",<")
    def _Parts(Value):
        return (tuple(map(int,re.findall(r"\d+",Value)))+(0,0,0,0))[:4]
    return _Parts(Current)>=_Parts(Lower) and (not Separator or _Parts(Current)<_Parts(Upper))

def Check_Updates(Names):
    Results = {}
    for Name in Names:
        try:
            Link = "https://pypi.org/pypi/"+Require_Package(Name)+"/json"
            with urllib.request.urlopen(Link,timeout=6) as Response:
                Results[Name] = json.load(Response)["info"]["version"]
        except (OSError,KeyError,ValueError):
            Results[Name] = "Offline"
    return Results

def Newer(Current, Latest):
    if not all(re.fullmatch(r"\d+(?:\.\d+)*",Value) for Value in (Current,Latest)):
        return False
    return tuple(map(int,Latest.split(".")))>tuple(map(int,Current.split(".")))

def System_Tools():
    if sys.platform=="win32":
        Compiler = shutil.which("cl")
        Kits = Path(os.environ.get("ProgramFiles(x86)","C:/Program Files (x86)"))/"Windows Kits/10/Include"
        return [("MSVC C++ build tools","On PATH" if Compiler else "Check Visual Studio Installer",
                 "https://visualstudio.microsoft.com/visual-cpp-build-tools/"),
                ("Windows SDK","Detected" if Kits.is_dir() else "Check Desktop development with C++",
                 "https://developer.microsoft.com/windows/downloads/windows-sdk/")]
    if sys.platform=="darwin":
        return [("Apple command line tools","xcode-select --install","https://developer.apple.com/xcode/")]
    Release = Path("/etc/os-release")
    Distribution = Release.read_text() if Release.is_file() else ""
    Command = "sudo apt install build-essential python3-dev libgomp1"
    if "fedora" in Distribution or "rhel" in Distribution:
        Command = "sudo dnf install gcc gcc-c++ make python3-devel libgomp"
    elif "archlinux" in Distribution or "ID=arch" in Distribution:
        Command = "sudo pacman -S --needed base-devel python"
    elif "alpine" in Distribution:
        Command = "apk add build-base python3-dev libgomp"
    elif not ("debian" in Distribution or "ubuntu" in Distribution):
        Command = "Use your distribution's C compiler, Python development headers and OpenMP runtime."
    return [("System compiler and OpenMP",Command,None)]

def Diagnostic_Lines(Version):
    Lines = ["Gluonix Designer "+Version,platform.system()+" "+platform.release()+" "+platform.machine(),
             "Python "+platform.python_version(),"Python environment   "+("virtual" if sys.prefix!=sys.base_prefix else "system")]
    Lines.extend(Name+"   "+(Installed(Name) or "No distribution metadata") for Name in
                 dict.fromkeys([*Core,*(Package_Name(Value) for Values in Groups.values() for Value in Values)]))
    Lines.extend(Name+"   "+("On PATH" if shutil.which(Name) else "Not on PATH") for Name in ("git","gh","gcc","clang","cl","make"))
    return Lines
