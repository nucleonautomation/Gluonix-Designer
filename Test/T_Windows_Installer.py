"""Test-only MSI around a single-file build. Run with python-msilib in Windows Docker."""

from pathlib import Path
import subprocess
import sys
import tempfile

from T_Docker import Require_Container

def _Create_Package(Package, Executable):
    import msilib
    from msilib import schema, sequence
    Database = msilib.init_database(str(Package),schema,"Meter fixture",msilib.gen_uuid(),"1.2.0","Gluonix test")
    msilib.add_tables(Database,sequence)
    Cabinet = msilib.CAB("Meter.cab")
    msilib.Feature(Database,"Meter","Meter","Test application",1).set_current()
    Directory = msilib.Directory(Database,Cabinet,None,str(Executable.parent),"TARGETDIR","SourceDir")
    Directory.add_file(Executable.name)
    Cabinet.commit(Database)

def Exercise(Executable, Backends):
    Require_Container("GLUONIX_BUILD_SANDBOX")
    from T_Build_Output import Verify_Launch
    Temp = Path.cwd()/"Temp"
    if sys.platform!="win32" or Executable.name!="Meter.exe" or not Executable.resolve().is_relative_to(Temp):
        raise ValueError("Provide the single-file Meter.exe under the Windows test copy's Temp folder.")
    with tempfile.TemporaryDirectory(dir=Temp) as Work:
        Package = Path(Work)/"Meter.msi"
        Target = Path(Work)/"Installed"
        Installed = Target/Executable.name
        _Create_Package(Package,Executable.resolve())
        def _Run(Action):
            Log = Temp/("Installer-"+Action+".log")
            Result = subprocess.run(["msiexec.exe","/"+Action,str(Package),"/qn","/norestart","/L*v",str(Log),
                                     "ALLUSERS=1","TARGETDIR="+str(Target)],timeout=180)
            if Result.returncode:
                print(Log.read_text(encoding="utf-16",errors="replace")[-2500:])
                Result.check_returncode()
        _Run("i")
        try:
            assert Installed.read_bytes()==Executable.read_bytes()
            Verify_Launch([str(Installed)],"Installed","MSI",Backends)
        finally:
            _Run("x")
        assert not Installed.exists()
        print("PASS silent MSI install, executable verification and uninstall")

if __name__=="__main__":
    Exercise(Path(sys.argv[1]),sys.argv[2:] or ("TK","WB"))
