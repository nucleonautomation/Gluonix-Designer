"""Editable numbers, masks, removable tags and searchable choices."""

from decimal import Decimal
from .X_Control import Control, Editable, Settings
from .X_Control_Values import Format_Mask, Items, Require_Number
from .X_Platform import Toolkit

class Number(Editable, Control):
    _Config_Default = Settings("Number")

    def _Text_Value(self):
        return f"{self.Get():.{self._Precision}f}"

    def _Arrange(self):
        Width,Height = self._Widget.GetClientSize()
        Fresh = self._Editor is None
        self._Input_Box((4,3,Width-72,Height-6),self._Text_Value(),Keyboard=self._Keyboard,Key=self._Edit_Key)
        if Fresh and self._Editor:
            self._Editor._Input.Bind(Toolkit.EVT_KILL_FOCUS,self._Blur)
        super()._Arrange()

    def _Blur(self, Event):
        Event.Skip()
        if not self._Updating and self._Widget_Alive():
            self._GUI.After(30,self._Finish_Blur)

    def _Finish_Blur(self):
        if not self._Widget_Alive() or self._Editor._Input.HasFocus():
            return
        Owner = self._GUI.Focus_Get()["Widget"]
        if getattr(Owner,"_Entry",None) is self._Editor or (hasattr(Owner,"Take_Focus") and Owner.Widget() and Owner.Widget().HasFocus()):
            return
        self.Commit()

    def _Edit_Key(self, Event):
        Code = Event.GetKeyCode()
        if Code in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            self.Commit()
        elif Code in (Toolkit.WXK_UP,Toolkit.WXK_DOWN):
            self.Step(1 if Code==Toolkit.WXK_UP else -1)
        elif Code==Toolkit.WXK_ESCAPE:
            self._Write(self._Text_Value())
        else:
            Event.Skip()

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        if self._Design_Mode:
            self._Text(9,Height//2,self._Text_Value(),Width-76,self._Ink)
        self._Button(-1,(Width-65,4,29,Height-8),"−")
        self._Button(1,(Width-33,4,29,Height-8),"+")

    def _Choose(self, Key):
        self.Step(Key)

    def Get(self):
        return Require_Number(self._Value,self._Options())

    def Set(self, Value):
        self._Value = Require_Number(Value,self._Options())
        self._Write(self._Text_Value())
        return self

    def Commit(self):
        Before = self.Get()
        try:
            self.Set(self._Editor.Get())
        except ValueError:
            self._Write(self._Text_Value())
            return False
        if self.Get()!=Before:
            self._Changed("Edit",self.Get())
        return True

    def Step(self, Count=1):
        Before = self.Get()
        try:
            Current = Require_Number(self._Editor.Get(),self._Options()) if self._Editor else Before
        except ValueError:
            Current = Before
        self.Set(Decimal(str(Current))+Decimal(str(self._Increment))*int(Count))
        if self.Get()!=Before:
            self._Changed("Step",self.Get())
        return self.Get()

class Masked_Entry(Editable, Control):
    _Config_Default = Settings("Masked_Entry")

    def _Arrange(self):
        Width,Height = self._Widget.GetClientSize()
        self._Value = Format_Mask(self._Mask,self._Value)
        self._Input_Box((4,3,Width-30,Height-6),self._Value,self._Placeholder or self._Mask,self._Keyboard,self._Edit)
        super()._Arrange()

    def _Edit(self, Event):
        if self._Updating:
            return
        Before = self.Get()
        Cursor = self._Editor._Input.GetInsertionPoint()
        self.Set(Event.value)
        if self.Get()!=Event.value:
            self._Editor._Input.SetInsertionPoint(max(0,len(self.Get())-len(Event.value)+Cursor))
        if Before!=self.Get():
            self._Changed("Edit",self.Get(),valid=self.Valid())

    def Get(self):
        return self._Value

    def Set(self, Value):
        self._Value = Format_Mask(self._Mask,Value)
        self._Write(self._Value)
        return self

    def Valid(self):
        return len(self.Get())==len(self._Mask)

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        if self._Design_Mode:
            self._Text(10,Height//2,self.Get() or self._Placeholder or self._Mask,Width-34,self._Ink)
        if self.Get():
            if self.Valid():
                self._Drawing.line((Width-20,Height//2,Width-16,Height//2+4,Width-9,Height//2-4),fill=self._Accent,width=2)
            else:
                self._Text(Width-14,Height//2,"…",20,self._Accent,True,15,"mm")

class Tags(Editable, Control):
    _Config_Default = Settings("Tags")

    def __init__(self, Main, **Options):
        self._Offset = 0
        super().__init__(Main,**Options)

    def _Arrange(self):
        Width,Height = self._Widget.GetClientSize()
        self._Input_Box((5,max(2,Height-35),Width-44,31),"",self._Placeholder,Keyboard=self._Keyboard,Key=self._Edit_Key)
        super()._Arrange()

    def Get(self):
        return list(dict.fromkeys(Items(self._Value)))

    def Set(self, Values):
        self._Value = ", ".join(dict.fromkeys(Items(Values)))
        self._Offset = 0
        self._Widget.Refresh(False)
        return self

    def Add(self, Text):
        Values = self.Get()
        New = list(dict.fromkeys(Values+Items(Text)))
        if New!=Values:
            self.Set(New)
            self._Offset = len(New)-1
            self._Changed("Add",New)
        return self

    def Remove(self, Text):
        Values = self.Get()
        if Text in Values:
            Values.remove(Text)
            self.Set(Values)
            self._Changed("Remove",Values)
        return self

    def Commit(self):
        Text = self._Editor.Get()
        self._Editor.Set("")
        self.Add(Text)

    def _Edit_Key(self, Event):
        if Event.GetKeyCode() in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER,44):
            self.Commit()
        else:
            Event.Skip()

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Values = self.Get()
        X,Y,Rows = 7,6,[]
        for Text in Values:
            W = min(Width-54, self._Measure(Text)+37)
            if X>7 and X+W>Width-41:
                X,Y = 7,Y+30
            Rows.append((Text,X,Y,W))
            X += W+5
        Visible = max(1,(Height-42)//30)
        Maximum = max(0,(Y-6)//30+1-Visible)
        self._Offset = min(Maximum,max(0,self._Offset))
        for Text,X,Y,W in Rows:
            Y -= 30*self._Offset
            if Y<6 or Y+26>Height-35:
                continue
            self._Button(("Remove",Text),(X,Y,W,25),Text+"   ×")
        if Maximum:
            self._Button("Up",(Width-36,4,30,24),"↑")
            self._Button("Down",(Width-36,31,30,24),"↓")
        self._Button("Add",(Width-36,Height-33,30,28),"+",True)
        if self._Design_Mode:
            self._Text(10,Height-20,self._Placeholder,Width-50,self._Hint)

    def _Choose(self, Key):
        if Key=="Add":
            self.Commit()
        elif Key in ("Up","Down"):
            self._Offset += 1 if Key=="Down" else -1
            self._Widget.Refresh(False)
        else:
            self.Remove(Key[1])

class Combo_Box(Editable, Control):
    _Config_Default = Settings("Combo_Box")

    def _Arrange(self):
        Width,Height = self._Widget.GetClientSize()
        self._Input_Box((4,3,Width-42,Height-6),self._Value,self._Placeholder,Keyboard=self._Keyboard,Change=self._Edit,Key=self._Edit_Key)
        super()._Arrange()

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        self._Button("Open",(Width-34,4,30,Height-8),"")
        self._Drawing.line((Width-24,Height//2-2,Width-19,Height//2+3,Width-14,Height//2-2),fill=self._Ink,width=2)
        if self._Design_Mode:
            self._Text(9,Height//2,self.Get() or self._Placeholder,Width-47,self._Ink)

    def _Choose(self, Key):
        self.Focus()
        self.Open()

    def Get(self):
        return self._Value

    def Set(self, Value):
        self._Value = str(Value)
        self._Write(self._Value)
        return self

    def Search(self, Query):
        return [Item for Item in Items(self._Choices) if str(Query).casefold() in Item.casefold()]

    def Add(self, Value):
        self._Choices = Items(self._Choices)+[str(Value)]
        return self

    def _Edit(self, Event):
        if not self._Updating:
            self._Value = Event.value
            if not self._Popup and self._Keyboard=="Off":
                self.Open(Query=Event.value)
            elif self._Popup:
                self._Popup._Panel.Filter(Event.value)
            self._Changed("Edit",self.Get())

    def _Edit_Key(self, Event):
        if not self._Popup and Event.GetKeyCode()==Toolkit.WXK_DOWN:
            self.Open()
        else:
            Event.Skip()

    def Open(self, Left=None, Top=None, Query=""):
        Popup = self._Show_Panel(_Options,max(176,self.Size()[0]),202,self._Select,Left,Top)
        if Popup:
            Popup._Panel.Filter(Query)
        return Popup

    def _Select(self, Event):
        self.Set(Event.value)
        self._Changed("Choose",self.Get())

class _Options(Control):
    def __init__(self, Window, Owner, **Options):
        self._Owner = Owner
        self._Index = 0
        self._Matches = []
        super().__init__(Window,**Options)

    def Filter(self, Query):
        self._Matches = self._Owner._Target.Search(Query)
        self._Index = 0
        self._Widget.Refresh(False)

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Count = max(1,(Height-34)//28)
        First = self._Index//Count*Count
        for Index in range(First,min(First+Count,len(self._Matches))):
            Box = (5,5+(Index-First)*28,Width-10,27)
            self._Headers[Index] = Box
            if Index in (self._Index,self._Hover_Key):
                self._Box(Box,self._Over,4)
            self._Text(12,Box[1]+13,self._Matches[Index],Width-24,self._Ink)
        self._Text(12,Height-16,f"{len(self._Matches)} matches" if self._Matches else "Custom value",Width-92,self._Hint)
        self._Button("Up",(Width-78,Height-30,34,25),"↑")
        self._Button("Down",(Width-39,Height-30,34,25),"↓")

    def _Choose(self, Key):
        if isinstance(Key,int):
            self._Owner.Commit(self._Matches[Key])
        elif self._Matches:
            self._Index = (self._Index+(1 if Key=="Down" else -1))%len(self._Matches)
            self._Widget.Refresh(False)

    def Popup_Key(self, Event):
        Code = Event.GetKeyCode()
        if Code in (Toolkit.WXK_DOWN,Toolkit.WXK_UP):
            self._Choose("Down" if Code==Toolkit.WXK_DOWN else "Up")
        elif Code in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            if self._Matches:
                self._Choose(self._Index)
            else:
                self._Owner.Close()
        else:
            Event.Skip()
