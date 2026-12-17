"""In-window forms with draft values, validation and explicit submission."""

from App.A_Delivery import Sheet, Switch, Options
from App.A_Theme import Ink, Muted, Violet, Pale, White

def Settings(Editor, Title, Summary, Rows, Save, Submit="Save", Extra=None, Back=None, Section=None):
    """Rows contain a key, a label, an initial value and a hint or segmented choices."""
    from App.A_Panel import Create_Entry
    from UI.X_Platform import Toolkit
    Width = min(742,Editor._Width-24)
    Label_Width = min(205,Width//3)
    Draft = {Key:Value for Key,Label,Value,Hint in Rows}
    Fields = {}
    Positions = []
    Top = 96
    for Key,Label,Value,Hint in Rows:
        Positions.append(Top)
        Top += 38 if isinstance(Value,bool) else 45
    Height = Top+92
    Close = Back or Editor._Close_Dialog
    Error = ""
    Dismiss = Section._Dismiss if Section else Close
    def _Set(Key,Value):
        Draft[Key] = Value
        View.Redraw()
    def _Values():
        return {**Draft,**{Name:Field.Get() for Name,Field in Fields.items()}}
    def _Apply():
        nonlocal Error
        try:
            Save(_Values())
            if Editor._Dialog is (Section or View):
                Editor._Close_Dialog()
        except Exception as Problem:
            Error = str(Problem) or type(Problem).__name__
            Editor._Log(Error)
            if Editor._Dialog is (Section or View):
                View.Redraw()
    def _Key(Event):
        if Event.GetKeyCode()==Toolkit.WXK_ESCAPE:
            Dismiss()
        elif Event.GetKeyCode()==Toolkit.WXK_RETURN:
            _Apply()
        else:
            Event.Skip()
    def _Draw(View):
        View.Text(24,75,Summary,Muted,12,Limit=Width-48)
        for Y,(Key,Label,Initial,Hint) in zip(Positions,Rows):
            if isinstance(Initial,bool):
                Switch(View,20,Y,Width-40,Label,Draft[Key],lambda Name=Key:_Set(Name,not Draft[Name]))
            else:
                View.Text(24,Y+16,Label,Ink,13,True,Limit=Label_Width-32)
                if isinstance(Hint,tuple):
                    Options(View,Label_Width,Y,Width-Label_Width-24,Hint,Draft[Key],lambda Value,Name=Key:_Set(Name,Value))
        View.Text(24,Top+10,Error,"#B33342",12,Limit=Width-48)
        if Extra:
            Action = (lambda:Section.Leave(Extra[1])) if Section else Extra[1]
            View.Button(24,View._Canvas_Height-48,158,33,Extra[0],Action,Pale,Violet,Tip=Extra[0])
        View.Button(Width-271,View._Canvas_Height-48,103,33,"Cancel",Close,Pale,Tip="Cancel")
        View.Button(Width-157,View._Canvas_Height-48,133,33,Submit,_Apply,Violet,White,True,Tip=Submit)
    View = Sheet(Editor,Title,Width,Height,_Draw,Close,Section)
    for Y,(Key,Label,Value,Hint) in zip(Positions,Rows):
        if not isinstance(Value,bool) and not isinstance(Hint,tuple):
            Field = Fields[Key] = Create_Entry(View,Label_Width,Y,Width-Label_Width-24,33,Value,Hint)
            Field._Input.Bind(Toolkit.EVT_KEY_DOWN,_Key)
    View._Fields = Fields
    if Section:
        Original = _Values()
        View._Pending = lambda:_Values()!=Original
    return View

def Require_Number(Text, Label, Minimum, Maximum):
    if not Text.isdecimal() or not Minimum<=int(Text)<=Maximum:
        raise ValueError(f"{Label} must be between {Minimum} and {Maximum}.")
    return int(Text)
