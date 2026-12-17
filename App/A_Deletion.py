"""Review the effects of removing a design selection before changing the project."""
from App.A_Panel import Panel, Ink, White, Pale, Stroke, Muted, Violet, Tint
from UI.X_Platform import Toolkit

def Review_Deletion(View, Label, Cut, Plan, Commit):
    Owner = View if getattr(View,"_Floating",False) and View._Width>=550 and View._Height>=240 else getattr(View,"_Owner",View)
    Owner._Close_Dialog()
    Owner._Deletion_Page = 0
    Width = min(610,Owner._Width-24)
    Entries = Plan._Warnings+Plan._Details
    Count = min(7,max(1,(Owner._Height-215)//34),len(Entries))
    Height = 174+34*Count
    Action = "Cut" if Cut else "Delete"
    Heading = Action+" "+Label+"?"
    Hint = "This selection has custom code. Choose whether to remove it too."
    if Plan._Warnings:
        Hint = "Review the references below. Remaining Python may still use these controls."
    Buttons = [("Cancel",None,88),(Action+" controls only",False,151)]
    if Plan._Changes:
        Buttons.append(("Delete controls and code",True,190))
    Focus = 0
    def _Choose(Index):
        Owner._Close_Dialog()
        Cleanup = Buttons[Index][1]
        if Cleanup is not None:
            Owner._Guard(lambda:Commit(Cleanup))
    def _Key(Event):
        nonlocal Focus
        Key = Event.event.GetKeyCode()
        if Key==Toolkit.WXK_ESCAPE:
            _Choose(0)
        elif Key in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            _Choose(Focus)
        elif Key in (Toolkit.WXK_TAB,Toolkit.WXK_LEFT,Toolkit.WXK_RIGHT):
            Step = -1 if Key==Toolkit.WXK_LEFT or Event.event.ShiftDown() else 1
            Focus = (Focus+Step)%len(Buttons)
            Dialog.Redraw()
        elif Key in (Toolkit.WXK_UP,Toolkit.WXK_DOWN):
            Owner._Turn("_Deletion_Page",1 if Key==Toolkit.WXK_DOWN else -1,Dialog)
        else:
            Event.event.Skip()
    def _Draw(Surface):
        Surface.Draw_Box(0,0,Width,Height,White,8,"#AEB9D3")
        Surface.Text(20,26,Heading,Ink,17,True,Limit=Width-125)
        Surface.Text(20,55,Hint,Muted,12,Limit=Width-40)
        First = Owner._Pager(Surface,"_Deletion_Page",len(Entries),Count,14)
        for Index,(Name,Detail) in enumerate(Entries[First:First+Count]):
            Top = 76+Index*34
            Warning = First+Index<len(Plan._Warnings)
            Surface.Draw_Box(20,Top,Width-40,31,Pale if Warning else Tint,4)
            Surface.Text(30,Top+16,Name,"#AB3548" if Warning else Ink,12,True,Limit=Width//2-40)
            Surface.Text(Width-30,Top+16,Detail,Muted,12,Anchor="rm",Limit=Width//2-38)
            Surface._Tips[(20,Top,Width-40,31)] = Name+"   ·   "+Detail
        Surface.Text(20,Height-80,"Files change on Save. Undo restores the controls and their code.",Muted,12,Limit=Width-40)
        Right = Width-20
        for Index in reversed(range(len(Buttons))):
            Text,Cleanup,Size = Buttons[Index]
            Left = Right-Size if Index else 20
            Primary = Index==len(Buttons)-1
            Surface.Button(Left,Height-55,Size,35,Text,lambda Number=Index:_Choose(Number),
                "#BC3C53" if Primary else Pale,White if Primary else Ink,True,
                Violet if Index==Focus else Stroke,12,Tip=Text)
            Right = Left-9
    Dialog = Owner._Dialog = Panel(Owner._Host,(Owner._Width-Width)//2,(Owner._Height-Height)//2,Width,Height,_Draw)
    Dialog.Bind(On_Key=_Key)
    Dialog._Widget.SetFocus()
