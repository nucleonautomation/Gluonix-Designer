"""Run with the path to a pip --target installation of the Gluonix runtime."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from T_Launches import Preview, Source_Root, _Verify
from Lib.L_Preview import Export_Project
from Lib.L_Project import Read_Project, Save_Project

Probe = """
import hashlib
import os
from Gluonix import Run, UI, Lib
assert Run is Lib.Run
assert Path.cwd() == Path(__file__).resolve().parent
assert hashlib.sha256(Path("Assets/Desk.png").read_bytes()).hexdigest() == os.environ["DESK_HASH"]
for Module in (UI, Lib):
    assert Path(Module.__file__).resolve().parents[1] == Path(os.environ["EXPECTED_RUNTIME"]), Module.__file__
"""

Direct_UI = """
import sys
from pathlib import Path
from Gluonix import UI
from Lib.L_Runtime import Start

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode, Width=400, Height=300, IP="127.0.0.1", Port=0, HTTPS=False)

def _Build():
    File = "Assets/Desk.png"
    assert Path(Root._Asset_Path(File)) == Path(__file__).parent / File
    Photo = UI.Image(Root, Left=20, Top=30, Width=150, Height=100, Path=File).Create()
    assert Photo._Image_Object is not None and not Root._Error, Root._Error
    print("Application ready (" + Mode + ")", flush=True)
Root.Page(_Build)
Start(Root, Mode, False)
"""

def _Check(Arguments, Mode, Working, Environment, Expected):
    Runner = Preview(False)
    try:
        Runner._Process = subprocess.Popen(
            [sys.executable, "-Bu", *Arguments], cwd=Working,
            env=dict(Environment, EXPECTED_RUNTIME=str(Expected)), stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        threading.Thread(target=Runner._Reader, args=(Runner._Process,), daemon=True).start()
        _Verify(Runner, Mode)
        print("PASS", Mode, Arguments, flush=True)
    finally:
        Runner.Dispose()

def _Exercise(Folder, Packages):
    Source = Source_Root / "Program/Photo_Studio"
    Working = Folder / "Other folder"
    (Working / "Assets").mkdir(parents=True)
    (Working / "Assets/Desk.png").write_bytes(b"Wrong image")
    Digest = hashlib.sha256((Source / "Assets/Desk.png").read_bytes()).hexdigest()
    Environment = dict(os.environ, PYTHONPATH=str(Packages), GLUONIX_HOME=str(Folder / "Home"), DESK_HASH=Digest)
    Installed = Packages / "Gluonix/Runtime"
    assert (Installed / "Lib/L_Runtime.py").is_file()
    Document = Read_Project(Source)
    Document["code"] += Probe
    Project = Folder / "Saved project/Main.py"
    Save_Project(Document, Project, Resources=Source)
    assert not (Project.parent / "Runtime").exists()
    Moved = Folder / "Moved apps"
    Moved.mkdir()
    with tempfile.TemporaryDirectory(dir=Folder) as Staging:
        for Name, Include in (("Bundled", True), ("Shared", False)):
            Export_Project(Document, Project, Folder, Path(Staging) / Name, Include_Runtime=Include)
            shutil.copytree(Path(Staging) / Name, Moved / Name)
    Bundled = Moved / "Bundled"
    Shared = Moved / "Shared"
    assert sorted(File.name for File in Bundled.glob("*.py")) == ["Main.py"]
    assert not (Bundled / "Runtime/Gluonix").exists()
    assert (Bundled / "Runtime/Gluonix.py").is_file()
    assert not (Shared / "Runtime").exists()
    Script = Moved / "Caller.py"
    Script.write_text('from Gluonix import Run, Lib\nimport sys\n(Run if sys.argv[1]=="TK" else Lib.Run)("Shared", Base=sys.argv[1], Browser=False)\n', encoding="utf-8")
    Direct = Moved / "Direct.py"
    Direct.write_text(Direct_UI, encoding="utf-8")
    shutil.copytree(Source / "Assets", Moved / "Assets")
    for Mode in ("TK", "WB"):
        _Check([Direct, Mode], Mode, Working, Environment, Installed)
        Options = ["--base", Mode, "--no-browser"]
        _Check([Source_Root / "Designer.py", "--service", Project, *Options], Mode, Working, Environment, Source_Root)
        _Check([Project, *Options], Mode, Working, Environment, Source_Root)
        _Check([Bundled / "Main.py", *Options], Mode, Working, Environment, Bundled / "Runtime")
        _Check([Shared / "Main.py", *Options], Mode, Working, Environment, Installed)
        _Check(["-m", "Gluonix", Shared, *Options], Mode, Working, Environment, Installed)
        _Check([Script, Mode], Mode, Working, Environment, Installed)
    Missing = subprocess.run([sys.executable, "-IBS", Shared / "Main.py"], cwd=Working, capture_output=True, text=True, timeout=15)
    assert Missing.returncode and "pip install Gluonix==" in Missing.stderr, Missing.stderr
    (Shared / "Runtime").mkdir()
    Broken = subprocess.run([sys.executable, "-B", Shared / "Main.py"], cwd=Working, env=Environment, capture_output=True, text=True, timeout=15)
    assert Broken.returncode and "Missing Runtime/Lib" in Broken.stderr, Broken.stderr
    print("PASS missing package and incomplete local runtime")

if __name__ == "__main__":
    Temporary = Source_Root / "Temp"
    Temporary.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Temporary) as Work:
        _Exercise(Path(Work), Path(sys.argv[1]).resolve())
