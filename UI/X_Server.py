"""HTTP(S) bootstrap and ordered, per-tab WebSocket events."""

import json, secrets, time, threading
from .X_Web_Access import Browser_TLS, Browser_Request
from websockets.sync.server import serve
from websockets.exceptions import ConnectionClosed
from . import X_Surface as S
from .X_Sessions import active


def encode(x):
    if hasattr(x, "tolist"):
        return x.tolist()
    raise TypeError(type(x).__name__)


class Server:
    def __init__(self, gui):
        self.gui = gui
        self.clients = {}
        self.lock = threading.RLock()
        self.registry = gui._registry
        self.registry.open(gui._Storage_Path, gui._Storage_Clear_On_Start)
        self.secure = Browser_TLS(gui)
        self.scheme = "https" if self.secure else "http"
        self.running = True
        self.host = serve(
            self.connect,
            gui._IP,
            int(gui._Port),
            ssl=self.secure,
            process_request=self.request,
            server_header=None,
            max_size=max(1048576, gui._Upload_Limit * 2),
            ping_interval=gui._Session_Heartbeat or 15,
            close_timeout=2,
            compression=None,
        )
        self.port = self.host.socket.getsockname()[1]
        self.cookie = ("__Host-" if self.secure else "") + "Gluonix" + str(self.port)
        address = f"[{gui._IP}]" if ":" in gui._IP else gui._IP
        self.url = f"{self.scheme}://{address}:{self.port}{gui._Page_Route}"
        gui._Server = self
        self.thread = threading.Thread(target=self.host.serve_forever, daemon=True)
        self.thread.start()
        threading.Thread(target=self.sweep, daemon=True).start()

    def join(self):
        self.thread.join()

    def stop(self):
        if self.running:
            self.running = False
            self.host.shutdown()
            with self.lock:
                if self.gui._Created and not self.gui._Page_Function and not getattr(self.gui, "_claimed", False):
                    # A prebuilt window can own a terminal before the first handshake.
                    self._Destroy(self.gui._App)
                for key, a in tuple(self.clients.items()):
                    a.running = False
                    if not a.connected:
                        self._Release(key, a)

    def _Release(self, Key, Application):
        # The sweeper ends with the server. Release even sessions waiting to reconnect.
        if self.clients.get(Key) is Application:
            del self.clients[Key]
            self._Destroy(Application)

    def _Destroy(self, Application):
        Token = S._context.set(Application)
        try:
            Application.Destroy()
        finally:
            S._context.reset(Token)

    def sweep(self):
        next_cleanup = 0
        while self.running:
            now = time.monotonic()
            if now >= next_cleanup:
                self.gui.Session_Cleanup()
                next_cleanup = now + max(0.2, self.gui._Session_Cleanup_Interval)
            with self.lock:
                for key, a in list(self.clients.items()):
                    if not a.connected and (
                        not a.running
                        or not active(a.gui._record)
                        or now - a.disconnected > self.gui._Reconnect_Timeout
                    ):
                        self._Release(key, a)
            # A prebuilt window belongs to one client. Once it closes, release
            # Start() just as a desktop main loop would. Page servers stay open.
            if self.gui._Created and not self.gui._Page_Function and (
                self.gui._Window_Closed or (getattr(self.gui, "_claimed", False) and not self.clients)
            ):
                self.stop()
                return
            time.sleep(0.25)

    def request(self, Connection, Request):
        return Browser_Request(self, Connection, Request)

    def _Require_Window(self, Connection, Hello):
        if not isinstance(Hello, dict) or Hello.get("resume") is not None and not isinstance(Hello["resume"], str):
            raise ValueError("Invalid browser greeting")
        screen(Hello)
        Key = Hello.get("resume")
        Previous = self.clients.get(Key)
        if Previous and Previous.running and Previous.gui._record is Connection.session:
            if not Previous.connected:
                return Key, Previous, False
            if getattr(Previous.gui, "_claimed", False):
                Connection.close(1013, "Window reconnect pending")
                return None
        Base = self.gui
        if len(self.clients) >= Base._Max_Clients:
            Connection.close(1013, "Client limit")
            return None
        if Base._Created and not Base._Page_Function:
            if self.clients or getattr(Base, "_claimed", False):
                Connection.close(1008, "Use Page for multiple clients")
                return None
            Window = Base
            Window._claimed = True
            Application = Base._App
        else:
            Application = S.App()
            Settings = {Name:getattr(Base, "_" + Name) for Name in Base._Config}
            Window = type(Base)(**Settings)
            for Field in ("Resource_Folder","Page_Function","Page_Args","Page_KArgs","Start_Function",
                          "Start_Args","Start_KArgs","Ready_Function","Binding","After_Queue","After_Timer"):
                Value = getattr(Base, "_" + Field)
                setattr(Window, "_" + Field, Value.copy() if isinstance(Value, (list, dict)) else Value)
            Application.prototype = Base
        Window._registry, Window._record, Window._Server = self.registry, Connection.session, self
        Key = secrets.token_urlsafe(24)
        self.clients[Key] = Application
        return Key, Application, True

    def connect(self, Connection):
        try:
            Greeting = json.loads(Connection.recv(timeout=8))
            with self.lock:
                if not self.running:
                    return Connection.close(1001, "Server stopped")
                if not active(Connection.session):
                    return Connection.close(1008, "Session expired")
                Lease = self._Require_Window(Connection, Greeting)
                if not Lease:
                    return
                Key, Application, Fresh = Lease
                S._context.set(Application)
                Application.thread = threading.get_ident()
                Application.connected = True
            try:
                self.run(Connection, Application, Greeting, Key, Fresh)
            finally:
                with self.lock:
                    Application.transport = Application.receive = None
                    Application.disconnected = time.monotonic()
                    Application.connected = False
                    if not self.running:
                        self._Release(Key, Application)
        except (ConnectionClosed, TimeoutError):
            return
        except (TypeError, KeyError, OverflowError, ValueError):
            Connection.close(1007, "Invalid browser message")

    def _Authorized(self, Window):
        import inspect
        if not Window.Session_Active():
            return False
        Check = Window._Access
        if Check is None:
            return True
        Decision = Check(Window)
        if inspect.iscoroutine(Decision):
            Decision.close()
        return not inspect.isawaitable(Decision) and bool(Decision)

    def _Events(self, Application, Payload):
        Window = Application.gui
        if not isinstance(Payload, list) or len(Payload) > 1024:
            raise ValueError("Invalid browser event batch")
        for Event in Payload:
            if not self._Authorized(Window):
                Application.running = False
                return
            if not isinstance(Event, dict) or not isinstance(Event.get("k"), str):
                raise ValueError("Invalid browser event")
            try:
                dispatch(Application, Event)
            except Exception:
                Application.error()
        Interval = min(1, (Window._Session_Timeout or 4)/4)
        if Payload and time.time() > Window._record["Last_Seen"] + Interval:
            Window.Session_Touch()

    def run(self, c, a, hello, key, fresh):
        gui = a.gui
        gui.Client_Address = c.remote_address
        if not self._Authorized(gui):
            a.running = False
            return c.close(1008, "Access denied")

        def send(patches, ops):
            if not self._Authorized(gui):
                a.running = False
                return
            for h, data in tuple(a.images.items()):
                if h not in a.sent:
                    c.send(h.encode("ascii") + data)
                    a.sent.add(h)
            if len(a.images) > 500 or sum(map(len, a.images.values())) > 32 * 1024 * 1024:
                used = {d[3] for w in a.nodes.values() for d in w.commands if d[0] == "im"}
                # Preserve the last sent paint while a control is frozen or
                # updating, and resources referenced by the outgoing frame.
                used.update(cmd[3] for w in a.nodes.values() if w.previous
                            for cmd in w.previous["cmd"] if cmd[0] == "im")
                used.update(cmd[3] for _, patch in patches if patch
                            for cmd in patch["cmd"] if cmd[0] == "im")
                used.update(k for w in a.nodes.values() for k in getattr(w, "resources", ()))
                for h in set(a.images) - used:
                    a.images.pop(h)
                    a.sent.discard(h)
                    ops.append(["free", h])
            c.send(json.dumps([patches, ops], default=encode, separators=(",", ":"), allow_nan=False))

        def receive(timeout):
            try:
                Payload = c.recv(timeout=timeout)
            except TimeoutError:
                return
            self._Events(a, json.loads(Payload))

        a.transport = send
        a.receive = receive
        a.screen = screen(hello)
        a._System_Theme = "Dark" if hello.get("dark") is True else "Light"
        if gui._Created:
            gui._Preference_Changed(a._System_Theme)
        a.physical = screen(dict(width=hello.get("sw", a.screen.width), height=hello.get("sh", a.screen.height)))
        a.ops.append(["resume", key, bool(getattr(gui, "_claimed", False))])
        a.ops.append(["scroll", gui._Scroll, gui._Scroll_X, gui._Scroll_Y])
        if fresh:
            if not gui._Created:
                gui.Create()
            if gui._Start_Function:
                gui._Maybe_Call(gui._Start_Function, *gui._Start_Args, **gui._Start_KArgs)
            gui._Started = True
        a.flush(True)
        while self.running and a.running and not gui._Window_Closed:
            if not gui.Session_Active():
                return c.close(1008, "Session expired")
            delay = min(0.04, max(0, a.timers[0][0] - time.monotonic())) if a.timers else 0.04
            receive(delay)
            a.flush()
        a.running = False
        c.close(1000, "Closed")


def screen(e):
    return S.Size(*(max(1, min(int(e[k]), 16384)) for k in ("width", "height")))


def dispatch(a, e):
    a.focus_epoch = int(e.get("epoch", a.focus_epoch))
    k = e["k"]
    if k == "answer":
        if e["id"] in a.pending:
            a.dialogs[e["id"]] = e.get("v")
        return
    if k == "appearance":
        a._System_Theme = "Dark" if e.get("dark") is True else "Light"
        a.gui._Preference_Changed(a._System_Theme)
        return
    if k == "resize":
        a.screen = screen(e)
        if a.top and a.top.maximized:
            a.top.SetSize(a.screen)
        else:
            a.gui._Apply_Window()
        return
    w = a.nodes.get(e.get("id"))
    if k == "frameReady":
        if w and w.kind == "scene" and w.extra.get("scene"):
            w._Drawn_Frames = 1
        return
    if not w or not w.IsShownOnScreen() or not w.IsEnabled():
        return
    if k == "float" and getattr(w, "_Float_Event", None):
        if not e.get("width") and not e.get("height"):
            return w._Float_Event(0, 0)
        Size = screen(e)
        return w._Float_Event(min(8192,Size.width),min(8192,Size.height))
    if k == "zoom" and w.extra.get("touch"):
        pt = w.ScreenToClient((e["x"], e["y"]))
        return w.ProcessEvent(
            S.ZoomGestureEvent(
                S.EVT_GESTURE_ZOOM,
                w.GetId(),
                owner=w,
                x=pt.x,
                y=pt.y,
                phase=e["phase"],
                factor=max(0.01, min(100.0, float(e["factor"]))),
                delta=e["delta"],
            )
        )
    if k == "focus":
        return w.focus(e["on"])
    if k == "scroll" and isinstance(w, S.ScrolledPanel):
        return w.Scroll(-1, max(0, round(int(e["v"]) / w._unit[1])))
    if k == "edit" and isinstance(w, S.TextCtrl):
        return w.edit(e["v"], tuple(e["s"]), int(e["rev"]))
    if k=="frame" and hasattr(w,"_Edit_Delays"):
        Delay = e.get("ms")
        if type(Delay) in (float,int) and 0<=Delay<=60000:
            w._Edit_Delays.append(round(Delay,2))
        return
    if k == "sel" and isinstance(w, S.TextCtrl):
        w.extra.update(selection=tuple(e["s"]), line=e["line"], offset=e["offset"])
        w.dirty()
        from .X_WB_Syntax import EVT_STC_UPDATEUI
        if hasattr(w,"_Visible_Styles"):
            w._Visible_Styles()
        return w._emit(EVT_STC_UPDATEUI)
    if k == "click" and isinstance(w, S.Button):
        return w._emit(S.EVT_BUTTON)
    if k == "check" and isinstance(w, S.CheckBox):
        w.SetValue(e["v"])
        return w._emit(S.EVT_CHECKBOX)
    if k == "choice" and isinstance(w, S.Choice) and 0 <= e["v"] < len(w.extra["choices"]):
        return w.SetSelection(e["v"])
    if k == "row" and isinstance(w, S.ListCtrl) and 0 <= e["v"] < len(w.extra["rows"]):
        w.SetItemState(e["v"], 1, 1)
        if e.get("dbl"):
            w._emit(S.EVT_LIST_ITEM_ACTIVATED, index=e["v"])
        return
    if k not in S._sequences:
        return
    if "paste" in e:
        if a.clipboard.text != e["paste"]:
            a.clipboard.rich.clear()
        a.clipboard.text = e["paste"]
    x, y = int(e.get("x", 0)), int(e.get("y", 0))
    if k.startswith("<Key"):
        x, y = a.pointer
    else:
        a.pointer = S.Point(x, y)
    if a.capture and k in ("<Motion>", "<ButtonRelease-1>", "<ButtonRelease-2>", "<ButtonRelease-3>"):
        w = a.capture
    local = w.ScreenToClient((x, y))
    ev = S.SimpleNamespace(
        x=local.x,
        y=local.y,
        x_root=x,
        y_root=y,
        state=e.get("state", 0),
        num=0,
        delta=e.get("delta", 0),
        keysym=e.get("sym", ""),
        char=e.get("char", ""),
        browser_tab=isinstance(w, S.TextCtrl) and w.multi and e.get("sym") == "Tab",
    )
    handled = w._input(S._sequences[k], ev)
    if k == "<MouseWheel>" and not handled:
        parent = w.GetParent()
        while parent:
            if S.EVT_MOUSEWHEEL in parent._handlers:
                parent._input(S.EVT_MOUSEWHEEL, ev)
                break
            parent = parent.GetParent()
