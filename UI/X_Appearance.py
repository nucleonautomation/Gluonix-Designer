"""Project color defaults and the preference of the current window or browser."""

import os
import subprocess
from threading import Thread
from types import SimpleNamespace
import sys

def Native_Theme():
    try:
        if sys.platform=="win32":
            import winreg
            Key = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,Key) as Settings:
                return "Dark" if winreg.QueryValueEx(Settings,"AppsUseLightTheme")[0]==0 else "Light"
        if sys.platform=="darwin":
            Command = ["defaults","read","-g","AppleInterfaceStyle"]
        elif os.environ.get("GTK_THEME"):
            return "Dark" if "dark" in os.environ["GTK_THEME"].lower() else "Light"
        else:
            Command = ["gsettings","get","org.gnome.desktop.interface","color-scheme"]
        Result = subprocess.run(Command,capture_output=True,timeout=1,check=True)
        return "Dark" if b"dark" in Result.stdout.lower() else "Light"
    except (OSError,subprocess.SubprocessError):
        return "Light"

def System_Theme():
    from .X_Platform import Base, Toolkit
    if Base=="WB":
        return getattr(Toolkit.GetApp(),"_System_Theme","Light")
    return Native_Theme()

def Automatic(Name, Palettes):
    # An existing custom palette named Auto keeps its original meaning.
    return Name=="Auto" and Name not in Palettes

def Require_Theme(Name, Palettes):
    if Automatic(Name,Palettes):
        if not {"Light","Dark"}.issubset(Palettes):
            raise ValueError("Automatic appearance requires Light and Dark palettes.")
    elif not isinstance(Name,str) or Name not in Palettes:
        raise ValueError("Select an available theme.")
    return Name

_Surface = {"#EEF0F6","#F1F3FF","#F2F4FC","#F3F5FB","#F3F4F6","#E5E9F6","#DFE7F5","#D9DDF6"}
_Text = {"#000000","#182442","#202941","#1B2B42"}
_Borders = {"#000000","#C9D2E2","#CAD1E0","#D5DBE9","#DFE4EF"}
_Special = {
    "Code": {"Theme":("basicLight","basicDark"), "Line_Number_Background":("#e5e7eb","#1E293B"),
             "Line_Number_Foreground":("#64748b","#A7B8CF")},
    "Chart": {"Grid_Color":("#e5e7eb","#425373"), "Axis_Color":("#111827","#D5DEF0"),
              "Text_Color":("#111827","#F1F5FF")},
    "Flowchart": {"Grid_Color":("#17202C","#344663"), "Edge_Color":("#111827","#A7B8CF"),
                  "Preview_Edge_Color":("#000000","#F1F5FF")},
    "Switch": {"Background":("#e2e8f0","#425373"), "Foreground":("#334155","#E3EAF6")},
    "List": {"Select_Foreground":("#000000","#F1F5FF"),"Select_Background":("#A1BEF7","#394D73")},
    "Select": {"Highlight_Background_Color":("#aed6f1","#394D73"),"Highlight_Foreground_Color":("#000000","#F1F5FF")},
    "Tree": {"Hover_Background":("#eef4fb","#263753"), "Background_Selected":("#d0e4f5","#394D73"),
             "Foreground_Selected":("#000000","#F1F5FF")},
    "Table": {"Cell_Background":("#ffffff","#101827"),"Cell_Foreground":("#000000","#F1F5FF"),
              "Heading_Background":("#f3f4f6","#202D44"), "Heading_Foreground":("#000000","#F1F5FF"),
              "Edit_Background":("#ffffff","#202D44"), "Edit_Foreground":("#000000","#F1F5FF"),
              "Grid_Color":("#d9d9d9","#425373"), "Selected_Background":("#d0e4f5","#394D73")},
}

_Special["Log"] = {Key:Pair for Key,Pair in _Special["Table"].items() if not Key.startswith("Edit_")}
for Kind in ("Tabs","Document_Tabs","Accordion","Dock","Splitter","Command_Palette"):
    _Special[Kind] = {"Surface_Color":("#F3F5FB","#202D44"),"Highlight":("#EFEEFF","#374965"),
                      "Muted":("#65718B","#B2BFD5")}

def _Default_Colors(Item, Palette, Dark):
    Kind = Item.get("kind","Screen")
    Props = Item["props"]
    Values = {}
    Background = Props.get("Background","#FFFFFF" if Kind=="Tree" else False)
    Fill = str(Background).upper()
    if Kind=="Tree" and "Border_Color" not in Props:
        Values["Border_Color"] = "#425373" if Dark else "#000000"
    Neutral = not Background or Fill=="#FFFFFF" or Fill in _Surface
    if Kind=="Line" and str(Props.get("Background","#000000")).upper()=="#000000":
        Values["Background"] = "#576988" if Dark else "#000000"
    elif Fill=="#FFFFFF" or Fill in _Surface:
        Key = "Background" if Fill=="#FFFFFF" else "Surface"
        Values["Background"] = Palette.get(Key,"#101827" if Key=="Background" else "#202D44") if Dark else Background
    if Neutral and Kind not in ("Screen","Frame","Line","Dynamic","Editor","Image","Scene","Bar","Circular","Scale","Knob"):
        Foreground = Props.get("Foreground","#000000")
        Ink = str(Foreground).upper()
        if Ink in _Text:
            Values["Foreground"] = Palette.get("Foreground","#F1F5FF") if Dark else Foreground
        elif Ink=="#66728A":
            Values["Foreground"] = "#B2BFD5" if Dark else Foreground
        elif Ink=="#5146DE":
            Values["Foreground"] = Palette.get("Primary","#9387FF") if Dark else Foreground
    if str(Props.get("Border_Color")).upper() in _Borders:
        Values["Border_Color"] = "#425373" if Dark else Props["Border_Color"]
    for Key,(Light_Value,Dark_Value) in _Special.get(Kind,{}).items():
        Value = Props.get(Key,Light_Value)
        if str(Value).lower()==Light_Value.lower():
            Values[Key] = Dark_Value if Dark else Value
    return Values

def Theme_Values(Item, Palette, Name, Defaults):
    Values = _Default_Colors(Item,Palette,Name=="Dark") if Defaults else {}
    for Key,Token in Item.get("tokens",{}).items():
        if Token not in Palette:
            raise ValueError("Missing theme value "+Token)
        Values[Key] = Palette[Token]
    return Values

_Palettes = dict(Light=dict(Background="#FFFFFF",Surface="#F3F5FB",Foreground="#202941",Primary="#5146DE"),
                 Dark=dict(Background="#101827",Surface="#202D44",Foreground="#F1F5FF",Primary="#9387FF"))

def Apply_Widget(Widget, Initial=False):
    # Remember the authored colors independently of the current rendered palette.
    if not hasattr(Widget,"_Theme_Tokens"):
        for Child in list(getattr(Widget,"_Child_Widget",[])):
            Apply_Widget(Child)
        return
    Root = Widget._GUI
    Props = getattr(Widget,"_Theme_Source",None)
    if Props is None:
        Props = Widget._Theme_Source = {Key:getattr(Widget,"_"+Key) for Key in Widget._Config
                                        if Key in ("Theme","Background","Foreground","Muted","Highlight","Accent") or
                                        Key.endswith(("_Background","_Foreground","_Color"))}
    Last = getattr(Widget,"_Theme_Applied",{})
    for Key, Value in Last.items():
        Current = getattr(Widget,"_"+Key)
        if Current!=Value:
            Props[Key] = Current
            Widget._Authored_Colors.add(Key)
    Tokens = Widget._Theme_Tokens
    Item = dict(kind=Widget._Type,props=Props,tokens=Tokens)
    Values = Theme_Values(Item,vars(Root.Theme),Root._Resolved_Theme,Root._Theme_Defaults)
    Changes = {Key:Value for Key,Value in Values.items() if Key in Props and (Key in Tokens or Key not in Widget._Authored_Colors)}
    for Key in Last:
        Changes.setdefault(Key,Props[Key])
    Widget._Theme_Applied = Changes
    if Initial:
        for Key, Value in Changes.items():
            setattr(Widget,"_"+Key,Value)
    elif Widget._Widget_Alive():
        Listener = Widget._On_Change
        Widget._On_Change = False
        try:
            Changed = {Key:Value for Key,Value in Changes.items() if getattr(Widget,"_"+Key)!=Value}
            if Changed:
                Widget.Config(**Changed)
            else:
                Widget._Apply_Style()
        finally:
            Widget._On_Change = Listener
        for Child in list(Widget._Child_Widget):
            Apply_Widget(Child)

class Application_Theme:
    @property
    def Theme(self):
        if not hasattr(self,"_Palette"):
            self._Palette = SimpleNamespace(**_Palettes["Light"])
        return self._Palette

    def Inspect(self):
        return dict(Theme_Mode=self._Theme_Mode or "Light",Theme=getattr(self,"_Resolved_Theme","Light"))

    def Set_Theme(self, Name):
        Palettes = self._Theme_Palettes or _Palettes
        self._Theme_Mode = Require_Theme(Name,Palettes)
        if getattr(self,"_Preference_Timer",None):
            self.After_Cancel(self._Preference_Timer)
            self._Preference_Timer = None
        from .X_Platform import Base
        if self._Created and Base!="WB" and sys.platform!="win32" and not os.environ.get("GTK_THEME") and Automatic(Name,Palettes):
            self._Read_Preference()
        else:
            self._Apply_Theme()
        return self

    def _Preference_Changed(self, Name):
        if Automatic(self._Theme_Mode,self._Theme_Palettes or _Palettes) and getattr(self,"_Resolved_Theme",None)!=Name:
            self._Resolve_Theme(Name)

    def _Read_Preference(self):
        # Poll desktop settings off the UI thread. Only the UI timer applies the result.
        if self._Window_Closed or not Automatic(self._Theme_Mode,self._Theme_Palettes or _Palettes):
            return
        Result = []
        def _Receive():
            if self._Window_Closed:
                return
            if not Result:
                self._Preference_Timer = self.After(60,_Receive)
                return
            self._Preference_Timer = self.After(2000,self._Read_Preference)
            self._Preference_Changed(Result[0])
        Thread(target=lambda:Result.append(Native_Theme()),daemon=True).start()
        self._Preference_Timer = self.After(60,_Receive)

    def _Apply_Theme(self):
        if self._Theme_Mode:
            from .X_Platform import Base
            Palettes = self._Theme_Palettes or _Palettes
            Auto = Automatic(Require_Theme(self._Theme_Mode,Palettes),Palettes)
            self._Resolve_Theme(System_Theme() if Auto else self._Theme_Mode)
            if Auto and Base!="WB" and self._Created and not getattr(self,"_Preference_Timer",None):
                self._Preference_Timer = self.After(2000,self._Read_Preference)
        return self

    def _Resolve_Theme(self, Name):
        Previous = getattr(self,"_Resolved_Theme","Light")
        Palette = (self._Theme_Palettes or _Palettes)[Name]
        self._Resolved_Theme = Name
        vars(self.Theme).clear()
        vars(self.Theme).update(Palette)
        if self._Theme_Defaults:
            self._Background = Palette["Background"]
            if self._Body:
                from .X_Base import _Color
                self._Body.SetBackgroundColour(_Color(self._Background))
                self._Body.Refresh(False)
        for Child in list(self._Widget)+list(self._Popup):
            Apply_Widget(Child)
        if Previous!=Name and self._Created and self._On_Theme_Change:
            self._On_Theme_Change(self)
