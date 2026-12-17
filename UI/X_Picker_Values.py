"""Backend-independent field validation and popup geometry."""

import datetime
import re

Pickers = ("Color_Picker", "Date_Picker", "Time_Picker", "Date_Time_Picker")

def Require_Value(Kind, Value):
    if Kind not in Pickers:
        raise ValueError("Unknown picker " + str(Kind))
    if Value is None or Value == "":
        return ""
    Text = str(Value).strip()
    if Kind == "Color_Picker":
        if not re.fullmatch("#[0-9a-fA-F]{6}", Text):
            raise ValueError("Use a color such as #5146DE.")
        return Text.upper()
    if Kind == "Date_Picker":
        if isinstance(Value, datetime.datetime):
            Value = Value.date()
        return datetime.date.fromisoformat(str(Value)).isoformat()
    if Kind == "Time_Picker":
        Clock = Value.time() if isinstance(Value, datetime.datetime) else datetime.time.fromisoformat(Text)
        if Clock.tzinfo or Clock.second or Clock.microsecond:
            raise ValueError("Use local time in HH:MM.")
        return Clock.isoformat(timespec="minutes")
    if " " not in Text and "T" not in Text:
        raise ValueError("Use YYYY-MM-DD HH:MM.")
    Stamp = datetime.datetime.fromisoformat(Text)
    if Stamp.tzinfo or Stamp.second or Stamp.microsecond:
        raise ValueError("Use local date and time in YYYY-MM-DD HH:MM.")
    return Stamp.isoformat(" ", timespec="minutes")

def Popup_Box(Area, Anchor, Size, Left=None, Top=None, Gap=5):
    """Fit inside a monitor work area or browser viewport, including negative monitor origins."""
    X, Y, Width, Height = Area
    A, B, W, H = Anchor
    Margin = min(5, max(0, (min(Width, Height)-1)//2))
    X, Y = X+Margin, Y+Margin
    Width, Height = max(1, Width-2*Margin), max(1, Height-2*Margin)
    Scale = min(1, Width/Size[0], Height/Size[1])
    Wide, Tall = [max(1, int(Value*Scale)) for Value in Size]
    Right, Bottom = X+Width, Y+Height
    Start = A if Left is None else int(Left)
    Below = B+H+Gap if Top is None else int(Top)
    Above = B-Gap-Tall if Top is None else int(Top)-Tall
    if Below+Tall>Bottom and (Above>=Y or Bottom-Below < Above+Tall-Y):
        Below = Above
    return max(X, min(Start, Right-Wide)), max(Y, min(Below, Bottom-Tall)), Wide, Tall
