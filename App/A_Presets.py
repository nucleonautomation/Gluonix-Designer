"""Small visual samples for design choices. These never create project widgets."""

from App.A_Theme import Ink, Pale, Muted, Stroke, Tint, Violet, White

def Layout_Sample(View, Index, Name, Detail, X, Y, Width, Height):
    X += (Width-104)//2
    View.Draw_Box(X,Y,104,54,Pale,5,Stroke)
    Shapes = {
        "Fixed":[(7,7,36,16)],"Stretch width":[(7,7,90,16)],"Stretch both":[(7,7,90,40)],
        "Bottom right":[(61,31,36,16)],"Scale proportionally":[(7,7,45,30)],
        "Half to full":[(7,7,45,17),(7,29,90,17)],
        "Row":[(7+31*Column,7,28,40) for Column in range(3)],
        "Column":[(7,7+14*Row,90,11) for Row in range(3)],
        "Grid":[(7+46*Column,7+22*Row,43,18) for Row in range(2) for Column in range(2)]}
    if Name in Shapes:
        for Left,Top,Wide,High in Shapes[Name]:
            View.Draw_Box(X+Left,Y+Top,Wide,High,Tint,3,Violet)
    else:
        View.Text(X+52,Y+27,"{  }" if Name=="Custom layout" else "↳",Violet,20,True,"mm")

def Device_Sample(View, Index, Name, Detail, X, Y, Width, Height):
    if " × " in Detail and Detail.split(" × ")[0].isdigit():
        Wide,High = map(int,Detail.split(" × "))
        Scale = min(110/Wide,53/High)
        Wide,High = int(Scale*Wide),int(Scale*High)
        Left,Top = X+(Width-Wide)//2,Y+(Height-High)//2
        View.Draw_Box(Left,Top,Wide,High,Tint,4,Violet)
        View.Draw_Box(Left+4,Top+4,Wide-8,5,Violet,2)
        View.Draw_Box(Left+4,Top+12,Wide-8,High-16,White,2)
    else:
        View.Text(X+Width//2,Y+28,"W × H" if Name=="Custom" else "1 : 1",Violet,17,True,"mm")

def Theme_Sample(Palettes):
    def _Draw(View, Index, Name, Detail, X, Y, Width, Height):
        Palette = Palettes.get(Name.removeprefix("Use "))
        if Palette is None and Name=="Use Auto":
            Palette = {Key:Palettes[Key].get("Background") for Key in ("Light","Dark")}
        Colors = [Value for Value in (Palette or {}).values() if isinstance(Value,str)][:6]
        if Colors:
            Size = min(31,(Width-4)//len(Colors)-4)
            Left = X+(Width-len(Colors)*(Size+4))//2
            for Number,Color in enumerate(Colors):
                View.Draw_Box(Left+Number*(Size+4),Y+12,Size,Size,Color,6,Stroke,Swatch=True)
        elif Detail.startswith("#") and len(Detail)==7:
            View.Draw_Box(X+8,Y+5,Width-16,45,Detail,6,Stroke,Swatch=True)
        elif Name.startswith("Font_") and Detail.isdigit():
            View.Text(X+Width//2,Y+28,"Aa",Ink,min(32,int(Detail)),True,"mm")
        else:
            View.Text(X+Width//2,Y+28,"Aa" if "Font" in Name else "◐",Muted,21,True,"mm")
    return _Draw
