"""Cython extension generation for the isolated build worker only."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import sysconfig
import time

def Native_Build(Tasks, Stage, Work, Profile, Progress=None):
    import Cython
    from Cython.Compiler import Options
    from Cython.Compiler.Main import CompilationOptions, compile as Translate, default_options
    from setuptools import Distribution
    from setuptools.command.build_ext import build_ext
    Build = build_ext(Distribution())
    Build.ensure_finalized()
    from setuptools._distutils.ccompiler import new_compiler
    from setuptools._distutils.sysconfig import customize_compiler
    Compiler = new_compiler()
    customize_compiler(Compiler)
    if hasattr(Compiler,"initialize"):
        Compiler.initialize()
    Includes = [sysconfig.get_path("include"),sysconfig.get_path("platinclude")]
    Libraries = list(Build.library_dirs or [])
    if os.name=="nt":
        Libraries.append(str(Path(sys.base_prefix)/"libs"))
    Suffix = ".pyd" if os.name=="nt" else ".so"
    def _Name(File, User):
        return File.relative_to(Stage/"Code" if User else Stage).as_posix()
    Groups = {}
    for Module,Source,Mode,Package,User in Tasks:
        if Mode=="Combined":
            Key = "Binary/Application"
        elif Mode=="Grouped":
            Key = "Binary/"+(Source.parent.name if User else "Runtime_"+Module.split(".")[0])
        else:
            Key = "Binary/"+Module.replace(".","/")
        Groups.setdefault(Key,[]).append((Module,Source,Package,User))
    def _Flags(*Names):
        if Compiler.compiler_type=="msvc":
            return [(Name,os.environ[Name]) for Name in Names if os.environ.get(Name)]
        return []
    def _Definitions(Package):
        # MSVC links our explicit PyInit_<package> exports. Cython's extra PyInit___init__ collides across packages.
        if Package and Compiler.compiler_type=="msvc":
            return [("CYTHON_NO_PYINIT_EXPORT","1")]
        return []
    def _Object(Module,Source,Package):
        Identity = [sys.version,sysconfig.get_platform(),platform.machine(),Cython.__version__,Compiler.compiler_type,
                    os.environ.get("CFLAGS",""),Module,"6"]
        Identity.extend(_Definitions(Package))
        Identity.extend(_Flags("CL","_CL_"))
        Hash = hashlib.sha256(json.dumps(Identity).encode()+Source.read_bytes()).hexdigest()
        return Path(Profile["cache"])/"Objects"/(Hash+(".obj" if os.name=="nt" else ".o"))
    def _Compile(Target,Stored,Package):
        Start = time.perf_counter()
        Objects = Compiler.compile([str(Target)],output_dir=str(Work/"Objects"),include_dirs=Includes,macros=_Definitions(Package),
                                   extra_postargs=["/O2"] if Compiler.compiler_type=="msvc" else ["-O1","-g0"])
        Stored.parent.mkdir(parents=True,exist_ok=True)
        Partial = Stored.with_suffix("."+str(os.getpid())+".tmp")
        shutil.copyfile(Objects[0],Partial)
        Partial.replace(Stored)
        return str(Stored),time.perf_counter()-Start
    Index = {}
    for Key,Items in Groups.items():
        Output = Stage/(Key+Suffix)
        Output.parent.mkdir(parents=True,exist_ok=True)
        Identity = [sys.version,platform.platform(),Cython.__version__,Compiler.compiler_type,Key,"6"]
        Identity.extend(_Flags("LINK","_LINK_"))
        Digest = hashlib.sha256(json.dumps(Identity).encode())
        Symbols = set()
        Object_Paths = {}
        for Module,Source,Package,User in Items:
            Symbol = "PyInit_"+Module.split(".")[-1]
            if Symbol in Symbols:
                raise ValueError("Duplicate extension symbol in group "+Key+". Choose individual compilation.")
            Symbols.add(Symbol)
            Object_Paths[Module] = _Object(Module,Source,Package)
            # A change to an object's compilation settings must invalidate the linked binary too.
            Digest.update(Object_Paths[Module].name.encode())
            Index[Module] = [Output.relative_to(Stage).as_posix(),Package]
        Cached = Path(Profile["cache"])/(Digest.hexdigest()+Suffix)
        if not Profile["clean"] and Cached.is_file():
            shutil.copy2(Cached,Output)
            if Progress:
                for Module,Source,Package,User in Items:
                    Progress.Done(_Name(Source,User),True)
            print("Cache hit",Key)
            continue
        Objects = []
        Pending = []
        for Module,Source,Package,User in Items:
            Name = _Name(Source,User) if Progress else Module
            Stored = Object_Paths[Module]
            if not Profile["clean"] and Stored.is_file():
                Objects.append(str(Stored))
                if Progress:
                    Progress.Done(Name,True)
                continue
            if Progress:
                Progress.Stage("Translating with Cython",Name)
            print("Cython",Module,flush=True)
            # Script globals are supplied by the application loader before module execution.
            Options.error_on_unknown_names = False
            Target = Work/(Module+".c")
            Options_For_File = CompilationOptions(default_options,language_level=3,output_file=str(Target),
                  compiler_directives={"binding":True,"annotation_typing":False})
            Started = time.perf_counter()
            Result = Translate(str(Source),options=Options_For_File,full_module_name=Module)
            if Result.num_errors:
                raise ValueError("Cython rejected "+Module+". Choose Bytecode for this file.")
            Pending.append((Target,Stored,Name,time.perf_counter()-Started,Package))
        if Pending:
            with ThreadPoolExecutor(max_workers=max(1,min(len(Pending),int(Profile.get("workers",5)),os.cpu_count() or 1))) as Pool:
                Results = {Pool.submit(_Compile,Target,Stored,Package):(Name,Elapsed) for Target,Stored,Name,Elapsed,Package in Pending}
                if Progress:
                    Progress.Stage("Compiling",Pending[0][2] if len(Pending)==1 else Key)
                    # Report in completion order, but link in original module order.
                    for Job in as_completed(Results):
                        Name,Elapsed = Results[Job]
                        Progress.Done(Name,Seconds=Elapsed+Job.result()[1])
                        Progress.Stage("Compiling",Key)
                Objects.extend(Job.result()[0] for Job in Results)
        if Progress:
            Progress.Stage("Linking",Key)
        Compiler.link_shared_object(Objects,str(Output),export_symbols=sorted(Symbols),library_dirs=Libraries,
                                    build_temp=str(Work/"Objects"))
        Cached.parent.mkdir(parents=True,exist_ok=True)
        Temporary = Cached.with_suffix("."+str(os.getpid())+".tmp")
        shutil.copyfile(Output,Temporary)
        Temporary.replace(Cached)
    return Index

def Optimize(Source, Module, Stage, Work):
    import PyCeler
    Location = Work/"Optimized"/Module
    Location.mkdir(parents=True)
    Input = Location/(Module+".py")
    shutil.copyfile(Source,Input)
    Report = PyCeler.Compile(str(Input),str(Location/"Output"),Select=True)
    print("PyCeler",Module,str(Report)[:2000])
    Files = [File for File in (Location/"Output").rglob(Module+".*") if File.suffix in (".so",".pyd")]
    if len(Files)!=1:
        raise ValueError("Expected one PyCeler extension for "+Source.name)
    Destination = Stage/"Binary"/Files[0].name
    Destination.parent.mkdir(exist_ok=True)
    shutil.copyfile(Files[0],Destination)
    return Destination.relative_to(Stage).as_posix()
