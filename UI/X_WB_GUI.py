import os
import sys
import time
import uuid
import traceback

from . import X_Surface as UI
from .X_Platform import Select
from .X_Base import _Color, _Apply_Surface_Compat, _Call_Later
from .X_Sessions import Sessions


class _Meta(type):
    @property
    def _Instance(cls):
        return UI.GetApp().gui

    @_Instance.setter
    def _Instance(cls, value):
        UI.GetApp().gui = value


class Browser_Window(Sessions, metaclass=_Meta):
    """Browser lifecycle and per-connection state for the shared GUI."""

    def __getattribute__(self, name):
        app = UI.App.Get()
        if app and app.gui is not None and getattr(app, "prototype", None) is self:
            return object.__getattribute__(app.gui, name)
        return object.__getattribute__(self, name)

    def __setattr__(self, name, value):
        app = UI.App.Get()
        if app and app.gui is not None and getattr(app, "prototype", None) is self:
            self = app.gui
        object.__setattr__(self, name, value)

    def __init__(self, *Args, Base=None, **KArgs):
        Select(Base)
        if hasattr(self, "_Initialized"):
            if KArgs:
                self.Config(**KArgs)
            return
        self._Config = {
            "Error_Display": True,
            "Error_Log": False,
            "Error_Callback": None,
            "Title": "Webapp",
            "Use_Client_Area": False,
            "Icon": "",
            "App_User_Model_ID": "",
            "IP": "127.0.0.1",
            "Port": 17792,
            "Reload": False,
            "Timeout": 300,
            "Show": True,
            "Background": "#F0F0F0",
            "Foreground": "#111111",
            "Font_Size_Mode": "Medium",
            "Font_Scale": None,
            "Font_Bold": False,
            "Font_Family": "Segoe UI",
            "Width": 900,
            "Height": 600,
            "Min_Width": None,
            "Min_Height": None,
            "Min_Size": None,
            "Max_Width": None,
            "Max_Height": None,
            "WM_Aspect": None,
            "Aspect_Width": None,
            "Aspect_Height": None,
            "Padding": 0,
            "Gap": 0,
            "Classes": "",
            "Style": "",
            "Body_Classes": "",
            "Body_Style": "",
            "Visible": True,
            "Full_Screen": False,
            "Persistent": False,
            "Always_On_Top": False,
            "Scroll": True,
            "Scroll_X": None,
            "Scroll_Y": None,
            "Context_Menu": True,
            "Welcome_Message": False,
            "HTTPS": True,
            "Certificate": None,
            "Private_Key": None,
            "Certificate_Path": None,
            "Certificate_Hosts": (),
            "Require_HTTPS": False,
            "Access": None,
            "Max_Sessions": 64,
            "Max_Clients": 128,
            "Session_Timeout_Function": None,
            "Session_Lifetime": 86400,
            "Reconnect_Timeout": 30,
            "Upload_Limit": 33554432,
            "Allowed_Origins": (),
            "Allowed_Hosts": (),
            "Explorer_Root": None,
            "Network_Control": False,
            "Storage_Secret": "",
            "Storage_Path": None,
            "Storage_Clear_On_Start": False,
            "Session_Enabled": True,
            "Session_Registry_Name": "Webapp_Sessions",
            "Session_Timeout": 0,
            "Session_Heartbeat": 15,
            "Session_Cleanup_Interval": 30,
            "Left": None,
            "Top": None,
            "Resizable": True,
            "Toolbar": True,
            "Closable": True,
            "Appearance": "System",
            "Theme": "blue",
            "Theme_Mode": None, "Theme_Defaults": True, "Theme_Palettes": None,
            "On_Theme_Change": None, "On_Ready": None,
            "Hide_Content_On_Drag": True,
            "Windows_Hide_Content_On_Drag": True,
            "Hide_Content_On_Drag_Focus": True,
        }
        self._Init_Window_State()
        self._Initialized = True
        self._Type = "GUI"
        for Each, Value in self._Config.items():
            setattr(self, "_" + Each, Value)
        self._Log_Folder = "./Log"
        self._Log_File = "Webapp_Error.log"
        self._Error = []
        self._Widget = []
        self._Popup = []
        self._Body = None
        self._Binding = {}
        self._Page_Function = None
        self._Page_Args = []
        self._Page_KArgs = {}
        self._Page_Route = "/"
        self._Page_Registered = False
        self._Start_Function = None
        self._Start_Args = []
        self._Start_KArgs = {}
        self._After_Queue = []
        self._After_Timer = {}
        self._Picker_Popup_Window = {}
        self._Ready_Function = []
        self._Created = False
        self._Building_Page = False
        self._Global_UI = False
        self._Focus_Owner = None
        self._Focus_Type = None
        self._Frame = None
        self._Grid_Row = 0
        self._Grid_Column = 0
        self._Direction = "column"
        self._Window_Closed = False
        self._Started = False
        self._Restore_Geometry = None
        self._Window_State = "normal"
        self._Window_Layout_Pending = False
        self._Window_Layout_Running = False
        self._Icon_Image = None
        self._Icon_Objects = []
        self._Server = None
        self._App = UI.GetApp()
        self._init_sessions()
        if KArgs:
            self.Config(**KArgs)

    def _Ensure_App(self):
        return UI.GetApp()

    def Serve(self):
        if self._Server and self._Server.running:
            return self._Server
        from .X_Server import Server

        self._Server = Server(self)
        return self._Server

    def Start(self):
        if self._App.connected:
            if not self._Created:
                self.Create()
            if self._Start_Function:
                self._Maybe_Call(self._Start_Function, *self._Start_Args, **self._Start_KArgs)
            self.Show()
            return self
        if self._Created and not self._Page_Function:
            self.Show()
        server = self.Serve()
        try:
            if sys.stdout is not None:
                print("Listening at", server.url, flush=True)
            server.join()
        finally:
            server.stop()
        return self

    def Stop(self):
        if self._Server:
            self._Server.stop()

    def _Screen_Value(self, Value, Axis, Default):
        try:
            if Value in [None, False, ""]:
                return Default
            Text = str(Value).strip().lower()
            Display = UI.Display(0).GetClientArea()
            Base = Display.width if Axis == "Width" else Display.height
            if Text.endswith("vw"):
                return int(round(Display.width * float(Text[:-2]) / 100.0))
            if Text.endswith("vh"):
                return int(round(Display.height * float(Text[:-2]) / 100.0))
            if Text.endswith("%"):
                return int(round(Base * float(Text[:-1]) / 100.0))
            if Text.endswith("px"):
                return int(round(float(Text[:-2])))
            return int(round(float(Text)))
        except Exception:
            return Default

    def _Apply_Icon(self):
        try:
            if self._Frame is None or self._Icon in [None, False, ""]:
                return self
            File = self._Asset_Path(str(self._Icon))
            if os.path.exists(File):
                Icons = self._Load_Icon_List(File)
                if len(Icons) > 0:
                    Bundle = UI.IconBundle()
                    for Icon in Icons:
                        Bundle.AddIcon(Icon)
                    self._Frame.SetIcons(Bundle)
                    self._Icon_Objects = Icons + [Bundle]

            return self
        except Exception as E:
            self.Error(f"{self._Type} -> _Apply_Icon -> {E}")
            return self

    def _Apply_Window(self):
        try:
            if self._Frame is None:
                return self
            Width = self._Screen_Value(self._Width, "Width", 900)
            Height = self._Screen_Value(self._Height, "Height", 600)
            self._Frame.SetTitle(str(self._Title))

            Managed_State = bool(self._Full_Screen) or self._Window_Is_Maximized() or self._Frame.IsIconized()
            if not Managed_State:
                self._Frame.SetSize((Width, Height))
                if self._Left not in [None, False, ""] or self._Top not in [None, False, ""]:
                    self._Frame.SetPosition((int(self._Number(self._Left, 0)), int(self._Number(self._Top, 0))))
            if self._Min_Size not in [None, False, ""]:
                Size = int(self._Number(self._Min_Size, 1))
                self._Frame.SetMinSize((Size, Size))
            elif self._Min_Width not in [None, False, ""] or self._Min_Height not in [None, False, ""]:
                self._Frame.SetMinSize(
                    (int(self._Number(self._Min_Width, 1)), int(self._Number(self._Min_Height, 1)))
                )
            if self._Body is not None:
                self._Body.SetBackgroundColour(_Color(self._Background, "#F0F0F0"))
                self._Body.Refresh(False)
            self._Apply_Always_On_Top()
            self._Apply_Icon()
            return self
        except Exception as E:
            self.Error(f"{self._Type} -> _Apply_Window -> {E}")
            return self

    def _Apply_Always_On_Top(self):
        try:
            if self._Frame is None:
                return self
            Style = self._Frame.GetWindowStyleFlag()
            if bool(self._Always_On_Top):
                Style = Style | UI.STAY_ON_TOP
            else:
                Style = Style & ~UI.STAY_ON_TOP
            self._Frame.SetWindowStyleFlag(Style)

            if bool(self._Always_On_Top):
                self._Frame.Raise()
            return self
        except Exception as E:
            self.Error(f"{self._Type} -> _Apply_Always_On_Top -> {E}")
            return self

    def _Flush_After(self):
        try:
            Queue = list(self._After_Queue)
            self._After_Queue = []
            for After_Id, Delay, Function in Queue:
                if After_Id not in self._After_Timer:
                    continue
                Timer = _Call_Later(
                    self._Delay_MS(Delay),
                    lambda After_Id=After_Id, Function=Function: self._After_Run(After_Id, Function),
                )
                self._After_Timer[After_Id] = Timer
            return self
        except Exception as E:
            self.Error(f"{self._Type} -> _Flush_After -> {E}")
            return self

    def Create(self):
        try:
            self._Ensure_App()
            if self._Frame is None:
                Style = UI.DEFAULT_FRAME_STYLE
                if not self._Resizable:
                    Style = Style & ~(UI.RESIZE_BORDER | UI.MAXIMIZE_BOX)
                if bool(self._Always_On_Top):
                    Style = Style | UI.STAY_ON_TOP
                self._Frame = UI.Frame(None, title=str(self._Title), style=Style)
                _Apply_Surface_Compat(self._Frame)

                self._Body = UI.Panel(self._Frame)
                _Apply_Surface_Compat(self._Body)
                Sizer = UI.BoxSizer(UI.VERTICAL)
                Sizer.Add(self._Body, 1, UI.EXPAND)
                self._Frame.SetSizer(Sizer)
                if UI.Platform == "browser":
                    for Binder in [UI.EVT_SIZE, UI.EVT_ACTIVATE, UI.EVT_SHOW, UI.EVT_ICONIZE]:
                        self._Frame.Bind(Binder, self._On_Window_Layout)
                self._Apply_Window_Decoration()
            self._Created = True
            self._Apply_Theme()
            self._Apply_Window()
            self._Build_Page()
            self._Flush_After()
            self._Run_Ready()
            if self._Visible and self._Show:
                self.Show()
            return self
        except Exception as E:
            self.Error(f"{self._Type} -> Create -> {E}")
            return self

    def Show(self):
        try:
            if not self._Created:
                self.Create()
            self._Frame.Show(True)

            self._Apply_Icon()
            Function = self._Binding.get("On_Show", None)
            if Function:
                self._Maybe_Call(Function)
            return self
        except Exception as E:
            self.Error(f"{self._Type} -> Show -> {E}")
            return self

    def Scroll(self, Value=None, X=None, Y=None):
        try:
            if Value is not None:
                self._Scroll = Value
            if X is not None:
                self._Scroll_X = X
            if Y is not None:
                self._Scroll_Y = Y
            self._App.ops.append(["scroll", self._Scroll, self._Scroll_X, self._Scroll_Y])
            return {"Scroll": self._Scroll, "Scroll_X": self._Scroll_X, "Scroll_Y": self._Scroll_Y}
        except Exception as E:
            self.Error(f"{self._Type} -> Scroll -> {E}")
            return {"Scroll": self._Scroll, "Scroll_X": self._Scroll_X, "Scroll_Y": self._Scroll_Y}

    def After(self, Delay, Function):
        try:
            After_Id = "After_" + uuid.uuid4().hex
            if not self._Created and self._Page_Function is not None:
                self._After_Timer[After_Id] = None
                self._After_Queue.append([After_Id, Delay, Function])
                return After_Id
            # Worker threads do not carry a client context. Queue on the owning
            # window even when the submitting thread has never run an event loop.
            owner = self._App
            token = UI._context.set(owner)
            try:
                with owner.callback_lock:
                    self._After_Timer[After_Id] = UI.CallLater(
                        self._Delay_MS(Delay), self._After_Run, After_Id, Function
                    )
            finally:
                UI._context.reset(token)
            return After_Id
        except Exception as E:
            self.Error(f"{self._Type} -> After -> {E}")

    def Timer(self, Delay, Function, Once=True):
        try:
            Interval = self._Delay_MS(Delay)
            from .X_Base import _Call_Later_Handle

            handle = _Call_Later_Handle()

            def Repeat():
                if handle._Stopped:
                    return
                self._Maybe_Call(Function)
                if not Once and not handle._Stopped:
                    handle._Set_Timer(UI.CallLater(max(1, Interval), Repeat))

            def schedule():
                if not handle._Stopped:
                    handle._Set_Timer(UI.CallLater(Interval, Repeat))

            if UI.App.Get() is self._App:
                schedule()
            else:
                self._App.post(schedule)
            return handle
        except Exception as E:
            self.Error(f"{self._Type} -> Timer -> {E}")

    def Restart(self):
        try:
            self.Close()
            self._Frame = None
            self._Created = False
            self._Window_Closed = False
            self._App.top = None
            return self.Create()
        except Exception as E:
            self.Error(f"{self._Type} -> Restart -> {E}")
            return self

    def Loading_Bar(self, Value=None):
        UI.GetApp().ops.append(["loading", Value])
        return self

    def Notify(self, Message=""):
        UI.GetApp().ops.append(["notify", str(Message)])
        return self

    def Page(self, Function=None, *Args, **KArgs):
        self._Page_Route = KArgs.pop("Route", "/")
        self._Page_Function = Function
        self._Page_Args = list(Args)
        self._Page_KArgs = dict(KArgs)
        if self._Created:
            return self._Build_Page()
        return self

    def Ready(self, Function=None):
        if Function is not None:
            self._Ready_Function.append(Function)
            if self._Created and not self._Building_Page:
                self._Maybe_Call(Function)
        return self

    def _Picker_Raise_No_Activate(self, Window):
        Window.Raise()
        return True

    def _Picker_Show_No_Activate(self, Window):
        Window.Show()
        return self._Picker_Raise_No_Activate(Window)

    def Storage_Path(self, Value=None):
        if Value is not None:
            self._Storage_Path = Value
        return self._Storage_Path or ""

    def Error(self, *Arg, **KArgs):
        Error_Text = self._Traceback_Text(*Arg, **KArgs)
        Error_Time = int(time.time())
        self._Error.append([Error_Text, Error_Time])
        if len(self._Error) > 1000:
            self._Error.pop(0)
        if callable(self._Error_Callback):
            try:
                self._Error_Callback(Level="Error", Source="Webapp", Message=Error_Text, Time=Error_Time)
            except Exception:
                self._Write_Error(Error_Text + "\nError callback failed:\n" + traceback.format_exc(), Error_Time)
        if self._Error_Display:
            print(Error_Text)
        if self._Error_Log:
            self._Write_Error(Error_Text, Error_Time)
