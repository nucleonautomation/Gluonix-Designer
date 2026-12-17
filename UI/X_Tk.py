"""Tk window ownership, layout, event translation and drawing for Native."""

import queue
import sys, threading, itertools, math, os, textwrap
import tkinter as tk
from tkinter import ttk, font as tkfont, filedialog, colorchooser, messagebox, simpledialog
from PIL import Image as PIL, ImageTk, ImageColor, ImageDraw
from .X_Constants import *

Platform = "win32" if sys.platform == "win32" else "x11"
PlatformInfo = (Platform,)
DefaultPosition = (-1, -1)
_ids = itertools.count(1000)
_app = None
_windows = {}
_filters = []
_fonts = {}


def install_compatibility():
    """Opt in to legacy toolkit import aliases before importing dependent UI code."""
    from . import X_TK_Syntax as X_Syntax

    module = sys.modules[__name__]
    aliases = {"wx": module, "wx.stc": X_Syntax}
    if any(name in sys.modules and sys.modules[name] is not target for name, target in aliases.items()):
        raise RuntimeError("Another toolkit is already loaded in this process")
    module.stc = X_Syntax
    sys.modules.update(aliases)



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
            self.x <= r.GetRight()
            and r.x <= self.GetRight()
            and self.y <= r.GetBottom()
            and r.y <= self.GetBottom()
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


def IsMainThread():
    return threading.current_thread() is threading.main_thread()


def GetApp():
    return _app


def _Prepare_Server_Core():
    if sys.platform != "win32" or tk.TkVersion < 9:
        return None
    import ctypes
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as Key:
            if winreg.QueryValueEx(Key, "InstallationType")[0] != "Server Core":
                return None
    except OSError:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"CLSID\{56FDF344-FD6D-11D0-958A-006097C9A090}\InprocServer32"):
            return None
    except FileNotFoundError:
        pass
    # Tk 9 tries to use a missing taskbar COM object on the first window update.
    # A multithreaded apartment bypasses its optional single-threaded taskbar setup.
    Library = ctypes.windll.ole32
    if Library.CoInitializeEx(None, 0) < 0:
        raise RuntimeError("Native windows on Server Core need a fresh UI thread. Use Web app or restart in a new process.")
    return Library.CoUninitialize

class App:
    def __init__(self, *a, **kw):
        global _app
        self._Release_Apartment = _Prepare_Server_Core()
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except BaseException:
            self._Release_Server_Core()
            raise
        self.running = False
        _app = self
        self.calls = queue.SimpleQueue()
        self.root.after(8, self._drain)
        self._top = None

    @staticmethod
    def Get():
        return _app

    def _drain(self):
        for _ in range(128):
            try:
                fn, args, kw = self.calls.get_nowait()
            except queue.Empty:
                break
            self.root.after(0, lambda fn=fn, args=args, kw=kw: fn(*args, **kw))
        self.root.after(8, self._drain)

    def SetTopWindow(self, w):
        self._top = w

    def GetTopWindow(self):
        return self._top

    def Yield(self, *a):
        self.root.update()

    def IsMainLoopRunning(self):
        return self.running

    def MainLoop(self):
        self.running = True
        try:
            self.root.mainloop()
        finally:
            self.running = False

    def ExitMainLoop(self):
        self.root.quit()

    def Destroy(self):
        global _app
        try:
            self.root.destroy()
        finally:
            self._Release_Server_Core()
        _fonts.clear()
        _windows.clear()
        _app = None

    def _Release_Server_Core(self):
        Release, self._Release_Apartment = self._Release_Apartment, None
        if Release:
            Release()

    def SetAppName(self, name):
        self.root.tk.call("tk", "appname", name)

    def GetAppName(self):
        return self.root.tk.call("tk", "appname")

    def AddFilter(self, f):
        EvtHandler.AddFilter(f)

    def RemoveFilter(self, f):
        EvtHandler.RemoveFilter(f)


def _root():
    return (_app or App()).root


def CallAfter(fn, *args, **kw):
    if not IsMainThread():
        if _app:
            _app.calls.put((fn, args, kw))
        return
    return _root().after(0, lambda: fn(*args, **kw))


class CallLater:
    def __init__(self, ms, fn, *args, **kw):
        self.timer = None
        self.ms, self.fn, self.args, self.kw = ms, fn, args, kw
        self.Start(ms)

    def Start(self, ms=None):
        self.Stop()
        if ms is not None:
            self.ms = ms
        self.timer = _root().after(max(0, int(self.ms)), self._run)

    def _run(self):
        self.timer = None
        self.fn(*self.args, **self.kw)

    def Stop(self):
        if self.timer:
            _root().after_cancel(self.timer)
        self.timer = None

    def IsRunning(self):
        return bool(self.timer)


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
        if f not in _filters:
            _filters.insert(0, f)

    @staticmethod
    def RemoveFilter(f):
        if f in _filters:
            _filters.remove(f)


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


MouseEvent = ContextMenuEvent = FocusEvent = ZoomGestureEvent = Event


class ScrollEvent(Event):
    def __init__(self, kind, id, position=0, orientation=VERTICAL):
        super().__init__(
            EVT_SCROLL if kind == EVT_SCROLL_THUMBTRACK else kind,
            id,
            position=position,
            orientation=orientation,
        )


_last = Event()
_pressed_keys = set()


def GetMouseState():
    return _last


def GetMousePosition():
    return Point(_root().winfo_pointerxy())


def GetKeyState(k):
    return _last.ControlDown() if k == WXK_CONTROL else k in _pressed_keys


def GetTopLevelWindows():
    return [w for w in list(_windows.values()) if w.IsTopLevel() and w]


def GetTopLevelParent(w):
    while w and not w.IsTopLevel():
        w = w.GetParent()
    return w


def FindWindowAtPoint(p):
    return _windows.get(_root().winfo_containing(*p))


def _windows_monitors():
    import ctypes as c
    from ctypes import wintypes as w

    class MonitorInfo(c.Structure):
        _fields_ = [("cbSize", w.DWORD), ("bounds", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]

    def rect(r):
        return Rect(r.left, r.top, r.right - r.left, r.bottom - r.top)

    result = []

    @c.WINFUNCTYPE(w.BOOL, w.HANDLE, w.HDC, c.POINTER(w.RECT), w.LPARAM)
    def visit(monitor, dc, bounds, data):
        info = MonitorInfo()
        info.cbSize = c.sizeof(info)
        if c.windll.user32.GetMonitorInfoW(w.HANDLE(monitor), c.byref(info)):
            pair = rect(info.bounds), rect(info.work)
            if info.flags & 1:
                result.insert(0, pair)
            else:
                result.append(pair)
        return True

    c.windll.user32.EnumDisplayMonitors(None, None, visit, 0)
    return result


def _x11_monitors():
    import re, subprocess

    result = []
    try:
        output = subprocess.check_output(
            ["xrandr", "--listmonitors"], stderr=subprocess.DEVNULL, timeout=1, text=True
        )
    except (OSError, subprocess.SubprocessError):
        return result
    for line in output.splitlines():
        match = re.search(r"(\d+)(?:/\d+)?x(\d+)(?:/\d+)?([+-]\d+)([+-]\d+)", line)
        if not match:
            continue
        width, height, x, y = map(int, match.groups())
        r = Rect(x, y, width, height)
        result.insert(0 if "*" in line else len(result), (r, r))
    return result


class Display:
    _cached = None
    _until = 0

    def __init__(self, i=0):
        self.i = i

    @classmethod
    def _monitors(cls):
        import time

        if not cls._cached or time.monotonic() >= cls._until:
            found = _windows_monitors() if os.name == "nt" else _x11_monitors()
            if not found:
                r = Rect(0, 0, _root().winfo_screenwidth(), _root().winfo_screenheight())
                found = [(r, r)]
            cls._cached = found
            cls._until = time.monotonic() + 1
        return cls._cached

    @classmethod
    def GetCount(cls):
        return len(cls._monitors())

    @classmethod
    def GetFromWindow(cls, w):
        frame = w.GetScreenRect()
        best = NOT_FOUND
        area = 0
        for i, (bounds, _) in enumerate(cls._monitors()):
            dx = min(frame.Right, bounds.Right) - max(frame.x, bounds.x) + 1
            dy = min(frame.Bottom, bounds.Bottom) - max(frame.y, bounds.y) + 1
            if dx > 0 and dy > 0 and dx * dy > area:
                area = dx * dy
                best = i
        return best

    @classmethod
    def GetFromPoint(cls, point):
        return next((i for i, (bounds, _) in enumerate(cls._monitors()) if bounds.Contains(point)), NOT_FOUND)

    def GetGeometry(self):
        return Rect(self._monitors()[self.i][0])

    def GetClientArea(self):
        return Rect(self._monitors()[self.i][1])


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
                    v = tuple(x // 257 for x in _root().winfo_rgb(c))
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
        # Tk uses negative sizes for pixels and positive sizes for points.
        height = -self.size if self.size < 0 else round(self.size * _root().winfo_fpixels("1p"))
        return Size(0, max(1, height))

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
            return max(1, int(-self.size / _root().winfo_fpixels("1p") + 0.5))
        return self.size

    def native(self):
        key = (self.family, self.size, self.weight, self.underline)
        if key not in _fonts:
            _fonts[key] = tkfont.Font(
                _root(),
                family=self.family,
                size=self.size,
                weight="bold" if self.weight >= 600 else "normal",
                underline=self.underline,
            )
        return _fonts[key]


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
    EVT_LEFT_DOWN: 256, EVT_LEFT_DCLICK: 256,
    EVT_MIDDLE_DOWN: 512, EVT_MIDDLE_DCLICK: 512,
    EVT_RIGHT_DOWN: 1024, EVT_RIGHT_DCLICK: 1024,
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
    "slash": 47, "period": 190, "grave": 96, "asciitilde": 96, "percent": 53, "~": 96, "%": 53,
    **{"F" + str(Index): 339 + Index for Index in range(1, 13)},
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
    _factory = tk.Canvas
    _capture = None

    def __init__(self, parent=None, id=ID_ANY, pos=(-1, -1), size=(-1, -1), style=0, name="", title="", **kw):
        self._parent = parent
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
        master = parent.native if parent is not None else _root()
        if self._top:
            self.native = tk.Toplevel(master)
            self.native.withdraw()
            self.native.title(title)
            self.native.protocol("WM_DELETE_WINDOW", self.Close)
            self.SetWindowStyleFlag(style)
        else:
            self.native = self._make(master)
        w = self.native
        _windows[w] = self
        self.SetBackgroundColour(self._bg)
        w.bind("<Configure>", self._configure)
        w.bind("<Expose>", lambda e: self.Refresh(False) if e.widget == w else None)
        w.bind("<Destroy>", self._destroyed)
        for seq, kind in _sequences.items():
            w.bind(seq, lambda e, k=kind: self._input(k, e), add="+")
        if tuple(pos) != (-1, -1):
            self.SetPosition(pos)
        if tuple(size) != (-1, -1):
            self._min = Size(size)
            self.SetSize(size)
        if not self._top:
            self._place()
        if parent:
            parent._emit(EVT_WINDOW_CREATE, source=self)

    def _make(self, m):
        options = dict(bd=0, highlightthickness=0)
        if self._factory is tk.Canvas:
            options.update(width=1, height=1)
        return self._factory(m, **options)

    def __bool__(self):
        return not self._dead

    def _input(self, k, e):
        global _last
        if e.widget != self.native or self._dead:
            return
        # A Tk grab still delivers motion and releases to children such as drag outlines.
        Capture = Window._capture
        if Capture and Capture is not self and (k == EVT_MOTION or k in _button_up_masks):
            if self.native.grab_current() is Capture.native:
                e.widget = Capture.native
                e.x, e.y = Capture.ScreenToClient((e.x_root, e.y_root))
                Capture._input(k, e)
                return "break"
        if not self.IsEnabled():
            return "break"
        sym = str(e.keysym)
        key = _keys.get(
            sym,
            globals().get(
                "WXK_" + sym.upper(), ord(sym.upper()) if len(sym) == 1 and len(sym.upper()) == 1 else 0
            ),
        )
        # Focus events have no state mask (Tk supplies "??"). They must
        # not overwrite the pointer state used by idle and drag callbacks.
        state = e.state if isinstance(e.state, int) else 0
        # Tk reports the mask just before a press or release. Consumers
        # expect the button state after the transition.
        if k in _button_down_masks:
            state |= _button_down_masks[k]
        elif k in _button_up_masks:
            state &= ~_button_up_masks[k]
        event = Event(
            k,
            self._id,
            owner=self,
            x=e.x,
            y=e.y,
            state=state,
            delta=120 if e.num == 4 else -120 if e.num == 5 else e.delta,
            key=key,
            char=e.char,
        )
        if k in _button_down_masks or k in _button_up_masks or k in (EVT_MOTION, EVT_MOUSEWHEEL):
            # The pointer can already have moved by the time a queued event is delivered.
            event._Screen_Point = Point(e.x_root, e.y_root)
        if k not in (EVT_SET_FOCUS, EVT_KILL_FOCUS):
            _last = event
        if k == EVT_KEY_UP:
            _pressed_keys.discard(key)
        elif k == EVT_KILL_FOCUS:
            _pressed_keys.clear()
        if k == EVT_KEY_DOWN:
            _pressed_keys.add(key)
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
        return self.ProcessEvent(Event(k, self._id, owner=source or self, **kw))

    def ProcessEvent(self, e):
        if not e.owner:
            e.owner = self
        for filt in tuple(_filters):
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

    def _configure(self, e):
        if e.widget != self.native or self._dead:
            return
        if self._top:
            left, top, _, _ = self._decoration()
            self._rect.x, self._rect.y = self.native.winfo_rootx() - left, self.native.winfo_rooty() - top
            self._rect.width, self._rect.height = e.width, e.height
        size = self.GetSize()
        pos = self.GetPosition()
        if size != getattr(self, "_prevsize", None):
            self._prevsize = size
            self.Layout()
            self._emit(EVT_SIZE)
            self.Refresh(False)
        if pos != getattr(self, "_prevpos", None):
            self._prevpos = pos
            self._emit(EVT_MOVE, x=pos.x, y=pos.y)

    def _place(self):
        if self._dead:
            return
        x, y, w, h = self._rect
        if self._top:
            self.native.geometry(f"{w}x{h}+{x}+{y}")
        elif self._visible:
            sx, sy = self._parent._scroll
            self.native.place(x=x - sx, y=y - sy, width=w, height=h)
        else:
            self.native.place_forget()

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
        req = (
            self._sizer.GetMinSize()
            if self._sizer
            else (self.native.winfo_reqwidth(), self.native.winfo_reqheight())
        )
        return Size(*(max(1, b if b > 0 else a) for a, b in zip(req, self._min)))

    def GetMinSize(self):
        return self._min

    def SetMinSize(self, p):
        self._min = Size(p)
        if self._top:
            self.native.minsize(*[max(1, i) for i in p])

    def SetMaxSize(self, p):
        if self._top:
            self.native.maxsize(*p)

    def GetScreenPosition(self):
        return Point(self.native.winfo_rootx(), self.native.winfo_rooty())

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
        return self.native.winfo_id()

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
        if p is self._parent:
            return True
        if self._top:
            self.native.transient(p.native.winfo_toplevel() if p else "")
        else:
            self.native.place(in_=p.native)
        if self._parent:
            self._parent._children.remove(self)
        self._parent = p
        if p:
            p._children.append(self)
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
        if self._dead or self._queued or self._frozen or EVT_PAINT not in self._handlers:
            return
        self._queued = True
        self.native.after_idle(self._paint)

    def _paint(self):
        self._queued = False
        if self._dead or self._frozen or not self._visible:
            return
        if isinstance(self.native, tk.Canvas):
            self.native.delete("all")
            self._images.clear()
        self._drawing = True
        self._vector_layer = None
        try:
            self._emit(EVT_PAINT)
            if self._vector_layer:
                from .X_TK_Windows import render
                item, size, background, commands = self._vector_layer
                image = ImageTk.PhotoImage(render(size, background, commands), master=self.native)
                self._images.append(image)
                self.native.itemconfigure(item, image=image)
        finally:
            self._drawing = False
            self._vector_layer = None

    def Update(self):
        if self:
            self.native.update_idletasks()

    def Freeze(self):
        self._frozen = True

    def Thaw(self):
        self._frozen = False
        self.Refresh()

    def Show(self, show=True):
        if not self:
            return False
        changed = self._visible != bool(show)
        self._visible = bool(show)
        if self._top:
            if show:
                self.native.deiconify()
            else:
                self.native.withdraw()
        else:
            self._place()
        if changed:
            self._emit(EVT_SHOW)
        if show:
            self.Refresh()
        return changed

    ShowWithoutActivating = Show

    def Hide(self):
        return self.Show(False)

    def IsShown(self):
        return self._visible and not self._dead

    def IsShownOnScreen(self):
        return bool(self and self.native.winfo_ismapped())

    def Enable(self, b=True):
        self._enabled = bool(b)
        if "state" in self.native.keys():
            self.native.configure(state="normal" if b else "disabled")
        return True

    def Disable(self):
        return self.Enable(False)

    def IsEnabled(self):
        return self._enabled and (self._top or self._parent.IsEnabled())

    def SetBackgroundColour(self, c):
        self._bg = Colour(c)
        if "background" in self.native.keys():
            self.native.configure(bg=str(c))
        return True

    def GetBackgroundColour(self):
        return self._bg

    def SetForegroundColour(self, c):
        self._fg = Colour(c)
        if "foreground" in self.native.keys():
            self.native.configure(fg=str(c))
        return True

    def GetForegroundColour(self):
        return self._fg

    def SetFont(self, f):
        self._font = f
        if "font" in self.native.keys():
            self.native.configure(font=f.native())
        return True

    def GetFont(self):
        return self._font

    def SetBackgroundStyle(self, v):
        self._background_style = v

    def SetDoubleBuffered(self, b):
        self._buffered = b

    def SetCanFocus(self, b):
        self.native.configure(takefocus=int(b))

    def EnableTouchEvents(self, *a):
        return False

    def HasFocus(self):
        return self.FindFocus() is self

    def SetFocus(self):
        self.native.focus_set()

    @staticmethod
    def FindFocus():
        try:
            return _windows.get(_root().focus_get())
        except (KeyError, tk.TclError):
            return None

    def CaptureMouse(self):
        self.native.grab_set()
        Window._capture = self

    def ReleaseMouse(self):
        self.native.grab_release()
        Window._capture = None

    def HasCapture(self):
        return Window._capture is self

    @staticmethod
    def GetCapture():
        return Window._capture

    def SetCursor(self, c):
        self._cursor = c
        self.native.configure(cursor=c.name)

    def GetCursor(self):
        return self._cursor

    def Raise(self):
        self.native.tk.call("raise", self.native._w)

    def Lower(self):
        self.native.tk.call("lower", self.native._w)

    def GetContentScaleFactor(self):
        return 1.0

    def GetDPIScaleFactor(self):
        return self.native.winfo_fpixels("1i") / 96

    def FromDIP(self, x):
        scale = self.GetDPIScaleFactor()
        return Size(*(round(v * scale) for v in x)) if isinstance(x, tuple) else round(x * scale)

    def GetWindowStyleFlag(self):
        return self._style

    def SetWindowStyleFlag(self, s):
        self._style = s
        if self._top:
            self.native.overrideredirect(not bool(s & (DEFAULT_FRAME_STYLE | DEFAULT_DIALOG_STYLE)))
            self.native.attributes("-topmost", bool(s & STAY_ON_TOP))
            self.native.resizable(bool(s & RESIZE_BORDER), bool(s & RESIZE_BORDER))

    def GetTitle(self):
        return self.native.title()

    def SetTitle(self, t):
        self.native.title(t)

    def SetTransparent(self, v):
        self.native.attributes("-alpha", v / 255)

    def SetIcon(self, i):
        if i.IsOk():
            self.native.iconphoto(False, ImageTk.PhotoImage(i.im))

    def SetIcons(self, b):
        if b.icons:
            self.native.iconphoto(False, *[ImageTk.PhotoImage(i.im) for i in b.icons])

    def IsActive(self):
        try:
            return self.native.focus_displayof().winfo_toplevel() == self.native.winfo_toplevel()
        except (AttributeError, KeyError, tk.TclError):
            return False

    def IsMaximized(self):
        return self.native.state() == "zoomed" if os.name == "nt" else bool(self.native.attributes("-zoomed"))

    def Maximize(self, b=True):
        if os.name == "nt":
            self.native.state("zoomed" if b else "normal")
        else:
            self.native.attributes("-zoomed", b)

    def Iconize(self, b=True):
        self.native.iconify() if b else self.native.deiconify()

    def IsIconized(self):
        return self.native.state() == "iconic"

    def ShowFullScreen(self, b=True, *a):
        self.native.attributes("-fullscreen", bool(b))

    def Centre(self):
        self.Move(
            (_root().winfo_screenwidth() - self._rect.width) // 2,
            (_root().winfo_screenheight() - self._rect.height) // 2,
        )

    Center = Centre

    def Close(self, *a):
        if not self._emit(EVT_CLOSE):
            self.Destroy()

    def Destroy(self):
        if self:
            self.native.destroy()

    def _destroyed(self, e):
        if e.widget != self.native or self._dead:
            return
        self._dead = True
        if self.HasCapture():
            Window._capture = None
        _windows.pop(self.native, None)
        if self._parent and self in self._parent._children:
            self._parent._children.remove(self)
        if self._containing:
            self._containing.Detach(self)
        for child in list(self._children):
            if child and child.native.winfo_exists():
                child.Destroy()
        self._emit(EVT_WINDOW_DESTROY)
        # A visible child is unmapped after its destroy notification.
        if self._visible and not self._top:
            self._visible = False
            self._emit(EVT_SHOW)
        self._handlers.clear()
        self._images.clear()
        if self._top and not GetTopLevelWindows():
            _root().quit()

    def SetLabel(self, v):
        self.native.configure(text=str(v))

    def GetLabel(self):
        return self.native.cget("text")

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
    """Scrollable sizer content, keeping layout coordinates in document space."""

    def SetupScrolling(self, **kw):
        super().SetupScrolling(**kw)
        self._vertical = kw.get("scroll_y", True)
        if not hasattr(self, "_bar"):
            self._bar = ttk.Scrollbar(self.native, orient="vertical", command=self._command)
            self._bind_wheel(self)
        self.Layout()

    def _bind_wheel(self, child):
        if isinstance(child.native, (tk.Text, ttk.Treeview)):
            return
        child.native.bind("<MouseWheel>", self._wheel, add="+")
        if Platform == "x11":
            for button in ("<Button-4>", "<Button-5>"):
                child.native.bind(button, self._wheel, add="+")
        for item in child._children:
            self._bind_wheel(item)

    def _wheel(self, event):
        step = (1 if event.num == 5 else -1) if event.num in (4, 5) else -event.delta / 120
        self._command("scroll", round(3 * step), "units")
        return "break"

    def _command(self, kind, amount, unit=None):
        if kind == "moveto":
            position = float(amount) * self._virtual.height
        else:
            delta = self.GetClientSize().height if unit == "pages" else self._unit[1]
            position = self._scroll[1] + int(amount) * delta
        self.Scroll(-1, max(0, round(position / self._unit[1])))

    def Scroll(self, x, y):
        super().Scroll(x, y)
        self._sync_thumb()

    def _sync_thumb(self):
        total = max(1, self._virtual.height)
        top = self._scroll[1]
        height = self.GetClientSize().height
        if Platform == "win32" and total > height:
            step = self._unit[1]
            total = math.ceil(total/step)
            height = max(1,height//step)
            top = min(total-height,round(top/step))
        if Platform == "win32" and total > height:
            # ttk reserves a minimum grip even at zero page size.
            grip = max(1,self._bar.winfo_reqwidth()-2)
            track = max(grip+1,self.GetClientSize().height-2*grip)
            page = max(0.0,(track*height/total-grip)/(track-grip))
            first = top/(total-height)*(1-page)
            self._bar.set(first,min(1,first+page))
        else:
            self._bar.set(top / total, min(1, (top + height) / total))

    def Layout(self):
        if not self._sizer or not hasattr(self, "_bar"):
            return super().Layout()
        width, height = self.GetClientSize()
        content = self._sizer.GetMinSize().height
        if self._vertical and content > height:
            thickness = self._bar.winfo_reqwidth()
            width = max(1, width - thickness)
            self._bar.place(x=width, y=0, width=thickness, height=height)
            self._bar.lift()
        else:
            self._bar.place_forget()
            content = height
        step = self._unit[1]
        content = math.ceil(content / step) * step if content > height else height
        self.SetVirtualSize(width, content)
        self._sizer.Layout(Rect(0, 0, max(width,self._sizer.GetMinSize().width), content))
        self.Scroll(0, math.ceil(self._scroll[1] / step))
        return True


class Frame(Window):
    _top = True

    def GetHandle(self):
        handle = super().GetHandle()
        if os.name != "nt":
            return handle
        # Windows gives Tk a client HWND inside a separate top-level wrapper.
        # GA_ROOT follows parent links, without crossing to the popup owner.
        import ctypes
        from ctypes import wintypes
        ancestor = ctypes.windll.user32.GetAncestor
        ancestor.argtypes = (wintypes.HWND, wintypes.UINT)
        ancestor.restype = wintypes.HWND
        return ancestor(handle, 2) or handle

    def _Return_Focus(self):
        # Withdrawing the focused toplevel can leave Tk without a keyboard
        # owner. Move focus before teardown, only inside the active window family.
        if self and self._parent and self.IsActive():
            Owner = self._parent.GetTopLevelParent()
            if Owner and Owner.IsShownOnScreen() and Owner.IsEnabled():
                Owner.SetFocus()

    def Destroy(self):
        self._Return_Focus()
        super().Destroy()

    def Show(self, show=True):
        if not show:
            self._Return_Focus()
        changed = super().Show(show)
        if show and self and self.native.overrideredirect():
            self.Raise()
        return changed

    ShowWithoutActivating = Show

    def _decoration(self):
        # Tk geometry sizes address the client area. Top-level public sizes
        # include the title bar and frame on Windows.
        if os.name != "nt" or self.native.overrideredirect():
            return 0, 0, 0, 0
        import ctypes
        metric = ctypes.windll.user32.GetSystemMetrics
        edge = metric(32) + metric(92) if self._style & RESIZE_BORDER else metric(7)
        return edge, edge + metric(4), edge, edge

    def SetSize(self, *a, **kw):
        if len(a) == 1:
            a = tuple(a[0])
        left, top, right, bottom = self._decoration()
        super().SetSize(*a[:-2], a[-2] - left - right, a[-1] - top - bottom, **kw)

    def GetSize(self):
        left, top, right, bottom = self._decoration()
        return Size(self._rect.width + left + right, self._rect.height + top + bottom)

    def GetRect(self):
        return Rect(self.GetPosition(), self.GetSize())

    def GetScreenPosition(self):
        return self.GetPosition()

    def ClientToScreen(self, *p):
        return Window.GetScreenPosition(self) + Point(*p)

    def ScreenToClient(self, *p):
        return Point(*p) - Window.GetScreenPosition(self)


class PopupWindow(Frame):
    def __init__(self,parent,style=BORDER_NONE):
        super().__init__(parent,style=style)
        self.native.transient(parent.native.winfo_toplevel())

    def Position(self,point,size):
        """Place beside the anchor and flip at the edges of its display."""
        index=Display.GetFromPoint(point)
        area=Display(index if index!=NOT_FOUND else 0).GetClientArea()
        w,h=self.GetSize()
        x,y=point
        y+=size[1]
        if x+w>area.Right+1:
            x+=size[0]-w
        if y+h>area.Bottom+1:
            y=point[1]-h
        self.SetPosition((max(area.x,min(x,area.Right+1-w)),max(area.y,min(y,area.Bottom+1-h))))


class LogNull:
    """Keep Tk callbacks on the standard non-modal error reporter during startup."""

    def __init__(self):
        self.root = _root()
        self.previous = self.root.report_callback_exception
        self.root.report_callback_exception = tk.Tk.report_callback_exception.__get__(self.root)

    def __del__(self):
        if hasattr(self, "previous"):
            self.root.report_callback_exception = self.previous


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
        self.c = self.w.native if self.w and isinstance(self.w.native, tk.Canvas) else None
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
        if Platform == "win32" and isinstance(t,str) and len(t)==1 and 0x2190 <= ord(t) <= 0x2bff and self.font.size < 0:
            from .X_TK_Windows import glyph
            colors = (self.fg.Get(), self.bg.Get()) if paint else ()
            return glyph(t,self.font.family,self.font.size,self.font.weight,self.font.underline,*colors)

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
        return Size(*[round(_root().winfo_fpixels("1i"))] * 2)

    def GetUserScale(self):
        return (1.0, 1.0)

    def Clear(self):
        if self.c:
            self.c.delete("all")
            self.w._vector_layer = None
            self.c.configure(bg=str(self.bg))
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
                self.DrawBitmap(Bitmap(symbol),x,y)
                return
        self.c.create_text(
            x, y, text=str(t), anchor="nw", font=self.font.native(), fill=str(self.fg), angle=angle
        )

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
            photo = ImageTk.PhotoImage(b.im, master=self.c)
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
            # Tk draws its trailing stroke outside the rectangle.
            inset = int(bool(self.pen.color.Alpha() and self.pen.width))
            if w > 0 and h > 0:
                self.c.create_rectangle(x, y, x + w - inset, y + h - inset, **self._style())
        if self.bitmap and w > 0 and h > 0:
            ImageDraw.Draw(self.bitmap).rectangle((x, y, x + w - 1, y + h - 1), fill=str(self.brush.color))

    def _raster(self, kind, x, y, w, h, data=None):
        if sys.platform != "win32" or not self.c or self.pen.style in (PENSTYLE_DOT, PENSTYLE_SHORT_DASH):
            return False
        from .X_TK_Windows import raster
        if kind == "oval" or (kind == "round" and not self.pen.color.Alpha()):
            w += 1
            h += 1
        padding = self.pen.width // 2 + 1 if self.pen.color.Alpha() else 0
        w, h = int(w) + 2 * padding, int(h) + 2 * padding
        if min(w, h) <= 0 or w*h > 4000000:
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
        data = tuple(v for x,y in vertices for v in (int(x)-left,int(y)-top))
        return self._raster(kind, left, top, int(max(xs))-left+1, int(max(ys))-top+1, data)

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
            if (sys.platform == "win32" and self.pen.style == PENSTYLE_SHORT_DASH
                    and self.pen.width == 1 and len(a) == 4 and not isinstance(a[0], (tuple, list))):
                x1, y1, x2, y2 = a
                length = math.hypot(x2-x1, y2-y1)
                if 0 < length <= 8192:
                    dx, dy = (x2-x1)/length, (y2-y1)/length
                    for start in range(0, math.ceil(length), 4):
                        end = min(length, start + 3)
                        self.c.create_line(round(x1+dx*start), round(y1+dy*start),
                                           round(x1+dx*end), round(y1+dy*end), fill=str(self.pen.color))
                    return
            if sys.platform == "win32" and self.pen.width > 1:
                vertices = a if isinstance(a[0], (tuple, list, Point)) else list(zip(a[::2],a[1::2]))
                if self._points("line", vertices):
                    return
            self.c.create_line(
                *a,
                fill=str(self.pen.color),
                capstyle=tk.ROUND if self.pen.width > 2 else tk.BUTT,
                width=self.pen.width,
                dash=(3, 1) if self.pen.style == PENSTYLE_SHORT_DASH else (2, 3) if self.pen.style == PENSTYLE_DOT else (),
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
        layer[3].append((kind, coordinates, self.brush.color.rgba if kind != "stroke" else None,
                         self.pen.color.rgba if kind != "fill" else None, self.pen.width))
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
            round((x - left - half) * scale), round((y - top - half) * scale),
            round((x - left + w + half) * scale) - 1, round((y - top + h + half) * scale) - 1,
        )
        if bounds[2] < bounds[0] or bounds[3] < bounds[1]:
            return
        style = dict(fill=self.brush.color.rgba, outline=self.pen.color.rgba if stroke else None, width=stroke * scale)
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
    _border = _entry_style = None

    def SetBackgroundColour(self, c):
        if self._border is not None:
            self._border.configure(bg=str(c))
        if not self._entry_style:
            return super().SetBackgroundColour(c)
        self._bg = Colour(c)
        name = f"Inline{str(self._bg)[1:]}.TEntry"
        style = self._entry_style
        if not style.configure(name):
            from .X_TK_Windows import caret_width

            # A borderless themed entry places its insertion point after the
            # final glyph. The classic centered entry overlaps that glyph.
            style.layout(name, [("Entry.textarea", {"sticky": "nswe"})])
            style.configure(name, insertwidth=caret_width(), padding=0,
                            background=str(c), fieldbackground=str(c))
            style.map(name, fieldbackground=[("readonly", str(c))])
        self.native.configure(style=name, background=str(c))
        return True

    def SetForegroundColour(self, c):
        if not self._entry_style:
            if isinstance(self.native, tk.Entry):
                self.native.configure(insertbackground=str(c))
            return super().SetForegroundColour(c)
        self._fg = Colour(c)
        self.native.configure(foreground=str(c))
        return True

    def SetFont(self, f):
        result = super().SetFont(f)
        if self._border is not None:
            self._place()
        return result

    def _place(self):
        if self._border is None or self._dead:
            return super()._place()
        if not self._visible:
            self._border.place_forget()
            self.native.place_forget()
            return
        x, y, w, h = self._rect
        dx, dy = self._parent._scroll
        self._border.place(x=x-dx, y=y-dy, width=w, height=h)
        line = self._font.native().metrics("linespace")
        self.native.place(x=x-dx+4, y=y-dy+2, width=max(1,w-8), height=max(1,min(h-4,line)))

    def _destroyed(self, e):
        if e.widget == self.native and self._border is not None and self._border.winfo_exists():
            self._border.destroy()
        super()._destroyed(e)

    def __init__(self, parent, id=ID_ANY, value="", **kw):
        self._text = str(value)
        self._modified = False
        super().__init__(parent, id, **kw)
        self.SetEditable(not self._style & TE_READONLY)

    def _make(self, m):
        self.multi = bool(self._style & TE_MULTILINE)
        if self.multi:
            w = tk.Text(
                m,
                bd=0,
                highlightthickness=0,
                undo=True,
                wrap="word" if self._style & TE_WORDWRAP else "none",
                padx=0,
                pady=0,
            )
            w.insert("1.0", self._text)
            w.edit_modified(False)
            w.bind("<<Modified>>", self._change)
        else:
            if self._style & BORDER_SIMPLE and Platform == "win32":
                self._border = tk.Frame(m, bd=0, highlightthickness=1, highlightbackground="#646464", highlightcolor="#646464")
                self._border.bind("<Button-1>", lambda e: self.SetFocus())
            self.var = tk.StringVar(m, value=self._text)
            options = dict(
                textvariable=self.var,
                show="•" if self._style & TE_PASSWORD else "",
                justify="center" if self._style & TE_CENTER else "right" if self._style & TE_RIGHT else "left",
            )
            if Platform == "win32" and self._style & TE_CENTER:
                self._entry_style = ttk.Style(m)
                w = ttk.Entry(m, **options)
            else:
                w = tk.Entry(m, bd=0, highlightthickness=0, **options)
            self.var.trace_add("write", self._change)
        if self._style & BORDER_SIMPLE and self._border is None:
            w.configure(highlightthickness=1, highlightbackground="#646464", highlightcolor="#646464")
        return w

    def _change(self, *a):
        if self.multi:
            if not self.native.edit_modified():
                return
            self.native.edit_modified(False)
        Value = self.GetValue()
        if self._text == Value:
            return
        self._text = Value
        if self.multi and "_margin" in self.native.tag_names():
            self.native.tag_add("_margin", "1.0", "end")
        self._modified = True
        self._emit(EVT_TEXT)

    def GetValue(self):
        return self.native.get("1.0", "end-1c") if self.multi else self.var.get()

    def ChangeValue(self, s):
        self._text = str(s)
        if self.multi:
            state = self.native.cget("state")
            self.native.configure(state="normal")
            self.native.delete("1.0", "end")
            self.native.insert("1.0", self._text)
            if "_margin" in self.native.tag_names():
                self.native.tag_add("_margin","1.0","end")
            self.native.edit_modified(False)
            self.native.configure(state=state)
        else:
            self.var.set(self._text)
        self._modified = False

    def SetValue(self, s):
        self.ChangeValue(s)
        self._emit(EVT_TEXT)

    def SetEditable(self, b):
        self.native.configure(state="normal" if b else "disabled" if self.multi else "readonly")
        if not b and not self._entry_style:
            self.native.configure(
                disabledforeground=str(self._fg), readonlybackground=str(self._bg)
            ) if not self.multi else self.native.configure(fg=str(self._fg))

    def IsEditable(self):
        return str(self.native.cget("state")) == "normal"

    def SetModified(self, b):
        self._modified = b

    def IsModified(self):
        return self._modified

    def DiscardEdits(self):
        self._modified = False

    def SetHintColour(self, Color):
        if hasattr(self, "hintlabel"):
            self.hintlabel.configure(fg=str(Color))

    def SetHint(self, t):
        self.hint = t
        if self.multi:
            return
        if not hasattr(self, "hintlabel"):
            lbl = self.hintlabel = tk.Label(self.native, anchor="w", fg="#888888", bd=0, padx=1)
            lbl.bind("<Button-1>", lambda e: self.SetFocus())

            def update(*a):
                if self.GetValue() or self.HasFocus() or not self.hint:
                    lbl.place_forget()
                else:
                    lbl.configure(text=self.hint, bg=str(self._bg), font=self._font.native())
                    lbl.place(x=0, y=0, relwidth=1, relheight=1)

            self.native.bind("<FocusIn>", update, add="+")
            self.native.bind("<FocusOut>", update, add="+")
            self.var.trace_add("write", update)
            self._hintupdate = update
        self._hintupdate()

    def GetInsertionPoint(self):
        return len(self.native.get("1.0", "insert")) if self.multi else self.native.index("insert")

    def SetInsertionPoint(self, i):
        if self.multi:
            self.native.mark_set("insert", f"1.0+{i}c")
        else:
            self.native.icursor(i)

    def SetInsertionPointEnd(self):
        self.SetInsertionPoint(len(self.GetValue()))

    def GetSelection(self):
        try:
            if self.multi:
                return tuple(len(self.native.get("1.0", key)) for key in ("sel.first", "sel.last"))
            return self.native.index("sel.first"), self.native.index("sel.last")
        except tk.TclError:
            return (self.GetInsertionPoint(),) * 2

    def GetSelectedText(self):
        a, b = self.GetSelection()
        return self.GetValue()[a:b]

    def XYToPosition(self, x, y):
        return len(self.native.get("1.0", f"{y + 1}.{x}")) if self.multi else x

    def PositionToXY(self, i):
        text = self.GetValue()[:i]
        return len(text.split("\n")[-1]), text.count("\n")

    def ShowPosition(self, i):
        if self.multi:
            self.native.see(f"1.0+{i}c")
        else:
            self.native.xview(i)

    def Replace(self, a, b, text):
        self.SetSelection(a, b)
        self.SetInsertionPoint(a)
        self.WriteText(text)

    def GetLastPosition(self):
        return len(self.GetValue())

    def GetNumberOfLines(self):
        return self.GetValue().count("\n") + 1

    def FirstVisibleLine(self):
        return int(self.native.index("@0,0").split(".")[0]) - 1

    def ScrollToLine(self, n):
        self.native.yview(f"{int(n) + 1}.0")

    def SetScrollPos(self, axis, n, *args):
        if axis == VERTICAL:
            self.ScrollToLine(n)
        else:
            self.native.xview_moveto(n / max(1, self.GetLastPosition()))

    def SetDefaultStyle(self, attr):
        self.SetBackgroundColour(attr.bg)
        self.SetForegroundColour(attr.fg)

    def SetStyle(self, start, end, attr):
        if not self.multi:
            return self.SetDefaultStyle(attr)
        tag = "color_" + str(attr.fg) + str(attr.bg)
        self.native.tag_configure(tag, foreground=str(attr.fg), background=str(attr.bg))
        self.native.tag_add(tag, f"1.0+{start}c", f"1.0+{end}c")
        self.native.tag_raise("sel")

    def SetSelection(self, a, b):
        if a == -1:
            a = 0
        if b == -1:
            b = len(self.GetValue())
        if self.multi:
            self.native.tag_remove("sel", "1.0", "end")
            self.native.tag_add("sel", f"1.0+{a}c", f"1.0+{b}c")
        else:
            self.native.selection_range(a, b)

    def SelectAll(self):
        self.SetSelection(0, -1)

    def WriteText(self, t):
        try:
            self.native.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        self.native.insert("insert", t)

    def AppendText(self, t):
        self.native.insert("end", t)
        if self.multi:
            self.native.see("end")

    def SetMargins(self, x, y):
        if self.multi:
            if sys.platform == "win32":
                # Leave a pixel for glyph overhang at the left formatting boundary.
                pad = min(1, max(0, int(x)))
                self.native.configure(padx=x-pad, pady=0)
                self.native.tag_configure("_margin", lmargin1=pad, lmargin2=pad, rmargin=pad)
                self.native.tag_add("_margin", "1.0", "end")
            else:
                self.native.configure(padx=x, pady=y)

    SetOwnForegroundColour = SetForegroundColour
    SetOwnBackgroundColour = SetBackgroundColour


class StaticText(Window):
    _factory = tk.Label
    _caption = None

    _caption_pending = False

    def _sync_caption(self):
        if self._caption and not self._caption_pending and not self._dead:
            self._caption_pending = True
            self.native.after_idle(self._draw_caption)

    def _draw_caption(self):
        self._caption_pending = False
        if self._caption and self._caption.child and not self._dead:
            f = self._font
            self._caption.configure(self.GetLabel(),f.family,f.size,f.weight,f.underline,
                                    self._fg.Get(), self._bg.Get(), *self.GetSize())

    def _place(self):
        super()._place()
        self._sync_caption()

    def SetFont(self, f):
        result = super().SetFont(f)
        self._sync_caption()
        return result

    def SetLabel(self, text):
        if self._caption:
            self._label = str(text)
            self._sync_caption()
        else:
            super().SetLabel(text)

    def GetLabel(self):
        return self._label if self._caption else super().GetLabel()

    def SetForegroundColour(self, c):
        result = super().SetForegroundColour(c)
        self._sync_caption()
        return result

    def SetBackgroundColour(self, c):
        result = super().SetBackgroundColour(c)
        self._sync_caption()
        return result

    def __init__(self, parent, id=-1, label="", **kw):
        transparent = kw.pop("transparent",False)
        super().__init__(parent, id, **kw)
        if transparent and Platform == "win32":
            from .X_TK_Windows import TransparentLabel
            self._caption = TransparentLabel(self.native.winfo_id())

        self.SetLabel(label)
        if self._factory is tk.Label and isinstance(self.native, tk.Label):
            anchor = "center" if self._style & ALIGN_CENTER else "e" if self._style & ALIGN_RIGHT else "w"
            self.native.configure(anchor=anchor, padx=0, pady=0)

    def GetBestSize(self):
        size = super().GetBestSize()
        if self._caption:
            f = self._font.native()
            return Size(max(1,self._min.width,f.measure(self._label)+1),max(self._min.height,f.metrics("linespace")+1))
        if Platform == "win32" and type(self) is StaticText and self._min.height < 0:
            return Size(size.width + int(self._min.width < 0 and bool(self.GetLabel())), size.height + 1)
        return size

    def Wrap(self, width):
        self.native.configure(wraplength=width)


class Button(StaticText):
    def _make(self, m):
        return tk.Button(m, command=lambda: self._emit(EVT_BUTTON), highlightthickness=0, bd=0)


class StaticBitmap(StaticText):
    def __init__(self, parent, id=-1, bitmap=None, **kw):
        super().__init__(parent, id, **kw)
        self.SetBitmap(bitmap)

    def SetBitmap(self, b):
        self.photo = ImageTk.PhotoImage(b.im)
        self.native.configure(image=self.photo)


class CheckBox(StaticText):
    def _make(self, m):
        self.var = tk.BooleanVar(m)
        return tk.Checkbutton(m, variable=self.var, command=lambda: self._emit(EVT_CHECKBOX))

    def SetValue(self, v):
        self.var.set(v)

    def GetValue(self):
        return self.var.get()


class SpinCtrl(Window):
    def __init__(self, parent, value="0", min=0, max=100, **kw):
        self.limits = min, max
        super().__init__(parent, **kw)
        self.SetValue(value)

    def _make(self, m):
        self.var = tk.StringVar(m)
        return tk.Spinbox(m, from_=self.limits[0], to=self.limits[1], textvariable=self.var)

    def SetValue(self, v):
        self.var.set(v)

    def GetValue(self):
        return int(self.var.get())


class Choice(Window):
    def __init__(self, parent, choices=(), **kw):
        self.choices = choices
        super().__init__(parent, **kw)

    def _make(self, m):
        return ttk.Combobox(m, values=self.choices, state="readonly")

    def SetSelection(self, i):
        self.native.current(i)

    def GetSelection(self):
        return self.native.current()

    def GetStringSelection(self):
        return self.native.get()


class Gauge(Window):
    def _make(self, m):
        return ttk.Progressbar(m)

    def SetValue(self, v):
        self.native.configure(value=v)

    def Pulse(self):
        self.native.step()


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
            x, y = (
                w.GetBestSize() if isinstance(w, Window) else w.GetMinSize() if isinstance(w, BoxSizer) else w
            )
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
                max(0, rect.width - dx) * (self.grow.get(i, 0) / sum(self.grow.values()) if self.grow else 1 / len(w) if type(self) is GridSizer else 0)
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
    def _make(self, m):
        self.columns = []
        w = ttk.Treeview(m, show="headings", selectmode="browse")
        self._reported_selection = ()
        if Platform == "win32":
            self._rules = []
            self._pending_rules = False
            w.configure(xscrollcommand=self._queue_rules, yscrollcommand=self._queue_rules)
            for event in ("<B1-Motion>", "<ButtonRelease-1>", "<FocusIn>", "<FocusOut>"):
                w.bind(event, self._queue_rules, add="+")
            w.bind("<Double-Button-1>", self._activate, add="+")
        w.bind("<<TreeviewSelect>>", self._notify_selection)
        w.bind("<Return>", lambda e: self._emit(EVT_LIST_ITEM_ACTIVATED, index=self.GetNextItem(-1)))
        return w

    def SetFont(self, f):
        style = ttk.Style(self.native)
        name = f"List{self._id}.Treeview"
        font = f.native()
        style.configure(name, font=font, rowheight=font.metrics("linespace") + (4 if Platform=="win32" else 3), foreground=str(self._fg), background=str(self._bg))
        style.configure(name + ".Heading", font=font)
        if Platform == "win32":
            style.configure(name + ".Heading", padding=(2,2,0,2))
            self._list_style(style,name)
            style.map(name, foreground=[("selected","!focus",str(self._fg))],
                      background=[("selected","!focus","#d9d9d9")])
        self.native.configure(style=name)
        return super().SetFont(f)

    def _activate(self, event):
        item = self.native.identify_row(event.y)
        if item:
            self._emit(EVT_LIST_ITEM_ACTIVATED, index=int(item))

    def _list_style(self, style, name):
        # Keep the themed heading and native Treeview input handling.
        if not hasattr(self, "_inset"):
            self._inset = tk.PhotoImage(master=self.native,width=2,height=1)
            spacer = name+".inset"
            style.element_create(spacer,"image",self._inset)
            layout = style.layout("Treeview.Cell")
            layout[0][1]["children"].insert(0,(spacer,{"side":"left"}))
            style.layout(name+".Cell",layout)
        self._queue_rules()

    def _configure(self, e):
        super()._configure(e)
        self._queue_rules()

    def _queue_rules(self, *args):
        if Platform == "win32" and not self._dead and not self._pending_rules:
            self._pending_rules = True
            self.native.after_idle(self._draw_rules)

    def _draw_rules(self):
        self._pending_rules = False
        if self._dead:
            return
        w = self.native
        width,height = w.winfo_width(),w.winfo_height()
        count = 0
        def forward(e,seq):
            options = dict(x=e.x_root-w.winfo_rootx(),y=e.y_root-w.winfo_rooty(),state=e.state)
            if seq == "<MouseWheel>":
                options["delta"] = e.delta
            w.event_generate(seq,**options)

        def line(x,y,dx,dy,color):
            nonlocal count
            if dx < 1 or dy < 1:
                return
            if count == len(self._rules):
                rule = tk.Frame(w,bd=0,highlightthickness=0,takefocus=False)
                for seq in ("<ButtonPress-1>","<ButtonRelease-1>","<B1-Motion>","<MouseWheel>"):
                    rule.bind(seq,lambda e,s=seq:forward(e,s))
                self._rules.append(rule)
            rule = self._rules[count]
            count += 1
            rule.configure(bg=color)
            rule.place(x=x,y=y,width=dx,height=dy,bordermode="outside")

        if self._style & BORDER_SIMPLE:
            for x in (0,width-1):
                line(x,0,1,height,"#646464")
            for y in (0,height-1):
                line(0,y,width,1,"#646464")
        columns = [w.column(i,"width") for i in range(len(self.columns))]
        first = 1-round(sum(columns)*w.xview()[0])
        right = first + sum(columns)-1
        selected = w.selection()
        box = w.bbox(selected[0]) if selected else ()
        active = w.focus_get() == w
        if box:
            _,y,_,h = box
            edge = "#99c6ed" if active else "#949494"
            for yy in (y,y+h-1):
                line(first+1,yy,right-first-1,1,edge)
                for xx in (first,right):
                    line(xx,yy,1,1,"#9d9d9d")
            for xx in (first,right):
                line(xx,y+1,1,h-2,edge)
        start = next((i for i in range(1,min(128,height)) if w.identify_region(2,i) not in ("heading","separator")),height)
        x = first-1
        for cw in columns:
            x += cw
            if not 0 < x < width-1:
                continue
            line(x,start,1,height-start-1,"#ebf4fe")
            if box:
                cap = "#91969c" if x==right else "#888e93"
                for yy in (y,y+h-1):
                    line(x,yy,1,1,cap)
                line(x,y+1,1,h-2,"#888e93" if x==right else "#c8d0d8")
        for rule in self._rules[count:]:
            rule.place_forget()

    def _notify_selection(self, event=None):
        self._queue_rules()
        selected = self.native.selection()
        if selected != self._reported_selection:
            self._reported_selection = selected
            if selected:
                self._emit(EVT_LIST_ITEM_SELECTED, index=int(selected[0]))

    def InsertColumn(self, i, title, format=0, width=100):
        self.columns.insert(i, (title, width))
        self.native.configure(columns=list(range(len(self.columns))))
        for j, (t, w) in enumerate(self.columns):
            self.native.heading(j, text=t, anchor="w")
            self.native.column(j, width=max(1, w), stretch=False)

    def InsertItem(self, i, t):
        self.native.insert("", i, iid=str(i), values=[t])
        return i

    def SetItem(self, i, c, t):
        self.native.set(str(i), c, t)

    def GetNextItem(self, *a, **kw):
        return int(self.native.selection()[0]) if self.native.selection() else -1

    def EnsureVisible(self, i):
        self.native.see(str(i))

    def SetItemState(self, i, s, mask):
        key = str(i)
        if mask & LIST_STATE_SELECTED:
            selected = key in self.native.selection()
            # Treeview queues a new selection event even if the row was already selected.
            if s & LIST_STATE_SELECTED and not selected:
                self.native.selection_set(key)
            elif not s & LIST_STATE_SELECTED and selected:
                self.native.selection_remove(key)
            # Notify while the caller's selection guard is still active.
            # The queued Tcl event then sees this selection as already reported.
            self._notify_selection()
        if mask & LIST_STATE_FOCUSED:
            if s & LIST_STATE_FOCUSED:
                self.native.focus(key)
            elif self.native.focus() == key:
                self.native.focus("")

    def DeleteAllItems(self):
        self.native.delete(*self.native.get_children())
        self._reported_selection = ()


class Dialog(Frame):
    def __init__(self, parent, *a, **kw):
        kw.setdefault("style", DEFAULT_DIALOG_STYLE)
        super().__init__(parent, *a, **kw)
        self.result = tk.IntVar(self.native, value=-1)
        self.native.protocol("WM_DELETE_WINDOW", lambda: self.EndModal(ID_CANCEL))
        self.native.bind("<Escape>", lambda e: self.EndModal(ID_CANCEL))

    def CentreOnParent(self):
        if not self._parent:
            return self.Centre()
        x, y, w, h = self._parent.GetScreenRect()
        self.Move(x + (w - self._rect.width) // 2, y + (h - self._rect.height) // 2)

    def SetDefaultItem(self, b):
        self.native.bind("<Return>", lambda e: b._emit(EVT_BUTTON))

    def EndModal(self, result):
        self.native.grab_release()
        self.Hide()
        self.result.set(result)

    def ShowModal(self):
        self.Show()
        self.native.wait_visibility()
        self.native.grab_set()
        self.native.wait_variable(self.result)
        return self.result.get()


class FileDialog:
    def __init__(self, parent, message="", defaultDir="", defaultFile="", wildcard="", style=0, **kw):
        self.parent = parent.native if parent else _root()
        self.options = dict(
            parent=self.parent, title=message, initialdir=defaultDir or None, initialfile=defaultFile or None
        )
        if wildcard:
            parts = wildcard.split("|")
            self.options["filetypes"] = (
                list(zip(parts[::2], parts[1::2])) if len(parts) > 1 else [("Files", wildcard)]
            )
        self.style = style
        self.paths = []

    def ShowModal(self):
        paths = (
            filedialog.askopenfilenames(**self.options)
            if self.style & FD_MULTIPLE
            else [filedialog.askopenfilename(**self.options)]
        )
        self.paths = list(filter(None, paths))
        return ID_OK if self.paths else ID_CANCEL

    def GetPath(self):
        return self.paths[0] if self.paths else ""

    def GetPaths(self):
        return self.paths

    def Destroy(self):
        self.parent = None


class DirDialog(FileDialog):
    def ShowModal(self):
        self.paths = [filedialog.askdirectory(parent=self.parent)]
        return ID_OK if self.paths[0] else ID_CANCEL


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
        c = colorchooser.askcolor(str(self.data.c), parent=self.parent)[1]
        if not c:
            return ID_CANCEL
        self.data.SetColour(Colour(c))
        return ID_OK


def MessageBox(message, caption="", style=0, parent=None, **kw):
    w = parent.native if parent else _root()
    if style & YES_NO:
        return YES if messagebox.askyesno(caption, message, parent=w) else ID_CANCEL
    fn = (
        messagebox.showerror
        if style & ICON_ERROR
        else messagebox.showwarning
        if style & ICON_WARNING
        else messagebox.showinfo
    )
    fn(caption, message, parent=w)
    return ID_OK


class MessageDialog(FileDialog):
    def __init__(self, parent, message, caption, style=0):
        self.args = message, caption, style, parent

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
                _root().clipboard_clear()
                _root().clipboard_append(self.text)
            else:
                self.rich[item.key] = item.data
        return True

    def IsSupported(self, k):
        try:
            return k in self.rich and _root().clipboard_get() == self.text
        except tk.TclError:
            return False

    def GetData(self, item):
        try:
            if isinstance(item, TextDataObject):
                item.text = _root().clipboard_get()
            elif self.IsSupported(item.key):
                item.data = self.rich[item.key]
            else:
                return False
            return True
        except tk.TclError:
            return False


TheClipboard = _Clipboard()


class TextAttr:
    def __init__(self, fg, bg):
        self.fg, self.bg = fg, bg


def GetNumberFromUser(message, prompt, caption, value=0, min=0, max=100, parent=None):
    n = simpledialog.askinteger(
        caption,
        message + "\n" + prompt,
        initialvalue=value,
        minvalue=min,
        maxvalue=max,
        parent=parent.native if parent else _root(),
    )
    return n if n is not None else -1


def GetTextFromUser(message, caption="", default_value="", parent=None):
    return (
        simpledialog.askstring(
            caption, message, initialvalue=default_value, parent=parent.native if parent else _root()
        )
        or ""
    )


class SingleChoiceDialog(Dialog):
    def __init__(self, parent, message, caption, choices):
        super().__init__(parent, title=caption)
        self.SetSize(380, 190)
        label = StaticText(self, label=message)
        label.SetSize(10, 10, 360, 50)
        self.choice = Choice(self, choices=choices)
        self.choice.SetSize(15, 65, 350, 32)
        if choices:
            self.choice.SetSelection(0)
        for i, (text, result) in enumerate((("Cancel", ID_CANCEL), ("OK", ID_OK))):
            button = Button(self, label=text)
            button.SetSize(165 + i * 100, 130, 90, 35)
            button.Bind(EVT_BUTTON, lambda e, r=result: self.EndModal(r))
        self.CentreOnParent()

    def GetSelection(self):
        return self.choice.GetSelection()


class Menu:
    def __init__(self):
        self.native = tk.Menu(_root(), tearoff=False)
        self.actions = {}

    def Append(self, id, label):
        item = next(_ids) if id == ID_ANY else id
        self.native.add_command(
            label=label, command=lambda: self.actions[item](Event(EVT_MENU, item, owner=self))
        )
        return item

    def AppendSeparator(self):
        self.native.add_separator()

    def Bind(self, kind, fn, item):
        self.actions[item] = fn

    def show(self, parent, p):
        done = tk.BooleanVar(_root())
        self.native.bind("<Unmap>", lambda e: done.set(True))
        try:
            self.native.tk_popup(*p)
            self.native.wait_variable(done)
        finally:
            self.native.grab_release()

    def Destroy(self):
        self.native.destroy()
