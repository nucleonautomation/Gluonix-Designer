"""An independent pseudo-terminal and its screen. No process starts on import."""

import codecs
import os
from pathlib import Path
from queue import Empty, Full, Queue
import shutil
import sys
from threading import Event, Thread

def Shells():
    Installed = {}
    def _Offer(Title, Candidate):
        if Candidate:
            File = Path(Candidate)
            if File.is_absolute() and File.is_file() and os.access(File, os.X_OK):
                Installed[Title] = str(File)
    if os.name != "nt":
        _Offer("Bash", "/bin/bash")
        _Offer("Shell", "/bin/sh")
    else:
        Directory = Path(os.environ["SystemRoot"]) / "System32"
        _Offer("Command Prompt", Directory/"cmd.exe")
        _Offer("Windows PowerShell", Directory/"WindowsPowerShell/v1.0/powershell.exe")
        _Offer("WSL", Directory/"wsl.exe")
        Git = shutil.which("git")
        if Git:
            _Offer("Git Bash", Path(Git).parents[1]/"bin/bash.exe" if Path(Git).is_absolute() else None)
    _Offer("PowerShell 7", shutil.which("pwsh"))
    _Offer("Python", sys.executable)
    return Installed

def Require_Shell(Name):
    Requested = os.fsdecode(Name)
    Installed = Shells()
    Aliases = {"cmd":"Command Prompt", "powershell":"Windows PowerShell", "pwsh":"PowerShell 7"}
    Choice = Aliases.get(Requested.casefold(), Requested)
    if not Choice:
        Choice = next(iter(Installed), "")
    Executable = Path(Installed.get(Choice, Choice))
    if not Executable.is_absolute() or not Executable.is_file() or not os.access(Executable, os.X_OK):
        raise ValueError("Choose an installed shell or an absolute executable path.")
    Arguments = [str(Executable)]
    if Executable.name.casefold() == "cmd.exe":
        Arguments.append("/D")
    return Arguments

def _Screen_Type(History_Screen):
    class Screen(History_Screen):
        _Primary = None
        _Resized_Prompt = None

        def _Remember_Prompt(self, Columns):
            if self._Primary is not None or self._Resized_Prompt or Columns == self.columns:
                return
            End, Column = self.cursor.y, self.cursor.x
            if not Column or self.buffer[End][Column-1].data != ">":
                return
            # Save wrapped prompt rows before pyte discards their right edges.
            Start = End
            while Start and self.buffer[Start-1][self.columns-1].data != " ":
                Start -= 1
            Cells = [self.buffer[Index][Offset] for Index in range(Start,End+1)
                     for Offset in range(Column if Index == End else self.columns)]
            self._Resized_Prompt = End-Start+1, Cells

        def before_event(self, event):
            if event not in ("cursor_position", "set_margins"):
                self._Resized_Prompt = None
            super().before_event(event)

        def cursor_position(self, line=None, column=None):
            # ConPTY may silently move a prompt when a split is closed. Its next
            # absolute cursor position tells us where the command will be echoed.
            Prompt, self._Resized_Prompt = self._Resized_Prompt, None
            if Prompt and line and 1 <= line <= self.lines:
                Count, Cells = Prompt
                if column == len(Cells)%self.columns+1:
                    for Index in range(max(0,self.cursor.y+1-Count),self.cursor.y+1):
                        self.buffer[Index].clear()
                        self.dirty.add(Index)
                    Start = line-1-len(Cells)//self.columns
                    for Offset in range(0,len(Cells),self.columns):
                        Index = Start+Offset//self.columns
                        if Index >= 0:
                            self.buffer[Index].clear()
                            self.buffer[Index].update(enumerate(Cells[Offset:Offset+self.columns]))
                            self.dirty.add(Index)
            super().cursor_position(line, column)

        def set_mode(self, *modes, **kwargs):
            # Full-screen programs can use a temporary screen without losing scrollback.
            if kwargs.get("private") and set(modes).intersection((47,1047,1049)) and self._Primary is None:
                Primary = vars(self).copy()
                self.__init__(self.columns,self.lines,history=1)
                self._Primary = Primary
            super().set_mode(*modes,**kwargs)

        def reset_mode(self, *modes, **kwargs):
            if kwargs.get("private") and set(modes).intersection((47,1047,1049)) and self._Primary is not None:
                Rows, Columns = self.lines,self.columns
                vars(self).update(self._Primary)
                self._Primary = None
                self.resize(lines=Rows,columns=Columns)
            super().reset_mode(*modes,**kwargs)
    return Screen

class Session:
    def __init__(self, Shell="", Directory=None, Scrollback=10000, Environment=None):
        self._Arguments = Require_Shell(Shell)
        self._Directory = Path(Directory or Path.cwd()).resolve(strict=True)
        self._Limit = int(Scrollback)
        if not 1 <= self._Limit <= 100000 or not self._Directory.is_dir():
            raise ValueError("Choose a directory and a scrollback of 1 to 100000 lines.")
        self._Environment = dict(os.environ if Environment is None else Environment)
        self._Process = self._Screen = None
        self._Revision = 0
        self._Error = ""

    def _Process_Options(self, Rows, Columns):
        if any(type(Size) is not int or Size < 1 or Size > 65535 for Size in (Rows, Columns)):
            raise ValueError("Invalid terminal dimensions")
        Variables = dict(self._Environment, TERM="xterm-256color")
        if Path(self._Arguments[0]).name.casefold() == "powershell.exe":
            # The inbox Windows shell must build its own module search path.
            Variables = {Name:Value for Name, Value in Variables.items() if Name.upper() != "PSMODULEPATH"}
        return dict(cwd=str(self._Directory), env=Variables, dimensions=(Rows, Columns))

    def Start(self, Rows=24, Columns=80):
        if self.Running():
            return
        Options = self._Process_Options(Rows, Columns)
        try:
            from pyte import HistoryScreen, Stream
            if os.name == "nt":
                from winpty import PtyProcess as Terminal
            else:
                from ptyprocess import PtyProcessUnicode as Terminal
        except ImportError as Error:
            raise RuntimeError(f"Install the terminal dependencies from requirements.txt. {Error}") from Error
        self.Stop()
        Screen = _Screen_Type(HistoryScreen)(Columns, Rows, history=self._Limit)
        Screen.write_process_input = self.Write
        self._Screen, self._Stream = Screen, Stream(Screen)
        self._Error = ""
        self._Closed, self._Queue = Event(), Queue(maxsize=128)
        self._Process = Terminal.spawn(self._Arguments, **Options)
        try:
            Reader = Thread(target=self._Read, name="Gluonix terminal", daemon=True,
                            args=(self._Process, self._Queue, self._Closed))
            Reader.start()
        except BaseException:
            self.Stop()
            raise

    def _Read(self, Process, Output, Closed):
        # Bounded back pressure also applies to hidden tabs and busy commands.
        Decoder = codecs.getincrementaldecoder("utf-8")("replace")
        try:
            while not Closed.is_set():
                if os.name=="nt":
                    Chunk = Process.read(4096)
                else:
                    # A blocking BufferedReader holds its lock across read and can deadlock close.
                    Data = os.read(Process.fd,4096)
                    if not Data:
                        break
                    Chunk = Decoder.decode(Data)
                    if not Chunk:
                        continue
                if not Chunk:
                    break
                while not Closed.is_set():
                    try:
                        Output.put(Chunk,timeout=0.15)
                        break
                    except Full:
                        continue
        except (EOFError,OSError,ValueError):
            pass
        finally:
            Closed.set()

    def Poll(self):
        if not self._Process:
            return False
        Changed = False
        for Index in range(8):
            try:
                Chunk = self._Queue.get_nowait()
            except Empty:
                break
            try:
                self._Stream.feed(Chunk)
            except (ValueError,IndexError,KeyError) as Error:
                self._Error = str(Error)
            Changed = True
        if Changed:
            self._Revision += 1
        return Changed

    def Lines(self):
        if not self._Screen:
            return []
        return [Line.rstrip() for Line in self._Screen.display]

    def Resize(self, Rows, Columns):
        Screen = self._Screen
        if self.Running() and (Rows,Columns)!=(Screen.lines,Screen.columns):
            self._Process.setwinsize(Rows,Columns)
            if Path(self._Arguments[0]).name.casefold() == "cmd.exe":
                Screen._Remember_Prompt(Columns)
            # pyte normally clips the top even if the bottom is empty. Preserve the
            # prompt and move displaced output into scrollback when splitting a pane.
            if Rows<Screen.lines:
                Removed = max(0,Screen.cursor.y+1-Rows)
                for Index in range(Removed):
                    Screen.history.top.append(Screen.buffer[Index])
                Remaining = [Screen.buffer[Index+Removed] for Index in range(Rows)]
                Screen.buffer.clear()
                Screen.buffer.update(enumerate(Remaining))
                Screen.cursor.y -= Removed
                Screen.lines = Rows
                Screen.set_margins()
            Screen.resize(lines=Rows,columns=Columns)
            Screen.cursor.x = min(Screen.cursor.x,Columns-1)
            self._Revision += 1

    def Running(self):
        return bool(self._Process and not self._Closed.is_set() and self._Process.isalive())

    def Write(self, Text):
        if self.Running():
            self._Process.write(Text)

    def Stop(self):
        Process, self._Process = self._Process, None
        if Process:
            self._Closed.set()
            try:
                Process.close(force=True)
            except (OSError,ValueError):
                pass
