import contextvars
from copy import deepcopy
from types import SimpleNamespace
import ipaddress
import json
import platform
import shutil
import subprocess
import threading
from .X_Platform import Toolkit as UI, Base as _Base
from .X_Platform import Toolkit as WXSP
from .X_Base import _Color, _Color_Text, _Font, _Pixel
from .X_GUI import GUI

class _Network_Value:
    def __init__(self, Owner, Name, Value='', String=True):
        self.Owner = Owner
        self.Name = Name
        self.String = String
        self.Value = ''
        self.set(Value)

    def set(self, Value):
        try:
            if self.String:
                self.Value = '' if Value in [None, False] else str(Value)
            else:
                self.Value = Value
            self.Owner._Variable_Changed(self.Name)
        except Exception:
            pass

    def get(self):
        try:
            return self.Value
        except Exception:
            return ''

    def _Set_From_Widget(self, Value):
        try:
            if self.String:
                self.Value = '' if Value in [None, False] else str(Value)
            else:
                self.Value = Value
        except Exception:
            pass

class _Network_Box(UI.Panel):
    def __init__(self, Parent, Owner, Role='Panel', Border=True):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE)
        self.Owner = Owner
        self.Role = Role
        self.Border_Display = Border
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.SetDoubleBuffered(True)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)

    def _Size(self, Event=None):
        try:
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Role_Background(self):
        try:
            if self.Role in ['Widget', 'Body']:
                return self.Owner._Background
            if self.Role in ['Right', 'Content']:
                return self.Owner._Panel_Background_2
            return self.Owner._Panel_Background
        except Exception:
            return '#ffffff'

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Owner = self.Owner
        Background = self._Role_Background()
        Border_Size = Owner._Int(Owner._Border_Size, 1) if self.Border_Display else 0
        Radius = max(0, Owner._Int(Owner._Border_Radius, 0))
        try:
            Parent_Color = self.GetParent().GetBackgroundColour().GetAsString(UI.C2S_HTML_SYNTAX)
        except Exception:
            Parent_Color = Owner._Background
        DC.SetBackground(UI.Brush(_Color(Parent_Color, '#ffffff')))
        DC.Clear()
        GC = UI.GraphicsContext.Create(DC)
        if GC is not None:
            GC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
            GC.SetPen(UI.Pen(_Color(Owner._Border_Color, '#d0d0d0'), Border_Size) if Border_Size > 0 else UI.TRANSPARENT_PEN)
            Offset = 0.5 if Border_Size > 0 else 0
            GC.DrawRoundedRectangle(Offset, Offset, max(0, Size.width - Border_Size), max(0, Size.height - Border_Size), min(Radius, Size.width / 2, Size.height / 2))
        else:
            DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
            DC.SetPen(UI.Pen(_Color(Owner._Border_Color, '#d0d0d0'), Border_Size) if Border_Size > 0 else UI.TRANSPARENT_PEN)
            DC.DrawRoundedRectangle(0, 0, max(0, Size.width), max(0, Size.height), min(Radius, Size.width // 2, Size.height // 2))

class _Network_Button(UI.Panel):
    def __init__(self, Parent, Owner, Text, Command=None, Width=82, Height=28):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE)
        self.Owner = Owner
        self.Text = str(Text)
        self.Command = Command
        self.Width = int(Width)
        self.Height = int(Height)
        self.Hover = False
        self.SetMinSize((self.Width, self.Height))
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.SetDoubleBuffered(True)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_ENTER_WINDOW, self._Enter)
        self.Bind(UI.EVT_LEAVE_WINDOW, self._Leave)
        self.Bind(UI.EVT_LEFT_UP, self._Click)

    def _Enter(self, Event=None):
        try:
            self.Hover = True
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Leave(self, Event=None):
        try:
            self.Hover = False
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Click(self, Event=None):
        try:
            if not self.IsEnabled():
                return False
            if self.Command is not None:
                try:
                    self.Command()
                except TypeError:
                    self.Command(Event)
            return True
        except Exception as Error:
            self.Owner._Error(f'_Network_Button -> _Click -> {Error}')
            return False

    def Enable(self, Enable=True):
        Return = UI.Panel.Enable(self, bool(Enable))
        try:
            self.Refresh(False)
        except Exception:
            pass
        return Return

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Owner = self.Owner
        Background = Owner._Button_Hover_Background if self.Hover and self.IsEnabled() else Owner._Button_Background
        Foreground = Owner._Foreground if self.IsEnabled() else Owner._Muted_Foreground
        try:
            Parent_Color = self.GetParent().GetBackgroundColour().GetAsString(UI.C2S_HTML_SYNTAX)
        except Exception:
            Parent_Color = Owner._Panel_Background
        DC.SetBackground(UI.Brush(_Color(Parent_Color, '#ffffff')))
        DC.Clear()
        DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
        DC.SetPen(UI.Pen(_Color(Owner._Border_Color, '#d0d0d0'), 1))
        Radius = max(0, Owner._Int(Owner._Border_Radius, 0))
        DC.DrawRoundedRectangle(0, 0, max(0, Size.width), max(0, Size.height), min(Radius, Size.width // 2, Size.height // 2))
        DC.SetFont(_Font(Owner._Font_Size, 'normal', 'Segoe UI'))
        DC.SetTextForeground(_Color(Foreground, '#000000'))
        Width, Height = DC.GetTextExtent(self.Text)
        DC.DrawText(self.Text, max(2, int((Size.width - Width) / 2)), max(2, int((Size.height - Height) / 2)))

class Network:
    def __init__(self, Main=False, **Kwargs):
        self._GUI = GUI._Instance
        if self._GUI is None:
            self._GUI = GUI()
        self._Type = 'Network'
        try:
            self._Main = Main
            self._Config = {
                'Name': False,
                'Title': 'Network Setup',
                'Width': 980,
                'Height': 620,
                'Left': 80,
                'Top': 60,
                'Right': None,
                'Bottom': None,
                'Background': '#F3F3F3',
                'Foreground': '#1F1F1F',
                'Muted_Foreground': '#6B6B6B',
                'Panel_Background': '#F9F9F9',
                'Panel_Background_2': '#FFFFFF',
                'Button_Background': '#FFFFFF',
                'Button_Hover_Background': '#EAF4FF',
                'Selected_Background': '#CCE8FF',
                'Selected_Foreground': '#000000',
                'Border_Color': '#DADADA',
                'Accent': '#0067C0',
                'Danger': '#C42B1C',
                'Success': '#107C10',
                'Warning': '#9A6B00',
                'Font_Size': 10,
                'Border_Size': 1,
                'Border_Radius': 0,
                'Dry_Run': False,
                'Apply_Mode': 'Persistent',
                'Show_Dry_Run': False,
                'Show_Apply_Mode': False,
                'Only_Ethernet': True,
                'Allow_Apply': True,
                'Command_Timeout': 15,
                'Threaded': True,
                'Busy_Bar_Width': 260,
                'Busy_Bar_Height': 20,
                'Busy_Bar_Block': 72,
                'Busy_Bar_Step': 14,
                'Busy_Poll_MS': 35,
                'Disable_While_Busy': True,
                'Refresh_After_Apply': True,
                'Scrollbar_Color': '#C7C7C7',
                'Scrollbar_Hover_Color': '#A9A9A9',
            }
            for Each, Value in self._Config.items():
                setattr(self, '_' + Each, deepcopy(Value))
            self._Widget = None
            self._Body = None
            self._Header = None
            self._Left_Frame = None
            self._Right_Frame = None
            self._Right_Content = None
            self._Footer = None
            self._Adapter_Tree = None
            self._Address_Tree = None
            self._Log_Text = None
            self._Adapter_List = []
            self._Adapter_Map = {}
            self._Adapter_Row_Id = {}
            self._Address_Row_Info = {}
            self._Current_Adapter = None
            self._Selected_Id = None
            self._Selecting = False
            self._Display = True
            self._Initialized = False
            self._Parent_Configure_Bind = None
            self._Last_Name = False
            self._Status_Label = None
            self._Title_Label = None
            self._Busy_Bar = None
            self._Busy_Text = None
            self._Busy_Timer = None
            self._Busy_Position = 0
            self._Busy_Direction = 1
            self._Busy_Count = 0
            self._Main_Thread = threading.current_thread()
            self._Worker_Busy = False
            self._Worker_Thread = None
            self._Pending_Log = []
            self._Button_List = []
            self._PowerShell_Path = False
            self._Command_Cache = {}
            self._Variable_Widget = {}
            self._On_Select = False
            self._On_Refresh = False
            self._On_Apply = False
            self._On_Command = False
            self._On_Change = False
            self._On_Error = False
            if Kwargs:
                self.Config(**Kwargs)
            self._Dry_Run_Variable = _Network_Value(self, 'Dry_Run', bool(self._Dry_Run), False)
            self._Persistent_Variable = _Network_Value(self, 'Persistent', str(self._Apply_Mode).lower() == 'persistent', False)
            self._Status_Variable = _Network_Value(self, 'Status', 'Ready')
            self._Busy_Variable = _Network_Value(self, 'Busy', '')
            self._Name_Variable = _Network_Value(self, 'Name_Text', '')
            self._Description_Variable = _Network_Value(self, 'Description', '')
            self._Status_Text_Variable = _Network_Value(self, 'Status_Text', '')
            self._Mac_Variable = _Network_Value(self, 'Mac', '')
            self._Gateway_Variable = _Network_Value(self, 'Gateway', '')
            self._Dns_Variable = _Network_Value(self, 'Dns', '')
            self._Ip_Variable = _Network_Value(self, 'Ip', '')
            self._Prefix_Variable = _Network_Value(self, 'Prefix', '24')
            self._Mask_Variable = _Network_Value(self, 'Mask', '255.255.255.0')
            self._Static_Gateway_Variable = _Network_Value(self, 'Static_Gateway', '')
            self._Static_Dns_Variable = _Network_Value(self, 'Static_Dns', '')
            self._Add_Ip_Variable = _Network_Value(self, 'Add_Ip', '')
            self._Add_Prefix_Variable = _Network_Value(self, 'Add_Prefix', '24')
            self._Remove_Ip_Variable = _Network_Value(self, 'Remove_Ip', '')
        except Exception as E:
            self._Error(f'Init -> {E}')

    def __str__(self):
        return 'Native_Network[]'

    def __repr__(self):
        return 'Native_Network[]'

    def Config(self, **Input):
        try:
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    setattr(self, '_' + Each, deepcopy(Input[Each]))
            if 'Dry_Run' in Input and hasattr(self, '_Dry_Run_Variable'):
                self._Dry_Run_Variable.set(bool(self._Dry_Run))
            if 'Apply_Mode' in Input and hasattr(self, '_Persistent_Variable'):
                self._Persistent_Variable.set(str(self._Apply_Mode).lower() == 'persistent')
            if Name_Changed:
                self._Sync_Name()
            if self._Initialized:
                self._Apply_Config()
            return self
        except Exception as E:
            self._Error(f'Config -> {E}')

    def Config_Get(self, *Input):
        try:
            if not Input:
                Return = {}
                for Each in self._Config:
                    Return[Each] = getattr(self, '_' + Each)
                return Return
            Return = {}
            for Each in Input:
                if Each in self._Config:
                    Return[Each] = getattr(self, '_' + Each)
            return Return
        except Exception as E:
            self._Error(f'Config_Get -> {E}')
            return {}

    def Bind(self, **Input):
        try:
            if 'On_Select' in Input:
                self._On_Select = Input['On_Select']
            if 'On_Refresh' in Input:
                self._On_Refresh = Input['On_Refresh']
            if 'On_Apply' in Input:
                self._On_Apply = Input['On_Apply']
            if 'On_Command' in Input:
                self._On_Command = Input['On_Command']
            if 'On_Change' in Input:
                self._On_Change = Input['On_Change']
            if 'On_Error' in Input:
                self._On_Error = Input['On_Error']
            return self
        except Exception as E:
            self._Error(f'Bind -> {E}')

    def Create(self):
        try:
            if self._Initialized:
                return self
            Parent = self._Get_Parent()
            self._Widget = _Network_Box(Parent, self, 'Widget', True)
            self._Widget.SetBackgroundColour(_Color(self._Background, '#f3f3f3'))
            Sizer = UI.BoxSizer(UI.VERTICAL)
            self._Widget.SetSizer(Sizer)
            self._Body = UI.Panel(self._Widget, style=UI.BORDER_NONE)
            self._Body.SetBackgroundColour(_Color(self._Background, '#f3f3f3'))
            Sizer.Add(self._Body, 1, UI.EXPAND | UI.ALL, 8)
            self._Build_UI()
            self._Initialized = True
            self._Sync_Name()
            self._Bind_Parent_Configure()
            self._Apply_Geometry()
            self.Refresh()
            return self
        except Exception as E:
            self._Error(f'Create -> {E}')

    def Show(self):
        try:
            if not self._Initialized:
                self.Create()
            self._Display = True
            self._Apply_Geometry()
            return self
        except Exception as E:
            self._Error(f'Show -> {E}')

    def Hide(self):
        try:
            self._Display = False
            self._Apply_Geometry()
            return self
        except Exception as E:
            self._Error(f'Hide -> {E}')

    def Close(self):
        try:
            return self.Delete()
        except Exception as E:
            self._Error(f'Close -> {E}')

    def Delete(self):
        try:
            if self._Last_Name and self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                del self._Main.__dict__[self._Last_Name]
            self._Last_Name = False
            if self._Busy_Timer is not None:
                try:
                    self._Busy_Timer.Stop()
                except Exception:
                    pass
            self._Busy_Timer = None
            self._Worker_Busy = False
            self._Worker_Thread = None
            self._Busy_Count = 0
            if self._Widget is not None:
                try:
                    self._Widget.Destroy()
                except Exception:
                    pass
            self._Widget = None
            self._Body = None
            self._Initialized = False
            return True
        except Exception as E:
            self._Error(f'Delete -> {E}')

    def Widget(self):
        try:
            return self._Widget
        except Exception:
            return None

    def Body(self):
        try:
            return self._Body
        except Exception:
            return None

    def Get(self):
        try:
            if self._Current_Adapter is None:
                return None
            return deepcopy(self._Current_Adapter)
        except Exception:
            return None

    def Adapters(self):
        try:
            return deepcopy(self._Adapter_List)
        except Exception:
            return []

    def Refresh(self):
        try:
            if bool(self._Threaded):
                def Work():
                    return self._Load_Adapters()
                def Done(Adapters):
                    self._Refresh_Done(Adapters)
                self._Run_Thread('Refreshing adapters...', Work, Done)
                return self
            self._Busy_Start('Refreshing adapters...')
            self._Log('Refreshing adapters')
            self._Refresh_Done(self._Load_Adapters())
            self._Busy_End()
            return self
        except Exception as E:
            self._Error(f'Refresh -> {E}')
            self._Busy_End()
            return self

    def _Refresh_Done(self, Adapters):
        try:
            self._Log('Refreshing adapters')
            self._Adapter_List = Adapters if isinstance(Adapters, list) else []
            self._Adapter_Map = {}
            self._Render_Adapters()
            if len(self._Adapter_List) > 0:
                Select_Id = self._Selected_Id if self._Selected_Id in [Adapter.get('Id') for Adapter in self._Adapter_List] else self._Adapter_List[0].get('Id')
                self._Select_Adapter(Select_Id)
                self._Status('Adapters refreshed')
            else:
                self._Current_Adapter = None
                self._Selected_Id = None
                self._Clear_Form()
                self._Status('No LAN/Ethernet adapters found')
            self._Fire('refresh')
            return self
        except Exception as E:
            self._Error(f'_Refresh_Done -> {E}')
            return self

    def Set_Form(self, Ip=None, Prefix=None, Mask=None, Gateway=None, Dns=None):
        try:
            if Ip is not None:
                self._Ip_Variable.set(str(Ip))
            if Prefix is not None:
                self._Prefix_Variable.set(str(Prefix))
            if Mask is not None:
                self._Mask_Variable.set(str(Mask))
            if Gateway is not None:
                self._Static_Gateway_Variable.set(str(Gateway))
            if Dns is not None:
                self._Static_Dns_Variable.set(str(Dns))
            return self
        except Exception as E:
            self._Error(f'Set_Form -> {E}')

    def Set_Add_Form(self, Ip=None, Prefix=None):
        try:
            if Ip is not None:
                self._Add_Ip_Variable.set(str(Ip))
            if Prefix is not None:
                self._Add_Prefix_Variable.set(str(Prefix))
            return self
        except Exception as E:
            self._Error(f'Set_Add_Form -> {E}')

    def Preview_Static(self):
        try:
            Commands = self._Build_Static_Commands()
            self._Preview_Commands('Static IPv4 Preview', Commands)
            return Commands
        except Exception as E:
            self._Error(f'Preview_Static -> {E}')
            return []

    def Preview_DHCP(self):
        try:
            Commands = self._Build_DHCP_Commands()
            self._Preview_Commands('DHCP Preview', Commands)
            return Commands
        except Exception as E:
            self._Error(f'Preview_DHCP -> {E}')
            return []

    def Preview_Add_Address(self):
        try:
            Commands = self._Build_Add_Address_Commands()
            self._Preview_Commands('Add IPv4 Preview', Commands)
            return Commands
        except Exception as E:
            self._Error(f'Preview_Add_Address -> {E}')
            return []

    def Preview_Remove_Address(self):
        try:
            Commands = self._Build_Remove_Address_Commands()
            self._Preview_Commands('Remove IPv4 Preview', Commands)
            return Commands
        except Exception as E:
            self._Error(f'Preview_Remove_Address -> {E}')
            return []

    def Apply_Static(self):
        try:
            return self._Apply_Commands('Static IPv4', self._Build_Static_Commands())
        except Exception as E:
            self._Error(f'Apply_Static -> {E}')
            return False

    def Apply_DHCP(self):
        try:
            return self._Apply_Commands('DHCP', self._Build_DHCP_Commands())
        except Exception as E:
            self._Error(f'Apply_DHCP -> {E}')
            return False

    def Add_Address(self):
        try:
            return self._Apply_Commands('Add IPv4', self._Build_Add_Address_Commands())
        except Exception as E:
            self._Error(f'Add_Address -> {E}')
            return False

    def Remove_Address(self):
        try:
            return self._Apply_Commands('Remove IPv4', self._Build_Remove_Address_Commands())
        except Exception as E:
            self._Error(f'Remove_Address -> {E}')
            return False

    def _Build_UI(self):
        try:
            Sizer = UI.BoxSizer(UI.VERTICAL)
            self._Body.SetSizer(Sizer)
            self._Build_Header()
            Sizer.Add(self._Header, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 4)
            Middle = UI.BoxSizer(UI.HORIZONTAL)
            Sizer.Add(Middle, 1, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 4)
            self._Build_Left()
            self._Build_Right()
            Middle.Add(self._Left_Frame, 0, UI.EXPAND | UI.RIGHT, 6)
            Middle.Add(self._Right_Frame, 1, UI.EXPAND)
            self._Build_Footer()
            Sizer.Add(self._Footer, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 4)
            self._Apply_Config()
            return True
        except Exception as E:
            self._Error(f'_Build_UI -> {E}')
            return False

    def _Build_Header(self):
        try:
            self._Header = _Network_Box(self._Body, self, 'Panel', False)
            Sizer = UI.BoxSizer(UI.HORIZONTAL)
            self._Header.SetSizer(Sizer)
            self._Title_Label = self._Label(self._Header, str(self._Title), self._Font_Size + 6, 'bold', self._Foreground)
            Sizer.Add(self._Title_Label, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT, 10)
            self._Status_Label = self._Label(self._Header, '', self._Font_Size, 'normal', self._Muted_Foreground)
            self._Bind_Variable(self._Status_Variable, self._Status_Label, 'label')
            Sizer.AddStretchSpacer(1)
            Sizer.Add(self._Status_Label, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 8)
            self._Busy_Bar = UI.Gauge(self._Header, range=100, size=(max(120, self._Int(self._Busy_Bar_Width, 240)), max(14, self._Int(self._Busy_Bar_Height, 20))))
            Sizer.Add(self._Busy_Bar, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 4)
            self._Busy_Text = self._Label(self._Header, '', max(8, self._Font_Size - 1), 'normal', self._Accent)
            self._Bind_Variable(self._Busy_Variable, self._Busy_Text, 'label')
            Sizer.Add(self._Busy_Text, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 8)
            self._Dry_Check = UI.CheckBox(self._Header, label='Dry Run')
            self._Dry_Check.SetValue(bool(self._Dry_Run))
            self._Dry_Check.Bind(UI.EVT_CHECKBOX, lambda Event: self._Dry_Run_Variable.set(bool(self._Dry_Check.GetValue())) or self._Dry_Run_Changed())
            self._Bind_Variable(self._Dry_Run_Variable, self._Dry_Check, 'check')
            Sizer.Add(self._Dry_Check, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 8)
            self._Persistent_Check = UI.CheckBox(self._Header, label='Persistent Linux')
            self._Persistent_Check.SetValue(str(self._Apply_Mode).lower() == 'persistent')
            self._Persistent_Check.Bind(UI.EVT_CHECKBOX, lambda Event: self._Persistent_Variable.set(bool(self._Persistent_Check.GetValue())) or self._Persistent_Changed())
            self._Bind_Variable(self._Persistent_Variable, self._Persistent_Check, 'check')
            Sizer.Add(self._Persistent_Check, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 8)
            self._Button(self._Header, 'Refresh', self.Refresh, 0, 0, Width=92, Sizer=Sizer)
            self._Apply_Header_Options()
            self._Busy_Bar.Show(False)
            return True
        except Exception as E:
            self._Error(f'_Build_Header -> {E}')
            return False

    def _Build_Left(self):
        try:
            self._Left_Frame = _Network_Box(self._Body, self, 'Panel', True)
            self._Left_Frame.SetMinSize((420, 1))
            Sizer = UI.BoxSizer(UI.VERTICAL)
            self._Left_Frame.SetSizer(Sizer)
            Label = self._Label(self._Left_Frame, 'LAN / Ethernet Adapters', self._Font_Size, 'bold', self._Foreground)
            Sizer.Add(Label, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
            self._Adapter_Tree = UI.ListCtrl(self._Left_Frame, style=UI.LC_REPORT | UI.LC_SINGLE_SEL | UI.BORDER_SIMPLE)
            self._Adapter_Tree.InsertColumn(0, 'Adapter', width=190)
            self._Adapter_Tree.InsertColumn(1, 'Status', width=80)
            self._Adapter_Tree.InsertColumn(2, 'IPv4', width=128)
            self._Adapter_Tree.Bind(UI.EVT_LIST_ITEM_SELECTED, self._Adapter_Click)
            self._Adapter_Tree.Bind(UI.EVT_LIST_ITEM_ACTIVATED, self._Adapter_Click)
            self._Adapter_Tree.Bind(UI.EVT_KEY_UP, self._Adapter_Key)
            Sizer.Add(self._Adapter_Tree, 1, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 6)
            return True
        except Exception as E:
            self._Error(f'_Build_Left -> {E}')
            return False

    def _Build_Right(self):
        try:
            self._Right_Frame = _Network_Box(self._Body, self, 'Right', True)
            Sizer = UI.BoxSizer(UI.VERTICAL)
            self._Right_Frame.SetSizer(Sizer)
            self._Right_Content = WXSP.ScrolledPanel(self._Right_Frame, style=UI.BORDER_NONE)
            self._Right_Content.SetBackgroundColour(_Color(self._Panel_Background_2, '#ffffff'))
            Content_Sizer = UI.BoxSizer(UI.VERTICAL)
            self._Right_Content.SetSizer(Content_Sizer)
            self._Build_Info()
            self._Build_Form()
            self._Build_Address_List()
            self._Build_Log()
            self._Right_Content.SetupScrolling(scroll_x=False, scroll_y=True, rate_y=16)
            Sizer.Add(self._Right_Content, 1, UI.EXPAND)
            return True
        except Exception as E:
            self._Error(f'_Build_Right -> {E}')
            return False

    def _Build_Info(self):
        try:
            Parent = self._Right_Content if self._Right_Content is not None else self._Right_Frame
            Frame = _Network_Box(Parent, self, 'Panel', True)
            Grid = UI.FlexGridSizer(6, 2, 4, 8)
            Grid.AddGrowableCol(1, 1)
            Frame.SetSizer(Grid)
            self._Info_Frame = Frame
            self._Info_Row(Frame, 0, 'Name', self._Name_Variable)
            self._Info_Row(Frame, 1, 'Description', self._Description_Variable)
            self._Info_Row(Frame, 2, 'Status', self._Status_Text_Variable)
            self._Info_Row(Frame, 3, 'MAC', self._Mac_Variable)
            self._Info_Row(Frame, 4, 'Gateway', self._Gateway_Variable)
            self._Info_Row(Frame, 5, 'DNS', self._Dns_Variable)
            Parent.GetSizer().Add(Frame, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
            return True
        except Exception as E:
            self._Error(f'_Build_Info -> {E}')
            return False

    def _Build_Form(self):
        try:
            Parent = self._Right_Content if self._Right_Content is not None else self._Right_Frame
            Frame = _Network_Box(Parent, self, 'Panel', True)
            Grid = UI.GridBagSizer(6, 6)
            Frame.SetSizer(Grid)
            self._Form_Frame = Frame
            Label = self._Label(Frame, 'Static IPv4', self._Font_Size, 'bold', self._Foreground)
            Grid.Add(Label, pos=(0, 0), span=(1, 4), flag=UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP, border=8)
            self._Field(Frame, 1, 0, 'IP', self._Ip_Variable)
            self._Field(Frame, 1, 2, 'Prefix', self._Prefix_Variable, Width=70)
            self._Field(Frame, 2, 0, 'Mask', self._Mask_Variable)
            self._Field(Frame, 2, 2, 'Gateway', self._Static_Gateway_Variable)
            self._Field(Frame, 3, 0, 'DNS', self._Static_Dns_Variable)
            self._Button(Frame, 'Mask From Prefix', self._Mask_From_Form, 3, 2, Width=130)
            self._Button(Frame, 'Preview Static', self.Preview_Static, 4, 0, Width=112)
            self._Button(Frame, 'Set Static', self.Apply_Static, 4, 1, Width=112)
            self._Button(Frame, 'Set DHCP', self.Apply_DHCP, 4, 2, Width=112)
            self._Button(Frame, 'Refresh', self.Refresh, 4, 3, Width=112)
            Label_Add = self._Label(Frame, 'Additional IPv4', self._Font_Size, 'bold', self._Foreground)
            Grid.Add(Label_Add, pos=(5, 0), span=(1, 4), flag=UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP, border=8)
            self._Field(Frame, 6, 0, 'Add IP', self._Add_Ip_Variable)
            self._Field(Frame, 6, 2, 'Prefix', self._Add_Prefix_Variable, Width=70)
            self._Button(Frame, 'Preview Add', self.Preview_Add_Address, 7, 0, Width=112)
            self._Button(Frame, 'Add IP', self.Add_Address, 7, 1, Width=112)
            self._Button(Frame, 'Preview Remove', self.Preview_Remove_Address, 7, 2, Width=112)
            self._Button(Frame, 'Remove Selected', self.Remove_Address, 7, 3, Width=128)
            Parent.GetSizer().Add(Frame, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 8)
            return True
        except Exception as E:
            self._Error(f'_Build_Form -> {E}')
            return False

    def _Build_Address_List(self):
        try:
            Parent = self._Right_Content if self._Right_Content is not None else self._Right_Frame
            Frame = _Network_Box(Parent, self, 'Panel', True)
            Sizer = UI.BoxSizer(UI.VERTICAL)
            Frame.SetSizer(Sizer)
            Label = self._Label(Frame, 'Current IPv4 Addresses', self._Font_Size, 'bold', self._Foreground)
            Sizer.Add(Label, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
            self._Address_Tree = UI.ListCtrl(Frame, style=UI.LC_REPORT | UI.LC_SINGLE_SEL | UI.BORDER_SIMPLE, size=(-1, 118))
            self._Address_Tree.InsertColumn(0, 'IP', width=220)
            self._Address_Tree.InsertColumn(1, 'Prefix', width=70)
            self._Address_Tree.InsertColumn(2, 'Origin', width=140)
            self._Address_Tree.Bind(UI.EVT_LIST_ITEM_SELECTED, self._Address_Click)
            Sizer.Add(self._Address_Tree, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 8)
            Parent.GetSizer().Add(Frame, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 8)
            return True
        except Exception as E:
            self._Error(f'_Build_Address_List -> {E}')
            return False

    def _Build_Log(self):
        try:
            Parent = self._Right_Content if self._Right_Content is not None else self._Right_Frame
            Frame = _Network_Box(Parent, self, 'Panel', True)
            Sizer = UI.BoxSizer(UI.VERTICAL)
            Frame.SetSizer(Sizer)
            Label = self._Label(Frame, 'Command Preview / Log', self._Font_Size, 'bold', self._Foreground)
            Sizer.Add(Label, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
            self._Log_Text = UI.TextCtrl(Frame, style=UI.TE_MULTILINE | UI.TE_READONLY | UI.BORDER_SIMPLE, size=(-1, 170))
            self._Log_Text.SetFont(_Font(max(8, self._Font_Size), 'normal', 'Consolas'))
            Sizer.Add(self._Log_Text, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 8)
            Parent.GetSizer().Add(Frame, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 8)
            return True
        except Exception as E:
            self._Error(f'_Build_Log -> {E}')
            return False

    def _Build_Footer(self):
        try:
            self._Footer = _Network_Box(self._Body, self, 'Panel', True)
            Sizer = UI.BoxSizer(UI.HORIZONTAL)
            self._Footer.SetSizer(Sizer)
            Text = 'Dry Run previews commands only. Persistent Linux uses NetworkManager when available so added IPs survive reboot.'
            Label = self._Label(self._Footer, Text, self._Font_Size, 'normal', self._Muted_Foreground)
            Sizer.Add(Label, 1, UI.EXPAND | UI.ALL, 8)
            return True
        except Exception as E:
            self._Error(f'_Build_Footer -> {E}')
            return False

    def _Info_Row(self, Parent, Row, Title, Variable):
        try:
            Label = self._Label(Parent, str(Title), self._Font_Size, 'normal', self._Muted_Foreground)
            Label.SetMinSize((92, -1))
            Value = self._Label(Parent, '', self._Font_Size, 'normal', self._Foreground)
            self._Bind_Variable(Variable, Value, 'label')
            Parent.GetSizer().Add(Label, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
            Parent.GetSizer().Add(Value, 1, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
            return Value
        except Exception:
            return None

    def _Field(self, Parent, Row, Column, Label_Text, Variable, Width=150):
        try:
            Label = self._Label(Parent, str(Label_Text), self._Font_Size, 'normal', self._Muted_Foreground)
            Entry = UI.TextCtrl(Parent, value=str(Variable.get()), style=UI.BORDER_SIMPLE, size=(int(Width), 26))
            Entry.SetFont(_Font(self._Font_Size, 'normal', 'Segoe UI'))
            Entry.SetForegroundColour(_Color(self._Foreground, '#000000'))
            Entry.SetBackgroundColour(_Color(self._Panel_Background_2, '#ffffff'))
            Entry.Bind(UI.EVT_TEXT, lambda Event, Variable=Variable, Entry=Entry: Variable._Set_From_Widget(Entry.GetValue()))
            self._Bind_Variable(Variable, Entry, 'text')
            Parent.GetSizer().Add(Label, pos=(Row, Column), flag=UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, border=4)
            Parent.GetSizer().Add(Entry, pos=(Row, Column + 1), flag=UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, border=4)
            return Entry
        except Exception:
            return None

    def _Button(self, Parent, Text, Command, Row, Column, Width=82, Sizer=None):
        try:
            Button = _Network_Button(Parent, self, Text, Command, Width, 28)
            if Sizer is not None:
                Sizer.Add(Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 8)
            else:
                Parent.GetSizer().Add(Button, pos=(Row, Column), flag=UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, border=4)
            self._Button_List.append(Button)
            return Button
        except Exception:
            return None

    def _Label(self, Parent, Text='', Size=None, Weight='normal', Color=None):
        try:
            Label = UI.StaticText(Parent, label=str(Text))
            Label.SetForegroundColour(_Color(Color if Color is not None else self._Foreground, '#000000'))
            Label.SetFont(_Font(Size if Size is not None else self._Font_Size, Weight, 'Segoe UI'))
            try:
                Label.SetBackgroundColour(_Color(self._Panel_Background, '#ffffff'))
            except Exception:
                pass
            return Label
        except Exception:
            return None

    def _Bind_Variable(self, Variable, Widget, Kind):
        try:
            self._Variable_Widget.setdefault(Variable.Name, []).append((Widget, Kind))
            self._Variable_Changed(Variable.Name)
            return Widget
        except Exception:
            return Widget

    def _Variable_Changed(self, Name):
        try:
            for Widget, Kind in list(self._Variable_Widget.get(Name, [])):
                if Widget is None:
                    continue
                Value = getattr(self, '_' + str(Name) + '_Variable', None)
                if Value is None:
                    for Each in [self._Dry_Run_Variable, self._Persistent_Variable, self._Status_Variable, self._Busy_Variable, self._Name_Variable, self._Description_Variable, self._Status_Text_Variable, self._Mac_Variable, self._Gateway_Variable, self._Dns_Variable, self._Ip_Variable, self._Prefix_Variable, self._Mask_Variable, self._Static_Gateway_Variable, self._Static_Dns_Variable, self._Add_Ip_Variable, self._Add_Prefix_Variable, self._Remove_Ip_Variable]:
                        if getattr(Each, 'Name', None) == Name:
                            Value = Each
                            break
                Text = '' if Value is None else Value.get()
                if Kind == 'label':
                    Widget.SetLabel(str(Text))
                elif Kind == 'text':
                    if Widget.GetValue() != str(Text):
                        Widget.ChangeValue(str(Text))
                elif Kind == 'check':
                    Widget.SetValue(bool(Text))
            if self._Widget is not None:
                self._Widget.Layout()
            return True
        except Exception:
            return False

    def _Apply_Config(self):
        try:
            if self._Title_Label is not None:
                self._Title_Label.SetLabel(str(self._Title))
            for Object in [self._Widget, self._Body, self._Header, self._Left_Frame, self._Right_Frame, self._Right_Content, self._Footer]:
                try:
                    if Object is not None:
                        Background = self._Panel_Background_2 if Object in [self._Right_Frame, self._Right_Content] else self._Background if Object in [self._Widget, self._Body] else self._Panel_Background
                        Object.SetBackgroundColour(_Color(Background, '#ffffff'))
                        Object.Refresh(False)
                except Exception:
                    pass
            self._Style_Trees()
            self._Apply_Header_Options()
            self._Apply_Geometry()
            return True
        except Exception as E:
            self._Error(f'_Apply_Config -> {E}')
            return False

    def _Apply_Header_Options(self):
        try:
            if getattr(self, '_Dry_Check', None) is not None:
                self._Dry_Check.Show(bool(self._Show_Dry_Run))
            if getattr(self, '_Persistent_Check', None) is not None:
                self._Persistent_Check.Show(bool(self._Show_Apply_Mode))
            if self._Header is not None:
                self._Header.Layout()
            return True
        except Exception as E:
            self._Error(f'_Apply_Header_Options -> {E}')
            return False

    def _Style_Trees(self):
        try:
            for Tree in [self._Adapter_Tree, self._Address_Tree]:
                try:
                    if Tree is not None:
                        Tree.SetBackgroundColour(_Color(self._Panel_Background_2, '#ffffff'))
                        Tree.SetForegroundColour(_Color(self._Foreground, '#000000'))
                        Tree.SetFont(_Font(self._Font_Size, 'normal', 'Segoe UI'))
                        Tree.Refresh(False)
                except Exception:
                    pass
            if self._Log_Text is not None:
                self._Log_Text.SetBackgroundColour(_Color(self._Panel_Background_2, '#ffffff'))
                self._Log_Text.SetForegroundColour(_Color(self._Foreground, '#000000'))
            return True
        except Exception:
            return False

    def _Render_Adapters(self):
        try:
            if self._Adapter_Tree is None:
                return False
            self._Adapter_Tree.DeleteAllItems()
            self._Adapter_Map = {}
            self._Adapter_Row_Id = {}
            for Index, Adapter in enumerate(self._Adapter_List):
                Adapter_Id = Adapter.get('Id', 'adapter_' + str(Index))
                self._Adapter_Map[Adapter_Id] = Adapter
                First_Ip = self._First_Ip_Text(Adapter)
                Row = self._Adapter_Tree.InsertItem(Index, str(Adapter.get('Name', '')))
                self._Adapter_Tree.SetItem(Row, 1, str(Adapter.get('Status', '')))
                self._Adapter_Tree.SetItem(Row, 2, str(First_Ip))
                self._Adapter_Row_Id[Row] = Adapter_Id
            return True
        except Exception as E:
            self._Error(f'_Render_Adapters -> {E}')
            return False

    def _Adapter_Click(self, Event=None):
        try:
            if bool(getattr(self, '_Selecting', False)):
                return 'break'
            Index = -1
            if Event is not None and hasattr(Event, 'GetIndex'):
                Index = Event.GetIndex()
            if Index < 0 and self._Adapter_Tree is not None:
                Index = self._Adapter_Tree.GetNextItem(-1, UI.LIST_NEXT_ALL, UI.LIST_STATE_SELECTED)
            Adapter_Id = self._Adapter_Row_Id.get(Index, None)
            if Adapter_Id not in [None, False, '']:
                self._Select_Adapter(Adapter_Id)
            return 'break'
        except Exception as E:
            self._Error(f'_Adapter_Click -> {E}')
            return 'break'

    def _Adapter_Key(self, Event=None):
        try:
            Key = Event.GetKeyCode()
            if Key in [UI.WXK_RETURN, UI.WXK_NUMPAD_ENTER, UI.WXK_SPACE]:
                self._Adapter_Click(Event)
                return True
            Event.Skip()
            return True
        except Exception:
            return False

    def _Select_Adapter(self, Adapter_Id):
        try:
            if Adapter_Id not in self._Adapter_Map:
                return False
            self._Selected_Id = Adapter_Id
            self._Current_Adapter = self._Adapter_Map[Adapter_Id]
            try:
                self._Selecting = True
                for Row, Value in self._Adapter_Row_Id.items():
                    State = UI.LIST_STATE_SELECTED | UI.LIST_STATE_FOCUSED if Value == Adapter_Id else 0
                    self._Adapter_Tree.SetItemState(Row, State, UI.LIST_STATE_SELECTED | UI.LIST_STATE_FOCUSED)
                    if Value == Adapter_Id:
                        self._Adapter_Tree.EnsureVisible(Row)
                self._Selecting = False
            except Exception:
                self._Selecting = False
                pass
            self._Load_Form_From_Adapter()
            self._Render_Addresses()
            self._Status('Selected ' + str(self._Current_Adapter.get('Name', '')))
            self._Fire('select')
            return True
        except Exception as E:
            self._Error(f'_Select_Adapter -> {E}')
            return False

    def _Address_Click(self, Event=None):
        try:
            Index = -1
            if Event is not None and hasattr(Event, 'GetIndex'):
                Index = Event.GetIndex()
            if Index < 0 and self._Address_Tree is not None:
                Index = self._Address_Tree.GetNextItem(-1, UI.LIST_NEXT_ALL, UI.LIST_STATE_SELECTED)
            Info = self._Address_Row_Info.get(Index, None)
            if Info is None:
                return 'break'
            Ip = str(Info.get('Address', ''))
            Prefix = str(Info.get('Prefix', ''))
            self._Remove_Ip_Variable.set(Ip)
            if Ip not in [None, False, '']:
                self._Add_Ip_Variable.set(Ip)
            if Prefix not in [None, False, '']:
                self._Add_Prefix_Variable.set(Prefix)
            return 'break'
        except Exception:
            return 'break'

    def _Render_Addresses(self):
        try:
            if self._Address_Tree is None:
                return False
            self._Address_Tree.DeleteAllItems()
            self._Address_Row_Info = {}
            Adapter = self._Current_Adapter
            if Adapter is None:
                return False
            Row = 0
            for Address in Adapter.get('Addresses', []):
                if Address.get('Family') != 'IPv4':
                    continue
                Index = self._Address_Tree.InsertItem(Row, str(Address.get('Address', '')))
                self._Address_Tree.SetItem(Index, 1, str(Address.get('Prefix', '')))
                self._Address_Tree.SetItem(Index, 2, str(Address.get('Origin', '')))
                self._Address_Row_Info[Index] = Address
                Row += 1
            return True
        except Exception as E:
            self._Error(f'_Render_Addresses -> {E}')
            return False

    def _Load_Form_From_Adapter(self):
        try:
            Adapter = self._Current_Adapter
            if Adapter is None:
                self._Clear_Form()
                return False
            Address = self._Preferred_Address(Adapter)
            self._Name_Variable.set(Adapter.get('Name', ''))
            self._Description_Variable.set(Adapter.get('Description', ''))
            self._Status_Text_Variable.set(Adapter.get('Status', ''))
            self._Mac_Variable.set(Adapter.get('Mac', ''))
            self._Gateway_Variable.set(Adapter.get('Gateway', ''))
            self._Dns_Variable.set(', '.join(Adapter.get('Dns', [])))
            self._Ip_Variable.set(Address.get('Address', '') if Address else '')
            self._Prefix_Variable.set(str(Address.get('Prefix', 24)) if Address else '24')
            self._Mask_Variable.set(self._Prefix_To_Mask(self._Prefix_Variable.get()))
            self._Static_Gateway_Variable.set(Adapter.get('Gateway', ''))
            self._Static_Dns_Variable.set(', '.join(Adapter.get('Dns', [])))
            return True
        except Exception as E:
            self._Error(f'_Load_Form_From_Adapter -> {E}')
            return False

    def _Clear_Form(self):
        try:
            for Variable in [self._Name_Variable, self._Description_Variable, self._Status_Text_Variable, self._Mac_Variable, self._Gateway_Variable, self._Dns_Variable, self._Ip_Variable, self._Static_Gateway_Variable, self._Static_Dns_Variable, self._Add_Ip_Variable, self._Remove_Ip_Variable]:
                Variable.set('')
            self._Prefix_Variable.set('24')
            self._Mask_Variable.set('255.255.255.0')
            self._Add_Prefix_Variable.set('24')
            if self._Address_Tree is not None:
                self._Address_Tree.DeleteAllItems()
            return True
        except Exception:
            return False

    def _Load_Adapters(self):
        try:
            System = platform.system().lower()
            if System == 'windows':
                return self._Windows_Adapters()
            if System in ['linux']:
                return self._Linux_Adapters()
            self._Log('Unsupported OS for IP changes: ' + platform.system())
            return []
        except Exception as E:
            self._Error(f'_Load_Adapters -> {E}')
            return []

    def _Windows_Adapters(self):
        try:
            PowerShell = self._PowerShell()
            if PowerShell is None:
                self._Log('PowerShell was not found')
                return []
            Script = "$Data=[ordered]@{};$Data.Adapters=@(Get-NetAdapter | Select-Object Name,InterfaceDescription,Status,MacAddress,LinkSpeed,ifIndex,MediaType,HardwareInterface,Virtual);$Data.Addresses=@(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object InterfaceIndex,IPAddress,PrefixLength,PrefixOrigin,AddressState);$Data.Routes=@(Get-NetRoute -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | Sort-Object RouteMetric | Select-Object InterfaceIndex,NextHop,RouteMetric);$Data.Dns=@(Get-DnsClientServerAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object InterfaceIndex,ServerAddresses);$Data | ConvertTo-Json -Depth 8"
            Result = self._Run_Read([PowerShell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', Script])
            try:
                Payload = json.loads(Result.get('Output', '').strip() or '{}')
            except Exception:
                Payload = {}
            Addresses = self._Windows_Address_Map(self._As_List(Payload.get('Addresses', [])))
            Gateways = self._Windows_Gateway_Map(self._As_List(Payload.get('Routes', [])))
            Dns = self._Windows_Dns_Map(self._As_List(Payload.get('Dns', [])))
            Return = []
            for Index, Each in enumerate(self._As_List(Payload.get('Adapters', []))):
                if not self._Windows_Is_Ethernet(Each):
                    continue
                Interface_Index = Each.get('ifIndex', Each.get('InterfaceIndex', ''))
                Key = str(Interface_Index)
                Adapter = {'Id': 'win_' + str(Interface_Index if Interface_Index not in [None, False, ''] else Index), 'Name': str(Each.get('Name', '')), 'Description': str(Each.get('InterfaceDescription', '')), 'Status': str(Each.get('Status', '')), 'Mac': str(Each.get('MacAddress', '')), 'Index': Interface_Index, 'System': 'Windows', 'Connection': str(Each.get('Name', '')), 'Addresses': Addresses.get(Key, []), 'Gateway': Gateways.get(Key, ''), 'Dns': Dns.get(Key, [])}
                Return.append(Adapter)
            return Return
        except Exception as E:
            self._Error(f'_Windows_Adapters -> {E}')
            return []

    def _Windows_Address_Map(self, Data):
        try:
            Return = {}
            for Each in Data:
                Interface_Index = str(Each.get('InterfaceIndex', ''))
                Address = str(Each.get('IPAddress', ''))
                Prefix = Each.get('PrefixLength', '')
                if self._Valid_Ip(Address):
                    Return.setdefault(Interface_Index, []).append({'Family': 'IPv4', 'Address': Address, 'Prefix': Prefix, 'Origin': str(Each.get('PrefixOrigin', ''))})
            return Return
        except Exception:
            return {}

    def _Windows_Gateway_Map(self, Data):
        try:
            Return = {}
            for Each in Data:
                Interface_Index = str(Each.get('InterfaceIndex', ''))
                Next_Hop = str(Each.get('NextHop', ''))
                if Interface_Index not in Return and self._Valid_Ip(Next_Hop) and Next_Hop != '0.0.0.0':
                    Return[Interface_Index] = Next_Hop
            return Return
        except Exception:
            return {}

    def _Windows_Dns_Map(self, Data):
        try:
            Return = {}
            for Each in Data:
                Interface_Index = str(Each.get('InterfaceIndex', ''))
                Values = Each.get('ServerAddresses', [])
                if isinstance(Values, str):
                    Values = [Values]
                Return[Interface_Index] = [str(Value) for Value in Values if self._Valid_Ip(Value)]
            return Return
        except Exception:
            return {}

    def _Windows_Is_Ethernet(self, Adapter):
        try:
            Name = str(Adapter.get('Name', ''))
            Description = str(Adapter.get('InterfaceDescription', ''))
            Media = str(Adapter.get('MediaType', ''))
            Text = (Name + ' ' + Description + ' ' + Media).lower()
            Bad = ['wi-fi', 'wifi', 'wireless', 'wlan', 'bluetooth', 'loopback', 'tunnel', 'vpn', 'virtualbox', 'vmware', 'hyper-v', 'npcap', 'virtual']
            for Word in Bad:
                if Word in Text:
                    return False
            Hardware = Adapter.get('HardwareInterface', True)
            Virtual = Adapter.get('Virtual', False)
            if str(Hardware).lower() in ['false', '0', 'none']:
                return False
            if str(Virtual).lower() in ['true', '1']:
                return False
            if not self._Only_Ethernet:
                return True
            Good = ['ethernet', '802.3', 'gbe', 'lan']
            for Word in Good:
                if Word in Text:
                    return True
            return Name.lower().startswith('ethernet')
        except Exception:
            return False

    def _Windows_Addresses(self, Interface_Index):
        try:
            PowerShell = self._PowerShell()
            if PowerShell is None or Interface_Index in [None, False, '']:
                return []
            Script = "Get-NetIPAddress -InterfaceIndex " + str(Interface_Index) + " -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object IPAddress,PrefixLength,PrefixOrigin,AddressState | ConvertTo-Json -Depth 4"
            Result = self._Run_Read([PowerShell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', Script])
            Data = self._Json_List(Result.get('Output', ''))
            Return = []
            for Each in Data:
                Address = str(Each.get('IPAddress', ''))
                Prefix = Each.get('PrefixLength', '')
                if self._Valid_Ip(Address):
                    Return.append({'Family': 'IPv4', 'Address': Address, 'Prefix': Prefix, 'Origin': str(Each.get('PrefixOrigin', ''))})
            return Return
        except Exception:
            return []

    def _Windows_Gateway(self, Interface_Index):
        try:
            PowerShell = self._PowerShell()
            if PowerShell is None or Interface_Index in [None, False, '']:
                return ''
            Script = "Get-NetRoute -InterfaceIndex " + str(Interface_Index) + " -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | Select-Object -First 1 NextHop | ConvertTo-Json -Depth 3"
            Result = self._Run_Read([PowerShell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', Script])
            Data = self._Json_List(Result.get('Output', ''))
            if len(Data) > 0:
                return str(Data[0].get('NextHop', ''))
            return ''
        except Exception:
            return ''

    def _Windows_Dns(self, Interface_Index):
        try:
            PowerShell = self._PowerShell()
            if PowerShell is None or Interface_Index in [None, False, '']:
                return []
            Script = "Get-DnsClientServerAddress -InterfaceIndex " + str(Interface_Index) + " -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ServerAddresses | ConvertTo-Json -Depth 3"
            Result = self._Run_Read([PowerShell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', Script])
            Text = Result.get('Output', '').strip()
            if Text in ['', 'null']:
                return []
            Data = json.loads(Text)
            if isinstance(Data, list):
                return [str(Each) for Each in Data]
            return [str(Data)]
        except Exception:
            return []

    def _Linux_Adapters(self):
        try:
            if not self._Command_Available('ip'):
                self._Log('Linux ip command was not found')
                return []
            Result = self._Run_Read(['ip', '-j', 'address', 'show'])
            Data = self._Json_List(Result.get('Output', ''))
            Connection_Map = self._Linux_Connection_Map()
            Gateway_Map = self._Linux_Gateway_Map()
            Dns_Map = self._Linux_Dns_Map()
            Return = []
            for Index, Each in enumerate(Data):
                Name = str(Each.get('ifname', ''))
                if not self._Linux_Is_Ethernet(Name, Each):
                    continue
                Adapter = {'Id': 'linux_' + Name, 'Name': Name, 'Description': Name, 'Status': str(Each.get('operstate', '')), 'Mac': str(Each.get('address', '')), 'Index': Each.get('ifindex', Index), 'System': 'Linux', 'Connection': Connection_Map.get(Name, ''), 'Addresses': self._Linux_Addresses(Each), 'Gateway': Gateway_Map.get(Name, ''), 'Dns': Dns_Map.get(Name, Dns_Map.get('', []))}
                Return.append(Adapter)
            return Return
        except Exception as E:
            self._Error(f'_Linux_Adapters -> {E}')
            return []

    def _Linux_Is_Ethernet(self, Name, Data):
        try:
            Text = str(Name).lower()
            Bad_Start = ['lo', 'wl', 'wlan', 'wlp', 'wifi', 'docker', 'veth', 'br-', 'virbr', 'vmnet', 'tun', 'tap', 'zt', 'tailscale']
            for Word in Bad_Start:
                if Text.startswith(Word):
                    return False
            Bad_In = ['wireless', 'wifi', 'bluetooth', 'virtual', 'vpn']
            Whole = (Text + ' ' + str(Data)).lower()
            for Word in Bad_In:
                if Word in Whole:
                    return False
            Link_Type = str(Data.get('link_type', '')).lower()
            if Link_Type not in ['', 'ether']:
                return False
            if not self._Only_Ethernet:
                return True
            Good_Start = ['eth', 'en', 'eno', 'ens', 'enp', 'enx']
            for Word in Good_Start:
                if Text.startswith(Word):
                    return True
            return Link_Type == 'ether'
        except Exception:
            return False

    def _Linux_Addresses(self, Data):
        try:
            Return = []
            for Each in Data.get('addr_info', []):
                if str(Each.get('family', '')) != 'inet':
                    continue
                Address = str(Each.get('local', ''))
                Prefix = Each.get('prefixlen', '')
                if self._Valid_Ip(Address):
                    Return.append({'Family': 'IPv4', 'Address': Address, 'Prefix': Prefix, 'Origin': str(Each.get('scope', ''))})
            return Return
        except Exception:
            return []

    def _Linux_Connection_Map(self):
        try:
            if not self._Command_Available('nmcli'):
                return {}
            Result = self._Run_Read(['nmcli', '-t', '-f', 'NAME,DEVICE,TYPE', 'con', 'show', '--active'])
            Return = {}
            for Line in Result.get('Output', '').splitlines():
                Parts = self._Nmcli_Split(Line)
                if len(Parts) >= 3 and Parts[2] == 'ethernet':
                    Return[Parts[1]] = Parts[0]
            return Return
        except Exception:
            return {}

    def _Linux_Gateway_Map(self):
        try:
            Return = {}
            Result = self._Run_Read(['ip', 'route', 'show', 'default'])
            for Line in Result.get('Output', '').splitlines():
                Parts = Line.split()
                if 'dev' in Parts and 'via' in Parts:
                    Dev_Index = Parts.index('dev')
                    Via_Index = Parts.index('via')
                    if Dev_Index + 1 < len(Parts) and Via_Index + 1 < len(Parts):
                        Return.setdefault(Parts[Dev_Index + 1], Parts[Via_Index + 1])
            return Return
        except Exception:
            return {}

    def _Linux_Dns_Map(self):
        try:
            Return = {}
            if self._Command_Available('resolvectl'):
                Result = self._Run_Read(['resolvectl', 'dns'])
                for Line in Result.get('Output', '').splitlines():
                    Text = Line.strip()
                    if ':' not in Text:
                        continue
                    Left, Right = Text.split(':', 1)
                    Name = ''
                    if '(' in Left and ')' in Left:
                        Name = Left.split('(', 1)[1].split(')', 1)[0].strip()
                    Values = [Value for Value in Right.strip().split() if self._Valid_Ip(Value)]
                    if len(Values) > 0:
                        Return[Name] = Values
                if len(Return) > 0:
                    return Return
            Values = []
            try:
                with open('/etc/resolv.conf', 'r', encoding='utf-8', errors='ignore') as File:
                    for Line in File:
                        Parts = Line.strip().split()
                        if len(Parts) == 2 and Parts[0] == 'nameserver' and self._Valid_Ip(Parts[1]):
                            Values.append(Parts[1])
            except Exception:
                pass
            Return[''] = Values
            return Return
        except Exception:
            return {}

    def _Linux_Gateway(self, Name):
        try:
            Result = self._Run_Read(['ip', 'route', 'show', 'default', 'dev', str(Name)])
            for Line in Result.get('Output', '').splitlines():
                Parts = Line.split()
                if 'via' in Parts:
                    Index = Parts.index('via')
                    if Index + 1 < len(Parts):
                        return Parts[Index + 1]
            return ''
        except Exception:
            return ''

    def _Linux_Dns(self, Name):
        try:
            if self._Command_Available('resolvectl'):
                Result = self._Run_Read(['resolvectl', 'dns', str(Name)])
                Text = Result.get('Output', '')
                if ':' in Text:
                    Values = Text.split(':', 1)[1].strip().split()
                    return [Value for Value in Values if self._Valid_Ip(Value)]
            Return = []
            try:
                with open('/etc/resolv.conf', 'r', encoding='utf-8', errors='ignore') as File:
                    for Line in File:
                        Parts = Line.strip().split()
                        if len(Parts) == 2 and Parts[0] == 'nameserver' and self._Valid_Ip(Parts[1]):
                            Return.append(Parts[1])
            except Exception:
                pass
            return Return
        except Exception:
            return []

    def _Build_Static_Commands(self):
        try:
            Adapter = self._Require_Adapter()
            Ip = self._Require_Ip(self._Ip_Variable.get(), 'IP')
            Prefix = self._Require_Prefix(self._Prefix_Variable.get(), self._Mask_Variable.get())
            Mask = self._Prefix_To_Mask(Prefix)
            Gateway = self._Clean_Optional_Ip(self._Static_Gateway_Variable.get(), 'Gateway')
            Dns = self._Clean_Dns(self._Static_Dns_Variable.get())
            if Adapter.get('System') == 'Windows':
                return self._Windows_Static_Commands(Adapter, Ip, Mask, Gateway, Dns)
            return self._Linux_Static_Commands(Adapter, Ip, Prefix, Gateway, Dns)
        except Exception as E:
            self._Error(f'_Build_Static_Commands -> {E}')
            return []

    def _Build_DHCP_Commands(self):
        try:
            Adapter = self._Require_Adapter()
            if Adapter.get('System') == 'Windows':
                Name = Adapter.get('Name', '')
                return [{'Command': ['netsh', 'interface', 'ipv4', 'set', 'address', 'name=' + Name, 'source=dhcp']}, {'Command': ['netsh', 'interface', 'ipv4', 'set', 'dnsservers', 'name=' + Name, 'source=dhcp']}]
            return self._Linux_DHCP_Commands(Adapter)
        except Exception as E:
            self._Error(f'_Build_DHCP_Commands -> {E}')
            return []

    def _Build_Add_Address_Commands(self):
        try:
            Adapter = self._Require_Adapter()
            Ip = self._Require_Ip(self._Add_Ip_Variable.get(), 'Add IP')
            Prefix = self._Require_Prefix(self._Add_Prefix_Variable.get(), False)
            Mask = self._Prefix_To_Mask(Prefix)
            if Adapter.get('System') == 'Windows':
                return [{'Command': ['netsh', 'interface', 'ipv4', 'add', 'address', 'name=' + Adapter.get('Name', ''), Ip, Mask]}]
            return self._Linux_Add_Address_Commands(Adapter, Ip, Prefix)
        except Exception as E:
            self._Error(f'_Build_Add_Address_Commands -> {E}')
            return []

    def _Build_Remove_Address_Commands(self):
        try:
            Adapter = self._Require_Adapter()
            Ip = self._Require_Ip(self._Remove_Ip_Variable.get() or self._Add_Ip_Variable.get(), 'Remove IP')
            Prefix = self._Require_Prefix(self._Add_Prefix_Variable.get(), False)
            if Adapter.get('System') == 'Windows':
                return [{'Command': ['netsh', 'interface', 'ipv4', 'delete', 'address', 'name=' + Adapter.get('Name', ''), 'addr=' + Ip]}]
            return self._Linux_Remove_Address_Commands(Adapter, Ip, Prefix)
        except Exception as E:
            self._Error(f'_Build_Remove_Address_Commands -> {E}')
            return []

    def _Windows_Static_Commands(self, Adapter, Ip, Mask, Gateway, Dns):
        Interface = "name=" + Adapter["Name"]
        def _Change(Action, Field, *Values):
            return {"Command":["netsh", "interface", "ipv4", Action, Field, Interface, *Values]}
        Plan = [_Change("set", "address", "static", Ip, Mask, Gateway or "none")]
        for Position, Server in enumerate(Dns, 1):
            if Position == 1:
                Plan.append(_Change("set", "dnsservers", "static", Server, "primary"))
            else:
                Plan.append(_Change("add", "dnsservers", "address=" + Server, f"index={Position}"))
        return Plan

    def _Linux_Plan(self, Adapter, Action, Address="", Gateway="", Servers=()):
        Device = Adapter["Name"]
        Profile = Adapter.get("Connection")
        if Profile and self._Persistent() and self._Command_Available("nmcli"):
            if Action == "auto":
                Fields = ["ipv4.method","auto","ipv4.addresses","","ipv4.gateway","","ipv4.dns",""]
            elif Action == "manual":
                Fields = ["ipv4.addresses",Address,"ipv4.method","manual"]
                if Gateway:
                    Fields.extend(("ipv4.gateway", Gateway))
                if Servers:
                    Fields.extend(("ipv4.dns", " ".join(Servers)))
            else:
                Fields = [("+" if Action == "add" else "-") + "ipv4.addresses", Address]
            return [{"Command":["nmcli","con","mod",Profile,*Fields]}, {"Command":["nmcli","con","up",Profile]}]
        if Action == "auto":
            if not self._Command_Available("dhclient"):
                raise RuntimeError("No DHCP client available")
            Steps = [["dhclient","-r",Device], ["dhclient",Device]]
        elif Action == "manual":
            Steps = [["ip","addr","flush","dev",Device,"scope","global"], ["ip","addr","add",Address,"dev",Device]]
            if Gateway:
                Steps.append(["ip","route","replace","default","via",Gateway,"dev",Device])
        else:
            Steps = [["ip","addr",Action,Address,"dev",Device]]
        return [{"Command":Arguments} for Arguments in Steps]

    def _Linux_Static_Commands(self, Adapter, Ip, Prefix, Gateway, Dns):
        return self._Linux_Plan(Adapter, "manual", f"{Ip}/{Prefix}", Gateway, Dns)

    def _Linux_DHCP_Commands(self, Adapter):
        return self._Linux_Plan(Adapter, "auto")

    def _Linux_Add_Address_Commands(self, Adapter, Ip, Prefix):
        return self._Linux_Plan(Adapter, "add", f"{Ip}/{Prefix}")

    def _Linux_Remove_Address_Commands(self, Adapter, Ip, Prefix):
        return self._Linux_Plan(Adapter, "del", f"{Ip}/{Prefix}")

    def _Preview_Commands(self, Title, Commands):
        try:
            self._Log('')
            self._Log('[' + str(Title) + ']')
            if len(Commands) <= 0:
                self._Log('No commands generated')
                return False
            for Item in Commands:
                self._Log(self._Command_Text(Item.get('Command', [])))
            return True
        except Exception:
            return False

    def _Apply_Commands(self, Title, Commands):
        try:
            if not self._Allow_Apply:
                self._Log('Apply is disabled')
                return False
            if len(Commands) <= 0:
                self._Log('No commands generated')
                return False
            Dry_Run = bool(self._Dry_Run)
            if Dry_Run:
                Results = []
                self._Log('')
                self._Log('[Dry Run ' + str(Title) + ']')
                self._Log('Dry Run is ON. Commands were not executed.')
                for Item in Commands:
                    Command = Item.get('Command', [])
                    self._Log('$ ' + self._Command_Text(Command))
                    Results.append({'Command': Command, 'Return_Code': 0, 'Output': '', 'Error': '', 'Dry_Run': True})
                self._Fire('apply', Title=Title, Commands=Commands, Results=Results, Success=True, Dry_Run=True)
                self._Status('Previewed ' + str(Title))
                return True
            if _Base == "WB" and not self._GUI._Network_Control:
                raise PermissionError("Network changes disabled")
            if bool(self._Threaded):
                def Work():
                    return self._Execute_Commands(Commands)
                def Done(Result):
                    self._Apply_Done(Title, Commands, Result, Dry_Run)
                return self._Run_Thread('Applying ' + str(Title) + '...', Work, Done)
            self._Busy_Start('Applying ' + str(Title) + '...')
            Result = self._Execute_Commands(Commands)
            self._Apply_Done(Title, Commands, Result, Dry_Run)
            self._Busy_End()
            return Result.get('Success', False)
        except Exception as E:
            self._Error(f'_Apply_Commands -> {E}')
            self._Busy_End()
            return False

    def _Execute_Commands(self, Commands):
        Results = []
        for Step in Commands:
            Outcome = self._Run_Write(Step["Command"])
            Results.append(Outcome)
            if Outcome["Return_Code"]:
                return {"Success":False, "Results":Results}
        return {"Success":bool(Results), "Results":Results}

    def _Apply_Done(self, Title, Commands, Result, Dry_Run=False):
        try:
            Results = Result.get('Results', []) if isinstance(Result, dict) else []
            Success = bool(Result.get('Success', False)) if isinstance(Result, dict) else False
            self._Log('')
            self._Log('[Apply ' + str(Title) + ']')
            for Each in Results:
                Command = Each.get('Command', [])
                self._Log('$ ' + self._Command_Text(Command))
                if Each.get('Output', '') not in ['', None]:
                    self._Log(Each.get('Output', '').strip())
                if Each.get('Error', '') not in ['', None]:
                    self._Log(Each.get('Error', '').strip())
                self._Fire('command', Command=Command, Result=Each)
            self._Fire('apply', Title=Title, Commands=Commands, Results=Results, Success=Success, Dry_Run=Dry_Run)
            if Success:
                self._Update_Cache_After_Apply(Title)
                if bool(self._Refresh_After_Apply):
                    self.Refresh()
            self._Status(('Applied ' if Success else 'Failed ') + str(Title))
            return Success
        except Exception as E:
            self._Error(f'_Apply_Done -> {E}')
            return False

    def _Update_Cache_After_Apply(self, Title):
        try:
            Adapter = self._Current_Adapter
            if Adapter is None:
                return False
            Text = str(Title).lower()
            if Text == 'add ipv4':
                Ip = self._Require_Ip(self._Add_Ip_Variable.get(), 'Add IP')
                Prefix = self._Require_Prefix(self._Add_Prefix_Variable.get(), False)
                Exists = False
                for Address in Adapter.get('Addresses', []):
                    if str(Address.get('Address', '')) == Ip:
                        Address['Prefix'] = Prefix
                        Exists = True
                if not Exists:
                    Adapter.setdefault('Addresses', []).append({'Family': 'IPv4', 'Address': Ip, 'Prefix': Prefix, 'Origin': 'Manual'})
                self._Remove_Ip_Variable.set(Ip)
            elif Text == 'remove ipv4':
                Ip = self._Require_Ip(self._Remove_Ip_Variable.get() or self._Add_Ip_Variable.get(), 'Remove IP')
                Adapter['Addresses'] = [Address for Address in Adapter.get('Addresses', []) if str(Address.get('Address', '')) != Ip]
                self._Remove_Ip_Variable.set('')
            elif Text == 'static ipv4':
                Ip = self._Require_Ip(self._Ip_Variable.get(), 'IP')
                Prefix = self._Require_Prefix(self._Prefix_Variable.get(), self._Mask_Variable.get())
                Adapter['Addresses'] = [{'Family': 'IPv4', 'Address': Ip, 'Prefix': Prefix, 'Origin': 'Manual'}]
                Adapter['Gateway'] = self._Static_Gateway_Variable.get()
                Adapter['Dns'] = self._Clean_Dns(self._Static_Dns_Variable.get())
            elif Text == 'dhcp':
                Adapter['Gateway'] = ''
                Adapter['Dns'] = []
            if self._Selected_Id in self._Adapter_Map:
                self._Adapter_Map[self._Selected_Id] = Adapter
            self._Render_Addresses()
            self._Load_Form_From_Adapter()
            self._Update_Selected_Adapter_Row()
            return True
        except Exception:
            return False

    def _Update_Selected_Adapter_Row(self):
        try:
            if self._Adapter_Tree is None or self._Current_Adapter is None or self._Selected_Id in [None, False, '']:
                return False
            for Row, Adapter_Id in self._Adapter_Row_Id.items():
                if Adapter_Id == self._Selected_Id:
                    self._Adapter_Tree.SetItem(Row, 0, str(self._Current_Adapter.get('Name', '')))
                    self._Adapter_Tree.SetItem(Row, 1, str(self._Current_Adapter.get('Status', '')))
                    self._Adapter_Tree.SetItem(Row, 2, str(self._First_Ip_Text(self._Current_Adapter)))
                    return True
            return False
        except Exception:
            return False

    def _Run_Read(self, Command):
        try:
            self._Pump_UI()
            Result = subprocess.run(Command, capture_output=True, text=True, timeout=self._Int(self._Command_Timeout, 15))
            self._Pump_UI()
            return {'Command': Command, 'Return_Code': int(Result.returncode), 'Output': Result.stdout or '', 'Error': Result.stderr or ''}
        except Exception as E:
            return {'Command': Command, 'Return_Code': 1, 'Output': '', 'Error': str(E)}

    def _Run_Write(self, Command):
        # Recheck mutable permissions on the worker before each write. Notify only on the UI thread.
        if not self._Allow_Apply or self._Dry_Run or (_Base == "WB" and not self._GUI._Network_Control):
            raise PermissionError("Network changes disabled")
        if not isinstance(Command, list) or not Command or Command[0] not in ("netsh","ip","nmcli","dhclient"):
            raise ValueError("Invalid network plan")
        return self._Run_Read(Command)

    def _Require_Adapter(self):
        if self._Current_Adapter is None:
            raise RuntimeError('No adapter selected')
        return self._Current_Adapter

    def _Require_Ip(self, Value, Name):
        Text = str(Value).strip()
        try:
            Ip = ipaddress.ip_address(Text)
            if Ip.version != 4:
                raise RuntimeError(str(Name) + ' must be IPv4')
            return str(Ip)
        except Exception:
            raise RuntimeError(str(Name) + ' is not a valid IPv4 address') from None

    def _Clean_Optional_Ip(self, Value, Name):
        Text = str(Value).strip()
        if Text in ['', 'None', 'none', 'False', 'false']:
            return ''
        return self._Require_Ip(Text, Name)

    def _Require_Prefix(self, Prefix, Mask=False):
        try:
            Text = str(Prefix).strip()
            if Text in ['', 'None', 'none'] and Mask not in [False, None, '']:
                return self._Mask_To_Prefix(Mask)
            Prefix_Value = int(float(Text))
            if Prefix_Value < 0 or Prefix_Value > 32:
                raise RuntimeError('Prefix must be between 0 and 32')
            return Prefix_Value
        except Exception:
            raise RuntimeError('Prefix is not valid') from None

    def _Clean_Dns(self, Value):
        try:
            Text = str(Value).replace(';', ',')
            Return = []
            for Each in Text.split(','):
                Each = Each.strip()
                if Each in ['', 'None', 'none']:
                    continue
                Return.append(self._Require_Ip(Each, 'DNS'))
            return Return
        except Exception as E:
            raise RuntimeError(str(E)) from None

    def _Valid_Ip(self, Value):
        try:
            Ip = ipaddress.ip_address(str(Value).strip())
            return Ip.version == 4
        except Exception:
            return False

    def _Prefix_To_Mask(self, Prefix):
        try:
            Prefix_Value = int(float(Prefix))
            Network_Value = ipaddress.IPv4Network('0.0.0.0/' + str(Prefix_Value))
            return str(Network_Value.netmask)
        except Exception:
            return '255.255.255.0'

    def _Mask_To_Prefix(self, Mask):
        try:
            Network_Value = ipaddress.IPv4Network('0.0.0.0/' + str(Mask).strip())
            return int(Network_Value.prefixlen)
        except Exception:
            raise RuntimeError('Mask is not valid') from None

    def _Mask_From_Form(self):
        try:
            Prefix = self._Require_Prefix(self._Prefix_Variable.get(), False)
            self._Mask_Variable.set(self._Prefix_To_Mask(Prefix))
            return True
        except Exception as E:
            self._Error(f'_Mask_From_Form -> {E}')
            return False

    def _Dry_Run_Changed(self):
        try:
            self._Dry_Run = bool(self._Dry_Run_Variable.get())
            self._Status('Dry Run ' + ('ON' if self._Dry_Run else 'OFF'))
            return True
        except Exception:
            return False

    def _Persistent_Changed(self):
        try:
            self._Apply_Mode = 'Persistent' if bool(self._Persistent_Variable.get()) else 'Runtime'
            self._Status('Apply mode ' + str(self._Apply_Mode))
            return True
        except Exception:
            return False

    def _Persistent(self):
        try:
            return str(self._Apply_Mode).strip().lower() == 'persistent'
        except Exception:
            return True

    def _First_Ip_Text(self, Adapter):
        try:
            Address = self._Preferred_Address(Adapter)
            if Address:
                return str(Address.get('Address', '')) + '/' + str(Address.get('Prefix', ''))
            return ''
        except Exception:
            return ''

    def _Preferred_Address(self, Adapter):
        try:
            for Address in Adapter.get('Addresses', []):
                Ip = str(Address.get('Address', ''))
                if Address.get('Family') == 'IPv4' and not Ip.startswith('169.254.'):
                    return Address
            for Address in Adapter.get('Addresses', []):
                if Address.get('Family') == 'IPv4':
                    return Address
            return None
        except Exception:
            return None

    def _PowerShell(self):
        try:
            if self._PowerShell_Path not in [False]:
                return self._PowerShell_Path
            for Name in ['powershell', 'pwsh']:
                Path = shutil.which(Name)
                if Path not in [None, False, '']:
                    self._PowerShell_Path = Path
                    return Path
            self._PowerShell_Path = None
            return None
        except Exception:
            return None

    def _Command_Available(self, Name):
        try:
            Key = str(Name)
            if Key not in self._Command_Cache:
                self._Command_Cache[Key] = shutil.which(Key) not in [None, False, '']
            return self._Command_Cache.get(Key, False)
        except Exception:
            return False

    def _As_List(self, Value):
        try:
            if Value in [None, False, '']:
                return []
            if isinstance(Value, list):
                return Value
            return [Value]
        except Exception:
            return []

    def _Json_List(self, Text):
        try:
            Clean = str(Text).strip()
            if Clean in ['', 'null']:
                return []
            Data = json.loads(Clean)
            if isinstance(Data, list):
                return Data
            if isinstance(Data, dict):
                return [Data]
            return []
        except Exception:
            return []

    def _Nmcli_Split(self, Line):
        try:
            Parts = []
            Current = ''
            Escape = False
            for Character in str(Line):
                if Escape:
                    Current += Character
                    Escape = False
                elif Character == '\\':
                    Escape = True
                elif Character == ':':
                    Parts.append(Current)
                    Current = ''
                else:
                    Current += Character
            Parts.append(Current)
            return Parts
        except Exception:
            return str(Line).split(':')

    def _Command_Text(self, Command):
        try:
            Parts = []
            for Each in Command:
                Text = str(Each)
                if Text == '':
                    Parts.append('""')
                elif any(Character in Text for Character in [' ', '\t', '"']):
                    Parts.append('"' + Text.replace('"', '\\"') + '"')
                else:
                    Parts.append(Text)
            return ' '.join(Parts)
        except Exception:
            return str(Command)

    def _Pump_UI(self):
        try:
            if threading.current_thread() is not self._Main_Thread:
                return False
            App = UI.App.Get()
            if App is not None and App.IsMainLoopRunning():
                App.Yield(True)
            return True
        except Exception:
            return False

    def _Run_Thread(self, Text, Work, Done):
        try:
            if self._Worker_Busy:
                self._Status('Busy. Finish current network operation first.')
                return False
            self._Worker_Busy = True
            self._Busy_Start(Text)
            # Discard a late completion after Delete, including a subsequent Create.
            Box = {'Result': None, 'Error': None, 'Widget': self._Widget}
            def Target():
                try:
                    Box['Result'] = Work()
                except Exception as Error:
                    Box['Error'] = Error
                UI.CallAfter(self._Thread_Done, Box, Done)
            self._Worker_Thread = threading.Thread(target=contextvars.copy_context().run, args=(Target,), daemon=True)
            self._Worker_Thread.start()
            return True
        except Exception as E:
            self._Worker_Busy = False
            self._Busy_End()
            self._Error(f'_Run_Thread -> {E}')
            return False

    def _Thread_Done(self, Box, Done):
        if self._Widget is None or Box.get('Widget', self._Widget) is not self._Widget:
            return False
        try:
            self._Worker_Busy = False
            self._Flush_Pending_Log()
            if Box.get('Error', None) is not None:
                raise Box.get('Error')
            Done(Box.get('Result', None))
            self._Busy_End()
            return True
        except Exception as E:
            self._Worker_Busy = False
            self._Busy_End()
            self._Error(f'_Poll_Thread -> {E}')
            return False

    def _Poll_Thread(self, Box, Done):
        try:
            return self._Thread_Done(Box, Done)
        except Exception:
            return False

    def _Busy_Start(self, Text='Working...'):
        try:
            self._Busy_Count += 1
            self._Busy_Variable.set(str(Text))
            self._Status(str(Text))
            self._Set_Busy_Widgets(True)
            if self._Busy_Bar is not None:
                self._Busy_Bar.Show(True)
                self._Busy_Position = 0
                self._Busy_Animate()
            self._Pump_UI()
            return True
        except Exception:
            return False

    def _Busy_End(self):
        try:
            self._Busy_Count = max(0, self._Busy_Count - 1)
            if self._Busy_Count > 0:
                return True
            self._Busy_Variable.set('')
            if self._Busy_Timer is not None:
                try:
                    self._Busy_Timer.Stop()
                except Exception:
                    pass
            self._Busy_Timer = None
            if self._Busy_Bar is not None:
                self._Busy_Bar.SetValue(0)
                self._Busy_Bar.Show(False)
            self._Set_Busy_Widgets(False)
            if self._Header is not None:
                self._Header.Layout()
            self._Pump_UI()
            return True
        except Exception:
            return False

    def _Set_Busy_Widgets(self, Busy):
        try:
            if not bool(self._Disable_While_Busy):
                return True
            for Button in list(self._Button_List):
                try:
                    if Button is not None:
                        Button.Enable(not Busy)
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def _Busy_Animate(self):
        try:
            if self._Busy_Count <= 0 or self._Busy_Bar is None:
                return False
            self._Busy_Position = (self._Busy_Position + max(1, self._Int(self._Busy_Bar_Step, 14))) % 100
            self._Busy_Bar.SetValue(self._Busy_Position)
            if self._Header is not None:
                self._Header.Layout()
            self._Busy_Timer = UI.CallLater(max(15, self._Int(self._Busy_Poll_MS, 35)), self._Busy_Animate)
            return True
        except Exception:
            return False

    def _Flush_Pending_Log(self):
        try:
            Pending = list(self._Pending_Log)
            self._Pending_Log = []
            for Each in Pending:
                self._Log(Each)
            return True
        except Exception:
            return False

    def _Status(self, Text):
        try:
            self._Status_Variable.set(str(Text))
            return True
        except Exception:
            return False

    def _Log(self, Text):
        try:
            if threading.current_thread() is not self._Main_Thread:
                self._Pending_Log.append(str(Text))
                return True
            if self._Log_Text is None:
                return False
            self._Log_Text.AppendText(str(Text) + '\n')
            try:
                self._Log_Text.ShowPosition(self._Log_Text.GetLastPosition())
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _Fire(self, Name, Title=None, Commands=None, Results=None, Success=None, Dry_Run=None, Command=None, Result=None):
        try:
            Event = SimpleNamespace(sender=self, network=self, name=Name, Adapter=self.Get(), Adapters=self.Adapters(), Title=Title, Commands=Commands or [], Results=Results or [], Success=Success, Dry_Run=Dry_Run, Command=Command, Result=Result)
            Callback = False
            if Name == 'select':
                Callback = self._On_Select
            elif Name == 'refresh':
                Callback = self._On_Refresh
            elif Name == 'apply':
                Callback = self._On_Apply
            elif Name == 'command':
                Callback = self._On_Command
            if Callback:
                Callback(Event)
            if Name not in ['command'] and self._On_Change:
                self._On_Change(Event)
            return Event
        except Exception as E:
            self._Error(f'_Fire -> {E}')
            return False

    def _Error(self, Text=''):
        try:
            Message = str(Text)
            if threading.current_thread() is not self._Main_Thread:
                self._Pending_Log.append('Error: ' + Message)
                return False
            if self._Log_Text is not None:
                self._Log('Error: ' + Message)
            if self._On_Error:
                self._On_Error(SimpleNamespace(sender=self, network=self, error=Message))
                return False
            if self._GUI is not None:
                self._GUI.Error(f'{self._Type} -> {Message}')
            return False
        except Exception:
            return False

    def _Sync_Name(self):
        try:
            if self._Name != self._Last_Name:
                if self._Last_Name and self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                    del self._Main.__dict__[self._Last_Name]
                if self._Name and self._Main:
                    self._Main.__dict__[self._Name] = self
                self._Last_Name = self._Name
            return True
        except Exception:
            return False

    def _Get_Parent(self):
        try:
            if self._Main not in [False, None, '']:
                if hasattr(self._Main, 'Body') and callable(self._Main.Body):
                    Parent = self._Main.Body()
                    if Parent is not None:
                        return Parent
                if hasattr(self._Main, 'Widget') and callable(self._Main.Widget):
                    Parent = self._Main.Widget()
                    if Parent is not None:
                        return Parent
                if isinstance(self._Main, UI.Window):
                    return self._Main
                if hasattr(self._Main, '_Widget') and self._Main._Widget is not None:
                    return self._Main._Widget
            if self._GUI is not None:
                if not getattr(self._GUI, '_Created', False):
                    self._GUI.Create()
                return self._GUI.Body()
            return None
        except Exception:
            return None

    def _Apply_Geometry(self):
        try:
            if self._Widget is None:
                return False
            if not bool(self._Display):
                self._Widget.Show(False)
                return True
            Box = self._Current_Box()
            self._Widget.SetPosition((Box['Left'], Box['Top']))
            self._Widget.SetSize((Box['Width'], Box['Height']))
            self._Widget.Show(True)
            self._Widget.Raise()
            try:
                self._Widget.Layout()
                Parent = self._Widget.GetParent()
                if Parent is not None:
                    Parent.Layout()
            except Exception:
                pass
            return True
        except Exception as E:
            self._Error(f'_Apply_Geometry -> {E}')
            return False

    def _Current_Box(self):
        try:
            Parent = self._Get_Parent()
            Size = Parent.GetClientSize()
            Width = _Pixel(self._Width, Size.width, 980)
            Height = _Pixel(self._Height, Size.height, 620)
            Left = _Pixel(self._Left, Size.width, 80)
            Top = _Pixel(self._Top, Size.height, 60)
            if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
                Left = Size.width - _Pixel(self._Right, Size.width, 0) - Width
            if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
                Top = Size.height - _Pixel(self._Bottom, Size.height, 0) - Height
            if self._Width in [None, False, ''] and self._Left not in [None, False, ''] and self._Right not in [None, False, '']:
                Width = max(1, Size.width - Left - _Pixel(self._Right, Size.width, 0))
            if self._Height in [None, False, ''] and self._Top not in [None, False, ''] and self._Bottom not in [None, False, '']:
                Height = max(1, Size.height - Top - _Pixel(self._Bottom, Size.height, 0))
            return {'Left': int(Left), 'Top': int(Top), 'Width': max(1, int(Width)), 'Height': max(1, int(Height))}
        except Exception:
            return {'Left': 0, 'Top': 0, 'Width': 980, 'Height': 620}

    def _Place_Value(self, Value):
        try:
            if Value is None or Value is False or Value == '':
                return [None, None]
            if isinstance(Value, str):
                Text = Value.strip()
                if Text.endswith('%'):
                    return ['rel', float(Text[:-1]) / 100.0]
                if Text.endswith('px'):
                    return ['abs', int(round(float(Text[:-2])))]
            return ['abs', int(round(self._Number(Value)))]
        except Exception:
            return [None, None]

    def _Place_Args(self):
        try:
            Box = self._Current_Box()
            return {'x': Box['Left'], 'y': Box['Top'], 'width': Box['Width'], 'height': Box['Height']}
        except Exception:
            return {}

    def _Surface_Place(self, Widget, Args):
        try:
            Widget.SetPosition((int(Args.get('x', 0)), int(Args.get('y', 0))))
            Widget.SetSize((int(Args.get('width', 1)), int(Args.get('height', 1))))
            Widget.Show(True)
            return True
        except Exception as E:
            self._Error(f'_Surface_Place -> {E}')
            return False

    def _Surface_Place_Forget(self, Widget):
        try:
            Widget.Show(False)
            return True
        except Exception:
            return False

    def _Bind_Parent_Configure(self):
        try:
            Parent = self._Get_Parent()
            if Parent is None or self._Parent_Configure_Bind is not None:
                return False
            Parent.Bind(UI.EVT_SIZE, self._Parent_Configure)
            self._Parent_Configure_Bind = True
            return True
        except Exception:
            return False

    def _Parent_Configure(self, Event=None):
        try:
            if self._Initialized and self._Widget is not None:
                self._Apply_Geometry()
            if Event is not None:
                Event.Skip()
            return True
        except Exception:
            return False

    def _Number(self, Value):
        try:
            if Value in [None, False, '']:
                return 0
            Text = str(Value).strip()
            if Text.endswith('px'):
                Text = Text[:-2]
            if Text.endswith('%'):
                return 0
            return float(Text)
        except Exception:
            return 0

    def _Int(self, Value, Default=0):
        try:
            return int(round(self._Number(Value)))
        except Exception:
            return int(Default)

    def _Scrollbar_Set(self, Scrollbar, First, Last):
        try:
            return True
        except Exception:
            return False
