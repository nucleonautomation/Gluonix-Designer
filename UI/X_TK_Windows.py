"""Win32 rasterization for Tk drawing contexts. Pixel coordinates are device pixels."""

import atexit
import os
from functools import lru_cache
import ctypes as C
from ctypes import c_void_p as Ptr, c_int as Int, c_uint as UInt, c_float as Real, byref
from PIL import Image


class Startup(C.Structure):
    _fields_ = [
        ("version", UInt),
        ("callback", Ptr),
        ("no_thread", Int),
        ("no_codecs", Int),
    ]


lib = C.WinDLL("gdiplus", winmode=0x800) if os.name == "nt" else None
token = Ptr()


def _bind(name, *types):
    if lib is None:
        return None
    fn = getattr(lib, name)
    fn.argtypes = types
    fn.restype = Int

    def call(*args):
        status = fn(*args)
        if status:
            raise OSError(f"{name} returned {status}")

    return call


if lib is not None:
    _bind("GdiplusStartup", Ptr, Ptr, Ptr)(byref(token), byref(Startup(1)), None)
    lib.GdiplusShutdown.argtypes = [Ptr]
    lib.GdiplusShutdown.restype = None
    atexit.register(lib.GdiplusShutdown, token)
_create = _bind("GdipCreateBitmapFromScan0", Int, Int, Int, Int, Ptr, Ptr)
_context = _bind("GdipGetImageGraphicsContext", Ptr, Ptr)
_dispose = _bind("GdipDisposeImage", Ptr)
_end = _bind("GdipDeleteGraphics", Ptr)
_smooth = _bind("GdipSetSmoothingMode", Ptr, Int)
_offset = _bind("GdipSetPixelOffsetMode", Ptr, Int)
_pen = _bind("GdipCreatePen1", UInt, Real, Int, Ptr)
_brush = _bind("GdipCreateSolidFill", UInt, Ptr)
_delpen = _bind("GdipDeletePen", Ptr)
_delbrush = _bind("GdipDeleteBrush", Ptr)
_path = _bind("GdipCreatePath", Int, Ptr)
_arc = _bind("GdipAddPathArc", Ptr, *([Real] * 6))
_line = _bind("GdipAddPathLine2", Ptr, Ptr, Int)
_ellipse = _bind("GdipAddPathEllipse", Ptr, Real, Real, Real, Real)
_close = _bind("GdipClosePathFigure", Ptr)
_delpath = _bind("GdipDeletePath", Ptr)
_fill = _bind("GdipFillPath", Ptr, Ptr, Ptr)
_draw = _bind("GdipDrawPath", Ptr, Ptr, Ptr)
_rectangle = _bind("GdipAddPathRectangle", Ptr, Real, Real, Real, Real)
_join = _bind("GdipSetPenLineJoin", Ptr, Int)
_cap = _bind("GdipSetPenLineCap197819", Ptr, Int, Int, Int)


def _argb(color):
    r, g, b, a = color
    return (a << 24) | (r << 16) | (g << 8) | b


class Surface:
    def __init__(self, background):
        self.size = w, h = background.size
        self.pixels = C.create_string_buffer(background.tobytes("raw", "BGRX"))
        self.bitmap, self.graphics = Ptr(), Ptr()
        _create(w, h, w * 4, 0x22009, self.pixels, byref(self.bitmap))
        try:
            _context(self.bitmap, byref(self.graphics))
            _smooth(self.graphics, 4)
            _offset(self.graphics, 4)
        except Exception:
            self.close()
            raise

    def close(self):
        if self.graphics:
            _end(self.graphics)
            self.graphics = None
        if self.bitmap:
            _dispose(self.bitmap)
            self.bitmap = None

    def image(self):
        self.close()
        return Image.frombytes("RGB", self.size, self.pixels.raw, "raw", "BGRX")

    def render(self, shape, data, fill, stroke, width):
        path, brush, pen = Ptr(), Ptr(), Ptr()
        _offset(self.graphics, 0 if stroke and stroke[3] and width % 2 else 4)
        _path(0, byref(path))
        try:
            if shape == "ellipse":
                _ellipse(path, *data)
            elif shape == "round":
                x, y, w, h, r = data
                d = min(2 * r, w, h)
                if d <= 0:
                    _rectangle(path, x, y, w, h)
                else:
                    for a, b, start in [
                        (x + w - d, y, -90),
                        (x + w - d, y + h - d, 0),
                        (x, y + h - d, 90),
                        (x, y, 180),
                    ]:
                        _arc(path, a, b, d, d, start, 90)
                    _close(path)
            else:
                points = (Real * (2 * len(data)))(*(v for pt in data for v in pt))
                _line(path, points, len(data))
                if shape == "fill":
                    _close(path)
            if fill and fill[3]:
                _brush(_argb(fill), byref(brush))
                _fill(self.graphics, brush, path)
            if stroke and stroke[3]:
                _pen(_argb(stroke), width, 2, byref(pen))
                _join(pen, 2)
                _cap(pen, 2, 2, 0)
                _draw(self.graphics, pen, path)
        finally:
            if pen:
                _delpen(pen)
            if brush:
                _delbrush(brush)
            _delpath(path)


def render(size, background, commands):
    surface = Surface(Image.new("RGB", size, background))
    try:
        for args in commands:
            surface.render(*args)
        return surface.image()
    finally:
        surface.close()


# Integer drawing uses the Win32 raster rules for endpoints and pen widths.


_gdi = C.WinDLL("gdi32", winmode=0x800) if os.name == "nt" else None


def _function(name, result, *arguments):
    if _gdi is None:
        return None
    function = getattr(_gdi, name)
    function.argtypes = arguments
    function.restype = result
    return function


_dc = _function("CreateCompatibleDC", Ptr, Ptr)
_delete_dc = _function("DeleteDC", Int, Ptr)
_dib = _function("CreateDIBSection", Ptr, Ptr, Ptr, UInt, Ptr, Ptr, UInt)
_select = _function("SelectObject", Ptr, Ptr, Ptr)
_stock = _function("GetStockObject", Ptr, Int)
_delete = _function("DeleteObject", Int, Ptr)
_newbrush = _function("CreateSolidBrush", Ptr, UInt)
_newpen = _function("CreatePen", Ptr, Int, Int, UInt)
_round = _function("RoundRect", Int, Ptr, *([Int] * 6))
_oval = _function("Ellipse", Int, Ptr, *([Int] * 4))
_rect = _function("Rectangle", Int, Ptr, *([Int] * 4))
_polygon = _function("Polygon", Int, Ptr, Ptr, Int)
_polyline = _function("Polyline", Int, Ptr, Ptr, Int)
_flush = _function("GdiFlush", Int)


def _rgb(color):
    return color[0] | (color[1] << 8) | (color[2] << 16)


def _raster(shape, w, h, padding, data, fill, stroke, width):
    # Negative DIB height selects top-down scan lines. Untouched pixels retain
    # the high byte, which becomes transparency when returned to the canvas.
    header = (Int * 10)(40, w, -h, (32 << 16) | 1)
    pixels = Ptr()
    dc = _dc(None)
    if not dc:
        raise C.WinError()
    objects = []
    try:
        bitmap = _dib(dc, header, 0, byref(pixels), None, 0)
        if not bitmap:
            raise C.WinError()
        objects.append(bitmap)
        C.memset(pixels, 255, w * h * 4)
        brush, pen = _stock(5), _stock(8)
        if fill and fill[3]:
            brush = _newbrush(_rgb(fill))
            objects.append(brush)
        if stroke and stroke[3]:
            pen = _newpen(0, width, _rgb(stroke))
            objects.append(pen)
        for resource in (bitmap, brush, pen):
            if not resource or not _select(dc, resource):
                raise C.WinError()
        bounds = padding, padding, w - padding, h - padding
        if shape == "oval":
            ok = _oval(dc, *bounds)
        elif shape == "round":
            ok = _round(dc, *bounds, data, data)
        elif shape == "rect":
            ok = _rect(dc, *bounds)
        else:
            points = (Int * len(data))(*(v + padding for v in data))
            op = _polygon if shape == "polygon" else _polyline
            ok = op(dc, points, len(data) // 2)
        if not ok or not _flush():
            raise C.WinError()
        image = Image.frombytes(
            "RGBA", (w, h), C.string_at(pixels, w * h * 4), "raw", "BGRA"
        )
        image.putalpha(image.getchannel("A").point(lambda a: 255 - a))
        return image
    finally:
        _delete_dc(dc)
        for resource in objects:
            if resource:
                _delete(resource)


_cached = lru_cache(maxsize=128)(_raster)


def raster(shape, w, h, padding, data, fill, stroke, width):
    fn = _cached if w * h <= 16384 else _raster
    return fn(shape, w, h, padding, data, fill, stroke, width)


_font = _function("CreateFontW", Ptr, *([Int] * 13), C.c_wchar_p)
_text_size = _function("GetTextExtentPoint32W", Int, Ptr, C.c_wchar_p, Int, Ptr)
_text_out = _function("TextOutW", Int, Ptr, Int, Int, C.c_wchar_p, Int)
_text_color = _function("SetTextColor", UInt, Ptr, UInt)
_bg_color = _function("SetBkColor", UInt, Ptr, UInt)
_bg_mode = _function("SetBkMode", Int, Ptr, Int)


@lru_cache(maxsize=256)
def glyph(text, family, height, weight, underline, foreground=None, background=None):
    """Use system font linking for symbols without a glyph in the requested face."""
    dc = _dc(None)
    if not dc:
        raise C.WinError()
    font = bitmap = None
    try:
        font = _font(height, 0, 0, 0, weight, 0, underline, 0, 1, 0, 0, 0, 0, family)
        size = (Int * 2)()
        length = len(text.encode("utf-16-le")) // 2
        if not font or not _select(dc, font) or not _text_size(dc, text, length, size):
            raise C.WinError()
        w, h = size
        if foreground is None or min(w, h) < 1:
            return w, h
        header = (Int * 10)(40, w, -h, (32 << 16) | 1)
        pixels = Ptr()
        bitmap = _dib(dc, header, 0, byref(pixels), None, 0)
        if not bitmap or not _select(dc, bitmap):
            raise C.WinError()
        _text_color(dc, _rgb(foreground))
        _bg_color(dc, _rgb(background))
        if not _text_out(dc, 0, 0, text, length) or not _flush():
            raise C.WinError()
        return Image.frombytes(
            "RGB", (w, h), C.string_at(pixels, w * h * 4), "raw", "BGRX"
        )
    finally:
        _delete_dc(dc)
        if bitmap:
            _delete(bitmap)
        if font:
            _delete(font)


if os.name == "nt":
    _user = C.WinDLL("user32", winmode=0x800)
    _controls = C.WinDLL("comctl32", winmode=0x800)
    _callback = C.WINFUNCTYPE(C.c_ssize_t, Ptr, UInt, Ptr, Ptr, C.c_size_t, C.c_size_t)
    _controls.SetWindowSubclass.argtypes = (Ptr, _callback, C.c_size_t, C.c_size_t)
    _controls.DefSubclassProc.argtypes = (Ptr, UInt, Ptr, Ptr)
    _controls.DefSubclassProc.restype = C.c_ssize_t
    _user.CreateWindowExW.argtypes = (
        UInt,
        C.c_wchar_p,
        C.c_wchar_p,
        UInt,
        Int,
        Int,
        Int,
        Int,
        Ptr,
        Ptr,
        Ptr,
        Ptr,
    )
    _user.CreateWindowExW.restype = Ptr
    _user.SetWindowTextW.argtypes = (Ptr, C.c_wchar_p)
    _user.SystemParametersInfoW.argtypes = (UInt, UInt, Ptr, UInt)
    _user.MoveWindow.argtypes = (Ptr, Int, Int, Int, Int, Int)
    _user.SendMessageW.argtypes = (Ptr, UInt, Ptr, Ptr)
    _user.SendMessageW.restype = C.c_ssize_t

    _labels = {}

    @_callback
    def _label_proc(hwnd, msg, wp, lp, ident, data):
        if msg == 0x138:  # WM_CTLCOLORSTATIC
            label = _labels.get(hwnd)
            if label and label.child == lp and label.brush:
                _text_color(wp, label.foreground)
                _bg_color(wp, label.background)
                _bg_mode(wp, 1)
                return label.brush
        if msg == 0x82:  # WM_NCDESTROY
            label = _labels.pop(hwnd, None)
            if label:
                label.close()
        return _controls.DefSubclassProc(hwnd, msg, wp, lp)


def caret_width():
    """Respect the system accessibility setting for the insertion caret."""
    width = UInt(1)
    _user.SystemParametersInfoW(0x2006, 0, byref(width), 0)
    return max(1, width.value)


class TransparentLabel:
    """Use the system static control for foreground-only captions on painted panels."""

    child = brush = font = None
    settings = size = None

    def __init__(self, master):
        if not _controls.SetWindowSubclass(master, _label_proc, 1, 0):
            raise C.WinError()
        _labels[master] = self
        # Child, visible, no prefix expansion, left-aligned without wrapping.
        self.child = _user.CreateWindowExW(
            0, "STATIC", "", 0x5000008C, 0, 0, 0, 0, master, None, None, None
        )
        if not self.child:
            _labels.pop(master, None)
            raise C.WinError()

    def configure(self, text, family, height, weight, underline, fg, bg, width, rows):
        settings = (text, family, height, weight, underline, fg, bg)
        if min(width, rows) <= 1:
            width = rows = 0
        if settings == self.settings and self.size == (width, rows):
            return
        if settings != self.settings:
            font = _font(
                height, 0, 0, 0, weight, 0, underline, 0, 1, 0, 0, 0, 0, family
            )
            brush = _newbrush(_rgb(bg))
            if not font or not brush:
                if font:
                    _delete(font)
                if brush:
                    _delete(brush)
                raise C.WinError()
            old = self.font, self.brush
            self.font, self.brush = font, brush
            self.foreground, self.background = _rgb(fg), _rgb(bg)
            self.settings = settings
            _user.SendMessageW(self.child, 0x30, self.font, 1)
            _user.SetWindowTextW(self.child, text)
            for item in old:
                if item:
                    _delete(item)
        self.size = width, rows
        _user.MoveWindow(self.child, 0, 0, width, rows, 1)

    def close(self):
        for item in (self.brush, self.font):
            if item:
                _delete(item)
        self.brush = self.font = self.child = None
