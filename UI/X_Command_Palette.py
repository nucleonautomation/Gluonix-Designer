"""Searchable command rows with keyboard and pointer navigation."""

from .X_Platform import Toolkit
from .X_Workbench import Surface
from .X_Entry import Entry

def Require_Command_Row(Row):
    if isinstance(Row,str):
        return Row,"",None
    if not isinstance(Row,(tuple,list)) or len(Row)!=3:
        raise ValueError("Use a label or a (label, detail, action) row.")
    Label, Detail, Action = Row
    if not isinstance(Label,str) or not isinstance(Detail,str) or (Action is not None and Action is not False and not callable(Action)):
        raise ValueError("Use text for the label and detail, and a callable or None for the action.")
    return Label,Detail,Action

class Command_Palette(Surface):
    _Config_Default = dict(Surface._Config_Default, Title="Commands", Placeholder="Filter commands", Choices="",
                           Row_Height=37, Home_Label="", Title_Color="#192138", Border_Color="#DFE4EF")

    def __init__(self, Main, **Options):
        self._Search = self._Provider = None
        self._Commands = []
        self._Matches = []
        self._Index = 0
        self._Selected = None
        self._Dismiss = self._Home = None
        self._Last_Choices = ""
        super().__init__(Main,**Options)

    def _Arrange(self):
        Size = self._Widget.GetClientSize()
        self._Count = max(1,(Size.height-153)//max(22,self._Row_Height))
        if not self._Design_Mode:
            Settings = dict(Width=max(1,Size.width-32),Background=self._Surface_Color,Foreground=self._Foreground,
                            Placeholder=self._Placeholder,Placeholder_Color=self._Muted,Border_Color=self._Border_Color)
            if not self._Search:
                self._Search = Entry(self,Left=16,Top=58,Height=36,Padding=7,Font_Size=12,Font_Family="Segoe UI",
                                     Align="left",Border_Size=1,Border_Radius=5,**Settings).Create()
                self._Search.Bind(On_Change=self._Filter)
                self._Search._Input.Bind(Toolkit.EVT_KEY_DOWN,self._Search_Key)
                self.Bind(On_Mouse_Wheel=lambda Event:self.Move_Selection(self._Count if Event.event.GetWheelRotation()<0 else -self._Count))
            elif any(getattr(self._Search,"_"+Key)!=Value for Key,Value in Settings.items()):
                self._Search.Config(Value=self._Search.Get(),**Settings)
        if self._Last_Choices != self._Choices:
            self._Last_Choices = self._Choices
            Choices = self._Choices
            if isinstance(Choices,str):
                Choices = [Label.strip() for Label in Choices.split(",") if Label.strip()]
            self.Set_Commands(Choices)
        self.Redraw()

    def Delete(self):
        super().Delete()
        self._Search = None

    def Redraw(self):
        if not self._Widget:
            return
        # Input can arrive between a new filter result and the next paint.
        Size = self._Widget.GetClientSize()
        Width, Height = Size.width, Size.height
        self._Headers = {"Close":(Width-45,8,32,30), "Previous":(Width-166,Height-37,31,29), "Next":(Width-50,Height-37,31,29)}
        if getattr(self,"_Select_First",False) and self._Matches:
            self._Headers["Open"] = (Width-246,Height-37,72,29)
        if self._Home_Label:
            self._Headers["Home"] = (Width-129,8,77,30)
        Count = getattr(self,"_Count",1)
        First = self._Index//Count*Count
        Row_Height = max(22,self._Row_Height)
        for Number in range(First,min(First+Count,len(self._Matches))):
            self._Headers[Number] = (13,105+(Number-First)*Row_Height,Width-26,Row_Height-2)
        self._Widget.Refresh(False)

    def Set_Commands(self, Commands, Provider=None):
        """Accept strings or (label, detail, callback) rows. Provider receives the search text."""
        self._Commands = list(Commands)
        self._Provider = Provider
        self._Filter()
        return self

    def Add(self, Label, Detail="", Action=None):
        self._Commands.append((Label,Detail,Action))
        self._Filter()
        return self

    def Navigation(self, Dismiss=None, Home=None):
        self._Dismiss,self._Home = Dismiss,Home
        return self

    def _Filter(self, Event=None):
        Query = self._Search.Get() if self._Search else ""
        Words = Query.casefold().split()
        Rows = self._Provider(Query) if self._Provider else self._Commands
        self._Matches = []
        for Row in Rows:
            Label, Detail, Action = Require_Command_Row(Row)
            if self._Provider or all(Word in (Label+" "+Detail).casefold() for Word in Words):
                self._Matches.append((Label,Detail,Action))
        # Enter in Designer should run the named command before a looser word match.
        if Words and not self._Provider and getattr(self,"_Select_First",False):
            Exact = " ".join(Words)
            self._Matches.sort(key=lambda Row:Row[0].casefold()!=Exact)
        self._Index = 0
        self.Redraw()

    def Search(self, Query):
        self._Search.Set(Query)
        return self.Results()

    def Results(self):
        return [Row[0] for Row in self._Matches]

    def Focus(self):
        if self._Search:
            self._Search.Focus()
        return self

    def Get(self):
        return self._Selected

    def Set(self, Value):
        return self.Search(Value)

    def Move_Selection(self, Delta):
        self._Index = min(max(0,len(self._Matches)-1),max(0,self._Index+Delta))
        self.Redraw()

    def Choose(self, Index=None):
        Number = self._Index if Index is None else Index
        if type(Number) is not int or not 0<=Number<len(self._Matches):
            return False
        Label, Detail, Action = self._Matches[Number]
        self._Selected = Label
        self._Changed("Choose",Label,index=Number,detail=Detail)
        if callable(Action):
            Action()
        return True

    def Dismiss(self):
        if self._Dismiss:
            self._Dismiss()
        else:
            self.Hide()

    def _Search_Key(self, Event):
        Code = Event.GetKeyCode()
        if Code==Toolkit.WXK_ESCAPE:
            self.Dismiss()
        elif Code in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            self.Choose()
        elif Code in (Toolkit.WXK_UP,Toolkit.WXK_DOWN):
            self.Move_Selection(1 if Code==Toolkit.WXK_DOWN else -1)
        else:
            Event.Skip()

    def _Key(self, Event):
        self._Search_Key(Event.event)

    def _Choose(self, Key):
        if Key=="Open":
            self.Choose()
        elif Key=="Close":
            self.Dismiss()
        elif Key=="Home" and self._Home:
            self._Home()
        elif Key in ("Next","Previous"):
            self.Move_Selection(self._Count if Key=="Next" else -self._Count)
        elif isinstance(Key,int):
            if getattr(self,"_Select_First",False):
                self._Index = Key
                self._Search.Focus()
                self.Redraw()
            else:
                self.Choose(Key)

    def _Paint(self, Width, Height):
        if not self._Headers:
            return
        self._Drawing.rectangle((0,0,Width-1,Height-1),outline=self._Border_Color)
        self._Box((0,0,Width,47),self._Title_Color)
        self._Text(18,24,self._Title,Width-(170 if self._Home_Label else 74),"#FFFFFF",True,16)
        def _Button(Key, Label, Dark=False):
            Box = self._Headers[Key]
            X,Y,W,H = Box
            self._Box(Box,"#394866" if Dark else self._Surface_Color,5)
            self._Text(X+W//2,Y+H//2,Label,W-4,"#FFFFFF" if Dark else self._Foreground,True,14,"mm")
        if self._Home_Label:
            _Button("Home",self._Home_Label,True)
        _Button("Close","×",True)
        if self._Design_Mode:
            self._Box((16,58,Width-32,36),self._Surface_Color,5)
            self._Text(25,76,self._Placeholder,Width-52,self._Muted)
        Count = getattr(self,"_Count",1)
        First = self._Index//Count*Count
        Row_Height = max(22,self._Row_Height)
        for Number,(Label,Detail,Action) in enumerate(self._Matches[First:First+Count],First):
            Box = self._Headers[Number]
            Y = Box[1]
            Active = self._Index==Number
            if Active or self._Hover_Key==Number:
                self._Box(Box,self._Highlight if Active else self._Surface_Color,5)
            self._Text(24,Y+Row_Height//2,Label,Width//2-30 if Detail else Width-48,self._Accent if Active else self._Foreground,Active)
            if Detail:
                self._Text(Width-24,Y+Row_Height//2,Detail,Width//2-16,self._Muted,False,12,"rm")
        if not self._Matches:
            self._Text(24,124,"No matches",Width-48,self._Muted)
        self._Box((14,Height-44,Width-28,1),self._Border_Color)
        Help = "    /    ↑ ↓ Select     Enter Open     Esc Close" if Width>=580 else ""
        self._Text(19,Height-21,str(len(self._Matches))+(" result" if len(self._Matches)==1 else " results")+Help,Width-(260 if "Open" in self._Headers else 190),self._Muted,False,12)
        if "Open" in self._Headers:
            _Button("Open","Open",True)
        _Button("Previous","‹")
        _Button("Next","›")
        self._Text(Width-93,Height-22,f"{First//Count+1} / {max(1,(len(self._Matches)+Count-1)//Count)}",78,self._Muted,False,12,"mm")
