"""Project services use the same portable palette rules as standalone UI windows."""

from UI.X_Appearance import Automatic, Native_Theme, Require_Theme, Theme_Values

__all__ = ["Automatic","Native_Theme","Require_Theme","System_Theme","Theme_Values"]

def System_Theme():
    from UI.X_Platform import Base, Toolkit
    if Base=="WB":
        return getattr(Toolkit.GetApp(),"_System_Theme","Light")
    return Native_Theme()
