"""In-window controls shared by application settings, Build and Export."""

from App.A_Theme import Ink, Muted, White, Pale, Stroke, Tint, Violet
from Lib.L_Version import Version

def Sheet(Editor, Title, Width, Height, Draw, Cancel=None, Section=None):
    if Section is not None:
        return Section.Page(Width,Draw)
    # Resolve the concrete frame only after the workspace selects TK or WB.
    from App.A_Panel import Panel
    Editor._Close_Dialog()
    Close = Cancel or Editor._Close_Dialog
    def _Paint(View):
        View.Draw_Box(0,0,Width,Height,White,10,"#AEB9D3")
        View.Text(23,28,Title,Ink,18,True,Limit=Width-85)
        View.Button(Width-51,12,32,32,"×",Close,Pale,Muted,Size=18,Tip="Close")
        View.Line(1,55,Width-2,55)
        View.Line(1,Height-62,Width-2,Height-62)
        Draw(View)
    View = Editor._Dialog = Panel(Editor._Host,(Editor._Width-Width)//2,(Editor._Height-Height)//2,Width,Height,_Paint)
    View.Navigation(Close)
    return View

def Switch(View, X, Y, Width, Label, Checked, Toggle):
    Hover = View.Action(X,Y,Width,33,Toggle)
    View._Tips[(X,Y,Width,33)] = Label
    if Hover:
        View.Draw_Box(X,Y,Width,33,Pale,6)
    View.Text(X+5,Y+17,Label,Ink,13,Limit=Width-57)
    View.Draw_Box(X+Width-44,Y+6,40,22,Violet if Checked else "#AEB9D3",11)
    View.Draw_Box(X+Width-(24 if Checked else 41),Y+9,16,16,White,8,Swatch=True)

def Options(View, X, Y, Width, Labels, Current, Select, Height=33):
    Unit = (Width+5)//len(Labels)
    for Index,Label in enumerate(Labels):
        Active = Current==Label
        View.Button(X+Index*Unit,Y,Unit-5,Height,Label,lambda Value=Label:Select(Value),
                    Violet if Active else Pale,White if Active else Ink,Active,Size=12,Tip=Label)

def Runtime_Choice(View, X, Y, Width, Embedded, Choose, Frozen=False):
    View.Text(X,Y,"UI and runtime",Ink,13,True)
    View.Text(X+Width,Y,"Gluonix "+Version,Muted,12,Anchor="rm")
    Half = (Width-12)//2
    for Index,(Title,Hint) in enumerate((("Embed UI and runtime","Include a private copy with the app."),
            ("Use installed Gluonix","Switch to Folder to use pip." if Frozen else "Install from requirements.txt on the target."))):
        Selected = Embedded==(Index==0)
        Left = X+Index*(Half+12)
        Box = (Left,Y+17,Half,64)
        Hover = View.Action(*Box,lambda Value=Index==0:Choose(Value))
        View._Tips[Box] = Title
        View.Draw_Box(*Box,Tint if Selected else Pale if Hover else White,8,Violet if Selected or Hover else Stroke)
        View.Draw_Box(Left+15,Y+31,16,16,White,8,Violet if Selected else Muted)
        if Selected:
            View.Draw_Box(Left+19,Y+35,8,8,Violet,4)
        View.Text(Left+40,Y+39,Title,Violet if Selected else Ink,13,True)
        View.Text(Left+15,Y+62,Hint,Muted,12,Limit=Half-26)

def Review_Actions(Editor, Title, Summary, Rows, Back=None):
    """Show a bounded, paged set of settings with a specific action for each row."""
    Page = 0
    Count = 7
    Width,Height = 740,486
    def _Page(Step):
        nonlocal Page
        Page += Step
        View.Redraw()
    def _Run(Action):
        Editor._Close_Dialog()
        Editor._Guard(Action)
    def _Draw(View):
        View.Text(24,78,Summary,Muted,12,Limit=690)
        for Index,(Label,Detail,Action) in enumerate(Rows[Page*Count:Page*Count+Count]):
            Top = 100+Index*45
            View.Line(24,Top,Width-24,Top)
            View.Text(24,Top+22,Label,Ink,13,True,Limit=245)
            View.Text(278,Top+22,Detail,Muted,12,Limit=324 if Action else 430)
            if Action:
                View.Button(620,Top+7,96,31,"Open",lambda A=Action:_Run(A),Pale,Violet,Tip=Label)
        if len(Rows)>Count:
            if Page:
                View.Button(24,Height-48,84,33,"Previous",lambda:_Page(-1),Pale)
            View.Text(124,Height-31,f"{Page+1} / {(len(Rows)+Count-1)//Count}",Muted,12)
            if (Page+1)*Count<len(Rows):
                View.Button(190,Height-48,70,33,"Next",lambda:_Page(1),Pale)
        View.Button(602,Height-48,114,33,"Back" if Back else "Done",Back or Editor._Close_Dialog,Violet,White,True)
    View = Sheet(Editor,Title,Width,Height,_Draw)
