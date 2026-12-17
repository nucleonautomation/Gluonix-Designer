"""Browser session registry. Public IDs are never login credentials."""

import base64
import hashlib
import json
import math
import os
import pathlib
import re
import secrets
import tempfile
import threading
import time
from types import SimpleNamespace

def _Require_Record(Identifier, Record):
    if not isinstance(Record, dict) or not re.fullmatch("[0-9a-f]{32}", Identifier) or Record.get("Id") != Identifier:
        raise ValueError("Invalid session identity")
    if type(Record.get("Revoked")) is not bool or not isinstance(Record.get("Data"), dict):
        raise ValueError("Invalid session fields")
    Digest = Record["Token"]
    if Digest is not None and not re.fullmatch("[0-9a-f]{64}", Digest):
        raise ValueError("Invalid session digest")
    for Field in ("Timeout", "Lifetime", "Created", "Updated", "Last_Seen"):
        Number = Record[Field]
        if Number is None and Field in ("Lifetime", "Timeout"):
            continue
        if type(Number) not in (int, float) or not math.isfinite(Number) or Number < 0:
            raise ValueError("Invalid session time")
    return Record

def active(Record, Timeout=None):
    if Record["Revoked"]:
        return False
    Now = time.time()
    Idle = Record["Timeout"] if Timeout is None else Timeout
    Age = Record["Lifetime"]
    if Idle and Now >= Record["Last_Seen"] + float(Idle):
        return False
    return not Age or Now < Record["Created"] + float(Age)

def info(Record):
    Public = {Key:Record[Key] for Key in ("Id", "Created", "Updated", "Last_Seen")}
    Seen = time.localtime(Public["Last_Seen"])
    Public.update(Data=Record["Data"].copy(), Active=active(Record), Last_Seen_Text=time.strftime("%Y-%m-%d %H:%M:%S", Seen))
    return Public

class _Journal:
    def __init__(self, Location, Clear):
        Parent = pathlib.Path(Location).resolve()
        Parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._Folder = Parent / "WebappSessions"
        self._Require_Folder()
        Database = Parent / "WebappSessions.sqlite3"
        Marker = Parent / "WebappSessions.migrated"
        Importing = not Marker.exists() and Database.is_file() and Database.resolve() == Database
        if not self._Folder.exists():
            with tempfile.TemporaryDirectory(prefix=".sessions-", dir=Parent) as Directory:
                Stage = pathlib.Path(Directory) / "records"
                Stage.mkdir(mode=0o700)
                if Importing and not Clear:
                    self._Import(Database, Stage)
                Stage.rename(self._Folder)
        if Importing:
            Marker.touch(exist_ok=False)

    def _Require_Folder(self):
        if self._Folder.resolve() != self._Folder or self._Folder.is_symlink():
            raise ValueError("Session storage must be a local directory")
        if self._Folder.exists() and not self._Folder.is_dir():
            raise ValueError("Invalid session directory")

    def _Import(self, Database, Stage):
        import sqlite3
        from contextlib import closing
        Address = Database.as_uri() + "?mode=ro"
        with closing(sqlite3.connect(Address, uri=True)) as Store:
            Store.execute("PRAGMA trusted_schema=OFF")
            for Key, Text in Store.execute("SELECT id,record FROM sessions"):
                Item = _Require_Record(Key, json.loads(Text))
                if active(Item):
                    self._Write(Stage / (Key + ".json"), Item)

    def _Write(self, File, Record):
        Payload = json.dumps(Record, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        Handle, Name = tempfile.mkstemp(dir=File.parent, prefix=".pending-")
        try:
            with os.fdopen(Handle, "wb") as Stream:
                Stream.write(Payload.encode("utf-8"))
            os.replace(Name, File)
        finally:
            pathlib.Path(Name).unlink(missing_ok=True)

    def Read(self, Clear):
        for File in self._Folder.iterdir():
            if not re.fullmatch(r"[a-f0-9]{32}\.json", File.name):
                continue
            if File.resolve() != File or not File.is_file():
                raise ValueError("Invalid stored session path")
            if not Clear:
                try:
                    Item = _Require_Record(File.stem, json.loads(File.read_bytes()))
                except (KeyError, ValueError, OverflowError, TypeError) as Error:
                    raise ValueError(f"Invalid session file {File.name}") from Error
                if active(Item):
                    yield File.stem, Item
                    continue
            File.unlink()

    def Save(self, Record):
        self._Require_Folder()
        Key = Record["Id"]
        _Require_Record(Key, Record)
        File = self._Folder / (Key + ".json")
        if Record["Revoked"]:
            File.unlink(missing_ok=True)
        else:
            self._Write(File, Record)

class Registry:
    def __init__(self):
        self.lock = threading.RLock()
        self.open(None, False)

    def open(self, path, clear):
        with self.lock:
            Journal = _Journal(path, clear) if path else None
            Loaded = dict(Journal.Read(clear)) if Journal else {}
            self._Journal = Journal
            self.path = Journal._Folder if Journal else None
            self.records = Loaded
            self.callbacks = {}

    def save(self, Record):
        with self.lock:
            if self._Journal and self.records.get(Record["Id"]) is Record:
                self._Journal.Save(Record)

    def new(self, token=None, timeout=1800, lifetime=86400):
        Key = secrets.token_hex(16)
        Stamp = time.time()
        Item = dict(Id=Key, Created=Stamp, Last_Seen=Stamp, Updated=Stamp, Data={},
                    Lifetime=lifetime, Timeout=timeout, Token=token, Revoked=False)
        with self.lock:
            self.records[Key] = _Require_Record(Key, Item)
        return Item

    def Issue(self, Window):
        with self.lock:
            if len(self.records) >= Window._Max_Sessions:
                return None
            Secret = secrets.token_urlsafe(32)
            Digest = hashlib.sha256(Secret.encode("ascii")).hexdigest()
            Item = self.new(Digest, Window._Session_Timeout, Window._Session_Lifetime)
            try:
                self.save(Item)
            except Exception:
                del self.records[Item["Id"]]
                raise
            return Secret

    def resolve(self, Cookie):
        if not isinstance(Cookie, str) or not Cookie or len(Cookie) > 256:
            return None
        Digest = hashlib.sha256(Cookie.encode("utf-8")).hexdigest()
        with self.lock:
            for Item in self.records.values():
                if secrets.compare_digest(Item["Token"] or "", Digest) and active(Item):
                    return Item
        return None

    def revoke(self, Record):
        with self.lock:
            Key = Record["Id"]
            if self.records.get(Key) is Record:
                Record["Revoked"] = True
                self.save(Record)
                del self.records[Key]
                self.callbacks.pop(Key, None)

class Sessions:
    def _init_sessions(self):
        self._registry = Registry()
        self._record = self._registry.new()
        self._uploads = {}

    def Session_Id(self):
        return self._record["Id"]

    def Session_Info(self):
        return info(self._record)

    def Session_Active(self):
        return active(self._record)

    def Session_All(self, Active=True):
        return list(self.Session_Registry(Active).values())

    def Session_Registry(self, Active=True):
        with self._registry.lock:
            return {k: info(v) for k, v in self._registry.records.items() if not Active or active(v)}

    def Session_Count(self, Active=True):
        return len(self.Session_All(Active))

    def Session_Find(self, Key=None, Value=None, Active=True, Current=True, **Input):
        return next(iter(self.Session_Matches(Key, Value, Active, Current, **Input)), None)

    def Session_Matches(self, Key=None, Value=None, Active=True, Current=True, **Input):
        Criteria = dict(Input)
        if Key is not None:
            Criteria.update(Key if isinstance(Key, dict) else {Key:Value})
        Matches = []
        for Identifier, Item in self.Session_Registry(Active).items():
            if not Current and Identifier == self.Session_Id():
                continue
            Fields = {**Item["Data"], **Item}
            if all(Fields.get(Name) == Expected for Name, Expected in Criteria.items()):
                Matches.append(Item)
        return Matches

    def Session_Exists(self, Key=None, Value=None, Active=True, Current=True, **Input):
        return bool(self.Session_Find(Key, Value, Active, Current, **Input))

    def Session_Register(self, Data=None):
        if Data:
            self.Session_Set(Data)
        r = self._record
        return dict(Id=r["Id"], Created=int(r["Created"]), Updated=int(r["Updated"]), Data=r["Data"])

    def Session_Unregister(self, ID=None):
        Store = self._registry
        with Store.lock:
            Record = Store.records.get(ID or self.Session_Id())
            if Record is None:
                return False
            Store.revoke(Record)
            return True

    def Session_Reset(self):
        Store = self._registry
        with Store.lock:
            Old = self._record
            if not active(Old) or Store.records.get(Old["Id"]) is not Old:
                raise ValueError("Cannot reset an expired session")
            Store.revoke(Old)
            self._record = Store.new(Old["Token"], self._Session_Timeout, self._Session_Lifetime)
            Store.save(self._record)
        return self

    def Session_Touch(self):
        Store = self._registry
        with Store.lock:
            if active(self._record):
                self._record.update(Last_Seen=time.time())
                Store.save(self._record)
        return self

    def Session(self, Key=None, Default=None):
        return self.Session_Get(Key, Default)

    def Session_Data(self):
        return self._record["Data"]

    def Session_Storage(self):
        return self.Session_Data()

    def Session_Has(self, Key=None):
        return Key in self.Session_Data()

    def Session_Get(self, Key=None, Default=None):
        return self.Session_Data() if Key is None else self.Session_Data().get(Key, Default)

    def Session_Set(self, Key=None, Value=None, **Input):
        with self._registry.lock:
            if isinstance(Key, dict):
                Input.update(Key)
            elif Key is not None:
                Input[Key] = Value
            self.Session_Data().update(Input)
            self._record["Updated"] = time.time()
            self.Session_Touch()
            return self

    def Session_Update(self, **Input):
        return self.Session_Set(**Input)

    def Session_Delete(self, Key=None):
        with self._registry.lock:
            self.Session_Data().pop(Key, None)
            return self.Session_Set()

    def Session_Clear(self):
        with self._registry.lock:
            self.Session_Data().clear()
            return self.Session_Set()

    def Session_Timeout(self, Seconds=None, Function=None, Heartbeat=None, Cleanup_Interval=None):
        if Seconds is not None:
            self._Session_Timeout = self._record["Timeout"] = float(Seconds)
        if Heartbeat is not None:
            self._Session_Heartbeat = Heartbeat
        if Cleanup_Interval is not None:
            self._Session_Cleanup_Interval = Cleanup_Interval
        if Function:
            self._Session_Timeout_Function = Function
            if self._App.connected:
                with self._registry.lock:
                    self._registry.callbacks[self.Session_Id()] = Function
        if self._App.connected:
            self._registry.save(self._record)
        return self._Session_Timeout

    def Session_Settings(self):
        return dict(
            Timeout=self._Session_Timeout,
            Heartbeat=self._Session_Heartbeat,
            Cleanup_Interval=self._Session_Cleanup_Interval,
            Active=bool(self._Session_Timeout),
        )

    def Session_Cleanup(self, Timeout=None, Function=None):
        Store = self._registry
        Notifications = []
        with Store.lock:
            for Identifier, Item in list(Store.records.items()):
                if active(Item, Timeout):
                    continue
                Callback = Function or Store.callbacks.get(Identifier) or self._Session_Timeout_Function
                Store.revoke(Item)
                Notifications.append((Callback, Item))
        # User callbacks may re-enter the registry.
        for Callback, Item in Notifications:
            if Callback:
                Event = SimpleNamespace(Name="Session_Timeout", ID=Item["Id"], Data=Item["Data"],
                                        Record=info(Item), Age=time.time()-Item["Last_Seen"], Timeout=Timeout or Item["Timeout"])
                self._Maybe_Call(Callback, Event)
        return len(Notifications)

    def Storage_Clear(self):
        Store = self._registry
        with Store.lock:
            for Item in tuple(Store.records.values()):
                Store.revoke(Item)
        return True

    def _workspace(self):
        if not hasattr(self, "_sandbox"):
            self._sandbox = tempfile.TemporaryDirectory(prefix="Gluonix_Upload_")
        return pathlib.Path(self._sandbox.name)

    def _pick(self, multiple, accept, folder, timeout):
        Payload = self._App.ask("file", multiple, accept, folder, self._Upload_Limit, timeout=timeout)
        if not Payload:
            return []
        if not isinstance(Payload, list) or len(Payload) > (4096 if multiple else 1):
            raise ValueError("Invalid file count")
        Remaining = self._Upload_Limit
        Tree = {}
        Top = None
        for Name, Encoded in Payload:
            Parts = Name.split("/")
            if folder:
                Top = Top or Parts[0]
                if Top != Parts[0] or not 2 <= len(Parts) <= 64:
                    raise ValueError("Invalid folder")
            elif len(Parts) != 1:
                raise ValueError("Expected a single filename")
            for Part in Parts:
                if (not Part or Part.endswith((" ", ".")) or re.search(r'[\x00-\x1f<>:"/\\|?*]', Part)
                        or re.fullmatch(r"(?i)(?:con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[0-9¹²³])", Part.split(".")[0].rstrip())):
                    raise ValueError("Invalid filename")
            Relative = pathlib.Path(*Parts)
            if Relative in Tree or not isinstance(Encoded, str) or len(Encoded) > 4*((Remaining+2)//3):
                raise ValueError("Duplicate path or upload limit exceeded")
            Tree[Relative] = base64.b64decode(Encoded, validate=True)
            Remaining -= len(Tree[Relative])
            if Remaining < 0:
                raise ValueError("Upload limit exceeded")
        Root = self._workspace() / secrets.token_hex(16)
        Root.mkdir(mode=0o700)
        Pending = {}
        try:
            for Relative, Content in Tree.items():
                Destination = Root / Relative
                Destination.parent.mkdir(parents=True, exist_ok=True)
                with Destination.open("xb") as Stream:
                    Stream.write(Content)
                Pending[str(Destination)] = Destination
        except Exception:
            import shutil
            shutil.rmtree(Root)
            raise
        self._uploads.update(Pending)
        return [str(Root / Top)] if folder else list(Pending)

    def File(self, Multiple=False, Accept="", Timeout=300):
        from . import X_Surface as ui

        dialog = ui.FileDialog(self._Frame, wildcard=Accept, style=ui.FD_MULTIPLE if Multiple else 0, timeout=Timeout)
        try:
            if dialog.ShowModal() == ui.ID_OK:
                return dialog.GetPaths() if Multiple else dialog.GetPath()
            return [] if Multiple else ""
        finally:
            dialog.Destroy()

    def Folder(self, Accept="", Timeout=300):
        from . import X_Surface as ui

        dialog = ui.DirDialog(self._Frame, wildcard=Accept, timeout=Timeout)
        try:
            return dialog.GetPath() if dialog.ShowModal() == ui.ID_OK else ""
        finally:
            dialog.Destroy()

    def Upload(self, Input=None, Function=None, Save_To="", Loading_Bar=False):
        if Save_To:
            if isinstance(Input, list):
                Input = [self.Upload(i, Save_To=Save_To) for i in Input]
            else:
                original = self._uploads[str(Input)]
                path = pathlib.Path(Save_To) / original.name
                with path.open("xb") as f:
                    f.write(original.read_bytes())
                Input = str(path)
        if Function:
            self._Maybe_Call(Function, Input)
        return Input

    def Clear_File(self, Input=None):
        if isinstance(Input, list):
            for f in Input:
                self.Clear_File(f)
        else:
            for key, path in list(self._uploads.items()):
                if Input is None or str(Input) == key or pathlib.Path(Input) in path.parents:
                    path.unlink(missing_ok=True)
                    self._uploads.pop(key, None)
        return True

    def Download(self, Path="", Name="", Progress=None, Function=None, Loading_Bar=False, Once=True):
        p = pathlib.Path(Path)
        self._App.ops.append(["download", Name or p.name, base64.b64encode(p.read_bytes()).decode()])
        if Progress:
            self._Maybe_Call(Progress, 100)
        if Function:
            self._Maybe_Call(Function, Path)
        return Path
