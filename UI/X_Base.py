from copy import deepcopy
from types import SimpleNamespace
import asyncio
import inspect
import math
import os
import time
import uuid
from .X_Platform import Toolkit as UI
try:
    from PIL import Image as PIL_Image
    from PIL import ImageChops as PIL_ImageChops
    from PIL import ImageMath as PIL_ImageMath
except Exception:
    PIL_Image = None
    PIL_ImageChops = None
    PIL_ImageMath = None
def _Maybe_Call(Function, *Args, **KArgs):
    try:
        if Function in [None, False, '']:
            return None
        try:
            Result = Function(*Args, **KArgs)
        except TypeError:
            Result = Function()
        if inspect.iscoroutine(Result):
            try:
                Loop = asyncio.get_running_loop()
            except RuntimeError:
                Loop = None
            if Loop is not None and Loop.is_running():
                return Loop.create_task(Result)
            return asyncio.run(Result)
        return Result
    except Exception:
        try:
            return Function()
        except Exception:
            return None

def _PIL_Alpha_Safe_Resize(Image, Size, Resample=None):
    try:
        if PIL_Image is None or Image is None:
            return Image
        Width = Size.width if hasattr(Size, 'width') else Size[0]
        Height = Size.height if hasattr(Size, 'height') else Size[1]
        Width = max(1, int(round(float(Width))))
        Height = max(1, int(round(float(Height))))
        Source = Image.convert('RGBA') if Image.mode != 'RGBA' else Image.copy()
        Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
        Resample = Resample if Resample is not None else getattr(Resampling, 'LANCZOS', getattr(PIL_Image, 'LANCZOS', 1))
        if Source.size == (Width, Height):
            return Source
        Alpha = Source.getchannel('A')
        if Alpha.getextrema()[0] >= 255 or PIL_ImageChops is None or PIL_ImageMath is None:
            return Source.resize((Width, Height), Resample)
        Red, Green, Blue, Alpha = Source.split()
        Red = PIL_ImageChops.multiply(Red, Alpha)
        Green = PIL_ImageChops.multiply(Green, Alpha)
        Blue = PIL_ImageChops.multiply(Blue, Alpha)
        Source = PIL_Image.merge('RGBA', (Red, Green, Blue, Alpha)).resize((Width, Height), Resample)
        Red, Green, Blue, Alpha = Source.split()
        Eval = getattr(PIL_ImageMath, 'unsafe_eval', None)
        if Eval is None:
            Eval = getattr(PIL_ImageMath, 'eval', None)
        if Eval is None:
            return Source
        Red = Eval("convert((c * 255) / max(a, 1), 'L')", c=Red, a=Alpha)
        Green = Eval("convert((c * 255) / max(a, 1), 'L')", c=Green, a=Alpha)
        Blue = Eval("convert((c * 255) / max(a, 1), 'L')", c=Blue, a=Alpha)
        return PIL_Image.merge('RGBA', (Red, Green, Blue, Alpha))
    except Exception:
        try:
            return Image.resize((Width, Height), Resample)
        except Exception:
            return Image

def _PIL_To_Surface_Bitmap(Image):
    try:
        if PIL_Image is None or Image is None:
            return None
        Source = Image.convert('RGBA') if Image.mode != 'RGBA' else Image
        Width, Height = Source.size
        return UI.Bitmap.FromBufferRGBA(int(Width), int(Height), Source.tobytes())
    except Exception:
        return None

def _PIL_To_Surface_Icon(Image, Size=None):
    try:
        if PIL_Image is None or Image is None:
            return UI.Icon()
        Source = Image.convert('RGBA') if Image.mode != 'RGBA' else Image.copy()
        Width, Height = Source.size
        Icon_Size = int(Size) if Size not in [None, False, ''] else max(16, min(256, max(int(Width), int(Height))))
        Scale = min(float(Icon_Size) / max(1.0, float(Width)), float(Icon_Size) / max(1.0, float(Height)))
        New_Width = max(1, int(round(float(Width) * Scale)))
        New_Height = max(1, int(round(float(Height) * Scale)))
        Source = _PIL_Alpha_Safe_Resize(Source, (New_Width, New_Height))
        Canvas = PIL_Image.new('RGBA', (Icon_Size, Icon_Size), (0, 0, 0, 0))
        Canvas.alpha_composite(Source, (int((Icon_Size - New_Width) / 2), int((Icon_Size - New_Height) / 2)))
        Bitmap = _PIL_To_Surface_Bitmap(Canvas)
        Icon = UI.Icon()
        if Bitmap is not None and Bitmap.IsOk():
            Icon.CopyFromBitmap(Bitmap)
        return Icon
    except Exception:
        try:
            return UI.Icon()
        except Exception:
            return None

def _Event(Widget=None, Event=None, Value=None, Args=None):
    Data = {} if Args is None else dict(Args)
    Return = SimpleNamespace()
    Return.args = Data
    Return.sender = Widget
    Return.widget = Widget
    Return.event = Event
    Return.value = Value
    if Value is not None:
        Data['value'] = Value
        Data['Value'] = Value
    try:
        Position = Event.GetPosition()
        Return.x = Position.x
        Return.y = Position.y
        Return.X = Position.x
        Return.Y = Position.y
    except Exception:
        pass
    try:
        Screen_Point = getattr(Event, "_Screen_Point", None)
        if Screen_Point is None:
            Screen_Point = UI.GetMousePosition()
        Return.x_root = Screen_Point.x
        Return.y_root = Screen_Point.y
    except Exception:
        pass
    for Key, Item in Data.items():
        try:
            setattr(Return, str(Key), Item)
        except Exception:
            pass
    return Return

def _Number(Value, Default=0):
    try:
        if Value in [None, False, '']:
            return Default
        Text = str(Value).strip()
        if Text.endswith('px'):
            Text = Text[:-2]
        if Text.endswith('%'):
            return Default
        return float(Text)
    except Exception:
        return Default

def _Delay_MS(Delay):
    try:
        if Delay in [None, False, '']:
            return 0
        if isinstance(Delay, (int, float)):
            return max(0, int(round(float(Delay))))
        Text = str(Delay).strip().lower()
        if Text.endswith('ms'):
            return max(0, int(round(float(Text[:-2]))))
        if Text.endswith('s'):
            return max(0, int(round(float(Text[:-1]) * 1000.0)))
        return max(0, int(round(float(Text))))
    except Exception:
        return 0

class _Call_Later_Handle:

    def __init__(self):
        self._Timer = None
        self._Stopped = False

    def _Set_Timer(self, Timer):
        self._Timer = Timer
        if self._Stopped and self._Timer not in [None, False, '']:
            self.Stop()
        return self

    def Stop(self):
        self._Stopped = True
        Timer = self._Timer
        if Timer in [None, False, '']:
            return True
        def Run():
            try:
                Timer.Stop()
            except Exception:
                pass
            return True
        try:
            if UI.IsMainThread():
                return Run()
            UI.CallAfter(Run)
            return True
        except Exception:
            return Run()

def _Call_Later(Delay, Function=None, *Args):
    Handle = _Call_Later_Handle()
    if Function in [None, False, '']:
        return Handle
    def Run():
        try:
            if Handle._Stopped:
                return False
            Handle._Set_Timer(UI.CallLater(_Delay_MS(Delay), Function, *Args))
            return True
        except Exception:
            return False
    try:
        if UI.IsMainThread():
            Run()
        else:
            UI.CallAfter(Run)
    except Exception:
        Run()
    return Handle

def _Surface_Bind_Spec(Sequence):
    try:
        Text = str(Sequence or '').strip()
        if Text.startswith('<') and Text.endswith('>'):
            Text = Text[1:-1]
        Lower = Text.lower()
        Control = 'control' in Lower or 'ctrl' in Lower
        Shift = 'shift' in Lower
        Alt = 'alt' in Lower
        if 'buttonrelease-3' in Lower or 'button-3-release' in Lower:
            return [UI.EVT_RIGHT_UP, Control, Shift, Alt]
        if 'buttonrelease-2' in Lower or 'button-2-release' in Lower:
            return [UI.EVT_MIDDLE_UP, Control, Shift, Alt]
        if 'buttonrelease-1' in Lower or 'button-1-release' in Lower:
            return [UI.EVT_LEFT_UP, Control, Shift, Alt]
        if 'button-3' in Lower or 'button3' in Lower:
            return [UI.EVT_RIGHT_DOWN, Control, Shift, Alt]
        if 'button-2' in Lower or 'button2' in Lower:
            return [UI.EVT_MIDDLE_DOWN, Control, Shift, Alt]
        if 'button-1' in Lower or 'button1' in Lower:
            return [UI.EVT_LEFT_DOWN, Control, Shift, Alt]
        if 'double' in Lower and 'button' in Lower:
            return [UI.EVT_LEFT_DCLICK, Control, Shift, Alt]
        if Lower in ['enter']:
            return [UI.EVT_ENTER_WINDOW, Control, Shift, Alt]
        if Lower in ['leave']:
            return [UI.EVT_LEAVE_WINDOW, Control, Shift, Alt]
        if Lower in ['configure']:
            return [UI.EVT_SIZE, Control, Shift, Alt]
        if Lower in ['mousewheel', 'mouse-wheel']:
            return [UI.EVT_MOUSEWHEEL, Control, Shift, Alt]
        if Lower in ['key', 'keypress']:
            return [UI.EVT_KEY_DOWN, Control, Shift, Alt]
        if Lower in ['keyrelease', 'key-release']:
            return [UI.EVT_KEY_UP, Control, Shift, Alt]
        return None
    except Exception:
        return None

def _Apply_Surface_Compat(Widget):
    try:
        if Widget is None or not isinstance(Widget, UI.Window):
            return False
        if bool(getattr(Widget, '_Native_Surface_Compat', False)):
            return True
        def After(Delay, Function=None, *Args):
            if Function in [None, False, '']:
                return None
            return _Call_Later(Delay, Function, *Args)
        def After_Cancel(Timer):
            try:
                if Timer not in [None, False, '']:
                    Timer.Stop()
                return True
            except Exception:
                return False
        def Bind(Sequence=None, Handler=None, Add=None):
            try:
                Spec = _Surface_Bind_Spec(Sequence)
                if Spec is None or Handler in [None, False, '']:
                    return None
                Event_Type, Need_Control, Need_Shift, Need_Alt = Spec
                def Wrapped(Event=None):
                    try:
                        if Need_Control and hasattr(Event, 'ControlDown') and not Event.ControlDown():
                            Event.Skip()
                            return None
                        if Need_Shift and hasattr(Event, 'ShiftDown') and not Event.ShiftDown():
                            Event.Skip()
                            return None
                        if Need_Alt and hasattr(Event, 'AltDown') and not Event.AltDown():
                            Event.Skip()
                            return None
                        Return = Handler(_Event(Widget, Event))
                        if Return != 'break' and Event is not None:
                            Event.Skip()
                        return Return
                    except Exception:
                        try:
                            if Event is not None:
                                Event.Skip()
                        except Exception:
                            pass
                        return None
                Widget.Bind(Event_Type, Wrapped)
                Bindings = getattr(Widget, '_Native_Surface_Bindings', {})
                Bindings.setdefault(str(Sequence), [])
                Bindings[str(Sequence)].append(Wrapped)
                Widget._Native_Surface_Bindings = Bindings
                return str(id(Wrapped))
            except Exception:
                return None
        def Focus_Set():
            try:
                Widget.SetFocus()
                return True
            except Exception:
                return False
        def Update_IdleTasks():
            try:
                if not Winfo_Exists():
                    return False
            except Exception:
                return False
            try:
                Widget.Update()
            except Exception:
                pass
            return True
        def Configure(**Input):
            try:
                Color = Input.get('background', Input.get('bg', Input.get('fg_color', None)))
                if Color not in [None, False, '']:
                    Widget.SetBackgroundColour(_Color(Color, '#ffffff'))
                Width = Input.get('width', None)
                Height = Input.get('height', None)
                if Width not in [None, False, ''] or Height not in [None, False, '']:
                    Size = Widget.GetSize()
                    Widget.SetMinSize((max(1, int(Width if Width not in [None, False, ''] else Size.width)), max(1, int(Height if Height not in [None, False, ''] else Size.height))))
                Widget.Refresh()
                return True
            except Exception:
                return False
        def Winfo_Root_X():
            try:
                return int(Widget.ClientToScreen((0, 0)).x)
            except Exception:
                return int(Widget.GetScreenPosition().x)
        def Winfo_Root_Y():
            try:
                return int(Widget.ClientToScreen((0, 0)).y)
            except Exception:
                return int(Widget.GetScreenPosition().y)
        def Winfo_Width():
            try:
                return max(1, int(Widget.GetClientSize().width))
            except Exception:
                return 1
        def Winfo_Height():
            try:
                return max(1, int(Widget.GetClientSize().height))
            except Exception:
                return 1
        def Winfo_Exists():
            try:
                return bool(not Widget.IsBeingDeleted())
            except Exception:
                return False
        def Destroy():
            try:
                Widget.Destroy()
                return True
            except Exception:
                return False
        def Scroll_No_Op(Value=0):
            return True
        Widget.after = After
        Widget.after_cancel = After_Cancel
        Widget.bind = Bind
        Widget.focus_set = Focus_Set
        Widget.update_idletasks = Update_IdleTasks
        Widget.update = Update_IdleTasks
        Widget.config = Configure
        Widget.configure = Configure
        Widget.winfo_rootx = Winfo_Root_X
        Widget.winfo_rooty = Winfo_Root_Y
        Widget.winfo_width = Winfo_Width
        Widget.winfo_height = Winfo_Height
        Widget.winfo_exists = Winfo_Exists
        Widget.destroy = Destroy
        Widget.yview_moveto = Scroll_No_Op
        Widget.xview_moveto = Scroll_No_Op
        Widget._Native_Surface_Compat = True
        return True
    except Exception:
        return False

def _Hive_Color(Value):
    Hive = {
        'Hive_Yellow': '#F4C430',
        'Hive_Gold': '#D4A017',
        'Hive_Honey': '#FFBF00',
        'Hive_Amber': '#FFB000',
        'Hive_Orange': '#F28C28',
        'Hive_Brown': '#6B4F1D',
        'Hive_Dark': '#1F1B16',
        'Hive_Light': '#FFF8E1',
        'Hive_Cream': '#FFF3BF',
        'Hive_White': '#FFFFFF',
        'Hive_Black': '#000000',
    }
    if isinstance(Value, str) and Value in Hive:
        return Hive[Value]
    return Value

def _Color(Value, Default='#000000'):
    try:
        if Value in [None, False, '', 'transparent', 'transparency']:
            Value = Default
        Value = _Hive_Color(Value)
        return UI.Colour(str(Value))
    except Exception:
        return UI.Colour(str(Default))

def _Color_Text(Value, Default='#000000'):
    try:
        if Value in [None, False, '', 'transparent', 'transparency']:
            Value = Default
        Value = _Hive_Color(Value)
        Color = UI.Colour(str(Value))
        return Color.GetAsString(UI.C2S_HTML_SYNTAX)
    except Exception:
        return Default

def _Font(Size=12, Weight='normal', Family='Segoe UI'):
    try:
        try:
            from .X_GUI import GUI
            if GUI._Instance is not None:
                Size = GUI._Instance.Font_Size_Value(Size)
                Weight = GUI._Instance.Font_Weight_Value(Weight)
                Family = GUI._Instance.Font_Family_Value(Family)
        except Exception:
            pass
        Size_Value = int(round(float(str(Size).replace('px', ''))))
    except Exception:
        Size_Value = 12
    Text = str(Weight or 'normal').strip().lower()
    Weight_Value = UI.FONTWEIGHT_BOLD if Text in ['bold', 'true', 'yes', '1', '600', '700', '800', '900', 'semibold'] else UI.FONTWEIGHT_NORMAL
    Font = UI.Font(max(1, Size_Value), UI.FONTFAMILY_DEFAULT, UI.FONTSTYLE_NORMAL, Weight_Value, False, str(Family or 'Segoe UI'))
    try:
        Font.SetPixelSize(UI.Size(0, max(1, Size_Value)))
    except Exception:
        pass
    return Font

def _Text(Value):
    if Value in [None, False]:
        return ''
    return str(Value)

def _Wheel_Rotation(Event, Horizontal=False):
    # Normalize wheel movement without promoting partial events to full notches.
    if Event is None:
        return 0.0
    Axis = Event.GetWheelAxis() == UI.MOUSE_WHEEL_HORIZONTAL
    if Axis and not Horizontal:
        return 0.0
    Rotation = float(Event.GetWheelRotation())
    Delta = abs(float(Event.GetWheelDelta()))
    if not math.isfinite(Rotation) or not math.isfinite(Delta) or Delta == 0:
        return 0.0
    return (-Rotation if Axis else Rotation) / Delta

def _Wheel_Amount(Owner, Event, Scale=1.0, Key='Scroll', Horizontal=False):
    # Retain subpixel or substep movement independently for each action and axis.
    Rotation = _Wheel_Rotation(Event, Horizontal=Horizontal)
    if Rotation == 0:
        return 0
    State = getattr(Owner, '_Wheel_Remainders', None)
    if State is None:
        State = {}
        Owner._Wheel_Remainders = State
    Identity = (Key, Event.GetWheelAxis(), bool(Event.ShiftDown()), bool(Event.ControlDown()))
    Total = State.get(Identity, 0.0) + Rotation * float(Scale)
    Amount = int(math.copysign(math.floor(abs(Total) + 1e-9), Total))
    State[Identity] = Total - Amount
    return Amount

def _Editor_Font_Zoom(Owner, Steps):
    # Step in display pixels and store the font in the same units as Config(Font_Size=...).
    Scale = Owner._GUI._Font_Scale_Value()
    if not math.isfinite(Scale) or Scale <= 0:
        return False
    Size = max(6, min(48, Owner._GUI.Font_Size_Value(Owner._Font_Size)))
    New_Size = max(6, min(48, Size + Steps))
    if Size == New_Size:
        return False
    Logical_Size = New_Size / Scale
    Owner._Font_Size = int(Logical_Size) if Logical_Size.is_integer() else Logical_Size
    Owner._Apply_Style()
    return True

def _Pixel(Value, Total, Default=0):
    try:
        if Value in [None, False, '']:
            return int(round(float(Default)))
        if isinstance(Value, str):
            Text = Value.strip()
            if Text.endswith('%'):
                return int(round(float(Total) * float(Text[:-1]) / 100.0))
            if Text.endswith('px'):
                return int(round(float(Text[:-2])))
        return int(round(float(Value)))
    except Exception:
        return int(round(float(Default)))

def _Blend(Color_A, Color_B, Ratio):
    A = _Color(Color_A)
    B = _Color(Color_B)
    Value = max(0.0, min(1.0, float(Ratio)))
    R = int(A.Red() + (B.Red() - A.Red()) * Value)
    G = int(A.Green() + (B.Green() - A.Green()) * Value)
    Bv = int(A.Blue() + (B.Blue() - A.Blue()) * Value)
    return UI.Colour(R, G, Bv)

class Draw_Panel(UI.Panel):
    def __init__(self, Parent, Owner):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE | UI.CLIP_CHILDREN)
        self._Owner = Owner
        _Apply_Surface_Compat(self)
        try:
            self.SetDoubleBuffered(True)
        except Exception:
            pass
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)

    def _Size(self, Event=None):
        self.Refresh(False)
        try:
            Event.Skip()
        except Exception:
            pass

    def _Border_Size_Value(self, Owner, Name, Default):
        try:
            Value = getattr(Owner, Name, None)
            if Value is None or Value == '':
                return max(0, int(Default))
            return max(0, int(Owner._Number(Value, 0)))
        except Exception:
            return max(0, int(Default))

    def _Border_Sizes(self, Owner, Border_Size):
        try:
            Top = self._Border_Size_Value(Owner, '_Border_Top_Size', Border_Size)
            Right = self._Border_Size_Value(Owner, '_Border_Right_Size', Border_Size)
            Bottom = self._Border_Size_Value(Owner, '_Border_Bottom_Size', Border_Size)
            Left = self._Border_Size_Value(Owner, '_Border_Left_Size', Border_Size)
            return Top, Right, Bottom, Left
        except Exception:
            return Border_Size, Border_Size, Border_Size, Border_Size

    def _Draw_Rounded_Block(self, DC, X, Y, Width, Height, Radius, Color):
        try:
            Width = max(0, float(Width))
            Height = max(0, float(Height))
            if Width <= 0 or Height <= 0:
                return False
            Radius = min(max(0, float(Radius)), Width / 2.0, Height / 2.0)
            GC = UI.GraphicsContext.Create(DC)
            if GC is not None:
                GC.SetBrush(UI.Brush(_Color(Color, '#ffffff')))
                GC.SetPen(UI.TRANSPARENT_PEN)
                if Radius > 0:
                    GC.DrawRoundedRectangle(float(X), float(Y), Width, Height, Radius)
                else:
                    GC.DrawRectangle(float(X), float(Y), Width, Height)
            else:
                DC.SetBrush(UI.Brush(_Color(Color, '#ffffff')))
                DC.SetPen(UI.TRANSPARENT_PEN)
                if Radius > 0:
                    DC.DrawRoundedRectangle(int(X), int(Y), int(Width), int(Height), int(Radius))
                else:
                    DC.DrawRectangle(int(X), int(Y), int(Width), int(Height))
            return True
        except Exception:
            return False

    def _Draw_Uneven_Border(self, DC, Size, Background, Border_Color, Radius, Top, Right, Bottom, Left):
        try:
            Width = max(0, int(Size.width))
            Height = max(0, int(Size.height))
            if Width <= 0 or Height <= 0:
                return False
            Border_Max = max(0, Top, Right, Bottom, Left)
            if Border_Max > 0:
                self._Draw_Rounded_Block(DC, 0, 0, Width, Height, Radius, Border_Color)
            Inner_X = max(0, Left)
            Inner_Y = max(0, Top)
            Inner_Width = max(0, Width - Left - Right)
            Inner_Height = max(0, Height - Top - Bottom)
            Inner_Radius = max(0, Radius - Border_Max)
            self._Draw_Rounded_Block(DC, Inner_X, Inner_Y, Inner_Width, Inner_Height, Inner_Radius, Background)
            return True
        except Exception:
            return False

    def _Paint(self, Event=None):
        Owner = self._Owner
        # Present the cleared background, image and ROI together, including during drag gestures.
        DC = UI.BufferedPaintDC(self) if hasattr(Owner, '_Image_Object') else UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Background = Owner._Get_Background()
        Border_Color = Owner._Get_Border_Color()
        Border_Size = max(0, int(Owner._Number(getattr(Owner, '_Border_Size', 0))))
        Border_Top, Border_Right, Border_Bottom, Border_Left = self._Border_Sizes(Owner, Border_Size)
        Border_Max = max(Border_Top, Border_Right, Border_Bottom, Border_Left)
        Radius = max(0, int(Owner._Number(getattr(Owner, '_Border_Radius', 0))))
        Radius = min(Radius, max(0, int(Size.width / 2)), max(0, int(Size.height / 2)))
        Parent_Background = Background
        if Radius > 0:
            try:
                Parent_Background = Owner._Get_Parent_Background()
            except Exception:
                try:
                    Parent_Background = self.GetParent().GetBackgroundColour().GetAsString(UI.C2S_HTML_SYNTAX)
                except Exception:
                    Parent_Background = Background
        DC.SetBackground(UI.Brush(_Color(Parent_Background, '#ffffff')))
        DC.Clear()
        if Radius > 0 or Border_Max > 0:
            self._Draw_Uneven_Border(DC, Size, Background, Border_Color, Radius, Border_Top, Border_Right, Border_Bottom, Border_Left)
        Owner._Draw_Content(DC, Size)

class Base_Widget:
    _Config_Default = {}
    _Base_Config_Default = {
        'Border_Top_Size': None,
        'Border_Right_Size': None,
        'Border_Bottom_Size': None,
        'Border_Left_Size': None,
    }

    def __init__(self, Main, *args, **kwargs):
        from .X_GUI import GUI
        self._GUI = GUI._Instance
        if self._GUI is None:
            self._GUI = GUI()
        self._Type = type(self).__name__
        self._Config = deepcopy(self._Config_Default)
        for Each, Value in self._Base_Config_Default.items():
            if Each not in self._Config:
                self._Config[Each] = deepcopy(Value)
        for Each, Value in self._Config.items():
            setattr(self, '_' + Each, deepcopy(Value))
        self._Main = Main
        self._Theme_Tokens = kwargs.pop("Theme_Tokens",{})
        self._Authored_Colors = set(kwargs)
        self._Widget = None
        self._Body = None
        self._Child_Widget = []
        self._Parent_Size_Widget = None
        self._Parent_Size_Handler = None
        self._Initialized = False
        self._Last_Name = False
        self._Bind_Input = {}
        self._On_Show = False
        self._On_Hide = False
        self._On_Change = False
        self._On_Animate = False
        self._Animating = False
        self._Anim_Timer = None
        self._Last_Background = False
        self._Last_Foreground = False
        self._Last_Border_Color = False
        if kwargs:
            self.Config(**kwargs)

    def __str__(self):
        return 'Native_' + self._Type + '[]'

    def __repr__(self):
        return 'Native_' + self._Type + '[]'

    @property
    def Name(self):
        return getattr(self, "_Name", False)

    @property
    def Parent(self):
        return self._Main

    @property
    def Children(self):
        return {Child._Name: Child for Child in self._Child_Widget if getattr(Child, "_Name", False)}

    @property
    def Root(self):
        Owner = self._Main
        while isinstance(Owner, Base_Widget):
            Owner = Owner._Main
        return Owner

    @property
    def Path(self):
        Names = []
        Owner = self
        while isinstance(Owner, Base_Widget):
            Names.append(str(Owner._Name or Owner._Type))
            Owner = Owner._Main
        return ".".join(["Root", *reversed(Names)])

    def _Sync_Name(self):
        try:
            if self._Name != self._Last_Name:
                if self._Name and self._Main:
                    Existing = self._Main.__dict__.get(self._Name)
                    if isinstance(Existing, Base_Widget) and Existing is not self:
                        Conflict = self._Name
                        self._Name = self._Last_Name
                        raise ValueError(f"{Conflict} already exists under this parent.")
                if self._Last_Name:
                    if self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                        del self._Main.__dict__[self._Last_Name]
                if self._Name and self._Main:
                    self._Main.__dict__[self._Name] = self
                self._Last_Name = self._Name
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Sync_Name -> {E}')

    def _Number(self, Value, Default=0):
        return _Number(Value, Default)

    def _CSS_Value(self, Value):
        try:
            if Value is None:
                return None
            if Value is False:
                return False
            if isinstance(Value, str):
                Text = Value.strip()
                if Text.endswith('%') or Text.endswith('px'):
                    return Text
            return Value
        except Exception:
            return Value

    def _CSS_Add(self, A, B):
        try:
            if A in [None, False, '']:
                return self._CSS_Value(B)
            if B in [None, False, '']:
                return self._CSS_Value(A)
            if isinstance(A, str) and A.strip().endswith('%'):
                return str(float(A.strip()[:-1]) + float(str(B).replace('%', '').replace('px', ''))) + '%'
            return self._Number(A) + self._Number(B)
        except Exception:
            return A

    def _CSS_Subtract(self, A, B):
        try:
            if isinstance(A, str) and A.strip().endswith('%'):
                return str(float(A.strip()[:-1]) - float(str(B).replace('%', '').replace('px', ''))) + '%'
            return self._Number(A) - self._Number(B)
        except Exception:
            return A

    def _CSS_Scale(self, Value, Ratio):
        try:
            if isinstance(Value, str) and Value.strip().endswith('%'):
                return str(float(Value.strip()[:-1]) * float(Ratio)) + '%'
            return self._Number(Value) * float(Ratio)
        except Exception:
            return Value

    def _Get_Parent(self):
        try:
            if hasattr(self._Main, 'Body'):
                Parent = self._Main.Body()
                if Parent is not None:
                    return Parent
            if hasattr(self._Main, 'Widget'):
                Parent = self._Main.Widget()
                if Parent is not None:
                    return Parent
            if isinstance(self._Main, UI.Window):
                return self._Main
            if self._GUI is not None:
                if not self._GUI._Created:
                    self._GUI.Create()
                return self._GUI.Body()
        except Exception:
            pass
        return None

    def _Widget_Alive(self, Widget=None):
        try:
            Target = self._Widget if Widget is None else Widget
            if Target is None:
                return False
            if hasattr(Target, 'IsBeingDeleted') and Target.IsBeingDeleted():
                return False
            return True
        except Exception:
            return False

    def _Get_Background(self):
        try:
            if self._Background in [None, False, '', 'transparent', 'transparency']:
                if self._Main is not None and hasattr(self._Main, '_Background') and self._Main._Background not in [None, False, '']:
                    return self._Main._Background
                return getattr(self._GUI, '_Background', '#F0F0F0')
            return _Color_Text(self._Background, '#F0F0F0')
        except Exception:
            return '#F0F0F0'

    def _Get_Foreground(self):
        try:
            return _Color_Text(self._Foreground, '#000000')
        except Exception:
            return '#000000'

    def _Get_Border_Color(self):
        try:
            return _Color_Text(self._Border_Color, '#000000')
        except Exception:
            return '#000000'

    def _Get_Parent_Background(self):
        try:
            Main = getattr(self, '_Main', None)
            while Main is not None:
                Value = getattr(Main, '_Background', False)
                if Value not in [None, False, '', 'transparent', 'transparency']:
                    return _Color_Text(Value, '#F0F0F0')
                Widget = None
                try:
                    if hasattr(Main, 'Body') and callable(Main.Body):
                        Widget = Main.Body()
                    elif hasattr(Main, 'Widget') and callable(Main.Widget):
                        Widget = Main.Widget()
                except Exception:
                    Widget = None
                if Widget is not None:
                    try:
                        Color = Widget.GetBackgroundColour()
                        if Color.IsOk():
                            return Color.GetAsString(UI.C2S_HTML_SYNTAX)
                    except Exception:
                        pass
                Main = getattr(Main, '_Main', None)
            if self._GUI is not None and getattr(self._GUI, '_Background', False) not in [None, False, '', 'transparent', 'transparency']:
                return _Color_Text(self._GUI._Background, '#F0F0F0')
            return '#F0F0F0'
        except Exception:
            return '#F0F0F0'

    def _Parent_Size(self):
        try:
            if self._Main is not None and hasattr(self._Main, '_Scroll_Enabled') and self._Main._Scroll_Enabled():
                if hasattr(self._Main, '_Viewport_Size') and callable(self._Main._Viewport_Size):
                    return self._Main._Viewport_Size()
            Parent = self._Get_Parent()
            Size = Parent.GetClientSize()
            return max(1, Size.width), max(1, Size.height)
        except Exception:
            return 1, 1

    def _Place_Value(self, Value, Total, Default=0):
        return _Pixel(Value, Total, Default)

    def _Current_Box(self):
        Parent_Width, Parent_Height = self._Parent_Size()
        Width = _Pixel(self._Width, Parent_Width, 120)
        Height = _Pixel(self._Height, Parent_Height, 32)
        Left = _Pixel(self._Left, Parent_Width, 0)
        Top = _Pixel(self._Top, Parent_Height, 0)
        if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
            Left = Parent_Width - _Pixel(self._Right, Parent_Width, 0) - Width
        if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
            Top = Parent_Height - _Pixel(self._Bottom, Parent_Height, 0) - Height
        return {'Left': Left, 'Top': Top, 'Width': max(1, Width), 'Height': max(1, Height)}

    def _Apply_Geometry(self):
        try:
            if not self._Widget_Alive():
                return self
            Parent = self._Get_Parent()
            Box = self._Current_Box()
            if self._Mode == 'Place' or self._Left is not None or self._Top is not None or self._Right is not None or self._Bottom is not None:
                Sizer = self._Widget.GetContainingSizer()
                if Sizer is not None:
                    Sizer.Detach(self._Widget)
                    try:
                        Parent.Layout()
                    except Exception:
                        pass
                Position = self._Widget.GetPosition()
                Size = self._Widget.GetSize()
                if Size.width != Box['Width'] or Size.height != Box['Height']:
                    # A corner drag changes both position and size in one visible step.
                    self._Widget.SetSize((Box['Left'], Box['Top'], Box['Width'], Box['Height']))
                elif Position.x != Box['Left'] or Position.y != Box['Top']:
                    self._Widget.SetPosition((Box['Left'], Box['Top']))
            else:
                Sizer = Parent.GetSizer()
                if Sizer is None:
                    Sizer = UI.BoxSizer(UI.VERTICAL)
                    Parent.SetSizer(Sizer)
                if self._Widget.GetContainingSizer() is None:
                    Sizer.Add(self._Widget, 0, UI.ALL | UI.EXPAND, int(self._Number(self._Margin)))
                Min_Size = self._Widget.GetMinSize()
                if Min_Size.width != Box['Width'] or Min_Size.height != Box['Height']:
                    self._Widget.SetMinSize((Box['Width'], Box['Height']))
                    Parent.Layout()
            if bool(self._Widget.IsShown()) != bool(self._Display):
                self._Widget.Show(bool(self._Display))
            self._Notify_Parent_Box()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Geometry -> {E}')
            return self

    def _Apply_Style(self):
        try:
            if not self._Widget_Alive():
                return self
            self._Widget.Enable(not bool(getattr(self, '_Disable', False)))
            self._Apply_Z_Order()
            self._Widget.Refresh(False)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Style -> {E}')
            return self

    def _Apply(self):
        try:
            self._Apply_Geometry()
            self._Apply_Style()
            self._Apply_Value()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply -> {E}')
            return self

    def _Apply_Value(self):
        return self

    def _Draw_Content(self, DC, Size):
        return True

    def _Create_Widget(self, Parent):
        return Draw_Panel(Parent, self)

    def _Register(self):
        try:
            if hasattr(self._Main, '_Child_Widget') and isinstance(self._Main._Child_Widget, list) and self not in self._Main._Child_Widget:
                self._Main._Child_Widget.append(self)
            elif hasattr(self._Main, '_Widget') and isinstance(self._Main._Widget, list) and self not in self._Main._Widget:
                self._Main._Widget.append(self)
        except Exception:
            pass

    def _Notify_Parent_Box(self):
        try:
            if hasattr(self._Main, '_Refresh_Scroll_Size'):
                if getattr(self._Main, '_Refreshing_Scroll_Size', False):
                    return False
                self._Main._Refresh_Scroll_Size()
            return True
        except Exception:
            return False

    def _Apply_Z_Order(self):
        try:
            if not self._Widget_Alive():
                return False
            if bool(getattr(self._Widget.GetParent(), '_Native_Stacking', False)):
                return False
            Z_Index = getattr(self, '_Z_Index', None)
            if Z_Index in [None, False, '']:
                # Reapplying a style must not promote a background control past its siblings.
                if getattr(self._Widget, '_Stack_Initialized', False):
                    return False
                self._Widget.Raise()
                self._Widget._Stack_Initialized = True
                return True
            self._Widget._Stack_Initialized = False
            Parent = self._Widget.GetParent()
            Objects = []
            if hasattr(self._Main, '_Child_Widget') and isinstance(self._Main._Child_Widget, list):
                Objects = list(self._Main._Child_Widget)
            elif hasattr(self._Main, '_Widget') and isinstance(self._Main._Widget, list):
                Objects = list(self._Main._Widget)
            Siblings = []
            for Index, Object in enumerate(Objects):
                try:
                    Value = getattr(Object, '_Z_Index', None)
                    if Value in [None, False, '']:
                        continue
                    Widget = getattr(Object, '_Widget', None)
                    Alive = Object._Widget_Alive(Widget) if hasattr(Object, '_Widget_Alive') else Widget is not None
                    if not Alive or Widget.GetParent() is not Parent:
                        continue
                    Number = Object._Number(Value, 0) if hasattr(Object, '_Number') else self._Number(Value, 0)
                    Siblings.append((Number, Index, Widget))
                except Exception:
                    pass
            if len(Siblings) == 0:
                self._Widget.Raise()
                return True
            Siblings = sorted(Siblings, key=lambda Item:(Item[0], Item[1]))
            if UI.Platform == 'x11':
                self._Apply_GTK_Z_Order(Parent, Siblings)
                Siblings = [Item for Item in reversed(Siblings) if Item[0] < 0] + [Item for Item in Siblings if Item[0] >= 0]
            for Value, Index, Widget in Siblings:
                try:
                    if Value < 0:
                        Widget.Lower()
                    else:
                        Widget.Raise()
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def _Apply_GTK_Z_Order(self, Parent, Siblings):
        # GTK paints siblings in container order; raising only changes their input windows.
        Holding = None
        Focus = None
        Focus_Selection = None
        try:
            Current = [Widget for Widget in Parent.GetChildren() if not Widget.IsTopLevel() and not Widget.IsBeingDeleted()]
            Indexed = {Widget for Value, Index, Widget in Siblings}
            Ordered = [Widget for Value, Index, Widget in Siblings if Value < 0] + [Widget for Widget in Current if Widget not in Indexed] + [Widget for Value, Index, Widget in Siblings if Value >= 0]
            if Current == Ordered:
                return True
            Parent._Native_Stacking = True
            Focus = UI.Window.FindFocus()
            if Focus is not None and hasattr(Focus, 'GetSelection') and hasattr(Focus, 'SetSelection'):
                Selection = Focus.GetSelection()
                if isinstance(Selection, (list, tuple)) and len(Selection) == 2:
                    Focus_Selection = tuple(Selection)
            Position = 0
            Moving = False
            for Widget in Ordered:
                Index = Current.index(Widget)
                if not Moving and Index >= Position:
                    Position = Index + 1
                    continue
                Moving = True
                if Holding is None:
                    Holding = UI.Panel(Parent, style=UI.BORDER_NONE)
                    Holding.Hide()
                Box = Widget.GetRect()
                try:
                    if not Widget.Reparent(Holding):
                        raise RuntimeError('Could not reorder Native widget')
                finally:
                    if Widget.GetParent() is Holding and not Widget.Reparent(Parent):
                        raise RuntimeError('Could not restore Native widget parent')
                Widget.SetSize(Box)
            Parent.Refresh(False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_GTK_Z_Order -> {E}')
            return False
        finally:
            if Holding is not None and len(Holding.GetChildren()) == 0:
                Holding.Destroy()
            Parent._Native_Stacking = False
            if Focus is not None and self._Widget_Alive(Focus) and Focus.IsShownOnScreen():
                if UI.Window.FindFocus() is not Focus:
                    Focus.SetFocus()
                if Focus_Selection is not None:
                    Focus.SetSelection(*Focus_Selection)

    def Create(self):
        try:
            if self._Widget is None:
                if getattr(self._GUI,"_Resolved_Theme",None):
                    from .X_Appearance import Apply_Widget
                    Apply_Widget(self,Initial=True)
                Parent = self._Get_Parent()
                if self._Mode != 'Place':
                    if self._Left is not None or self._Top is not None or self._Right is not None or self._Bottom is not None:
                        self._Mode = 'Place'
                self._Widget = self._Create_Widget(Parent)
                _Apply_Surface_Compat(self._Widget)
                if self._Body is None:
                    self._Body = self._Widget
                _Apply_Surface_Compat(self._Body)
                self._Register()
                self._Initialized = True
                if self._Bind_Input:
                    from .X_Custom import Event_Bind
                    Event_Bind(self._Widget, **self._Bind_Input)
                try:
                    self._Parent_Size_Handler = self._On_Parent_Size
                    Parent.Bind(UI.EVT_SIZE, self._Parent_Size_Handler)
                    self._Parent_Size_Widget = Parent
                except Exception:
                    pass
            self._Apply()
            self._Sync_Name()
            if not self._Display:
                self.Hide()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Create -> {E}')
            return self

    def _On_Parent_Size(self, Event=None):
        try:
            self._Apply_Geometry()
            self._Notify_Parent_Box()
            Event.Skip()
        except Exception:
            pass

    def Copy(self, Name=False, Main=False):
        try:
            if not Main:
                Main = self._Main
            Instance = type(self)(Main)
            for Key in self._Config:
                if hasattr(self, '_' + Key):
                    setattr(Instance, '_' + Key, deepcopy(getattr(self, '_' + Key)))
            if Name:
                Instance._Name = Name
            Instance.Create()
            return Instance
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Copy -> {E}')

    def Delete(self):
        try:
            self.Animate_Cancel()
            Parent = self._Parent_Size_Widget
            Handler = self._Parent_Size_Handler
            self._Parent_Size_Widget = None
            self._Parent_Size_Handler = None
            if Parent is not None and Handler is not None:
                try:
                    Parent.Unbind(UI.EVT_SIZE, handler=Handler)
                except Exception:
                    pass
            # Native destruction also deletes descendants; release their Python owners and timers.
            for Child in list(self._Child_Widget):
                try:
                    Child.Delete()
                except Exception:
                    pass
            self._Child_Widget = []
            self._GUI.Focus_Clear(self)
            if self._Last_Name:
                if self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                    del self._Main.__dict__[self._Last_Name]
                self._Last_Name = False
            if hasattr(self._Main, '_Child_Widget') and isinstance(self._Main._Child_Widget, list) and self in self._Main._Child_Widget:
                self._Main._Child_Widget.remove(self)
            elif hasattr(self._Main, '_Widget') and isinstance(self._Main._Widget, list) and self in self._Main._Widget:
                self._Main._Widget.remove(self)
            if self._Widget_Alive():
                self._Widget.Destroy()
            self._Widget = None
            self._Body = None
            self._Notify_Parent_Box()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Show(self):
        try:
            if self._Animating:
                return
            self._Display = True
            if self._Widget_Alive():
                self._Widget.Show(True)
                self._Apply()
                try:
                    Z_Index = getattr(self, '_Z_Index', None)
                    if Z_Index in [None, False, '']:
                        self._Widget.Raise()
                    else:
                        self._Apply_Z_Order()
                except Exception:
                    pass
            if self._On_Show:
                self._On_Show()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show -> {E}')

    def Hide(self):
        try:
            self._Display = False
            self.Animate_Cancel()
            if self._Widget_Alive():
                self._Widget.Show(False)
            self._Notify_Parent_Box()
            if self._On_Hide:
                self._On_Hide()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide -> {E}')

    def Animate(self, Widget=None, Hide=False, Thread=True):
        try:
            self._Apply()
            if Hide:
                self.Hide()
            if self._On_Animate:
                self._On_Animate()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Animate -> {E}')

    def Animate_Cancel(self):
        try:
            if self._Anim_Timer is not None:
                try:
                    self._Anim_Timer.Stop()
                except Exception:
                    pass
            self._Anim_Timer = None
            self._Animating = False
            if self._Widget_Alive():
                self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Animate_Cancel -> {E}')

    def Widget(self):
        try:
            return self._Widget
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Widget -> {E}')

    def Body(self):
        try:
            return self._Body if self._Body is not None else self._Widget
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Body -> {E}')

    def Focus(self):
        try:
            if self._Widget_Alive():
                self._Widget.SetFocus()
            self._GUI.Focus_Set(self, self._Type)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Focus -> {E}')

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if 'On_Change' in Input:
                self._On_Change = Input['On_Change']
                del Input['On_Change']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            self._Bind_Input.update(Input)
            if self._Widget is not None and len(Input) > 0:
                from .X_Custom import Event_Bind
                Event_Bind(self._Widget, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')

    def On_Hover_In(self, E=None):
        try:
            if getattr(self, '_Hover_Background', False) not in [None, False, '']:
                self._Last_Background = self._Background
                self._Background = self._Hover_Background
            if hasattr(self, '_Hover_Foreground') and self._Hover_Foreground not in [None, False, '']:
                self._Last_Foreground = self._Foreground
                self._Foreground = self._Hover_Foreground
            if hasattr(self, '_Hover_Border_Color') and self._Hover_Border_Color not in [None, False, '']:
                self._Last_Border_Color = self._Border_Color
                self._Border_Color = self._Hover_Border_Color
            self._Apply_Style()
            self._Apply_Value()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> On_Hover_In -> {E}')

    def On_Hover_Out(self, E=None):
        try:
            if self._Last_Background:
                self._Background = self._Last_Background
                self._Last_Background = False
            if self._Last_Foreground:
                self._Foreground = self._Last_Foreground
                self._Last_Foreground = False
            if self._Last_Border_Color:
                self._Border_Color = self._Last_Border_Color
                self._Last_Border_Color = False
            self._Apply_Style()
            self._Apply_Value()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> On_Hover_Out -> {E}')

    def Config_Get(self, *Input):
        try:
            if not Input:
                Return = {}
                for Each in self._Config:
                    Return[Each] = getattr(self, '_' + Each)
                return Return
            Return = {}
            for Each in self._Config:
                if Each in Input:
                    Return[Each] = getattr(self, '_' + Each)
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Get -> {E}')
            return {}

    def Config(self, **Input):
        try:
            Run = False
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    if str(Input[Each]).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Input[Each] = False
                        else:
                            Input[Each] = '#000000'
                    setattr(self, '_' + Each, Input[Each])
                    Run = True
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized and Run:
                self._Apply()
                if self._On_Change:
                    self._On_Change()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')

    def Move(self, Left=None, Top=None):
        try:
            if Left is not None:
                self._Left = self._CSS_Add(self._Left, Left)
            if Top is not None:
                self._Top = self._CSS_Add(self._Top, Top)
            if Left is not None or Top is not None:
                self._Mode = 'Place'
                self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Move -> {E}')

    def Center(self, Left=None, Top=None):
        try:
            Width = self._Width or 0
            Height = self._Height or 0
            if Left is not None:
                self._Left = self._CSS_Subtract(Left, self._CSS_Scale(Width, 0.5))
            if Top is not None:
                self._Top = self._CSS_Subtract(Top, self._CSS_Scale(Height, 0.5))
            if Left is not None or Top is not None:
                self._Mode = 'Place'
                self._Apply()
            return [self._CSS_Add(self._Left, self._CSS_Scale(Width, 0.5)), self._CSS_Add(self._Top, self._CSS_Scale(Height, 0.5))]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Center -> {E}')

    def Position(self, Left=None, Top=None, Right=None, Bottom=None):
        try:
            if Left is not None:
                self._Left = self._CSS_Value(Left)
            if Top is not None:
                self._Top = self._CSS_Value(Top)
            if Right is not None:
                self._Right = self._CSS_Value(Right)
            if Bottom is not None:
                self._Bottom = self._CSS_Value(Bottom)
            if Left is not None or Top is not None or Right is not None or Bottom is not None:
                self._Mode = 'Place'
                self._Apply()
            return [self._Left, self._Top, self._Right, self._Bottom]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Position -> {E}')

    def Size(self, Width=False, Height=False):
        try:
            if Width is not False:
                self._Width = self._CSS_Value(Width)
            if Height is not False:
                self._Height = self._CSS_Value(Height)
            if Width is not False or Height is not False:
                self._Apply()
            return [self._Width, self._Height]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Size -> {E}')

    def Enlarge(self, Value=None):
        try:
            if Value is not None:
                self._Width = self._CSS_Add(self._Width, Value)
                self._Height = self._CSS_Add(self._Height, Value)
                self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Enlarge -> {E}')

    def Shrink(self, Value=None):
        try:
            if Value is not None:
                self._Width = self._CSS_Subtract(self._Width, Value)
                self._Height = self._CSS_Subtract(self._Height, Value)
                self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shrink -> {E}')

    def Box(self):
        try:
            return [self._Left, self._Top, self._Width, self._Height]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Box -> {E}')

    def Ratio(self):
        try:
            return [1, 1]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Ratio -> {E}')

    def Colors(self, Background=None, Foreground=None, Border_Color=None):
        try:
            if Background is not None:
                self._Background = Background
            if Foreground is not None and hasattr(self, '_Foreground'):
                self._Foreground = Foreground
            if Border_Color is not None and hasattr(self, '_Border_Color'):
                self._Border_Color = Border_Color
            self._Apply()
            return [getattr(self, '_Background', None), getattr(self, '_Foreground', None), getattr(self, '_Border_Color', None)]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Colors -> {E}')

    def Font(self, Size=None, Weight=None, Family=None, Align=None):
        try:
            if Size is not None:
                self._Font_Size = Size
            if Weight is not None:
                self._Font_Weight = Weight
            if Family is not None:
                self._Font_Family = Family
            if Align is not None and hasattr(self, '_Align'):
                self._Align = Align
            self._Apply()
            return [getattr(self, '_Font_Size', None), getattr(self, '_Font_Weight', None), getattr(self, '_Font_Family', None), getattr(self, '_Align', None)]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Font -> {E}')

    def Radius(self, Value=None):
        try:
            if Value is not None:
                self._Border_Radius = Value
                self._Apply()
            return self._Border_Radius
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Radius -> {E}')

    def Shadow(self, X=None, Y=None, Blur=None, Spread=None, Color=None):
        try:
            if X is not None:
                self._Shadow_X = X
            if Y is not None:
                self._Shadow_Y = Y
            if Blur is not None:
                self._Shadow_Blur = Blur
            if Spread is not None:
                self._Shadow_Spread = Spread
            if Color is not None:
                self._Shadow_Color = Color
            self._Apply()
            return [self._Shadow_X, self._Shadow_Y, self._Shadow_Blur, self._Shadow_Spread, self._Shadow_Color]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shadow -> {E}')

    def Disable(self, Value=True):
        try:
            self._Disable = Value
            self._Apply()
            return self._Disable
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Disable -> {E}')

    def Enable(self):
        try:
            self._Disable = False
            self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Enable -> {E}')

    def Place(self, Left=None, Top=None, Right=None, Bottom=None, Width=None, Height=None):
        try:
            self._Mode = 'Place'
            if Left is not None:
                self._Left = Left
            if Top is not None:
                self._Top = Top
            if Right is not None:
                self._Right = Right
            if Bottom is not None:
                self._Bottom = Bottom
            if Width is not None:
                self._Width = Width
            if Height is not None:
                self._Height = Height
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Place -> {E}')
            return self

    def Pack(self, Classes=None, Style=None, Margin=None, Padding=None):
        try:
            self._Mode = 'Flow'
            self._Left = None
            self._Top = None
            self._Right = None
            self._Bottom = None
            if Classes is not None:
                self._Classes = Classes
            if Style is not None:
                self._Style = Style
            if Margin is not None:
                self._Margin = Margin
            if Padding is not None:
                self._Padding = Padding
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Pack -> {E}')
            return self

    def Get(self):
        try:
            return getattr(self, '_Value', None)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value=''):
        try:
            # A container or drawing surface without a Value option has no
            # scalar state. Setting one must not create a new change event.
            if not hasattr(self, '_Value'):
                return None
            Changed = Value != self._Value
            self._Value = Value
            self._Apply()
            if Changed and self._On_Change:
                self._On_Change()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
