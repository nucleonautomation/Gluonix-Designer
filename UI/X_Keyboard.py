"""Touch keyboards use the same Entry edit path as physical typing."""

from weakref import ref
from .X_Control import Control, Settings
from .X_Platform import Base, Toolkit
from .X_Pickers import Picker_Window

def _Input_Target(Field):
    if Field._Keyboard_Kind=="Code":
        return Field._Editor
    if Field._Keyboard_Kind=="Text":
        return Field._Textarea
    return Field._Input

def Caret_Anchor(Field):
    Input = _Input_Target(Field)
    Rect = Input.GetScreenRect()
    if hasattr(Input,"native"):
        Box = Input.native.bbox("insert")
        if not Box:
            return None
        Y,Height = Box[1],Box[3]
    else:
        Height = Input.GetFont().metrics("linespace")
        Y = (Input.PositionToXY(Input.GetInsertionPoint())[-1]-Input.FirstVisibleLine())*Height
    return Rect.x,Rect.y+Y,Rect.width,Height

def _Available(Field):
    if Field is None or Field._Disable or getattr(Field,"_Design_Mode",False) or not Field._Widget_Alive():
        return False
    Input = _Input_Target(Field)
    Parent = Field._Main
    while Parent is not None:
        if getattr(Parent,"_Design_Mode",False) or getattr(Parent,"_Disable",False):
            return False
        Parent = getattr(Parent,"_Main",None)
    if not Input or not Input.IsShownOnScreen():
        return False
    return Input.IsEnabled() and (not Input.GetReadOnly() if Field._Keyboard_Kind=="Code" else Input.IsEditable())

def Track_Editor(Field, Input):
    # A derived application editor may have its own class name.
    Field._Keyboard_Kind = "Code" if getattr(Field,"_Editor",None) is Input else "Text" if getattr(Field,"_Textarea",None) is Input else "Entry"
    # Tab must reach the editor, not a decoration. WB also needs to accept the
    # first keystroke on a padding click before the server round trip completes.
    Padding = [Field._Frame]
    if Field._Keyboard_Kind in ("Text","Code"):
        Padding.append(Field._Content)
    for Panel in Padding:
        if Base=="TK":
            Panel.SetCanFocus(False)
        elif Base=="WB":
            Panel.extra["editor_target"] = Input.GetHandle()
    def _Remember(Event):
        Event.Skip()
        if not _Available(Field):
            return
        Window = Toolkit.GetTopLevelParent(Input)
        Previous = getattr(Window,"_Last_Entry",None)
        Window._Last_Entry = Field
        Field._GUI._Last_Editor = ref(Field)
        # Moving straight from a keypad to another input bypasses a second field blur.
        if Previous and Previous is not Field and Previous._Widget_Alive():
            Parent = Previous._Main
            if getattr(Parent,"_Type","")=="Number" and Parent._Editor is Previous:
                Parent.Commit()
    def _Focused(Event):
        Field._GUI.Focus_Set(Field, Field._Type)
        _Remember(Event)
    def _Blurred(Event):
        Field._GUI.Focus_Clear(Field)
        Event.Skip()
    def _Touch(Event):
        _Remember(Event)
        GUI = Field._GUI
        def _Open():
            # Recheck focus after the pending click and any close callbacks.
            Mode = getattr(GUI,"_Touch_Keyboard_Enabled",None)
            if Mode is False or (Mode is None and Field._Keyboard=="Off"):
                return
            Last = getattr(GUI,"_Last_Editor",None)
            if Last and Last() is Field and _Available(Field) and _Input_Target(Field) is Input and Input.HasFocus():
                Numeric = Field._Keyboard=="Numeric" or (Mode and getattr(Field._Main,"_Type","")=="Number")
                Field.Open_Keyboard(Numeric=bool(Numeric))
        if _Available(Field) and getattr(GUI,"_Touch_Keyboard_Enabled",Field._Keyboard!="Off"):
            GUI.After(1,_Open)
    def _History(Event):
        if Input.extra.get("touch_history") and Event.ControlDown() and Event.GetKeyCode() in (89,90) and not Field._Disable:
            if Event.GetKeyCode()==89 or Event.ShiftDown():
                Field.Redo()
            else:
                Field.Undo()
        else:
            Event.Skip()
    if Field._Keyboard_Kind in ("Text","Code") and hasattr(Input,"extra"):
        Input.Bind(Toolkit.EVT_KEY_DOWN,_History)
    def _Forget(Event):
        Event.Skip()
        if Event.GetEventObject() is Input:
            Window = Toolkit.GetTopLevelParent(Input)
            if getattr(Window,"_Last_Entry",None) is Field and Input is _Input_Target(Field):
                Window._Last_Entry = None
            Last = getattr(Field._GUI,"_Last_Editor",None)
            if Last and Last() is Field and Input is _Input_Target(Field):
                Field._GUI._Last_Editor = None
    Input.Bind(Toolkit.EVT_WINDOW_DESTROY,_Forget)
    Input.Bind(Toolkit.EVT_SET_FOCUS,_Focused)
    Input.Bind(Toolkit.EVT_KILL_FOCUS,_Blurred)
    Input.Bind(Toolkit.EVT_LEFT_UP,_Touch)

def _Require_Entry(Target):
    Target = getattr(Target,"Control",Target)
    if getattr(Target,"_Keyboard_Kind",getattr(Target,"_Type","")) in ("Text","Code"):
        return Target
    Field = getattr(Target,"_Editor",None) or Target
    if not hasattr(Field,"_Input") or not hasattr(Field,"Set"):
        raise ValueError("Attach the keyboard to an Entry or editable field.")
    return Field

def Open_Keyboard(GUI, Target, Numeric=False, Left=None, Top=None, Width=None):
    Entry = _Require_Entry(Target)
    if not _Available(Entry):
        return None
    if hasattr(GUI,"_Touch_Keyboard_Enabled"):
        Active = getattr(GUI,"_Touch_Keyboard_Popup",None)
        Previous = Active() if Active else None
        if Previous is not None:
            Previous.Close()
    Panel = _Numeric_Popup if Numeric else _Full_Popup
    Default = 256 if Numeric else 560
    Size = max(160,int(Width or Default))
    Height = round(Size*(220 if Numeric else 252)/Default)
    Dark = GUI._Picker_Luminance(Entry._Background)<0.5
    Colors = dict(Background="#142039",Foreground="#F4F7FF") if Dark else {}
    Popup = Picker_Window(GUI,"Keyboard",Entry,None,None,Left,Top,True,Size,Colors,Panel,Height)
    if hasattr(GUI,"_Touch_Keyboard_Enabled"):
        GUI._Touch_Keyboard_Popup = ref(Popup)
    Popup._Panel.Take_Focus()
    return Popup

class Keyboard(Control):
    _Config_Default = Settings("Keyboard")
    _Numeric = False

    def __init__(self, Main, Target=None, **Options):
        self._Entry = _Require_Entry(Target) if Target is not None else None
        self._Shift = self._Symbols = False
        self._Owner = None
        super().__init__(Main,**Options)

    def Attach(self, Target=None):
        """Use a specific input, or pass None to follow the last focused Entry."""
        self._Entry = _Require_Entry(Target) if Target is not None else None
        return self

    def _Rows(self):
        if self._Numeric:
            return [["7","8","9","Back"],["4","5","6","Clear"],["1","2","3","−"],["0",".","←","→"],["Done"]]
        Rows = ["!@#$%^&*()", "[]{}<>+=_~", ":;\"'/?\\|", "-\x60€£°¢¥"] if self._Symbols else [
            "1234567890","qwertyuiop","asdfghjkl","zxcvbnm"]
        Result = [list(Row.upper() if self._Shift else Row) for Row in Rows]
        Result[3] = ["Shift",*Result[3],"Back"]
        if self._Symbols:
            Result[0] = ["Undo","Redo",*Result[0]]
        Result.append(["ABC" if self._Symbols else "#+=","Tab",",","Space",".","←","→","Enter","Done"])
        return Result

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Rows = self._Rows()
        Gap = 4 if Width>=300 else 3
        for Row, Labels in enumerate(Rows):
            Top = round(Row*(Height-Gap)/len(Rows))+Gap
            Bottom = round((Row+1)*(Height-Gap)/len(Rows))
            Weights = [4 if Key=="Space" else 1.6 if Key in ("Shift","Back","Done","#+=","ABC") and not self._Numeric else 1 for Key in Labels]
            Cursor = 0
            for Index, (Key,Weight) in enumerate(zip(Labels,Weights)):
                X = Gap+round((Width-Gap)*Cursor/sum(Weights))
                Cursor += Weight
                Right = round((Width-Gap)*Cursor/sum(Weights))
                self._Button((Row,Index,Key),(X,Top,Right-X,Bottom-Top),Key,Key=="Done" or Key=="Shift" and self._Shift)

    def _Press(self, Event):
        # Focus belongs to the keyboard. The text selection stays in the target.
        if not self._Disable:
            self._Held = self._Hit(Event)
            if self._Held is not None:
                self.Take_Focus()
                self._Widget.CaptureMouse()

    def Take_Focus(self):
        if self._Widget_Alive() and not self._Disable and not self._Design_Mode:
            self._Widget.SetFocus()
            self._GUI.Focus_Set(self,self._Type)

    def _Key(self, Event):
        Code = Event.event.GetKeyCode()
        Action = {Toolkit.WXK_LEFT:"←",Toolkit.WXK_RIGHT:"→",Toolkit.WXK_BACK:"Back",
                  Toolkit.WXK_RETURN:"Enter",Toolkit.WXK_NUMPAD_ENTER:"Enter"}.get(Code)
        Character = getattr(Event.event,"char","")
        if Action:
            self.Press(Action)
        elif Character and Character.isprintable() and not Event.event.ControlDown():
            self.Press(Character)
        else:
            Event.event.Skip()

    def _Choose(self, Key):
        self.Press(Key[2])

    def Press(self, Key):
        if self._Disable or self._Design_Mode or not self._Widget_Alive():
            return False
        if Key in ("Shift","#+=","ABC"):
            if Key=="Shift":
                self._Shift = not self._Shift
            else:
                self._Symbols = Key=="#+="
            self._Widget.Refresh(False)
            return True
        Field = self._Entry or getattr(Toolkit.GetTopLevelParent(self._Widget),"_Last_Entry",None)
        if not _Available(Field):
            return False
        Input = _Input_Target(Field)
        Multi = Field._Keyboard_Kind in ("Text","Code")
        Code = Field._Keyboard_Kind=="Code"
        Length = len(Field._Editor_Value()) if Code else Input.GetLastPosition()
        Selection = Field._Selection() if Code else Input.GetSelection()
        A,B = sorted(Selection)
        def _Move(Position, Direction):
            return max(0,min(Length,Position+Direction))
        if Key in ("Undo","Redo"):
            return Multi and getattr(Field,Key)()
        if Key=="Done":
            Input.SetFocus()
            if self._Owner:
                self._Owner.Close()
            Commit = getattr(Field._Main,"Commit",None)
            if callable(Commit) and getattr(Field._Main,"_Editor",None) is Field:
                Commit()
            if Field._Widget_Alive():
                Input.SetFocus()
                self._GUI.Focus_Set(Field,Field._Type)
            self._Changed("Done",Key)
            return True
        if Key in ("←","→"):
            Index = _Move(A,-1) if Key=="←" else _Move(B,1)
            Input.SetSelection(Index,Index)
            Input.SetInsertionPoint(Index)
            if Multi:
                Input.ShowPosition(Index)
            return True
        if Key=="Back":
            A = A if A!=B else _Move(A,-1)
            Insert = ""
        elif Key=="Clear":
            A,B,Insert = 0,Length,""
        elif Key in ("Enter","Tab"):
            if not Multi:
                return self.Press("Done")
            Insert = "\n" if Key=="Enter" else "    " if Field._Keyboard_Kind=="Code" else "\t"
        else:
            Insert = {"Space":" ","−":"-"}.get(Key,Key)
            if len(Insert)!=1 or self._Numeric and Insert not in "0123456789.-":
                return False
        # Tk may notify separately for removal and insertion. Publish the finished edit once.
        if Multi and hasattr(Input,"extra"):
            # Replacing browser textarea content clears its native undo buffer.
            Input.extra["touch_history"] = True
        if Code:
            Index = A+len(Insert)
            Field._Replace_Range(A,B,Insert,Index,Index)
        else:
            self._Replace(Field,Input,A,B,Insert,Length,Multi)
        if self._Shift:
            self._Shift = False
            self._Widget.Refresh(False)
        self._Changed("Key","Input" if getattr(Field,"_Secure",False) else Key)
        return True

    def _Replace(self, Field, Input, A, B, Insert, Length, Multi):
        Was_Blocked = Field._Input_Block
        Field._Input_Block = True
        try:
            Input.Replace(A,B,Insert)
        finally:
            Field._Input_Block = Was_Blocked
        if Field._Widget_Alive():
            if Multi:
                Field._Handle_Modified()
            else:
                Field._Handle_Change()
        if Field._Widget_Alive():
            Index = max(0,Input.GetLastPosition()-(Length-B))
            Input.SetSelection(Index,Index)
            Input.SetInsertionPoint(Index)
            if Multi:
                Line = Input.PositionToXY(Index)[-1]
                First = Input.FirstVisibleLine()
                Rows = max(1,Input.GetClientSize().height//max(12,int(Field._Font_Size)*2))
                if not First<=Line<First+Rows:
                    Input.ScrollToLine(max(0,Line-Rows//2))

    def Popup_Key(self, Event):
        if Event.GetKeyCode() in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            self.Press("Enter")
        else:
            Event.Skip()

class Number_Pad(Keyboard):
    _Config_Default = Settings("Number_Pad")
    _Numeric = True

class _Full_Popup(Keyboard):
    def __init__(self, Window, Owner, **Options):
        super().__init__(Window, Target=Owner._Target, **Options)
        self._Owner = Owner

class _Numeric_Popup(_Full_Popup):
    _Numeric = True
