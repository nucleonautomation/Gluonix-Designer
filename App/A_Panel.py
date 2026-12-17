"""Shared UI drawing primitives for the workspace, including clickable tool strips."""

import traceback
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

import UI
from UI.X_Base import _PIL_To_Surface_Bitmap
from App import Designer_Icon
from App.A_Icons import Icon_Paths

from App.A_Theme import Green, Ink, Muted, Navy, Pale, Stroke, Tint, Violet, White

def Refresh_Theme(Parent):
    # Only walk Designer panels. Plain frames hold live project previews and swatches.
    Theme = Parent._Designer_Theme
    for Child in list(Parent._Child_Widget):
        if isinstance(Child, Panel):
            Child.Config(Background=Theme.Surface(Child._Surface_Color))
            Refresh_Theme(Child)
            Child.Redraw()
        elif isinstance(Child,(UI.Splitter,UI.Tabs,UI.Accordion,UI.Command_Palette)):
            Child.Config(**Theme.Workbench_Colors())
            for Pane in getattr(Child,"_Panes",{}).values():
                if hasattr(Pane,"_Designer_Theme"):
                    Refresh_Theme(Pane)
        elif isinstance(Child, UI.Entry):
            Child.Config(Value=Child.Get(), **Theme.Entry_Colors())

@lru_cache(maxsize=80)
def _Get_Font(Size, Bold=False, Mono=False):
    Names = (
        ["consola", "DejaVuSansMono"]
        if Mono
        else ["seguisb", "DejaVuSans-Bold"]
        if Bold
        else ["segoeui", "DejaVuSans"]
    )
    for Name in Names:
        try:
            return ImageFont.truetype(Name + ".ttf", Size)
        except OSError:
            pass
    return ImageFont.load_default(size=Size)

@lru_cache(maxsize=2048)
def _Label(Face, Value, Limit, Anchor):
    # Keep measured glyphs for frequently redrawn captions, independent of the current theme.
    if Limit and Face.getlength(Value)>Limit:
        Low,High = 0,len(Value)
        while Low<High:
            Middle = (Low+High+1)//2
            if Face.getlength(Value[:Middle]+"…")<=Limit:
                Low = Middle
            else:
                High = Middle-1
        Value = Value[:Low]+"…"
    Left,Top,Right,Bottom = Face.getbbox(Value,anchor=Anchor)
    Mask = Image.new("L",(max(1,Right-Left+2),max(1,Bottom-Top+2)))
    ImageDraw.Draw(Mask).text((1-Left,1-Top),Value,font=Face,anchor=Anchor,fill=255)
    return Mask,Left-1,Top-1

@lru_cache(maxsize=1)
def _Header_Icon():
    with Image.open(Designer_Icon) as Source:
        return Source.convert("RGBA").resize((42,42),Image.Resampling.LANCZOS)

class Panel(UI.Frame):
    """Paint using the same bitmap on both backends; hit regions are in logical pixels."""

    def __init__(self, Parent, X, Y, Width, Height, Paint, Background=White):
        self._Designer_Theme = Parent._Designer_Theme
        self._Surface_Color = Background
        self._Paint_Panel = Paint
        self._Choices_Map = {}
        self._Choice = None
        self._Tips = {}
        self._Hits = []
        self._Hover = None
        self._Current = None
        self._Canvas_Width, self._Canvas_Height = Width, Height
        super().__init__(Parent, Left=X, Top=Y, Width=Width, Height=Height, Background=self._Designer_Theme.Surface(Background))
        self.Create()
        self.Bind(
            On_Click=self._Down,
            On_Double_Click=self._Double,
            On_Release=self._Up,
            On_Drag=self._Drag,
            On_Motion=self._Motion,
            On_Hover_Out=self._Leave,
        )

    def Redraw(self):
        if self._Widget:
            self._Widget.Refresh(False)
            if getattr(self,"_List",None):
                self._List.Redraw()

    def _Draw_Content(self, DC, Size):
        try:
            self._Canvas_Width, self._Canvas_Height = Size.width, Size.height
            if self._Canvas_Width < 2 or self._Canvas_Height < 2:
                return
            Bitmap = Image.new("RGBA", (self._Canvas_Width, self._Canvas_Height), self._Background)
            self._Bitmap = Bitmap
            self._Drawing = ImageDraw.Draw(Bitmap)
            self._Choices_Map = {}
            self._Tips = {}
            self._Hits = []
            self._Paint_Panel(self)
            DC.DrawBitmap(_PIL_To_Surface_Bitmap(Bitmap), 0, 0)
        except Exception:
            traceback.print_exc()

    def Brand(self):
        self._Bitmap.alpha_composite(_Header_Icon(),(10,5))

    def _Hit(self, Input_Event):
        for Box, Function, Drag_Action in reversed(self._Hits):
            X, Y, Width, Height = Box
            if X <= Input_Event.x < X + Width and Y <= Input_Event.y < Y + Height:
                return Box, Function, Drag_Action
        return None

    def _Motion(self, Input_Event):
        Hit = self._Hit(Input_Event)
        Hover = Hit[0] if Hit else None
        if Hover != self._Hover:
            self._Hover = Hover
            self._Widget.SetToolTip(self._Tips.get(Hover,""))
            self.Redraw()
            from UI.X_Platform import Toolkit as tk
            self._Widget.SetCursor(tk.Cursor(tk.CURSOR_HAND if Hover else tk.CURSOR_ARROW))

    def _Leave(self, Input_Event):
        self._Hover = None
        self.Redraw()

    def Choice(self, Box, Key, Open):
        def _Select():
            self._Choice = Key
            self._Widget.SetFocus()
            self.Redraw()
        self._Choices_Map[Box] = (Key,Open)
        return self.Action(*Box,_Select)

    def _Double(self, Event):
        Hit = self._Hit(Event)
        if Hit and Hit[0] in self._Choices_Map:
            Key,Open = self._Choices_Map[Hit[0]]
            self._Current = None
            if self._Choice==Key:
                Open()
            else:
                Hit[1]()
        else:
            self._Down(Event)

    def Navigation(self, Cancel):
        from UI.X_Platform import Toolkit
        def _Key(Event):
            Code = Event.event.GetKeyCode()
            Rows = list(self._Choices_Map.values())
            Keys = [Row[0] for Row in Rows]
            if Code==Toolkit.WXK_ESCAPE:
                Cancel()
            elif Code==Toolkit.WXK_RETURN and self._Choice in Keys:
                Rows[Keys.index(self._Choice)][1]()
            elif Code in (Toolkit.WXK_UP,Toolkit.WXK_DOWN) and Keys:
                Index = Keys.index(self._Choice) if self._Choice in Keys else -1
                self._Choice = Keys[max(0,min(len(Keys)-1,Index+(1 if Code==Toolkit.WXK_DOWN else -1)))]
                self.Redraw()
            else:
                Event.event.Skip()
        self.Bind(On_Key=_Key)
        self._Widget.SetFocus()

    def _Down(self, Input_Event):
        self._Current = self._Hit(Input_Event)
        if self._Current and self._Current[2]:
            self._Widget.CaptureMouse()
            self._Current[2]("start", Input_Event)

    def _Drag(self, Input_Event):
        if self._Current and self._Current[2]:
            self._Current[2]("move", Input_Event)

    def _Up(self, Input_Event):
        Item, self._Current = self._Current, None
        if not Item:
            return
        try:
            if Item[2]:
                self._Widget.ReleaseMouse()
                Item[2]("end", Input_Event)
            elif self._Hit(Input_Event) and Item[0] == self._Hit(Input_Event)[0]:
                Item[1]()
        except Exception as Error:
            Workspace = getattr(self.Root,"_Workspace",None)
            if Workspace is None:
                raise
            Workspace._Command_Failed(Error)

    def Text(self, X, Y, Value, Color=Ink, Size=13, Bold=False, Anchor="lm", Limit=None, Mono=False):
        Face = _Get_Font(Size, Bold, Mono)
        Value = str(Value).replace("\n", " ")
        if not Value:
            return
        if Limit:
            Value = Value[:max(32,int(Limit)*2)]
        Foreground = self._Designer_Theme.Foreground(Color)
        if len(Value)<=240 and Size<=24 and Foreground and hasattr(Face,"getbbox"):
            Mask,Left,Top = _Label(Face,Value,Limit,Anchor)
            self._Bitmap.paste(Foreground,(int(X)+Left,int(Y)-1+Top,int(X)+Left+Mask.width,int(Y)-1+Top+Mask.height),Mask)
        else:
            if Limit:
                Mask,Left,Top = _Label.__wrapped__(Face,Value,Limit,Anchor)
                self._Bitmap.paste(Foreground,(int(X)+Left,int(Y)-1+Top,int(X)+Left+Mask.width,int(Y)-1+Top+Mask.height),Mask)
            else:
                self._Drawing.text((X,Y-1),Value,font=Face,fill=Foreground,anchor=Anchor)

    def Draw_Box(self, X, Y, Width, Height, Background, R=0, Edge=None, Swatch=False):
        if Width > 0 and Height > 0:
            self._Drawing.rounded_rectangle(
                (X, Y, X + Width - 1, Y + Height - 1), radius=R,
                fill=Background if Swatch else self._Designer_Theme.Surface(Background),
                outline=self._Designer_Theme.Foreground(Edge)
            )

    def Line(self, X, Y, X2, Y2, Color=Stroke, Width=1):
        self._Drawing.line((X, Y, X2, Y2), fill=self._Designer_Theme.Foreground(Color), width=Width)

    def Action(self, X, Y, Width, Height, Function, Drag_Action=None):
        Bounds = (X, Y, Width, Height)
        self._Hits.append((Bounds, Function, Drag_Action))
        return self._Hover == Bounds

    def Button(
        self, X, Y, Width, Height, Label, Function, Background=None, Foreground=Ink, Bold=False, Edge=None, Size=13, Icon=None, Tip=None
    ):
        Over = self.Action(X, Y, Width, Height, Function) if Function else False
        if Tip or Icon:
            self._Tips[(X,Y,Width,Height)] = Tip or Label or Icon
        if Over:
            Background = "#4136C9" if Background == Violet else "#394661" if self._Surface_Color == Navy or Foreground == White else "#E5E9F6"
        if Background or Edge:
            self.Draw_Box(X, Y, Width, Height, Background or White, 6, Edge)
        if Icon:
            self.Icon(X+(6 if Label else (Width-16)//2),Y+(Height-16)//2,Icon,Foreground)
            if not Label:
                return
            X,Width = X+20,Width-20
        Menu = Label.endswith("  ▾") if isinstance(Label,str) else False
        if Menu:
            Label = Label[:-3]
            Middle = Y+Height//2
            Right = X+Width-13
            self._Drawing.polygon([(Right-4,Middle-2),(Right+4,Middle-2),(Right,Middle+2)],
                                  fill=self._Designer_Theme.Foreground(Foreground))
        self.Text(
            X + Width // 2 - (6 if Menu else 0),
            Y + Height // 2,
            Label,
            Foreground if Function else "#9BA7BD",
            Size,
            Bold,
            "mm",
            Width - 6,
        )

    def Icon(self, X, Y, Kind, Color=Violet):
        Color = self._Designer_Theme.Foreground(Color)
        # Sixteen-pixel line icons drawn on the same scale as property text.
        def _Draw_Line(*Points):
            self._Drawing.line([(X + I, Y + Position_Index) for I, Position_Index in Points], fill=Color, width=1)
        def _Draw_Rectangle(A, B, Width, Height, R=1, Fill=None):
            self._Drawing.rounded_rectangle(
                (X + A, Y + B, X + A + Width, Y + B + Height), radius=R, outline=Color, fill=Fill
            )
        Paths = Icon_Paths(Kind)
        if Paths:
            for Points in Paths:
                _Draw_Line(*Points)
        elif Kind=="Float":
            _Draw_Line((7,3),(1,3),(1,15),(13,15),(13,9))
            _Draw_Line((6,10),(15,1))
            _Draw_Line((8,1),(15,1),(15,8))
        elif Kind=="Attach":
            _Draw_Rectangle(0,2,16,12)
            _Draw_Rectangle(9,4,5,8,Fill=Color)
        elif Kind=="Maximize":
            _Draw_Rectangle(0,1,16,14)
            _Draw_Line((1,5),(15,5))
        elif Kind=="Pin":
            _Draw_Line((4,1),(12,1),(11,3),(11,7),(14,10),(2,10),(5,7),(5,3),(4,1))
            _Draw_Line((8,10),(8,16))
        elif Kind=="Options":
            for Row,Point in ((3,5),(8,11),(13,6)):
                _Draw_Line((0,Row),(16,Row))
                _Draw_Rectangle(Point-1,Row-2,2,4,1,Color)
        elif Kind=="Close":
            _Draw_Line((3,3),(13,13))
            _Draw_Line((3,13),(13,3))
        elif Kind=="Alignment":
            _Draw_Line((1,1),(1,15))
            for Row,Length in ((2,12),(7,8),(12,10)):
                _Draw_Rectangle(4,Row,Length,2,1,Color)
        elif Kind in ("Keyboard","Number_Pad"):
            _Draw_Rectangle(0,2,16,12)
            for I in (3,6,9,12):
                for Row in (5,8):
                    _Draw_Line((I,Row),(I+1,Row))
            _Draw_Line((5,11),(11,11))
        elif Kind in ("Toolbar","Status_Bar","Breadcrumb"):
            _Draw_Rectangle(0,5,16,7)
            for I in (5,11):
                _Draw_Line((I,5),(I,12))
        elif Kind=="Property_Grid":
            _Draw_Rectangle(0,1,16,14)
            for Row in (5,10):
                _Draw_Line((0,Row),(16,Row))
            _Draw_Line((8,5),(8,15))
        elif Kind in ("Number","Combo_Box","Masked_Entry","Font_Picker"):
            _Draw_Rectangle(0,3,16,11)
            _Draw_Line((11,7),(13,9),(15,7))
            _Draw_Line((3,6),(8,6))
            _Draw_Line((5,6),(5,11))
        elif Kind=="Tags":
            _Draw_Rectangle(0,4,15,9,4)
            _Draw_Line((8,7),(11,10))
            _Draw_Line((11,7),(8,10))
        elif Kind=="LED":
            _Draw_Rectangle(2,2,12,12,6)
            _Draw_Rectangle(6,6,4,4,2,Color)
        elif Kind in ("Splitter","Dock"):
            _Draw_Rectangle(0,1,16,14)
            _Draw_Line((6,2),(6,14))
            if Kind=="Dock":
                _Draw_Rectangle(2,3,2,10,0,Color)
            else:
                _Draw_Line((9,2),(9,14))
        elif Kind=="Tabs":
            _Draw_Rectangle(0,1,16,14)
            _Draw_Line((1,6),(15,6))
            _Draw_Line((8,1),(8,6))
            _Draw_Line((1,5),(7,5))
        elif Kind=="Accordion":
            for I in (1,7,13):
                _Draw_Line((1,I),(3,I+2),(5,I))
                _Draw_Line((8,I+1),(16,I+1))
        elif Kind=="Color_Picker":
            for I in (1,9):
                _Draw_Rectangle(I,1,6,6)
                _Draw_Rectangle(I,9,6,6)
        elif Kind in ("Date_Picker","Date_Time_Picker"):
            _Draw_Rectangle(0,3,16,12)
            _Draw_Line((0,7),(16,7))
            for I in (4,12):
                _Draw_Line((I,1),(I,5))
        elif Kind=="Time_Picker":
            _Draw_Rectangle(1,1,15,15)
            _Draw_Line((8,4),(8,9),(11,10))
        elif Kind=="Command_Palette":
            _Draw_Rectangle(0,1,16,14)
            _Draw_Line((3,5),(6,8),(3,11))
            _Draw_Line((8,11),(12,11))
        elif Kind == "Frame":
            for I in (4, 12):
                _Draw_Line((I, 0), (I, 16))
                _Draw_Line((0, I), (16, I))
        elif Kind == "Line":
            _Draw_Line((1, 14), (15, 2))
        elif Kind in ("Label", "Text", "Code"):
            if Kind == "Label":
                _Draw_Line((2, 5), (2, 2), (14, 2), (14, 5))
                _Draw_Line((8, 2), (8, 14))
                _Draw_Line((5, 14), (11, 14))
            elif Kind == "Code":
                _Draw_Line((5, 4), (1, 8), (5, 12))
                _Draw_Line((11, 4), (15, 8), (11, 12))
                _Draw_Line((9, 2), (7, 14))
            else:
                for I in (3, 8, 13):
                    _Draw_Line((1, I), (11 if I == 13 else 15, I))
        elif Kind in ("Image", "Dynamic", "Editor"):
            _Draw_Rectangle(1, 2, 14, 12)
            _Draw_Line((2, 12), (7, 7), (10, 10), (12, 8), (15, 11))
            _Draw_Rectangle(10, 4, 2, 2, 1, Color)
        elif Kind == "Switch":
            _Draw_Rectangle(0, 3, 16, 10, 5)
            _Draw_Rectangle(9, 6, 4, 4, 2, Color)
        elif Kind == "Check":
            _Draw_Rectangle(1, 1, 14, 14, 3)
            _Draw_Line((4, 8), (7, 11), (12, 5))
        elif Kind in ("Radio", "Knob", "Circular"):
            _Draw_Rectangle(1, 1, 14, 14, 7)
            _Draw_Rectangle(6, 6, 4, 4, 2, Color)
        elif Kind in ("Scale", "Bar"):
            _Draw_Line((1, 8), (15, 8))
            _Draw_Rectangle(8, 5, 5, 6, 2, White)
        elif Kind in ("Chart", "Log"):
            for I, Position_Index in ((2, 9), (7, 3), (12, 6)):
                _Draw_Rectangle(I, Position_Index, 2, 14 - Position_Index, 0, Color)
        elif Kind in ("List", "Tree"):
            for I in (3, 8, 13):
                _Draw_Line((5, I), (15, I))
                _Draw_Rectangle(1, I - 1, 1, 1)
        elif Kind == "Table":
            _Draw_Rectangle(0, 2, 16, 12)
            _Draw_Line((0, 7), (16, 7))
            _Draw_Line((6, 2), (6, 14))
        elif Kind == "Select":
            _Draw_Rectangle(0, 2, 16, 12)
            _Draw_Line((5, 7), (8, 10), (11, 7))
        elif Kind == "Entry":
            _Draw_Rectangle(0, 2, 16, 12)
            _Draw_Line((4, 5), (4, 11))
        elif Kind == "Flowchart":
            _Draw_Rectangle(1, 1, 6, 5)
            _Draw_Rectangle(9, 10, 6, 5)
            _Draw_Line((4, 6), (4, 12), (9, 12))
        else:
            _Draw_Rectangle(0, 3, 16, 10, 3)
            _Draw_Line((5, 8), (11, 8))

def Create_Entry(Parent, X, Y, Width, Height, Value="", Placeholder=""):
    return UI.Entry(
        Parent,
        Left=X,
        Top=Y,
        Width=Width,
        Height=Height,
        Value=str(Value),
        Font_Size=12,
        Font_Family="Segoe UI",
        Align="left",
        Padding=7,
        Placeholder=Placeholder,
        **Parent._Designer_Theme.Entry_Colors(),
        Border_Size=1,
        Border_Radius=5,
    ).Create()

def Create_Frame(Parent, X, Y, Width, Height, Background):
    return UI.Frame(
        Parent, Left=X, Top=Y, Width=max(Width, 1), Height=max(Height, 1), Background=Background
    ).Create()
