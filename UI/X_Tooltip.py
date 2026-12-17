import math
import weakref
from .X_Platform import Toolkit as UI
from .X_Base import _Color, _Font

_Tooltip_Default = {
    'Tooltip': False,
    'Tooltip_Delay': 0.5,
    'Tooltip_On_Click': False,
    'Tooltip_Background': '#111827',
    'Tooltip_Foreground': '#ffffff',
    'Tooltip_Border_Color': '#374151',
    'Tooltip_Font_Size': 11,
    'Tooltip_Font_Weight': 'normal',
    'Tooltip_Font_Family': 'Segoe UI',
    'Tooltip_Max_Width': 360,
}

class _Tooltip_Manager(UI.EventFilter):

    def __init__(self, GUI):
        UI.EventFilter.__init__(self)
        self._GUI = GUI
        self._Root = GUI._Frame
        self._Root_Id = self._Root.GetId()
        self._Widgets = weakref.WeakKeyDictionary()
        self._Owners = {}
        self._Owner = None
        self._Timer = None
        self._Window = None
        self._Label = None
        self._Generation = 0
        self._Tip_Key = None
        self._Tip_Text = None
        self._Closed = False
        self._Hover_Events = {UI.wxEVT_ENTER_WINDOW, UI.wxEVT_MOTION}
        self._Cancel_Events = {UI.wxEVT_LEFT_DOWN, UI.wxEVT_LEFT_UP, UI.wxEVT_LEFT_DCLICK, UI.wxEVT_RIGHT_DOWN, UI.wxEVT_RIGHT_UP, UI.wxEVT_MIDDLE_DOWN, UI.wxEVT_MIDDLE_UP, UI.wxEVT_MOUSEWHEEL, UI.wxEVT_KEY_DOWN, UI.wxEVT_KILL_FOCUS, UI.wxEVT_SCROLLWIN_TOP, UI.wxEVT_SCROLLWIN_BOTTOM, UI.wxEVT_SCROLLWIN_LINEUP, UI.wxEVT_SCROLLWIN_LINEDOWN, UI.wxEVT_SCROLLWIN_PAGEUP, UI.wxEVT_SCROLLWIN_PAGEDOWN, UI.wxEVT_SCROLLWIN_THUMBTRACK}
        self._Lifecycle_Events = {UI.wxEVT_SHOW, UI.wxEVT_DESTROY, UI.wxEVT_ACTIVATE, UI.wxEVT_MOVE, UI.wxEVT_SIZE}
        self._Root.Bind(UI.EVT_WINDOW_DESTROY, self._Destroy)
        UI.EvtHandler.AddFilter(self)

    def _Configure(self, Owner):
        Widget = Owner._Widget
        if Widget is None or self._Closed:
            return
        Text = getattr(Owner, '_Tooltip', False)
        if not callable(getattr(Owner, '_Tooltip_At', None)) and (not isinstance(Text, str) or not Text.strip()):
            self._Remove(Owner)
            return
        Signature = tuple(getattr(Owner, '_' + Key, Value) for Key, Value in _Tooltip_Default.items())
        Signature += (self._GUI.Font_Size_Value(11), self._GUI.Font_Weight_Value('normal'), self._GUI.Font_Family_Value())
        Previous = self._Widgets.get(Widget)
        if not getattr(Widget, '_Native_Tooltip_Bound', False):
            Widget.Bind(UI.EVT_WINDOW_DESTROY, self._Destroy)
            Widget._Native_Tooltip_Bound = True
        self._Widgets[Widget] = (weakref.ref(Owner), Signature)
        self._Owners[Widget.GetId()] = weakref.ref(Owner)
        if self._Current() is Owner and (not Widget.IsShownOnScreen() or not Widget.IsEnabled()):
            self._Cancel()
        if Previous is not None and Previous[1] != Signature and self._Current() is Owner:
            self._Cancel()

    def _Current(self):
        return self._Owner() if self._Owner is not None else None

    def _Destroy(self, Event):
        # UI may expose a different wrapper while a native window is being destroyed.
        Identity = Event.GetId()
        if Identity == self._Root_Id:
            self._Close()
        else:
            Reference = self._Owners.pop(Identity, None)
            Owner = Reference() if Reference is not None else None
            if Owner is not None:
                self._Remove(Owner)
        Event.Skip()

    def _Remove(self, Owner):
        if self._Current() is Owner:
            self._Cancel()
        Widget = getattr(Owner, '_Widget', None)
        if Widget is not None:
            self._Widgets.pop(Widget, None)
            if Widget:
                self._Owners.pop(Widget.GetId(), None)

    def _Contains(self, Parent, Child):
        while Child is not None:
            if Parent is Child:
                return True
            Child = Child.GetParent()
        return False

    def FilterEvent(self, Event):
        # Observe native events without replacing or consuming widget callbacks.
        try:
            Type = Event.GetEventType()
            if self._Closed:
                return UI.EventFilter.Event_Skip
            if Type in self._Cancel_Events:
                self._Cancel()
                if Type == UI.wxEVT_LEFT_UP:
                    Widget = Event.GetEventObject()
                    Record = self._Widgets.get(Widget) if isinstance(Widget, UI.Window) and Widget else None
                    Owner = Record[0]() if Record is not None else None
                    if Owner is not None and bool(getattr(Owner, '_Tooltip_On_Click', False)):
                        self._Hover(Owner, Event, Immediate=True)
            elif Type in self._Hover_Events:
                Widget = Event.GetEventObject()
                if isinstance(Event, UI.MouseEvent) and (Event.LeftIsDown() or Event.RightIsDown() or Event.MiddleIsDown()):
                    self._Cancel()
                else:
                    Record = self._Widgets.get(Widget) if isinstance(Widget, UI.Window) and Widget else None
                    Owner = Record[0]() if Record is not None else None
                    self._Hover(Owner, Event)
            elif Type == UI.wxEVT_LEAVE_WINDOW:
                Owner = self._Current()
                if Owner is not None and Event.GetEventObject() is Owner._Widget:
                    self._Cancel()
            elif Type in self._Lifecycle_Events:
                Widget = Event.GetEventObject()
                if Type == UI.wxEVT_DESTROY:
                    if isinstance(Widget, UI.Window):
                        self._Widgets.pop(Widget, None)
                    if Widget is self._Root:
                        self._Close()
                Owner = self._Current()
                if Owner is not None and isinstance(Widget, UI.Window) and self._Contains(Widget, Owner._Widget):
                    if Type not in {UI.wxEVT_SHOW, UI.wxEVT_ACTIVATE} or not (Event.IsShown() if Type == UI.wxEVT_SHOW else Event.GetActive()):
                        self._Cancel()
        except Exception as Error:
            self._GUI.Error('Tooltip -> FilterEvent -> ' + str(Error))
        return UI.EventFilter.Event_Skip

    def _Hover(self, Owner, Event, Immediate=False):
        # A single drawing surface can contain several independent hover targets.
        Resolve = getattr(Owner, '_Tooltip_At', None)
        Key, Text = Resolve(Event) if callable(Resolve) else (None, getattr(Owner, '_Tooltip', None))
        if Owner is self._Current() and Key == self._Tip_Key and Text == self._Tip_Text:
            return
        self._Cancel()
        if Owner is not None and isinstance(Text, str) and Text.strip():
            self._Schedule(Owner, Immediate, Key, Text)

    def _Schedule(self, Owner, Immediate=False, Key=None, Text=None):
        Widget = Owner._Widget
        if not Widget or not Widget.IsShownOnScreen() or not Widget.IsEnabled():
            return
        Delay = 0 if Immediate else getattr(Owner, '_Tooltip_Delay', 0.5)
        try:
            Delay = float(Delay)
            Delay = Delay if math.isfinite(Delay) else 0.5
        except (TypeError, ValueError):
            Delay = 0.5
        self._Tip_Key = Key
        self._Tip_Text = getattr(Owner, "_Tooltip", None) if Text is None else Text
        self._Owner = weakref.ref(Owner)
        self._Timer = UI.CallLater(max(1, int(min(2147483647, max(0, Delay) * 1000))), self._Show, self._Generation)

    def _Fit_Label(self, Label, Text, Width, Height):
        Label.Wrap(Width)
        if Label.GetBestSize().height <= Height:
            return
        # Keep long descriptions on the display without changing the stored value.
        Low, High = 0, len(Text)
        while Low < High:
            Middle = (Low + High + 1) // 2
            Label.SetLabel(Text[:Middle].rstrip() + "…")
            Label.Wrap(Width)
            if Label.GetBestSize().height <= Height:
                Low = Middle
            else:
                High = Middle - 1
        Label.SetLabel(Text[:Low].rstrip() + "…")
        Label.Wrap(Width)

    def _Show(self, Generation):
        if Generation != self._Generation or self._Closed:
            return
        self._Timer = None
        try:
            Owner = self._Current()
            Widget = getattr(Owner, '_Widget', None)
            if not Widget or Widget.IsBeingDeleted() or not Widget.IsShownOnScreen() or not Widget.IsEnabled():
                self._Cancel()
                return
            Position = UI.GetMousePosition()
            Top = UI.GetTopLevelParent(Widget)
            if not Widget.GetScreenRect().Contains(Position) or not Top.IsActive():
                self._Cancel()
                return
            Text = self._Tip_Text
            if not isinstance(Text, str) or not Text.strip():
                self._Cancel()
                return
            Display = UI.Display.GetFromPoint(Position)
            Area = UI.Display(Display if Display != UI.NOT_FOUND else 0).GetClientArea()
            Window = UI.PopupWindow(Widget, UI.BORDER_NONE)
            self._Window = Window
            Window.SetBackgroundColour(_Color(Owner._Tooltip_Border_Color, '#374151'))
            Inner = UI.Panel(Window)
            Inner.SetBackgroundColour(_Color(Owner._Tooltip_Background, '#111827'))
            Label = UI.StaticText(Inner, label=Text)
            self._Label = Label
            Label.SetForegroundColour(_Color(Owner._Tooltip_Foreground, '#ffffff'))
            Label.SetBackgroundColour(Inner.GetBackgroundColour())
            Label.SetFont(_Font(Owner._Tooltip_Font_Size, Owner._Tooltip_Font_Weight, Owner._Tooltip_Font_Family))
            Padding = max(1, Widget.FromDIP(7))
            Width = max(40, min(Widget.FromDIP(int(Owner._Tooltip_Max_Width)), Area.width - 2 * Padding - 4))
            Above = Position.y - Area.y - Widget.FromDIP(8)
            Below = Area.GetBottom() + 1 - Position.y - Widget.FromDIP(20)
            self._Fit_Label(Label, Text, Width, max(1, max(Above, Below) - 2 * Padding - 2))
            Layout = UI.BoxSizer(UI.VERTICAL)
            Layout.Add(Label, 0, UI.ALL, Padding)
            Inner.SetSizerAndFit(Layout)
            Outer = UI.BoxSizer(UI.VERTICAL)
            Outer.Add(Inner, 1, UI.ALL | UI.EXPAND, 1)
            Window.SetSizerAndFit(Outer)
            Size = Window.GetSize()
            X = min(max(Area.x, Position.x + Widget.FromDIP(14)), max(Area.x, Area.GetRight() - Size.width + 1))
            Y = Position.y + Widget.FromDIP(20)
            if Y + Size.height > Area.GetBottom() + 1:
                Y = Position.y - Size.height - Widget.FromDIP(8)
            Y = max(Area.y, min(Y, max(Area.y, Area.GetBottom() - Size.height + 1)))
            Window.SetPosition((X, Y))
            Window.Show(True)
        except Exception as Error:
            self._Cancel()
            self._GUI.Error('Tooltip -> Show -> ' + str(Error))

    def _Cancel(self):
        if self._Owner is None and self._Timer is None and self._Window is None:
            return
        self._Generation += 1
        self._Tip_Key = None
        self._Tip_Text = None
        Timer, Window = self._Timer, self._Window
        self._Timer = None
        self._Window = None
        self._Label = None
        self._Owner = None
        if Timer is not None:
            Timer.Stop()
        if Window:
            Window.Hide()
            # The popup can own the current native event; dispose after dispatch returns.
            UI.CallAfter(self._Destroy_Window, Window)

    def _Destroy_Window(self, Window):
        if Window and not Window.IsBeingDeleted():
            Window.Destroy()

    def _Close(self):
        if self._Closed:
            return
        self._Closed = True
        self._Cancel()
        self._Widgets.clear()
        self._Owners.clear()
        UI.EvtHandler.RemoveFilter(self)
        self._Root = None
        self._GUI._Tooltip_Manager = None

class _Tooltip_Widget:

    def _Apply_Style(self):
        Result = super()._Apply_Style()
        self._Tooltip_Apply()
        return Result

    def _Tooltip_Config(self, Input):
        # Tooltip-only updates do not redraw images, resize controls or fire On_Change.
        Changed = False
        for Key in _Tooltip_Default:
            if Key in Input:
                setattr(self, '_' + Key, Input.pop(Key))
                Changed = True
        if Changed:
            self._Tooltip_Apply()
        return Input

    def _Tooltip_Apply(self):
        if self._Widget_Alive():
            Manager = getattr(self._GUI, '_Tooltip_Manager', None)
            Dynamic = callable(getattr(self, '_Tooltip_At', None))
            if Manager is None and (Dynamic or isinstance(getattr(self, '_Tooltip', False), str) and self._Tooltip.strip()):
                Manager = _Tooltip_Manager(self._GUI)
                self._GUI._Tooltip_Manager = Manager
            if Manager is not None:
                Manager._Configure(self)

    def Hide(self):
        Manager = getattr(self._GUI, '_Tooltip_Manager', None)
        if Manager is not None and Manager._Current() is self:
            Manager._Cancel()
        return super().Hide()

    def Delete(self):
        Manager = getattr(self._GUI, '_Tooltip_Manager', None)
        if Manager is not None:
            Manager._Remove(self)
        return super().Delete()
