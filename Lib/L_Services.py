"""Per-application services, always owned by one TK window or WB session."""

from queue import Empty, Queue
from threading import Thread
from types import SimpleNamespace
import sys
import time
import traceback

from Lib.L_Design import Responsive_Page, Themes
from Lib.L_Appearance import Automatic, Native_Theme, Require_Theme, System_Theme, Theme_Values

class Services:
    def _Prepare(self, Document, Scope):
        self._Model = Document
        self._Scope = Scope
        self._Screen_State = {Item["name"]: {} for Item in Document["screens"]}
        self._Timers, self._Shortcuts = set(), {}
        self._Queue = Queue()
        self._Closed = self._Polling = False
        self._Last_Size = None
        self._Options = Document.get("options", {})
        self._Palettes = self._Options.get("themes",Themes)
        self._Theme_Mode = self._Options.get("theme","Light")
        self._Following = Automatic(self._Theme_Mode,self._Palettes)
        self._Theme_Defaults = self._Options.get("theme_defaults",self._Following)
        self._Theme_Name = System_Theme() if self._Following else self._Theme_Mode
        self._Theme = SimpleNamespace(**self._Palettes[self._Theme_Name])
        self._Next_Check = time.monotonic()+0.5
        self._Started = time.perf_counter()
        self._Responsive = any(Node.get("layout") for Page in Document["screens"] for Node in Page["nodes"])
        self._Targets = {}

    def _Notify(self, Name, *Arguments):
        Function = self._Scope.get(Name)
        if callable(Function):
            try:
                Function(self, *Arguments)
            except Exception as Error:
                self._Failure(Error)

    def _Failure(self, Error):
        traceback.print_exception(Error)
        Handler = self._Scope.get("On_Error")
        if callable(Handler):
            try:
                Handler(self, Error)
            except Exception:
                traceback.print_exc()

    def _Ready(self):
        from UI.X_Platform import Toolkit
        self._Root.Bind(On_Close=self._Shutdown)
        if not self._Polling:
            self._Polling = True
            self._Root.After(40, self._Poll_Tasks)
        if self._Responsive or "On_Resize" in self._Scope:
            self._Root.Body().Bind(Toolkit.EVT_SIZE, self._Resize)
            self._Resize()
        for Key, Name in self._Options.get("shortcuts", {}).items():
            self._Shortcut(Key, self._Scope[Name])
        self._Notify("On_Show")
        self._Notify("On_Ready")

    def _Shortcut(self, Keys, Callback):
        from UI.X_Platform import Toolkit
        if not self._Shortcuts:
            self._Root.Widget().Bind(Toolkit.EVT_CHAR_HOOK, self._Key)
        self._Shortcuts[Keys.lower()] = Callback

    def _Key(self, Event):
        Key = Event.GetKeyCode()
        Prefix = ("ctrl+" if Event.ControlDown() else "") + ("shift+" if Event.ShiftDown() else "")
        Function = self._Shortcuts.get(Prefix + chr(Key).lower()) if 0 < Key < 128 else None
        if Function:
            try:
                Function(self)
            except Exception as Error:
                self._Failure(Error)
        else:
            Event.Skip()

    def _Resize(self, Event=None):
        if Event:
            Event.Skip()
        Size = self._Root.Body().GetClientSize()
        Current = (Size.width, Size.height)
        if self._Closed or Current == self._Last_Size or min(Current) < 2:
            return
        self._Last_Size = Current
        if self._Responsive:
            self._Adapt(Current)
        self._Notify("On_Resize")

    def _Adapt(self, Size):
        from Lib.L_Runtime import Layout_Geometry
        for Page in self._Model["screens"]:
            if not any(Node.get("layout") for Node in Page["nodes"]):
                continue
            self._Pages[Page["name"]].Config(Width=Size[0], Height=Size[1])
            Model = Responsive_Page(Page, Size)
            Boxes, Origins, Hidden = Layout_Geometry(Model)
            for Node in Model["nodes"]:
                X, Y, Width, Height = Boxes[Node["id"]]
                A, B = Origins[Node["id"]][:2]
                self._Targets[Node["id"]].Config(Left=X-A, Top=Y-B, Width=Width, Height=Height)

    def _Page_Color(self):
        from UI.X_Base import _Color
        # GUI.Config would also restore the original window size.
        Color = self._Pages[self._Active].Config_Get("Background")["Background"]
        if self._Root._Background!=Color:
            self._Root._Background = Color
            self._Root.Body().SetBackgroundColour(_Color(Color,"#FFFFFF"))
            self._Root.Body().Refresh(False)

    def _Set_Theme(self, Name):
        Require_Theme(Name,self._Palettes)
        self._Following = Automatic(Name,self._Palettes)
        self._Theme_Mode = Name
        if self._Following:
            self._Theme_Defaults = self._Options.get("theme_defaults",True)
        self._Apply_Theme(System_Theme() if self._Following else Name)

    def _Check_Theme(self):
        from UI.X_Platform import Base
        def _Accept(Name):
            if self._Following and not self._Closed and Name!=self._Theme_Name:
                self._Apply_Theme(Name)
        # Run desktop command queries off the UI thread. WB has a per-client preference.
        self._Next_Check = time.monotonic()+(0.15 if Base=="WB" else 2)
        if Base=="WB" or sys.platform=="win32":
            _Accept(System_Theme())
        else:
            self._Task(Native_Theme,_Accept)

    def _Apply_Theme(self, Name):
        Palette = self._Palettes[Name]
        Updates = []
        for Page in self._Model["screens"]:
            for Item in [Page,*Page["nodes"]]:
                Values = Theme_Values(Item,Palette,Name,self._Theme_Defaults)
                Updates.append((self._Targets[Item["id"]].Control,Values))
        Changed = self._Theme_Name!=Name
        self._Theme_Name = Name
        vars(self._Theme).clear()
        vars(self._Theme).update(Palette)
        for Target, Values in Updates:
            if not Target._Widget_Alive():
                continue
            if not Values:
                # Rounded and transparent widgets also paint pixels from their parent.
                Target.Widget().Refresh(False)
                continue
            # A style update must never run a field's edit handler.
            Listener = getattr(Target,"_On_Change",False)
            Target._On_Change = False
            try:
                Target.Config(**Values)
            finally:
                Target._On_Change = Listener
        self._Page_Color()
        if Changed:
            self._Notify("On_Theme_Change")

    def _Timer(self, Delay, Function, Repeat=False):
        if self._Closed:
            return None
        def _Fire():
            if Identity not in self._Timers or self._Closed:
                return
            try:
                Function()
            except Exception as Error:
                self._Failure(Error)
            if Repeat and Identity in self._Timers and not self._Closed:
                self._Timers.discard(Identity)
                Schedule()
            else:
                self._Timers.discard(Identity)
        def Schedule():
            nonlocal Current
            Current = self._Root.After(max(1, int(Delay)), _Fire)
            self._Timers.add(Identity)
        def Identity():
            self._Timers.discard(Identity)
            self._Root.After_Cancel(Current)
        Current = None
        Schedule()
        return Identity

    def _Poll_Tasks(self):
        if self._Closed:
            return
        if self._Following and time.monotonic()>=self._Next_Check:
            try:
                self._Check_Theme()
            except Exception as Error:
                self._Failure(Error)
        for Index in range(50):
            try:
                Function = self._Queue.get_nowait()
            except Empty:
                break
            try:
                Function()
            except Exception as Error:
                self._Failure(Error)
        if not self._Closed:
            self._Root.After(25, self._Poll_Tasks)

    def _Dispatch_UI(self, Function):
        if not self._Closed:
            self._Queue.put(Function)

    def _Task(self, Function, Done):
        # Start polling on the owning UI thread. A worker never calls a toolkit.
        if not self._Polling:
            self._Polling = True
            self._Root.After(25, self._Poll_Tasks)
        def _Run():
            try:
                Value = Function()
                self._Dispatch_UI(lambda: Done(Value))
            except Exception as Error:
                self._Dispatch_UI(lambda Failure=Error: self._Failure(Failure))
        Worker = Thread(target=_Run, daemon=True)
        Worker.start()
        return Worker

    def _Shutdown(self):
        if not self._Closed:
            self._Closed = True
            for Cancel in list(self._Timers):
                Cancel()
            if getattr(self._Root,"_Remember_Application",None):
                self._Root._Remember_Application()
            self._Notify("On_Close")

    def _Close(self):
        self._Shutdown()
        self._Root.Close()

    def _Inspect(self):
        return dict(Screen=self._Active, Size=self._Last_Size, Theme=self._Theme_Name, Theme_Mode=self._Theme_Mode, Timers=len(self._Timers),
                    Seconds=round(time.perf_counter() - self._Started, 3), Widgets=[Item.Path for Item in self._Links.values()])
