"""Exercise the build worker only in a disposable Docker toolchain container."""

from pathlib import Path
import json
import os
from queue import Queue
from threading import Thread
import subprocess
import sys
import tempfile

Source_Root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Source_Root))
from App.A_Builder import Build_Files, Tool_Flags
from Lib.L_Preview import Export_Project
from Lib.L_Project import Create_Project, Create_Widget

def Exercise(Mode, Packager, Backends=("TK","WB"), Embed=True):
    from T_Docker import Require_Container
    Require_Container("GLUONIX_BUILD_SANDBOX")
    Document = Create_Project()
    Document["options"]["window"] = {"title":"Built app","version":"1.2.0","executable":"Meter","remember":True}
    Document["screens"][0]["nodes"] = [Create_Widget("Button","Run",20,20,120,35)]
    Document["scripts"] = [{"name":"Helper.py","code":"def Sum_Squares(Values):\n    Total = 0\n    for Index in range(len(Values)):\n        Total += Values[Index] * Values[Index]\n    return Total\n"}]
    Document["code"] = "def On_Start(Root):\n    assert Sum_Squares([2,3])==13\n    print('WORKING',flush=True)\n    Root.After(400,Root.Close)\n"
    Document["code"] = "from Gluonix import Run, Lib, UI\nassert Run is Lib.Run\n"+Document["code"]
    if sys.platform=="win32" and os.environ.get("GLUONIX_TEST_MTA")=="1":
        # Server Core lacks the taskbar COM object that Tk 9 tries to use on first map.
        Document["code"] = "import ctypes\nctypes.windll.ole32.CoInitializeEx(None,0)\n"+Document["code"]
    Temp = Source_Root/"Temp"
    with tempfile.TemporaryDirectory(dir=Temp) as Name:
        Work = Path(Name)
        Export_Project(Document,None,Temp,Work/"Project",Include_Runtime=Embed)
        Files = {Key:Mode for Key in Build_Files(Document,Embed)}
        if Mode=="PyCeler":
            Files = {Key:("PyCeler" if Key.startswith("Scripts/") else "Bytecode") for Key in Files}
        if Mode=="Packages":
            Packages = {"Runtime/UI/__init__.py","Runtime/Lib/__init__.py"}
            assert Packages.issubset(Files)
            Files = {Key:("Combined" if Key in Packages else "Source") for Key in Files}
        if Mode=="Mixed":
            Files = {Key:("Grouped" if Key.startswith("Scripts/") else "Bytecode" if Key=="main.py" else "Source") for Key in Files}
        Arguments = dict(files=Files,embed=Embed,analyze=Mode=="Analyze",clean=False,cache=str(Temp/"Cache"),
                         output=tempfile.mkdtemp(dir=Temp,prefix="Build-"),packager=Packager,run=False,console=True)
        (Work/"Profile.json").write_text(json.dumps(Arguments))
        Result = subprocess.run([sys.executable,"-IBu",str(Source_Root/"App/A_Build_Worker.py"),str(Work)],
                                 stdout=subprocess.PIPE,text=True,cwd=Work,creationflags=Tool_Flags(True))
        print(Result.stdout[-850:])
        Result.check_returncode()
        if Mode=="Analyze":
            assert "loop candidates" in Result.stdout
            return
        Folder = Path(Result.stdout.split("Build completed ")[-1].strip())
        if Packager=="Folder":
            assert (Folder/"Runtime").exists()==Embed
            assert ("Gluonix==" in (Folder/"requirements.txt").read_text())!=Embed
        Executable = Folder/("Meter.exe" if os.name=="nt" else "Meter")
        Command = [sys.executable,"-IBu",str(Folder/"Main.py")] if Packager=="Folder" else [str(Executable)]
        Verify_Launch(Command,Mode,Packager,Backends)

def _Verify_Web(Process):
    from T_Launches import Client
    Lines = Queue()
    def _Read():
        for Line in Process.stdout:
            Lines.put(Line)
        Lines.put(None)
    Thread(target=_Read,daemon=True).start()
    for Index in range(100):
        Line = Lines.get(timeout=45)
        if Line is None:
            break
        if Line.startswith("Listening at "):
            with Client(Line.split()[-1],Drain=True):
                Message = Lines.get(timeout=45)
                assert Message and "WORKING" in Message,Message
            return
    raise RuntimeError("No web server")

def Verify_Launch(Command, Mode, Packager, Backends):
    Environment = dict(os.environ,PYTHONPATH="",PYTHONUNBUFFERED="1")
    for Backend in Backends:
        Process = subprocess.Popen([*Command,"--base",Backend,"--no-browser"],cwd=Source_Root/"Temp",env=Environment,stdout=subprocess.PIPE,text=True)
        try:
            if Backend=="TK":
                Output = Process.communicate(timeout=45)[0]
                print(Output)
                assert "WORKING" in Output and not Process.returncode
            else:
                _Verify_Web(Process)
        finally:
            if os.name=="nt" and Process.poll() is None:
                # The PyInstaller bootloader starts a second process that holds the installed EXE open.
                subprocess.run(["taskkill","/PID",str(Process.pid),"/T","/F"],stdout=subprocess.DEVNULL,timeout=15)
            elif Process.poll() is None:
                Process.terminate()
            Process.wait(15)
            Process.stdout.close()
        print("PASS",Mode,Packager,Backend,flush=True)

if __name__=="__main__":
    Arguments = sys.argv[1:]
    Embed = "--pip" not in Arguments
    if not Embed:
        Arguments.remove("--pip")
    Backends = (Arguments.pop(),) if Arguments and Arguments[-1] in ("TK","WB") else ("TK","WB")
    if not Arguments:
        raise SystemExit("Usage: T_Build_Output.py MODE [PACKAGER] [TK|WB] [--pip]")
    Exercise(Arguments[0]," ".join(Arguments[1:]) or "Folder",Backends,Embed)
