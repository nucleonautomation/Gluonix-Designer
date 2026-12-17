"""Explicit host commands for the project terminal, Python environments and local Git."""

import os
from pathlib import Path
from queue import Queue, Empty
import re
from App.A_Terminals import Terminals_Mixin
from App.A_Git import Git_Mixin
import subprocess
import sys
from threading import Thread

from Lib.L_Preview import Temporary_Root

class Processes_Mixin(Terminals_Mixin, Git_Mixin):
    def _Process_Commands(self):
        return [
            ("Terminal profiles","Shell, defaults and administrator options",self._Shell_Menu),
            ("Terminal sessions","Select, rename or stop",self._Session_Menu),
            ("Split terminal","Ctrl+Shift+5",lambda:self._Start_Terminal(Split=True)),
            ("Toggle bottom panel","Ctrl+J",lambda:self._Panel_Size("Toggle")),
            ("Preview input","Send a line to a running application",self._Preview_Input),
            ("Source Control","Git and local history",self._Git),
            ("New checkpoint","Name a local design and code revision",self._New_Checkpoint),
            ("Project terminal","Start a shell on this Designer host",self._Start_Terminal),
            ("Stop project terminal","End the shell",self._Stop_Terminal),
            ("Python environment","Select an interpreter or create a virtual environment",self._Environment),
            *self._Git_Commands(),
            ("Git sign in","Account help and commit identity",self._Git_Login),
        ]

    def _Directory(self):
        if not self._Path:
            raise ValueError("Save this project first.")
        return self._Path.parent.resolve()

    def _Interpreter(self):
        Key = str(self._Path.parent.resolve()) if self._Path else ""
        return self._Preferences.get("interpreters",{}).get(Key,sys.executable)

    def _Host_Process(self, Arguments, Finished=None):
        Directory = self._Directory()
        Environment = dict(os.environ,PYTHONIOENCODING="utf-8",PYTHONUNBUFFERED="1",GIT_TERMINAL_PROMPT="0")
        Environment["PATH"] = str(Path(self._Interpreter()).parent)+os.pathsep+Environment["PATH"]
        Process = subprocess.Popen(Arguments,cwd=Directory,env=Environment,stdout=subprocess.PIPE,
                         stdin=subprocess.DEVNULL,stderr=subprocess.STDOUT,
                         text=True,encoding="utf-8",errors="replace",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        Task = self._Activities.Start("Python environment","Creating environment" if "venv" in Arguments else "Listing packages")
        Output = Queue()
        def _Read():
            with Process.stdout:
                for Line in Process.stdout:
                    Output.put(Line.rstrip("\r\n"))
            Process.wait()
            Output.put(None)
        Thread(target=_Read,daemon=True).start()
        Lines = []
        def _Check():
            for Index in range(150):
                try:
                    Line = Output.get_nowait()
                except Empty:
                    break
                if Line is None:
                    Status = Process.returncode
                    Task.Finish(f"Exit code {Status}" if Status else None)
                    if Process.stdin:
                        Process.stdin.close()
                    if Finished and not Status and self._Path and self._Path.parent.resolve()==Directory:
                        self._Guard(lambda:Finished(Lines))
                    else:
                        self._Log("Process exited with code "+str(Status))
                    return
                Lines.append(Line)
                if not Finished:
                    self._Log(Line)
            if Finished and Process.poll() and Lines:
                self._Log(Lines[-1])
            self._Root.After(90,_Check)
        self._Root.After(80,_Check)
        return Process

    def _Environment(self, Section=None):
        Directory = self._Directory()
        Key = str(Directory)
        def _Select(Value):
            File = Path(Value.strip().strip('"')).expanduser()
            if not File.is_absolute() or not File.is_file():
                raise ValueError("Enter the absolute path to a Python executable.")
            self._Preferences.setdefault("interpreters",{})[Key] = str(File.absolute())
            self._Remember_Workspace()
            self._Close_Dialog()
            self._Refresh_Imports()
            self._Log("Preview interpreter   /   "+str(File))
        def _Create():
            self._Require_Tool_Host()
            import uuid
            Target = Temporary_Root/"Environments"/uuid.uuid4().hex
            Python = Target/("Scripts/python.exe" if os.name=="nt" else "bin/python")
            self._Log("Creating "+str(Target))
            self._Host_Process([sys.executable,"-I","-m","venv",str(Target)],lambda Lines:_Select(str(Python)))
        def _Package(Value):
            self._Require_Tool_Host()
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*(==[A-Za-z0-9_.+-]+)?",Value):
                raise ValueError("Use a package name or name==version.")
            self._Pip([Value],Python)
        Python = self._Interpreter()
        from App.A_Delivery import Sheet
        from App.A_Panel import Create_Entry, Pale, White, Ink, Muted, Violet
        def _Requirements():
            from Lib.L_Version import Version
            self._Pip(["Gluonix=="+Version],Python)
        def _Draw(View):
            View.Text(24,82,"Project Python",Ink,13,True)
            View.Button(542,102,134,34,"Use this path",lambda:_Select(Executable.Get()),Violet,White,True)
            View.Button(24,152,203,34,"Use Designer Python",lambda:_Select(sys.executable),Pale,Violet)
            View.Button(240,152,216,34,"Create virtual environment",_Create,Pale,Violet)
            View.Text(24,220,"Packages for the current interpreter",Ink,13,True)
            View.Text(24,245,Python,Muted,12,Limit=652)
            View.Button(542,267,134,34,"Review install",lambda:_Package(Package.Get()),Violet,White,True)
            View.Button(24,316,219,34,"Install Gluonix runtime",_Requirements,Pale,Violet)
            View.Button(256,316,211,34,"List installed packages",lambda:self._Host_Process([Python,"-I","-m","pip","list"]),Pale,Violet)
            View.Button(533,View._Canvas_Height-48,143,34,"Done",Section._Dismiss if Section else self._Close_Dialog,Pale,Tip="Done")
        View = Sheet(self,"Python environment",700,438,_Draw,Section=Section)
        Executable = Create_Entry(View,24,102,505,34,Python,"Trusted Python executable")
        Package = Create_Entry(View,24,267,505,34,"","Package or package==version")
        if Section:
            View._Pending = lambda:Executable.Get()!=Python or bool(Package.Get())
            Section.Bind_Escape((Executable,Package))
