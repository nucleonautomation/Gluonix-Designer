"""Shared styling, input safety and popup ownership for interactive controls."""

from .X_Workbench import Surface, _Font, _Wide_Text
from .X_Control_Values import Defaults, Sizes, Require_Control
from .X_Pickers import Picker_Window

def Settings(Kind):
    Width, Height = Sizes[Kind]
    return dict(Control._Config_Default,Width=Width,Height=Height,**Defaults[Kind])

class Editable:
    def Open_Keyboard(self, Numeric=None, Left=None, Top=None):
        """Open the popup for the editable portion of this control."""
        if self._Editor and self._Widget_Alive() and not self._Disable:
            return self._Editor.Open_Keyboard(Numeric,Left,Top)

class Control(Surface):
    _Config_Default = dict(Surface._Config_Default,Disable=False,Border_Color="#D5DBE9",Border_Size=1,Border_Radius=6)

    def __init__(self, Main, **Options):
        self._Popup = None
        self._Editor = None
        self._Reset_Input = False
        self._Updating = False
        super().__init__(Main,**Options)

    def Config(self, **Options):
        Require_Control(self._Type,{**self._Options(),**Options})
        self._Reset_Input = bool({"Value","Mask","Minimum","Maximum","Precision"} & Options.keys())
        if self._Type=="Property_Grid" and "Choices" in Options:
            self._Reset_Input = True
        try:
            return super().Config(**Options)
        finally:
            self._Reset_Input = False

    def _Arrange(self):
        self._Widget.Refresh(False)

    def _Palette(self):
        Colors = self.Config_Get("Background","Foreground","Muted","Accent","Surface_Color","Highlight","Border_Color")
        if self._GUI._Picker_Luminance(self._Background)<0.5:
            for Key, Color in (("Muted","#B2BBD0"),("Surface_Color","#24314C"),("Highlight","#394766"),("Border_Color","#425376")):
                if Colors[Key]==self._Config_Default[Key]:
                    Colors[Key]=Color
            Colors["Foreground"] = self._GUI._Picker_Readable_Foreground(self._Background, self._Foreground)
        return Colors

    def _Start(self, Width, Height):
        self._Headers = {}
        Colors = self._Palette()
        self._Ink, self._Soft, self._Over = Colors["Foreground"],Colors["Surface_Color"],Colors["Highlight"]
        self._Hint = Colors["Muted"]
        self._Drawing.rounded_rectangle((0,0,Width-1,Height-1),self._Border_Radius,
                                       outline=Colors["Border_Color"],width=max(0,self._Border_Size))

    def _Button(self, Key, Box, Text, Active=False, Quiet=False):
        X,Y,W,H = Box
        if W<1 or H<1:
            return
        self._Headers[Key] = Box
        Color = self._Accent if Active else self._Over if Key==self._Hover_Key else self._Background if Quiet else self._Soft
        self._Box(Box,Color,5)
        Ink = self._GUI._Picker_Readable_Foreground(Color,"#FFFFFF") if Active else self._Ink
        self._Text(X+W//2,Y+H//2,Text,W-4,Ink,Active,Anchor="mm")

    def _Measure(self, Text):
        Text = str(Text)
        return int(_Font(self._Font_Size,False,_Wide_Text(Text)).getlength(Text))+1

    def _Press(self, Event):
        if not self._Disable:
            super()._Press(Event)

    def _Show_Panel(self, Panel, Width, Height, Function, Left, Top):
        if self._Design_Mode or self._Disable or not self._Widget:
            return None
        self._Popup = Picker_Window(self._GUI,self._Type,self,Function,None,Left,Top,True,Width,
                                    self._Palette(),Panel,Height)
        return self._Popup

    def _Input_Box(self, Box, Value, Placeholder="", Keyboard="Off", Change=None, Key=None):
        if self._Design_Mode:
            return
        from .X_Entry import Entry
        from .X_Platform import Toolkit
        X,Y,W,H = Box
        Palette = self._Palette()
        Options = dict(Left=X,Top=Y,Width=max(1,W),Height=max(1,H),Mode="Place",Align="left",Padding=5,
                       Font_Family="Segoe UI",Font_Size=12,Placeholder=Placeholder,Keyboard=Keyboard,
                       Disable=self._Disable,Border_Size=0,Background=Palette["Background"],Foreground=Palette["Foreground"])
        if self._Editor is None:
            self._Editor = Entry(self,Value=str(Value),**Options).Create()
            if Change:
                self._Editor.Bind(On_Change=Change)
            if Key:
                self._Editor._Input.Bind(Toolkit.EVT_KEY_DOWN,Key)
        else:
            self._Updating = True
            try:
                # A resize or theme change must keep the draft between key presses.
                Draft = str(Value) if self._Reset_Input else self._Editor.Get()
                self._Editor.Config(Value=Draft,**Options)
            finally:
                self._Updating = False

    def _Write(self, Value):
        if self._Editor and self._Editor.Get()!=str(Value):
            self._Updating = True
            try:
                self._Editor.Set(str(Value))
                self._Editor._Input.SetInsertionPointEnd()
            finally:
                self._Updating = False
        if self._Widget:
            self._Widget.Refresh(False)

    def Focus(self):
        return self._Editor.Focus() if self._Editor else super().Focus()

    def Close(self):
        if self._Popup:
            self._Popup.Close()
            self._Popup = None

    def Hide(self):
        self.Close()
        return super().Hide()

    def Delete(self):
        self.Close()
        return super().Delete()
