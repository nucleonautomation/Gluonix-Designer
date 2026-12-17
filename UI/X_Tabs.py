"""Named panels with tab or accordion navigation. Moving a tab preserves its frame."""

from .X_Platform import Toolkit
from .X_Regions import Names
from .X_Workbench import Container

class Pages(Container):
    _Config_Default = dict(Container._Config_Default, Choices="",Active="")

    def _Options(self):
        Options = super()._Options()
        Keys = Names(self._Choices)
        if self._Active not in Keys:
            self._Active = Keys[0] if Keys else ""
        Options.update(Active=self._Active,Choices=Keys)
        return Options

    def Get(self):
        return self._Active

    def Set(self, Value):
        return self.Select(Value)

    def Add(self, Name):
        Keys = Names(self._Choices)
        if not isinstance(Name,str) or not Name.strip() or Name!=Name.strip() or "," in Name or Name in Keys:
            raise ValueError("Choose a unique nonempty page name without commas.")
        self._Choices = Keys+[Name]
        self._Arrange()
        return self._Panes.get(Name)

    def _Require_Page(self, Name):
        Keys = Names(self._Choices)
        if Name not in Keys:
            raise ValueError("Unknown page "+str(Name))
        return Keys

    def Select(self, Name):
        self._Require_Page(Name)
        self._Active = Name
        self._Arrange()
        self._Changed("Select",Name)
        return self

    def _Key(self, Event):
        Keys = Names(self._Choices)
        Code = Event.event.GetKeyCode()
        if Keys and Code in (Toolkit.WXK_LEFT,Toolkit.WXK_RIGHT,Toolkit.WXK_UP,Toolkit.WXK_DOWN):
            Offset = 1 if Code in (Toolkit.WXK_RIGHT,Toolkit.WXK_DOWN) else -1
            self.Select(Keys[(Keys.index(self._Active)+Offset)%len(Keys)])
        else:
            Event.event.Skip()

class Tabs(Pages):
    _Config_Default = dict(Pages._Config_Default, Closable=True, Reorderable=True, Tab_Width=132, Header_Only=False)

    def _Arrange(self):
        super()._Arrange()
        Size = self._Widget.GetClientSize()
        Width, Height = Size.width,min(Size.height,self._Header_Size)
        Keys = Names(self._Choices)
        self._Headers = {}
        if not Keys:
            return
        Step = max(56,int(self._Tab_Width))
        Extra = len(Keys)*Step>Width
        Room = max(1,(Width-(48 if Extra else 0))//Step)
        First = max(0,Keys.index(self._Active)-Room+1)
        Step = min(Step,max(1,Width-(48 if Extra else 0)))
        X = 24 if Extra else 0
        if Extra:
            self._Headers[("Previous","")] = (0,0,23,Height)
            self._Headers[("Next","")] = (Width-23,0,23,Height)
        for Name in Keys[First:First+Room]:
            Close = min(Step//3,24) if self._Closable else 0
            self._Headers[("Select",Name)] = (X,0,Step-Close,Height)
            if Close:
                self._Headers[("Close",Name)] = (X+Step-Close,0,Close,Height)
            X += Step

    def _Paint(self, Width, Height):
        self._Box((0,0,Width,self._Header_Size),self._Surface_Color)
        for Key, Box in self._Headers.items():
            Action, Name = Key
            X,Y,W,H = Box
            Active = bool(Name) and Name==self._Active
            if Key==self._Hover_Key or Active:
                self._Box(Box,self._Highlight if Key==self._Hover_Key else self._Background)
            if Active:
                self._Box((X,H-2,W,2),self._Accent)
            Label = {"Close":"×","Next":"›","Previous":"‹"}.get(Action,Name)
            self._Text(X+W//2,H//2,Label,W-6,self._Accent if Active else self._Foreground,Active,
                       self._Font_Size if Name==Label else 16,"mm")

    def _Choose(self, Key):
        Action, Name = Key
        if Action=="Select":
            self.Select(Name)
        elif Action=="Close":
            self.Close(Name)
        else:
            Keys = Names(self._Choices)
            Offset = 1 if Action=="Next" else -1
            self.Select(Keys[(Keys.index(self._Active)+Offset)%len(Keys)])

    def _Release(self, Event):
        Target = self._Hit(Event)
        if self._Reorderable and self._Held and self._Held[0]=="Select" and Target and Target[1] and Target[1]!=self._Held[1]:
            Name = self._Held[1]
            self._Held = None
            if self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self.Reorder(Name,Names(self._Choices).index(Target[1]))
        else:
            super()._Release(Event)

    def Reorder(self, Name, Index):
        Keys = self._Require_Page(Name)
        if type(Index) is not int or not 0<=Index<len(Keys):
            raise ValueError("Tab index out of range.")
        Old = Keys.index(Name)
        Keys.remove(Name)
        Keys.insert(Index,Name)
        self._Choices = Keys
        self._Arrange()
        self._Changed("Move",Name,index=Index,previous=Old)
        return self

    def Close(self, Name):
        Keys = self._Require_Page(Name)
        Index = Keys.index(Name)
        Keys.remove(Name)
        if Name==self._Active:
            self._Active = Keys[min(Index,len(Keys)-1)] if Keys else ""
        self._Choices = Keys
        self._Arrange()
        self._Changed("Close",Name,index=Index)
        return self

class Accordion(Pages):
    _Config_Default = dict(Pages._Config_Default, Multiple=False)

    def _Options(self):
        Options = super()._Options()
        Open = getattr(self,"_Open_Sections",None)
        if Open is None or self._Active!=getattr(self,"_Last_Active",None):
            Open = [self._Active] if self._Active else []
        self._Last_Active = self._Active
        self._Open_Sections = [Name for Name in Open if Name in Options["Choices"]]
        if not self._Multiple:
            self._Open_Sections = self._Open_Sections[-1:]
            if self._Open_Sections:
                self._Active = self._Last_Active = self._Open_Sections[0]
        Options["Expanded"] = self._Open_Sections
        return Options

    def _Paint(self, Width, Height):
        for Name,Box in self._Headers.items():
            X,Y,W,H = Box
            Active = Name in self._Visible
            self._Box(Box,self._Highlight if Active or Name==self._Hover_Key else self._Surface_Color)
            Color = self._Accent if Active else self._Foreground
            Middle = Y+H//2
            Points = [(12,Middle-2),(16,Middle+2),(20,Middle-2)] if Active else [(14,Middle-4),(18,Middle),(14,Middle+4)]
            self._Drawing.line(Points,fill=Color,width=2)
            self._Text(30,Middle,Name,W-38,Color,True)

    def _Choose(self, Name):
        self.Toggle(Name)

    def Expanded(self):
        return list(self._Open_Sections)

    def Select(self, Name):
        self._Require_Page(Name)
        self._Active = self._Last_Active = Name
        if not self._Multiple:
            self._Open_Sections = []
        if Name not in self._Open_Sections:
            self._Open_Sections.append(Name)
        self._Arrange()
        self._Changed("Expand",Name)
        return self

    def Toggle(self, Name):
        self._Require_Page(Name)
        if Name not in self._Open_Sections:
            return self.Select(Name)
        self._Open_Sections.remove(Name)
        self._Arrange()
        self._Changed("Collapse",Name)
        return self

    def _Key(self, Event):
        if Event.event.GetKeyCode() in (Toolkit.WXK_RETURN,Toolkit.WXK_SPACE) and self._Active:
            self.Toggle(self._Active)
        else:
            super()._Key(Event)
