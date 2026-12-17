"""Browsable records, visual preset galleries and explicit review actions."""

from App.A_Panel import Panel, Create_Entry, Ink, Muted, Pale, Stroke, Tint, Violet, White
from UI.X_Platform import Toolkit

class Choices(Panel):
    def __init__(self, Editor, Title, Rows, Hint, Style, Preview=None, Tabs=None):
        self._Owner = Editor
        self._Title = Title
        self._Hint = Hint
        self._Tabs = Tabs
        self._Tab = 0
        if Tabs:
            Rows = Tabs[0][1]
        self._Preview = Preview
        self._Style_Name = Style
        self._Review = Style=="Review"
        self._Records = Style in ("Report","Review")
        self._Buttons = []
        if self._Review:
            # Keep approvals outside the scroll area and out of keyboard result selection.
            self._Buttons = [Row for Row in Rows if Row[2] and Row[0]!="Cancel"]
            Rows = [Row for Row in Rows if not Row[2]]
        self._Rows = Rows
        self._Matches = Rows
        self._Page = 0
        self._Search = None
        self._Columns = 1
        Width = min(790,Editor._Width-20)
        if Style in ("Cards","Gallery","Layouts"):
            self._Columns = min(2 if Style=="Cards" else 3,max(1,Width//220))
        self._Row_Height = 116 if Preview else 73 if self._Columns>1 else 31 if self._Records else 49
        Length = max(len(Items) for Label,Items in Tabs) if Tabs else len(Rows)
        Searchable = not self._Review and (Length>8 or Style=="Browse" and (Length>4 or Tabs))
        self._Content_Top = 66+(43 if Tabs else 0)+(27 if Hint else 0)+(46 if Searchable else 0)
        self._Approval_Height = 77*len(self._Buttons)
        Available = min(556,Editor._Height-20)-self._Content_Top-self._Approval_Height-68
        Lines = min((Length+self._Columns-1)//self._Columns,max(1,Available//self._Row_Height))
        if not self._Buttons:
            Lines = max(1,Lines)
        self._Count = max(1,Lines*self._Columns)
        Height = self._Content_Top+Lines*self._Row_Height+self._Approval_Height+68
        super().__init__(Editor._Host,(Editor._Width-Width)//2,(Editor._Height-Height)//2,Width,Height,self._Draw)
        if Searchable:
            self._Search = Create_Entry(self,22,self._Content_Top-47,Width-44,34,"","Filter by name or detail")
            self._Search.Bind(On_Change=self._Filter)
            self._Search._Input.Bind(Toolkit.EVT_KEY_DOWN,self._Key)
            self._Search.Focus()
        else:
            self._Widget.SetFocus()
        self.Bind(On_Key=lambda Event:self._Key(Event.event),
                  On_Mouse_Wheel=lambda Event:self._Move(-1 if Event.event.GetWheelRotation()>0 else 1))

    def _Select_Tab(self, Index):
        self._Tab = Index
        self._Rows = self._Matches = self._Tabs[Index][1]
        self._Page = 0
        self._Choice = None
        if self._Search:
            self._Search.Set("")
        self.Redraw()

    def _Filter(self, Event=None):
        Terms = self._Search.Get().casefold().split()
        self._Matches = [Row for Row in self._Rows if all(Term in (str(Row[0])+" "+str(Row[1])).casefold() for Term in Terms)]
        self._Choice = 0 if Terms and self._Matches else None
        self._Page = 0
        self.Redraw()

    def Results(self):
        return [Row[0] for Row in self._Matches]

    def Choose(self, Index):
        if Index is None or not 0<=Index<len(self._Matches):
            return False
        return self._Open(self._Matches[Index][2])

    def _Open(self, Action):
        if not Action or self._Owner._Dialog is not self:
            return False
        self._Owner._Close_Dialog()
        self._Owner._Guard(Action)
        return True

    def _Move(self, Step):
        self._Page = max(0,min(self._Page+Step,(len(self._Matches)-1)//self._Count))
        self._Choice = None
        self.Redraw()

    def _Key(self, Event):
        Code = Event.GetKeyCode()
        if Code==Toolkit.WXK_ESCAPE:
            self._Owner._Close_Dialog()
        elif Code==Toolkit.WXK_RETURN:
            self.Choose(self._Choice)
        elif Code in (Toolkit.WXK_UP,Toolkit.WXK_DOWN) and self._Matches:
            Index = self._Choice
            if Index is None:
                Index = self._Page*self._Count
            else:
                Index += 1 if Code==Toolkit.WXK_DOWN else -1
            self._Choice = max(0,min(Index,len(self._Matches)-1))
            self._Page = self._Choice//self._Count
            self.Redraw()
        else:
            Event.Skip()

    def _Draw(self, View):
        Width,Height = self._Canvas_Width,self._Canvas_Height
        self.Draw_Box(0,0,Width,Height,White,10,"#AEB9D3")
        self.Text(23,28,self._Title,Ink,18,True,Limit=Width-84)
        self.Button(Width-51,12,32,32,"×",self._Owner._Close_Dialog,Pale,Muted,Size=18,Tip="Close")
        self.Line(1,55,Width-2,55)
        if self._Tabs:
            from App.A_Delivery import Options
            Labels = [Label for Label,Items in self._Tabs]
            Options(self,22,64+(27 if self._Hint else 0),Width-44,Labels,Labels[self._Tab],lambda Label:self._Select_Tab(Labels.index(Label)))
        if self._Hint:
            self.Text(23,74,self._Hint,Muted,12,Limit=Width-46)
        Start = self._Page*self._Count
        Total = len(self._Matches)
        Span = (Width-36)//self._Columns
        for Offset,(Name,Detail,Action) in enumerate(self._Matches[Start:Start+self._Count]):
            Index = Start+Offset
            X = 18+(Offset%self._Columns)*Span
            Y = self._Content_Top+(Offset//self._Columns)*self._Row_Height
            self._Item(X,Y,Span,Index,str(Name),str(Detail),Action)
        if not Total and not self._Buttons:
            self.Text(Width//2,self._Content_Top+17,"No matches" if self._Rows else "No items yet",Muted,13,Anchor="mm")
        for Index,(Name,Detail,Action) in enumerate(self._Buttons):
            Top = Height-65-self._Approval_Height+Index*77
            self.Draw_Box(20,Top,Width-40,69,Pale,7)
            self.Text(34,Top+19,Name,Ink,13,True,Limit=Width-300)
            self.Text(34,Top+44,Detail,Muted,12,Limit=Width-300)
            self.Button(Width-255,Top+17,220,35,Name,lambda Run=Action:self._Open(Run),Violet,White,True,Tip=str(Detail) or Name)
        self.Line(1,Height-58,Width-2,Height-58)
        if Total>self._Count:
            self.Button(21,Height-45,79,32,"Previous",(lambda:self._Move(-1)) if Start else None,Pale)
            self.Text(165,Height-29,f"{Start+1}–{min(Start+self._Count,Total)} of {Total}",Muted,12,Anchor="mm")
            self.Button(230,Height-45,66,32,"Next",(lambda:self._Move(1)) if Start+self._Count<Total else None,Pale)
        elif Total:
            self.Text(23,Height-29,str(Total)+(" item" if Total==1 else " items"),Muted,12)
        self.Button(Width-124,Height-45,102,32,"Cancel" if self._Review else "Close",self._Owner._Close_Dialog,Pale,Ink,True)

    def _Item(self, X, Y, Width, Index, Name, Detail, Action):
        Box = (X+4,Y,Width-8,self._Row_Height-6)
        Hover = self.Action(*Box,lambda:self.Choose(Index))
        self._Tips[Box] = Name+("   ·   "+Detail if Detail else "")
        Active = Hover or Index==self._Choice
        Card = self._Columns>1 or self._Preview
        Show_Preview = self._Preview and (self._Tab==0 or self._Style_Name=="Layouts")
        if Card or Active:
            self.Draw_Box(*Box,Tint if Active else White,7,Violet if Active else Stroke)
        elif Index%self._Count:
            self.Line(X+8,Y-3,X+Width-8,Y-3)
        if self._Records:
            Color = "#13805B" if Name.startswith("+") else "#C84857" if Name.startswith("-") else Ink
            Length = Width-54 if not Detail else Width*3//5
            self.Text(X+12,Y+13,Name,Color,12,Limit=Length,Mono=self._Review)
            if Detail:
                self.Text(X+Length+20,Y+13,Detail,Muted,12,Limit=Width-Length-56)
        else:
            if Show_Preview:
                self._Preview(self,self._Rows.index(self._Matches[Index]),Name,Detail,X+13,Y+8,Width-26,55)
            Top = Y+(78 if Show_Preview else 42 if self._Preview else 23 if Card else 13)
            self.Text(X+16,Top,Name,Violet if Active else Ink,13,True,Limit=Width-54)
            self.Text(X+16,Top+20,Detail,Muted,12,Limit=Width-50)
        if Action:
            self.Text(X+Width-21,Y+(86 if Show_Preview else self._Row_Height//2-3),"›",Violet,19,True,"mm")
