"""Per-client event loop, window tree, and drawing primitives."""

import os, sys, io, itertools, threading, math, textwrap, time, heapq
import contextvars, hashlib, functools, traceback
from types import SimpleNamespace
from PIL import Image as PIL, ImageColor, ImageDraw, ImageFont
from .X_Constants import *

_context = contextvars.ContextVar("surface", default=None)
_ids = itertools.count(1000)
Platform = "browser"
PlatformInfo = (Platform,)
DefaultPosition = (-1, -1)


class Point(tuple):
    def __new__(cls, x=0, y=0):
        return tuple.__new__(cls, map(int, x if isinstance(x, (tuple, list)) else (x, y)))

    x = property(lambda s: s[0])
    y = property(lambda s: s[1])

    def __add__(self, p):
        return Point(self.x + p[0], self.y + p[1])

    def __sub__(self, p):
        return Point(self.x - p[0], self.y - p[1])


class Size(Point):
    width = Point.x
    height = Point.y

    def GetWidth(self):
        return self.width

    def GetHeight(self):
        return self.height


class Rect:
    def __init__(self, *args):
        if not args:
            args = (0, 0, 0, 0)
        if len(args) == 1:
            args = tuple(args[0])
        if len(args) == 2:
            args = (*args[0], *args[1])
        self.x, self.y, self.width, self.height = map(int, args)

    def __iter__(self):
        return iter((self.x, self.y, self.width, self.height))

    def __getitem__(self, i):
        return tuple(self)[i]

    def __eq__(self, r):
        return isinstance(r, Rect) and tuple(self) == tuple(r)

    def GetPosition(self):
        return Point(self.x, self.y)

    def GetSize(self):
        return Size(self.width, self.height)

    def GetWidth(self):
        return self.width

    def GetHeight(self):
        return self.height

    def GetLeft(self):
        return self.x

    def GetTop(self):
        return self.y

    def GetRight(self):
        return self.x + self.width - 1

    def GetBottom(self):
        return self.y + self.height - 1

    GetTopLeft = GetPosition

    def GetTopRight(self):
        return Point(self.GetRight(), self.y)

    def GetBottomLeft(self):
        return Point(self.x, self.GetBottom())

    def GetBottomRight(self):
        return Point(self.GetRight(), self.GetBottom())

    Right = property(GetRight)
    Left = property(GetLeft)
    Bottom = property(GetBottom)
    Top = property(GetTop)

    def Contains(self, *p):
        x, y = p if len(p) == 2 else p[0]
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height

    def Intersects(self, r):
        return (
            self.x <= r.GetRight() and r.x <= self.GetRight() and self.y <= r.GetBottom() and r.y <= self.GetBottom()
        )

    def Inflate(self, x, y=None):
        if y is None:
            y = x
        self.x -= x
        self.y -= y
        self.width += 2 * x
        self.height += 2 * y
        return self

    def Deflate(self, x, y=None):
        return self.Inflate(-x, -x if y is None else -y)


class Timer:
    def __init__(self, owner, *a):
        self.owner = owner
        self.timer = None

    def Start(self, ms, oneShot=False):
        self.Stop()

        def fire():
            self.timer = None if oneShot else CallLater(ms, fire)
            self.owner._emit(EVT_TIMER, source=self)

        self.timer = CallLater(ms, fire)
        return True

    def StartOnce(self, ms):
        return self.Start(ms, True)

    def Stop(self):
        if self.timer:
            self.timer.Stop()
        self.timer = None

    def IsRunning(self):
        return bool(self.timer)


class EventFilter:
    Event_Skip = -1
    Event_Ignore = 0
    Event_Processed = 1


class EvtHandler:
    @staticmethod
    def AddFilter(f):
        if f not in GetApp().filters:
            GetApp().filters.insert(0, f)

    @staticmethod
    def RemoveFilter(f):
        if f in GetApp().filters:
            GetApp().filters.remove(f)


class Event:
    def __init__(self, kind=0, id=-1, **kw):
        self.kind, self.id = kind, id
        self.owner = None
        self.x = self.y = self.state = self.delta = self.key = self.position = 0
        self.char = ""
        self.skipped = self.veto = False
        self.__dict__.update(kw)

    def GetWindow(self):
        return self.owner

    def GetEventObject(self):
        return self.owner

    def SetEventObject(self, w):
        self.owner = w

    def GetEventType(self):
        return self.kind

    def GetId(self):
        return self.id

    def GetPosition(self):
        return (
            self.position
            if self.kind in (EVT_SCROLL, EVT_SCROLLWIN, EVT_SCROLLWIN_THUMBTRACK)
            else Point(self.x, self.y)
        )

    def SetPosition(self, p):
        if isinstance(p, (int, float)):
            self.position = p
        else:
            self.x, self.y = p

    def GetX(self):
        return self.x

    def GetY(self):
        return self.y

    def GetSize(self):
        return self.owner.GetSize()

    def GetKeyCode(self):
        return self.key

    def GetUnicodeKey(self):
        return ord(self.char) if self.char else self.key

    def GetWheelRotation(self):
        return self.delta

    def GetWheelDelta(self):
        return 120

    def GetWheelAxis(self):
        return MOUSE_WHEEL_HORIZONTAL if self.ShiftDown() else 0

    def GetLinesPerAction(self):
        return 3

    def GetActive(self):
        return self.owner.IsShown()

    def IsShown(self):
        return self.owner.IsShown()

    def GetString(self):
        return self.owner.GetValue()

    def GetButton(self):
        if self.kind in (EVT_LEFT_DOWN, EVT_LEFT_UP, EVT_LEFT_DCLICK):
            return 1
        if self.kind in (EVT_MIDDLE_DOWN, EVT_MIDDLE_UP, EVT_MIDDLE_DCLICK):
            return 2
        if self.kind in (EVT_RIGHT_DOWN, EVT_RIGHT_UP, EVT_RIGHT_DCLICK):
            return 3
        return 0

    def MiddleDown(self):
        return self.kind == EVT_MIDDLE_DOWN

    def MiddleUp(self):
        return self.kind == EVT_MIDDLE_UP

    def GetControlKey(self):
        return self.ControlDown()

    def GetRowOrCol(self):
        return self.row if hasattr(self, "row") else self.col

    def GetTopRow(self):
        return self.top

    def GetBottomRow(self):
        return self.bottom

    def GetLeftCol(self):
        return self.left

    def GetRightCol(self):
        return self.right

    def Selecting(self):
        return getattr(self, "selecting", True)

    def GetRow(self):
        return self.row

    def GetCol(self):
        return self.col

    def GetIndex(self):
        return self.index

    def GetOrientation(self):
        return getattr(self, "orientation", VERTICAL)

    def SetOrientation(self, v):
        self.orientation = v

    def ShiftDown(self):
        return bool(self.state & 1)

    def ControlDown(self):
        return bool(self.state & 4)

    CmdDown = ControlDown

    def AltDown(self):
        return bool(self.state & 0x20008)

    def MetaDown(self):
        return bool(self.state & 64)

    def LeftIsDown(self):
        return bool(self.state & 256) or self.kind == EVT_LEFT_DOWN

    def RightIsDown(self):
        return bool(self.state & 1024) or self.kind == EVT_RIGHT_DOWN

    def MiddleIsDown(self):
        return bool(self.state & 512) or self.kind == EVT_MIDDLE_DOWN

    def Dragging(self):
        return self.kind == EVT_MOTION and bool(self.state & 1792)

    def LeftDown(self):
        return self.kind == EVT_LEFT_DOWN

    def LeftUp(self):
        return self.kind == EVT_LEFT_UP

    def RightDown(self):
        return self.kind == EVT_RIGHT_DOWN

    def RightUp(self):
        return self.kind == EVT_RIGHT_UP

    def LeftDClick(self):
        return self.kind == EVT_LEFT_DCLICK

    def Moving(self):
        return self.kind == EVT_MOTION and not self.Dragging()

    def Skip(self, b=True):
        self.skipped = b

    def Veto(self, b=True):
        self.veto = b

    def CanVeto(self):
        return True

    def StopPropagation(self):
        self.skipped = False


class MouseEvent(Event):
    pass


class ContextMenuEvent(Event):
    pass


class FocusEvent(Event):
    pass


class ZoomGestureEvent(Event):
    def GetZoomFactor(self):
        return self.factor

    def IsGestureStart(self):
        return self.phase == "start"

    def IsGestureEnd(self):
        return self.phase == "end"

    def GetDelta(self):
        return Point(*self.delta)


class ScrollEvent(Event):
    def __init__(self, kind, id, position=0, orientation=VERTICAL):
        super().__init__(
            EVT_SCROLL if kind == EVT_SCROLL_THUMBTRACK else kind,
            id,
            position=position,
            orientation=orientation,
        )


def GetApp():
    a = _context.get()
    if a is None:
        a = App()
    return a


def IsMainThread():
    # A worker with no UI context must never create a window tree by checking.
    app = App.Get()
    return app is not None and app.thread == threading.get_ident()


class App:
    def __init__(self, *a, **kw):
        _context.set(self)
        self.thread = threading.get_ident()
        self.callback_lock = threading.RLock()
        self.gui = self.top = self.focus = self.capture = None
        self.focus_epoch = 0
        self.filters = []
        self.last = Event()
        self.pointer = Point()
        self.screen = Size(1280, 800)
        self.keys = set()
        self.nodes = {}
        self.dirty = {}
        self.timers = []
        self.z = itertools.count(1)
        self.ops = []
        self.clipboard = _Clipboard()
        self.images = {}
        self.cache = {}
        self.sent = set()
        self.dialogs = {}
        self.pending = set()
        self.errors = []
        self.connected = False
        self.running = True
        self.name = "Webapp"
        self.transport = None
        self.wake = threading.Event()

    @staticmethod
    def Get():
        return _context.get()

    def post(self, fn, *args):
        token = _context.set(self)
        try:
            return CallAfter(fn, *args)
        finally:
            _context.reset(token)

    def SetTopWindow(self, w):
        self.top = w

    def GetTopWindow(self):
        return self.top or next(iter(GetTopLevelWindows()), None)

    def SetAppName(self, name):
        self.name = name

    def GetAppName(self):
        return self.name

    def IsMainLoopRunning(self):
        return self.connected

    def MainLoop(self):
        return self.gui.Start()

    def ExitMainLoop(self):
        self.running = False

    def Destroy(self):
        for w in GetTopLevelWindows():
            w.Destroy()
        self.running = False
        self.timers.clear()

    def AddFilter(self, f):
        EvtHandler.AddFilter(f)

    def RemoveFilter(self, f):
        EvtHandler.RemoveFilter(f)

    def Yield(self, *a):
        # Bound callback batches so repeating timers cannot starve input and paint.
        deadline = time.monotonic() + 0.008
        for i in range(2048):
            if i and time.monotonic() >= deadline:
                break
            with self.callback_lock:
                if not self.timers or self.timers[0][0] > time.monotonic():
                    break
                _, key, t = heapq.heappop(self.timers)
            if key == t.key:
                t.key = None
                try:
                    t.fn(*t.args, **t.kw)
                except Exception:
                    self.error()

    def error(self):
        self.errors.append(traceback.format_exc())
        del self.errors[:-100]
        traceback.print_exc()

    def image(self, im):
        if im.width * im.height < 100000:
            import weakref

            ref, key = self.cache.get(id(im), (None, None))
            if ref and ref() is im and key in self.images:
                return key
        data = io.BytesIO()
        im.save(data, format="PNG", compress_level=1)
        b = data.getvalue()
        key = hashlib.blake2s(b, digest_size=16).hexdigest()
        self.images[key] = b
        if im.width * im.height < 100000:
            if len(self.cache) > 1024:
                self.cache.clear()
            self.cache[id(im)] = (weakref.ref(im), key)
        return key

    def flush(self, full=False):
        self.Yield()
        if full:
            self.sent.clear()
            self.dirty.update(self.nodes)
            for w in self.nodes.values():
                w.previous = None
        patches = []
        for k in sorted(tuple(self.dirty)):
            w = self.dirty.pop(k, None)
            if not w:
                patches.append([k, None])
                continue
            if w._frozen:
                continue
            try:
                if w._queued:
                    w._paint()
                data = w.packet()
                if data != w.previous:
                    patches.append([k, data])
                    w.previous = data
            except Exception:
                self.error()
        if self.transport and (patches or self.ops):
            self.transport(patches, self.ops)
            self.ops = []

    def ask(self, action, *args, timeout=300):
        if not self.connected:
            return None
        key = next(_ids)
        self.pending.add(key)
        self.ops.append(["ask", key, action, *args])
        deadline = time.monotonic() + timeout
        try:
            while self.running and time.monotonic() < deadline and key not in self.dialogs:
                self.flush()
                self.receive(0.05)
            return self.dialogs.get(key)
        finally:
            self.pending.discard(key)
            self.dialogs.pop(key, None)


class CallLater:
    def __init__(self, ms, fn, *args, **kw):
        self.app = GetApp()
        self.fn = fn
        self.args = args
        self.kw = kw
        self.Start(ms)

    def Start(self, ms=None):
        if ms is not None:
            self.ms = ms
        self.key = next(_ids)
        with self.app.callback_lock:
            heapq.heappush(self.app.timers, (time.monotonic() + max(0, self.ms) / 1000, self.key, self))
        self.app.wake.set()
        return self

    def Stop(self):
        self.key = None

    def IsRunning(self):
        return self.key is not None

    Restart = Start


def CallAfter(fn, *args, **kw):
    return CallLater(0, fn, *args, **kw)


def GetMouseState():
    return GetApp().last


def GetMousePosition():
    return GetApp().pointer


def GetKeyState(k):
    return GetMouseState().ControlDown() if k == WXK_CONTROL else k in GetApp().keys


def GetTopLevelWindows():
    return [w for w in GetApp().nodes.values() if w.IsTopLevel() and w]


def FindWindowAtPoint(p):
    def find(items):
        for w in sorted(items, key=lambda v: v.z, reverse=True):
            if w.IsShown() and w.GetScreenRect().Contains(p):
                return find([c for c in w._children if not c._top]) or w

    return find(GetTopLevelWindows())


class Display:
    def __init__(self, i=0):
        self.i = i

    def GetCount():
        return 1

    def GetFromPoint(p):
        return 0

    def GetFromWindow(w):
        return 0

    def GetGeometry(self):
        return Rect(0, 0, *getattr(GetApp(), "physical", GetApp().screen))

    def GetClientArea(self):
        return Rect(0, 0, *GetApp().screen)


def GetTopLevelParent(w):
    while w and not w.IsTopLevel():
        w = w.GetParent()
    return w


class SystemSettings:
    @staticmethod
    def GetMetric(*a):
        return 17


class Colour:
    def __init__(self, *v):
        if len(v) == 1:
            c = v[0]
            if isinstance(c, Colour):
                v = c.rgba
            elif isinstance(c, str):
                try:
                    v = ImageColor.getcolor(c, "RGBA")
                except ValueError:
                    v = (0, 0, 0, 0)
            else:
                v = tuple(c)
        self.rgba = tuple(int(i) for i in v) + (255,) * (4 - len(v))

    def Get(self, includeAlpha=False):
        return self.rgba if includeAlpha else self.rgba[:3]

    def __getitem__(self, index):
        return self.rgba[index]

    def Red(self):
        return self.rgba[0]

    def Green(self):
        return self.rgba[1]

    def Blue(self):
        return self.rgba[2]

    def Alpha(self):
        return self.rgba[3]

    def GetAsString(self, *a):
        return "#%02X%02X%02X" % self.Get()

    def __str__(self):
        return self.GetAsString()

    def IsOk(self):
        return True

    def __eq__(self, other):
        return isinstance(other, Colour) and self.rgba == other.rgba


NullColour = Colour(0, 0, 0, 0)


class Brush:
    def __init__(self, c, *a):
        self.color = Colour(c)

    def GetColour(self):
        return self.color


class Pen(Brush):
    def __init__(self, c, width=1, style=SOLID):
        super().__init__(c)
        self.width = max(1, int(width))
        self.style = style
        self.join = None

    def SetJoin(self, j):
        self.join = j


TRANSPARENT_BRUSH = Brush(NullColour)
TRANSPARENT_PEN = Pen(NullColour)


class Font:
    def __init__(self, size=10, family=0, style=0, weight=400, underline=False, faceName="Segoe UI", **kw):
        if isinstance(size, Font):
            self.__dict__.update(vars(size))
            return
        self.family, self.size, self.weight, self.underline = faceName, int(size), weight, underline

    def SetPixelSize(self, p):
        self.size = -int(p[1])

    def GetPixelSize(self):
        return Size(0, max(1, self.spec()[1]))

    def SetWeight(self, w):
        self.weight = w

    def GetNativeFontInfoDesc(self):
        return repr((self.family, self.size, self.weight, self.underline))

    def GetWeight(self):
        return self.weight

    def GetFaceName(self):
        return self.family

    def SetFaceName(self, f):
        self.family = f

    def SetPointSize(self, n):
        self.size = n

    def GetPointSize(self):
        if self.size < 0:
            return max(1, int(-self.size * 3 / 4 + 0.5))
        return self.size

    def native(self):
        return self

    def spec(self):
        return [
            self.family,
            abs(self.size) if self.size < 0 else round(self.size * 4 / 3),
            self.weight,
            self.underline,
        ]

    def measure(self, text):
        return _measure(str(text), *self.spec())[0]

    def metrics(self, key):
        return _measure("Mg", *self.spec())[1]


@functools.lru_cache(128)
def _face(family, size, weight):
    mono = family.lower() in ("consolas", "courier new", "monospace")
    face = "DejaVuSans" + ("Mono" if mono else "") + ("-Bold" if weight >= 600 else "")
    try:
        return ImageFont.truetype(face + ".ttf", max(1, size))
    except OSError:
        return ImageFont.load_default(size=max(1, size))


@functools.lru_cache(16384)
def _measure(text, family, size, weight, underline):
    if sys.platform == "win32":
        from .X_WB_Windows import glyph

        return (
            glyph(text or " ", family, -size, weight, underline)
            if text
            else (0, glyph("M", family, -size, weight, underline)[1])
        )
    f = _face(family, size, weight)
    return round(f.getlength(text)), sum(f.getmetrics())


class Cursor:
    def __init__(self, c):
        self.name = {
            CURSOR_HAND: "hand2",
            CURSOR_WAIT: "watch",
            CURSOR_SIZENS: "sb_v_double_arrow",
            CURSOR_SIZEWE: "sb_h_double_arrow",
            CURSOR_SIZING: "fleur",
        }.get(c, "arrow")


_button_down_masks = {
    EVT_LEFT_DOWN: 256,
    EVT_LEFT_DCLICK: 256,
    EVT_MIDDLE_DOWN: 512,
    EVT_MIDDLE_DCLICK: 512,
    EVT_RIGHT_DOWN: 1024,
    EVT_RIGHT_DCLICK: 1024,
}
_button_up_masks = {EVT_LEFT_UP: 256, EVT_MIDDLE_UP: 512, EVT_RIGHT_UP: 1024}


_sequences = {
    "<Enter>": EVT_ENTER_WINDOW,
    "<Leave>": EVT_LEAVE_WINDOW,
    "<Motion>": EVT_MOTION,
    "<Button-1>": EVT_LEFT_DOWN,
    "<Button-2>": EVT_MIDDLE_DOWN,
    "<Button-3>": EVT_RIGHT_DOWN,
    "<ButtonRelease-1>": EVT_LEFT_UP,
    "<ButtonRelease-2>": EVT_MIDDLE_UP,
    "<ButtonRelease-3>": EVT_RIGHT_UP,
    "<Double-1>": EVT_LEFT_DCLICK,
    "<Double-2>": EVT_MIDDLE_DCLICK,
    "<Double-3>": EVT_RIGHT_DCLICK,
    "<MouseWheel>": EVT_MOUSEWHEEL,
    "<Button-4>": EVT_MOUSEWHEEL,
    "<Button-5>": EVT_MOUSEWHEEL,
    "<FocusIn>": EVT_SET_FOCUS,
    "<FocusOut>": EVT_KILL_FOCUS,
    "<KeyPress>": EVT_KEY_DOWN,
    "<KeyRelease>": EVT_KEY_UP,
}
_keys = {
    "slash": 47, "grave": 96, "asciitilde": 96, "percent": 53,
    **{"F" + str(Index): 339 + Index for Index in range(1, 13)},
    "~": 96, "%": 53,
    "Prior": WXK_PAGEUP,
    "Next": WXK_PAGEDOWN,
    "KP_Enter": WXK_NUMPAD_ENTER,
    "ISO_Left_Tab": WXK_TAB,
    "BackSpace": WXK_BACK,
    "Control_L": WXK_CONTROL,
    "Control_R": WXK_CONTROL,
}


class Window(EvtHandler):
    _top = False

    def __init__(self, parent=None, id=ID_ANY, pos=(-1, -1), size=(-1, -1), style=0, name="", title="", **kw):
        self._parent = parent
        self.transparent_text = kw.get("transparent", False)
        self._children = []
        if parent is not None:
            parent._children.append(self)
        self._style = style
        self._id = next(_ids) if id == ID_ANY else id
        self._rect = Rect(0, 0, 640 if self._top else 1, 480 if self._top else 1)
        self._min = Size(-1, -1)
        self._handlers = {}
        self._dead = self._frozen = self._queued = False
        self._visible = not self._top
        self._enabled = True
        self._sizer = self._containing = None
        self._font = Font()
        self._bg = parent.GetBackgroundColour() if parent else Colour("white")
        self._fg = Colour("black")
        self._cursor = Cursor(CURSOR_ARROW)
        self._images = []
        self._scroll = (0, 0)
        self._unit = (1, 1)

        self._virtual = Size(0, 0)
        self.app = GetApp()
        self.handle = next(_ids)
        self.z = next(self.app.z)
        self.app.nodes[self.handle] = self
        self.name = name
        self.title = title
        self.label = ""
        self.opacity = 255
        self.maximized = self.iconized = self.fullscreen = False
        self._last_image = None
        self.labels = []
        self.commands = []
        self.previous = self.placed = None
        self.extra = {}
        self._drawing = False
        self._vector_layer = None
        if self._top and self.app.top is None:
            self.app.top = self
        self._place()
        if tuple(pos) != (-1, -1):
            self.SetPosition(pos)
        if tuple(size) != (-1, -1):
            self._min = Size(size)
            self.SetSize(size)
        if not self._top:
            self._place()
        if parent:
            parent._emit(EVT_WINDOW_CREATE, source=self)

    def __bool__(self):
        return not self._dead

    def _input(self, k, e):

        if self._dead:
            return
        if not self.IsEnabled():
            return "break"
        sym = str(e.keysym)
        key = _keys.get(
            sym,
            globals().get("WXK_" + sym.upper(), ord(sym.upper()) if len(sym) == 1 and len(sym.upper()) == 1 else 0),
        )
        # Focus events have no state mask. They must
        # not overwrite the pointer state used by idle and drag callbacks.
        state = e.state if isinstance(e.state, int) else 0
        # Synthetic events may report the state before a press or release. Consumers
        # expect the button state after the transition.
        if k in _button_down_masks:
            state |= _button_down_masks[k]
        elif k in _button_up_masks:
            state &= ~_button_up_masks[k]
        cls = Event if k in (EVT_KEY_DOWN, EVT_KEY_UP) else MouseEvent
        event = cls(
            k,
            self._id,
            owner=self,
            x=e.x,
            y=e.y,
            state=state,
            delta=120 if e.num == 4 else -120 if e.num == 5 else e.delta,
            key=key,
            char=e.char,
            browser_tab=getattr(e, "browser_tab", False),
        )
        if hasattr(e, 'x_root') and hasattr(e, 'y_root'):
            event._Screen_Point = Point(e.x_root, e.y_root)
        if k not in (EVT_SET_FOCUS, EVT_KILL_FOCUS):
            self.app.last = event
        if k == EVT_KEY_UP:
            self.app.keys.discard(key)
        elif k == EVT_KILL_FOCUS:
            self.app.keys.clear()
        if k == EVT_KEY_DOWN:
            self.app.keys.add(key)
            target = self
            while target:
                if target._emit(EVT_CHAR_HOOK, **{a: getattr(event, a) for a in ("key", "char", "state")}):
                    return "break"
                target = target._parent
            if Dispatch_Text_Enter(self, key):
                return "break"
        if k == EVT_RIGHT_UP and EVT_CONTEXT_MENU in self._handlers:
            self._emit(EVT_CONTEXT_MENU, x=e.x_root, y=e.y_root)
        if k in (EVT_LEFT_DCLICK, EVT_RIGHT_DCLICK, EVT_MIDDLE_DCLICK) and k not in self._handlers:
            event.kind = {
                EVT_LEFT_DCLICK: EVT_LEFT_DOWN,
                EVT_RIGHT_DCLICK: EVT_RIGHT_DOWN,
                EVT_MIDDLE_DCLICK: EVT_MIDDLE_DOWN,
            }[k]
        if self.ProcessEvent(event) and k in (EVT_KEY_DOWN, EVT_KEY_UP, EVT_MOUSEWHEEL):
            return "break"

    def _emit(self, k, source=None, **kw):
        cls = (
            FocusEvent
            if k in (EVT_SET_FOCUS, EVT_KILL_FOCUS)
            else ContextMenuEvent
            if k == EVT_CONTEXT_MENU
            else Event
        )
        return self.ProcessEvent(cls(k, self._id, owner=source or self, **kw))

    def ProcessEvent(self, e):
        if not e.owner:
            e.owner = self
        for filt in tuple(GetApp().filters):
            if filt.FilterEvent(e) != -1:
                return True
        for fn, src in reversed(self._handlers.get(e.kind, [])[:]):
            if src is not None and src is not e.owner:
                continue
            e.skipped = False
            fn(e)
            if not e.skipped:
                return True
        return False

    def GetEventHandler(self):
        return self

    def Bind(self, k, fn, source=None, **kw):
        self._handlers.setdefault(k, []).append((fn, source))

    def Unbind(self, k, source=None, handler=None, **kw):
        old = self._handlers.get(k, [])
        self._handlers[k] = [
            (fn, src) for fn, src in old if (handler and handler != fn) or (source and src != source)
        ]
        return len(old) != len(self._handlers[k])

    kind = "panel"

    def delete(self, *a):
        self.commands = []

    def configure(self, bg):
        self._bg = Colour(bg)

    def find_all(self):
        return tuple(range(len(self.commands)))

    def create_image(self, x, y, image=None, **kw):
        if image is not None and image.width > 2 and image.height > 2:
            self._last_image = (x, y, image)
        self.commands.append(["im", x, y, self.app.image(image) if image is not None else None])
        return len(self.commands) - 1

    def create_text(self, x, y, text, font, fill, angle, **kw):
        self.commands.append(["text", x, y, text, font.spec(), fill, angle, font.metrics("linespace")])

    def shape(self, kind, pts, style):
        self.commands.append([kind, pts, style])

    def create_line(self, *p, **kw):
        self.shape("line", p, kw)

    def create_arc(self, *p, **kw):
        self.shape("arc", p, kw)

    def create_polygon(self, *p, **kw):
        self.shape("poly", p, kw)

    def create_rectangle(self, *p, **kw):
        self.shape("rect", p, kw)

    def create_oval(self, *p, **kw):
        self.shape("oval", p, kw)

    def packet(self):
        p = self._parent if not self._top else None
        x, y, w, h = self._rect
        if p:
            x -= p._scroll[0]
            y -= p._scroll[1]
        return dict(
            parent=p.handle if p else 0,
            kind=self.kind,
            r=(x, y, w, h),
            z=self.z,
            bg=str(self._bg) if self._bg.Alpha() else "transparent",
            fg=str(self._fg),
            font=self._font.spec(),
            visible=self._visible and not self.iconized,
            enabled=self._enabled,
            cursor=self._cursor.name,
            opacity=self.opacity,
            label=self.label,
            title=self.title,
            cmd=self.commands,
            **self.extra,
        )

    def dirty(self):
        if self:
            self.app.dirty[self.handle] = self

    def _place(self):
        old = self.placed
        self.placed = tuple(self._rect)
        self.dirty()
        if old and old != self.placed:
            if old[:2] != self.placed[:2]:
                CallAfter(self._notify, EVT_MOVE)
            if old[2:] != self.placed[2:]:
                CallAfter(self._notify, EVT_SIZE)
                self.Refresh()

    def _notify(self, k):
        if self:
            self._emit(k)

    def SetSize(self, *a, **kw):
        if len(a) == 1:
            a = tuple(a[0])
        if len(a) >= 4:
            self._rect.x, self._rect.y = map(int, a[:2])
            a = a[2:4]
        self._rect.width, self._rect.height = (max(1, int(i)) for i in a)
        self._place()
        self.Layout()

    SetClientSize = SetSize

    def SetPosition(self, p):
        self._rect.x, self._rect.y = map(int, p)
        self._place()

    def Move(self, *p):
        self.SetPosition(p[0] if len(p) == 1 else p)

    def GetPosition(self):
        return self._rect.GetPosition()

    def GetRect(self):
        return Rect(self._rect)

    def GetSize(self):
        return self._rect.GetSize()

    GetClientSize = GetSize

    def GetBestSize(self):
        req = self._sizer.GetMinSize() if self._sizer else self.GetSize()
        return Size(*(max(1, b if b > 0 else a) for a, b in zip(req, self._min)))

    def GetMinSize(self):
        return self._min

    def SetMinSize(self, p):
        self._min = Size(p)

    def SetMaxSize(self, p):
        self._max = Size(p)

    def GetScreenPosition(self):
        if self._top or not self._parent:
            return self.GetPosition()
        return self._parent.GetScreenPosition() + self.GetPosition() - self._parent._scroll

    def GetScreenRect(self):
        return Rect(self.GetScreenPosition(), self.GetSize())

    def ClientToScreen(self, *p):
        return self.GetScreenPosition() + Point(*p)

    def ScreenToClient(self, *p):
        return Point(*p) - self.GetScreenPosition()

    def SetToolTip(self, text):
        from .X_GUI import GUI
        from .X_Tooltip import _Tooltip_Widget, _Tooltip_Default

        if not hasattr(self, "tip"):
            self.tip = _Tooltip_Widget()
            self.tip._Widget_Alive = lambda: bool(self)
            self.tip._Widget = self
            self.tip._GUI = GUI._Instance
            for k, v in _Tooltip_Default.items():
                setattr(self.tip, "_" + k, v)
        self.tip._Tooltip = text
        self.tip._Tooltip_Apply()

    def UnsetToolTip(self):
        if hasattr(self, "tip"):
            self.SetToolTip(False)

    def SetName(self, name):
        self.name = name

    def GetName(self):
        return self.name

    def GetId(self):
        return self._id

    def GetHandle(self):
        return self.handle

    def GetParent(self):
        return self._parent

    def GetChildren(self):
        return list(self._children)

    def GetTopLevelParent(self):
        return GetTopLevelParent(self)

    def IsTopLevel(self):
        return self._top

    def IsDescendant(self, w):
        while w:
            if w is self:
                return True
            w = w.GetParent()
        return False

    def IsBeingDeleted(self):
        return self._dead

    def Reparent(self, p):
        if self._parent:
            self._parent._children.remove(self)
        self._parent = p
        if p:
            p._children.append(self)
        self.dirty()
        return True

    def SetSizer(self, s, *a):
        self._sizer = s
        s.owner = self
        self.Layout()

    def SetSizerAndFit(self, s):
        self.SetSizer(s)
        self.Fit()

    def Fit(self):
        if self._sizer:
            self.SetSize(self._sizer.GetMinSize())

    def GetSizer(self):
        return self._sizer

    def GetContainingSizer(self):
        return self._containing

    def Layout(self):
        if self._sizer:
            self._sizer.Layout()
        return True

    def Refresh(self, *a, **kw):
        self._queued = True
        self.dirty()

    def _paint(self):
        self._queued = False
        if not self or not self._visible or self._frozen:
            return
        if EVT_PAINT not in self._handlers:
            return
        self._last_image = None
        self.labels = []
        self.commands = []
        self._drawing = True
        self._vector_layer = None
        try:
            self._emit(EVT_PAINT)
            if self._vector_layer:
                from .X_WB_Windows import render

                i, size, bg, commands = self._vector_layer
                self.commands[i][3] = self.app.image(render(size, bg, commands))
        finally:
            self._drawing = False
            self._vector_layer = None

    def Update(self):
        if self._queued:
            self._paint()

    def Show(self, show=True):
        changed = self._visible != bool(show)
        self._visible = bool(show)
        if changed:
            self.Refresh()
            self._emit(EVT_SHOW, shown=show)
        return changed

    def Freeze(self):
        self._frozen = True

    def Thaw(self):
        self._frozen = False
        self.Refresh()

    ShowWithoutActivating = Show

    def Hide(self):
        return self.Show(False)

    def IsShown(self):
        return self._visible and not self._dead

    def IsShownOnScreen(self):
        return self.IsShown() and (self._top or not self._parent or self._parent.IsShownOnScreen())

    def Enable(self, b=True):
        self._enabled = bool(b)
        self.dirty()
        return True

    def Disable(self):
        return self.Enable(False)

    def IsEnabled(self):
        return self._enabled and (self._top or not self._parent or self._parent.IsEnabled())

    def SetBackgroundColour(self, c):
        self._bg = Colour(c)
        self.dirty()
        return True

    def GetBackgroundColour(self):
        return self._bg

    def SetForegroundColour(self, c):
        self._fg = Colour(c)
        self.dirty()
        return True

    def GetForegroundColour(self):
        return self._fg

    def SetFont(self, f):
        self._font = f
        self.dirty()
        return True

    def GetFont(self):
        return self._font

    def SetBackgroundStyle(self, v):
        self._background_style = v

    def SetDoubleBuffered(self, b):
        self._buffered = b

    def SetCanFocus(self, b):

        self.extra["focusable"] = bool(b)
        self.dirty()

    def EnableTouchEvents(self, mask):
        self.extra["touch"] = bool(mask)
        self.dirty()
        return True

    def HasFocus(self):
        return self.app.focus is self

    def SetFocus(self):
        if self.app.focus is not self:
            self.app.ops.append(["focus", self.handle, self.app.focus_epoch])
        self.focus(True)

    def focus(self, on):
        prev = self.app.focus
        if isinstance(self, TextCtrl):
            self.dirty()
        if prev and isinstance(prev, TextCtrl):
            prev.dirty()
        if on and self is not prev:
            self.app.focus = self
            if prev:
                prev._emit(EVT_KILL_FOCUS)
            self._emit(EVT_SET_FOCUS)
        elif not on and prev is self:
            self.app.focus = None
            self.app.keys.clear()
            self._emit(EVT_KILL_FOCUS)

    @staticmethod
    def FindFocus():
        return GetApp().focus

    def CaptureMouse(self):
        self.app.capture = self
        self.app.ops.append(["capture", self.handle])

    def ReleaseMouse(self):
        if self.HasCapture():
            self.app.capture = None
            self.app.ops.append(["capture", 0])

    def HasCapture(self):
        return self.app.capture is self

    @staticmethod
    def GetCapture():
        return GetApp().capture

    def SetCursor(self, c):
        self._cursor = c
        self.dirty()

    def GetCursor(self):
        return self._cursor

    def Raise(self):
        self.z = next(self.app.z)
        self.dirty()

    def Lower(self):
        self.z = -next(self.app.z)
        self.dirty()

    def GetContentScaleFactor(self):
        return 1

    GetDPIScaleFactor = GetContentScaleFactor

    def FromDIP(self, x):
        return x

    def GetWindowStyleFlag(self):
        return self._style

    def SetWindowStyleFlag(self, s):
        self._style = s

    def GetTitle(self):
        return self.title

    def SetTitle(self, t):
        self.title = str(t)
        self.dirty()

    def SetTransparent(self, v):
        self.opacity = v
        self.dirty()

    def SetIcon(self, i):
        if i and i.im:
            self.app.ops.append(["icon", self.app.image(i.im)])

    def SetIcons(self, b):
        if b.icons:
            self.SetIcon(b.icons[-1])

    def IsActive(self):
        return self.IsShownOnScreen() and (not self.app.focus or self.app.focus.GetTopLevelParent() is self)

    def IsMaximized(self):
        return self.maximized

    def Maximize(self, b=True):
        if b == self.maximized:
            return
        self.maximized = b
        if b:
            self.restore = tuple(self._rect)
        self.SetSize((0, 0, *self.app.screen) if b else self.restore)

    def Iconize(self, b=True):
        self.iconized = b
        self.dirty()
        self._emit(EVT_ICONIZE)

    def IsIconized(self):
        return self.iconized

    def ShowFullScreen(self, b=True, *a):
        self.fullscreen = b
        self.Maximize(b)
        self.app.ops.append(["fullscreen", b])

    def Centre(self):
        self.Move(*[(x - y) // 2 for x, y in zip(self.app.screen, self.GetSize())])

    Center = Centre

    def Close(self, *a):
        if not self._emit(EVT_CLOSE):
            self.Destroy()

    def Destroy(self):
        if not self:
            return
        self.ReleaseMouse()
        self.focus(False)
        self._dead = True
        self.app.nodes.pop(self.handle, None)
        self.app.dirty[self.handle] = None
        if self._parent and self in self._parent._children:
            self._parent._children.remove(self)
        if self._containing:
            self._containing.Detach(self)
        for c in list(self._children):
            c.Destroy()
        self._emit(EVT_WINDOW_DESTROY)
        if self._visible and not self._top:
            self._visible = False
            self._emit(EVT_SHOW, shown=False)
        self._handlers.clear()

    def SetLabel(self, v):
        self.label = str(v)
        self.dirty()

    def GetLabel(self):
        return self.label

    def GetTextExtent(self, t):
        return ClientDC(self).GetTextExtent(t)

    @staticmethod
    def Ellipsize(text, dc, mode, width):
        if dc.GetTextExtent(text).width <= width:
            return text
        suffix = "..."
        lo, hi = 0, len(text)
        while lo < hi:
            n = (lo + hi + 1) // 2
            if dc.GetTextExtent(text[:n] + suffix).width <= width:
                lo = n
            else:
                hi = n - 1
        return text[:lo] + suffix if dc.GetTextExtent(suffix).width <= width else ""

    def SetScrollRate(self, x, y):
        self._unit = (max(1, x), max(1, y))

    def SetVirtualSize(self, *a):
        self._virtual = Size(*a)

    def GetVirtualSize(self):
        return self._virtual

    def GetViewStart(self):
        return Point(*(int(x / y) for x, y in zip(self._scroll, self._unit)))

    def GetScrollPixelsPerUnit(self):
        return self._unit

    def Scroll(self, x, y):
        self._scroll = tuple(
            min(max(0, v - s), a * b) if a >= 0 else prev
            for a, b, v, s, prev in zip((x, y), self._unit, self._virtual, self.GetSize(), self._scroll)
        )
        for w in self._children:
            w._place()
        self.Refresh()

    def ShowScrollbars(self, x, y):
        self._bars = x, y

    def SetupScrolling(self, **kw):
        self.SetScrollRate(kw.get("rate_x", 1), kw.get("rate_y", 1))

    def PopupMenu(self, menu, *a):
        p = self.ClientToScreen(*a) if a else GetMousePosition()
        menu.show(self, p)


Panel = Control = ScrolledWindow = Window


class ScrolledPanel(Window):
    def SetupScrolling(self, **kw):
        super().SetupScrolling(**kw)
        self.Bind(EVT_MOUSEWHEEL, self._wheel)
        self.extra["scrollarea"] = True
        self._vertical = kw.get("scroll_y", True)
        self.Layout()

    def Layout(self):
        if not self._sizer or not hasattr(self, "_vertical"):
            return super().Layout()
        width, height = self.GetClientSize()
        content = max(height, self._sizer.GetMinSize().height) if self._vertical else height
        step = self._unit[1]
        if content > height:
            width = max(1, width - 17)
            content = math.ceil(content / step) * step
        self.extra["extent"] = content
        self.extra["scrollunit"] = step
        self.SetVirtualSize(width, content)
        self._sizer.Layout(Rect(0, 0, max(width, self._sizer.GetMinSize().width), content))
        self.Scroll(0, math.ceil(self._scroll[1] / step))
        return True

    def Scroll(self, x, y):
        super().Scroll(x, y)
        self.extra["scrolltop"] = self._scroll[1]

    def _wheel(self, e):
        self.Scroll(-1, max(0, self.GetViewStart().y - int(e.GetWheelRotation() / 120) * 3))


class Frame(Window):
    _top = True

    def GetClientSize(self):
        size = self.GetSize()
        if (
            type(self) is Frame
            and self._parent is None
            and not (self.maximized or self.fullscreen)
            and sys.platform == "win32"
            and not getattr(self.app.gui, "_Use_Client_Area", False)
        ):
            import ctypes

            rect = (ctypes.c_long * 4)()
            style = 0x00CF0000 if self._style & RESIZE_BORDER else 0x00CA0000
            if ctypes.windll.user32.AdjustWindowRectEx(rect, style, False, 0):
                return Size(max(1, size.width + rect[0] - rect[2]), max(1, size.height + rect[1] - rect[3]))
        return size

    def packet(self):
        data = super().packet()
        data["r"] = (*data["r"][:2], *self.GetClientSize())
        return data

    kind = "frame"


class LogNull:
    pass


class PopupWindow(Frame):
    def __init__(self, parent, style=BORDER_NONE):
        super().__init__(parent, style=style)

    def Position(self, point, size):
        """Place beside the anchor and flip at the edges of its display."""
        index = Display.GetFromPoint(point)
        area = Display(index if index != NOT_FOUND else 0).GetClientArea()
        w, h = self.GetSize()
        x, y = point
        y += size[1]
        if x + w > area.Right + 1:
            x += size[0] - w
        if y + h > area.Bottom + 1:
            y = point[1] - h
        self.SetPosition((max(area.x, min(x, area.Right + 1 - w)), max(area.y, min(y, area.Bottom + 1 - h))))


class BoxSizer:
    def __init__(self, orient=VERTICAL, *a, **kw):
        self.vertical = orient == VERTICAL
        self.items = []
        self.owner = None

    def Add(self, w, proportion=0, flag=0, border=0, **kw):
        self.items.append((w, proportion, flag, border))
        if isinstance(w, Window):
            w._containing = self
        if self.owner:
            self.Layout()
        return w

    def GetItem(self, child):
        for i, (w, p, f, b) in enumerate(self.items):
            if child is w:
                owner = self

                class Item:
                    def SetBorder(self, b):
                        owner.items[i] = (w, p, f, b)

                return Item()

    def Clear(self, delete_windows=False):
        previous, self.items = self.items, []
        if hasattr(self, "cells"):
            self.cells.clear()
        for child, *_ in previous:
            if isinstance(child, Window):
                child._containing = None
                if delete_windows and child:
                    child.Destroy()
            elif isinstance(child, BoxSizer):
                child.Clear(delete_windows)
        if self.owner:
            self.Layout()

    def AddSpacer(self, s):
        self.Add((s, s))

    def AddStretchSpacer(self, p=1):
        self.Add((0, 0), p)

    def Detach(self, w):
        self.items = [i for i in self.items if i[0] is not w]
        w._containing = None

    def _sizes(self):
        for w, p, f, b in self.items:
            if isinstance(w, Window) and not w.IsShown():
                continue
            size = w if isinstance(w, tuple) else w.GetBestSize() if isinstance(w, Window) else w.GetMinSize()
            leading = tuple(b if f & (ALL | side) else 0 for side in (LEFT, TOP))
            trailing = tuple(b if f & (ALL | side) else 0 for side in (RIGHT, BOTTOM))
            yield w, p, f, leading, trailing, size

    def Fit(self, window):
        minimum = self.GetMinSize()
        size = Size(*(max(a, b) for a, b in zip(minimum, window.GetMinSize())))
        window.SetClientSize(size)
        return size

    def GetMinSize(self):
        j = int(self.vertical)
        items = list(self._sizes())
        return Size(
            *[
                (sum if i == j else max)([s[i] + lo[i] + hi[i] for w, p, f, lo, hi, s in items] or [1])
                for i in range(2)
            ]
        )

    def Layout(self, rect=None):
        if rect is None:
            if not self.owner:
                return
            rect = Rect((0, 0), self.owner.GetClientSize())
        j = int(self.vertical)
        k = 1 - j
        sizes = list(self._sizes())
        spare = max(0, rect[j + 2] - sum(lo[j] + hi[j] + (0 if p else s[j]) for w, p, f, lo, hi, s in sizes))
        total = sum(p for w, p, f, lo, hi, s in sizes)
        offset = rect[j]
        for w, p, f, lo, hi, s in sizes:
            offset += lo[j]
            length = round(spare * p / total) if p else s[j]
            if p:
                total -= p
                spare -= length
            space = max(0, rect[k + 2] - lo[k] - hi[k])
            cross = space if f & EXPAND else s[k]
            start = rect[k] + lo[k]
            if f & ALIGN_CENTER or (k == 1 and f & ALIGN_CENTER_VERTICAL):
                start += (space - cross) // 2
            elif f & (ALIGN_BOTTOM if k else ALIGN_RIGHT):
                start += space - cross
            box = Rect(start, offset, cross, length) if j else Rect(offset, start, length, cross)
            if isinstance(w, BoxSizer):
                w.Layout(box)
            elif isinstance(w, Window) and w and w.GetRect() != box:
                w.SetSize(box)
            offset += length + hi[j]


class Image:
    def __init__(self, source=None, h=None, *a):
        self.im = None
        if isinstance(source, Image):
            self.im = source.im
        elif isinstance(source, PIL.Image):
            self.im = source
        elif isinstance(source, int):
            self.im = PIL.new("RGBA", (source, h))
        elif source is not None:
            self.im = PIL.open(source).convert("RGBA")

    def IsOk(self):
        return self.im is not None

    def GetWidth(self):
        return self.im.width

    def GetHeight(self):
        return self.im.height

    def GetSize(self):
        return Size(self.im.size)

    def Scale(self, w, h, *args):
        return Image(self.im.resize((w, h), PIL.Resampling.LANCZOS))

    def SetData(self, d):
        self.im = PIL.frombytes("RGB", self.im.size, bytes(d)).convert("RGBA")

    def SetAlpha(self, d):
        self.im.putalpha(PIL.frombytes("L", self.im.size, bytes(d)))

    def GetData(self):
        return self.im.convert("RGB").tobytes()

    def GetAlpha(self):
        return self.im.getchannel("A").tobytes()

    def HasAlpha(self):
        return "A" in self.im.getbands()

    def Paste(self, img, x, y):
        self.im.alpha_composite(img.im, (x, y))

    def ConvertToImage(self):
        return Image(self.im)

    def CopyFromBitmap(self, b):
        self.im = b.im

    @classmethod
    def FromBufferRGBA(cls, w, h, d):
        return cls(PIL.frombytes("RGBA", (w, h), bytes(d)))

    @classmethod
    def FromBuffer(cls, w, h, d):
        return cls(PIL.frombytes("RGB", (w, h), bytes(d)).convert("RGBA"))


Bitmap = Icon = Image
NullBitmap = Bitmap()


class IconBundle:
    def __init__(self):
        self.icons = []

    def AddIcon(self, i):
        self.icons.append(i)


class Path:
    def __init__(self):
        self.points = []

    def MoveToPoint(self, x, y):
        self.points.append((x, y))

    AddLineToPoint = MoveToPoint

    def CloseSubpath(self):
        self.points.append(self.points[0])


class DC:
    def __init__(self, w=None, *a):
        self.w = w if isinstance(w, Window) else None
        self.c = self.w
        self.font = self.w.GetFont() if self.w else Font()
        self.bg = self.w.GetBackgroundColour() if self.w else Colour("white")
        self.fg = self.w.GetForegroundColour() if self.w else Colour("black")
        self.pen = Pen("black")
        self.brush = TRANSPARENT_BRUSH
        self.clip = None
        self.SelectObject(w if isinstance(w, Bitmap) else NullBitmap)

    @staticmethod
    def Create(dc):
        return dc

    def SelectObject(self, b):
        self.bitmap = b.im

    def SetBackground(self, b):
        self.bg = b.color

    def SetBackgroundMode(self, m):
        self.mode = m

    def SetPen(self, p):
        self.pen = p

    def SetBrush(self, b):
        self.brush = b

    def SetFont(self, f, *args):
        self.font = f
        if args:
            self.fg = args[0]

    def SetTextForeground(self, c):
        self.fg = c

    def SetTextBackground(self, c):
        self.textbg = c

    def _symbol(self, t, paint=False):
        if (
            sys.platform == "win32"
            and isinstance(t, str)
            and len(t) == 1
            and 0x2190 <= ord(t) <= 0x2BFF
            and self.font.size < 0
        ):
            from .X_WB_Windows import glyph

            colors = (self.fg.Get(), self.bg.Get()) if paint else ()
            return glyph(t, self.font.family, self.font.size, self.font.weight, self.font.underline, *colors)

    def GetTextExtent(self, t):
        symbol = self._symbol(t)
        if symbol is not None:
            return Size(*symbol)
        f = self.font.native()
        return Size(f.measure(str(t)), f.metrics("linespace"))

    def GetPartialTextExtents(self, t):
        return [self.font.native().measure(t[:i]) for i in range(1, len(t) + 1)]

    def GetMultiLineTextExtent(self, t):
        f = self.font.native()
        lines = str(t).split("\n")
        return Size(max(f.measure(line) for line in lines), len(lines) * f.metrics("linespace"))

    def GetPPI(self):
        return Size(*[96] * 2)

    def GetUserScale(self):
        return (1.0, 1.0)

    def Clear(self):
        if self.c:
            self.c.delete("all")
            self.w._vector_layer = None
            self.c._bg = Colour(self.bg)
            self.w._images.clear()
        if self.bitmap:
            self.bitmap.paste(str(self.bg), (0, 0, *self.bitmap.size))

    def SetClippingRegion(self, *a):
        self.clip = Rect(*a)

    def DestroyClippingRegion(self):
        self.clip = None

    def DrawText(self, t, x, y):
        self.DrawRotatedText(t, x, y, 0)

    def DrawRotatedText(self, t, x, y, angle):
        if not self.c or not str(t):
            return
        if self.clip:
            if x > self.clip.GetRight() or y > self.clip.GetBottom():
                return
            if x + self.GetTextExtent(t).width > self.clip.GetRight():
                lo, hi = 0, len(t)
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if x + self.GetTextExtent(t[:mid]).width <= self.clip.GetRight() + 1:
                        lo = mid
                    else:
                        hi = mid - 1
                t = t[:lo]
        if not angle:
            symbol = self._symbol(t, True)
            if isinstance(symbol, PIL.Image):
                self.DrawBitmap(Bitmap(symbol), x, y)
                return
        self.w.labels.append(str(t))
        if sys.platform == "win32" and not angle and "\n" not in str(t) and len(str(t)) <= 256:
            from .X_WB_Windows import glyph

            family, size, weight, underline = self.font.spec()
            bg = self.bg.Get()
            if self.w._last_image:
                ix, iy, im = self.w._last_image
                if 0 <= x - ix < im.width and 0 <= y - iy < im.height:
                    val = im.getpixel((int(x - ix), int(y - iy)))
                    if isinstance(val, tuple) and (len(val) == 3 or val[3] == 255):
                        bg = val[:3]
            for cmd in reversed(self.c.commands[-16:]):
                if cmd[0] == "rect" and cmd[2].get("fill"):
                    l, top, r, bottom = cmd[1]
                    if l <= x < r and top <= y < bottom:
                        bg = Colour(cmd[2]["fill"]).Get()
                        break
            if self.w._vector_layer and self.w.commands[-1][0] != "rect":
                for shape, coords, fill, stroke, width in reversed(self.w._vector_layer[3]):
                    if (
                        shape == "round"
                        and fill
                        and coords[0] <= x < coords[0] + coords[2]
                        and coords[1] <= y < coords[1] + coords[3]
                    ):
                        bg = tuple(fill[:3])
                        break
            if getattr(self, "text_background", None) is not None:
                bg = self.text_background.Get()
            on_shape = getattr(self, "text_background", None) is not None
            pad = 2 if on_shape else 1
            edge = getattr(self, "text_edge", None)
            if edge:
                edge = (int(edge[0] - x), edge[1].Get())
            text = glyph(str(t), family, -size, weight, underline, self.fg.Get(), bg, pad, self.w.transparent_text, edge)
            if isinstance(text, PIL.Image):
                if on_shape:
                    # Adjacent labels can overlap. Only composite the glyph itself.
                    from PIL import ImageChops

                    ink = ImageChops.difference(text, PIL.new("RGB", text.size, bg))
                    r, g, b = ink.split()
                    alpha = ImageChops.lighter(r, ImageChops.lighter(g, b)).point([0] + [255] * 255)
                    text = text.copy()
                    text.putalpha(alpha)
                self.c.create_image(x - pad, y, image=text)
                return
        self.c.create_text(x, y, text=str(t), anchor="nw", font=self.font.native(), fill=str(self.fg), angle=angle)

    def DrawLabel(self, t, r, alignment=0, *a):
        w, h = self.GetTextExtent(t)
        x, y, rw, rh = r
        self.DrawText(
            t,
            x + ((rw - w) // 2 if alignment & ALIGN_CENTER else rw - w if alignment & ALIGN_RIGHT else 0),
            y + ((rh - h) // 2 if alignment & (ALIGN_CENTER | ALIGN_CENTER_VERTICAL) else 0),
        )

    def DrawBitmap(self, b, x, y, *args):
        if self.bitmap:
            self.bitmap.alpha_composite(b.im, (int(x), int(y)))
        if self.c:
            photo = b.im
            self.w._images.append(photo)
            self.c.create_image(x, y, image=photo, anchor="nw")

    def _style(self):
        return dict(
            fill=str(self.brush.color) if self.brush.color.Alpha() else "",
            outline=str(self.pen.color) if self.pen.color.Alpha() else "",
            width=self.pen.width,
        )

    def DrawRectangle(self, *args):
        x, y, w, h = Rect(*args)
        if self.c:
            # Center the trailing stroke on the last visible pixel.
            inset = int(bool(self.pen.color.Alpha() and self.pen.width))
            if w > 0 and h > 0:
                self.c.create_rectangle(x, y, x + w - inset, y + h - inset, **self._style())
        if self.bitmap and w > 0 and h > 0:
            ImageDraw.Draw(self.bitmap).rectangle((x, y, x + w - 1, y + h - 1), fill=str(self.brush.color))

    def _raster(self, kind, x, y, w, h, data=None):
        if sys.platform != "win32" or not self.c or self.pen.style in (PENSTYLE_DOT, PENSTYLE_SHORT_DASH):
            return False
        from .X_WB_Windows import raster

        if kind == "oval" or (kind == "round" and not self.pen.color.Alpha()):
            w += 1
            h += 1
        padding = self.pen.width // 2 + 1 if self.pen.color.Alpha() else 0
        w, h = int(w) + 2 * padding, int(h) + 2 * padding
        if min(w, h) <= 0 or w * h > 4000000:
            return False
        fill = self.brush.color.rgba if kind != "line" else None
        image = raster(kind, w, h, padding, data, fill, self.pen.color.rgba, self.pen.width)
        self.DrawBitmap(Bitmap(image), x - padding, y - padding)
        return True

    def _points(self, kind, vertices):
        if sys.platform != "win32" or not self.c or len(vertices) < 2:
            return False
        xs, ys = zip(*vertices)
        left, top = int(min(xs)), int(min(ys))
        data = tuple(v for x, y in vertices for v in (int(x) - left, int(y) - top))
        return self._raster(kind, left, top, int(max(xs)) - left + 1, int(max(ys)) - top + 1, data)

    def DrawRoundedRectangle(self, *args):
        x, y, w, h, r = (*args[0], args[1]) if len(args) == 2 else args
        if r > 0 and self._raster("round", x, y, w, h, int(2 * r)):
            return
        if not self.c:
            return
        # As with rectangles, the outlined boundary ends on the last pixel.
        inset = int(bool(self.pen.color.Alpha() and self.pen.width))
        r = min(r, (w - inset) / 2, (h - inset) / 2)
        if r < 1:
            return self.DrawRectangle(x, y, w, h)
        w -= inset
        h -= inset
        pts = []
        for cx, cy, start in [
            (x + w - r, y + r, -90),
            (x + w - r, y + h - r, 0),
            (x + r, y + h - r, 90),
            (x + r, y + r, 180),
        ]:
            for i in range(start, start + 91, 15):
                pts.extend([cx + r * math.cos(math.radians(i)), cy + r * math.sin(math.radians(i))])
        self.c.create_polygon(pts, **self._style())

    def DrawEllipse(self, x, y, w, h):
        if self.c:
            if not self._raster("oval", x, y, w, h):
                self.c.create_oval(x, y, x + w, y + h, **self._style())

    def DrawCircle(self, x, y, r):
        self.DrawEllipse(x - r, y - r, 2 * r, 2 * r)

    def DrawEllipticArc(self, x, y, w, h, start, end):
        if self.c:
            self.c.create_arc(
                x,
                y,
                x + w,
                y + h,
                start=start,
                extent=end - start,
                style="arc",
                outline=str(self.pen.color),
                width=self.pen.width,
            )

    def DrawLine(self, *a):
        if self.c and self.pen.color.Alpha():
            if (
                sys.platform == "win32"
                and self.pen.style == PENSTYLE_SHORT_DASH
                and self.pen.width == 1
                and len(a) == 4
                and not isinstance(a[0], (tuple, list))
            ):
                x1, y1, x2, y2 = a
                length = math.hypot(x2 - x1, y2 - y1)
                if 0 < length <= 8192:
                    dx, dy = (x2 - x1) / length, (y2 - y1) / length
                    for start in range(0, math.ceil(length), 4):
                        end = min(length, start + 3)
                        p = round(x1 + dx * start), round(y1 + dy * start)
                        q = round(x1 + dx * end), round(y1 + dy * end)
                        if p != q:
                            self.c.create_line(*p, *q, fill=str(self.pen.color), directed=True)
                    return
            if sys.platform == "win32" and self.pen.width > 1:
                vertices = a if isinstance(a[0], (tuple, list, Point)) else list(zip(a[::2], a[1::2]))
                if self._points("line", vertices):
                    return
            self.c.create_line(
                *a,
                fill=str(self.pen.color),
                capstyle="round" if self.pen.width > 2 else "butt",
                width=self.pen.width,
                dash=(3, 1)
                if self.pen.style == PENSTYLE_SHORT_DASH
                else (2, 3)
                if self.pen.style == PENSTYLE_DOT
                else (),
            )

    def DrawLines(self, pts, *a):
        if len(pts) > 1:
            self.DrawLine(*pts)

    def DrawPolygon(self, pts, *a):
        if self.c and len(pts) > 2:
            if not self._points("polygon", pts):
                self.c.create_polygon(*pts, **self._style())

    def CreatePath(self):
        return Path()

    def FillPath(self, p):
        self.DrawPolygon(p.points)

    def StrokePath(self, p):
        self.DrawLines(p.points)


class GraphicsContext(DC):
    """Render smooth control outlines in a small local RGBA buffer."""

    @classmethod
    def Create(cls, dc):
        context = cls.__new__(cls)
        context.__dict__.update(dc.__dict__)
        return context

    def _vector(self, kind, coordinates):
        if sys.platform != "win32" or not self.c or not getattr(self.w, "_drawing", False):
            return False
        size = tuple(self.w.GetClientSize())
        if min(size) < 1 or size[0] * size[1] > 16000000:
            return False
        layer = self.w._vector_layer
        if layer is None:
            if self.c.find_all():
                return False
            layer = self.w._vector_layer = (self.c.create_image(0, 0, anchor="nw"), size, self.bg.Get(), [])
        elif self.c.find_all() != (layer[0],):
            return False
        layer[3].append(
            (
                kind,
                coordinates,
                self.brush.color.rgba if kind != "stroke" else None,
                self.pen.color.rgba if kind != "fill" else None,
                self.pen.width,
            )
        )
        return True

    def DrawRectangle(self, *args):
        box = tuple(Rect(*args))
        if not self._vector("round", (*box, 0)):
            super().DrawRectangle(*args)

    def StrokePath(self, path):
        if len(path.points) > 1 and not self._vector("stroke", path.points):
            super().StrokePath(path)

    def DrawEllipse(self, x, y, w, h):
        if w > 0 and h > 0 and self._vector("ellipse", (x, y, w, h)):
            return
        self._smooth(x, y, w, h, None)

    def DrawRoundedRectangle(self, *args):
        values = (*args[0], args[1]) if len(args) == 2 else args
        if min(values[2:4]) > 0 and self._vector("round", values):
            return
        self._smooth(*values)

    def FillPath(self, path):
        if len(path.points) < 3:
            return
        if self._vector("fill", path.points):
            return
        xs, ys = zip(*path.points)
        x, y = math.floor(min(xs)), math.floor(min(ys))
        w, h = math.ceil(max(xs)) - x, math.ceil(max(ys)) - y
        if not w or not h or w * h > 150000:
            return super().FillPath(path)
        scale = 8 if w * h < 50000 else 4
        outline = [(round((a - x) * scale), round((b - y) * scale)) for a, b in path.points]
        image = PIL.new("RGBA", (w * scale, h * scale))
        ImageDraw.Draw(image).polygon(outline, fill=self.brush.color.rgba)
        self.DrawBitmap(Bitmap(image.resize((w, h), PIL.Resampling.BOX)), x, y)

    def _smooth(self, x, y, w, h, radius):
        if w <= 0 or h <= 0:
            return
        stroke = self.pen.width if self.pen.color.Alpha() else 0
        half = stroke / 2
        left, top = math.floor(x - half), math.floor(y - half)
        width = math.ceil(x + w + half) - left
        height = math.ceil(y + h + half) - top
        if width * height > 150000:
            if radius is None:
                return super().DrawEllipse(x, y, w, h)
            return super().DrawRoundedRectangle(x, y, w, h, radius)
        scale = 8 if width * height < 30000 else 4
        image = PIL.new("RGBA", (width * scale, height * scale))
        draw = ImageDraw.Draw(image)
        bounds = (
            round((x - left - half) * scale),
            round((y - top - half) * scale),
            round((x - left + w + half) * scale) - 1,
            round((y - top + h + half) * scale) - 1,
        )
        if bounds[2] < bounds[0] or bounds[3] < bounds[1]:
            return
        style = dict(
            fill=self.brush.color.rgba, outline=self.pen.color.rgba if stroke else None, width=stroke * scale
        )
        if radius is None:
            draw.ellipse(bounds, **style)
        else:
            draw.rounded_rectangle(bounds, max(0, round((radius + half) * scale)), **style)
        self.DrawBitmap(Bitmap(image.resize((width, height), PIL.Resampling.BOX)), left, top)


ClientDC = PaintDC = AutoBufferedPaintDC = BufferedPaintDC = MemoryDC = ScreenDC = DC


def GCDC(dc):
    return dc


def wordwrap(t, width, dc, *a, **kw):
    return "\n".join(
        textwrap.fill(line, max(1, int(width / max(1, dc.GetTextExtent("M")[0])))) for line in t.split("\n")
    )


class TextCtrl(Window):
    kind = "input"

    def __init__(self, parent, id=ID_ANY, value="", **kw):
        super().__init__(parent, id, **kw)
        self._modified = False
        self.multi = bool(self._style & TE_MULTILINE)
        self.history = []
        self.future = []
        self.extra.update(
            value=str(value),
            selection=(0, 0),
            selection_id=0,
            rev=0,
            multi=self.multi,
            editable=not bool(self._style & TE_READONLY),
            password=bool(self._style & TE_PASSWORD),
            margin=(1, 0),
            line=0,
            offset=0,
            styles=[],
        )

    def GetBestSize(self):
        return Size(
            max(self._min.width, 113 if self._min.width < 0 else 1),
            max(self._min.height, self._font.metrics("linespace") + 4),
        )

    def packet(self):
        d = super().packet()
        d["lh"] = self._font.metrics("linespace")
        d["border"] = bool(self._style & BORDER_SIMPLE)
        d["align"] = "center" if self._style & TE_CENTER else "right" if self._style & TE_RIGHT else "left"
        if sys.platform == "win32":
            self.commands = []
            if (
                (not self.HasFocus() or (not self.multi and not d["offset"] and len(d["value"]) <= 256))
                and d["value"]
                and not d["password"]
                and "gutter" not in d
                and not d.get("wrap")
                and self.kind == "input"
            ):
                self._raster_text(d)
            d["cmd"] = self.commands
        return d

    def _raster_text(self, d):
        # Keep the real input selectable and use desktop metrics for the displayed line.
        from .X_WB_Windows import glyph

        family, px, weight, under = d["font"]
        line_height = d["lh"]
        width, height = self.GetClientSize()
        if width * height > 4000000:
            return
        lines = d["value"].split("\n")
        first = d["line"]
        last = min(len(lines), first + math.ceil(height / line_height))
        bg = self._bg.Get()
        gutter = d.get("gutter", 0)
        if gutter:
            self.create_rectangle(0, 0, gutter, height - (17 if d.get("hbar") else 0), fill=d.get("gutbg", d["bg"]))
        start = sum(len(v) + 1 for v in lines[:first])
        styles = iter(d["styles"])
        span = next(styles, None)
        for n in range(first, last):
            line = lines[n]
            if len(line) > 4096:
                self.commands = []
                return
            base = 0 if self.multi else (1 if d["border"] else max(0, (height - line_height) // 2))
            y = base + (n - first) * line_height
            if gutter:
                value = str(n + 1)
                img = glyph(
                    value,
                    family,
                    -px,
                    weight,
                    under,
                    Colour(d.get("gutfg", d["fg"])).Get(),
                    Colour(d.get("gutbg", d["bg"])).Get(),
                    1,
                )
                if isinstance(img, PIL.Image):
                    self.create_image(gutter - img.width - 2, y, image=img)
            x = d["margin"][0] + gutter - d["offset"]
            if d["border"]:
                x = 4
            if d["align"] == "center":
                x = (width - self._font.measure(line)) // 2
            if d["align"] == "right":
                x = width - self._font.measure(line) - x
            if not self.multi and not d["styles"] and not d["offset"] and x >= 0:
                end = x + self._font.measure(line)
                if end < width - int(d["border"]):
                    d["endCaret"] = [end, y]
            pos = start
            while pos < start + len(line):
                while span and span[1] <= pos:
                    span = next(styles, None)
                stop = start + len(line)
                fg = self._fg.Get()
                w = weight
                if span:
                    if pos < span[0]:
                        stop = min(stop, span[0])
                    else:
                        stop = min(stop, span[1])
                        fg = Colour(span[2]).Get()
                        if len(span) > 4:
                            w = span[4]
                part = line[pos - start : stop - start].expandtabs(d.get("tab", 4))
                pad = 1
                if part:
                    img = glyph(part, family, -px, w, under, fg, bg, pad)
                    if isinstance(img, PIL.Image):
                        if x + img.width > 0:
                            if gutter:
                                # Preserve overhangs without covering adjacent runs or the line-number margin.
                                img = img.convert("RGBA")
                                for row in range(img.height):
                                    for edge in (0, img.width - 1):
                                        if x - pad + edge < gutter or img.getpixel((edge, row))[:3] == tuple(bg):
                                            img.putpixel((edge, row), (0, 0, 0, 0))
                            self.create_image(x - pad, y, image=img)
                        x += img.width - 2 * pad
                pos = stop
                if x >= width:
                    break
            start += len(line) + 1

    def GetValue(self):
        return self.extra["value"]

    GetText = GetValue

    def ChangeValue(self, s):
        self.extra.update(value=str(s), selection=(0, 0), styles=[])
        self.DiscardEdits()
        self.dirty()

    def SetValue(self, s):
        self.ChangeValue(s)
        self._change()

    def _change(self):
        self._emit(EVT_TEXT)

    def edit(self, v, sel, rev):
        if not self.IsEditable():
            return
        old = self.GetValue()
        self.extra.update(value=v, selection=sel, rev=rev)
        if old != v:
            self.history = (self.history + [old])[-80:]
            self.future = []
            self.SetModified(True)
            self._change()
        self.dirty()

    def Undo(self):
        if self.history:
            self.future.append(self.GetValue())
            self.SetValue(self.history.pop())

    def Redo(self):
        if self.future:
            self.history.append(self.GetValue())
            self.SetValue(self.future.pop())

    def SetEditable(self, b):
        self.extra["editable"] = bool(b)
        self.dirty()

    def IsEditable(self):
        return self.extra["editable"]

    def SetHintColour(self, Color):
        self.extra["hint_color"] = str(Color)
        self.dirty()

    def SetHint(self, t):
        self.extra["hint"] = t
        self.dirty()

    def SetInsertionPoint(self, i):
        self.SetSelection(i, i)

    def SetInsertionPointEnd(self):
        self.SetInsertionPoint(self.GetLastPosition())

    def GetInsertionPoint(self):
        return self.GetSelection()[1]

    def GetSelection(self):
        return tuple(self.extra["selection"])

    def GetSelectedText(self):
        return self.GetValue()[slice(*self.GetSelection())]

    def SetSelection(self, a, b):
        self.extra["selection_id"] += 1
        self.extra["selection"] = (max(0, a), self.GetLastPosition() if b < 0 else b)
        self.dirty()

    def SelectAll(self):
        self.SetSelection(0, -1)

    def Replace(self, a, b, text):
        v = self.GetValue()
        self.edit(v[:a] + text + v[b:], (a + len(text),) * 2, self.extra["rev"])

    def WriteText(self, t):
        self.Replace(*self.GetSelection(), t)

    def AppendText(self, t):
        self.Replace(len(self.GetValue()), len(self.GetValue()), t)

    def GetLastPosition(self):
        return len(self.GetValue())

    def GetNumberOfLines(self):
        return 1 + self.GetValue().count("\n")

    def FirstVisibleLine(self):
        return self.extra["line"]

    def ScrollToLine(self, n):
        self.extra["line"] = max(0, int(n))
        self.dirty()

    def SetScrollPos(self, axis, n, *args):
        if axis == VERTICAL:
            self.ScrollToLine(n)
        else:
            self.extra["offset"] = n
            self.dirty()

    def SetDefaultStyle(self, attr):
        self.attr = attr

    def SetStyle(self, start, end, attr):
        self.extra["styles"] = self.extra["styles"] + [(start, end, str(attr.fg), str(attr.bg))]
        self.dirty()

    def SetMargins(self, x, y):
        self.extra["margin"] = (x, y)
        self.dirty()

    def XYToPosition(self, x, y):
        return sum(len(line) + 1 for line in self.GetValue().split("\n")[:y]) + x

    def PositionToXY(self, i):
        v = self.GetValue()[:i]
        return True, len(v.split("\n")[-1]), v.count("\n")

    def ShowPosition(self, i):
        self.ScrollToLine(self.PositionToXY(i)[-1])

    SetOwnForegroundColour = Window.SetForegroundColour
    SetOwnBackgroundColour = Window.SetBackgroundColour

    def SetModified(self, b):
        self._modified = b

    def IsModified(self):
        return self._modified

    def DiscardEdits(self):
        self._modified = False


class StaticText(Window):
    kind = "label"

    def packet(self):
        data = super().packet()
        if self.kind == "label" and sys.platform == "win32":
            self.commands = []
            dc = ClientDC(self)
            dc.SetTextForeground(self._fg)
            for i, line in enumerate(self.label.splitlines()):
                if line:
                    dc.DrawText(line, 0, i * self._font.metrics("linespace"))
            data["cmd"] = self.commands
            data["label"] = ""
        return data

    def __init__(self, parent, id=-1, label="", **kw):
        super().__init__(parent, id, **kw)
        self.SetLabel(label)

    def GetBestSize(self):
        wh = ClientDC(self).GetMultiLineTextExtent(self.label)
        # Windows static labels reserve an extra pixel for glyph overhang.
        extra = int(self.kind == "label" and sys.platform == "win32")
        return Size(*(max(1, n if n > 0 else r + extra) for n, r in zip(self._min, wh)))

    def Wrap(self, width):
        self.SetLabel(wordwrap(self.label, width, ClientDC(self)))


class Button(StaticText):
    kind = "button"


class StaticBitmap(StaticText):
    def __init__(self, parent, id=-1, bitmap=None, **kw):
        super().__init__(parent, id, **kw)
        self.SetBitmap(bitmap)

    def SetBitmap(self, b):
        self.commands = []
        if b and b.im:
            self.create_image(0, 0, b.im)
        self.dirty()


class CheckBox(StaticText):
    kind = "check"

    def SetValue(self, v):
        self.extra["value"] = bool(v)
        self.dirty()

    def GetValue(self):
        return self.extra.get("value", False)


class SpinCtrl(TextCtrl):
    kind = "spin"

    def __init__(self, parent, value="0", min=0, max=100, **kw):
        super().__init__(parent, value=value, **kw)
        self.extra.update(min=min, max=max)

    def GetValue(self):
        return int(self.extra["value"] or 0)


class Choice(Window):
    kind = "choice"

    def __init__(self, parent, choices=(), **kw):
        super().__init__(parent, **kw)
        self.extra.update(choices=choices, index=-1)

    def SetSelection(self, i):
        self.extra["index"] = i
        self.dirty()

    def GetSelection(self):
        return self.extra["index"]

    def GetStringSelection(self):
        return self.extra["choices"][self.GetSelection()] if self.GetSelection() >= 0 else ""


class Gauge(Window):
    kind = "progress"

    def SetValue(self, v):
        self.extra["progress"] = v
        self.dirty()

    def Pulse(self):
        self.SetValue(None)


class GridSizer(BoxSizer):
    def __init__(self, rows, cols, vgap=0, hgap=0):
        super().__init__()
        self.rows, self.cols, self.vgap, self.hgap = rows, cols, vgap, hgap
        self.cells = []
        self.grow = {}

    def AddGrowableCol(self, i, p=1):
        self.grow[i] = p

    def Add(self, w, proportion=0, flag=0, border=0, pos=None, span=(1, 1), **kw):
        row, col = pos or divmod(len(self.cells), self.cols)
        self.cells.append((w, row, col, *span, border, flag))
        self.rows = max(self.rows, row + span[0])
        self.cols = max(self.cols, col + span[1])
        return super().Add(w, proportion, flag, border)

    def _layout(self):
        widths = [1] * self.cols
        heights = [1] * self.rows
        for w, r, c, n, m, b, flag in self.cells:
            x, y = w.GetBestSize() if isinstance(w, Window) else w.GetMinSize() if isinstance(w, BoxSizer) else w
            widths[c] = max(widths[c], (x + 2 * b) // m)
            padding = int(bool(flag & (TOP | ALL))) + int(bool(flag & (BOTTOM | ALL)))
            heights[r] = max(heights[r], (y + padding * b) // n)
        return widths, heights

    def GetMinSize(self):
        w, h = self._layout()
        return Size(sum(w) + self.hgap * (len(w) - 1), sum(h) + self.vgap * (len(h) - 1))

    def Layout(self, rect=None):
        if not self.cells:
            return
        if rect is None:
            rect = Rect((0, 0), self.owner.GetClientSize())
        w, h = self._layout()
        dx, dy = self.GetMinSize()
        for i in range(len(w)):
            w[i] += self.hgap + int(
                max(0, rect.width - dx)
                * (
                    self.grow.get(i, 0) / sum(self.grow.values())
                    if self.grow
                    else 1 / len(w)
                    if type(self) is GridSizer
                    else 0
                )
            )
        for i in range(len(h)):
            h[i] += self.vgap + (int((rect.height - dy) / len(h)) if type(self) is GridSizer else 0)
        for child, r, c, n, m, b, flag in self.cells:
            top = b if flag & (TOP | ALL) else 0
            bottom = b if flag & (BOTTOM | ALL) else 0
            box = Rect(
                rect.x + sum(w[:c]) + b,
                rect.y + sum(h[:r]) + top,
                sum(w[c : c + m]) - 2 * b - self.hgap,
                sum(h[r : r + n]) - top - bottom - self.vgap,
            )
            if isinstance(child, Window):
                if flag & ALIGN_CENTER_VERTICAL and not flag & EXPAND:
                    height = min(box.height, child.GetBestSize().height)
                    box.y += (box.height - height) // 2
                    box.height = height
                child.SetSize(box)
            elif isinstance(child, BoxSizer):
                child.Layout(box)


class FlexGridSizer(GridSizer):
    pass


class GridBagSizer(GridSizer):
    def __init__(self, vgap=0, hgap=0):
        super().__init__(0, 0, vgap, hgap)


class ListCtrl(Window):
    kind = "list"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.extra.update(columns=[], rows=[], index=-1)

    def GetBestSize(self):
        return Size(*(n if n > 0 else m for n, m in zip(self._min, (400, 122))))

    def InsertColumn(self, i, title, format=0, width=100):
        self.extra["columns"].insert(i, (title, width))
        self.dirty()

    def InsertItem(self, i, t):
        self.extra["rows"].insert(i, [t] + [""] * (len(self.extra["columns"]) - 1))
        self.dirty()
        return i

    def SetItem(self, i, c, t):
        self.extra["rows"][i][c] = str(t)
        self.dirty()

    def GetNextItem(self, *a, **kw):
        return self.extra["index"]

    def EnsureVisible(self, i):
        self.app.ops.append(["row", self.handle, i])

    def SetItemState(self, i, s, mask):
        old = self.extra["index"]
        self.extra["index"] = i if s else -1
        self.dirty()
        if s and old != i:
            self._emit(EVT_LIST_ITEM_SELECTED, index=i)

    def DeleteAllItems(self):
        self.extra.update(rows=[], index=-1)
        self.dirty()

    def packet(self):
        p = super().packet()
        p["rows"] = [r[:] for r in p["rows"]]
        self.commands = []
        columns = p["columns"]
        w, h = self.GetClientSize()
        if sys.platform == "win32" and sum(col[1] for col in columns) <= w - 2 and len(p["rows"]) * 16 + 26 <= h:
            from .X_WB_Windows import glyph

            family, size, weight, under = self._font.spec()
            x = 1
            for i, (title, width) in enumerate(columns):
                for row, text in enumerate([title] + [r[i] if i < len(r) else "" for r in p["rows"]]):
                    if not text:
                        continue
                    bg = (217, 217, 217) if row and row - 1 == p["index"] else (255, 255, 255)
                    image = glyph(
                        str(text), family, -size, weight, under, self._fg.Get() if row else (0, 0, 0), bg, 1
                    )
                    if isinstance(image, PIL.Image):
                        y = (
                            1 + (24 - image.height) // 2
                            if not row
                            else 25 + 16 * (row - 1) + (16 - image.height) // 2
                        )
                        self.create_image(
                            x + 5, y, image=image.crop((0, 0, max(1, min(width - 8, image.width)), image.height))
                        )
                x += width
        p["cmd"] = self.commands
        return p


class Dialog(Frame):
    def CentreOnParent(self):
        self.Centre()

    def SetDefaultItem(self, b):
        self.default = b

    def EndModal(self, result):
        self.result = result
        self.Hide()

    def ShowModal(self):
        self.result = ID_CANCEL
        self.Show()
        while self and self.IsShown() and self.app.connected and self.app.running:
            self.app.flush()
            self.app.receive(0.05)
        return self.result


class FileDialog:
    def __init__(self, parent, message="", defaultDir="", defaultFile="", wildcard="", style=0, **kw):
        self.style = style
        self.paths = []
        self.accept = wildcard
        self.timeout = kw.get("timeout", 300)

    def ShowModal(self):
        self.paths = GetApp().gui._pick(bool(self.style & FD_MULTIPLE), self.accept, False, self.timeout)
        return ID_OK if self.paths else ID_CANCEL

    def GetPath(self):
        return self.paths[0]

    def GetPaths(self):
        return self.paths

    def Destroy(self):
        self.paths = []


class DirDialog(FileDialog):
    def ShowModal(self):
        self.paths = GetApp().gui._pick(True, self.accept, True, self.timeout)
        return ID_OK if self.paths else ID_CANCEL


class ColourData:
    def __init__(self):
        self.c = Colour("black")
        self.full = False

    def SetChooseFull(self, value):
        self.full = bool(value)

    def GetChooseFull(self):
        return self.full

    def SetColour(self, c):
        self.c = c

    def GetColour(self):
        return self.c


class ColourDialog(FileDialog):
    def __init__(self, parent, data):
        super().__init__(parent)
        self.data = data

    def GetColourData(self):
        return self.data

    def ShowModal(self):
        c = GetApp().ask("color", str(self.data.GetColour()))
        if c:
            self.data.SetColour(Colour(c))
        return ID_OK if c else ID_CANCEL


def MessageBox(message, caption="", style=0, parent=None, **kw):
    yes = bool(style & YES_NO)
    result = GetApp().ask("confirm" if yes else "alert", str(caption), str(message))
    return (YES if result else ID_CANCEL) if yes else OK


class MessageDialog(FileDialog):
    def __init__(self, parent, message, caption, style=0):
        self.args = (message, caption, style)

    def ShowModal(self):
        return MessageBox(*self.args)


class DataObjectComposite:
    def __init__(self):
        self.items = []

    def Add(self, item, *a):
        self.items.append(item)


DataFormat = str


class TextDataObject:
    def __init__(self, text=""):
        self.text = text

    def GetText(self):
        return self.text

    def SetText(self, t):
        self.text = t


class CustomDataObject:
    def __init__(self, key):
        self.key = key

    def GetData(self):
        return self.data

    def SetData(self, d):
        self.data = d


class _Clipboard:
    def __init__(self):
        self.rich = {}
        self.text = None
        self.busy = False

    def Open(self):
        if self.busy:
            return False
        self.busy = True
        return True

    def IsOpened(self):
        return self.busy

    def Close(self):
        self.busy = False

    def SetData(self, obj):
        self.rich.clear()
        for item in obj.items if isinstance(obj, DataObjectComposite) else [obj]:
            if isinstance(item, TextDataObject):
                self.text = item.text

                GetApp().ops.append(["clipboard", self.text])
            else:
                self.rich[item.key] = item.data
        return True

    def IsSupported(self, k):
        try:
            return k in self.rich
        except ValueError:
            return False

    def GetData(self, item):
        try:
            if isinstance(item, TextDataObject):
                item.text = self.text
            elif self.IsSupported(item.key):
                item.data = self.rich[item.key]
            else:
                return False
            return True
        except ValueError:
            return False


class _CurrentClipboard:
    def __getattr__(self, name):
        return getattr(GetApp().clipboard, name)


TheClipboard = _CurrentClipboard()


class TextAttr:
    def __init__(self, fg, bg):
        self.fg, self.bg = fg, bg


def GetTextFromUser(message, caption="", default_value="", parent=None):
    return GetApp().ask("prompt", caption, message, default_value) or ""


def GetNumberFromUser(message, prompt, caption, value=0, min=0, max=100, parent=None):
    try:
        v = int(GetTextFromUser(message + prompt, caption, str(value)))
    except ValueError:
        return -1
    return v if min <= v <= max else -1


class SingleChoiceDialog(Dialog):
    def __init__(self, parent, message, caption, choices):
        super().__init__(parent, title=caption)
        self.choices = choices
        self.message = message

    def ShowModal(self):
        self.index = self.app.ask("choice", self.title, self.message, self.choices)
        return ID_OK if self.index is not None else ID_CANCEL

    def GetSelection(self):
        return self.index


class Menu:
    def __init__(self):
        self.items = []
        self.actions = {}

    def Append(self, id, label):
        i = next(_ids) if id == ID_ANY else id
        self.items.append((i, label))
        return i

    def AppendSeparator(self):
        self.items.append(None)

    def Bind(self, kind, fn, item):
        self.actions[item] = fn

    def show(self, parent, p):
        i = parent.app.ask("menu", p, self.items)
        if i in self.actions:
            self.actions[i](Event(EVT_MENU, i, owner=self))

    def Destroy(self):
        self.actions.clear()
