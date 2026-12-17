"""A short-lived local connection to one Designer workspace. No project imports."""

from concurrent.futures import CancelledError, Future, TimeoutError
import hmac
import json
import os
from pathlib import Path
from queue import Queue, Empty, Full
import secrets
import tempfile
from threading import Event, Thread
from time import monotonic
from websockets.sync.client import connect
from websockets.sync.server import serve
from websockets.exceptions import ConnectionClosed

Limit = 1024 * 1024

def Session_File():
    return Path.home()/".gluonix"/"agent.json"

def _Proof(Key, Text):
    return hmac.digest(Key, Text.encode("utf-8"), "sha256").hex()

def _Encode(Value):
    Text = json.dumps(Value, separators=(",", ":"), allow_nan=False)
    if len(Text) > Limit:
        raise ValueError("Message too large. Work on a smaller selection.")
    return Text

def Exchange(Action, Fields, Location=None):
    try:
        Access = json.loads((Location or Session_File()).read_bytes())
        Key = bytes.fromhex(Access["key"])
        Port = int(Access["port"])
        with connect(f"ws://127.0.0.1:{Port}", proxy=None, open_timeout=3, close_timeout=1,
                     max_size=Limit, compression=None) as Channel:
            # Authenticate the current listener before sending even the tool arguments.
            Client = secrets.token_hex(32)
            Channel.send(Client)
            Challenge, Signature = json.loads(Channel.recv(timeout=3))
            if not hmac.compare_digest(_Proof(Key, "host/"+Client+Challenge), Signature):
                raise ValueError("Designer identity changed")
            Request = _Encode([Action, Fields])
            Channel.send(_Proof(Key, "call/"+Challenge+Request) + Request)
            Response = Channel.recv(timeout=35)
            if not hmac.compare_digest(Response[:64], _Proof(Key, "reply/"+Client+Response[64:])):
                raise ValueError("Invalid Designer response")
            Result = json.loads(Response[64:])
    except (OSError, ConnectionClosed, KeyError, TimeoutError) as Error:
        raise ValueError("Designer unavailable. Check Studio > Agent access and inspect state before retrying.") from Error
    if "error" in Result:
        raise ValueError(Result["error"])
    return Result

class Agent_Link:
    def __init__(self, Mode, History, Location=None):
        self._Mode = Mode
        self._History = History
        self._File = Location or Session_File()
        self._Closed = Event()
        self._Next_Check = 0
        self._Pending = Queue(maxsize=8)
        self._Key = secrets.token_bytes(32)
        self._Listener = serve(self._Receive, "127.0.0.1", 0, origins=[None], compression=None,
                               server_header=None, max_size=Limit+64, open_timeout=3, close_timeout=1)
        Port = self._Listener.socket.getsockname()[1]
        self._Ticket = _Encode(dict(key=self._Key.hex(), port=Port))
        Thread(target=self._Listener.serve_forever, daemon=True).start()
        try:
            self._File.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            Descriptor, Name = tempfile.mkstemp(dir=self._File.parent)
            try:
                with os.fdopen(Descriptor, "w", encoding="ascii") as Stream:
                    Stream.write(self._Ticket)
                os.replace(Name, self._File)
            finally:
                Path(Name).unlink(missing_ok=True)
        except Exception:
            self.Close()
            raise

    def _Receive(self, Channel):
        try:
            Client = Channel.recv(timeout=3)
            if not isinstance(Client, str) or len(Client) != 64:
                return
            Challenge = secrets.token_hex(32)
            Channel.send(_Encode([Challenge, _Proof(self._Key, "host/"+Client+Challenge)]))
            Packet = Channel.recv(timeout=5)
            if not isinstance(Packet, str) or not hmac.compare_digest(Packet[:64], _Proof(self._Key, "call/"+Challenge+Packet[64:])):
                return
            Action, Fields = json.loads(Packet[64:])
            if self._Closed.is_set() or not isinstance(Fields, dict) or not isinstance(Action, str):
                return
            Task = Future()
            self._Pending.put_nowait((Action, Fields, Task))
            try:
                Result = Task.result(timeout=25)
            except TimeoutError:
                Task.cancel()
                Result = dict(error="Designer busy. Inspect state before retrying.")
            try:
                Reply = _Encode(Result)
            except ValueError as Error:
                Reply = _Encode(dict(error=str(Error)))
            Channel.send(_Proof(self._Key, "reply/"+Client+Reply)+Reply)
        except (CancelledError, ConnectionClosed, TimeoutError, Full, ValueError, TypeError, RecursionError):
            return

    def Poll(self, View):
        if self._Closed.is_set():
            return
        if self._History is not View._History or (View._Backend == "WB" and not View._Root._App.connected):
            View._Stop_Agent()
            return
        if monotonic() >= self._Next_Check:
            self._Next_Check = monotonic() + 1
            try:
                Current = self._File.read_text(encoding="ascii")
            except (OSError, UnicodeError):
                Current = None
            if Current != self._Ticket:
                View._Stop_Agent()
                return
        try:
            Action, Fields, Task = self._Pending.get_nowait()
        except Empty:
            return
        if not Task.set_running_or_notify_cancel():
            return
        try:
            from App.A_Agent_Editing import Operate
            Result = Operate(View, self, Action, Fields)
            View._Log("MCP   /   " + Action)
        except Exception as Error:
            Result = dict(error=str(Error) if isinstance(Error, ValueError) else "Request rejected. Check Designer Output.")
            View._Log("MCP   /   " + str(Error))
        Task.set_result(Result)

    def Close(self):
        if self._Closed.is_set():
            return
        self._Closed.set()
        self._Listener.shutdown()
        while True:
            try:
                self._Pending.get_nowait()[2].cancel()
            except Empty:
                break
        try:
            if self._File.read_text(encoding="ascii") == self._Ticket:
                self._File.unlink()
        except (OSError, UnicodeError):
            pass
