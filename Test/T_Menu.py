"""Check the four visible edges of Designer and shared UI menus on both backends."""
import sys
from types import SimpleNamespace
from PIL import ImageColor
from T_Designer_Motion import Main

def _Check_Edges(Menu, Level, Hover):
    from UI.X_Platform import Toolkit
    Width,Height = Level["Width"],Level["Height"]
    Bitmap = Toolkit.Bitmap(Width,Height)
    Level["Hover"] = Hover
    assert Menu._Draw_Menu(Level,Toolkit.MemoryDC(Bitmap))
    Size = Menu._Border_Size
    Color = ImageColor.getrgb(Menu._Border_Color)
    Margin = max(Size,Menu._Border_Radius)
    def _Check(X,Y,Edge):
        Pixel = Bitmap.im.getpixel((X,Y))[:3]
        assert (Pixel==Color)==Edge,(X,Y,Pixel,Color,Size)
    for Offset in range(Size+1):
        for X in range(Margin,Width-Margin):
            _Check(X,Offset,Offset<Size)
            _Check(X,Height-1-Offset,Offset<Size)
        for Y in range(Margin,Height-Margin):
            _Check(Offset,Y,Offset<Size)
            _Check(Width-1-Offset,Y,Offset<Size)

def Exercise(View, Mode):
    for Theme in ("Light","Dark"):
        if View._Theme.Dark!=(Theme=="Dark"):
            View._Toggle_Theme()
        View._Screen_Menu(SimpleNamespace(x_root=100,y_root=120),0)
        Menu = View._Context_Menu
        try:
            Level = Menu._Levels[0]
            for Hover in (None,0,len(Level["Rows"])-1):
                _Check_Edges(Menu,Level,Hover)
        finally:
            Menu.Close()
        print("PASS",Mode,Theme,"screen menu and first/last hover")
    Actions = {"Templates":{"Open":lambda:None,"Close":lambda:None}}
    Actions.update({f"Item {Index}":lambda:None for Index in range(30)})
    View._Popup_Menu(SimpleNamespace(x_root=120,y_root=100),Actions)
    Menu = View._Context_Menu
    try:
        Level = Menu._Levels[0]
        assert Menu._Level_Overflow(Level)
        _Check_Edges(Menu,Level,0)
        assert Menu._Open_Submenu(Level,0)
        Child = Menu._Levels[1]
        assert Child["Window"].GetScreenPosition().x==Level["Window"].GetScreenPosition().x+Level["Width"]
        _Check_Edges(Menu,Child,1)
        Menu._Close_From_Level(1)
        for Size,Radius in ((1,0),(3,6),(0,0)):
            Menu.Config(Border_Size=Size,Border_Radius=Radius)
            Level["Offset"] = Menu._Scroll_Max(Level)
            _Check_Edges(Menu,Level,len(Level["Rows"])-1)
    finally:
        Menu.Close()
    print("PASS",Mode,"submenu placement, scrolling, square, thick and disabled borders")

if __name__=="__main__":
    Main(sys.argv[1],Exercise)
