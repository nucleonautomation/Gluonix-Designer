"""Optional per-user Mesa downloads and portable, offline graphics packs."""

import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
from urllib.request import urlopen
from zipfile import ZipFile

Versions = {"Windows": "26.3.1", "Linux": "26.1.6"}
Sizes = {"Windows": "67 MB", "Linux": "59 MB"}
Modes = ("Automatic", "Hardware", "Software")
_Lock = threading.RLock()
_Windows = "https://github.com/pal1000/mesa-dist-win/releases/download/26.3.1/mesa3d-26.3.1-release-msvc.7z"
_Conda = "https://conda.anaconda.org/conda-forge/linux-64/"
# Pin the packages independently of the download server. Never run deployment scripts.
_Packages = {
    "Windows": {
        "Mesa.7z": (_Windows, "64e84cf13d67dd354640bf443ed0445e6a83afd06a5729f0750b3744d633b3f1"),
        "Distribution.txt": ("https://raw.githubusercontent.com/pal1000/mesa-dist-win/26.3.1/LICENSE",
                             "9cd0121dc070f0ac65c1fc266bee74bdbbc22cea4210ae72ae0c1f076448d4cc"),
        "LLVM.txt": ("https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-23.1.6/llvm/LICENSE.TXT",
                     "8d85c1057d742e597985c7d4e6320b015a9139385cff4cbae06ffc0ebe89afee"),
    },
    "Linux": {
        "Mesa.conda": (_Conda+"mesa-llvmpipe-26.1.6-h8cca3c9_0.conda",
                       "042352f92f2cc2853d77fcee19750e0312d8a420c14ea209148ed13716aff206"),
        "LLVM.conda": (_Conda+"libllvm22-22.1.8-hf7376ad_1.conda",
                       "e9b5f301d6b001a9b8ce782157f56b75c92c4fbc9eba95dc6345c1139251d13b"),
        "SPIRV.conda": (_Conda+"spirv-tools-2026.4-h7148c6a_2.conda",
                        "e8791349946b2c98ffa5cc67cf1525931e066aef8a01800d6f7c151444a3f052"),
        "XML.conda": (_Conda+"libxml2-16-2.15.4-hbdfff7e_2.conda",
                      "0dbba1ec4b3fb306f20fd976dbefa2112ba5b36bbcebe720abecb03c1c9d1701"),
        "Iconv.conda": (_Conda+"libiconv-1.18-h3b78370_2.conda",
                        "c467851a7312765447155e071752d7bf9bf44d610a5687e32706f480aad2833f"),
        "libiconv-1.18.tar.gz": ("https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.18.tar.gz",
                                 "3b08f5f4f9b4eb82f151a7040bfd6fe6c6fb922efe4b1659c66ea933276965e8"),
    },
}
_License_Hashes = {"Windows":"ed1dec44c842c60fed0cf97bb57ad61ca0a72944439126928e5865d963d935a2",
                   "Linux":"d25ad9c9d6c85f3d2ab392fb578a7b606512b07bafb9ca96827573e1a1003b28"}
_Libraries = {
    "Windows": {
        "opengl32.dll": ("x64/opengl32.dll", "2ae2472a335b400bbc0d16b99981feacb3a7653eb4add6f694ac0e6d6351bbb3"),
        "libgallium_wgl.dll": ("x64/libgallium_wgl.dll", "8f6a0670aaf73604ea0ad8241af583a4ebc21d8a0c112102fafe2bf7695ef6c4"),
    },
    "Linux": {
        "libGLX_mesa.so.0": ("lib/libGLX_mesa.so.0.0.0", "14cb38b6ab63586e09a6a5719c09e0eda55fcedd8df6b9c76e3a15ec67a952db"),
        "libgbm.so.1": ("lib/libgbm.so.1.0.0", "200960ee3ff2514ef7360baf8cd89dd9dea53b9cc3e30ca24d00214884319c81"),
        "swrast_dri.so": ("lib/dri/libdril_dri.so", "7b8d5e2cf76c4c9614ea74a1d229ff63c75d823a16b097de9467753cfd5c46fe"),
        "libgallium-26.1.6.so": ("lib/libgallium-26.1.6.so", "fd0cd088b1c1021014af912bfa738745f269f9281050e81d106fa39960130f35"),
        "libLLVM.so.22.1": ("lib/libLLVM.so.22.1", "b7dd57d18ca6f07f18663865a4c95fc3420c854865e53ae9b4727c4ecdfc5b9d"),
        "libSPIRV-Tools.so": ("lib/libSPIRV-Tools.so", "eb02082ab5b42d7e921aaf5cc47b8eaeb7bf4ac5bf57deb9e26b040acfbe371d"),
        "libxml2.so.16": ("lib/libxml2.so.16.1.4", "091f601096693b30dfc9f7f669702e8c0068cbc9da79c48e4ff9ced40a33489d"),
        "libiconv.so.2": ("lib/libiconv.so.2.7.0", "ec9f94edf6d531397d6a53e5fd0a93747d683d64eafcb12e7a75546824152a3d"),
    },
}

def Host():
    System = platform.system()
    if sys.maxsize <= 2**32 or platform.machine().lower() not in ("amd64","x86_64"):
        return None
    if System == "Linux" and platform.libc_ver()[0] != "glibc":
        return None
    return System if System in Versions else None

def Directory():
    return Path(os.environ.get("GLUONIX_HOME") or Path.home()/"Gluonix").expanduser().resolve()/"Graphics"

def Preferences():
    try:
        Settings = json.loads((Directory()/"Settings.json").read_text(encoding="utf8"))
        return (Settings["mode"] if Settings["mode"] in Modes else "Automatic", Settings.get("skip") is True)
    except (OSError, ValueError, TypeError, KeyError):
        return "Automatic", False

def Configure(Mode, Skip=False):
    if Mode not in Modes:
        raise ValueError("Unknown graphics mode.")
    Folder = Directory()
    Folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Folder) as Work:
        File = Path(Work)/"Settings.json"
        File.write_text(json.dumps(dict(mode=Mode, skip=bool(Skip))), encoding="utf8")
        File.replace(Folder/File.name)

def Require_Targets(Targets):
    if not isinstance(Targets, (list, tuple)) or any(not isinstance(Target,str) or Target not in Versions for Target in Targets):
        raise ValueError("Choose Windows, Linux or both Mesa packs.")
    return tuple(dict.fromkeys(Targets))

def _Packages_For(Target):
    Release = "mesa-"+Versions[Target]
    Address = f"https://gitlab.freedesktop.org/mesa/mesa/-/archive/{Release}/mesa-{Release}.tar.gz?path=licenses"
    return {**_Packages[Target], "Licenses.tar.gz": (Address, _License_Hashes[Target])}

def _Matches(File, Digest):
    if File.is_symlink() or not File.is_file():
        return False
    Check = hashlib.sha256()
    with File.open("rb") as Input:
        for Block in iter(lambda: Input.read(1024*1024), b""):
            Check.update(Block)
    return Check.hexdigest() == Digest

def _Folder(Target):
    Require_Targets((Target,))
    return Directory()/(Target+"-x64-"+Versions[Target])

def Installed(Target):
    Folder = _Folder(Target)
    return all((Folder/Name).is_file() for Name in _Packages_For(Target))

def _Valid(Folder, Files):
    return Folder.resolve() == Folder and all(_Matches(Folder/Name, Details[1]) for Name, Details in Files.items())

def _Download(Address, Destination, Digest):
    with urlopen(Address, timeout=30) as Response, Destination.open("xb") as Output:
        if not Response.geturl().startswith("https://"):
            raise ValueError("Mesa requires an HTTPS download.")
        for Block in iter(lambda: Response.read(1024*512), b""):
            Output.write(Block)
            if Output.tell() > 80*1024*1024:
                raise ValueError("Unexpected Mesa download size.")
    if not _Matches(Destination, Digest):
        raise ValueError("Checksum mismatch for "+Destination.name)

def _Unpack_Linux(Folder, Destination):
    if sys.version_info >= (3,14):
        from compression import zstd
    else:
        try:
            from backports import zstd
        except ImportError as Error:
            raise RuntimeError("Install the exported requirements for backports.zstd support.") from Error
    Names = {Details[0]:Name for Name, Details in _Libraries["Linux"].items()}
    for File in _Packages["Linux"]:
        if not File.endswith(".conda"):
            continue
        Package = Folder/File
        with ZipFile(Package) as Archive:
            for Entry in Archive.namelist():
                if not Entry.endswith(".tar.zst"):
                    continue
                with Archive.open(Entry) as Stream, zstd.open(Stream, "rb") as Data, tarfile.open(fileobj=Data, mode="r|") as Bundle:
                    for Item in Bundle:
                        if not Item.isfile():
                            continue
                        Name = Names.get(Item.name)
                        if Item.name.startswith("info/licenses/"):
                            Name = Package.stem+"-License.txt"
                        if Name:
                            with Bundle.extractfile(Item) as Input, (Destination/Name).open("xb") as Output:
                                shutil.copyfileobj(Input, Output)

def _Unpack_Windows(Folder, Destination):
    # Use Windows' own libarchive for BCJ2. Extract only the two verified DLLs.
    Tool = Path(os.environ["SystemRoot"])/"System32/tar.exe"
    if not Tool.is_file():
        raise RuntimeError("Windows tar.exe is required to unpack Mesa.")
    with tempfile.TemporaryDirectory(dir=Destination) as Scratch:
        subprocess.run([str(Tool), "-xf", str(Folder/"Mesa.7z"), *[Pair[0] for Pair in _Libraries["Windows"].values()]],
                       cwd=Scratch, timeout=120, check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        for Name, (Source, Digest) in _Libraries["Windows"].items():
            (Path(Scratch)/Source).rename(Destination/Name)

def _Replace(Source, Destination):
    if Destination.resolve() != Destination:
        raise ValueError("Linked graphics destination.")
    Previous = Source.parent/"Previous"
    if Destination.exists():
        Destination.rename(Previous)
    try:
        Source.rename(Destination)
    except BaseException:
        if Previous.exists():
            Previous.rename(Destination)
        raise

def Install(Target, Bundle=None, Refresh=False, Progress=None):
    Folder = _Folder(Target)
    Files = _Packages_For(Target)
    with _Lock:
        if not Refresh and _Valid(Folder, Files) and (Folder/"Sources.txt").is_file():
            return Folder
        Folder.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=Folder.parent) as Work:
            Stage = Path(Work)/"Pack"
            Stage.mkdir()
            for Name, (Address, Digest) in Files.items():
                if Progress:
                    Progress(Target+" · "+Name)
                if Bundle is None:
                    _Download(Address, Stage/Name, Digest)
                else:
                    File = Path(Bundle)/Name
                    if not _Matches(File, Digest):
                        raise ValueError("Incomplete or damaged Mesa pack for "+Target)
                    shutil.copyfile(File, Stage/Name)
            if not _Valid(Stage, Files):
                raise ValueError("Mesa verification failed.")
            Notes = [f"Mesa {Versions[Target]} for {Target} x86-64", "Keep the licenses and original packages together.",
                     "Linux dependency notices are in info/licenses inside each conda package.", ""]
            Notes.extend(Name+"  "+Address+"  SHA256 "+Digest for Name,(Address,Digest) in Files.items())
            (Stage/"Sources.txt").write_text("\n".join(Notes)+"\n", encoding="utf8")
            _Replace(Stage, Folder)
    return Folder

def Prepare(Target, Bundle=None):
    # Never load a library directly from a project or an unverified cache.
    if not Target or Target != Host():
        raise ValueError("No compatible Mesa pack for this host.")
    with _Lock:
        Folder = _Folder(Target)
        Destination = Folder/"Driver"
        if _Valid(Destination, _Libraries[Target]):
            return Destination
        if Bundle and Path(Bundle).is_dir():
            Install(Target, Bundle)
        elif not _Valid(Folder, _Packages_For(Target)):
            raise ValueError("Mesa is missing or damaged. Download the pack again.")
        with tempfile.TemporaryDirectory(dir=Folder) as Work:
            Stage = Path(Work)/"Driver"
            Stage.mkdir()
            if Target == "Windows":
                _Unpack_Windows(Folder, Stage)
            else:
                _Unpack_Linux(Folder, Stage)
            if not _Valid(Stage, _Libraries[Target]):
                raise ValueError("Mesa driver verification failed.")
            _Replace(Stage, Destination)
        return Destination

def Bundle_Packs(Targets, Destination):
    with _Lock:
        for Target in Require_Targets(Targets):
            Folder = _Folder(Target)
            Files = _Packages_For(Target)
            if not _Valid(Folder, Files):
                raise ValueError("Download the "+Target+" Mesa pack before exporting.")
            Output = Destination/"Graphics"/Target
            Output.mkdir(parents=True)
            for Name in (*Files, "Sources.txt"):
                shutil.copyfile(Folder/Name, Output/Name)
            if not _Valid(Output, Files):
                raise ValueError("Exported Mesa pack verification failed.")

def Remove(Target):
    with _Lock:
        Folder = _Folder(Target)
        if Folder.exists():
            if Folder.resolve() != Folder:
                raise ValueError("Linked graphics folder.")
            # Leave unrelated files in place, including local additions from the user.
            Driver = Folder/"Driver"
            if Driver.is_dir() and Driver.resolve() == Driver:
                for Name in _Libraries[Target]:
                    (Driver/Name).unlink(missing_ok=True)
                for Name in _Packages[Target]:
                    (Driver/(Path(Name).stem+"-License.txt")).unlink(missing_ok=True)
                if not any(Driver.iterdir()):
                    Driver.rmdir()
            for Name in (*_Packages_For(Target), "Sources.txt"):
                (Folder/Name).unlink(missing_ok=True)
            if not any(Folder.iterdir()):
                Folder.rmdir()

def Probe(Folder=None):
    # A broken driver must not freeze or crash Designer. Probe the same Tk context in isolation.
    Code = ("import sys; sys.path[:0] = sys.argv[2:]; "
            "from UI.X_GL import Probe; Probe(sys.argv[1])")
    # Isolated mode excludes the working directory and PYTHONPATH. Keep pip --user dependencies available.
    import site
    Paths = [str(Path(__file__).resolve().parents[1])]
    if site.ENABLE_USER_SITE:
        Paths.append(site.getusersitepackages())
    try:
        Result = subprocess.run([sys.executable, "-IB", "-c", Code, str(Folder or ""), *Paths],
                                timeout=12, capture_output=True, encoding="utf8", errors="replace",
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired:
        raise RuntimeError("OpenGL did not respond within 12 seconds.") from None
    if Result.returncode or not Result.stdout.strip():
        Reason = (Result.stderr.strip() or "Could not create an OpenGL 3.3 context.").splitlines()[-1]
        raise RuntimeError(Reason)
    return Result.stdout.strip().splitlines()[-1]

def Resolve(Project=None, Mode=None):
    # Select once before PyOpenGL binds its functions. An explicit legacy override still works.
    Target = Host()
    Mode = Mode or Preferences()[0]
    Manual = os.environ.get("NATIVE_MESA") if sys.platform == "win32" else None
    Legacy = Path(sys.prefix)/"Graphics/Mesa"
    if not Manual and sys.platform == "win32" and all((Legacy/Name).is_file() for Name in _Libraries["Windows"]):
        Manual = str(Legacy)
    try:
        if Manual and Mode != "Hardware":
            return Path(Manual), Probe(Manual), None
        if Mode != "Software":
            try:
                Driver = Probe()
                if Mode == "Hardware" and any(Name in Driver.lower() for Name in ("llvmpipe","softpipe","swrast")):
                    raise RuntimeError("The system OpenGL driver is a software renderer.")
                return None, Driver, None
            except (OSError, RuntimeError) as Error:
                if Mode == "Hardware" or not Target:
                    raise
                Problem = str(Error)
        else:
            Problem = "Software rendering requires Mesa."
        Bundle = Path(Project)/"Graphics"/Target if Project and Target else None
        if not Target or not (Installed(Target) or Bundle and Bundle.is_dir()):
            return None, "", Problem
        Folder = Prepare(Target, Bundle)
        return Folder, Probe(Folder), None
    except Exception as Error:
        return None, "", str(Error)

def Offer(Choice):
    Mode, Skip = Preferences()
    return bool(Choice[2] and Host() and not Skip and Mode != "Hardware" and not os.environ.get("NATIVE_MESA"))

def Background(Root, Task, Finish):
    # Poll from the UI thread. Worker threads never touch Tk or a browser session.
    Results = []
    def _Run():
        try:
            Results.append((Task(), None))
        except Exception as Error:
            Results.append((None, str(Error)))
    def _Poll():
        if Results:
            Finish(*Results[0])
        else:
            Root.After(100, _Poll)
    threading.Thread(target=_Run, daemon=True).start()
    Root.After(100, _Poll)
