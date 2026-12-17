import os
import sys
import calendar
import time
import datetime
import uuid
import asyncio
import inspect
import traceback
import ctypes
import re
try:
    from ctypes import wintypes
except Exception:
    wintypes = None
from .X_Platform import Toolkit as UI, Base as _Base, Select
from .X_Base import _Maybe_Call, _Delay_MS, _Number, _Color, _Event, _Apply_Surface_Compat, _Call_Later, PIL_Image, _PIL_To_Surface_Icon
from .X_Custom import Event_Bind

_Win_Func = getattr(ctypes, 'WINFUNCTYPE', ctypes.CFUNCTYPE)

class _Win_GUID(ctypes.Structure):

    _fields_ = [
        ('Data1', ctypes.c_ulong),
        ('Data2', ctypes.c_ushort),
        ('Data3', ctypes.c_ushort),
        ('Data4', ctypes.c_ubyte * 8),
    ]

    def __init__(self, Value='00000000-0000-0000-0000-000000000000'):
        ctypes.Structure.__init__(self)
        Parsed = uuid.UUID(str(Value))
        self.Data1 = Parsed.time_low
        self.Data2 = Parsed.time_mid
        self.Data3 = Parsed.time_hi_version
        for Index, Byte in enumerate(Parsed.bytes[8:]):
            self.Data4[Index] = Byte

class _Win_Property_Key(ctypes.Structure):

    _fields_ = [
        ('fmtid', _Win_GUID),
        ('pid', ctypes.c_ulong),
    ]

    def __init__(self, Fmt_ID='00000000-0000-0000-0000-000000000000', PID=0):
        ctypes.Structure.__init__(self)
        self.fmtid = _Win_GUID(Fmt_ID)
        self.pid = int(PID)

class _Win_Prop_Variant(ctypes.Structure):

    _fields_ = [
        ('vt', ctypes.c_ushort),
        ('wReserved1', ctypes.c_ushort),
        ('wReserved2', ctypes.c_ushort),
        ('wReserved3', ctypes.c_ushort),
        ('pwszVal', ctypes.c_wchar_p),
    ]

class _Win_IPropertyStore_VTable(ctypes.Structure):

    _fields_ = [
        ('QueryInterface', _Win_Func(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_Win_GUID), ctypes.POINTER(ctypes.c_void_p))),
        ('AddRef', _Win_Func(ctypes.c_ulong, ctypes.c_void_p)),
        ('Release', _Win_Func(ctypes.c_ulong, ctypes.c_void_p)),
        ('GetCount', _Win_Func(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong))),
        ('GetAt', _Win_Func(ctypes.c_long, ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(_Win_Property_Key))),
        ('GetValue', _Win_Func(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_Win_Property_Key), ctypes.POINTER(_Win_Prop_Variant))),
        ('SetValue', _Win_Func(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_Win_Property_Key), ctypes.POINTER(_Win_Prop_Variant))),
        ('Commit', _Win_Func(ctypes.c_long, ctypes.c_void_p)),
    ]

class _Ghost_Panel(UI.Panel):

    def __init__(self, Parent, Background='#dbeafe', Border_Color='#111827', Border_Size=1):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE)
        self._Background = Background
        self._Border_Color = Border_Color
        self._Border_Size = max(0, int(Border_Size))
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)

    def _Paint(self, Event=None):
        try:
            DC = UI.AutoBufferedPaintDC(self)
            Size = self.GetClientSize()
            Width = max(1, int(Size.width))
            Height = max(1, int(Size.height))
            Border = max(0, min(int(self._Border_Size), int(min(Width, Height) / 2)))
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(_Color(self._Border_Color, '#111827')))
            DC.DrawRectangle(0, 0, Width, Height)
            if Border < int(min(Width, Height) / 2):
                DC.SetBrush(UI.Brush(_Color(self._Background, '#dbeafe')))
                DC.DrawRectangle(Border, Border, max(1, Width - Border * 2), max(1, Height - Border * 2))
            return True
        except Exception:
            return False

from .X_Appearance import Application_Theme

class _CommonGUI(Application_Theme):

    _Instance = None
    _App = None

    def __new__(Class, *Args, **KArgs):
        if Class._Instance is None:
            Class._Instance = super().__new__(Class)
        return Class._Instance

    def __init__(self, *Args, Base=None, **KArgs):
        Select(Base)
        if hasattr(self, '_Initialized'):
            if KArgs:
                self.Config(**KArgs)
            return
        self._Config = {
            'Error_Display': True,
            'Error_Log': False,
            'Error_Callback': None,
            'Title': 'Native UI',
            'Icon': '',
            'App_User_Model_ID': '',
            'IP': '0.0.0.0',
            'Port': 17792,
            'Reload': False,
            'Timeout': 300,
            'Show': True,
            'Background': '#F0F0F0',
            'Foreground': '#111111',
            'Font_Size_Mode': 'Medium',
            'Font_Scale': None,
            'Font_Bold': False,
            'Font_Family': 'Segoe UI',
            'Width': 900,
            'Height': 600,
            'Min_Width': None,
            'Min_Height': None,
            'Min_Size': None,
            'Max_Width': None,
            'Max_Height': None,
            'WM_Aspect': None,
            'Aspect_Width': None,
            'Aspect_Height': None,
            'Padding': 0,
            'Gap': 0,
            'Classes': '',
            'Style': '',
            'Body_Classes': '',
            'Body_Style': '',
            'Visible': True,
            'Full_Screen': False,
            'Persistent': False,
            'Always_On_Top': False,
            'Scroll': True,
            'Scroll_X': None,
            'Scroll_Y': None,
            'Context_Menu': True,
            'Welcome_Message': False,
            'Storage_Secret': '',
            'Storage_Path': './NativeNativeSession',
            'Storage_Clear_On_Start': False,
            'Session_Enabled': False,
            'Session_Registry_Name': 'Native_Native_Sessions',
            'Session_Timeout': 0,
            'Session_Heartbeat': 15,
            'Session_Cleanup_Interval': 30,
            'Left': None,
            'Top': None,
            'Resizable': True,
            'Toolbar': True,
            'Closable': True,
            'Appearance': 'System',
            'Theme': 'blue',
            'Theme_Mode': None, 'Theme_Defaults': True, 'Theme_Palettes': None,
            'On_Theme_Change': None, 'On_Ready': None,
            'Hide_Content_On_Drag': True,
            'Windows_Hide_Content_On_Drag': True,
            'Hide_Content_On_Drag_Focus': True,
        }
        self._Init_Window_State()
        self._Initialized = True
        self._Type = 'GUI'
        for Each, Value in self._Config.items():
            setattr(self, '_' + Each, Value)
        self._Log_Folder = './Log'
        self._Log_File = 'Native_UI_Error.log'
        self._Error = []
        self._Widget = []
        self._Popup = []
        self._Body = None
        self._Binding = {}
        self._Page_Function = None
        self._Page_Args = []
        self._Page_KArgs = {}
        self._Page_Route = '/'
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
        self._Session_Data_Value = {}
        self._Session_Id_Value = 'Session_' + uuid.uuid4().hex
        self._Session_Created = self._Session_Now()
        self._Session_Updated = self._Session_Created
        self._Frame = None
        self._Grid_Row = 0
        self._Grid_Column = 0
        self._Direction = 'column'
        self._Window_Closed = False
        self._Started = False
        self._Restore_Geometry = None
        self._Window_State = 'normal'
        self._Window_Layout_Pending = False
        self._Window_Layout_Running = False
        self._Icon_Image = None
        self._Icon_Objects = []
        self._Windows_App_ID_Set = False
        if KArgs:
            self.Config(**KArgs)

    def __str__(self):
        return 'GUI[' + str(self._Title) + ']'

    def __repr__(self):
        return 'GUI[' + str(self._Title) + ']'

    def _Init_Window_State(self):
        Script = getattr(sys.modules.get("__main__"), "__file__", None)
        self._Resource_Folder = os.path.dirname(os.path.abspath(Script)) if Script else os.getcwd()
        # A desktop may construct controls before Create. WB owns one GUI per client.
        self._Popups = []
        self._Open_Menu = None
        self._File_Clipboard = {}

    def _Ensure_App(self):
        try:
            App = UI.App.Get()
            if App is None:
                App = UI.App(False)
            GUI._App = App
            return App
        except Exception as E:
            self.Error(f'{self._Type} -> _Ensure_App -> {E}')

    def _Windows_App_ID_Value(self):
        try:
            Value = self._App_User_Model_ID
            if isinstance(Value, str) and Value.strip().lower() in ['false', '0', 'off', 'none', 'disabled']:
                return ''
            if Value not in [None, False, '']:
                return str(Value).strip()
            Text = str(self._Title if self._Title not in [None, False, ''] else 'Native UI').strip()
            Clean = ''.join(Each if Each.isalnum() or Each in ['.', '_', '-'] else '_' for Each in Text)
            Clean = Clean.strip('._-') or 'Native_UI'
            return 'Native.UI.' + Clean
        except Exception:
            return 'Native.UI'

    def _Apply_Windows_App_ID(self):
        try:
            if self._Windows_App_ID_Set:
                return True
            if not sys.platform.lower().startswith('win'):
                self._Windows_App_ID_Set = True
                return True
            App_Id = self._Windows_App_ID_Value()
            if App_Id == '':
                self._Windows_App_ID_Set = True
                return False
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(str(App_Id))
            self._Windows_App_ID_Set = True
            return True
        except Exception as E:
            self.Error(f'{self._Type} -> _Apply_Windows_App_ID -> {E}')
            return False

    def _Apply_Windows_Window_App_ID(self):
        try:
            if not sys.platform.lower().startswith('win') or self._Frame is None or wintypes is None:
                return False
            App_Id = self._Windows_App_ID_Value()
            if App_Id == '':
                return False
            HWND = int(self._Frame.GetHandle())
            if HWND <= 0:
                return False
            Store = ctypes.c_void_p()
            Function = ctypes.windll.shell32.SHGetPropertyStoreForWindow
            Function.argtypes = [wintypes.HWND, ctypes.POINTER(_Win_GUID), ctypes.POINTER(ctypes.c_void_p)]
            Function.restype = ctypes.c_long
            Result = Function(wintypes.HWND(HWND), ctypes.byref(_Win_GUID('00000138-0000-0000-C000-000000000046')), ctypes.byref(Store))
            if Result != 0 or not Store.value:
                return False
            Table = ctypes.cast(Store, ctypes.POINTER(ctypes.POINTER(_Win_IPropertyStore_VTable))).contents.contents
            Key = _Win_Property_Key('9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3', 5)
            Value = _Win_Prop_Variant()
            Value.vt = 31
            Value_Text = str(App_Id)
            Value.pwszVal = Value_Text
            try:
                Set_Result = Table.SetValue(Store, ctypes.byref(Key), ctypes.byref(Value))
                Commit_Result = Table.Commit(Store)
                return Set_Result == 0 and Commit_Result == 0
            finally:
                try:
                    Table.Release(Store)
                except Exception:
                    pass
        except Exception as E:
            self.Error(f'{self._Type} -> _Apply_Windows_Window_App_ID -> {E}')
            return False

    def _Run_Call_Result(self, Result):
        try:
            if inspect.iscoroutine(Result):
                try:
                    Loop = asyncio.get_running_loop()
                except RuntimeError:
                    Loop = None
                if Loop is not None and Loop.is_running():
                    return Loop.create_task(Result)
                return asyncio.run(Result)
            return Result
        except Exception as E:
            self.Error(f'{self._Type} -> _Run_Call_Result -> {E}')

    def _Maybe_Call(self, Function, *Args, **KArgs):
        try:
            if Function is None:
                return None
            try:
                Result = Function(*Args, **KArgs)
            except TypeError:
                Result = Function()
            return self._Run_Call_Result(Result)
        except Exception as E:
            self.Error(f'{self._Type} -> _Maybe_Call -> {E}')

    def _Session_Now(self):
        try:
            return int(time.time())
        except Exception:
            return 0

    def _Number(self, Value, Default=0):
        return _Number(Value, Default)

    def _Delay_MS(self, Delay):
        return _Delay_MS(Delay)

    def _Window_Exists(self):
        try:
            return self._Frame is not None and not self._Frame.IsBeingDeleted()
        except Exception:
            return False

    def _Safe_Window_Call(self, Function, *Args, **KArgs):
        try:
            Function(*Args, **KArgs)
            return True
        except Exception:
            return False

    def _On_Window_Layout(self, Event=None):
        # Reconcile GTK child allocations after the window manager has finished its event.
        try:
            if Event is not None:
                Event.Skip()
                if Event.GetEventObject() is not self._Frame:
                    return
                if Event.GetEventType() == UI.EVT_ACTIVATE.typeId and not Event.GetActive():
                    return
            if self._Window_Closed or self._Window_Layout_Pending or self._Window_Layout_Running:
                return
            self._Window_Layout_Pending = True
            self.After(40, self._Refresh_Window_Layout)
        except Exception as E:
            self._Window_Layout_Pending = False
            self.Error(f'{self._Type} -> _On_Window_Layout -> {E}')

    def _Refresh_Window_Layout(self):
        # Use the live client size, retaining the window state and existing widget contents.
        self._Window_Layout_Pending = False
        try:
            if self._Window_Closed or not self._Window_Exists() or self._Window_Layout_Running:
                return False
            if not self._Frame.IsShownOnScreen() or self._Frame.IsIconized() or self._Body is None:
                return False
            Size = self._Frame.GetClientSize()
            if Size.width <= 0 or Size.height <= 0:
                return False
            if not bool(self._Full_Screen):
                self._Window_State = 'maximized' if self._Frame.IsMaximized() else 'normal'
            self._Window_Layout_Running = True
            self._Frame.Layout()
            self._Refresh_Layout_Children(self)
            self._Body.Refresh(False)
            return True
        except Exception as E:
            self.Error(f'{self._Type} -> _Refresh_Window_Layout -> {E}')
            return False
        finally:
            self._Window_Layout_Running = False

    def _Refresh_Layout_Children(self, Owner):
        # Hidden pages and animations keep their own lifecycle; only visible geometry is repaired.
        Children = self._Widget if Owner is self else getattr(Owner, '_Child_Widget', [])
        for Child in list(Children):
            if not bool(getattr(Child, '_Display', False)) or bool(getattr(Child, '_Animating', False)):
                continue
            if not hasattr(Child, '_Widget_Alive') or not Child._Widget_Alive():
                continue
            Child._Apply_Geometry()
            Widget = Child.Widget()
            if not Widget.IsShownOnScreen():
                continue
            if Widget.GetSizer() is not None:
                Widget.Layout()
            if hasattr(Child, '_Layout_Body'):
                Child._Layout_Body()
            self._Refresh_Layout_Children(Child)
            Widget.Refresh(False)

    def _Mainloop_Block(self):
        try:
            self._Window_Closed = False
            App = self._Ensure_App()
            if App is not None and not App.IsMainLoopRunning():
                App.MainLoop()
            return self
        except KeyboardInterrupt:
            self.Close()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> _Mainloop_Block -> {E}')
            return self

    def _Config_Value(self, Value):
        try:
            if isinstance(Value, tuple):
                return tuple(self._Config_Value(Each) for Each in Value)
            if isinstance(Value, list):
                return [self._Config_Value(Each) for Each in Value]
            if str(Value).strip().lower() in ['transparent', 'transparency']:
                return 'transparent'
            return Value
        except Exception:
            return Value

    def _Font_Scale_Value(self):
        Scale = self._Font_Scale
        if Scale in [None, False, '']:
            Mode = str(self._Font_Size_Mode or 'Medium').strip().lower()
            Scale = {'small': 0.88, 'medium': 1.0, 'large': 1.14}.get(Mode, 1.0)
        return float(Scale)

    def Font_Size_Value(self, Size=12, Minimum=1):
        try:
            if Size in [None, False, '']:
                Size = 12
            if isinstance(Size, str):
                Text = Size.strip()
                if Text.endswith('px'):
                    Size = Text[:-2]
            Value = float(Size) * self._Font_Scale_Value()
            return max(int(Minimum), int(round(Value)))
        except Exception:
            return max(int(Minimum), 12)

    def Font_Size_CSS(self, Size=12, Minimum=1):
        return f'{self.Font_Size_Value(Size, Minimum)}px'

    def Font_Weight_Value(self, Weight='normal'):
        try:
            if self._Font_Bold:
                return 'bold'
            Text = str(Weight or 'normal').strip().lower()
            if Text in ['bold', 'normal']:
                return Text
            if Text in ['true', 'yes', '1', '600', '700', '800', '900', 'semibold']:
                return 'bold'
            return 'normal'
        except Exception:
            return 'bold' if getattr(self, '_Font_Bold', False) else 'normal'

    def Font_Family_Value(self, Family=None):
        try:
            if Family not in [None, False, '']:
                return str(Family)
            if self._Font_Family not in [None, False, '']:
                return str(self._Font_Family)
            return 'Segoe UI'
        except Exception:
            return 'Segoe UI'

    def _Screen_Value(self, Value, Axis, Default):
        try:
            if Value in [None, False, '']:
                return Default
            Text = str(Value).strip().lower()
            Display = UI.Display(0).GetGeometry()
            Base = Display.width if Axis == 'Width' else Display.height
            if Text.endswith('vw'):
                return int(round(Display.width * float(Text[:-2]) / 100.0))
            if Text.endswith('vh'):
                return int(round(Display.height * float(Text[:-2]) / 100.0))
            if Text.endswith('%'):
                return int(round(Base * float(Text[:-1]) / 100.0))
            if Text.endswith('px'):
                return int(round(float(Text[:-2])))
            return int(round(float(Text)))
        except Exception:
            return Default

    def _Close_Request(self, Event=None):
        try:
            if bool(self._Persistent) or not bool(self._Closable):
                if Event is not None:
                    try:
                        if not hasattr(Event, 'CanVeto') or Event.CanVeto():
                            Event.Veto()
                    except Exception:
                        pass
                return 'break'
            self.On_Close()
            if Event is not None:
                Event.Skip()
            return 'break'
        except Exception as E:
            self.Error(f'{self._Type} -> _Close_Request -> {E}')
            return 'break'

    def _Apply_Window_Decoration(self):
        try:
            if self._Frame is not None:
                self._Frame.Bind(UI.EVT_CLOSE, self._Close_Request)
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> _Apply_Window_Decoration -> {E}')
            return self

    def _Image_To_Icon(self, Image):
        try:
            if Image is None or not Image.IsOk():
                return UI.Icon()
            Width = max(1, int(Image.GetWidth()))
            Height = max(1, int(Image.GetHeight()))
            if PIL_Image is not None:
                try:
                    Source = PIL_Image.frombytes('RGB', (Width, Height), bytes(Image.GetData())).convert('RGBA')
                    Alpha = Image.GetAlpha()
                    if Alpha is not None:
                        Source.putalpha(PIL_Image.frombytes('L', (Width, Height), bytes(Alpha)))
                    Icon = _PIL_To_Surface_Icon(Source)
                    if Icon is not None and Icon.IsOk():
                        return Icon
                except Exception:
                    pass
            Size = max(16, min(256, max(Width, Height)))
            Scale = min(float(Size) / float(Width), float(Size) / float(Height))
            New_Width = max(1, int(round(Width * Scale)))
            New_Height = max(1, int(round(Height * Scale)))
            Scaled = Image.Scale(New_Width, New_Height, UI.IMAGE_QUALITY_HIGH)
            Canvas = UI.Image(Size, Size, True)
            Canvas.InitAlpha()
            Alpha = Canvas.GetAlpha()
            if Alpha is not None:
                for Index in range(Size * Size):
                    Alpha[Index] = 0
            Canvas.Paste(Scaled, int((Size - New_Width) / 2), int((Size - New_Height) / 2))
            Bitmap = UI.Bitmap(Canvas)
            Icon = UI.Icon()
            if Bitmap.IsOk():
                Icon.CopyFromBitmap(Bitmap)
            return Icon
        except Exception:
            return UI.Icon()

    def _PIL_File_To_Icon(self, Path):
        try:
            if PIL_Image is None:
                return UI.Icon()
            with PIL_Image.open(Path) as Image:
                Best = None
                Frame_Count = int(getattr(Image, 'n_frames', 1) or 1)
                for Frame_Index in range(Frame_Count):
                    try:
                        Image.seek(Frame_Index)
                    except Exception:
                        pass
                    Candidate = Image.convert('RGBA')
                    if Best is None or Candidate.size[0] * Candidate.size[1] > Best.size[0] * Best.size[1]:
                        Best = Candidate.copy()
                if Best is None:
                    Best = Image.convert('RGBA').copy()
                return _PIL_To_Surface_Icon(Best)
        except Exception:
            try:
                return UI.Icon()
            except Exception:
                return None

    def _PIL_File_To_Icon_List(self, Path):
        try:
            if PIL_Image is None:
                return []
            with PIL_Image.open(Path) as Image:
                Best = None
                Frame_Count = int(getattr(Image, 'n_frames', 1) or 1)
                for Frame_Index in range(Frame_Count):
                    try:
                        Image.seek(Frame_Index)
                    except Exception:
                        pass
                    Candidate = Image.convert('RGBA')
                    if Best is None or Candidate.size[0] * Candidate.size[1] > Best.size[0] * Best.size[1]:
                        Best = Candidate.copy()
                if Best is None:
                    Best = Image.convert('RGBA').copy()
                Output = []
                for Size in [16, 20, 24, 32, 40, 48, 64, 128, 256]:
                    Icon = _PIL_To_Surface_Icon(Best, Size)
                    if Icon is not None and Icon.IsOk():
                        Output.append(Icon)
                return Output
        except Exception:
            return []

    def _Load_Icon(self, Path):
        try:
            Path = str(Path)
            Icon = UI.Icon()
            Icon = self._PIL_File_To_Icon(Path)
            if Icon is not None and Icon.IsOk():
                return Icon
            Icon = UI.Icon()
            try:
                Icon = UI.Icon(Path, UI.BITMAP_TYPE_ANY)
            except Exception:
                pass
            if Icon.IsOk():
                try:
                    if int(Icon.GetWidth()) == int(Icon.GetHeight()) and int(Icon.GetWidth()) > 0:
                        return Icon
                except Exception:
                    return Icon
            for Bitmap_Type in [UI.BITMAP_TYPE_ANY, UI.BITMAP_TYPE_PNG, UI.BITMAP_TYPE_JPEG, UI.BITMAP_TYPE_ICO]:
                try:
                    Image = UI.Image(Path, Bitmap_Type)
                    if Image.IsOk():
                        Icon = self._Image_To_Icon(Image)
                        if Icon.IsOk():
                            return Icon
                except Exception:
                    pass
            try:
                Bitmap = UI.Bitmap(Path, UI.BITMAP_TYPE_ANY)
                if Bitmap.IsOk():
                    return self._Image_To_Icon(Bitmap.ConvertToImage())
            except Exception:
                pass
            return Icon
        except Exception:
            return UI.Icon()

    def _Load_Icon_List(self, Path):
        try:
            Path = str(Path)
            Icons = self._PIL_File_To_Icon_List(Path)
            if len(Icons) > 0:
                return Icons
            Icon = self._Load_Icon(Path)
            return [Icon] if Icon is not None and Icon.IsOk() else []
        except Exception:
            return []

    def _Apply_Windows_Taskbar_Icon(self, Icons):
        try:
            if not sys.platform.lower().startswith('win') or self._Frame is None:
                return False
            Icons = [Icon for Icon in list(Icons or []) if Icon is not None and Icon.IsOk()]
            if len(Icons) <= 0:
                return False
            Small = Icons[0]
            Big = Icons[-1]
            try:
                Icons_Sorted = sorted(Icons, key=lambda Icon:int(Icon.GetWidth()) if hasattr(Icon, 'GetWidth') else 0)
                Small = Icons_Sorted[0]
                Big = Icons_Sorted[-1]
            except Exception:
                pass
            HWND = int(self._Frame.GetHandle())
            WM_SETICON = 0x0080
            ICON_SMALL = 0
            ICON_BIG = 1
            for Which, Icon in [(ICON_SMALL, Small), (ICON_BIG, Big)]:
                try:
                    Handle = int(Icon.GetHandle())
                    if Handle:
                        ctypes.windll.user32.SendMessageW(HWND, WM_SETICON, Which, Handle)
                except Exception:
                    pass
            return True
        except Exception as E:
            self.Error(f'{self._Type} -> _Apply_Windows_Taskbar_Icon -> {E}')
            return False

    def _Asset_Path(self, Value):
        # Direct UI scripts can be launched from a shortcut or a different folder.
        if not os.path.isabs(Value):
            Local = os.path.join(self._Resource_Folder, Value)
            if os.path.isfile(Local) or os.path.normpath(Value).split(os.sep)[0].casefold() == "assets":
                return Local
        return Value

    def _Apply_Icon(self):
        try:
            if self._Frame is None or self._Icon in [None, False, '']:
                return self
            File = self._Asset_Path(str(self._Icon))
            if os.path.exists(File):
                Icons = self._Load_Icon_List(File)
                if len(Icons) > 0:
                    Bundle = UI.IconBundle()
                    for Icon in Icons:
                        Bundle.AddIcon(Icon)
                    # Keep the small icon for window captions and the larger sizes for the shell.
                    self._Frame.SetIcons(Bundle)
                    self._Icon_Objects = Icons + [Bundle]
                    self._Apply_Windows_Taskbar_Icon(Icons)
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> _Apply_Icon -> {E}')
            return self

    def _Window_Geometry_Text(self):
        try:
            Size = self._Frame.GetSize()
            Position = self._Frame.GetPosition()
            return f'{Size.width}x{Size.height}+{Position.x}+{Position.y}'
        except Exception:
            return ''

    def _Store_Restore_Geometry(self):
        try:
            if self._Frame is None or bool(self._Full_Screen):
                return self._Restore_Geometry
            try:
                if self._Frame.IsIconized() or self._Frame.IsMaximized():
                    return self._Restore_Geometry
            except Exception:
                pass
            Geometry = self._Window_Geometry_Text()
            if Geometry not in [None, False, '']:
                self._Restore_Geometry = Geometry
            return self._Restore_Geometry
        except Exception:
            return self._Restore_Geometry

    def _Window_Is_Maximized(self):
        try:
            if self._Frame is None:
                return False
            try:
                if self._Frame.IsMaximized():
                    return True
            except Exception:
                pass
            if self._Window_State == 'maximized':
                return True
            Rect = self._Frame.GetScreenRect()
            Client = self._Display_Client_Area()
            return Rect.width >= Client.width - 8 and Rect.height >= Client.height - 8
        except Exception:
            return False

    def _Display_Client_Area(self):
        try:
            Index = UI.Display.GetFromWindow(self._Frame) if self._Frame is not None else 0
            if Index is None or int(Index) < 0:
                Index = 0
            if int(Index) >= UI.Display.GetCount():
                Index = 0
            return UI.Display(int(Index)).GetClientArea()
        except Exception:
            Geometry = UI.Display(0).GetGeometry()
            return UI.Rect(Geometry.x, Geometry.y, Geometry.width, Geometry.height)

    def _Apply_Window_Bounds(self, Width, Height):
        try:
            Min_Width = 1
            Min_Height = 1
            if self._Min_Size not in [None, False, '']:
                if isinstance(self._Min_Size, (tuple, list)) and len(self._Min_Size) >= 2:
                    Min_Width = max(1, int(self._Screen_Value(self._Min_Size[0], 'Width', Min_Width)))
                    Min_Height = max(1, int(self._Screen_Value(self._Min_Size[1], 'Height', Min_Height)))
                else:
                    Min_Width = max(1, int(self._Screen_Value(self._Min_Size, 'Width', Min_Width)))
                    Min_Height = max(1, int(self._Screen_Value(self._Min_Size, 'Height', Min_Height)))
            if self._Min_Width not in [None, False, '']:
                Min_Width = max(1, int(self._Screen_Value(self._Min_Width, 'Width', Min_Width)))
            if self._Min_Height not in [None, False, '']:
                Min_Height = max(1, int(self._Screen_Value(self._Min_Height, 'Height', Min_Height)))
            if self._Max_Width not in [None, False, '']:
                Width = min(int(Width), max(1, int(self._Screen_Value(self._Max_Width, 'Width', int(Width)))))
            if self._Max_Height not in [None, False, '']:
                Height = min(int(Height), max(1, int(self._Screen_Value(self._Max_Height, 'Height', int(Height)))))
            Width = max(Min_Width, int(Width))
            Height = max(Min_Height, int(Height))
            if self._Frame is not None:
                self._Frame.SetMinSize((Min_Width, Min_Height))
            return Width, Height
        except Exception:
            return Width, Height

    def _Restore_Box(self):
        try:
            Geometry = self._Restore_Geometry
            if Geometry not in [None, False, '']:
                Text = str(Geometry)
                Size_Text, Position_Text = Text.split('+', 1)
                Width_Text, Height_Text = Size_Text.split('x', 1)
                Parts = Position_Text.split('+')
                return int(float(Width_Text)), int(float(Height_Text)), int(float(Parts[0])), int(float(Parts[1]))
        except Exception:
            pass
        try:
            Width = self._Screen_Value(self._Width, 'Width', 900)
            Height = self._Screen_Value(self._Height, 'Height', 600)
            Width, Height = self._Apply_Window_Bounds(Width, Height)
            Client = self._Display_Client_Area()
            Left = self._Screen_Value(self._Left, 'Width', int(Client.x + (Client.width - Width) / 2))
            Top = self._Screen_Value(self._Top, 'Height', int(Client.y + (Client.height - Height) / 2))
            return int(Width), int(Height), int(Left), int(Top)
        except Exception:
            return 900, 600, 0, 0

    def _Apply_Window(self):
        try:
            if self._Frame is None:
                return self
            Width = self._Screen_Value(self._Width, 'Width', 900)
            Height = self._Screen_Value(self._Height, 'Height', 600)
            self._Frame.SetTitle(str(self._Title))
            self._Apply_Windows_Window_App_ID()
            Managed_State = bool(self._Full_Screen) or self._Window_Is_Maximized() or self._Frame.IsIconized()
            if not Managed_State:
                self._Frame.SetSize((Width, Height))
                if self._Left not in [None, False, ''] or self._Top not in [None, False, '']:
                    self._Frame.SetPosition((int(self._Number(self._Left, 0)), int(self._Number(self._Top, 0))))
            if self._Min_Size not in [None, False, '']:
                Size = int(self._Number(self._Min_Size, 1))
                self._Frame.SetMinSize((Size, Size))
            elif self._Min_Width not in [None, False, ''] or self._Min_Height not in [None, False, '']:
                self._Frame.SetMinSize((int(self._Number(self._Min_Width, 1)), int(self._Number(self._Min_Height, 1))))
            if self._Body is not None:
                self._Body.SetBackgroundColour(_Color(self._Background, '#F0F0F0'))
                self._Body.Refresh(False)
            self._Apply_Always_On_Top()
            self._Apply_Icon()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> _Apply_Window -> {E}')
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
            if sys.platform.startswith('win'):
                self._Apply_Windows_Always_On_Top()
            if bool(self._Always_On_Top):
                self._Frame.Raise()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> _Apply_Always_On_Top -> {E}')
            return self

    def _Apply_Windows_Always_On_Top(self):
        try:
            if self._Frame is None:
                return False
            HWND = int(self._Frame.GetHandle())
            Topmost = -1 if bool(self._Always_On_Top) else -2
            Flags = 0x0001 | 0x0002 | 0x0010 | 0x0040
            return bool(ctypes.windll.user32.SetWindowPos(HWND, Topmost, 0, 0, 0, 0, Flags))
        except Exception:
            return False

    def _After_Run(self, After_Id, Function):
        try:
            self._After_Timer.pop(After_Id, None)
            self._Maybe_Call(Function)
        except Exception as E:
            self.Error(f'{self._Type} -> _After_Run -> {E}')

    def _Flush_After(self):
        try:
            Queue = list(self._After_Queue)
            self._After_Queue = []
            for After_Id, Delay, Function in Queue:
                Timer = _Call_Later(self._Delay_MS(Delay), lambda After_Id=After_Id, Function=Function: self._After_Run(After_Id, Function))
                self._After_Timer[After_Id] = Timer
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> _Flush_After -> {E}')
            return self

    def _Run_Ready(self):
        try:
            if self._On_Ready:
                self._On_Ready(self)
            for Function in list(self._Ready_Function):
                self._Maybe_Call(Function)
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> _Run_Ready -> {E}')
            return self

    def _Build_Page(self):
        try:
            if self._Page_Function is not None and not self._Building_Page:
                self._Building_Page = True
                self._Maybe_Call(self._Page_Function, *self._Page_Args, **self._Page_KArgs)
                self._Building_Page = False
            return self
        except Exception as E:
            self._Building_Page = False
            self.Error(f'{self._Type} -> _Build_Page -> {E}')
            return self

    def Focus_Set(self, Widget=None, Type=None):
        try:
            self._Focus_Owner = Widget
            self._Focus_Type = Type
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Focus_Set -> {E}')

    def Focus_Clear(self, Widget=None):
        try:
            if Widget is None or Widget == self._Focus_Owner:
                self._Focus_Owner = None
                self._Focus_Type = None
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Focus_Clear -> {E}')

    def Focus_Get(self):
        try:
            return {'Widget': self._Focus_Owner, 'Type': self._Focus_Type}
        except Exception as E:
            self.Error(f'{self._Type} -> Focus_Get -> {E}')
            return {'Widget': None, 'Type': None}

    def Focus_Check(self, Widget=None, Type=None):
        try:
            if Widget is not None and Widget != self._Focus_Owner:
                return False
            if Type is not None and Type != self._Focus_Type:
                return False
            return self._Focus_Owner is not None
        except Exception as E:
            self.Error(f'{self._Type} -> Focus_Check -> {E}')
            return False

    def Create(self):
        try:
            self._Apply_Windows_App_ID()
            self._Ensure_App()
            if self._Frame is None:
                self._Apply_Windows_App_ID()
                Style = UI.DEFAULT_FRAME_STYLE
                if not self._Resizable:
                    Style = Style & ~(UI.RESIZE_BORDER | UI.MAXIMIZE_BOX)
                if bool(self._Always_On_Top):
                    Style = Style | UI.STAY_ON_TOP
                self._Frame = UI.Frame(None, title=str(self._Title), style=Style)
                _Apply_Surface_Compat(self._Frame)
                self._Apply_Windows_Window_App_ID()
                self._Body = UI.Panel(self._Frame)
                _Apply_Surface_Compat(self._Body)
                Sizer = UI.BoxSizer(UI.VERTICAL)
                Sizer.Add(self._Body, 1, UI.EXPAND)
                self._Frame.SetSizer(Sizer)
                if UI.Platform == 'x11':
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
            self.Error(f'{self._Type} -> Create -> {E}')
            return self

    def Show(self):
        try:
            if not self._Created:
                self.Create()
            self._Frame.Show(True)
            self._Apply_Windows_Window_App_ID()
            self._Apply_Icon()
            Function = self._Binding.get('On_Show', None)
            if Function:
                self._Maybe_Call(Function)
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Show -> {E}')
            return self

    def Hide(self):
        try:
            if self._Frame is not None:
                self._Frame.Show(False)
            Function = self._Binding.get('On_Hide', None)
            if Function:
                self._Maybe_Call(Function)
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Hide -> {E}')
            return self

    def Minimize(self, Hide=False):
        try:
            if not UI.IsMainThread():
                UI.CallAfter(lambda Hide=Hide: self.Minimize(Hide))
                return self
            if not self._Created:
                self.Create()
            self._Visible = False
            self._Store_Restore_Geometry()
            if Hide:
                self.Hide()
            elif self._Frame is not None:
                self._Frame.Show(True)
                self._Frame.Iconize(True)
            self._Window_State = 'minimized'
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Minimize -> {E}')
            return self

    def Maximize(self, Auto=True):
        try:
            if not UI.IsMainThread():
                UI.CallAfter(lambda Auto=Auto: self.Maximize(Auto))
                return self
            if not self._Created:
                self.Create()
            if self._Frame is not None:
                if bool(Auto) and self._Window_Is_Maximized():
                    return self.Restore()
                self._Visible = True
                self._Store_Restore_Geometry()
                if bool(self._Full_Screen):
                    self._Full_Screen = False
                    self._Frame.ShowFullScreen(False)
                self._Frame.Show(True)
                self._Frame.Iconize(False)
                self._Frame.Maximize(True)
                # GTK confirms maximize asynchronously; setting geometry here overrides its allocation.
                if UI.Platform != 'x11' and not self._Window_Is_Maximized():
                    Client = self._Display_Client_Area()
                    self._Frame.SetPosition((Client.x, Client.y))
                    self._Frame.SetSize((Client.width, Client.height))
                self._Window_State = 'maximized'
                self._Frame.Raise()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Maximize -> {E}')
            return self

    def Restore(self):
        try:
            if not UI.IsMainThread():
                UI.CallAfter(self.Restore)
                return self
            if not self._Created:
                self.Create()
            if self._Frame is not None:
                self._Visible = True
                if bool(self._Full_Screen):
                    self._Full_Screen = False
                    self._Frame.ShowFullScreen(False)
                self._Frame.Show(True)
                self._Frame.Iconize(False)
                self._Frame.Maximize(False)
                Width, Height, Left, Top = self._Restore_Box()
                Width, Height = self._Apply_Window_Bounds(Width, Height)
                self._Frame.SetSize((Width, Height))
                self._Frame.SetPosition((Left, Top))
                self._Window_State = 'normal'
                self._Frame.Raise()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Restore -> {E}')
            return self

    def Close(self):
        try:
            self._Window_Closed = True
            for Timer in list(self._After_Timer.values()):
                try:
                    Timer.Stop()
                except Exception:
                    pass
            self._After_Timer = {}
            if self._Frame is not None:
                self._Frame.Destroy()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Close -> {E}')
            return self

    def On_Close(self):
        try:
            Function = self._Binding.get('On_Close', None)
            if Function:
                self._Maybe_Call(Function)
            self._Window_Closed = True
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> On_Close -> {E}')
            return self

    def Start(self):
        try:
            if not self._Created:
                self.Create()
            if self._Start_Function is not None:
                self._Maybe_Call(self._Start_Function, *self._Start_Args, **self._Start_KArgs)
            self.Show()
            self._Started = True
            return self._Mainloop_Block()
        except Exception as E:
            self.Error(f'{self._Type} -> Start -> {E}')
            return self

    def Start_Config(self, Function=None, *Args, **KArgs):
        try:
            self._Start_Function = Function
            self._Start_Args = list(Args)
            self._Start_KArgs = dict(KArgs)
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Start_Config -> {E}')

    def Widget(self):
        try:
            return self._Frame
        except Exception as E:
            self.Error(f'{self._Type} -> Widget -> {E}')

    def Body(self):
        try:
            return self._Body
        except Exception as E:
            self.Error(f'{self._Type} -> Body -> {E}')

    def Scroll(self, Value=None, X=None, Y=None):
        try:
            if Value is not None:
                self._Scroll = Value
            if X is not None:
                self._Scroll_X = X
            if Y is not None:
                self._Scroll_Y = Y
            return {'Scroll': self._Scroll, 'Scroll_X': self._Scroll_X, 'Scroll_Y': self._Scroll_Y}
        except Exception as E:
            self.Error(f'{self._Type} -> Scroll -> {E}')
            return {'Scroll': self._Scroll, 'Scroll_X': self._Scroll_X, 'Scroll_Y': self._Scroll_Y}

    def After(self, Delay, Function):
        try:
            After_Id = 'After_' + uuid.uuid4().hex
            if not self._Created and self._Page_Function is not None:
                self._After_Timer[After_Id] = None
                self._After_Queue.append([After_Id, Delay, Function])
                return After_Id
            Timer = _Call_Later(self._Delay_MS(Delay), lambda After_Id=After_Id, Function=Function: self._After_Run(After_Id, Function))
            self._After_Timer[After_Id] = Timer
            return After_Id
        except Exception as E:
            self.Error(f'{self._Type} -> After -> {E}')

    def After_Cancel(self, After_Id):
        try:
            if isinstance(After_Id, (list, tuple, set)):
                for Each in After_Id:
                    self.After_Cancel(Each)
                return True
            Timer = self._After_Timer.pop(After_Id, None)
            if Timer not in [None, False, '']:
                try:
                    Timer.Stop()
                except Exception:
                    pass
                return True
            return True
        except Exception as E:
            self.Error(f'{self._Type} -> After_Cancel -> {E}')
            return False

    def Timer(self, Delay, Function, Once=True):
        try:
            Interval = self._Delay_MS(Delay)
            Holder = {'Timer': None}
            def Repeat():
                self._Maybe_Call(Function)
                if not Once:
                    Holder['Timer'] = _Call_Later(Interval, Repeat)
            Holder['Timer'] = _Call_Later(Interval, Repeat)
            return Holder['Timer']
        except Exception as E:
            self.Error(f'{self._Type} -> Timer -> {E}')

    def Icon(self, Value=None):
        try:
            if Value is not None:
                self._Icon = Value
                if self._Created:
                    self._Apply_Icon()
            return self._Icon
        except Exception as E:
            self.Error(f'{self._Type} -> Icon -> {E}')
            return self._Icon

    def Address(self, IP=None, Port=None):
        try:
            if IP is not None:
                self._IP = str(IP)
            if Port is not None:
                self._Port = int(Port)
            return {'IP': self._IP, 'Port': self._Port}
        except Exception as E:
            self.Error(f'{self._Type} -> Address -> {E}')
            return {'IP': self._IP, 'Port': self._Port}

    def IP(self, Value=None):
        try:
            if Value is not None:
                self._IP = str(Value)
            return self._IP
        except Exception as E:
            self.Error(f'{self._Type} -> IP -> {E}')
            return self._IP

    def Port(self, Value=None):
        try:
            if Value is not None:
                self._Port = int(Value)
            return self._Port
        except Exception as E:
            self.Error(f'{self._Type} -> Port -> {E}')
            return self._Port

    def Title(self, Value=None):
        try:
            if Value is not None:
                self._Title = Value
                if self._Frame is not None:
                    self._Frame.SetTitle(str(Value))
            return self._Title
        except Exception as E:
            self.Error(f'{self._Type} -> Title -> {E}')
            return self._Title

    def Full_Screen(self, Toggle=True):
        try:
            if not UI.IsMainThread():
                UI.CallAfter(lambda Toggle=Toggle: self.Full_Screen(Toggle))
                return self
            if not self._Created:
                self.Create()
            if bool(Toggle):
                self._Store_Restore_Geometry()
            self._Full_Screen = bool(Toggle)
            if self._Frame is not None:
                if self._Full_Screen:
                    self._Visible = True
                    self._Frame.Show(True)
                    self._Frame.Iconize(False)
                    self._Frame.Maximize(False)
                self._Frame.ShowFullScreen(self._Full_Screen)
                if self._Full_Screen:
                    self._Window_State = 'fullscreen'
                else:
                    Width, Height, Left, Top = self._Restore_Box()
                    Width, Height = self._Apply_Window_Bounds(Width, Height)
                    self._Frame.SetSize((Width, Height))
                    self._Frame.SetPosition((Left, Top))
                    self._Window_State = 'normal'
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Full_Screen -> {E}')
            return self

    def Full_Screen_Toggle(self):
        return self.Full_Screen(not self._Full_Screen)

    def Persistent(self, Toggle=True):
        try:
            if not UI.IsMainThread():
                UI.CallAfter(lambda Toggle=Toggle: self.Persistent(Toggle))
                return self
            self._Persistent = bool(Toggle)
            if not self._Created:
                self.Create()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Persistent -> {E}')
            return self

    def Persistent_Toggle(self):
        return self.Persistent(not self._Persistent)

    def Always_On_Top(self, Toggle=True):
        try:
            if not UI.IsMainThread():
                UI.CallAfter(lambda Toggle=Toggle: self.Always_On_Top(Toggle))
                return self
            self._Always_On_Top = bool(Toggle)
            if not self._Created:
                self.Create()
            self._Apply_Always_On_Top()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Always_On_Top -> {E}')
            return self

    def Always_On_Top_Toggle(self):
        return self.Always_On_Top(not self._Always_On_Top)

    def Toolbar(self, Value=None):
        try:
            if Value is not None:
                self._Toolbar = Value
            return self._Toolbar
        except Exception as E:
            self.Error(f'{self._Type} -> Toolbar -> {E}')
            return self._Toolbar

    def Closable(self, Value=None):
        try:
            if Value is not None:
                self._Closable = Value
            return self._Closable
        except Exception as E:
            self.Error(f'{self._Type} -> Closable -> {E}')
            return self._Closable

    def Restart(self):
        try:
            self.Close()
            self._Frame = None
            self._Created = False
            return self.Create()
        except Exception as E:
            self.Error(f'{self._Type} -> Restart -> {E}')
            return self

    def Screen(self):
        try:
            Geometry = UI.Display(0).GetGeometry()
            return {'Width': Geometry.width, 'Height': Geometry.height}
        except Exception as E:
            self.Error(f'{self._Type} -> Screen -> {E}')
            return {'Width': 0, 'Height': 0}

    def Min_Size(self, Width=None, Height=None):
        try:
            if Width is not None:
                self._Min_Width = Width
            if Height is not None:
                self._Min_Height = Height
            if self._Frame is not None:
                self._Frame.SetMinSize((int(self._Number(self._Min_Width, 1)), int(self._Number(self._Min_Height, 1))))
            return {'Width': self._Min_Width, 'Height': self._Min_Height}
        except Exception as E:
            self.Error(f'{self._Type} -> Min_Size -> {E}')
            return {'Width': self._Min_Width, 'Height': self._Min_Height}

    def MinSize(self, Width=None, Height=None):
        return self.Min_Size(Width, Height)

    def WM_Aspect(self, Width=None, Height=None, Max_Width=None, Max_Height=None):
        try:
            if Width is not None:
                self._Aspect_Width = Width
            if Height is not None:
                self._Aspect_Height = Height
            if Max_Width is not None:
                self._Max_Width = Max_Width
            if Max_Height is not None:
                self._Max_Height = Max_Height
            return {'Width': self._Aspect_Width, 'Height': self._Aspect_Height, 'Max_Width': self._Max_Width, 'Max_Height': self._Max_Height}
        except Exception as E:
            self.Error(f'{self._Type} -> WM_Aspect -> {E}')

    def Hide_Content_On_Drag(self, Value=None, Focus=None):
        if Value is not None:
            self._Hide_Content_On_Drag = Value
        if Focus is not None:
            self._Hide_Content_On_Drag_Focus = Focus
        return self._Hide_Content_On_Drag

    def Windows_Hide_Content_On_Drag(self, Value=None, Focus=None):
        if Value is not None:
            self._Windows_Hide_Content_On_Drag = Value
        if Focus is not None:
            self._Hide_Content_On_Drag_Focus = Focus
        return self._Windows_Hide_Content_On_Drag

    def Hide_Content_On_Drag_Focus(self, Value=None):
        if Value is not None:
            self._Hide_Content_On_Drag_Focus = Value
        return self._Hide_Content_On_Drag_Focus

    def Loading_Bar(self, Value=None):
        return self

    def Notify(self, Message=''):
        return self

    def Nothing(self):
        return None

    def Page(self, Function=None, *Args, **KArgs):
        self._Page_Function = Function
        self._Page_Args = list(Args)
        self._Page_KArgs = dict(KArgs)
        if self._Created:
            return self._Build_Page()
        return self

    def Page_Scroll(self, Value=None, X=None, Y=None):
        return self.Scroll(Value, X, Y)

    def Ready(self, Function=None):
        if Function is not None:
            self._Ready_Function.append(Function)
            if self._Created:
                self._Maybe_Call(Function)
        return self

    def File(self, Multiple=False, Accept='', Timeout=300):
        try:
            Style = UI.FD_OPEN | UI.FD_FILE_MUST_EXIST
            if Multiple:
                Style = Style | UI.FD_MULTIPLE
            Dialog = UI.FileDialog(self._Frame, wildcard=Accept or '*.*', style=Style)
            Result = Dialog.ShowModal()
            Return = Dialog.GetPaths() if Multiple and Result == UI.ID_OK else Dialog.GetPath() if Result == UI.ID_OK else [] if Multiple else ''
            Dialog.Destroy()
            return Return
        except Exception as E:
            self.Error(f'{self._Type} -> File -> {E}')
            return [] if Multiple else ''

    def Folder(self, Accept='', Timeout=300):
        try:
            Dialog = UI.DirDialog(self._Frame)
            Result = Dialog.ShowModal()
            Return = Dialog.GetPath() if Result == UI.ID_OK else ''
            Dialog.Destroy()
            return Return
        except Exception as E:
            self.Error(f'{self._Type} -> Folder -> {E}')
            return ''

    def Upload(self, Input=None, Function=None, Save_To='', Loading_Bar=False):
        if Function is not None:
            self._Maybe_Call(Function, Input)
        return Input

    def Download(self, Path='', Name='', Progress=None, Function=None, Loading_Bar=False, Once=True):
        if Function is not None:
            self._Maybe_Call(Function, Path)
        return Path

    def Clear_File(self, Input=None):
        return True

    def Keyboard(self, Target, Numeric=False, Left=None, Top=None, Width=None):
        """Open a touch keyboard for an editable field without changing the OS keyboard."""
        from .X_Keyboard import Open_Keyboard
        return Open_Keyboard(self,Target,Numeric,Left,Top,Width)

    def Pick(self, Kind, Target=None, Function=None, Value="", Left=None, Top=None, Format_24=True, Width=320, **Colors):
        """Open one anchored picker. Apply calls Function with Event.value. Cancel leaves the target untouched."""
        from .X_Pickers import Picker_Window
        Palette = self._Picker_Theme()
        Options = {Key:Palette[Key] for Key in ("Background","Foreground","Accent","Muted")}
        Options.update(Surface_Color=Palette["Button"],Highlight=Palette["Today"],Border_Color=Palette["Border"])
        Options.update(Colors)
        return Picker_Window(self,Kind,Target,Function,Value,Left,Top,Format_24,Width,Options)

    def Color(self, Target=None, Function=None, Value=None, Close=True, Custom_Colors=None, Save_Function=None, Custom_Limit=20):
        try:
            return self._Color_Picker(Target=Target, Function=Function, Value=Value, Close=Close, Header=True, Footer=True, Type='Color', Custom_Colors=Custom_Colors, Save_Function=Save_Function, Custom_Limit=Custom_Limit)
        except Exception as E:
            self.Error(f'{self._Type} -> Color -> {E}')
            return False

    def Palette(self, Target=None, Function=None, Value=None, Close=True, Header=True, Footer=True, Custom_Colors=None, Save_Function=None, Custom_Limit=20):
        try:
            return self._Color_Picker(Target=Target, Function=Function, Value=Value, Close=Close, Header=Header, Footer=Footer, Type='Palette', Custom_Colors=Custom_Colors, Save_Function=Save_Function, Custom_Limit=Custom_Limit)
        except Exception as E:
            self.Error(f'{self._Type} -> Palette -> {E}')
            return False

    def Date(self, Target=None, Function=None, Value=None, Close=True, Width=290, Minimal=True, Height=None):
        try:
            Initial = self._Picker_Date_Value(Value)
            Height_Value = int(Height) if Height not in [None, False, ''] else (276 if Minimal else 330)
            return self._Date_Picker(Target=Target, Function=Function, Value=Initial, Close=Close, Width=int(Width), Height=Height_Value, Minimal=Minimal)
        except Exception as E:
            self.Error(f'{self._Type} -> Date -> {E}')
            return False

    def Time(self, Target=None, Function=None, Value=None, Close=True, Width=290, Format_24=True):
        try:
            Initial = self._Picker_Time_Value(Value)
            return self._Time_Picker(Target=Target, Function=Function, Value=Initial, Close=Close, Width=int(Width), Format_24=Format_24)
        except Exception as E:
            self.Error(f'{self._Type} -> Time -> {E}')
            return False

    def _Picker_Date_Value(self, Value=None):
        try:
            if isinstance(Value, datetime.datetime):
                return Value.date()
            if isinstance(Value, datetime.date):
                return Value
            Text = str(Value if Value not in [None, False, ''] else '').strip()
            for Format in ['%Y-%m-%d', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S.%f']:
                try:
                    return datetime.datetime.strptime(Text, Format).date()
                except Exception:
                    pass
            return datetime.date.today()
        except Exception:
            return datetime.date.today()

    def _Picker_Time_Value(self, Value=None):
        try:
            if isinstance(Value, datetime.datetime):
                return Value.time().replace(microsecond=0)
            if isinstance(Value, datetime.time):
                return Value.replace(microsecond=0)
            Text = str(Value if Value not in [None, False, ''] else '').strip()
            for Format in ['%H:%M:%S', '%H:%M', '%I:%M %p', '%I:%M:%S %p']:
                try:
                    return datetime.datetime.strptime(Text, Format).time().replace(microsecond=0)
                except Exception:
                    pass
            Now = datetime.datetime.now()
            return datetime.time(Now.hour, Now.minute, 0)
        except Exception:
            Now = datetime.datetime.now()
            return datetime.time(Now.hour, Now.minute, 0)

    def _Picker_Target_Widget(self, Target=None):
        try:
            Widget = self._Ghost_Target(Target)
            if Widget is None:
                if self._Frame is None:
                    self.Create()
                return self._Frame
            return Widget
        except Exception:
            return self._Frame

    def _Picker_Key(self, Target=None, Type='Picker'):
        try:
            Widget = self._Picker_Target_Widget(Target)
            return str(Type) + ':' + str(id(Widget))
        except Exception:
            return str(Type) + ':' + str(id(Target))

    def _Picker_Existing(self, Target=None, Type='Picker'):
        try:
            if not hasattr(self, '_Picker_Popup_Window') or not isinstance(self._Picker_Popup_Window, dict):
                self._Picker_Popup_Window = {}
            Key = self._Picker_Key(Target, Type)
            Existing = self._Picker_Popup_Window.get(Key, None)
            if isinstance(Existing, (list, tuple)) and len(Existing) >= 2:
                Popup, Body = Existing[0], Existing[1]
                if Popup is not None and not bool(Popup.IsBeingDeleted()):
                    self._Picker_Show_No_Activate(Popup)
                    return Popup, Body
            self._Picker_Popup_Window.pop(Key, None)
            return None, None
        except Exception:
            return None, None

    def _Picker_Window_Handle(self, Window):
        try:
            if Window is None or not isinstance(Window, UI.Window):
                return 0
            return int(Window.GetHandle())
        except Exception:
            return 0

    def _Picker_Raise_No_Activate(self, Window):
        try:
            if sys.platform.startswith('win'):
                Handle = self._Picker_Window_Handle(Window)
                if Handle > 0:
                    Flags = 0x0001 | 0x0002 | 0x0010 | 0x0040
                    return bool(ctypes.windll.user32.SetWindowPos(Handle, 0, 0, 0, 0, 0, Flags))
            try:
                Window.Raise()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _Picker_Show_No_Activate(self, Window):
        try:
            if Window is None:
                return False
            if not Window.IsShown():
                if hasattr(Window, 'ShowWithoutActivating'):
                    Window.ShowWithoutActivating()
                elif sys.platform.startswith('win'):
                    Handle = self._Picker_Window_Handle(Window)
                    if Handle > 0:
                        ctypes.windll.user32.ShowWindow(Handle, 4)
                    else:
                        Window.Show(True)
                else:
                    Window.Show(True)
            return self._Picker_Raise_No_Activate(Window)
        except Exception:
            try:
                Window.Show(True)
            except Exception:
                pass
            return False

    def _Picker_Register(self, Target=None, Type='Picker', Popup=None, Body=None):
        try:
            if not hasattr(self, '_Picker_Popup_Window') or not isinstance(self._Picker_Popup_Window, dict):
                self._Picker_Popup_Window = {}
            Key = self._Picker_Key(Target, Type)
            self._Picker_Popup_Window[Key] = (Popup, Body)
            Popup.Bind(UI.EVT_WINDOW_DESTROY, lambda Event=None, Picker_Key=Key: self._Picker_Popup_Window.pop(Picker_Key, None))
            return True
        except Exception:
            return False

    def _Picker_Destroy(self, Popup=None):
        try:
            if Popup is None:
                return False
            Popup.Destroy()
            return True
        except Exception:
            try:
                Popup.Hide()
                return True
            except Exception:
                return False

    def _Picker_Normalize_Color(self, Value=None, Default='#ffffff'):
        try:
            if isinstance(Value, (list, tuple)) and len(Value) >= 3:
                Red = max(0, min(255, int(float(Value[0]))))
                Green = max(0, min(255, int(float(Value[1]))))
                Blue = max(0, min(255, int(float(Value[2]))))
                return '#%02x%02x%02x' % (Red, Green, Blue)
            Text = str(Value if Value not in [None, False] else '').strip()
            if Text == '':
                return Default
            Named = {'green':'#00ff00', 'cyan':'#00ffff', 'yellow':'#ffff00', 'red':'#ff0000', 'blue':'#0000ff', 'magenta':'#ff00ff', 'white':'#ffffff', 'black':'#000000', 'orange':'#ffa500', 'purple':'#800080', 'gray':'#808080', 'grey':'#808080'}
            if Text.lower() in Named:
                Text = Named[Text.lower()]
            if Text.lower().startswith('rgb'):
                Numbers = re.findall(r'\d+', Text)
                if len(Numbers) >= 3:
                    return self._Picker_Normalize_Color([Numbers[0], Numbers[1], Numbers[2]], Default)
            if Text.lower().startswith('0x'):
                Text = Text[2:]
            Text = Text.lstrip('#')
            if len(Text) == 3 and all(Char in '0123456789abcdefABCDEF' for Char in Text):
                Text = ''.join(Char + Char for Char in Text)
            if len(Text) >= 6:
                Text = Text[:6]
            if len(Text) == 6 and all(Char in '0123456789abcdefABCDEF' for Char in Text):
                return '#' + Text.lower()
            Color = _Color(Value, Default)
            return Color.GetAsString(UI.C2S_HTML_SYNTAX).lower()
        except Exception:
            return Default

    def _Picker_Color_RGB(self, Color):
        try:
            Color = self._Picker_Normalize_Color(Color, '#ffffff').lstrip('#')
            return int(Color[0:2], 16), int(Color[2:4], 16), int(Color[4:6], 16)
        except Exception:
            return 255, 255, 255

    def _Picker_Color_List(self, Values=None, Limit=20):
        try:
            Limit = max(1, int(Limit))
            if isinstance(Values, dict):
                Values = Values.get('Colors', Values.get('colors', []))
            if Values in [None, False, '']:
                Values = getattr(self, '_Picker_Custom_Color_Value', [])
            Items = Values if isinstance(Values, (list, tuple)) else []
            Output = []
            for Item in Items:
                Color = self._Picker_Normalize_Color(Item, '')
                if Color in ['', None, False] or Color in Output:
                    continue
                Output.append(Color)
                if len(Output) >= Limit:
                    break
            return Output
        except Exception:
            return []

    def _Picker_Color_Slots(self, Values=None, Limit=20):
        try:
            Limit = max(1, int(Limit))
            if isinstance(Values, dict):
                Values = Values.get('Colors', Values.get('colors', []))
            if Values in [None, False, '']:
                Values = getattr(self, '_Picker_Custom_Color_Value', [])
            Items = Values if isinstance(Values, (list, tuple)) else []
            Output = []
            for Item in Items:
                Color = self._Picker_Normalize_Color(Item, '')
                Output.append(Color if Color not in [None, False, ''] else '')
                if len(Output) >= Limit:
                    break
            while len(Output) < Limit:
                Output.append('')
            return Output[:Limit]
        except Exception:
            return [''] * max(1, int(Limit))

    def _Picker_Color_Text_Ready(self, Text=''):
        try:
            Text = str(Text if Text not in [None, False] else '').strip()
            if Text == '':
                return False
            Named = {'green', 'cyan', 'yellow', 'red', 'blue', 'magenta', 'white', 'black', 'orange', 'purple', 'gray', 'grey'}
            if Text.lower() in Named:
                return True
            if Text.lower().startswith('rgb'):
                return len(re.findall(r'\d+', Text)) >= 3
            Clean = Text[2:] if Text.lower().startswith('0x') else Text.lstrip('#')
            return len(Clean) in [3, 6] and all(Char in '0123456789abcdefABCDEF' for Char in Clean)
        except Exception:
            return False

    def _Picker_Luminance(self, Color):
        try:
            Red, Green, Blue = self._Picker_Color_RGB(Color)
            return ((0.2126 * Red) + (0.7152 * Green) + (0.0722 * Blue)) / 255.0
        except Exception:
            return 1.0

    def _Picker_Readable_Foreground(self, Background=None, Foreground=None):
        try:
            Background = self._Picker_Normalize_Color(Background if Background not in [None, False, ''] else self._Background, '#ffffff')
            Foreground = self._Picker_Normalize_Color(Foreground if Foreground not in [None, False, ''] else self._Foreground, '#111827')
            if abs(self._Picker_Luminance(Background) - self._Picker_Luminance(Foreground)) < 0.38:
                return '#f8fafc' if self._Picker_Luminance(Background) < 0.5 else '#111827'
            return Foreground
        except Exception:
            return '#111827'

    def _Picker_Shade(self, Background=None, Light='#ffffff', Dark='#172033'):
        try:
            Background = self._Picker_Normalize_Color(Background if Background not in [None, False, ''] else self._Background, '#ffffff')
            return Dark if self._Picker_Luminance(Background) < 0.5 else Light
        except Exception:
            return Light

    def _Picker_Theme(self):
        try:
            Background = self._Picker_Normalize_Color(self._Background, '#ffffff')
            Foreground = self._Picker_Readable_Foreground(Background, self._Foreground)
            Accent = '#2563eb'
            Today = self._Picker_Shade(Background, Light='#dbeafe', Dark='#1d4ed8')
            Input = self._Picker_Shade(Background, Light='#ffffff', Dark='#0f172a')
            Button = self._Picker_Shade(Background, Light='#f8fafc', Dark='#172033')
            Border = self._Picker_Shade(Background, Light='#94a3b8', Dark='#334155')
            Muted = self._Picker_Shade(Background, Light='#64748b', Dark='#94a3b8')
            return {'Background':Background, 'Foreground':Foreground, 'Accent':Accent, 'Accent_Foreground':'#ffffff', 'Today':Today, 'Input':Input, 'Button':Button, 'Border':Border, 'Muted':Muted}
        except Exception:
            return {'Background':'#ffffff', 'Foreground':'#111827', 'Accent':'#2563eb', 'Accent_Foreground':'#ffffff', 'Today':'#dbeafe', 'Input':'#ffffff', 'Button':'#f8fafc', 'Border':'#94a3b8', 'Muted':'#64748b'}

    def _Picker_Font(self, Size=10, Weight='normal'):
        try:
            Weight_Value = UI.FONTWEIGHT_BOLD if self.Font_Weight_Value(Weight) == 'bold' else UI.FONTWEIGHT_NORMAL
            return UI.Font(self.Font_Size_Value(Size), UI.FONTFAMILY_DEFAULT, UI.FONTSTYLE_NORMAL, Weight_Value, False, self.Font_Family_Value())
        except Exception:
            return UI.Font(max(1, int(Size)), UI.FONTFAMILY_DEFAULT, UI.FONTSTYLE_NORMAL, UI.FONTWEIGHT_NORMAL, False, 'Segoe UI')

    def _Picker_Popup(self, Target=None, Width=290, Height=260, Type='Picker'):
        try:
            Anchor = self._Picker_Target_Widget(Target)
            Colors = self._Picker_Theme()
            Parent = UI.GetTopLevelParent(Anchor) if Anchor is not None else self._Frame
            if Parent is None:
                self.Create()
                Parent = self._Frame
            Style = UI.FRAME_NO_TASKBAR | UI.BORDER_NONE | UI.CLIP_CHILDREN
            try:
                Style = Style | UI.FRAME_FLOAT_ON_PARENT
            except Exception:
                pass
            Popup = UI.Frame(Parent, title='', style=Style)
            Popup.SetBackgroundColour(_Color(Colors['Border'], '#334155'))
            Body = UI.Panel(Popup, style=UI.BORDER_NONE | UI.CLIP_CHILDREN)
            Body.SetBackgroundColour(_Color(Colors['Background'], '#ffffff'))
            Sizer = UI.BoxSizer(UI.VERTICAL)
            Sizer.Add(Body, 1, UI.EXPAND | UI.ALL, 1)
            Popup.SetSizer(Sizer)
            Popup.SetSize((int(Width), int(Height)))
            Body.SetMinSize((max(1, int(Width) - 2), max(1, int(Height) - 2)))
            Rect = Anchor.GetScreenRect() if Anchor is not None else UI.Rect(40, 40, 1, 1)
            Display_Index = UI.Display.GetFromPoint(UI.Point(int(Rect.x), int(Rect.y)))
            Geometry = UI.Display(Display_Index if Display_Index != UI.NOT_FOUND else 0).GetClientArea()
            Left = max(Geometry.x, min(int(Rect.x), Geometry.x + Geometry.width - int(Width) - 8))
            Top = int(Rect.y + Rect.height + 4)
            if Top + int(Height) > Geometry.y + Geometry.height:
                Top = int(Rect.y - int(Height) - 4)
            Top = max(Geometry.y, min(Top, Geometry.y + Geometry.height - int(Height) - 8))
            Popup.SetPosition((Left, Top))
            Popup.Layout()
            self._Picker_Show_No_Activate(Popup)
            Popup.Bind(UI.EVT_CHAR_HOOK, lambda Event=None, Popup=Popup: self._Picker_Destroy(Popup) if Event is not None and Event.GetKeyCode() == UI.WXK_ESCAPE else Event.Skip())
            Body.Bind(UI.EVT_CHAR_HOOK, lambda Event=None, Popup=Popup: self._Picker_Destroy(Popup) if Event is not None and Event.GetKeyCode() == UI.WXK_ESCAPE else Event.Skip())
            self._Picker_Register(Target, Type, Popup, Body)
            return Popup, Body
        except Exception as E:
            self.Error(f'{self._Type} -> _Picker_Popup -> {E}')
            return None, None

    def _Picker_Label(self, Parent, Text='', Size=9, Weight='normal', Color=None):
        Colors = self._Picker_Theme()
        Label = UI.StaticText(Parent, label=str(Text))
        Label.SetBackgroundColour(_Color(Colors['Background'], '#ffffff'))
        Label.SetForegroundColour(_Color(Color if Color not in [None, False, ''] else Colors['Foreground'], '#111827'))
        Label.SetFont(self._Picker_Font(Size, Weight))
        return Label

    def _Picker_Button(self, Parent, Text='', Command=None, Width=None, Height=None, Weight='normal', Background=None, Foreground=None):
        Colors = self._Picker_Theme()
        Button = UI.Button(Parent, label=str(Text), style=UI.BORDER_NONE)
        Button.SetBackgroundColour(_Color(Background if Background not in [None, False, ''] else Colors['Button'], '#f8fafc'))
        Button.SetForegroundColour(_Color(Foreground if Foreground not in [None, False, ''] else Colors['Foreground'], '#111827'))
        Button.SetFont(self._Picker_Font(10, Weight))
        if Width not in [None, False, ''] or Height not in [None, False, '']:
            Button.SetMinSize((int(Width) if Width not in [None, False, ''] else -1, int(Height) if Height not in [None, False, ''] else -1))
        if Command is not None:
            Button.Bind(UI.EVT_BUTTON, lambda Event=None: Command())
        return Button

    def _Picker_Text(self, Parent, Value='', Width=92):
        Colors = self._Picker_Theme()
        Text = UI.TextCtrl(Parent, value=str(Value), style=UI.TE_PROCESS_ENTER)
        Text.SetBackgroundColour(_Color(Colors['Input'], '#ffffff'))
        Text.SetForegroundColour(_Color(Colors['Foreground'], '#111827'))
        Text.SetFont(self._Picker_Font(10, 'normal'))
        Text.SetMinSize((int(Width), 26))
        return Text

    def _Color_Picker(self, Target=None, Function=None, Value=None, Close=True, Header=True, Footer=True, Type='Palette', Custom_Colors=None, Save_Function=None, Custom_Limit=20):
        try:
            Anchor = self._Picker_Target_Widget(Target)
            Parent = UI.GetTopLevelParent(Anchor) if Anchor is not None else self._Frame
            if Parent is None:
                self.Create()
                Parent = self._Frame
            Red, Green, Blue = self._Picker_Color_RGB(Value if Value not in [None, False, ''] else '#22c55e')
            Data = UI.ColourData()
            Data.SetChooseFull(True)
            Data.SetColour(UI.Colour(Red, Green, Blue))
            Dialog = UI.ColourDialog(Parent, Data)
            Dialog.GetColourData().SetChooseFull(True)
            try:
                if Dialog.ShowModal() != UI.ID_OK:
                    return False
                Selected = Dialog.GetColourData().GetColour()
                Color = '#%02x%02x%02x' % (Selected.Red(), Selected.Green(), Selected.Blue())
                setattr(self, '_Picker_Last_Color_Value', Color)
                self._Maybe_Call(Function, _Event(Target, None, Color, {'Color':Color, 'color':Color, 'Value':Color, 'value':Color}))
                return Color
            finally:
                Dialog.Destroy()
        except Exception as E:
            self.Error(f'{self._Type} -> _Color_Picker -> {E}')
            return False

    def _Date_Picker(self, Target=None, Function=None, Value=None, Close=True, Width=290, Height=276, Minimal=True):
        try:
            Existing, _Body = self._Picker_Existing(Target, 'Date')
            if Existing is not None:
                return Existing
            Selected = self._Picker_Date_Value(Value)
            State = {'Year':Selected.year, 'Month':Selected.month, 'Selected':Selected}
            Colors = self._Picker_Theme()
            Popup, Body = self._Picker_Popup(Target=Target, Width=Width, Height=Height, Type='Date')
            if Popup is None or Body is None:
                return False
            Root = UI.BoxSizer(UI.VERTICAL)
            Body.SetSizer(Root)
            Header = UI.BoxSizer(UI.HORIZONTAL)
            Title = self._Picker_Label(Body, '', Size=11, Weight='bold')
            Previous = self._Picker_Button(Body, '<', Width=34, Height=26)
            Next = self._Picker_Button(Body, '>', Width=34, Height=26)
            Header.Add(Previous, 0, UI.RIGHT, 6)
            Header.Add(Title, 1, UI.ALIGN_CENTER_VERTICAL)
            Header.Add(Next, 0, UI.LEFT, 6)
            Root.Add(Header, 0, UI.EXPAND | UI.ALL, 8)
            Grid_Panel = UI.Panel(Body, style=UI.BORDER_NONE)
            Grid_Panel.SetBackgroundColour(_Color(Colors['Background'], '#ffffff'))
            Grid = UI.GridSizer(7, 7, 3, 3)
            Grid_Panel.SetSizer(Grid)
            Root.Add(Grid_Panel, 1, UI.EXPAND | UI.LEFT | UI.RIGHT, 8)
            Footer = UI.BoxSizer(UI.HORIZONTAL)
            Footer.AddStretchSpacer(1)
            Footer.Add(self._Picker_Button(Body, 'Cancel', lambda: self._Picker_Destroy(Popup), Width=72, Height=28), 0, UI.RIGHT, 6)
            Footer.Add(self._Picker_Button(Body, 'Today', lambda: Finish(datetime.date.today()), Width=72, Height=28, Weight='bold'), 0)
            Root.Add(Footer, 0, UI.EXPAND | UI.ALL, 8)
            def Finish(Date_Value):
                Text = Date_Value.strftime('%Y-%m-%d')
                self._Maybe_Call(Function, _Event(Target, None, Text, {'Date':Text, 'date':Text, 'Value':Text, 'value':Text}))
                if Close:
                    self._Picker_Destroy(Popup)
                return Text
            def Render():
                Grid.Clear(True)
                Month_Name = datetime.date(State['Year'], State['Month'], 1).strftime('%B %Y')
                Title.SetLabel(Month_Name)
                for Day in ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']:
                    Label = self._Picker_Label(Grid_Panel, Day, Size=9, Weight='bold', Color=Colors['Muted'])
                    Grid.Add(Label, 1, UI.EXPAND)
                Today = datetime.date.today()
                for Week in calendar.monthcalendar(State['Year'], State['Month']):
                    for Day_Number in Week:
                        if Day_Number <= 0:
                            Spacer = UI.Panel(Grid_Panel)
                            Spacer.SetBackgroundColour(_Color(Colors['Background'], '#ffffff'))
                            Grid.Add(Spacer, 1, UI.EXPAND)
                            continue
                        Date_Value = datetime.date(State['Year'], State['Month'], Day_Number)
                        Is_Selected = Date_Value == State['Selected']
                        Is_Today = Date_Value == Today
                        Background = Colors['Accent'] if Is_Selected else Colors['Today'] if Is_Today else Colors['Button']
                        Foreground = Colors['Accent_Foreground'] if Is_Selected else self._Picker_Readable_Foreground(Background, Colors['Foreground'])
                        Button = self._Picker_Button(Grid_Panel, str(Day_Number), lambda Date_Value=Date_Value: Finish(Date_Value), Weight='bold' if Is_Selected else 'normal', Background=Background, Foreground=Foreground)
                        Grid.Add(Button, 1, UI.EXPAND)
                Grid_Panel.Layout()
                Body.Layout()
                Popup.Layout()
                return True
            def Move(Delta):
                Month = State['Month'] + int(Delta)
                Year = State['Year']
                if Month < 1:
                    Month = 12
                    Year -= 1
                elif Month > 12:
                    Month = 1
                    Year += 1
                State['Year'] = Year
                State['Month'] = Month
                return Render()
            Previous.Bind(UI.EVT_BUTTON, lambda Event=None: Move(-1))
            Next.Bind(UI.EVT_BUTTON, lambda Event=None: Move(1))
            Render()
            return Popup
        except Exception as E:
            self.Error(f'{self._Type} -> _Date_Picker -> {E}')
            return False

    def _Time_Picker(self, Target=None, Function=None, Value=None, Close=True, Width=290, Format_24=True):
        try:
            Existing, _Body = self._Picker_Existing(Target, 'Time')
            if Existing is not None:
                return Existing
            Selected = self._Picker_Time_Value(Value)
            Colors = self._Picker_Theme()
            Popup, Body = self._Picker_Popup(Target=Target, Width=Width, Height=172, Type='Time')
            if Popup is None or Body is None:
                return False
            Root = UI.BoxSizer(UI.VERTICAL)
            Body.SetSizer(Root)
            Root.Add(self._Picker_Label(Body, 'Select Time', Size=11, Weight='bold'), 0, UI.EXPAND | UI.ALL, 10)
            Row = UI.BoxSizer(UI.HORIZONTAL)
            Hour_Value = int(Selected.hour)
            Period_Value = 'AM'
            if not Format_24:
                Period_Value = 'PM' if Hour_Value >= 12 else 'AM'
                Hour_Value = Hour_Value % 12
                Hour_Value = 12 if Hour_Value == 0 else Hour_Value
            Hour = UI.SpinCtrl(Body, value=str(Hour_Value), min=0 if Format_24 else 1, max=23 if Format_24 else 12, style=UI.SP_ARROW_KEYS)
            Minute = UI.SpinCtrl(Body, value=f'{int(Selected.minute):02d}', min=0, max=59, style=UI.SP_ARROW_KEYS)
            for Control in [Hour, Minute]:
                Control.SetBackgroundColour(_Color(Colors['Input'], '#ffffff'))
                Control.SetForegroundColour(_Color(Colors['Foreground'], '#111827'))
                Control.SetFont(self._Picker_Font(12, 'bold'))
                Control.SetMinSize((72, 32))
            Row.Add(Hour, 1, UI.EXPAND | UI.RIGHT, 8)
            Row.Add(self._Picker_Label(Body, ':', Size=14, Weight='bold'), 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 8)
            Row.Add(Minute, 1, UI.EXPAND)
            Period = None
            if not Format_24:
                Period = UI.Choice(Body, choices=['AM', 'PM'])
                Period.SetSelection(1 if Period_Value == 'PM' else 0)
                Period.SetMinSize((72, 32))
                Row.Add(Period, 0, UI.LEFT, 8)
            Root.Add(Row, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 10)
            Footer = UI.BoxSizer(UI.HORIZONTAL)
            Footer.AddStretchSpacer(1)
            def Finish():
                H = max(0 if Format_24 else 1, min(23 if Format_24 else 12, int(Hour.GetValue())))
                M = max(0, min(59, int(Minute.GetValue())))
                if Format_24:
                    Text = f'{H:02d}:{M:02d}'
                else:
                    Text = f'{H:02d}:{M:02d} {Period.GetStringSelection() if Period is not None else Period_Value}'
                self._Maybe_Call(Function, _Event(Target, None, Text, {'Time':Text, 'time':Text, 'Value':Text, 'value':Text}))
                if Close:
                    self._Picker_Destroy(Popup)
                return Text
            def Now():
                Now_Value = datetime.datetime.now()
                if Format_24:
                    Hour.SetValue(Now_Value.hour)
                else:
                    Period.SetSelection(1 if Now_Value.hour >= 12 else 0)
                    Hour.SetValue(12 if Now_Value.hour % 12 == 0 else Now_Value.hour % 12)
                Minute.SetValue(Now_Value.minute)
                return True
            Footer.Add(self._Picker_Button(Body, 'Cancel', lambda: self._Picker_Destroy(Popup), Width=72, Height=28), 0, UI.RIGHT, 6)
            Footer.Add(self._Picker_Button(Body, 'Now', Now, Width=64, Height=28, Weight='bold'), 0, UI.RIGHT, 6)
            Footer.Add(self._Picker_Button(Body, 'OK', Finish, Width=58, Height=28, Weight='bold', Background=Colors['Accent'], Foreground=Colors['Accent_Foreground']), 0)
            Root.Add(Footer, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 10)
            Body.Layout()
            Popup.Layout()
            return Popup
        except Exception as E:
            self.Error(f'{self._Type} -> _Time_Picker -> {E}')
            return False

    def Storage_Clear(self):
        # Native sessions are memory-only. A supplied storage path can contain unrelated files.
        self.Session_Clear()
        return True

    def Storage_Clear_On_Start(self, Value=None):
        if Value is not None:
            self._Storage_Clear_On_Start = Value
        return self._Storage_Clear_On_Start

    def Storage_Path(self, Value=None):
        if Value is not None:
            self._Storage_Path = Value
        return self._Storage_Path

    def Session_Storage(self):
        return self._Session_Data_Value

    def Session_Data(self):
        return self._Session_Data_Value

    def Session(self, Key=None, Default=None):
        return self.Session_Get(Key, Default)

    def Session_Get(self, Key=None, Default=None):
        if Key in [None, False, '']:
            return self._Session_Data_Value
        return self._Session_Data_Value.get(Key, Default)

    def Session_Set(self, Key=None, Value=None, **Input):
        if Key not in [None, False, '']:
            self._Session_Data_Value[Key] = Value
        for Each, Item in Input.items():
            self._Session_Data_Value[Each] = Item
        self.Session_Touch()
        return self

    def Session_Has(self, Key=None):
        return Key in self._Session_Data_Value

    def Session_Delete(self, Key=None):
        self._Session_Data_Value.pop(Key, None)
        return self

    def Session_Clear(self):
        self._Session_Data_Value.clear()
        return self

    def Session_Id(self):
        return self._Session_Id_Value

    def Session_Info(self):
        return {'Id': self._Session_Id_Value, 'Created': self._Session_Created, 'Updated': self._Session_Updated, 'Data': self._Session_Data_Value}

    def Session_Reset(self):
        self._Session_Id_Value = 'Session_' + uuid.uuid4().hex
        self._Session_Data_Value = {}
        self._Session_Created = self._Session_Now()
        self._Session_Updated = self._Session_Created
        return self

    def Session_Update(self, **Input):
        return self.Session_Set(**Input)

    def Session_Active(self):
        return True

    def Session_All(self, Active=True):
        return [self.Session_Info()]

    def Session_Count(self, Active=True):
        return 1

    def Session_Register(self, Data=None):
        return self.Session_Info()

    def Session_Unregister(self, ID=None):
        return True

    def Session_Touch(self):
        self._Session_Updated = self._Session_Now()
        return self

    def Session_Timeout(self, Seconds=None, Function=None, Heartbeat=None, Cleanup_Interval=None):
        if Seconds is not None:
            self._Session_Timeout = Seconds
        return self._Session_Timeout

    def Session_Cleanup(self, Timeout=None, Function=None):
        return 0

    def Session_Find(self, Key=None, Value=None, Active=True, Current=True, **Input):
        if Key in [None, False, '']:
            return self.Session_Info()
        return self.Session_Info() if self._Session_Data_Value.get(Key) == Value else None

    def Session_Exists(self, Key=None, Value=None, Active=True, Current=True, **Input):
        return self.Session_Find(Key, Value, Active, Current, **Input) is not None

    def _Ghost_Target(self, Widget):
        try:
            if Widget is None:
                return None
            if isinstance(Widget, UI.Window):
                return Widget
            if hasattr(Widget, 'Widget') and callable(Widget.Widget):
                Target = Widget.Widget()
                if Target is not None:
                    return Target
            if hasattr(Widget, 'Body') and callable(Widget.Body):
                Target = Widget.Body()
                if Target is not None:
                    return Target
            if hasattr(Widget, '_Widget'):
                Target = Widget._Widget
                if Target is not None and not isinstance(Target, list):
                    return Target
            return None
        except Exception as E:
            self.Error(f'{self._Type} -> _Ghost_Target -> {E}')
            return None

    def _Ghost_Type(self, Widget):
        try:
            if Widget is None:
                return ''
            if hasattr(Widget, '_Type'):
                return str(Widget._Type)
            return type(Widget).__name__
        except Exception:
            return ''

    def _Ghost_Id(self, Widget):
        try:
            return str(id(Widget))
        except Exception:
            return '0'

    def _Ghost_Number(self, Value, Default=0):
        try:
            if Value in [None, False, '']:
                return Default
            if isinstance(Value, (tuple, list)):
                if len(Value) <= 0:
                    return Default
                Value = Value[0]
            Text = str(Value).strip()
            if Text.endswith('px'):
                Text = Text[:-2]
            return int(round(float(Text)))
        except Exception:
            return int(Default)

    def _Ghost_Color_Value(self, Value, Default='#dbeafe'):
        try:
            if Value in [None, False, '', 'transparent', 'transparency']:
                return Default
            if isinstance(Value, (tuple, list)):
                if len(Value) <= 0:
                    return Default
                Value = Value[0]
            return str(Value)
        except Exception:
            return Default

    def _Ghost_Widget_Value(self, Target, Keys, Default=None):
        try:
            Owner = getattr(Target, '_Owner', None)
            for Key in Keys:
                for Name in [Key, '_' + Key, '_' + str(Key).replace('-', '_').title().replace('_', '_')]:
                    try:
                        Value = getattr(Owner, Name)
                        if Value not in [None, False, '']:
                            return Value
                    except Exception:
                        pass
                    try:
                        Value = getattr(Target, Name)
                        if Value not in [None, False, '']:
                            return Value
                    except Exception:
                        pass
            return Default
        except Exception:
            return Default

    def _Ghost_Widget_Color(self, Target, Keys, Default='#dbeafe'):
        return self._Ghost_Color_Value(self._Ghost_Widget_Value(Target, Keys, Default), Default)

    def _Ghost_Widget_Number(self, Target, Keys, Default=0):
        return self._Ghost_Number(self._Ghost_Widget_Value(Target, Keys, Default), Default)

    def _Ghost_Rect(self, Target):
        try:
            Rect = Target.GetScreenRect()
            return {'Left': int(Rect.x), 'Top': int(Rect.y), 'Right': int(Rect.x + Rect.width), 'Bottom': int(Rect.y + Rect.height), 'Width': max(1, int(Rect.width)), 'Height': max(1, int(Rect.height)), 'Center_X': int(Rect.x) + max(1, int(Rect.width)) * 0.5, 'Center_Y': int(Rect.y) + max(1, int(Rect.height)) * 0.5}
        except Exception:
            return {'Left': 0, 'Top': 0, 'Right': 1, 'Bottom': 1, 'Width': 1, 'Height': 1, 'Center_X': 0.5, 'Center_Y': 0.5}

    def _Ghost_Text(self, Target):
        try:
            Owner = getattr(Target, '_Owner', None)
            for Name in ['_Value', 'Value', '_Text', 'Text', '_Title', 'Title']:
                try:
                    Value = getattr(Owner, Name)
                    if Value not in [None, False, '']:
                        return str(Value).replace('\n', ' ')[:160]
                except Exception:
                    pass
                try:
                    Value = getattr(Target, Name)
                    if Value not in [None, False, '']:
                        return str(Value).replace('\n', ' ')[:160]
                except Exception:
                    pass
            try:
                Value = Target.GetLabel()
                if Value not in [None, False, '']:
                    return str(Value).replace('\n', ' ')[:160]
            except Exception:
                pass
            return ''
        except Exception:
            return ''

    def _Ghost_Element_Data(self, Target, Screen_X, Screen_Y):
        try:
            if Target is None:
                return None
            Rect = self._Ghost_Rect(Target)
            Local_X = float(Screen_X) - float(Rect['Left'])
            Local_Y = float(Screen_Y) - float(Rect['Top'])
            return {'Tag': type(Target).__name__, 'Id': self._Ghost_Id(Target), 'Class': type(Target).__name__, 'Text': self._Ghost_Text(Target), 'Left': Rect['Left'], 'Top': Rect['Top'], 'Right': Rect['Right'], 'Bottom': Rect['Bottom'], 'Width': Rect['Width'], 'Height': Rect['Height'], 'X': Local_X, 'Y': Local_Y, 'Ratio_X': Local_X / Rect['Width'] if Rect['Width'] else 0, 'Ratio_Y': Local_Y / Rect['Height'] if Rect['Height'] else 0}
        except Exception:
            return None

    def _Ghost_Destination_List(self, Destination=None):
        try:
            if Destination in [None, False, '']:
                return []
            if isinstance(Destination, (list, tuple, set)):
                return list(Destination)
            return [Destination]
        except Exception:
            return []

    def _Ghost_Drop_Targets(self, Destination=None):
        try:
            Drop_Targets = []
            for Destination_Item in self._Ghost_Destination_List(Destination):
                Drop_Name = ''
                Drop_Widget = Destination_Item
                if isinstance(Destination_Item, dict):
                    Drop_Name = str(Destination_Item.get('Name', Destination_Item.get('name', '')) or '')
                    Drop_Widget = Destination_Item.get('Widget', Destination_Item.get('widget', Destination_Item.get('Target', Destination_Item.get('target', None))))
                Drop_Target = self._Ghost_Target(Drop_Widget)
                if Drop_Target is None:
                    continue
                Drop_Targets.append({'Id': self._Ghost_Id(Drop_Target), 'Name': Drop_Name, 'Type': self._Ghost_Type(Drop_Widget), 'Index': len(Drop_Targets), 'Widget': Drop_Target})
            return Drop_Targets
        except Exception as E:
            self.Error(f'{self._Type} -> _Ghost_Drop_Targets -> {E}')
            return []

    def _Ghost_Drop_Data(self, Drop_Target, Screen_X, Screen_Y):
        try:
            Target = Drop_Target.get('Widget', None)
            Data = {'Id': Drop_Target.get('Id', ''), 'Name': Drop_Target.get('Name', ''), 'Type': Drop_Target.get('Type', ''), 'Index': Drop_Target.get('Index', 0)}
            if Target is None:
                Data.update({'Hit': False, 'Missing': True, 'X': None, 'Y': None, 'Ratio_X': None, 'Ratio_Y': None})
                return Data
            Rect = self._Ghost_Rect(Target)
            Local_X = float(Screen_X) - float(Rect['Left'])
            Local_Y = float(Screen_Y) - float(Rect['Top'])
            Hit = Screen_X >= Rect['Left'] and Screen_X <= Rect['Right'] and Screen_Y >= Rect['Top'] and Screen_Y <= Rect['Bottom']
            Data.update({'Hit': Hit, 'Missing': False, 'Left': Rect['Left'], 'Top': Rect['Top'], 'Right': Rect['Right'], 'Bottom': Rect['Bottom'], 'Width': Rect['Width'], 'Height': Rect['Height'], 'X': Local_X, 'Y': Local_Y, 'Ratio_X': Local_X / Rect['Width'] if Rect['Width'] else 0, 'Ratio_Y': Local_Y / Rect['Height'] if Rect['Height'] else 0})
            return Data
        except Exception:
            return {'Id': Drop_Target.get('Id', ''), 'Name': Drop_Target.get('Name', ''), 'Type': Drop_Target.get('Type', ''), 'Index': Drop_Target.get('Index', 0), 'Hit': False, 'Missing': True, 'X': None, 'Y': None, 'Ratio_X': None, 'Ratio_Y': None}

    def _Ghost_Cursor_Position(self, Event=None):
        try:
            if Event is not None and hasattr(Event, 'GetEventObject') and Event.GetEventObject() is not None:
                Object = Event.GetEventObject()
                Position = Event.GetPosition()
                Screen = Object.ClientToScreen(Position)
                return int(Screen.x), int(Screen.y)
        except Exception:
            pass
        try:
            Position = UI.GetMousePosition()
            return int(Position.x), int(Position.y)
        except Exception:
            return 0, 0

    def _Ghost_Call(self, Widget, Event, Callback, Data):
        try:
            if Callback is not None:
                self._Maybe_Call(Callback, _Event(Widget, Event, None, Data))
            return True
        except Exception as E:
            self.Error(f'{self._Type} -> _Ghost_Call -> {E}')
            return False

    def _Ghost_Resize_Frame(self, Ghost, Panel, Width, Height):
        try:
            Size = (max(1, int(Width)), max(1, int(Height)))
            Ghost.SetClientSize(Size)
            Panel.SetMinSize(Size)
            Panel.SetSize(0, 0, Size[0], Size[1])
            Ghost.Layout()
            Panel.Refresh(False)
            return True
        except Exception:
            return False

    def _Ghost_Start(self, Event=None, Widget=None, Callback=None, Destination=None, Width=None, Height=None, Zoom=None, Anchor='Pointer'):
        try:
            Target = self._Ghost_Target(Widget)
            if Target is None:
                return False
            Source_Rect = self._Ghost_Rect(Target)
            Start_X, Start_Y = self._Ghost_Cursor_Position(Event)
            Zoom_Value = 1.0 if Zoom in [None, False, ''] else max(0.01, float(_Number(Zoom, 1.0)))
            Width_Value = self._Ghost_Number(Width, 0) if Width not in [None, False, ''] else int(round(float(Source_Rect['Width']) * Zoom_Value))
            Height_Value = self._Ghost_Number(Height, 0) if Height not in [None, False, ''] else int(round(float(Source_Rect['Height']) * Zoom_Value))
            Width_Value = max(1, int(Width_Value))
            Height_Value = max(1, int(Height_Value))
            Anchor_Text = str(Anchor or 'Pointer').strip().lower()
            if Anchor_Text in ['center', 'centre', 'middle']:
                Offset_X = Width_Value * 0.5
                Offset_Y = Height_Value * 0.5
            else:
                Ratio_X = (Start_X - Source_Rect['Left']) / Source_Rect['Width'] if Source_Rect['Width'] else 0.5
                Ratio_Y = (Start_Y - Source_Rect['Top']) / Source_Rect['Height'] if Source_Rect['Height'] else 0.5
                if Ratio_X < 0 or Ratio_Y < 0 or Ratio_X > 1 or Ratio_Y > 1:
                    Ratio_X = 0.5
                    Ratio_Y = 0.5
                Offset_X = Width_Value * Ratio_X
                Offset_Y = Height_Value * Ratio_Y
            Ghost_Id = 'Ghost_' + uuid.uuid4().hex
            Drop_Targets = self._Ghost_Drop_Targets(Destination)
            Background = self._Ghost_Widget_Color(Target, ['Background', 'background', 'bg'], self._Background)
            Border_Color = self._Ghost_Widget_Color(Target, ['Border_Color', 'border_color'], '#111827')
            Border_Size = max(1, self._Ghost_Widget_Number(Target, ['Border_Size', 'border_width'], 1))
            # An embedded preview stays in the initiating browser or desktop workspace.
            Preview = getattr(Widget, "_Drag_Preview", None)
            if Preview:
                Ghost = Panel = Preview._Widget
                Ghost.Show(False)
            else:
                Ghost = UI.Frame(None, style=UI.FRAME_NO_TASKBAR | UI.STAY_ON_TOP | UI.BORDER_NONE)
                Ghost.SetBackgroundColour(_Color(Background, '#dbeafe'))
                Panel = _Ghost_Panel(Ghost, Background=Background, Border_Color=Border_Color, Border_Size=Border_Size)
                Frame_Sizer = UI.BoxSizer(UI.VERTICAL)
                Frame_Sizer.Add(Panel, 1, UI.EXPAND)
                Ghost.SetSizer(Frame_Sizer)
                self._Ghost_Resize_Frame(Ghost, Panel, Width_Value, Height_Value)
            Last = {'X': Start_X, 'Y': Start_Y, 'Moved': False, 'Done': False}
            Started = time.time()
            Bindings = []
            Captured = {'Target': None}
            def Position(Screen_X, Screen_Y):
                Last['X'] = int(Screen_X)
                Last['Y'] = int(Screen_Y)
                if abs(Last['X'] - Start_X) > 5 or abs(Last['Y'] - Start_Y) > 5:
                    Last['Moved'] = True
                Left = int(round(Last['X'] - Offset_X))
                Top = int(round(Last['Y'] - Offset_Y))
                try:
                    if Preview:
                        Point = Ghost.GetParent().ScreenToClient((Left,Top))
                        Ghost.SetPosition((Point.x, Point.y))
                    else:
                        Ghost.SetPosition((Left, Top))
                        self._Ghost_Resize_Frame(Ghost, Panel, Width_Value, Height_Value)
                    if Last['Moved']:
                        Ghost.Show(True)
                        Ghost.Raise()
                    else:
                        Ghost.Show(False)
                except Exception:
                    pass
            def Bind(Widget_Item, Binder, Handler):
                try:
                    Widget_Item.Bind(Binder, Handler)
                    Bindings.append([Widget_Item, Binder, Handler])
                except Exception:
                    pass
            def Move(Move_Event=None):
                Screen_X, Screen_Y = self._Ghost_Cursor_Position(Move_Event)
                Position(Screen_X, Screen_Y)
                try:
                    Move_Event.Skip()
                except Exception:
                    pass
                return True
            def Payload(Finish_Event=None, Status='Done'):
                Screen_X, Screen_Y = self._Ghost_Cursor_Position(Finish_Event)
                Destination_Widget = None
                try:
                    Ghost.Show(False)
                    Destination_Widget = UI.FindWindowAtPoint(UI.Point(int(Screen_X), int(Screen_Y)))
                    if Last['Moved']:
                        Ghost.Show(True)
                except Exception:
                    pass
                Drop_Data = [self._Ghost_Drop_Data(Each, Screen_X, Screen_Y) for Each in Drop_Targets]
                Drop_Target = None
                for Each in Drop_Data:
                    if Each.get('Hit', False):
                        Drop_Target = Each
                        break
                Destination_Data = self._Ghost_Element_Data(Destination_Widget, Screen_X, Screen_Y)
                return {'Status': Status, 'Type': 'Ghost', 'Id': Ghost_Id, 'Widget_Id': self._Ghost_Id(Target), 'Widget_Type': self._Ghost_Type(Widget), 'Start_Client_X': Start_X, 'Start_Client_Y': Start_Y, 'Start_Screen_X': Start_X, 'Start_Screen_Y': Start_Y, 'Client_X': Screen_X, 'Client_Y': Screen_Y, 'Page_X': Screen_X, 'Page_Y': Screen_Y, 'Screen_X': Screen_X, 'Screen_Y': Screen_Y, 'Delta_X': Screen_X - Start_X, 'Delta_Y': Screen_Y - Start_Y, 'Source': Source_Rect, 'Destination': Destination_Data, 'Destination_X': Destination_Data.get('X') if Destination_Data else None, 'Destination_Y': Destination_Data.get('Y') if Destination_Data else None, 'Destination_Ratio_X': Destination_Data.get('Ratio_X') if Destination_Data else None, 'Destination_Ratio_Y': Destination_Data.get('Ratio_Y') if Destination_Data else None, 'Drop_Match': Drop_Target is not None, 'Drop_Target': Drop_Target, 'Drop_Targets': Drop_Data, 'Drop_X': Drop_Target.get('X') if Drop_Target else None, 'Drop_Y': Drop_Target.get('Y') if Drop_Target else None, 'Drop_Ratio_X': Drop_Target.get('Ratio_X') if Drop_Target else None, 'Drop_Ratio_Y': Drop_Target.get('Ratio_Y') if Drop_Target else None, 'Event_Type': Finish_Event.GetEventType() if Finish_Event is not None and hasattr(Finish_Event, 'GetEventType') else '', 'Button': 1, 'Buttons': None, 'Duration': time.time() - Started, 'Moved': bool(Last['Moved'])}
            def Cleanup():
                for Widget_Item, Binder, Handler in Bindings:
                    try:
                        Widget_Item.Unbind(Binder, handler=Handler)
                    except Exception:
                        pass
                try:
                    if Captured['Target'] is not None and Captured['Target'].HasCapture():
                        Captured['Target'].ReleaseMouse()
                except Exception:
                    pass
                try:
                    if Preview:
                        Preview.Delete()
                        Widget._Drag_Preview = None
                        Widget._Cancel_Preview = None
                    else:
                        Ghost.Destroy()
                except Exception:
                    pass
            def Finish(Finish_Event=None, Status='Done'):
                if Last['Done']:
                    return True
                Last['Done'] = True
                Data = Payload(Finish_Event, Status)
                Cleanup()
                self._Ghost_Call(Widget, Finish_Event, Callback, Data)
                return True
            def Cancel(Cancel_Event=None):
                return Finish(Cancel_Event, 'Cancel')
            if Preview:
                Widget._Cancel_Preview = Cancel
            for Widget_Item in ([Target] if Preview else [Target, self._Frame, Ghost, Panel]):
                if Widget_Item is not None:
                    Bind(Widget_Item, UI.EVT_MOTION, Move)
                    Bind(Widget_Item, UI.EVT_LEFT_UP, Finish)
                    Bind(Widget_Item, UI.EVT_MOUSE_CAPTURE_LOST, Cancel)
                    Bind(Widget_Item, UI.EVT_KEY_DOWN, lambda Key_Event: Cancel(Key_Event) if Key_Event.GetKeyCode() == UI.WXK_ESCAPE else Key_Event.Skip())
            try:
                if not Target.HasCapture():
                    Target.CaptureMouse()
                    Captured['Target'] = Target
            except Exception:
                pass
            Position(Start_X, Start_Y)
            return True
        except Exception as E:
            self.Error(f'{self._Type} -> _Ghost_Start -> {E}')
            return False

    def _Ghost_Bind_Targets(self, Target):
        try:
            Items = []
            def Add(Item):
                try:
                    if Item is None or not isinstance(Item, UI.Window):
                        return
                    if Item in Items:
                        return
                    Items.append(Item)
                    for Child in Item.GetChildren():
                        Add(Child)
                except Exception:
                    pass
            Add(Target)
            return Items
        except Exception:
            return []

    def Ghost(self, Event=None, Widget=None, Callback=None, Destination=None, Width=None, Height=None, Zoom=None, Anchor='Pointer'):
        try:
            Target = self._Ghost_Target(Widget)
            if Target is None:
                return False
            Bind_Mode = Event in [None, False, '']
            if not Bind_Mode:
                return self._Ghost_Start(Event=Event, Widget=Widget, Callback=Callback, Destination=Destination, Width=Width, Height=Height, Zoom=Zoom, Anchor=Anchor)
            if not hasattr(self, '_Ghost_Binding'):
                self._Ghost_Binding = {}
            Key = self._Ghost_Id(Target)
            if Key in self._Ghost_Binding:
                for Widget_Item, Binder, Handler in self._Ghost_Binding[Key]:
                    try:
                        Widget_Item.Unbind(Binder, handler=Handler)
                    except Exception:
                        pass
            Binding_List = []
            def Start(Start_Event=None):
                try:
                    return self._Ghost_Start(Event=Start_Event, Widget=Widget, Callback=Callback, Destination=Destination, Width=Width, Height=Height, Zoom=Zoom, Anchor=Anchor)
                except Exception as E:
                    self.Error(f'{self._Type} -> Ghost Start -> {E}')
                    return False
            for Widget_Item in self._Ghost_Bind_Targets(Target):
                try:
                    Widget_Item.Bind(UI.EVT_LEFT_DOWN, Start)
                    Binding_List.append([Widget_Item, UI.EVT_LEFT_DOWN, Start])
                except Exception:
                    pass
            self._Ghost_Binding[Key] = Binding_List
            return True
        except Exception as E:
            self.Error(f'{self._Type} -> Ghost -> {E}')
            return False

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._Binding['On_Show'] = Input['On_Show']
            if 'On_Hide' in Input:
                self._Binding['On_Hide'] = Input['On_Hide']
            if 'On_Close' in Input:
                self._Binding['On_Close'] = Input['On_Close']
            for Key, Value in Input.items():
                self._Binding[Key] = Value
            if self._Frame is not None:
                Event_Bind(self._Frame, **Input)
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Bind -> {E}')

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
            self.Error(f'{self._Type} -> Config_Get -> {E}')
            return {}

    def Config(self, **Input):
        try:
            for Each in self._Config:
                if Each in Input:
                    if str(Input[Each]).lower() in ['transparent', 'transparency']:
                        Input[Each] = 'transparent'
                    setattr(self, '_' + Each, Input[Each])
            if self._Created:
                self._Apply_Window()
            return self
        except Exception as E:
            self.Error(f'{self._Type} -> Config -> {E}')

    def Error(self, *Arg, **KArgs):
        Error_Text = self._Traceback_Text(*Arg, **KArgs)
        Error_Time = int(time.time())
        self._Error.append([Error_Text, Error_Time])
        if len(self._Error) > 1000:
            self._Error.pop(0)
        if callable(self._Error_Callback):
            try:
                self._Error_Callback(Level='Error', Source='Native UI', Message=Error_Text, Time=Error_Time)
            except Exception:
                self._Write_Error(Error_Text + '\nError callback failed:\n' + traceback.format_exc(), Error_Time)
        if self._Error_Display:
            print(Error_Text)
        if self._Error_Log:
            self._Write_Error(Error_Text, Error_Time)

    def _Traceback_Text(self, *Arg, **KArgs):
        Error_Type, Error_Value, Error_Traceback = sys.exc_info()
        if Error_Type is not None:
            Context = ''
            if len(Arg) > 0:
                Context = " -> ".join(str(Value) for Value in Arg if Value is not None)
            elif len(KArgs) > 0:
                Context = " -> ".join(f"{Key}: {Value}" for Key, Value in KArgs.items())
            Traceback_Text = ''.join(traceback.format_exception(Error_Type, Error_Value, Error_Traceback)).rstrip()
            if Traceback_Text == '':
                Traceback_Text = f"{Error_Type.__name__}: {Error_Value}"
            if Context != '':
                return f'{Context}\n{Traceback_Text}'
            return Traceback_Text
        if len(Arg) > 0:
            return " -> ".join(str(Value) for Value in Arg if Value is not None)
        if len(KArgs) > 0:
            return " -> ".join(f"{Key}: {Value}" for Key, Value in KArgs.items())
        return "No Active Exception"

    def _Write_Error(self, Error_Text, Error_Time):
        if not os.path.exists(self._Log_Folder):
            os.makedirs(self._Log_Folder, exist_ok=True)
        Log_Path = os.path.join(self._Log_Folder, self._Log_File)
        Date_Str = datetime.datetime.fromtimestamp(Error_Time).strftime('%Y-%m-%d %H:%M:%S')
        Line = f'{Date_Str} - {Error_Text}\n'
        try:
            if not os.path.exists(Log_Path):
                with open(Log_Path, 'a', encoding='utf-8') as File:
                    pass
            with open(Log_Path, 'a', encoding='utf-8') as File:
                File.write(Line)
        except Exception as Error_Value:
            print(f'Native -> UI -> Critical Logging Error: {Error_Value}')


if _Base == 'WB':
    from .X_WB_GUI import Browser_Window

    class GUI(Browser_Window, _CommonGUI):
        pass
else:
    class GUI(_CommonGUI):
        pass
