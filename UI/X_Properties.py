"""Grouped, editable properties and a font picker with a live label."""

import math
from .X_Control import Control, Editable, Settings
from .X_Control_Values import Items
from .X_Label import Label
from .X_Platform import Toolkit

def _Initial(Value):
    if Value in ("True","False"):
        return Value=="True"
    try:
        return int(Value)
    except ValueError:
        try:
            Number = float(Value)
            return Number if math.isfinite(Number) else Value
        except ValueError:
            return Value

class Property_Grid(Editable, Control):
    _Config_Default = Settings("Property_Grid")

    def __init__(self, Main, **Options):
        self._Properties = {}
        self._Closed_Groups = set()
        self._Selected = self._Last_Choices = None
        self._Offset = 0
        self._Invalid = False
        super().__init__(Main,**Options)

    def _Arrange(self):
        if self._Last_Choices != self._Choices:
            self._Last_Choices = self._Choices
            Pairs = [Item.split("=",1) for Item in Items(self._Choices)]
            self._Properties = {Key.strip():_Initial(Value.strip()) for Key,Value in Pairs}
            self._Selected = next(iter(self._Properties),None)
        Width,Height = self._Widget.GetClientSize()
        self._Input_Box((7,Height-38,Width-88,32),self._Properties.get(self._Selected,""),Keyboard=self._Keyboard,Key=self._Edit_Key)
        super()._Arrange()

    def Get(self, Key=None):
        return dict(self._Properties) if Key is None else self._Properties[Key]

    def Set(self, Values):
        if not isinstance(Values,dict) or any(not isinstance(Key,str) or not Key or type(Value) not in (str,int,float,bool)
                                              for Key,Value in Values.items()):
            raise ValueError("Provide a mapping from property names to simple values.")
        self._Properties = dict(Values)
        self._Closed_Groups.clear()
        self._Offset = 0
        self.Select(next(iter(Values),None))
        return self

    def Select(self, Key):
        if Key is not None and Key not in self._Properties:
            raise KeyError(Key)
        self._Selected = Key
        self._Invalid = False
        self._Write(self._Properties.get(Key,""))
        return self

    def Edit(self, Key, Value):
        Old = self._Properties[Key]
        if isinstance(Old,bool):
            if str(Value).lower() not in ("true","false"):
                raise ValueError("Use True or False.")
            New = str(Value).lower()=="true"
        else:
            New = type(Old)(Value)
            if isinstance(New,float) and not math.isfinite(New):
                raise ValueError("Use a finite number.")
        self._Properties[Key] = New
        self.Select(Key)
        if New!=Old:
            self._Changed("Edit",New,key=Key,previous=Old)
        return self

    def Commit(self):
        if self._Selected is None:
            return False
        try:
            self.Edit(self._Selected,self._Editor.Get())
            return True
        except ValueError:
            self._Invalid = True
            self._Widget.Refresh(False)
            return False

    def _Edit_Key(self, Event):
        if Event.GetKeyCode() in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            self.Commit()
        elif Event.GetKeyCode()==Toolkit.WXK_ESCAPE:
            self.Select(self._Selected)
        else:
            Event.Skip()

    def _Rows(self):
        Groups = {}
        for Key in self._Properties:
            Group, Separator, Label = Key.partition(".")
            Groups.setdefault(Group if Separator else "General",[]).append((Key,Label if Separator else Key))
        Rows = []
        for Group, Properties in Groups.items():
            Rows.append(("Group",Group,Group))
            if Group not in self._Closed_Groups:
                Rows.extend(("Property",Key,Label) for Key,Label in Properties)
        return Rows

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Rows = self._Rows()
        Count = max(1,(Height-82)//28)
        self._Offset = min(max(0,len(Rows)-Count),max(0,self._Offset))
        self._Text(10,18,"Invalid value" if self._Invalid else self._Selected or "Properties",Width-86,
                   "#E65358" if self._Invalid else self._Ink,True,13)
        if len(Rows)>Count:
            self._Button("Up",(Width-68,4,29,26),"↑")
            self._Button("Down",(Width-35,4,29,26),"↓")
        for Index,(Kind,Key,Label) in enumerate(Rows[self._Offset:self._Offset+Count]):
            Y = 36+Index*28
            Box = (5,Y,Width-10,27)
            self._Headers[Kind,Key] = Box
            if Kind=="Group":
                self._Box(Box,self._Soft,4)
                self._Text(12,Y+13,("+  " if Key in self._Closed_Groups else "−  ")+Label,Width-30,self._Ink,True)
            else:
                if Key==self._Selected:
                    self._Box(Box,self._Over,4)
                self._Text(20,Y+13,Label,Width//2-24,self._Ink)
                self._Text(Width//2+4,Y+13,self._Properties[Key],Width//2-14,self._Ink)
        self._Box((6,Height-43,Width-12,1),self._Border_Color)
        self._Button("Apply",(Width-74,Height-38,67,31),"Apply",True)

    def _Choose(self, Key):
        if Key=="Apply":
            self.Commit()
        elif Key in ("Up","Down"):
            self._Offset += 1 if Key=="Down" else -1
        elif Key[0]=="Group":
            self._Closed_Groups.symmetric_difference_update({Key[1]})
        else:
            self.Select(Key[1])
            if isinstance(self.Get(Key[1]),bool):
                self.Edit(Key[1],not self.Get(Key[1]))
            else:
                self.Focus()
        if self._Widget:
            self._Widget.Refresh(False)

class Font_Picker(Control):
    _Config_Default = Settings("Font_Picker")

    def Get(self):
        return self.Config_Get("Font_Family","Font_Size","Font_Weight")

    def Set(self, Value):
        if isinstance(Value,str):
            Value = {"Font_Family":Value}
        self.Config(**{Key:Value[Key] for Key in self.Get() if Key in Value})
        return self

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        self._Headers["Open"] = (0,0,Width,Height)
        self._Text(12,Height//2,"Aa",31,self._Accent,True,16)
        self._Text(45,Height//2,f"{self._Font_Family}   {self._Font_Size}",Width-76,self._Ink,Size=13)
        self._Drawing.line((Width-24,Height//2-2,Width-19,Height//2+3,Width-14,Height//2-2),fill=self._Hint,width=2)

    def _Choose(self, Key):
        self.Open()

    def Open(self, Left=None, Top=None):
        return self._Show_Panel(_Fonts,328,328,self._Accept,Left,Top)

    def _Accept(self, Event):
        Before = self.Get()
        self.Set(Event.value)
        if self.Get()!=Before:
            self._Changed("Choose",self.Get())

class _Fonts(Control):
    def __init__(self, Window, Owner, **Options):
        self._Owner = Owner
        self._Sample = None
        self._Font = Owner._Target.Get()
        self._Families = list(dict.fromkeys([self._Font["Font_Family"],*Items(Owner._Target._Choices)]))
        self._Offset = 0
        super().__init__(Window,**Options)

    def _Arrange(self):
        Width, Height = self._Widget.GetClientSize()
        Sample = dict(self._Font)
        Sample["Font_Size"] = min(34,Sample["Font_Size"])
        Options = dict(Left=10,Top=9,Width=max(1,Width-20),Height=max(1,Height//5),Value="Aa   Gluonix   123",
                       Background=self._Palette()["Surface_Color"],Foreground=self._Palette()["Foreground"],**Sample)
        if self._Sample is None:
            self._Sample = Label(self,**Options).Create()
        else:
            self._Sample.Config(**Options)
        super()._Arrange()

    def _Paint(self, Width, Height):
        self._Start(Width,Height)
        Start = Height//5+17
        Row = max(1,(Height-Start-92)//5)
        for Index, Family in enumerate(self._Families[self._Offset:self._Offset+5]):
            self._Button(("Family",Family),(10,Start+Index*Row,Width-60,Row-1),Family,Family==self._Font["Font_Family"])
        self._Button("Up",(Width-42,Start,32,Row),"↑")
        self._Button("Down",(Width-42,Start+Row+4,32,Row),"↓")
        self._Button("Less",(10,Height-83,36,32),"−")
        self._Text(80,Height-67,self._Font["Font_Size"],58,self._Ink,True,15,"mm")
        self._Button("More",(110,Height-83,36,32),"+")
        self._Button("Bold",(Width-92,Height-83,82,32),"Bold",self._Font["Font_Weight"]=="bold")
        self._Button("Cancel",(Width-187,Height-42,83,32),"Cancel",Quiet=True)
        self._Button("Apply",(Width-96,Height-42,86,32),"Apply",True)

    def _Choose(self, Key):
        if Key=="Apply":
            return self._Owner.Commit(dict(self._Font))
        if Key=="Cancel":
            return self._Owner.Close()
        if isinstance(Key,tuple):
            self._Font["Font_Family"] = Key[1]
        elif Key=="Bold":
            self._Font["Font_Weight"] = "normal" if self._Font["Font_Weight"]=="bold" else "bold"
        elif Key in ("Up","Down"):
            self._Offset = max(0,min(len(self._Families)-5,self._Offset+(1 if Key=="Down" else -1)))
        else:
            self._Font["Font_Size"] = max(1,min(200,self._Font["Font_Size"]+(1 if Key=="More" else -1)))
        self._Arrange()
