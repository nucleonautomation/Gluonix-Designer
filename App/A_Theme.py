"""Per-workspace colors for Designer controls. Project controls keep their own colors."""

import os
import uuid

Ink = "#202941"
Muted = "#65718B"
Stroke = "#DFE4EF"
Pale = "#F5F7FC"
White = "#FFFFFF"
Violet = "#5549E8"
Tint = "#EFEEFF"
Navy = "#192138"
Green = "#50E0AB"
Canvas = "#E9EDF6"

# Text and fills have different contrast requirements for white and the accent.
_Dark_Surfaces = {
    Navy: "#0C1221", White: "#192235", Pale: "#121B2D", Stroke: "#334159",
    Tint: "#302E59", Violet: "#6354E8", Canvas: "#0E1626",
    "#E5E9F6": "#293852", "#4136C9": "#5143CC", "#394661": "#293852",
    "#10182B": "#161F32", "#404E70": "#394868", "#394866": "#2B3752",
    "#D6DCEA": "#090F1B", "#CDD4E6": "#475572", "#E7ECF5": "#10192A",
    "#FFF1D7": "#48351E", "#DDF7ED": "#113D39", "#E5F7EE": "#123933",
    "#E8E9FF": "#333161", "#F0EDFF": "#302C53", "#EEF1F6": "#283348",
}
_Dark_Ink = {
    Ink: "#EBF0FB", Muted: "#AFBCD4", Violet: "#B2A5FF", Stroke: "#334159",
    "#9BA7BD": "#8897B2", "#AB3548": "#FF96A7", "#AD394B": "#FF96A7", "#B33342": "#FF96A7",
    "#905809": "#FFD28B", "#096C5A": "#83E7C7", "#117767": "#6BDEBE", "#5342C6": "#C4B9FF",
    "#A6AEC8": "#50617E", "#AEB9D3": "#50617E", "#B5C0D6": "#50617E", "#AEBBD5": "#50617E",
    "#ACB7D2": "#50617E", "#AFBAD2": "#7888A3", "#B7C2DB": "#34415A",
}

class Designer_Theme:
    def __init__(self, Preference):
        self._Preference = Preference
        try:
            self._Dark = Preference.read_bytes() == b"dark"
        except OSError:
            self._Dark = False

    @property
    def Dark(self):
        return self._Dark

    @property
    def Name(self):
        return "dark" if self._Dark else "light"

    def Toggle(self):
        self._Dark = not self._Dark

    def Save(self):
        self._Preference.parent.mkdir(parents=True, exist_ok=True)
        Temporary = self._Preference.with_suffix("." + uuid.uuid4().hex)
        try:
            Temporary.write_bytes(self.Name.encode("ascii"))
            os.replace(Temporary, self._Preference)
        finally:
            Temporary.unlink(missing_ok=True)

    def Surface(self, Color):
        return _Dark_Surfaces.get(Color, Color) if self._Dark else Color

    def Foreground(self, Color):
        return _Dark_Ink.get(Color, Color) if self._Dark else Color

    def Entry_Colors(self):
        return dict(Background=self.Surface(Pale), Foreground=self.Foreground(Ink),
                    Placeholder_Color=self.Foreground(Muted), Border_Color=self.Foreground(Stroke))

    def Workbench_Colors(self):
        return dict(Background=self.Surface(White), Foreground=self.Foreground(Ink), Muted=self.Foreground(Muted),
                    Accent=self.Foreground(Violet), Highlight=self.Surface(Tint), Surface_Color=self.Surface(Pale),
                    Border_Color=self.Surface(Stroke), Title_Color=self.Surface(Navy))

    def Editor_Colors(self, Scheme=None):
        if Scheme=="Dark" or Scheme!="Light" and self._Dark:
            return dict(Theme="basicDark", Background="#0F172A", Foreground="#E2E8F0", Line_Number_Background="#162238", Line_Number_Foreground="#9AACC7")
        return dict(Theme="basicLight", Background=White, Foreground="#23354D", Line_Number_Background="#F3F5FB", Line_Number_Foreground="#667690")
