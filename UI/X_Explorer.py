from pathlib import Path as File_Path
from copy import deepcopy
from types import SimpleNamespace
import os
import shutil
import time
import platform
import string
import subprocess
from .X_Platform import Toolkit as UI, Base as _Base
try:
    from PIL import Image as PIL_Image
    from PIL import ImageDraw as PIL_ImageDraw
except Exception:
    PIL_Image = None
    PIL_ImageDraw = None
from .X_Base import _Maybe_Call, _Color, _Color_Text, _Font, _Pixel, _Wheel_Amount
from .X_GUI import GUI
from .X_Menu import Menu
from .X_Scrollbar import _Painted_Thumb_Drag

class _Explorer_Value:
    def __init__(self, Owner, Name):
        self.Owner = Owner
        self.Name = Name

    def set(self, Value):
        try:
            setattr(self.Owner, self.Name, '' if Value in [None, False] else str(Value))
            self.Owner._Variable_Changed(self.Name)
        except Exception:
            pass

    def get(self):
        try:
            return getattr(self.Owner, self.Name)
        except Exception:
            return ''

class _Explorer_Box(UI.Panel):
    def __init__(self, Parent, Owner, Role='Panel', Radius=8, Border=True):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE)
        self.Owner = Owner
        self.Role = Role
        self.Radius = Radius
        self.Border_Display = Border
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)

    def _Size(self, Event=None):
        try:
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def GetBackgroundColour(self):
        # Nested transparent controls must composite against the panel's painted fill.
        return _Color(self._Role_Background(), '#ffffff')

    def _Role_Background(self):
        try:
            if self.Role in ['Widget', 'Body']:
                return self.Owner._Background
            if self.Role in ['Right', 'Inner', 'Path', 'Content']:
                return self.Owner._Panel_Background_2
            return self.Owner._Panel_Background
        except Exception:
            return '#ffffff'

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Owner = self.Owner
        Background = self._Role_Background()
        Border_Color = Owner._Border_Color
        Border_Size = 1 if self.Border_Display else 0
        Radius = max(0, int(self.Radius))
        try:
            Parent_Color = self.GetParent().GetBackgroundColour().GetAsString(UI.C2S_HTML_SYNTAX)
        except Exception:
            Parent_Color = Owner._Background
        DC.SetBackground(UI.Brush(_Color(Parent_Color, '#ffffff')))
        DC.Clear()
        GC = UI.GraphicsContext.Create(DC)
        if GC is not None:
            GC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
            GC.SetPen(UI.Pen(_Color(Border_Color, '#d0d0d0'), Border_Size) if Border_Size > 0 else UI.TRANSPARENT_PEN)
            Offset = 0.5 if Border_Size > 0 else 0
            GC.DrawRoundedRectangle(Offset, Offset, max(0, Size.width - Border_Size), max(0, Size.height - Border_Size), min(Radius, Size.width / 2, Size.height / 2))
        else:
            DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
            DC.SetPen(UI.Pen(_Color(Border_Color, '#d0d0d0'), Border_Size) if Border_Size > 0 else UI.TRANSPARENT_PEN)
            DC.DrawRoundedRectangle(0, 0, max(0, Size.width), max(0, Size.height), min(Radius, Size.width // 2, Size.height // 2))

class _Explorer_Button(UI.Panel):
    def __init__(self, Parent, Owner, Text, Command=None, Width=72, Height=28, Accent=False, Transparent=False, Font_Size=None):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE)
        self.Owner = Owner
        self.Text = str(Text)
        self.Command = Command
        self.Width = Width
        self.Height = Height
        self.Accent = Accent
        self.Transparent = Transparent
        self.Font_Size = Font_Size
        self.Hover = False
        self.SetMinSize((int(Width), int(Height)))
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_ENTER_WINDOW, self._Enter)
        self.Bind(UI.EVT_LEAVE_WINDOW, self._Leave)
        self.Bind(UI.EVT_LEFT_UP, self._Click)
        self.Bind(UI.EVT_LEFT_DCLICK, self._Click)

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
            if self.Command is not None:
                try:
                    self.Command()
                except TypeError:
                    self.Command(Event)
            return True
        except Exception as Error:
            self.Owner._Error(f'_Explorer_Button -> _Click -> {Error}')
            return False

    def configure(self, **Input):
        try:
            if 'text' in Input:
                self.Text = str(Input['text'])
            self.Refresh(False)
            return self
        except Exception:
            return self

    def Set_Text(self, Text):
        return self.configure(text=Text)

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Owner = self.Owner
        if self.Accent:
            Background = Owner._Accent
            Foreground = '#ffffff'
            Border = Owner._Accent
        elif self.Transparent:
            Background = Owner._Button_Hover_Background if self.Hover else Owner._Panel_Background
            Foreground = Owner._Foreground
            Border = Background
        else:
            Background = Owner._Button_Hover_Background if self.Hover else Owner._Button_Background
            Foreground = Owner._Foreground
            Border = Owner._Border_Color
        Parent_Color = Owner._Panel_Background
        DC.SetBackground(UI.Brush(_Color(Parent_Color, '#ffffff')))
        DC.Clear()
        DC.SetBrush(UI.Brush(_Color(Background, '#ffffff')))
        DC.SetPen(UI.Pen(_Color(Border, '#d0d0d0'), 1) if not self.Transparent else UI.TRANSPARENT_PEN)
        DC.DrawRoundedRectangle(0, 0, max(0, Size.width), max(0, Size.height), 6)
        Font_Size = self.Font_Size if self.Font_Size is not None else Owner._Font_Size
        DC.SetFont(_Font(Font_Size, 'normal', None))
        DC.SetTextForeground(_Color(Foreground, '#000000'))
        Text_Width, Text_Height = DC.GetTextExtent(self.Text)
        DC.DrawText(self.Text, int((Size.width - Text_Width) / 2), int((Size.height - Text_Height) / 2))

class _Explorer_Scroll_View(UI.Panel):
    def _Scrollbar_Geometry(self):
        Size = self.GetClientSize()
        Content = self._Content_Height()
        Maximum = Content - Size.height
        if Maximum <= 0 or Size.height <= 0:
            return None
        Track = UI.Rect(Size.width - 10, 0, 10, Size.height)
        Length = min(Size.height, max(24, int(Size.height * max(0.08, Size.height / Content))))
        Top = round(self.Scroll * (Size.height - Length) / Maximum)
        return Track, UI.Rect(Track.x, Top, Track.width, Length), Maximum

    def _Scroll_To(self, Position):
        self.Scroll = Position
        self.Refresh(False)

    def _Draw_Scrollbar(self, DC):
        Geometry = self._Scrollbar_Geometry()
        if Geometry:
            Track, Thumb, Maximum = Geometry
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(_Color(self.Owner._Panel_Background_2, '#ffffff')))
            DC.DrawRectangle(Track)
            DC.SetBrush(UI.Brush(_Color(self.Owner._Scrollbar_Color, '#c7c7c7')))
            DC.DrawRoundedRectangle(Thumb.Deflate(2), 4)

class _Explorer_Nav_View(_Explorer_Scroll_View):
    def __init__(self, Parent, Owner):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE)
        self.Owner = Owner
        self.Scroll = 0
        self.Rows = []
        self.Hover = None
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)
        self.Bind(UI.EVT_LEFT_DOWN, self._Mouse_Down)
        self.Bind(UI.EVT_LEFT_UP, self._Left_Down)
        self.Bind(UI.EVT_LEFT_DCLICK, self._Double_Click)
        self.Bind(UI.EVT_MOTION, self._Motion)
        self.Bind(UI.EVT_LEAVE_WINDOW, self._Leave)
        self.Bind(UI.EVT_MOUSEWHEEL, self._Wheel)
        _Painted_Thumb_Drag(self, self._Scrollbar_Geometry, self._Scroll_To)

    def _Size(self, Event=None):
        try:
            self._Clamp()
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Visible_Rows(self):
        Rows = []
        Owner = self.Owner
        def Walk(Id, Depth):
            Node = Owner._Nav_Nodes.get(Id, None)
            if Node is None:
                return
            Rows.append((Id, Depth))
            if Node.get('Open', False):
                for Child in Node.get('Children', []):
                    Walk(Child, Depth + 1)
        for Id in Owner._Nav_Roots:
            Walk(Id, 0)
        return Rows

    def _Content_Height(self):
        return len(self._Visible_Rows()) * self.Owner._Nav_Row_Height

    def _Clamp(self):
        try:
            Size = self.GetClientSize()
            self.Scroll = max(0, min(int(self.Scroll), max(0, self._Content_Height() - max(1, Size.height))))
        except Exception:
            self.Scroll = 0

    def _Row_At(self, Y):
        try:
            Index = int((Y + self.Scroll) / self.Owner._Nav_Row_Height)
            Rows = self._Visible_Rows()
            if Index < 0 or Index >= len(Rows):
                return None
            return Rows[Index][0]
        except Exception:
            return None

    def _Mouse_Down(self, Event=None):
        try:
            self.SetFocus()
            if Event is not None:
                Event.Skip()
            return True
        except Exception:
            return False

    def _Left_Down(self, Event=None):
        try:
            Position = Event.GetPosition()
            Id = self._Row_At(Position.y)
            if Id in [None, False, '']:
                return False
            Owner = self.Owner
            Node = Owner._Nav_Nodes.get(Id, {})
            Depth = 0
            for Row_Id, Row_Depth in self._Visible_Rows():
                if Row_Id == Id:
                    Depth = Row_Depth
                    break
            if Position.x <= 18 + Depth * 16 and (Node.get('Children') or Node.get('Placeholder', False)):
                Owner._Nav_Load_Node(Id, Force=False)
                Node['Open'] = not bool(Node.get('Open', False))
                self.Refresh(False)
                return True
            Path = Owner._Nav_Path.get(Id, None)
            Owner._Nav_Selected = Id
            if Owner._Is_Computer_Path(Path):
                Owner.Open_Computer()
            elif Path not in [None, False, '']:
                Owner.Open(Path)
            self.Refresh(False)
            return True
        except Exception as Error:
            self.Owner._Error(f'_Nav_Click -> {Error}')
            return False

    def _Double_Click(self, Event=None):
        try:
            Id = self._Row_At(Event.GetPosition().y)
            if Id not in [None, False, '']:
                self.Owner._Nav_Selected = Id
                self.Owner._Nav_Double_Click(SimpleNamespace(Id=Id))
            return True
        except Exception:
            return False

    def _Motion(self, Event=None):
        try:
            Id = self._Row_At(Event.GetPosition().y)
            if Id != self.Hover:
                self.Hover = Id
                self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Leave(self, Event=None):
        try:
            self.Hover = None
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Wheel(self, Event=None):
        try:
            if self.Owner._Font_Mouse_Wheel(Event):
                return
            Amount = _Wheel_Amount(self, Event, Scale=78)
            if Amount == 0:
                return
            self.Scroll -= Amount
            self._Clamp()
            self.Refresh(False)
        except Exception:
            pass

    def _Draw_Text(self, DC, Text, X, Y, Width, Height, Color, Weight='normal'):
        try:
            DC.SetFont(_Font(self.Owner._Font_Size, Weight, None))
            DC.SetTextForeground(_Color(Color, '#000000'))
            Text_Value = str(Text)
            Text_Width, Text_Height = DC.GetTextExtent(Text_Value)
            if Text_Width > Width:
                while len(Text_Value) > 3 and DC.GetTextExtent(Text_Value + '...')[0] > Width:
                    Text_Value = Text_Value[:-1]
                Text_Value += '...'
                Text_Width, Text_Height = DC.GetTextExtent(Text_Value)
            DC.DrawText(Text_Value, int(X), int(Y + (Height - Text_Height) / 2))
        except Exception:
            pass

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Owner = self.Owner
        DC.SetBackground(UI.Brush(_Color(Owner._Panel_Background_2, '#ffffff')))
        DC.Clear()
        self._Clamp()
        Rows = self._Visible_Rows()
        self.Rows = Rows
        Row_H = Owner._Nav_Row_Height
        for Index, Pair in enumerate(Rows):
            Id, Depth = Pair
            Y = Index * Row_H - self.Scroll
            if Y > Size.height or Y + Row_H < 0:
                continue
            Node = Owner._Nav_Nodes.get(Id, {})
            Path = Owner._Nav_Path.get(Id, None)
            Selected = Id == Owner._Nav_Selected or (Path not in [None, False, ''] and not Owner._Is_Computer_Path(Path) and not Owner._Is_Computer_Path(Owner._Current_Path) and os.path.abspath(str(Path)) == os.path.abspath(str(Owner._Current_Path)))
            Fill = Owner._Selected_Background if Selected else Owner._Hover_Background if Id == self.Hover else Owner._Panel_Background_2
            Foreground = Owner._Selected_Foreground if Selected else Owner._Foreground
            DC.SetPen(UI.TRANSPARENT_PEN)
            DC.SetBrush(UI.Brush(_Color(Fill, '#ffffff')))
            DC.DrawRectangle(0, Y, Size.width, Row_H)
            X = 8 + Depth * 16
            Has_Children = bool(Node.get('Children')) or bool(Node.get('Placeholder', False))
            if Has_Children:
                Symbol = '▾' if Node.get('Open', False) else '▸'
                DC.SetFont(_Font(max(8, Owner._Font_Size - 1), 'normal', None))
                DC.SetTextForeground(_Color(Owner._Muted_Foreground, '#666666'))
                DC.DrawText(Symbol, X, Y + int((Row_H - DC.GetTextExtent(Symbol)[1]) / 2))
            Bitmap = Owner._Icon_Bitmap('Drive' if Owner._Is_Computer_Path(Path) else 'Folder', 18)
            if Bitmap is not None:
                DC.DrawBitmap(Bitmap, X + 14, Y + int((Row_H - 18) / 2), True)
            self._Draw_Text(DC, Node.get('Text', ''), X + 38, Y, max(10, Size.width - X - 52), Row_H, Foreground)
        self._Draw_Scrollbar(DC)

class _Explorer_Content_View(_Explorer_Scroll_View):
    def __init__(self, Parent, Owner):
        UI.Panel.__init__(self, Parent, style=UI.BORDER_NONE)
        self.Owner = Owner
        self.Scroll = 0
        self.Hover_Path = None
        self.Row_Boxes = {}
        self.Headings = {'#0': 'Name', 'Type': 'Type', 'Size': 'Size', 'Modified': 'Modified'}
        self.Last_Click_Path = None
        self.Last_Click_Time = 0
        self.Last_Context_Time = 0
        self.Last_Opened_Time = 0
        self.SetBackgroundStyle(UI.BG_STYLE_PAINT)
        self.Bind(UI.EVT_PAINT, self._Paint)
        self.Bind(UI.EVT_SIZE, self._Size)
        self.Bind(UI.EVT_LEFT_DOWN, self._Mouse_Down)
        self.Bind(UI.EVT_LEFT_UP, self._Left_Up)
        self.Bind(UI.EVT_LEFT_DCLICK, Owner._Content_Double_Click)
        self.Bind(UI.EVT_RIGHT_DOWN, self._Mouse_Down)
        self.Bind(UI.EVT_RIGHT_UP, self._Right_Up)
        self.Bind(UI.EVT_CONTEXT_MENU, self._Context_Menu)
        self.Bind(UI.EVT_MOTION, self._Motion)
        self.Bind(UI.EVT_LEAVE_WINDOW, self._Leave)
        self.Bind(UI.EVT_MOUSEWHEEL, self._Wheel)
        _Painted_Thumb_Drag(self, self._Scrollbar_Geometry, self._Scroll_To)

    def heading(self, Name, text=None, command=None):
        try:
            if text is not None:
                self.Headings[str(Name)] = str(text)
            self.Refresh(False)
        except Exception:
            pass

    def identify_region(self, X, Y):
        try:
            if self.Owner._View == 'List' and not self.Owner._Is_Computer_Path(self.Owner._Current_Path) and Y < self.Owner._List_Row_Height:
                return 'heading'
            return 'cell'
        except Exception:
            return 'cell'

    def identify_row(self, Y):
        try:
            Point_Y = int(Y) + self.Scroll
            for Id, Box in self.Row_Boxes.items():
                if Point_Y >= Box[1] and Point_Y <= Box[3]:
                    return Id
            return ''
        except Exception:
            return ''

    def _Path_At(self, X, Y):
        try:
            Point_X = int(X)
            Point_Y = int(Y) + self.Scroll
            Owner = self.Owner
            Size = self.GetClientSize()
            Width = max(1, Size.width - 10)
            if Owner._Is_Computer_Path(Owner._Current_Path):
                return Owner._Computer_Path_At(Point_X, Point_Y, Width)
            if Owner._View == 'Tiles':
                return Owner._Tile_Path_At(Point_X, Point_Y, Width)
            if Y < Owner._List_Row_Height:
                return None
            Index = int((Point_Y - Owner._List_Row_Height) / Owner._List_Row_Height)
            if Index < 0 or Index >= len(Owner._Items):
                return None
            return Owner._Items[Index]['Path']
        except Exception:
            return None

    def _Mouse_Down(self, Event=None):
        try:
            self.SetFocus()
            if Event is not None:
                Event.Skip()
            return True
        except Exception:
            return False

    def _Left_Up(self, Event=None):
        try:
            X, Y = self.Owner._Event_Position(Event)
            Path = self._Path_At(X, Y)
            Now = time.time()
            Double = Path not in [None, False, ''] and Path == self.Last_Click_Path and Now - self.Last_Click_Time <= 0.55
            Result = self.Owner._Content_Click(Event)
            if Double and Now - self.Last_Opened_Time > 0.55:
                self.Last_Opened_Time = Now
                self.Owner._Open_Path(Path)
            self.Last_Click_Path = Path
            self.Last_Click_Time = Now
            return Result
        except Exception:
            return False

    def _Right_Up(self, Event=None):
        try:
            self.Last_Context_Time = time.time()
            return self.Owner._Content_Right_Click(Event)
        except Exception:
            return False

    def _Context_Menu(self, Event=None):
        try:
            if time.time() - self.Last_Context_Time < 0.25:
                return 'break'
            return self.Owner._Content_Right_Click(Event)
        except Exception:
            return False

    def _Content_Height(self):
        try:
            Owner = self.Owner
            Size = self.GetClientSize()
            if Owner._Is_Computer_Path(Owner._Current_Path):
                return Owner._Computer_Content_Height(max(1, Size.width))
            if Owner._View == 'Tiles':
                return Owner._Tiles_Content_Height(max(1, Size.width))
            return Owner._List_Row_Height * (1 + len(Owner._Items))
        except Exception:
            return 0

    def _Clamp(self):
        try:
            Size = self.GetClientSize()
            self.Scroll = max(0, min(int(self.Scroll), max(0, self._Content_Height() - max(1, Size.height))))
        except Exception:
            self.Scroll = 0

    def _Size(self, Event=None):
        try:
            self._Clamp()
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Wheel(self, Event=None):
        try:
            if self.Owner._Font_Mouse_Wheel(Event):
                return
            Amount = _Wheel_Amount(self, Event, Scale=84)
            if Amount == 0:
                return
            self.Scroll -= Amount
            self._Clamp()
            self.Refresh(False)
        except Exception:
            pass

    def _Motion(self, Event=None):
        try:
            Position = Event.GetPosition()
            Path = self._Path_At(Position.x, Position.y)
            if Path != self.Hover_Path:
                self.Hover_Path = Path
                self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Leave(self, Event=None):
        try:
            self.Hover_Path = None
            self.Refresh(False)
            if Event is not None:
                Event.Skip()
        except Exception:
            pass

    def _Draw_Text(self, DC, Text, X, Y, Width, Height, Color, Weight='normal', Align='left'):
        try:
            DC.SetFont(_Font(self.Owner._Font_Size, Weight, None))
            DC.SetTextForeground(_Color(Color, '#000000'))
            Text_Value = '' if Text in [None, False] else str(Text)
            Max_Width = max(1, int(Width))
            while len(Text_Value) > 3 and DC.GetTextExtent(Text_Value)[0] > Max_Width:
                Text_Value = Text_Value[:-4] + '...'
            Text_Width, Text_Height = DC.GetTextExtent(Text_Value)
            if Align == 'right':
                Draw_X = X + Width - Text_Width - 8
            elif Align == 'center':
                Draw_X = X + int((Width - Text_Width) / 2)
            else:
                Draw_X = X + 8
            DC.DrawText(Text_Value, int(Draw_X), int(Y + (Height - Text_Height) / 2))
        except Exception:
            pass

    def _Paint(self, Event=None):
        DC = UI.AutoBufferedPaintDC(self)
        Size = self.GetClientSize()
        Owner = self.Owner
        DC.SetBackground(UI.Brush(_Color(Owner._Panel_Background_2, '#ffffff')))
        DC.Clear()
        self._Clamp()
        if Owner._Is_Computer_Path(Owner._Current_Path):
            Owner._Draw_Computer(DC, Size, self.Scroll, self.Hover_Path)
        elif Owner._View == 'Tiles':
            Owner._Draw_Tiles(DC, Size, self.Scroll, self.Hover_Path)
        else:
            Owner._Draw_List(DC, Size, self.Scroll, self.Hover_Path)
        self._Draw_Scrollbar(DC)

class Explorer:
    _Clipboard = {'Mode': None, 'Paths': []}

    def __init__(self, Main=False, **Kwargs):
        try:
            self._GUI = GUI._Instance
            if self._GUI is None:
                self._GUI = GUI()
            self._Type = 'Explorer'
            self._Main = Main
            self._Config = {
                'Name': False,
                'Title': '',
                'Path': False,
                'Root': False,
                'Root_Locked': False,
                'Select': 'File',
                'Multi_Select': False,
                'View': 'List',
                'Sort_By': 'Name',
                'Sort_Reverse': False,
                'Show_Hidden': False,
                'Close_On_Confirm': False,
                'Allow_Back': True,
                'Allow_System_Open': True,
                'Allow_New_Folder': True,
                'Allow_New_File': True,
                'Allow_Rename': True,
                'Allow_Delete': True,
                'Allow_Copy': True,
                'Allow_Cut': True,
                'Allow_Paste': True,
                'File_Extensions': [],
                'Show_Thumbnails': True,
                'Thumbnail_Extensions': ['png', 'jpg', 'jpeg', 'bmp', 'gif', 'tif', 'tiff', 'webp', 'ico', 'jfif'],
                'Default_File_Name': 'New File.txt',
                'Default_Folder_Name': 'New Folder',
                'Width': 1100,
                'Height': 720,
                'Left': 180,
                'Top': 80,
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
                'Hover_Background': '#F0F6FF',
                'Border_Color': '#DADADA',
                'Accent': '#0067C0',
                'Folder_Color': '#FBC02D',
                'File_Color': '#6AA7E8',
                'Danger': '#C42B1C',
                'Font_Size': 10,
                'Tile_Size': 118,
                'Tile_Gap': 10,
                'Confirm_Text': 'Select',
                'Cancel_Text': 'Cancel',
                'Computer_Text': 'This PC',
                'Scrollbar_Color': '#C7C7C7',
                'Scrollbar_Hover_Color': '#A9A9A9',
                'Drive_Bar_Background': '#E5E5E5',
                'Drive_Bar_Fill': '#0078D4',
            }
            for Each, Value in self._Config.items():
                setattr(self, '_' + Each, deepcopy(Value))
            self._Nav_Row_Height = 26
            self._List_Row_Height = 28
            self._Text_Row_Height = 24
            self._Font_Refresh_Timer = None
            self._Font_Refresh_Pending = False
            if Kwargs:
                self.Config(**Kwargs)
            self._Widget = None
            self._Body = None
            self._Header = None
            self._Left_Frame = None
            self._Right_Frame = None
            self._Footer = None
            self._Nav = None
            self._Content = None
            self._Tile_Canvas = None
            self._Tile_Y_Scroll = None
            self._Path_Text = ''
            self._Name_Text = ''
            self._Status_Text = ''
            self._Path_Variable = _Explorer_Value(self, '_Path_Text')
            self._Name_Variable = _Explorer_Value(self, '_Name_Text')
            self._Status_Variable = _Explorer_Value(self, '_Status_Text')
            self._Dialog_Result = None
            self._Dialog_Frame = None
            self._Path_Edit_Mode = False
            self._Path_Area = None
            self._Path_View = None
            self._Path_Entry = None
            self._Path_Go_Button = None
            self._Name_Entry = None
            self._Status_Label = None
            self._Root_Path = self._Normalize_Path(self._Root) if self._Root else False
            self._Current_Path = self._Initial_Path()
            self._History = []
            self._Future = []
            self._Items = []
            self._Item_Path = {}
            self._Path_Item = {}
            self._Tile_Box = {}
            self._Selected = []
            self._Nav_Path = {}
            self._Nav_Loaded = set()
            self._Nav_Nodes = {}
            self._Nav_Roots = []
            self._Nav_Selected = None
            self._Image_Refs = {}
            self._Display = True
            self._Initialized = False
            self._Parent_Configure_Bind = None
            self._Last_Name = False
            self._On_Select = False
            self._On_Open = False
            self._On_Confirm = False
            self._On_Cancel = False
            self._On_Change = False
            self._On_Error = False
            self._Menu = None
            self._Sort_Context = None
            self._View_Button = None
            self._Sort_Button = None
            self._Surface_Refresh_Timer = []
        except Exception as E:
            self._Error(f'Init -> {E}')

    def __str__(self):
        return f'Native_Explorer[{self._Current_Path}]'

    def __repr__(self):
        return f'Native_Explorer[{self._Current_Path}]'

    def Config(self, **Input):
        try:
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    setattr(self, '_' + Each, deepcopy(Input[Each]))
            if _Base == 'TK' and 'Root' in Input:
                self._Root_Path = self._Normalize_Path(self._Root) if self._Root else False
            if {'Path','Root','Root_Locked'}.intersection(Input):
                self._Current_Path = self._Initial_Path()
            if Name_Changed:
                self._Sync_Name()
            if getattr(self, '_Initialized', False):
                if set(Input) - {'Font_Size'}:
                    self._Apply_Config()
                    self._Load_Current()
                else:
                    self._Apply_Font()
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
            if 'On_Open' in Input:
                self._On_Open = Input['On_Open']
            if 'On_Confirm' in Input:
                self._On_Confirm = Input['On_Confirm']
            if 'On_Cancel' in Input:
                self._On_Cancel = Input['On_Cancel']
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
            self._View = 'List'
            Parent = self._Get_Parent()
            self._Widget = _Explorer_Box(Parent, self, 'Widget', Radius=10, Border=True)
            self._Widget.SetBackgroundColour(_Color(self._Background, '#f3f3f3'))
            Widget_Sizer = UI.BoxSizer(UI.VERTICAL)
            self._Widget.SetSizer(Widget_Sizer)
            self._Body = UI.Panel(self._Widget, style=UI.BORDER_NONE)
            self._Body.SetBackgroundColour(_Color(self._Background, '#f3f3f3'))
            Widget_Sizer.Add(self._Body, 1, UI.EXPAND | UI.ALL, 8)
            self._Build_UI()
            self._Initialized = True
            self._Sync_Name()
            self._Bind_Parent_Configure()
            self._Apply_Geometry()
            self._Refresh_Nav(Preserve=False)
            self.Open(self._Current_Path, Push=False)
            return self
        except Exception as E:
            self._Error(f'Create -> {E}')

    def Show(self, Path=None):
        try:
            if not self._Initialized:
                self.Create()
            self._Display = True
            if self._Font_Refresh_Pending:
                self._Apply_Font()
            if Path not in [None, False, '']:
                self.Open(Path, Push=False)
            self._Apply_Geometry()
            return self
        except Exception as E:
            self._Error(f'Show -> {E}')

    def Hide(self):
        try:
            self._Font_Refresh_Cancel()
            for Menu_Object in (self._Menu, self._Sort_Context):
                if Menu_Object is not None:
                    Menu_Object.Close()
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
            self._Font_Refresh_Cancel()
            for Menu_Object in [getattr(self, '_Menu', None), getattr(self, '_Sort_Context', None)]:
                try:
                    if Menu_Object is not None:
                        Menu_Object.Close()
                except Exception:
                    pass
            for Timer in list(getattr(self, '_Surface_Refresh_Timer', [])):
                try:
                    Timer.Stop()
                except Exception:
                    pass
            self._Surface_Refresh_Timer = []
            if self._Last_Name and self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                del self._Main.__dict__[self._Last_Name]
            if self._Widget is not None:
                self._Widget.Destroy()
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
                if hasattr(self._Main, '_Frame') and self._Main._Frame is not None:
                    return self._Main._Frame
                if hasattr(self._Main, '_Widget') and self._Main._Widget is not None:
                    return self._Main._Widget
                if isinstance(self._Main, UI.Window):
                    return self._Main
            if self._GUI is not None:
                if not self._GUI._Created:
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
            Parent = self._Get_Parent()
            Width, Height = self._Parent_Size()
            Left = _Pixel(self._Left, Width, 0)
            Top = _Pixel(self._Top, Height, 0)
            Widget_Width = _Pixel(self._Width, Width, 1100)
            Widget_Height = _Pixel(self._Height, Height, 720)
            if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
                Left = Width - _Pixel(self._Right, Width, 0) - Widget_Width
            if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
                Top = Height - _Pixel(self._Bottom, Height, 0) - Widget_Height
            Sizer = self._Widget.GetContainingSizer()
            if Sizer is not None:
                Sizer.Detach(self._Widget)
            self._Widget.SetPosition((Left, Top))
            self._Widget.SetSize((max(1, Widget_Width), max(1, Widget_Height)))
            self._Widget.Show(True)
            self._Widget.Raise()
            self._Widget.Layout()
            if self._Body is not None:
                self._Body.Layout()
            self._Refresh_Surface_Later()
            if Parent is not None:
                Parent.Refresh(False)
            return True
        except Exception as E:
            self._Error(f'_Apply_Geometry -> {E}')
            return False

    def _Refresh_Surface(self):
        try:
            if self._Widget is None or not self._Widget.IsShown():
                return False
            def Refresh(Widget):
                try:
                    if Widget is None:
                        return
                    if hasattr(Widget, 'IsShown') and not Widget.IsShown():
                        return
                    if hasattr(Widget, 'Layout'):
                        Widget.Layout()
                    Widget.Refresh(False)
                    Widget.Update()
                    if hasattr(Widget, 'GetChildren'):
                        for Child in Widget.GetChildren():
                            Refresh(Child)
                except Exception:
                    pass
            Refresh(self._Widget)
            return True
        except Exception:
            return False

    def _Refresh_Surface_Later(self):
        try:
            self._Refresh_Surface()
            UI.CallAfter(self._Refresh_Surface)
            for Delay in [15, 45, 90]:
                self._Refresh_Surface_After(Delay)
            return True
        except Exception:
            return False

    def _Refresh_Surface_After(self, Delay):
        try:
            Timer = None
            def Run():
                try:
                    self._Refresh_Surface()
                finally:
                    try:
                        if Timer in self._Surface_Refresh_Timer:
                            self._Surface_Refresh_Timer.remove(Timer)
                    except Exception:
                        pass
            Timer = UI.CallLater(max(1, int(Delay)), Run)
            self._Surface_Refresh_Timer.append(Timer)
            return True
        except Exception:
            return False

    def _Parent_Size(self):
        try:
            Parent = self._Get_Parent()
            if Parent is None:
                return [1, 1]
            Size = Parent.GetClientSize()
            return [max(1, int(Size.width)), max(1, int(Size.height))]
        except Exception:
            return [1, 1]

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
            Args = {}
            Left_Type, Left_Value = self._Place_Value(self._Left)
            Top_Type, Top_Value = self._Place_Value(self._Top)
            Width_Type, Width_Value = self._Place_Value(self._Width)
            Height_Type, Height_Value = self._Place_Value(self._Height)
            if Left_Type == 'rel':
                Args['relx'] = Left_Value
            elif Left_Type == 'abs':
                Args['x'] = Left_Value
            if Top_Type == 'rel':
                Args['rely'] = Top_Value
            elif Top_Type == 'abs':
                Args['y'] = Top_Value
            if Width_Type == 'rel':
                Args['relwidth'] = Width_Value
            elif Width_Type == 'abs':
                Args['width'] = max(1, Width_Value)
            if Height_Type == 'rel':
                Args['relheight'] = Height_Value
            elif Height_Type == 'abs':
                Args['height'] = max(1, Height_Value)
            return Args
        except Exception:
            return {}

    def _Surface_Place(self, Widget, Args):
        try:
            return True
        except Exception:
            return False

    def _Surface_Place_Forget(self, Widget):
        try:
            if Widget is not None:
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

    def Open(self, Path, Push=True):
        try:
            if self._Is_Computer_Path(Path):
                return self.Open_Computer(Push=Push)
            Path = self._Normalize_Path(Path)
            if Path in [False, None, '']:
                return False
            if not os.path.isdir(Path):
                Path = os.path.dirname(Path)
            if not os.path.isdir(Path):
                return False
            if not self._Path_Allowed(Path):
                return False
            if Push and self._Current_Path not in [False, None, ''] and self._Current_Path != Path:
                self._History.append(self._Current_Path)
                self._Future = []
            self._Current_Path = Path
            self._Selected = []
            self._Path_Variable.set(Path)
            self._Update_Path_Display()
            self._Load_Current()
            self._Ensure_Nav_Path(Path)
            self._Select_Nav_Path(Path)
            self._Fire('open', Path=Path)
            return True
        except Exception as E:
            self._Error(f'Open -> {E}')

    def Refresh(self):
        try:
            if self._Initialized:
                self._Load_Current()
                if not self._Is_Computer_Path(self._Current_Path):
                    self._Refresh_Current_Nav()
                    self._Ensure_Nav_Path(self._Current_Path)
                    self._Select_Nav_Path(self._Current_Path)
            return self
        except Exception as E:
            self._Error(f'Refresh -> {E}')

    def Get(self):
        try:
            Data = self.Selection()
            if self._Multi_Output():
                return Data
            if len(Data) > 0:
                return Data[0]
            return None
        except Exception:
            return None

    def Selection(self):
        try:
            return list(self._Selected)
        except Exception:
            return []

    def Path(self):
        try:
            return self._Current_Path
        except Exception:
            return False

    def Set_View(self, View):
        try:
            if View in ['List', 'Tiles']:
                self._View = View
                self._Update_View_Button()
                self._Render_Content()
            return self
        except Exception as E:
            self._Error(f'Set_View -> {E}')

    def Set_Sort(self, By=None, Reverse=None):
        try:
            if By not in [None, False, '']:
                self._Sort_By = By
            if Reverse is not None:
                self._Sort_Reverse = bool(Reverse)
            self._Items = self._Sort_Items(self._Items)
            self._Update_Headings()
            self._Render_Content()
            return self
        except Exception as E:
            self._Error(f'Set_Sort -> {E}')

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

    def _Initial_Path(self):
        if _Base == 'WB':
            self._Root_Locked = True
            self._Root = os.path.realpath(self._GUI._Explorer_Root or self._Root or self._GUI._workspace())
            self._Root_Path = self._Root
            if not self._Path or not self._Path_Allowed(self._Path) or not os.path.isdir(self._Path):
                return self._Root
            return os.path.realpath(self._Path)
        try:
            Path = self._Path
            if self._Root_Locked and self._Root_Path:
                Candidate = self._Normalize_Path(Path)
                return Candidate if Candidate and self._Path_Allowed(Candidate) and os.path.isdir(Candidate) else self._Root_Path
            if Path in [False, None, '']:
                Path = self._Root if self._Root not in [False, None, ''] else os.path.expanduser('~')
            if self._Is_Computer_Path(Path):
                return self._Computer_Text
            Path = self._Normalize_Path(Path)
            if not os.path.isdir(Path):
                Path = os.path.expanduser('~')
            if not os.path.isdir(Path):
                Path = os.getcwd()
            return Path
        except Exception:
            return os.getcwd()

    def _Normalize_Path(self, Path):
        try:
            if Path in [False, None, '']:
                return False
            Path = os.path.expandvars(os.path.expanduser(str(Path)))
            return os.path.abspath(Path)
        except Exception:
            return False

    def _Path_Allowed(self, Path):
        if not self._Root_Locked or not self._Root_Path:
            return True
        try:
            Root = File_Path(self._Root_Path).resolve(strict=True)
            return File_Path(Path).resolve().is_relative_to(Root)
        except (ValueError, OSError, RuntimeError, TypeError):
            return False

    def _Can_Change(self, Path):
        # Resolve both operands again for mutations, including a new destination.
        if not self._Path_Allowed(Path):
            return False
        return not self._Root_Path or File_Path(Path).resolve() != File_Path(self._Root_Path).resolve()

    def _Is_Computer_Path(self, Path=None):
        try:
            if Path is None:
                Path = self._Current_Path
            return str(Path).strip().lower() in [str(self._Computer_Text).strip().lower(), 'computer', 'my pc', 'this pc']
        except Exception:
            return False

    def Open_Computer(self, Push=True):
        if self._Root_Locked and self._Root_Path:
            return False
        try:
            if Push and self._Current_Path not in [False, None, '', self._Computer_Text]:
                self._History.append(self._Current_Path)
                self._Future = []
            self._Current_Path = self._Computer_Text
            self._Selected = []
            self._Path_Variable.set(self._Computer_Text)
            self._Update_Path_Display()
            self._Load_Current()
            if self._Nav is not None:
                self._Select_Nav_Path(self._Computer_Text)
            self._Fire('open', Path=self._Computer_Text)
            return True
        except Exception as E:
            self._Error(f'Open_Computer -> {E}')
            return False

    def _Drive_Items(self):
        try:
            Items = []
            Groups = self._Drive_Groups()
            for Group_Name, Drives in Groups.items():
                for Drive in Drives:
                    Path = Drive.get('Path', '')
                    Name = Drive.get('Name', Path)
                    Total, Used, Free = self._Drive_Usage(Path)
                    Info = self._Size_Text(Free, False) + ' free of ' + self._Size_Text(Total, False) if Total > 0 else ''
                    Ratio = 0.0 if Total <= 0 else float(Used) / float(Total)
                    Items.append({'Name': Name, 'Path': Path, 'Is_Dir': True, 'Is_Drive': True, 'Group': Group_Name, 'Type': 'Drive', 'Size': Total, 'Modified': 0.0, 'Info': Info, 'Used_Ratio': Ratio})
            return Items
        except Exception:
            return []

    def _Drive_Usage(self, Path):
        try:
            Usage = shutil.disk_usage(Path)
            return int(Usage.total), int(Usage.used), int(Usage.free)
        except Exception:
            return 0, 0, 0

    def _Build_UI(self):
        try:
            self._Body.SetBackgroundColour(_Color(self._Background, '#f3f3f3'))
            Sizer = UI.BoxSizer(UI.VERTICAL)
            self._Body.SetSizer(Sizer)
            self._Build_Header()
            Middle = UI.BoxSizer(UI.HORIZONTAL)
            Sizer.Add(self._Header, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 4)
            Sizer.Add(Middle, 1, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 4)
            self._Build_Left()
            self._Build_Right()
            Middle.Add(self._Left_Frame, 0, UI.EXPAND | UI.RIGHT, 6)
            Middle.Add(self._Right_Frame, 1, UI.EXPAND, 0)
            self._Build_Footer()
            Sizer.Add(self._Footer, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 4)
            self._Build_Context_Menu()
            self._Bind_Keys()
            self._Apply_Config()
            return True
        except Exception as E:
            self._Error(f'_Build_UI -> {E}')

    def _Build_Header(self):
        self._Header = _Explorer_Box(self._Body, self, 'Panel', Radius=8, Border=True)
        self._Header.SetMinSize((-1, 42))
        Sizer = UI.BoxSizer(UI.HORIZONTAL)
        self._Header.SetSizer(Sizer)
        self._Back_Button = self._Icon_Action(self._Header, '←', self._Go_Back, 0, 0, Width=32, Size=self._Font_Size + 5)
        self._Up_Button = self._Icon_Action(self._Header, '↑', self._Go_Up, 0, 1, Width=32, Size=self._Font_Size + 5)
        self._Path_Area = _Explorer_Box(self._Header, self, 'Path', Radius=6, Border=True)
        self._Path_Area.SetMinSize((120, 30))
        self._Path_View = UI.Panel(self._Path_Area, style=UI.BORDER_NONE)
        self._Path_View.SetBackgroundColour(_Color(self._Panel_Background_2, '#ffffff'))
        self._Path_View.SetSizer(UI.BoxSizer(UI.HORIZONTAL))
        self._Path_View.Bind(UI.EVT_LEFT_DOWN, self._Path_Area_Click)
        self._Path_View.Bind(UI.EVT_LEFT_DCLICK, self._Show_Path_Editor)
        self._Path_Area.Bind(UI.EVT_LEFT_DOWN, self._Path_Area_Click)
        self._Path_Area.Bind(UI.EVT_LEFT_DCLICK, self._Show_Path_Editor)
        self._Path_Entry = UI.TextCtrl(self._Path_Area, value=self._Path_Variable.get(), style=UI.BORDER_NONE | UI.TE_PROCESS_ENTER)
        self._Path_Entry.Bind(UI.EVT_TEXT_ENTER, self._Path_Entry_Return)
        self._Path_Entry.Bind(UI.EVT_CHAR_HOOK, self._Path_Entry_Key)
        Area_Sizer = UI.BoxSizer(UI.VERTICAL)
        self._Path_Area.SetSizer(Area_Sizer)
        Area_Sizer.Add(self._Path_View, 1, UI.EXPAND | UI.ALL, 4)
        Area_Sizer.Add(self._Path_Entry, 1, UI.EXPAND | UI.ALL, 4)
        self._Path_Entry.Show(False)
        Sizer.Add(self._Back_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT, 6)
        Sizer.Add(self._Up_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT, 2)
        Sizer.Add(self._Path_Area, 1, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 6)
        self._Path_Go_Button = self._Icon_Action(self._Header, '>', self._Path_Go_Click, 0, 2, Width=32, Size=self._Font_Size + 3)
        self._Refresh_Button = self._Icon_Action(self._Header, '↻', self.Refresh, 0, 3, Width=32, Size=self._Font_Size + 4)
        self._View_Button = self._Icon_Action(self._Header, '▤', self._Toggle_View, 0, 4, Width=32, Size=self._Font_Size + 3)
        self._Sort_Button = self._Icon_Action(self._Header, '⇅', self._Sort_Menu, 0, 5, Width=32, Size=self._Font_Size + 3)
        Sizer.Add(self._Path_Go_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 2)
        Sizer.Add(self._Refresh_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 2)
        Sizer.Add(self._View_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 2)
        Sizer.Add(self._Sort_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 6)

    def _Path_Area_Click(self, Event=None):
        try:
            if not self._Path_Edit_Mode:
                self._Show_Path_Editor()
            return 'break'
        except Exception:
            return 'break'

    def _Path_Go_Click(self, Event=None):
        try:
            if self._Path_Edit_Mode:
                return self._Path_Entry_Return()
            return self._Show_Path_Editor()
        except Exception:
            return 'break'

    def _Path_Entry_Key(self, Event=None):
        try:
            if Event.GetKeyCode() == UI.WXK_ESCAPE:
                self._Hide_Path_Editor()
                return True
            Event.Skip()
            return False
        except Exception:
            return False

    def _Path_Entry_Return(self, Event=None):
        try:
            if self._Open_Path_Text(self._Path_Entry.GetValue()):
                self._Hide_Path_Editor()
            return 'break'
        except Exception:
            return 'break'

    def _Open_Path_Text(self, Value):
        try:
            Value = str(Value or '').strip().strip('"')
            if Value in [None, False, '']:
                return False
            if self._Is_Computer_Path(Value):
                self.Open_Computer()
                return True
            Path = self._Normalize_Path(Value)
            if os.path.isfile(Path):
                Path = os.path.dirname(Path)
            if not os.path.isdir(Path):
                self._Message('Open Folder', 'Folder does not exist.')
                return False
            return bool(self.Open(Path))
        except Exception:
            return False

    def _Show_Path_Editor(self, Event=None):
        try:
            if self._Path_Edit_Mode:
                return 'break'
            self._Path_Edit_Mode = True
            self._Path_View.Show(False)
            self._Path_Entry.SetValue(self._Current_Path)
            self._Path_Entry.Show(True)
            self._Path_Area.Layout()
            self._Path_Entry.SetFocus()
            self._Path_Entry.SelectAll()
            return 'break'
        except Exception:
            return 'break'

    def _Hide_Path_Editor(self, Event=None):
        try:
            self._Path_Edit_Mode = False
            if self._Path_Entry is not None:
                self._Path_Entry.Show(False)
            if self._Path_View is not None:
                self._Path_View.Show(True)
            if self._Path_Area is not None:
                self._Path_Area.Layout()
            self._Path_Variable.set(self._Current_Path)
            self._Update_Path_Display()
            return 'break'
        except Exception:
            return 'break'

    def _Update_Path_Display(self):
        try:
            if self._Path_View is None or self._Path_Edit_Mode:
                return False
            Sizer = self._Path_View.GetSizer()
            for Child in list(self._Path_View.GetChildren()):
                Child.Destroy()
            if self._Is_Computer_Path(self._Current_Path):
                Button = self._Breadcrumb_Button(self._Path_View, self._Computer_Text, self.Open_Computer)
                Sizer.Add(Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT, 2)
                self._Path_View.Layout()
                return True
            Home = self._Breadcrumb_Button(self._Path_View, self._Computer_Text, self.Open_Computer)
            Sizer.Add(Home, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT, 2)
            for Name, Path in self._Path_Parts(self._Current_Path):
                Sep = UI.StaticText(self._Path_View, label='›', transparent=True)
                Sep.SetForegroundColour(_Color(self._Muted_Foreground, '#666666'))
                Sep.SetFont(_Font(self._Font_Size, 'normal', None))
                Sizer.Add(Sep, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT, 2)
                Button = self._Breadcrumb_Button(self._Path_View, Name, lambda Path=Path: self.Open(Path))
                Sizer.Add(Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT, 1)
            self._Path_View.Layout()
            return True
        except Exception:
            return False

    def _Breadcrumb_Button(self, Parent, Text, Command):
        Button = _Explorer_Button(Parent, self, str(Text), Command, Width=max(34, min(300, self._Text_Extent(str(Text))[0] + 20)), Height=max(22, self._Text_Extent(str(Text))[1] + 6), Transparent=True, Font_Size=self._Font_Size)
        Button.Bind(UI.EVT_LEFT_DCLICK, self._Show_Path_Editor)
        return Button

    def _Path_Parts(self, Path):
        try:
            Path = os.path.abspath(Path)
            Drive, Tail = os.path.splitdrive(Path)
            Parts = []
            if Drive:
                Current = Drive + os.sep
                Parts.append((Drive + os.sep, Current))
                Tail = Tail.strip(os.sep)
            else:
                Current = os.sep
                Parts.append((os.sep, os.sep))
                Tail = Path.strip(os.sep)
            if Tail not in ['', os.sep]:
                for Part in Tail.split(os.sep):
                    if Part == '':
                        continue
                    Current = os.path.join(Current, Part)
                    Parts.append((Part, Current))
            return Parts
        except Exception:
            return []

    def _Build_Left(self):
        self._Left_Frame = _Explorer_Box(self._Body, self, 'Panel', Radius=8, Border=True)
        self._Left_Frame.SetMinSize((230, -1))
        Sizer = UI.BoxSizer(UI.VERTICAL)
        self._Left_Frame.SetSizer(Sizer)
        Label = UI.StaticText(self._Left_Frame, label='Locations', transparent=True)
        self._Locations_Label = Label
        Label.SetForegroundColour(_Color(self._Foreground, '#000000'))
        Label.SetFont(_Font(self._Font_Size, 'bold', None))
        Frame = _Explorer_Box(self._Left_Frame, self, 'Inner', Radius=6, Border=True)
        Frame_Sizer = UI.BoxSizer(UI.VERTICAL)
        Frame.SetSizer(Frame_Sizer)
        self._Nav = _Explorer_Nav_View(Frame, self)
        Frame_Sizer.Add(self._Nav, 1, UI.EXPAND | UI.ALL, 1)
        Sizer.Add(Label, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
        Sizer.Add(Frame, 1, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.BOTTOM, 6)

    def _Build_Right(self):
        self._Right_Frame = _Explorer_Box(self._Body, self, 'Right', Radius=8, Border=True)
        Sizer = UI.BoxSizer(UI.VERTICAL)
        self._Right_Frame.SetSizer(Sizer)
        self._Content = _Explorer_Content_View(self._Right_Frame, self)
        self._Tile_Canvas = self._Content
        Sizer.Add(self._Content, 1, UI.EXPAND | UI.ALL, 1)
        self._Update_Headings()

    def _Build_Footer(self):
        self._Footer = _Explorer_Box(self._Body, self, 'Panel', Radius=8, Border=True)
        Sizer = UI.BoxSizer(UI.HORIZONTAL)
        self._Footer.SetSizer(Sizer)
        self._Status_Label = UI.StaticText(self._Footer, label='', transparent=True)
        self._Status_Label.SetForegroundColour(_Color(self._Muted_Foreground, '#666666'))
        self._Status_Label.SetFont(_Font(self._Font_Size, 'normal', None))
        Sizer.Add(self._Status_Label, 0, UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT, 8)
        if self._Select in [None, False, '']:
            self._Name_Entry = None
            self._Confirm_Button = None
            self._Cancel_Button = None
            return
        self._Name_Entry = UI.TextCtrl(self._Footer, value='', style=UI.BORDER_SIMPLE)
        self._Name_Entry.SetMinSize((140, 28))
        Sizer.Add(self._Name_Entry, 1, UI.ALIGN_CENTER_VERTICAL | UI.LEFT | UI.RIGHT | UI.TOP | UI.BOTTOM, 8)
        self._Confirm_Button = self._Button(self._Footer, self._Confirm_Text, self._Confirm, 0, 2, Width=84)
        self._Cancel_Button = self._Button(self._Footer, self._Cancel_Text, self._Cancel, 0, 3, Width=84)
        Sizer.Add(self._Confirm_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 4)
        Sizer.Add(self._Cancel_Button, 0, UI.ALIGN_CENTER_VERTICAL | UI.RIGHT, 8)

    def _Build_Context_Menu(self):
        try:
            self._Menu = Menu(self)
            self._Sort_Context = Menu(self)
            self._Apply_Menu_Config()
            return True
        except Exception as E:
            self._Error(f'_Build_Context_Menu -> {E}')
            return False

    def _Apply_Menu_Config(self):
        try:
            for Menu_Object in [getattr(self, '_Menu', None), getattr(self, '_Sort_Context', None)]:
                if Menu_Object is None:
                    continue
                Menu_Object.Config(Background=self._Panel_Background_2, Foreground=self._Foreground, Active_Background=self._Selected_Background, Active_Foreground=self._Selected_Foreground, Separator_Color=self._Border_Color, Disabled_Foreground=self._Muted_Foreground, Border_Color=self._Border_Color, Border_Size=1, Border_Radius=8, Font_Size=self._Font_Size, Font_Family=None, Row_Height=getattr(self, '_List_Row_Height', 28), Row_Padding_X=10, Row_Padding_Y=0, Item_Gap=1, Separator_Margin=3, Icon_Size=0, Icon_Gap=0, Min_Width=170, Max_Width=280)
            return True
        except Exception as E:
            self._Error(f'_Apply_Menu_Config -> {E}')
            return False

    def _View_Menu_Layout(self):
        try:
            return {'List': lambda: self.Set_View('List'), 'Tiles': lambda: self.Set_View('Tiles')}
        except Exception:
            return {}

    def _Sort_Menu_Layout(self):
        try:
            return {'Name': lambda: self._Sort_Click('Name'), 'Date': lambda: self._Sort_Click('Date'), 'Size': lambda: self._Sort_Click('Size'), 'Type': lambda: self._Sort_Click('Type'), 'S1': None, 'Ascending': lambda: self.Set_Sort(Reverse=False), 'Descending': lambda: self.Set_Sort(Reverse=True)}
        except Exception:
            return {}

    def _New_Menu_Layout(self):
        try:
            Layout = {}
            if self._Allow_New_Folder:
                Layout['Folder'] = self._New_Folder
            if self._Allow_New_File:
                Layout['File'] = self._New_File
            return Layout
        except Exception:
            return {}

    def _Context_Menu_Layout(self, Background=False):
        try:
            In_Computer = self._Is_Computer_Path(self._Current_Path)
            Layout = {}
            Folder_Actions = not In_Computer and (self._Allow_New_Folder or self._Allow_New_File or (self._Allow_Paste and len(self._GUI._File_Clipboard.get('Paths', [])) > 0))
            if len(self._Selected) > 0 and not Background:
                Layout['Open'] = self._Open_Selected
                if self._Allow_Rename and len(self._Selected) == 1:
                    Layout['Rename'] = self._Rename_Selected
                if self._Allow_Copy:
                    Layout['Copy'] = self._Copy_Selected
                if self._Allow_Cut:
                    Layout['Cut'] = self._Cut_Selected
                if self._Allow_Delete:
                    Layout['Delete'] = self._Delete_Selected
                Layout['Copy Path'] = self._Copy_Path
                Layout['S1'] = None
            if Folder_Actions:
                New_Layout = self._New_Menu_Layout()
                if len(New_Layout) > 0:
                    Layout['New'] = New_Layout
                if self._Allow_Paste and len(self._GUI._File_Clipboard.get('Paths', [])) > 0:
                    Layout['Paste'] = self._Paste
                Layout['S2'] = None
            Layout['View'] = self._View_Menu_Layout()
            Layout['Sort by'] = self._Sort_Menu_Layout()
            Layout['S4'] = None
            Layout['Refresh'] = self.Refresh
            return Layout
        except Exception:
            return {'Refresh': self.Refresh}

    def _Scrollbar_Set(self, Scrollbar, First, Last):
        try:
            return True
        except Exception:
            return False

    def _Tile_Mouse_Wheel(self, Event):
        try:
            if self._Content is not None:
                self._Content._Wheel(Event)
            return 'break'
        except Exception:
            return 'break'

    def _Bind_Keys(self):
        for Widget in [self._Body, self._Content, self._Nav]:
            try:
                Widget.Bind(UI.EVT_CHAR_HOOK, self._Key_Handler)
            except Exception:
                pass

    def _Key_Handler(self, Event=None):
        try:
            Code = Event.GetKeyCode()
            Control = Event.ControlDown()
            if Code == UI.WXK_DELETE:
                self._Delete_Selected()
                return True
            if Code == UI.WXK_F2:
                self._Rename_Selected()
                return True
            if Code == UI.WXK_BACK:
                self._Go_Up()
                return True
            if Control and Code in [ord('C'), ord('c')]:
                self._Copy_Selected()
                return True
            if Control and Code in [ord('X'), ord('x')]:
                self._Cut_Selected()
                return True
            if Control and Code in [ord('V'), ord('v')]:
                self._Paste()
                return True
            if Control and Code in [ord('A'), ord('a')]:
                self._Select_All()
                return True
            Event.Skip()
            return False
        except Exception:
            return False

    def _Button(self, Parent, Text, Command, Row, Column, Width=72):
        Button = _Explorer_Button(Parent, self, Text, Command, Width=Width, Height=28, Transparent=False)
        return Button

    def _Icon_Action(self, Parent, Text, Command, Row, Column, Width=32, Size=14):
        return _Explorer_Button(Parent, self, Text, Command, Width=Width, Height=28, Transparent=True, Font_Size=Size)

    def _Font_Zoom_Size(self, Value):
        return max(6, min(48, float(Value)))

    def _Font_Mouse_Wheel(self, Event):
        # Both panels route Ctrl+wheel to their common explorer owner.
        if Event is None or not Event.ControlDown():
            return False
        Steps = _Wheel_Amount(self, Event, Key='Font')
        if Steps:
            self._Font_Zoom(Steps)
        return True

    def _Font_Zoom(self, Steps=1):
        Size = self._Font_Zoom_Size(self._Font_Size + int(Steps))
        if Size == self._Font_Size:
            return False
        self._Font_Size = Size
        self._Font_Refresh_Request()
        return True

    def _Font_Refresh_Cancel(self):
        Timer = self._Font_Refresh_Timer
        self._Font_Refresh_Timer = None
        if Timer is not None:
            Timer.Stop()

    def _Font_Refresh_Request(self):
        # Keep the latest size and a single frame deadline; fast input never queues redraws.
        self._Font_Refresh_Pending = True
        if not self._Initialized or self._Widget is None or not self._Widget or not self._Display or not self._Widget.IsShownOnScreen():
            return
        if self._Font_Refresh_Timer is None:
            self._Font_Refresh_Timer = UI.CallLater(16, self._Font_Refresh)

    def _Font_Refresh(self):
        self._Font_Refresh_Timer = None
        if self._Initialized and self._Widget is not None and self._Widget and self._Display and self._Widget.IsShownOnScreen() and self._Font_Refresh_Pending:
            self._Apply_Font()

    def _Apply_Font(self):
        # Resize existing controls without file reads, breadcrumb rebuilds or forced paints.
        self._Font_Refresh_Cancel()
        self._Font_Refresh_Pending = False
        if self._Widget is None or not self._Widget:
            return
        self._Widget.Freeze()
        try:
            self._Update_Font_Layout()
            for Entry in (self._Path_Entry, self._Name_Entry):
                if Entry is not None:
                    Entry.SetFont(_Font(self._Font_Size, 'normal', None))
            if self._Path_View is not None:
                for Child in self._Path_View.GetChildren():
                    if isinstance(Child, _Explorer_Button):
                        Child.Font_Size = self._Font_Size
                        Width, Height = self._Text_Extent(Child.Text)
                        Child.SetMinSize((max(34, min(300, Width + 20)), max(22, Height + 6)))
                    else:
                        Child.SetFont(_Font(self._Font_Size, 'normal', None))
                    Child.Refresh(False)
            self._Apply_Menu_Config()
            for Panel in (self._Path_View, self._Path_Area, self._Header, self._Footer, self._Left_Frame, self._Body):
                if Panel is not None:
                    Panel.Layout()
        finally:
            self._Widget.Thaw()

    def _Update_Font_Layout(self):
        # Measure rendered fonts once so painting, scrolling and hit testing agree.
        Text_H = self._Text_Extent('Ag', Weight='bold')[1]
        self._Nav_Row_Height = max(26, Text_H + 8)
        self._List_Row_Height = max(28, Text_H + 8)
        self._Text_Row_Height = max(24, self._Text_Extent('Ag', Size=self._Font_Size + 2, Weight='bold')[1] + 6)
        for Name in ('_Locations_Label', '_Status_Label'):
            Label = getattr(self, Name, None)
            if Label is not None:
                Label.SetFont(_Font(self._Font_Size, 'bold' if Name == '_Locations_Label' else 'normal', None))
                Label.SetBackgroundColour(_Color(self._Panel_Background, '#ffffff'))
                Label.SetForegroundColour(_Color(self._Foreground if Name == '_Locations_Label' else self._Muted_Foreground, '#000000'))
        for Name, Extra in (('_Back_Button', 5), ('_Up_Button', 5), ('_Path_Go_Button', 3), ('_Refresh_Button', 4), ('_View_Button', 3), ('_Sort_Button', 3), ('_Confirm_Button', 0), ('_Cancel_Button', 0)):
            Button = getattr(self, Name, None)
            if Button is not None:
                Button.Font_Size = self._Font_Size + Extra
                Width, Height = self._Text_Extent(Button.Text, Size=Button.Font_Size)
                Button.SetMinSize((max(32 if Extra else 84, Width + 20), max(28, Height + 8)))
                Button.Refresh(False)
        if self._Path_Area is not None:
            self._Path_Area.SetMinSize((120, max(30, Text_H + 16)))
        if self._Header is not None:
            self._Header.SetMinSize((-1, max(42, Text_H + 28)))
        if self._Name_Entry is not None:
            self._Name_Entry.SetMinSize((140, max(28, Text_H + 10)))
        for Panel in (self._Nav, self._Content):
            if Panel is not None:
                Panel._Clamp()
                Panel.Refresh(False)

    def _Apply_Config(self):
        try:
            self._Font_Refresh_Cancel()
            self._Font_Refresh_Pending = False
            self._Update_Font_Layout()
            self._Apply_Geometry()
            for Widget in [self._Widget, self._Body, self._Header, self._Left_Frame, self._Right_Frame, self._Footer, self._Path_Area, self._Path_View, self._Content, self._Nav]:
                try:
                    if Widget is not None:
                        Widget.SetBackgroundColour(_Color(self._Panel_Background_2 if Widget in [self._Right_Frame, self._Path_Area, self._Path_View, self._Content, self._Nav] else self._Background if Widget in [self._Widget, self._Body] else self._Panel_Background, '#ffffff'))
                        Widget.Refresh(False)
                except Exception:
                    pass
            for Entry in [self._Path_Entry, self._Name_Entry]:
                try:
                    if Entry is not None:
                        Entry.SetBackgroundColour(_Color(self._Panel_Background_2, '#ffffff'))
                        Entry.SetForegroundColour(_Color(self._Foreground, '#000000'))
                        Entry.SetFont(_Font(self._Font_Size, 'normal', None))
                except Exception:
                    pass
            try:
                if self._Confirm_Button is not None:
                    self._Confirm_Button.configure(text=self._Confirm_Text)
                if self._Cancel_Button is not None:
                    self._Cancel_Button.configure(text=self._Cancel_Text)
            except Exception:
                pass
            self._Variable_Changed('_Status_Text')
            self._Variable_Changed('_Name_Text')
            self._Update_Path_Display()
            self._Update_Headings()
            self._Apply_Menu_Config()
            if self._Body is not None:
                self._Body.Layout()
            return True
        except Exception as E:
            self._Error(f'_Apply_Config -> {E}')
            return False

    def _Refresh_Nav(self, Preserve=True):
        try:
            Expanded = self._Nav_Expanded_Paths() if Preserve else []
            Selected = self._Current_Path
            self._Nav_Nodes = {}
            self._Nav_Roots = []
            self._Nav_Path = {}
            self._Nav_Loaded = set()
            Computer_Id = self._Add_Nav_Node(None, self._Computer_Text, self._Computer_Text, Open=True)
            Groups = self._Drive_Groups()
            for Group_Name, Drives in Groups.items():
                if len(Drives) <= 0:
                    continue
                Group_Id = self._Add_Nav_Node(Computer_Id, Group_Name, None, Open=True)
                for Drive in Drives:
                    self._Insert_Nav_Node(Group_Id, Drive['Path'], Drive['Name'])
            if Preserve:
                for Path in sorted(Expanded, key=lambda Value: len(str(Value))):
                    Id = self._Ensure_Nav_Path(Path)
                    if Id not in [None, False, '']:
                        self._Nav_Nodes[Id]['Open'] = True
                if Selected not in [None, False, '']:
                    self._Ensure_Nav_Path(Selected)
                    self._Select_Nav_Path(Selected)
            if self._Nav is not None:
                self._Nav.Refresh(False)
            return True
        except Exception as E:
            self._Error(f'_Refresh_Nav -> {E}')
            return False

    def _Add_Nav_Node(self, Parent, Text, Path, Open=False, Placeholder=False):
        try:
            Id = 'nav_' + str(len(self._Nav_Nodes))
            self._Nav_Nodes[Id] = {'Parent': Parent, 'Text': str(Text), 'Path': Path, 'Children': [], 'Open': bool(Open), 'Placeholder': bool(Placeholder)}
            self._Nav_Path[Id] = Path
            if Parent in [None, False, '']:
                self._Nav_Roots.append(Id)
            elif Parent in self._Nav_Nodes:
                self._Nav_Nodes[Parent]['Children'].append(Id)
            return Id
        except Exception:
            return None

    def _Refresh_Current_Nav(self):
        try:
            if self._Nav is None or self._Is_Computer_Path(self._Current_Path):
                return False
            Id = self._Find_Nav_Id(self._Current_Path)
            if Id not in [None, False, '']:
                self._Nav_Load_Node(Id, Force=True)
                self._Nav_Nodes[Id]['Open'] = True
                return True
            Parent = os.path.dirname(self._Current_Path)
            Parent_Id = self._Find_Nav_Id(Parent)
            if Parent_Id not in [None, False, '']:
                self._Nav_Load_Node(Parent_Id, Force=True)
                self._Nav_Nodes[Parent_Id]['Open'] = True
            return True
        except Exception:
            return False

    def _Nav_Expanded_Paths(self):
        try:
            Return = []
            for Id, Node in self._Nav_Nodes.items():
                Path = self._Nav_Path.get(Id, None)
                if Path not in [None, False, ''] and bool(Node.get('Open', False)):
                    Return.append(Path)
            return Return
        except Exception:
            return []

    def _Drive_Groups(self):
        try:
            if self._Root_Locked and self._Root_Path not in [False, None, '']:
                return {'Root': [{'Path': self._Root_Path, 'Name': os.path.basename(self._Root_Path) or self._Root_Path}]}
            if platform.system().lower() == 'windows':
                return self._Windows_Drives()
            return self._Unix_Drives()
        except Exception:
            return {'Internal Drives': [{'Path': os.path.abspath(os.sep), 'Name': os.path.abspath(os.sep)}]}

    def _Windows_Drives(self):
        Groups = {'Internal Drives': [], 'External Drives': [], 'Network Drives': []}
        try:
            import ctypes
            Kernel = ctypes.windll.kernel32
            for Letter in string.ascii_uppercase:
                Path = Letter + ':\\'
                if not os.path.exists(Path):
                    continue
                Type = Kernel.GetDriveTypeW(ctypes.c_wchar_p(Path))
                Name = Path
                Key = 'Internal Drives' if Type == 3 else 'External Drives' if Type in [2, 5] else 'Network Drives' if Type == 4 else 'Internal Drives'
                Groups[Key].append({'Path': Path, 'Name': Name})
        except Exception:
            for Letter in string.ascii_uppercase:
                Path = Letter + ':\\'
                if os.path.exists(Path):
                    Groups['Internal Drives'].append({'Path': Path, 'Name': Path})
        return Groups

    def _Unix_Drives(self):
        Groups = {'Internal Drives': [], 'External Drives': [], 'Network Drives': []}
        Root = os.path.abspath(os.sep)
        Home = os.path.expanduser('~')
        Groups['Internal Drives'].append({'Path': Root, 'Name': Root})
        if os.path.isdir(Home):
            Groups['Internal Drives'].append({'Path': Home, 'Name': 'Home'})
        for Base in ['/media', '/mnt', '/Volumes']:
            if not os.path.isdir(Base):
                continue
            try:
                for Name in sorted(os.listdir(Base)):
                    Path = os.path.join(Base, Name)
                    if os.path.isdir(Path):
                        Groups['External Drives'].append({'Path': Path, 'Name': Name})
            except Exception:
                pass
        return Groups

    def _Insert_Nav_Node(self, Parent, Path, Text):
        try:
            Id = self._Add_Nav_Node(Parent, Text, Path, Open=False, Placeholder=self._Has_Subdirectory(Path))
            return Id
        except Exception:
            return None

    def _Has_Subdirectory(self, Path):
        if not self._Path_Allowed(Path):
            return False
        try:
            with os.scandir(Path) as Scan:
                for Entry in Scan:
                    if Entry.is_dir(follow_symlinks=False) and self._Visible_Name(Entry.name):
                        return True
            return False
        except Exception:
            return False

    def _Nav_Open(self, Event=None):
        try:
            Id = getattr(Event, 'Id', self._Nav_Selected)
            self._Nav_Load_Node(Id, Force=False)
        except Exception as E:
            self._Error(f'_Nav_Open -> {E}')

    def _Nav_Click(self, Event=None):
        try:
            Id = getattr(Event, 'Id', self._Nav_Selected)
            Path = self._Nav_Path.get(Id, None)
            if self._Is_Computer_Path(Path):
                self.Open_Computer()
                return 'break'
            if Path not in [None, False, '']:
                self.Open(Path)
            return None
        except Exception as E:
            self._Error(f'_Nav_Click -> {E}')
            return None

    def _Nav_Load_Node(self, Id, Force=False):
        try:
            Path = self._Nav_Path.get(Id, None)
            if Path in [None, False, ''] or self._Is_Computer_Path(Path):
                return False
            if not self._Path_Allowed(Path):
                return False
            Node = self._Nav_Nodes.get(Id, None)
            if Node is None:
                return False
            if Id in self._Nav_Loaded and not Force:
                return True
            Items = []
            try:
                with os.scandir(Path) as Scan:
                    for Entry in Scan:
                        if Entry.is_dir(follow_symlinks=False) and self._Visible_Name(Entry.name):
                            Items.append((Entry.name.lower(), Entry.name, Entry.path))
            except Exception:
                return False
            Node['Children'] = []
            Node['Placeholder'] = False
            for Sort, Name, Child_Path in sorted(Items):
                self._Insert_Nav_Node(Id, Child_Path, Name)
            self._Nav_Loaded.add(Id)
            if self._Nav is not None:
                self._Nav.Refresh(False)
            return True
        except Exception:
            return False

    def _Nav_Double_Click(self, Event=None):
        try:
            Id = getattr(Event, 'Id', self._Nav_Selected)
            Path = self._Nav_Path.get(Id, None)
            if self._Is_Computer_Path(Path):
                self.Open_Computer()
            elif Path not in [None, False, '']:
                self.Open(Path)
        except Exception as E:
            self._Error(f'_Nav_Double_Click -> {E}')

    def _Find_Nav_Id(self, Path):
        try:
            if self._Is_Computer_Path(Path):
                for Id, Each_Path in self._Nav_Path.items():
                    if self._Is_Computer_Path(Each_Path):
                        return Id
                return None
            Path = os.path.abspath(Path)
            for Id, Each_Path in self._Nav_Path.items():
                if Each_Path in [None, False, ''] or self._Is_Computer_Path(Each_Path):
                    continue
                if os.path.abspath(Each_Path) == Path:
                    return Id
            return None
        except Exception:
            return None

    def _Ensure_Nav_Path(self, Path):
        try:
            if self._Is_Computer_Path(Path):
                return self._Find_Nav_Id(Path)
            Path = self._Normalize_Path(Path)
            if Path in [False, None, '']:
                return None
            Found = self._Find_Nav_Id(Path)
            if Found not in [None, False, '']:
                return Found
            Parent = os.path.dirname(Path)
            if Parent == Path:
                return None
            Parent_Id = self._Ensure_Nav_Path(Parent)
            if Parent_Id in [None, False, '']:
                return None
            self._Nav_Load_Node(Parent_Id, Force=False)
            return self._Find_Nav_Id(Path)
        except Exception:
            return None

    def _Select_Nav_Path(self, Path):
        try:
            Id = self._Find_Nav_Id(Path)
            if Id not in [None, False, '']:
                self._Open_Nav_To_Id(Id)
                self._Nav_Selected = Id
                self._Scroll_Nav_To_Id(Id)
                if self._Nav is not None:
                    self._Nav.Refresh(False)
                return True
            return False
        except Exception:
            return False

    def _Open_Nav_To_Id(self, Id):
        try:
            Current = Id
            while Current not in [None, False, ''] and Current in self._Nav_Nodes:
                Node = self._Nav_Nodes.get(Current, {})
                self._Nav_Load_Node(Current, Force=False)
                Node['Open'] = True
                Current = Node.get('Parent', None)
            return True
        except Exception:
            return False

    def _Scroll_Nav_To_Id(self, Id):
        try:
            if self._Nav is None:
                return False
            Rows = self._Nav._Visible_Rows()
            Index = None
            for Row_Index, Pair in enumerate(Rows):
                if Pair[0] == Id:
                    Index = Row_Index
                    break
            if Index is None:
                return False
            Row_Top = Index * 26
            Size = self._Nav.GetClientSize()
            if Row_Top < self._Nav.Scroll:
                self._Nav.Scroll = Row_Top
            elif Row_Top + 26 > self._Nav.Scroll + max(1, Size.height):
                self._Nav.Scroll = Row_Top + 26 - max(1, Size.height)
            self._Nav._Clamp()
            return True
        except Exception:
            return False

    def _Load_Current(self):
        try:
            if self._Is_Computer_Path(self._Current_Path):
                self._Items = self._Drive_Items()
            else:
                self._Items = self._Read_Items(self._Current_Path)
            self._Items = self._Sort_Items(self._Items)
            if self._Content is not None:
                self._Content.Scroll = 0
            self._Render_Content()
            self._Update_Status()
            return True
        except Exception as E:
            self._Error(f'_Load_Current -> {E}')

    def _Read_Items(self, Path):
        if not self._Path_Allowed(Path):
            return []
        Items = []
        try:
            with os.scandir(Path) as Scan:
                for Entry in Scan:
                    if not self._Visible_Name(Entry.name) or not self._Path_Allowed(Entry.path):
                        continue
                    try:
                        Stat = Entry.stat(follow_symlinks=False)
                        Is_Dir = Entry.is_dir(follow_symlinks=False)
                        Ext = '' if Is_Dir else os.path.splitext(Entry.name)[1].lower().lstrip('.')
                        Type = 'Folder' if Is_Dir else Ext.upper() if Ext else 'File'
                        Size = 0 if Is_Dir else int(Stat.st_size)
                        Items.append({'Name': Entry.name, 'Path': Entry.path, 'Is_Dir': Is_Dir, 'Type': Type, 'Size': Size, 'Modified': float(Stat.st_mtime)})
                    except Exception:
                        pass
        except Exception as E:
            self._Error(f'_Read_Items -> {E}')
        return Items

    def _Visible_Name(self, Name):
        try:
            if self._Show_Hidden:
                return True
            return not str(Name).startswith('.')
        except Exception:
            return True

    def _Sort_Items(self, Items):
        try:
            Key = str(self._Sort_By).lower()
            Directories = [Item for Item in Items if Item['Is_Dir']]
            Files = [Item for Item in Items if not Item['Is_Dir']]
            def Sort_Key(Item):
                if Key == 'date':
                    return Item['Modified']
                if Key == 'size':
                    return Item['Size']
                if Key == 'type':
                    return (Item['Type'].lower(), Item['Name'].lower())
                return Item['Name'].lower()
            Directories = sorted(Directories, key=Sort_Key, reverse=bool(self._Sort_Reverse))
            Files = sorted(Files, key=Sort_Key, reverse=bool(self._Sort_Reverse))
            return Directories + Files
        except Exception:
            return Items

    def _Render_Content(self):
        try:
            if self._Content is not None:
                self._Content._Clamp()
                self._Content.Refresh(False)
            self._Update_Status()
            return True
        except Exception as E:
            self._Error(f'_Render_Content -> {E}')

    def _Render_List(self):
        try:
            self._Update_Headings()
            if self._Content is not None:
                self._Content.Refresh(False)
            return True
        except Exception as E:
            self._Error(f'_Render_List -> {E}')

    def _Render_Computer(self):
        try:
            if self._Content is not None:
                self._Content.Refresh(False)
            return True
        except Exception as E:
            self._Error(f'_Render_Computer -> {E}')
            return False

    def _Render_Tiles(self):
        try:
            if self._Content is not None:
                self._Content.Refresh(False)
            return True
        except Exception as E:
            self._Error(f'_Render_Tiles -> {E}')

    def _Icon_Bitmap(self, Kind, Size=20):
        try:
            Key = str(Kind) + '_' + str(Size) + '_' + str(self._Folder_Color) + '_' + str(self._File_Color) + '_' + str(self._Accent)
            if Key in self._Image_Refs:
                return self._Image_Refs[Key]
            Size = int(Size)
            if PIL_Image is None or PIL_ImageDraw is None:
                return None
            Image = PIL_Image.new('RGBA', (Size, Size), (0, 0, 0, 0))
            Draw = PIL_ImageDraw.Draw(Image)
            if Kind == 'Folder':
                self._Draw_Folder(Draw, Size)
            elif Kind == 'Drive':
                self._Draw_Drive(Draw, Size)
            else:
                self._Draw_File(Draw, Size)
            Bitmap = UI.Bitmap.FromBufferRGBA(Size, Size, Image.tobytes())
            self._Image_Refs[Key] = Bitmap
            return Bitmap
        except Exception:
            return None

    def _Item_Bitmap(self, Item, Size=20):
        try:
            if Item.get('Is_Drive', False):
                return self._Icon_Bitmap('Drive', Size)
            if Item.get('Is_Dir', False):
                return self._Icon_Bitmap('Folder', Size)
            Path = self._Image_Thumbnail_Path(Item.get('Path', ''))
            if Path not in [False, None, '']:
                Bitmap = self._Thumbnail_Bitmap(Path, Size)
                if Bitmap is not None:
                    return Bitmap
            return self._Icon_Bitmap('File', Size)
        except Exception:
            return self._Icon_Bitmap('File', Size)

    def _Image_Thumbnail_Path(self, Path):
        try:
            if not bool(self._Show_Thumbnails):
                return False
            Path = os.path.abspath(str(Path or ''))
            if not os.path.isfile(Path):
                return False
            Ext = os.path.splitext(Path)[1].lower().lstrip('.')
            Extensions = self._Thumbnail_Extensions if isinstance(self._Thumbnail_Extensions, (list, tuple, set)) else str(self._Thumbnail_Extensions).split(',')
            Allowed = [str(Each).lower().lstrip('.').strip() for Each in Extensions]
            return Path if Ext in Allowed else False
        except Exception:
            return False

    def _Thumbnail_Bitmap(self, Path, Size=48):
        if not self._Path_Allowed(Path):
            return None
        try:
            if PIL_Image is None:
                return None
            Size = int(Size)
            Modified = os.path.getmtime(Path) if os.path.exists(Path) else 0
            Key = 'Thumbnail_' + str(Size) + '_' + str(Modified) + '_' + str(Path)
            if Key in self._Image_Refs:
                return self._Image_Refs[Key]
            with PIL_Image.open(Path) as Source:
                try:
                    Source.draft('RGBA', (Size, Size))
                except Exception:
                    pass
                Image = Source.convert('RGBA')
                Image.thumbnail((Size, Size), self._Thumbnail_Filter())
                Thumb = PIL_Image.new('RGBA', (Size, Size), (0, 0, 0, 0))
                X = int((Size - Image.size[0]) / 2)
                Y = int((Size - Image.size[1]) / 2)
                Thumb.paste(Image, (X, Y), Image)
            Bitmap = UI.Bitmap.FromBufferRGBA(Size, Size, Thumb.tobytes())
            self._Image_Refs[Key] = Bitmap
            self._Trim_Thumbnail_Cache()
            return Bitmap
        except Exception:
            return None

    def _Thumbnail_Filter(self):
        try:
            Resampling = getattr(PIL_Image, 'Resampling', PIL_Image)
            return getattr(Resampling, 'LANCZOS', getattr(PIL_Image, 'LANCZOS', 1))
        except Exception:
            return 1

    def _Trim_Thumbnail_Cache(self):
        try:
            Keys = [Key for Key in self._Image_Refs if str(Key).startswith('Thumbnail_')]
            while len(Keys) > 384:
                Key = Keys.pop(0)
                self._Image_Refs.pop(Key, None)
            return True
        except Exception:
            return False

    def _Icon(self, Kind, Size=20):
        return self._Icon_Bitmap(Kind, Size)

    def _Draw_Folder(self, Draw, Size):
        Scale = Size / 48.0
        X1 = int(5 * Scale)
        Y1 = int(14 * Scale)
        X2 = int(43 * Scale)
        Y2 = int(39 * Scale)
        Tab_X2 = int(22 * Scale)
        Tab_Y1 = int(9 * Scale)
        Tab_Y2 = int(17 * Scale)
        Draw.rounded_rectangle([X1, Tab_Y1, Tab_X2, Tab_Y2], radius=max(1, int(3 * Scale)), fill='#F7C948', outline='#D6A20D')
        Draw.rounded_rectangle([X1, Y1, X2, Y2], radius=max(2, int(5 * Scale)), fill=self._Folder_Color, outline='#D6A20D')
        Draw.rectangle([X1 + 2, Y1, X2 - 2, Y1 + int(5 * Scale)], fill='#FFD966')

    def _Draw_File(self, Draw, Size):
        Scale = Size / 48.0
        X1 = int(12 * Scale)
        Y1 = int(6 * Scale)
        X2 = int(36 * Scale)
        Y2 = int(42 * Scale)
        Fold = int(9 * Scale)
        Draw.rounded_rectangle([X1, Y1, X2, Y2], radius=max(1, int(3 * Scale)), fill='#FFFFFF', outline='#8AB8E8')
        Draw.polygon([(X2 - Fold, Y1), (X2, Y1 + Fold), (X2 - Fold, Y1 + Fold)], fill='#D7E9FA', outline='#8AB8E8')
        Draw.rectangle([X1 + int(5 * Scale), Y1 + int(18 * Scale), X2 - int(5 * Scale), Y1 + int(20 * Scale)], fill=self._File_Color)
        Draw.rectangle([X1 + int(5 * Scale), Y1 + int(24 * Scale), X2 - int(6 * Scale), Y1 + int(26 * Scale)], fill='#B5CDE8')
        Draw.rectangle([X1 + int(5 * Scale), Y1 + int(30 * Scale), X2 - int(8 * Scale), Y1 + int(32 * Scale)], fill='#B5CDE8')

    def _Draw_Drive(self, Draw, Size):
        Scale = Size / 48.0
        Draw.rounded_rectangle([int(7 * Scale), int(13 * Scale), int(41 * Scale), int(36 * Scale)], radius=max(2, int(5 * Scale)), fill='#E5E7EB', outline='#8A8F98')
        Draw.rectangle([int(10 * Scale), int(27 * Scale), int(38 * Scale), int(30 * Scale)], fill='#C7CCD4')
        Draw.ellipse([int(32 * Scale), int(18 * Scale), int(37 * Scale), int(23 * Scale)], fill=self._Accent)

    def _Item_Tags(self, Path, Is_Dir):
        try:
            if Path in self._Selected:
                return ('Selected',)
            return ('Folder',) if Is_Dir else ('File',)
        except Exception:
            return ('File',)

    def _Tile_Name(self, Name):
        try:
            Name = str(Name)
            if len(Name) <= 26:
                return Name
            return Name[:23] + '...'
        except Exception:
            return str(Name)

    def _Size_Text(self, Size, Is_Dir=False):
        try:
            if Is_Dir:
                return ''
            Size = float(Size)
            Units = ['B', 'KB', 'MB', 'GB', 'TB']
            Index = 0
            while Size >= 1024 and Index < len(Units) - 1:
                Size /= 1024.0
                Index += 1
            if Index == 0:
                return str(int(Size)) + ' B'
            return str(round(Size, 1)) + ' ' + Units[Index]
        except Exception:
            return ''

    def _Date_Text(self, Value):
        try:
            return time.strftime('%Y-%m-%d %H:%M', time.localtime(float(Value)))
        except Exception:
            return ''

    def _Event_Position(self, Event):
        try:
            Position = Event.GetPosition()
            if isinstance(Event, UI.ContextMenuEvent):
                if Position.x < 0 or Position.y < 0:
                    Position = UI.GetMousePosition()
                if self._Content is not None:
                    Client = self._Content.ScreenToClient(Position)
                    return int(Client.x), int(Client.y)
            X = int(Position.x)
            Y = int(Position.y)
            if X < 0 or Y < 0:
                Screen = UI.GetMousePosition()
                if self._Content is not None:
                    Client = self._Content.ScreenToClient(Screen)
                    return int(Client.x), int(Client.y)
            return X, Y
        except Exception:
            try:
                Screen = UI.GetMousePosition()
                if self._Content is not None:
                    Client = self._Content.ScreenToClient(Screen)
                    return int(Client.x), int(Client.y)
            except Exception:
                pass
            return int(getattr(Event, 'x', 0)), int(getattr(Event, 'y', 0))

    def _Content_Click(self, Event):
        try:
            X, Y = self._Event_Position(Event)
            Region = self._Content.identify_region(X, Y)
            if Region == 'heading':
                self._Heading_Click(X)
                return None
            Path = self._Content._Path_At(X, Y)
            if Path in [None, False, '']:
                self._Clear_Selection()
                return 'break'
            self._Select_Path(Path, Toggle=self._Ctrl(Event))
            return 'break'
        except Exception as E:
            self._Error(f'_Content_Click -> {E}')
            return 'break'

    def _Content_Double_Click(self, Event):
        try:
            X, Y = self._Event_Position(Event)
            Region = self._Content.identify_region(X, Y)
            if Region == 'heading':
                return None
            Path = self._Content._Path_At(X, Y)
            if Path not in [None, False, '']:
                Now = time.time()
                if getattr(self._Content, 'Last_Opened_Time', 0) <= 0 or Now - self._Content.Last_Opened_Time > 0.55:
                    self._Content.Last_Opened_Time = Now
                    self._Open_Path(Path)
            return 'break'
        except Exception as E:
            self._Error(f'_Content_Double_Click -> {E}')
            return 'break'

    def _Content_Right_Click(self, Event):
        try:
            X, Y = self._Event_Position(Event)
            Path = self._Content._Path_At(X, Y)
            Background = Path in [None, False, '']
            if Background:
                self._Clear_Selection()
            elif Path not in self._Selected:
                self._Select_Path(Path, Toggle=False)
            self._Show_Menu(Event, Background=Background)
            return 'break'
        except Exception as E:
            self._Error(f'_Content_Right_Click -> {E}')
            return 'break'

    def _Tile_Click(self, Event):
        try:
            X, Y = self._Event_Position(Event)
            Path = self._Tile_Path(X, Y)
            if Path in [None, False, '']:
                self._Clear_Selection()
                return 'break'
            self._Select_Path(Path, Toggle=self._Ctrl(Event))
            return 'break'
        except Exception as E:
            self._Error(f'_Tile_Click -> {E}')
            return 'break'

    def _Tile_Double_Click(self, Event):
        try:
            X, Y = self._Event_Position(Event)
            Path = self._Tile_Path(X, Y)
            if Path not in [None, False, '']:
                self._Open_Path(Path)
            return 'break'
        except Exception as E:
            self._Error(f'_Tile_Double_Click -> {E}')
            return 'break'

    def _Tile_Right_Click(self, Event):
        try:
            X, Y = self._Event_Position(Event)
            Path = self._Tile_Path(X, Y)
            Background = Path in [None, False, '']
            if Background:
                self._Clear_Selection()
            elif Path not in self._Selected:
                self._Select_Path(Path, Toggle=False)
            self._Show_Menu(Event, Background=Background)
            return 'break'
        except Exception as E:
            self._Error(f'_Tile_Right_Click -> {E}')
            return 'break'

    def _Tile_Path(self, X, Y):
        try:
            if self._Content is not None:
                Size = self._Content.GetClientSize()
                Width = max(1, Size.width - 10)
                Point_Y = int(Y) + int(getattr(self._Content, 'Scroll', 0))
                if self._Is_Computer_Path(self._Current_Path):
                    return self._Computer_Path_At(int(X), Point_Y, Width)
                return self._Tile_Path_At(int(X), Point_Y, Width)
            return None
        except Exception:
            return None

    def _Ctrl(self, Event):
        try:
            if hasattr(Event, 'ControlDown') and Event.ControlDown():
                return True
            return bool(int(getattr(Event, 'state', 0)) & 0x0004)
        except Exception:
            return False

    def _Can_Multi(self):
        try:
            if self._Select in [None, False, '']:
                return False
            Select = str(self._Select).lower()
            return bool(self._Multi_Select or Select in ['files', 'folders', 'multi', 'any_multi', 'many'])
        except Exception:
            return False

    def _Multi_Output(self):
        try:
            if self._Select in [None, False, '']:
                return False
            Select = str(self._Select).lower()
            return bool(self._Multi_Select or Select in ['files', 'folders', 'multi', 'any_multi', 'many'])
        except Exception:
            return False

    def _Select_Path(self, Path, Toggle=False):
        try:
            if Path in [None, False, '']:
                return False
            if Toggle and self._Can_Multi():
                if Path in self._Selected:
                    self._Selected.remove(Path)
                else:
                    self._Selected.append(Path)
            else:
                self._Selected = [Path]
            self._Update_Name_Display()
            self._Render_Content()
            self._Fire('select', Path=Path, Selection=self.Selection())
            return True
        except Exception as E:
            self._Error(f'_Select_Path -> {E}')
            return False

    def _Clear_Selection(self):
        try:
            if len(self._Selected) <= 0:
                return False
            self._Selected = []
            self._Update_Name_Display()
            self._Render_Content()
            self._Fire('select', Selection=[])
            return True
        except Exception:
            return False

    def _Select_All(self):
        try:
            if not self._Can_Multi():
                return 'break'
            self._Selected = [Item['Path'] for Item in self._Items if self._Allowed_Selection(Item['Path'])]
            self._Update_Name_Display()
            self._Render_Content()
            self._Fire('select', Selection=self.Selection())
            return 'break'
        except Exception as E:
            self._Error(f'_Select_All -> {E}')
            return 'break'

    def _Update_Name_Display(self):
        try:
            Count = len(self._Selected)
            if Count <= 0:
                self._Name_Variable.set('')
            elif Count == 1:
                self._Name_Variable.set(os.path.basename(self._Selected[0]))
            else:
                self._Name_Variable.set(str(Count) + ' items selected')
            return True
        except Exception:
            return False

    def _Allowed_Selection(self, Path):
        if not self._Path_Allowed(Path):
            return False
        try:
            if self._Select in [None, False, '']:
                return False
            Select = str(self._Select).lower()
            Is_Dir = os.path.isdir(Path)
            if Select in ['folder', 'folders']:
                return Is_Dir
            if Select in ['file', 'files']:
                return os.path.isfile(Path) and self._Extension_Allowed(Path)
            return True
        except Exception:
            return False

    def _Extension_Allowed(self, Path):
        try:
            Extensions = self._File_Extensions
            if Extensions in [False, None, ''] or len(Extensions) <= 0:
                return True
            Ext = os.path.splitext(Path)[1].lower().lstrip('.')
            Clean = [str(Each).lower().lstrip('.') for Each in Extensions]
            return Ext in Clean
        except Exception:
            return True

    def _Open_Path(self, Path):
        try:
            if os.path.isdir(Path):
                return self.Open(Path)
            if self._Allowed_Selection(Path):
                self._Select_Path(Path)
                return self._Confirm()
            if self._Allow_System_Open:
                return self._System_Open(Path)
            return False
        except Exception as E:
            self._Error(f'_Open_Path -> {E}')
            return False

    def _Open_Selected(self):
        try:
            if len(self._Selected) <= 0:
                return False
            return self._Open_Path(self._Selected[0])
        except Exception as E:
            self._Error(f'_Open_Selected -> {E}')

    def _System_Open(self, Path):
        if not self._Path_Allowed(Path):
            return False
        if _Base == 'WB':
            try:
                self._GUI.Download(Path)
                return True
            except Exception as E:
                self._Error(f'_System_Open -> {E}')
                return False
        try:
            if platform.system().lower() == 'windows':
                os.startfile(Path)
            elif platform.system().lower() == 'darwin':
                subprocess.Popen(['open', Path])
            else:
                subprocess.Popen(['xdg-open', Path])
            return True
        except Exception as E:
            self._Error(f'_System_Open -> {E}')
            return False

    def _Confirm(self):
        try:
            Selection = [Path for Path in self._Selected if self._Allowed_Selection(Path)]
            if len(Selection) <= 0 and str(self._Select).lower() in ['folder', 'folders', 'any', 'all'] and self._Allowed_Selection(self._Current_Path):
                Selection = [self._Current_Path]
            Event = self._Fire('confirm', Path=Selection[0] if len(Selection) > 0 else None, Selection=Selection)
            if self._Close_On_Confirm:
                self.Hide()
            return Event
        except Exception as E:
            self._Error(f'_Confirm -> {E}')

    def _Cancel(self):
        try:
            self._Fire('cancel')
            return True
        except Exception as E:
            self._Error(f'_Cancel -> {E}')

    def _Go_Back(self):
        try:
            if len(self._History) <= 0:
                return False
            Path = self._History.pop()
            if self._Current_Path not in [False, None, '']:
                self._Future.append(self._Current_Path)
            return self.Open(Path, Push=False)
        except Exception as E:
            self._Error(f'_Go_Back -> {E}')

    def _Go_Up(self):
        try:
            if self._Is_Computer_Path(self._Current_Path):
                return 'break'
            Parent = os.path.dirname(os.path.abspath(self._Current_Path))
            if Parent == self._Current_Path:
                self.Open_Computer()
                return 'break'
            if not self._Allow_Back:
                return 'break'
            self.Open(Parent)
            return 'break'
        except Exception as E:
            self._Error(f'_Go_Up -> {E}')
            return 'break'

    def _Toggle_View(self):
        try:
            self._View = 'Tiles' if self._View == 'List' else 'List'
            self._Update_View_Button()
            self._Render_Content()
            return True
        except Exception as E:
            self._Error(f'_Toggle_View -> {E}')

    def _Update_View_Button(self):
        try:
            if self._View_Button is not None:
                self._View_Button.configure(text='List' if self._View == 'Tiles' else 'Tiles')
            return True
        except Exception:
            return False

    def _Sort_Menu(self):
        try:
            if self._Sort_Context is None:
                self._Build_Context_Menu()
            self._Apply_Menu_Config()
            self._Sort_Context.Set(self._Sort_Menu_Layout())
            self._Sort_Context.Open(Widget=self._Sort_Button)
            return True
        except Exception as E:
            self._Error(f'_Sort_Menu -> {E}')

    def _Sort_Click(self, Name):
        try:
            if self._Sort_By == Name:
                self._Sort_Reverse = not self._Sort_Reverse
            else:
                self._Sort_By = Name
                self._Sort_Reverse = False
            self._Items = self._Sort_Items(self._Items)
            self._Update_Headings()
            self._Render_Content()
            return True
        except Exception as E:
            self._Error(f'_Sort_Click -> {E}')

    def _Heading_Text(self, Name):
        try:
            Arrow = ' ↓' if self._Sort_Reverse else ' ↑'
            return Name + Arrow if self._Sort_By == Name else Name
        except Exception:
            return Name

    def _Update_Headings(self):
        try:
            if self._Content is None:
                return False
            self._Content.heading('#0', text=self._Heading_Text('Name'), command=lambda: self._Sort_Click('Name'))
            self._Content.heading('Type', text=self._Heading_Text('Type'), command=lambda: self._Sort_Click('Type'))
            self._Content.heading('Size', text=self._Heading_Text('Size'), command=lambda: self._Sort_Click('Size'))
            self._Content.heading('Modified', text=self._Heading_Text('Date'), command=lambda: self._Sort_Click('Date'))
            return True
        except Exception:
            return False

    def _Heading_Click(self, X):
        try:
            Size = self._Content.GetClientSize()
            Type_X = max(260, Size.width - 400)
            Size_X = Type_X + 130
            Date_X = Size_X + 105
            if X >= Date_X:
                self._Sort_Click('Date')
            elif X >= Size_X:
                self._Sort_Click('Size')
            elif X >= Type_X:
                self._Sort_Click('Type')
            else:
                self._Sort_Click('Name')
            return True
        except Exception:
            return False

    def _Show_Menu(self, Event, Background=False):
        try:
            if self._Menu is None:
                self._Build_Context_Menu()
            self._Menu.Set(self._Context_Menu_Layout(Background=Background))
            X, Y = self._Menu_Position(Event)
            return self._Menu.Open(Left=X, Top=Y)
        except Exception as E:
            self._Error(f'_Show_Menu -> {E}')
            return False

    def _Menu_Position(self, Event=None):
        try:
            if Event is not None and hasattr(Event, 'GetPosition'):
                Position = Event.GetPosition()
                if isinstance(Event, UI.ContextMenuEvent):
                    if Position.x >= 0 and Position.y >= 0:
                        return int(Position.x), int(Position.y)
                    Mouse = UI.GetMousePosition()
                    return int(Mouse.x), int(Mouse.y)
                Widget = Event.GetEventObject() if hasattr(Event, 'GetEventObject') else None
                if isinstance(Widget, UI.Window):
                    Screen = Widget.ClientToScreen(Position)
                    return int(Screen.x), int(Screen.y)
            Mouse = UI.GetMousePosition()
            return int(Mouse.x), int(Mouse.y)
        except Exception:
            Mouse = UI.GetMousePosition()
            return int(Mouse.x), int(Mouse.y)

    def _New_Folder(self):
        try:
            if not self._Allow_New_Folder:
                return False
            Folder = self._Current_Folder()
            if Folder in [False, None, '']:
                return False
            Name = self._Ask_Text('New Folder', 'Folder name:', self._Default_Folder_Name)
            Name = self._Clean_File_Name(Name)
            if Name in [None, False, '']:
                return False
            Path = self._Unique_Path(os.path.join(Folder, Name))
            if (not self._Path_Allowed(Path)):
                return False
            os.makedirs(Path, exist_ok=False)
            self._Load_Current()
            self._Refresh_Current_Nav()
            self._Ensure_Nav_Path(Path)
            self._Select_Path(Path)
            return True
        except Exception as E:
            self._Error(f'_New_Folder -> {E}')

    def _New_File(self):
        try:
            if not self._Allow_New_File:
                return False
            Folder = self._Current_Folder()
            if Folder in [False, None, '']:
                return False
            Name = self._Ask_Text('New File', 'File name:', self._Default_File_Name)
            Name = self._Clean_File_Name(Name)
            if Name in [None, False, '']:
                return False
            Path = self._Unique_Path(os.path.join(Folder, Name))
            if not self._Path_Allowed(Path):
                return False
            with open(Path, 'x', encoding='utf-8') as File:
                File.write('')
            self._Load_Current()
            self._Select_Path(Path)
            return True
        except Exception as E:
            self._Error(f'_New_File -> {E}')

    def _Rename_Selected(self):
        try:
            if not self._Allow_Rename or len(self._Selected) != 1:
                return False
            Old_Path = self._Selected[0]
            Name = self._Ask_Text('Rename', 'New name:', os.path.basename(Old_Path))
            Name = self._Clean_File_Name(Name)
            if Name in [None, False, '']:
                return False
            New_Path = os.path.join(os.path.dirname(Old_Path), Name)
            if os.path.abspath(New_Path) == os.path.abspath(Old_Path):
                return False
            if not self._Can_Change(Old_Path) or not self._Can_Change(New_Path):
                return False
            if os.path.lexists(New_Path):
                self._Message('Rename', 'A file or folder with that name already exists.')
                return False
            os.rename(Old_Path, New_Path)
            self._Load_Current()
            self._Refresh_Current_Nav()
            self._Select_Path(New_Path)
            return True
        except Exception as E:
            self._Error(f'_Rename_Selected -> {E}')

    def _Stage_Selection(self, Mode, Allowed):
        if Allowed and self._Selected and all(self._Path_Allowed(Item) for Item in self._Selected):
            self._GUI._File_Clipboard = dict(Mode=Mode, Paths=list(self._Selected))
        return "break"

    def _Copy_Selected(self):
        return self._Stage_Selection("Copy", self._Allow_Copy)

    def _Cut_Selected(self):
        return self._Stage_Selection("Cut", self._Allow_Cut)

    def _Paste(self):
        try:
            if not self._Allow_Paste:
                return 'break'
            Folder = self._Current_Folder()
            if Folder in [False, None, '']:
                return 'break'
            Paths = self._GUI._File_Clipboard.get('Paths', [])
            Mode = self._GUI._File_Clipboard.get('Mode', None)
            if len(Paths) <= 0:
                return 'break'
            Destinations = []
            for Source in list(Paths):
                if not os.path.exists(Source):
                    continue
                Destination = self._Unique_Path(os.path.join(Folder, os.path.basename(Source)))
                if not self._Can_Paste_Source(Source, Destination):
                    continue
                if Mode == 'Cut':
                    shutil.move(Source, Destination)
                elif os.path.isdir(Source):
                    # Do not follow nested links out of a locked folder during a copy.
                    shutil.copytree(Source, Destination, symlinks=bool(self._Root_Locked))
                else:
                    shutil.copy2(Source, Destination)
                Destinations.append(Destination)
            if Mode == 'Cut':
                self._GUI._File_Clipboard = {'Mode': None, 'Paths': []}
            self._Load_Current()
            self._Refresh_Current_Nav()
            self._Selected = []
            for Path in Destinations:
                if self._Allowed_Selection(Path) or os.path.isdir(Path):
                    self._Selected.append(Path)
            self._Update_Name_Display()
            self._Render_Content()
            return 'break'
        except Exception as E:
            self._Error(f'_Paste -> {E}')
            return 'break'

    def _Delete_Selected(self):
        # Operate only on the exact selection that the user reviewed.
        try:
            Items = tuple(self._Selected)
            if not self._Allow_Delete or not Items or not all(self._Can_Change(Item) for Item in Items):
                return "break"
            if not self._Ask_Yes_No("Delete", f"Delete {len(Items)} selected item(s)?"):
                return "break"
            for Item in Items:
                if not self._Allow_Delete or not self._Can_Change(Item):
                    break
                Target = File_Path(Item)
                if Target.is_symlink() or Target.is_file():
                    Target.unlink()
                elif Target.is_dir():
                    shutil.rmtree(Target)
            self._Selected = []
            self._Update_Name_Display()
            self._Load_Current()
            self._Refresh_Current_Nav()
        except Exception as Error:
            self._Error(f"_Delete_Selected -> {Error}")
        return "break"

    def _Copy_Path(self):
        try:
            Text = os.linesep.join(self._Selected if len(self._Selected) > 0 else [self._Current_Path])
            if UI.TheClipboard.Open():
                UI.TheClipboard.SetData(UI.TextDataObject(Text))
                UI.TheClipboard.Close()
            return True
        except Exception as E:
            self._Error(f'_Copy_Path -> {E}')

    def _Unique_Path(self, Path):
        try:
            if not os.path.lexists(Path):
                return Path
            Base, Ext = os.path.splitext(Path)
            Index = 1
            while True:
                Candidate = Base + ' (' + str(Index) + ')' + Ext
                if not os.path.lexists(Candidate):
                    return Candidate
                Index += 1
        except Exception:
            return Path

    def _Current_Folder(self):
        try:
            if self._Is_Computer_Path(self._Current_Path):
                return False
            Path = self._Normalize_Path(self._Current_Path)
            if Path in [False, None, ''] or not os.path.isdir(Path):
                return False
            if not self._Path_Allowed(Path):
                return False
            return Path
        except Exception:
            return False

    def _Clean_File_Name(self, Name):
        try:
            Text = str(Name or '').strip()
            for Character in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
                Text = Text.replace(Character, '')
            return '' if Text.strip() in ('.','..') else Text.strip()
        except Exception:
            return ''

    def _Can_Paste_Source(self, Source, Destination):
        if not Source or not Destination:
            return False
        try:
            if not all(self._Can_Change(Item) for Item in (Source, Destination)):
                return False
            Original = File_Path(Source).resolve(strict=True)
            Target = File_Path(Destination).resolve()
            return Target != Original and not (Original.is_dir() and Target.is_relative_to(Original))
        except (OSError, RuntimeError, TypeError, ValueError):
            return False

    def _Ask_Text(self, Title, Prompt, Default=''):
        try:
            return self._Mini_Dialog(Title, Prompt, Default=Default, Mode='Text')
        except Exception:
            return None

    def _Ask_Yes_No(self, Title, Text):
        try:
            return bool(self._Mini_Dialog(Title, Text, Default='', Mode='Confirm'))
        except Exception:
            return False

    def _Message(self, Title, Text):
        try:
            self._Mini_Dialog(Title, Text, Default='', Mode='Message')
            return True
        except Exception:
            return False

    def _Mini_Dialog(self, Title, Text, Default='', Mode='Text'):
        try:
            Parent = self._Widget if self._Widget is not None else self._Get_Parent()
            Dialog = UI.Dialog(Parent, title=str(Title), style=UI.DEFAULT_DIALOG_STYLE)
            Dialog.SetBackgroundColour(_Color(self._Background, '#f3f3f3'))
            Dialog.SetFont(_Font(self._Font_Size, 'normal', None))
            Sizer = UI.BoxSizer(UI.VERTICAL)
            Dialog.SetSizer(Sizer)
            Title_Label = UI.StaticText(Dialog, label=str(Title))
            Title_Label.SetForegroundColour(_Color(self._Foreground, '#000000'))
            Title_Label.SetFont(_Font(self._Font_Size + 2, 'bold', None))
            Text_Label = UI.StaticText(Dialog, label=str(Text))
            Text_Label.SetForegroundColour(_Color(self._Muted_Foreground, '#666666'))
            Text_Label.Wrap(380)
            Entry = None
            if Mode == 'Text':
                Entry = UI.TextCtrl(Dialog, value=str(Default), style=UI.BORDER_SIMPLE | UI.TE_PROCESS_ENTER)
                Entry.SetBackgroundColour(_Color(self._Panel_Background_2, '#ffffff'))
                Entry.SetForegroundColour(_Color(self._Foreground, '#000000'))
                Entry.SetFont(_Font(self._Font_Size, 'normal', None))
            Button_Sizer = UI.BoxSizer(UI.HORIZONTAL)
            Result = {'Value': None}
            def Finish(Value):
                Result['Value'] = Value
                Dialog.EndModal(UI.ID_OK)
            Sizer.Add(Title_Label, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP, 18)
            Sizer.Add(Text_Label, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP, 18)
            if Entry is not None:
                Sizer.Add(Entry, 0, UI.EXPAND | UI.LEFT | UI.RIGHT | UI.TOP, 18)
            Sizer.Add(Button_Sizer, 0, UI.ALIGN_RIGHT | UI.ALL, 14)
            if Mode == 'Message':
                Ok = UI.Button(Dialog, label='OK')
                Ok.Bind(UI.EVT_BUTTON, lambda Event: Finish(True))
                Button_Sizer.Add(Ok, 0, UI.LEFT, 6)
            elif Mode == 'Confirm':
                Cancel = UI.Button(Dialog, label='Cancel')
                Delete = UI.Button(Dialog, label='Delete')
                Cancel.Bind(UI.EVT_BUTTON, lambda Event: Finish(False))
                Delete.Bind(UI.EVT_BUTTON, lambda Event: Finish(True))
                Button_Sizer.Add(Cancel, 0, UI.LEFT, 6)
                Button_Sizer.Add(Delete, 0, UI.LEFT, 6)
            else:
                Cancel = UI.Button(Dialog, id=UI.ID_CANCEL, label='Cancel')
                Ok = UI.Button(Dialog, id=UI.ID_OK, label='OK')
                Cancel.Bind(UI.EVT_BUTTON, lambda Event: Finish(None))
                Ok.Bind(UI.EVT_BUTTON, lambda Event: Finish(Entry.GetValue()))
                Entry.Bind(UI.EVT_TEXT_ENTER, lambda Event: Finish(Entry.GetValue()))
                Button_Sizer.Add(Cancel, 0, UI.LEFT, 6)
                Button_Sizer.Add(Ok, 0, UI.LEFT, 6)
                Dialog.SetDefaultItem(Ok)
                Entry.SetSelection(-1, -1)
            Dialog.SetMinSize((430, 205))
            Dialog.Fit()
            Dialog.CentreOnParent()
            if Entry is not None:
                Entry.SetFocus()
            Dialog.Raise()
            Dialog.ShowModal()
            Value = Result['Value']
            Dialog.Destroy()
            return Value
        except Exception as E:
            self._Error(f'_Mini_Dialog -> {E}')
            return None

    def _Update_Status(self):
        try:
            Count = len(self._Items)
            Selected = len(self._Selected)
            if self._Is_Computer_Path(self._Current_Path):
                self._Status_Variable.set(str(Count) + ' drive(s)' + (', ' + str(Selected) + ' selected' if Selected > 0 else ''))
            elif Selected > 0:
                self._Status_Variable.set(str(Selected) + ' selected, ' + str(Count) + ' item(s) total')
            else:
                self._Status_Variable.set(str(Count) + ' item(s)')
            return True
        except Exception:
            return False

    def _Fire(self, Name, Path=None, Selection=None):
        try:
            Selection_List = [] if Selection is None else list(Selection)
            Event = SimpleNamespace(sender=self, explorer=self, name=Name, Path=Path, Value=Selection_List if self._Multi_Output() else Path, Selection=Selection_List, Count=len(Selection_List), Multi=self._Multi_Output(), Current_Path=self._Current_Path)
            Callback = False
            if Name == 'select':
                Callback = self._On_Select
            elif Name == 'open':
                Callback = self._On_Open
            elif Name == 'confirm':
                Callback = self._On_Confirm
            elif Name == 'cancel':
                Callback = self._On_Cancel
            if Callback:
                _Maybe_Call(Callback, Event)
            if Name not in ['select'] and self._On_Change:
                _Maybe_Call(self._On_Change, Event)
            return Event
        except Exception as E:
            self._Error(f'_Fire -> {E}')
            return False

    def _Error(self, Text=''):
        try:
            if self._On_Error:
                self._On_Error(SimpleNamespace(sender=self, explorer=self, error=Text))
                return False
            if self._GUI is not None:
                self._GUI.Error(f'{self._Type} -> {Text}')
            return False
        except Exception:
            return False

    def _Variable_Changed(self, Name):
        try:
            if Name == '_Path_Text' and self._Path_Entry is not None and not self._Path_Entry.HasFocus():
                if self._Path_Entry.GetValue() != self._Path_Text:
                    self._Path_Entry.SetValue(self._Path_Text)
            if Name == '_Name_Text' and self._Name_Entry is not None:
                if self._Name_Entry.GetValue() != self._Name_Text:
                    self._Name_Entry.SetValue(self._Name_Text)
            if Name == '_Status_Text' and self._Status_Label is not None:
                self._Status_Label.SetLabel(self._Status_Text)
                self._Footer.Layout()
            return True
        except Exception:
            return False

    def _Text_Extent(self, Text, Size=None, Weight='normal'):
        try:
            Bitmap = UI.Bitmap(1, 1)
            Memory = UI.MemoryDC(Bitmap)
            Memory.SetFont(_Font(Size if Size is not None else self._Font_Size, Weight, None))
            Result = Memory.GetTextExtent(str(Text))
            Memory.SelectObject(UI.NullBitmap)
            return Result
        except Exception:
            return (0, 0)

    def _Draw_Text(self, DC, Text, X, Y, Width, Height, Color, Weight='normal', Align='left', Size=None):
        try:
            DC.SetFont(_Font(Size if Size is not None else self._Font_Size, Weight, None))
            DC.SetTextForeground(_Color(Color, '#000000'))
            Text_Value = '' if Text in [None, False] else str(Text)
            Max_Width = max(1, int(Width))
            while len(Text_Value) > 3 and DC.GetTextExtent(Text_Value)[0] > Max_Width:
                Text_Value = Text_Value[:-4] + '...'
            Text_Width, Text_Height = DC.GetTextExtent(Text_Value)
            if Align == 'right':
                Draw_X = X + Width - Text_Width - 8
            elif Align == 'center':
                Draw_X = X + int((Width - Text_Width) / 2)
            else:
                Draw_X = X + 8
            DC.DrawText(Text_Value, int(Draw_X), int(Y + (Height - Text_Height) / 2))
        except Exception:
            pass

    def _Draw_List(self, DC, Size, Scroll, Hover_Path=None):
        try:
            Header_H = self._List_Row_Height
            Row_H = self._List_Row_Height
            Width = max(1, Size.width - 10)
            Type_X = max(260, Width - 400)
            Size_X = Type_X + 130
            Date_X = Size_X + 105
            self._Item_Path = {}
            self._Path_Item = {}
            self._Content.Row_Boxes = {}
            DC.SetPen(UI.Pen(_Color(self._Border_Color, '#d0d0d0'), 1))
            DC.SetBrush(UI.Brush(_Color(self._Panel_Background, '#f9f9f9')))
            DC.DrawRectangle(0, 0, Width, Header_H)
            # At narrow widths any label can overhang the right border.
            DC.text_background = _Color(self._Panel_Background, '#f9f9f9')
            DC.text_edge = (Width - 1, _Color(self._Border_Color, '#d0d0d0'))
            self._Draw_Text(DC, self._Heading_Text('Name'), 8, 0, Type_X - 8, Header_H, self._Foreground, 'bold')
            self._Draw_Text(DC, self._Heading_Text('Type'), Type_X, 0, 130, Header_H, self._Foreground, 'bold')
            self._Draw_Text(DC, self._Heading_Text('Size'), Size_X, 0, 105, Header_H, self._Foreground, 'bold', 'right')
            self._Draw_Text(DC, self._Heading_Text('Date'), Date_X, 0, max(80, Width - Date_X), Header_H, self._Foreground, 'bold')
            DC.text_edge = None
            DC.text_background = None
            for X in [Type_X, Size_X, Date_X]:
                DC.DrawLine(X, 0, X, Header_H)
            Start_Y = Header_H - Scroll
            for Index, Item in enumerate(self._Items):
                Y = Start_Y + Index * Row_H
                Logical_Y = Header_H + Index * Row_H
                if Y > Size.height or Y + Row_H < Header_H:
                    continue
                Path = Item['Path']
                Id = 'item_' + str(Index)
                self._Item_Path[Id] = Path
                self._Path_Item[Path] = Id
                self._Content.Row_Boxes[Id] = (0, Logical_Y, Width, Logical_Y + Row_H)
                Selected = Path in self._Selected
                Fill = self._Selected_Background if Selected else self._Hover_Background if Path == Hover_Path else self._Panel_Background_2
                Foreground = self._Selected_Foreground if Selected else self._Foreground
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.SetBrush(UI.Brush(_Color(Fill, '#ffffff')))
                DC.DrawRectangle(0, Y, Width, Row_H)
                Bitmap = self._Item_Bitmap(Item, 20)
                if Bitmap is not None:
                    DC.DrawBitmap(Bitmap, 8, Y + int((Row_H - 20) / 2), True)
                self._Draw_Text(DC, Item['Name'], 30, Y, Type_X - 30, Row_H, Foreground)
                self._Draw_Text(DC, Item['Type'], Type_X, Y, 130, Row_H, self._Muted_Foreground)
                self._Draw_Text(DC, self._Size_Text(Item['Size'], Item['Is_Dir']), Size_X, Y, 105, Row_H, self._Muted_Foreground, 'normal', 'right')
                self._Draw_Text(DC, self._Date_Text(Item['Modified']), Date_X, Y, max(80, Width - Date_X), Row_H, self._Muted_Foreground)
        except Exception as E:
            self._Error(f'_Draw_List -> {E}')

    def _Tiles_Content_Height(self, Width):
        try:
            Size = max(74, int(self._Tile_Size), 68 + self._Text_Row_Height * 2)
            Gap = max(4, int(self._Tile_Gap))
            Columns = max(1, int((Width - Gap) / (Size + Gap)))
            Rows = int((len(self._Items) + Columns - 1) / Columns)
            return Gap + Rows * (Size + Gap)
        except Exception:
            return 0

    def _Tile_Path_At(self, X, Y, Width):
        try:
            Size = max(74, int(self._Tile_Size), 68 + self._Text_Row_Height * 2)
            Gap = max(4, int(self._Tile_Gap))
            Columns = max(1, int((Width - Gap) / (Size + Gap)))
            if X < Gap or Y < Gap:
                return None
            Column = int((X - Gap) / (Size + Gap))
            Row = int((Y - Gap) / (Size + Gap))
            if Column < 0 or Column >= Columns:
                return None
            Cell_X = Gap + Column * (Size + Gap)
            Cell_Y = Gap + Row * (Size + Gap)
            if X > Cell_X + Size or Y > Cell_Y + Size:
                return None
            Index = Row * Columns + Column
            if Index < 0 or Index >= len(self._Items):
                return None
            return self._Items[Index]['Path']
        except Exception:
            return None

    def _Computer_Content_Height(self, Width):
        try:
            Y = 18
            Card_W = max(260, min(360, int((Width - 72) / 2)))
            Card_H = max(92, 44 + self._Text_Row_Height * 2)
            Gap = 16
            Groups = [('Internal Drives', [Item for Item in self._Items if Item.get('Group') == 'Internal Drives']), ('External Drives', [Item for Item in self._Items if Item.get('Group') == 'External Drives']), ('Network Drives', [Item for Item in self._Items if Item.get('Group') == 'Network Drives']), ('Root', [Item for Item in self._Items if Item.get('Group') == 'Root'])]
            for Group_Name, Items in Groups:
                if len(Items) <= 0:
                    continue
                Y += self._Text_Row_Height + 8
                X = 18
                Row_Max = 0
                for Item in Items:
                    if X + Card_W > Width - 18 and X > 18:
                        X = 18
                        Y += Row_Max + Gap
                        Row_Max = 0
                    X += Card_W + Gap
                    Row_Max = max(Row_Max, Card_H)
                Y += Row_Max + 28
            return max(1, Y + 12)
        except Exception:
            return 0

    def _Computer_Path_At(self, X, Y, Width):
        try:
            Groups = [('Internal Drives', [Item for Item in self._Items if Item.get('Group') == 'Internal Drives']), ('External Drives', [Item for Item in self._Items if Item.get('Group') == 'External Drives']), ('Network Drives', [Item for Item in self._Items if Item.get('Group') == 'Network Drives']), ('Root', [Item for Item in self._Items if Item.get('Group') == 'Root'])]
            Cursor_Y = 18
            Card_W = max(260, min(360, int((Width - 72) / 2)))
            Card_H = max(92, 44 + self._Text_Row_Height * 2)
            Gap = 16
            for Group_Name, Items in Groups:
                if len(Items) <= 0:
                    continue
                Cursor_Y += self._Text_Row_Height + 8
                Cursor_X = 18
                Row_Max = 0
                for Item in Items:
                    if Cursor_X + Card_W > Width - 18 and Cursor_X > 18:
                        Cursor_X = 18
                        Cursor_Y += Row_Max + Gap
                        Row_Max = 0
                    if X >= Cursor_X and Y >= Cursor_Y and X <= Cursor_X + Card_W and Y <= Cursor_Y + Card_H:
                        return Item['Path']
                    Cursor_X += Card_W + Gap
                    Row_Max = max(Row_Max, Card_H)
                Cursor_Y += Row_Max + 28
            return None
        except Exception:
            return None

    def _Draw_Tiles(self, DC, Size, Scroll, Hover_Path=None):
        try:
            self._Tile_Box = {}
            Width = max(1, Size.width - 10)
            Tile_Size = max(74, int(self._Tile_Size), 68 + self._Text_Row_Height * 2)
            Gap = max(4, int(self._Tile_Gap))
            Columns = max(1, int((Width - Gap) / (Tile_Size + Gap)))
            for Index, Item in enumerate(self._Items):
                Row = int(Index / Columns)
                Column = Index % Columns
                X = Gap + Column * (Tile_Size + Gap)
                Y = Gap + Row * (Tile_Size + Gap) - Scroll
                Logical_Y = Gap + Row * (Tile_Size + Gap)
                Path = Item['Path']
                self._Tile_Box[Path] = (X, Logical_Y, X + Tile_Size, Logical_Y + Tile_Size)
                if Y > Size.height or Y + Tile_Size < 0:
                    continue
                Selected = Path in self._Selected
                Fill = self._Selected_Background if Selected else self._Hover_Background if Path == Hover_Path else self._Panel_Background_2
                Outline = self._Accent if Selected else self._Border_Color
                DC.SetBrush(UI.Brush(_Color(Fill, '#ffffff')))
                DC.SetPen(UI.Pen(_Color(Outline, '#d0d0d0'), 1))
                DC.DrawRectangle(X, Y, Tile_Size, Tile_Size)
                Bitmap = self._Item_Bitmap(Item, 48)
                if Bitmap is not None:
                    DC.DrawBitmap(Bitmap, int(X + Tile_Size / 2 - 24), int(Y + 10), True)
                Text = self._Tile_Name(Item['Name'])
                self._Draw_Text(DC, Text, X + 6, Y + Tile_Size - self._Text_Row_Height * 2, Tile_Size - 12, self._Text_Row_Height, self._Selected_Foreground if Selected else self._Foreground, 'normal', 'center')
                Type_Text = 'Folder' if Item['Is_Dir'] else Item['Type']
                self._Draw_Text(DC, Type_Text, X + 6, Y + Tile_Size - self._Text_Row_Height, Tile_Size - 12, self._Text_Row_Height, self._Muted_Foreground, 'normal', 'center', max(7, self._Font_Size - 2))
        except Exception as E:
            self._Error(f'_Draw_Tiles -> {E}')

    def _Draw_Computer(self, DC, Size, Scroll, Hover_Path=None):
        try:
            self._Tile_Box = {}
            Width = max(1, Size.width - 10)
            Groups = [('Internal Drives', [Item for Item in self._Items if Item.get('Group') == 'Internal Drives']), ('External Drives', [Item for Item in self._Items if Item.get('Group') == 'External Drives']), ('Network Drives', [Item for Item in self._Items if Item.get('Group') == 'Network Drives']), ('Root', [Item for Item in self._Items if Item.get('Group') == 'Root'])]
            Y = 18 - Scroll
            Logical_Y = 18
            Card_W = max(260, min(360, int((Width - 72) / 2)))
            Card_H = max(92, 44 + self._Text_Row_Height * 2)
            Gap = 16
            for Group_Name, Items in Groups:
                if len(Items) <= 0:
                    continue
                self._Draw_Text(DC, Group_Name, 10, Y, Width - 20, self._Text_Row_Height, self._Foreground, 'bold', 'left', self._Font_Size + 2)
                Y += self._Text_Row_Height + 8
                Logical_Y += self._Text_Row_Height + 8
                X = 18
                Row_Max = 0
                for Item in Items:
                    if X + Card_W > Width - 18 and X > 18:
                        X = 18
                        Y += Row_Max + Gap
                        Logical_Y += Row_Max + Gap
                        Row_Max = 0
                    Selected = Item['Path'] in self._Selected
                    Fill = self._Selected_Background if Selected else self._Hover_Background if Item['Path'] == Hover_Path else self._Panel_Background
                    Outline = self._Accent if Selected else self._Border_Color
                    DC.SetBrush(UI.Brush(_Color(Fill, '#f9f9f9')))
                    DC.SetPen(UI.Pen(_Color(Outline, '#d0d0d0'), 1))
                    DC.DrawRectangle(X, Y, Card_W, Card_H)
                    Bitmap = self._Icon_Bitmap('Drive', 36)
                    if Bitmap is not None:
                        DC.DrawBitmap(Bitmap, X + 10, Y + 16, True)
                    self._Draw_Text(DC, Item['Name'], X + 50, Y + 8, Card_W - 68, self._Text_Row_Height, self._Foreground, 'bold')
                    self._Draw_Text(DC, Item.get('Info', ''), X + 50, Y + 8 + self._Text_Row_Height, Card_W - 68, self._Text_Row_Height, self._Muted_Foreground, 'normal', 'left', max(7, self._Font_Size - 1))
                    Bar_X1 = X + 50
                    Bar_Y1 = Y + Card_H - 30
                    Bar_X2 = X + Card_W - 18
                    Bar_Y2 = Y + Card_H - 20
                    DC.SetPen(UI.TRANSPARENT_PEN)
                    DC.SetBrush(UI.Brush(_Color(self._Drive_Bar_Background, '#e5e5e5')))
                    DC.DrawRectangle(Bar_X1, Bar_Y1, Bar_X2 - Bar_X1, Bar_Y2 - Bar_Y1)
                    Used_Ratio = max(0.0, min(1.0, float(Item.get('Used_Ratio', 0.0))))
                    DC.SetBrush(UI.Brush(_Color(self._Drive_Bar_Fill, '#0078d4')))
                    DC.DrawRectangle(Bar_X1, Bar_Y1, int((Bar_X2 - Bar_X1) * Used_Ratio), Bar_Y2 - Bar_Y1)
                    self._Tile_Box[Item['Path']] = (X, Logical_Y, X + Card_W, Logical_Y + Card_H)
                    X += Card_W + Gap
                    Row_Max = max(Row_Max, Card_H)
                Y += Row_Max + 28
                Logical_Y += Row_Max + 28
        except Exception as E:
            self._Error(f'_Draw_Computer -> {E}')
