"""Native Tk OpenGL surfaces using WGL on Windows and GLX on X11."""

import ctypes as C
import sys, os

from pathlib import Path
from . import X_Mesa
from tkinter import Frame
from .X_Tk import Window

_driver = None
_Choice = None
_Error = None

def _Activate(Folder):
    global _driver, _Directory_Handle
    if not Folder:
        return
    Folder = Path(Folder).resolve()
    if sys.platform == "win32":
        if not os.environ.get("NATIVE_MESA"):
            os.environ["GALLIUM_DRIVER"] = "llvmpipe"
        _Directory_Handle = os.add_dll_directory(str(Folder))
        _driver = C.WinDLL(str(Folder/"opengl32.dll"))
        from OpenGL import platform
        platform.PLATFORM.GL = _driver
        for Key in ("getExtensionProcedure", "GetCurrentContext"):
            platform.PLATFORM.__dict__.pop(Key, None)
        platform.PLATFORM.install(platform.__dict__)
    elif sys.platform.startswith("linux"):
        os.environ.update(LIBGL_ALWAYS_SOFTWARE="true", GALLIUM_DRIVER="llvmpipe",
                          LIBGL_DRIVERS_PATH=str(Folder), __GLX_VENDOR_LIBRARY_NAME="mesa")
        # GLVND reuses the selected vendor by SONAME. No global library path change.
        _driver = C.CDLL(str(Folder/"libGLX_mesa.so.0"), mode=C.RTLD_GLOBAL)

def Select_Graphics(Choice):
    global _Choice, _Error
    if _Choice is not None:
        return
    _Choice = Choice
    _Error = Choice[2]
    if not _Error:
        try:
            _Activate(Choice[0])
        except (OSError, ImportError) as Error:
            _Error = str(Error)

def _check_system_graphics():
    if _Choice is None:
        Select_Graphics(X_Mesa.Resolve())
    if _Error:
        raise RuntimeError(_Error)

def Initialize_Driver():
    # Direct UI scripts may construct Scene without the saved-project launcher.
    Target = X_Mesa.Host()
    if _Choice is None and (os.environ.get("NATIVE_MESA") or (Path(sys.prefix)/"Graphics/Mesa").is_dir()
                            or Target and X_Mesa.Installed(Target)):
        Select_Graphics(X_Mesa.Resolve())

def Probe(Folder):
    from tkinter import Tk
    from types import SimpleNamespace
    _Activate(Folder)
    Root = Tk()
    Root.withdraw()
    Root.update()
    Context = GLContext(SimpleNamespace(GetHandle=Root.winfo_id,native=Root))
    try:
        from OpenGL import GL
        Version = GL.glGetString(GL.GL_VERSION).decode().split()[0]
        if tuple(map(int, Version.split(".")[:2])) < (3,3):
            raise RuntimeError("OpenGL 3.3 required")
        print(Version, GL.glGetString(GL.GL_RENDERER).decode(errors="replace"), flush=True)
    finally:
        Context.close()
        Root.destroy()

P = C.c_void_p
I = C.c_int
XID = C.c_ulong


def _func(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype = result
    f.argtypes = args
    return f


class GLCanvas(Window):
    _factory = Frame

    def __init__(self, parent):
        _check_system_graphics()
        super().__init__(parent)

    def SetCurrent(self, ctx):
        return ctx.activate()

    def SwapBuffers(self):
        if self._Context.swap() == 0:
            raise RuntimeError("OpenGL buffer presentation failed.")

    def _destroyed(self, event):
        if event.widget != self.native:
            return
        try:
            super()._destroyed(event)
        finally:
            if getattr(self, "_Context", None):
                self._Context.close()


class GLContext:
    def __init__(self, surface):
        self.handle = None
        self.window = surface.GetHandle()
        if sys.platform == "win32":
            self._wgl()
        elif sys.platform.startswith("linux"):
            # Publish the new XID before GLX looks it up on a second connection.
            surface.native.winfo_pointerxy()
            self._glx()
        else:
            raise RuntimeError("OpenGL surfaces require Windows or Linux/X11")
        if not self.handle or not self.activate():
            self.close()
            raise RuntimeError("Failed to create an OpenGL context for this Tk window")

    def _wgl(self):
        user, gl = C.windll.user32, _driver or C.windll.opengl32
        dc = _func(user, "GetDC", P, P)(self.window)
        if not dc:
            raise C.WinError()
        self._release = lambda: _func(user, "ReleaseDC", I, P, P)(self.window, dc)
        # PIXELFORMATDESCRIPTOR, 32-bit RGBA, double buffered, 24-bit depth.
        desc = (C.c_ubyte * 40)()
        desc[0], desc[2], desc[4], desc[9], desc[16], desc[23] = 40, 1, 37, 32, 8, 24
        # Windows dispatches hardware pixel formats through GDI. Standalone Mesa owns its WGL surface.
        Surface_API = _driver or C.windll.gdi32
        Prefix = "wgl" if _driver else ""
        index = _func(Surface_API, Prefix+"ChoosePixelFormat", I, P, P)(dc, desc)
        if not index or not _func(Surface_API, Prefix+"SetPixelFormat", I, P, I, P)(dc, index, desc):
            self._release()
            raise C.WinError()
        self.handle = _func(gl, "wglCreateContext", P, P)(dc)
        make = _func(gl, "wglMakeCurrent", I, P, P)
        self.activate = lambda: bool(make(dc, self.handle))
        self.swap = lambda: _func(Surface_API, Prefix+"SwapBuffers", I, P)(dc)
        self._clear = lambda: make(None, None)
        self._delete = _func(gl, "wglDeleteContext", I, P)

    def _glx(self):
        x = C.CDLL("libX11.so.6")
        gl = C.CDLL("libGL.so.1")
        display = _func(x, "XOpenDisplay", P, C.c_char_p)(None)
        if not display:
            raise RuntimeError("Cannot open X11 display")
        self._release = lambda: _func(x, "XCloseDisplay", I, P)(display)

        class VisualInfo(C.Structure):
            _fields_ = [
                ("visual", P),
                ("visualid", XID),
                ("screen", I),
                ("depth", I),
                ("kind", I),
                ("r", XID),
                ("g", XID),
                ("b", XID),
                ("size", I),
                ("bits", I),
            ]

        attr = C.create_string_buffer(512)
        if not _func(x, "XGetWindowAttributes", I, P, XID, P)(display, self.window, attr):
            self._release()
            raise RuntimeError("No X11 window attributes")
        visual = P.from_buffer(attr, 24).value
        template = VisualInfo()
        template.visualid = _func(x, "XVisualIDFromVisual", XID, P)(visual)
        count = I()
        info = _func(x, "XGetVisualInfo", P, P, C.c_long, P, P)(display, 1, C.byref(template), C.byref(count))
        if not info:
            self._release()
            raise RuntimeError("No matching visual for this Tk window")
        try:
            self.handle = _func(gl, "glXCreateContext", P, P, P, P, I)(display, info, None, 1)
        finally:
            _func(x, "XFree", I, P)(info)
        make = _func(gl, "glXMakeCurrent", I, P, XID, P)
        self.activate = lambda: bool(make(display, self.window, self.handle))
        self.swap = lambda: _func(gl, "glXSwapBuffers", None, P, XID)(display, self.window)
        self._clear = lambda: make(display, 0, None)
        self._delete = lambda h: _func(gl, "glXDestroyContext", None, P, P)(display, h)

    def IsOK(self):
        return bool(self.handle)

    def close(self):
        if self.handle:
            self._clear()
            self._delete(self.handle)
            self.handle = None
        if self._release:
            self._release()
            self._release = None
