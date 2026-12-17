"""Multi-range edits and source views. Projections never replace the source buffer."""
import ast
import UI
from App.A_Code_Picker import Focus_Code
from App.A_Panel import Panel, Ink, Muted, Pale, Violet, Tint, Stroke
from App.A_Search import Find_Ranges
from UI.X_Platform import Toolkit

def Edit_Ranges(Text, Pairs, Replacement):
    Parts,Updated = [],[]
    Previous = Shift = 0
    for Start,End in sorted(Pairs):
        if not Previous<=Start<=End<=len(Text):
            raise ValueError("Overlapping or stale selections")
        Parts.extend((Text[Previous:Start],Replacement))
        Point = Start+Shift+len(Replacement)
        Updated.append((Point,Point))
        Shift += len(Replacement)-(End-Start)
        Previous = End
    return "".join(Parts)+Text[Previous:],Updated

def Fold_Text(Lines, Closed, Blocks):
    Parts,Hidden = [],{}
    End = 0
    Token = "# … folded lines"
    Source = "\n".join(Lines)
    while Token in Source:
        Token += " ·"
    for Row,Line in enumerate(Lines,1):
        if Row>End:
            Parts.append(Line)
            if Row in Closed:
                End = Blocks[Row]
                Indent = Line[:len(Line)-len(Line.lstrip())]+"    "
                Label = f"{Row+1}–{End}" if End>Row+1 else str(End)
                Marker = Indent+Token+"   "+Label
                Hidden[Marker] = "\n".join(Lines[Row:End])
                Parts.append(Marker)
    return "\n".join(Parts),Hidden

def Expand_Text(Text, Hidden):
    Lines = Text.split("\n")
    Markers = [Line for Line in Lines if Line in Hidden]
    Token = next(iter(Hidden)).strip().split("   ")[0] if Hidden else ""
    if Markers!=list(Hidden) or Token and Text.count(Token)!=len(Hidden):
        raise ValueError("Keep every folded marker unchanged and in order, or cancel and expand the block.")
    return "\n".join(Hidden.get(Line,Line) for Line in Lines)

class Selections:
    def _Draw_Code_Map(self, View):
        if not self._Code:
            return
        File,Text = self._Active_File,self._Code.Get()
        View._Map_Key = None
        Index = getattr(self._History,"_Symbols",None)
        Source = Index._Files.get(self._Active_File) if Index else None
        if not Source or Source._Text!=Text:
            View.Text(7,15,"Updating…",Muted,11)
            return
        View._Map_Key = File,Text
        def _Current():
            return View is self._Code_Map and self._Code and self._Active_File==File and self._Code.Get()==Text
        Lines = Source._Lines
        Row = Text.count("\n",0,self._Code._Editor.GetSelection()[0])+1
        Size = max(1,View._Canvas_Height-66)
        Scope = Source.Scope(Row)
        View.Text(6,12,Scope[-1] if Scope else "Module",Violet,11,True,Limit=80)
        View.Button(5,23,82,20,"Fold block",lambda:_Current() and self._Inline_Fold(),Tint,Violet,Size=11)
        Label = "Line "+str(Row)
        Start,End = self._Code._Editor.GetSelection()
        Term = Text[Start:End] if 0<End-Start<=60 else ""
        if Term.isidentifier():
            Data = getattr(self,"_Pause_Data",{})
            Item = Index.Lookup(File,Row,Term)
            if getattr(self,"_Paused",False) and self._Running_Tab==self._Recovery and Term in Data.get("values",{}):
                Label = Data["values"][Term]
            elif Item:
                Label = Item.Detail()
        View.Text(6,54,Label,Muted,11,Limit=80)
        Scale = min(4,Size/len(Lines))
        First = self._Code._Editor.GetFirstVisibleLine() if hasattr(self._Code._Editor,"GetFirstVisibleLine") else Row-1
        View.Draw_Box(1,64+int(First*Scale),88,max(3,int(Scale*Size/(self._Code_Size+5))),Tint)
        for Y in range(0,min(Size,int(len(Lines)*Scale)),max(1,int(Scale))):
            Number = min(len(Lines)-1,int(Y/Scale))
            Value = Lines[Number][:80]
            Clean = Value.lstrip()
            if Clean:
                Left = 5+len(Value)-len(Clean)
                View.Line(Left,64+Y,5+len(Value),64+Y,Violet if Clean.startswith(("def ","class ")) else Muted)
        for Y in range(0,min(Size,int(len(Lines)*Scale)),4):
            Number = min(len(Lines),int(Y/Scale)+1)
            View.Action(0,64+Y,91,4,lambda Line=Number:_Current() and self._Jump(File,Line))
        for Point in self._Breakpoints.get(self._Active_File,[]):
            View.Draw_Box(1,64+int((Point-1)*Scale),5,3,"#E35959")
        View.Line(1,64+int((Row-1)*Scale),90,64+int((Row-1)*Scale),Violet,2)

    def _Unfold(self):
        if getattr(self,"_Inline",None):
            Surface = self._Inline
            self._Inline = None
            Surface.Delete()
            if self._Code:
                self._Code._Editor.SetFocus()

    def _Inline_Fold(self, All=False):
        self._Unfold()
        self._Open_Code()
        Code,File = self._Code,self._Active_File
        Original = Code.Get()
        Index = self._Index()
        Source = Index and Index._Files.get(File)
        if not Source or Source._Text!=Original or not Source._Tree:
            return self._Log("Wait for a valid Python index before folding.")
        Blocks = {Item.lineno:Item.end_lineno for Item in ast.walk(Source._Tree) if getattr(Item,"body",None)
                  and getattr(Item,"end_lineno",0) and Item.end_lineno>Item.lineno}
        Row = Original.count("\n",0,Code._Editor.GetSelection()[0])+1
        Start = max((First for First,Last in Blocks.items() if First<=Row<=Last),default=None)
        if not Blocks or not All and not Start:
            return self._Log("Select a multiline Python block.")
        Lines = Original.split("\n")
        Text,Hidden = Fold_Text(Lines,set(Blocks) if All else {Start},Blocks)
        Host = self._Code_Host or self._Stage
        Width,Height = Host._Canvas_Width,Host._Canvas_Height
        def _Draw(View):
            Width = View._Canvas_Width
            View.Text(9,14,f"{len(Hidden)} folded   ·   Protected markers",Muted,11,Limit=Width-107)
            View.Button(Width-91,3,85,22,"Unfold",self._Unfold,Tint,Violet,Size=12)
        Surface = self._Inline = Panel(Host,0,0,Width,Height,_Draw)
        Surface._Source = Original
        Editor = Surface._Folded = UI.Code(Surface,Top=29,Width=Width,Height=Height-29,Value=Text,Language="Python",
                Editing_Aids=True,Font_Size=self._Code_Size,Font_Family=self._Preferences.get("editor_font","Consolas"),
                **self._Theme.Editor_Colors(self._Preferences.get("editor_theme"))).Create()
        def _Changed(Event=None):
            nonlocal Text
            if self._Inline is not Surface:
                return
            if self._Code is not Code or self._Active_File!=File or Code.Get()!=Surface._Source:
                return self._Unfold()
            Visible = Editor.Get()
            if Visible==Text:
                return
            try:
                Value = Expand_Text(Visible,Hidden)
            except ValueError:
                Editor.Set(Text)
                return self._Log("Unfold to edit a protected line.")
            Text = Visible
            Surface._Source = Value
            Code.Set(Value)
            self._Text_Changed()
        Editor.Bind(On_Change=_Changed)
        Point = 0 if All else sum(len(Line)+1 for Line in Lines[:Start-1])
        Focus_Code(Editor._Editor,Point,Point)

    def _Edit_Folds(self, Lines, Closed, Blocks):
        File,Code = self._Active_File,self._Code
        Text,Hidden = Fold_Text(Lines,Closed,Blocks)
        self._Close_Dialog()
        Host = self._Code_Host or self._Stage
        Width,Height = Host._Canvas_Width,Host._Canvas_Height
        def _Apply():
            if Code is not self._Code or File!=self._Active_File or Code.Get()!="\n".join(Lines):
                raise ValueError("The file changed. Reopen the folded view.")
            Updated = Expand_Text(Editor.Get(),Hidden)
            self._Close_Dialog()
            self._Apply_Buffers({File:Updated})
        def _Draw(View):
            View.Text(10,15,"Keep folded markers intact",Muted,12,Limit=max(10,Width-165))
            View.Button(Width-152,3,70,23,"Cancel",self._Close_Dialog,Pale,Size=12)
            View.Button(Width-78,3,70,23,"Apply",lambda:self._Guard(_Apply),Tint,Violet,True,Size=12)
        Surface = self._Dialog = Panel(Host,0,0,Width,Height,_Draw)
        Editor = self._Fold_Editor = UI.Code(Surface,Top=31,Width=Width,Height=Height-31,Value=Text,Language="Python",
                Font_Size=self._Code_Size,Font_Family=self._Preferences.get("editor_font","Consolas"),
                **self._Theme.Editor_Colors(self._Preferences.get("editor_theme"))).Create()
        Editor._Editor.SetFocus()

    def _Select_Next(self, All=False):
        if not self._Code:
            return
        self._Dismiss_Hints()
        self._Close_Search()
        Code = self._Code
        Text = Code.Get()
        Start,End = Code._Editor.GetSelection()
        Selected = Text[Start:End]
        if not Selected:
            Selected = self._Word()
            Start = Text.rfind(Selected,0,Start+len(Selected))
            End = Start+len(Selected)
        if not Selected or Start<0:
            return
        Matches = Find_Ranges(Text,Selected,True)
        if not Matches:
            return
        Pairs = getattr(Code,"_Multiple",None) or [(Start,End)]
        if All or not all(Pair in Matches for Pair in Pairs):
            Pairs = Matches
        else:
            Remaining = [Pair for Pair in Matches if Pair not in Pairs]
            if Remaining:
                Pairs.append(next((Pair for Pair in Remaining if Pair[0]>=Pairs[-1][1]),Remaining[0]))
        self._Ranges(Pairs)

    def _Ranges(self, Pairs):
        if not Pairs:
            return
        Code = self._Code
        Code._Multiple = Pairs
        Code._Multiple_Text = Code.Get()
        Focus_Code(Code._Editor,*Pairs[-1])
        Code.Mark_Search(list(Pairs))
        if self._Backend=="WB":
            Code._Editor.extra["multiple"] = True
            Code._Editor.dirty()

    def _End_Ranges(self, Event=None):
        if Event:
            Event.Skip()
        if self._Code and getattr(self._Code,"_Multiple",None):
            self._Code._Multiple = None
            self._Code.Mark_Search([])
            if self._Backend=="WB":
                self._Code._Editor.extra["multiple"] = False
                self._Code._Editor.dirty()

    def _Column_Select(self):
        if not self._Code:
            return
        Start,End = self._Code._Editor.GetSelection()
        Text = self._Code.Get()
        Left = Start-Text.rfind("\n",0,Start)-1
        Right = End-Text.rfind("\n",0,End)-1
        Left,Right = sorted((Left,Right))
        Offset = Text.rfind("\n",0,Start)+1
        Pairs = []
        for Row in Text[Offset:].split("\n"):
            if Offset>End:
                break
            if len(Row)>=Left:
                Pairs.append((Offset+Left,Offset+min(len(Row),Right)))
            Offset += len(Row)+1
        self._Ranges(Pairs)

    def _Multi_Key(self, Event, Key):
        Code = self._Code
        if Event.ControlDown() and Key in (67,88):
            Start,End = Code._Editor.GetSelection()
            Selected = Code.Get()[Start:End]
            if Selected:
                Owner = getattr(self,"_Owner",self)
                Owner._Copied_Code = [Selected]+[Value for Value in getattr(Owner,"_Copied_Code",[]) if Value!=Selected][:19]
        if Event.ControlDown() and (Key==78 and Event.AltDown() or Key==76 and Event.ShiftDown()):
            self._Select_Next(Key==76)
            return True
        Pairs = getattr(Code,"_Multiple",None)
        if not Pairs:
            return False
        if Key==Toolkit.WXK_ESCAPE:
            self._End_Ranges()
            return True
        Character = getattr(Event,"char","")
        if Key==Toolkit.WXK_BACK:
            Pairs = [(max(0,Start-1) if Start==End else Start,End) for Start,End in Pairs]
            Character = ""
        elif Key in (Toolkit.WXK_RETURN,Toolkit.WXK_NUMPAD_ENTER):
            Character = "\n"
        elif not Character or not Character.isprintable() or Event.ControlDown() or Event.AltDown():
            if Key in (Toolkit.WXK_UP,Toolkit.WXK_DOWN,Toolkit.WXK_LEFT,Toolkit.WXK_RIGHT) or Event.ControlDown():
                self._End_Ranges()
            return False
        if Code.Get()!=Code._Multiple_Text:
            self._End_Ranges()
            return False
        try:
            Value,Next = Edit_Ranges(Code.Get(),Pairs,Character)
        except ValueError:
            self._End_Ranges()
            return True
        self._Sync_Code()
        Code._Replace_Range(0,len(Code.Get()),Value,*Next[-1])
        self._Sync_Code()
        self._Ranges(Next)
        return True

    def _Clips(self):
        self._Open_Code()
        def _Paste(Value):
            Editor = self._Code._Editor
            First,Last = Editor.GetSelection()
            self._Sync_Code()
            self._Code._Replace_Range(First,Last,Value,First,First+len(Value))
            self._Sync_Code()
        self._Menu("Copied code",[(Text[:80],str(len(Text))+" characters",lambda Value=Text:_Paste(Value)) for Text in getattr(self,"_Copied_Code",[])] or [("Copy text in the editor first","",None)])

    def _Display_Menu(self):
        self._Open_Code()
        self._Menu("Editor display",[("Fold here","Inline",self._Inline_Fold),("Fold all inline","Editor",lambda:self._Inline_Fold(True)),
                    ("Unfold inline","Full source",self._Unfold)]+[(Mode,"View current file",lambda Name=Mode:self._Projection(Name)) for Mode in
                    ("Fold current block","Fold all","Show whitespace","Minimap","Type hints","Bracket colors")],"","Cards")

    def _Projection(self, Mode):
        Code = self._Code
        if not Code:
            return
        Text = Code.Get()
        Lines = Text.split("\n")
        Line = Text.count("\n",0,Code._Editor.GetSelection()[0])+1
        Index = self._Index()
        if not Index:
            return self._Log("Waiting for the project index.")
        Source = Index._Files[self._Active_File]
        Blocks = {Item.lineno:Item.end_lineno for Item in ast.walk(Source._Tree) if getattr(Item,"body",None)
                  and getattr(Item,"end_lineno",0) and Item.end_lineno>Item.lineno}
        Closed = set(Blocks) if Mode=="Fold all" else set()
        if Mode=="Fold current block":
            Start = max((Row for Row,Last in Blocks.items() if Row<=Line<=Last),default=None)
            if Start:
                Closed.add(Start)
        Annotations = {}
        if Mode=="Type hints":
            for Item in Source._Items:
                if Item.Type:
                    Annotations.setdefault(Item.Line,[]).append(Item.Name+" · "+Item.Type)
        Host = self._Code_Host or self._Stage
        Width,Height = Host._Canvas_Width,max(80,Host._Canvas_Height)
        Visible = max(1,(Height-32)//19)
        Rows,Offset = [],0
        def _Map():
            nonlocal Offset
            Rows.clear()
            End = 0
            for Number in range(1,len(Lines)+1):
                if Number>End:
                    Rows.append(Number)
                    if Number in Closed:
                        End = Blocks[Number]
            Offset = min(Offset,max(0,len(Rows)-Visible))
        def _Close(Number=None):
            self._Close_Dialog()
            if Number and Code is self._Code and Code.Get()==Text:
                self._Jump(self._Active_File,Number)
            elif Code is self._Code:
                Code._Editor.SetFocus()
        def _Toggle(Number):
            Closed.symmetric_difference_update([Number])
            _Map()
            Surface.Redraw()
        def _Scroll(Delta):
            nonlocal Offset
            Offset = min(max(0,Offset+Delta),max(0,len(Rows)-Visible))
            Surface.Redraw()
        def _All():
            Closed.clear()
            _Map()
            Surface.Redraw()
        def _Draw(View):
            View.Draw_Box(0,0,Width,29,Pale)
            View.Text(10,15,Mode,Ink,12,True,Limit=max(15,Width-292))
            if Closed:
                View.Button(Width-282,3,99,23,"Edit folded",lambda:self._Edit_Folds(Lines,Closed,Blocks),Tint,Violet,Size=11)
            View.Button(Width-179,3,84,23,"Expand all",_All,Tint,Violet,Size=11)
            View.Button(Width-91,3,84,23,"Edit   Esc",_Close,Tint,Violet,Size=11)
            Map = Mode=="Minimap"
            Limit = Width-(106 if Map else 0)
            for Position,Number in enumerate(Rows[Offset:Offset+Visible]):
                Top = 31+19*Position
                if View.Action(65,Top,Limit-65,19,lambda Row=Number:_Close(Row)) or Number==Line:
                    View.Draw_Box(65,Top,Limit-65,19,Tint)
                if Number in Blocks:
                    View.Button(3,Top,19,18,"+" if Number in Closed else "−",lambda Row=Number:_Toggle(Row),Pale,Violet,Size=11)
                View.Text(58,Top+10,str(Number),Muted,11,Anchor="rm",Mono=True)
                Value = Lines[Number-1].expandtabs(4)
                if Mode=="Show whitespace":
                    Value = Lines[Number-1].replace(" ","·").replace("\t","→   ")+"¶"
                if Number in Closed:
                    Value += f"    …  {Blocks[Number]-Number} lines"
                if Number in Annotations:
                    Value += "    ·    "+", ".join(Annotations[Number])
                if Mode=="Bracket colors":
                    Depth = 0
                    for Column,Character in enumerate(Value[:max(0,(Limit-72)//8)]):
                        if Character in ")]}":
                            Depth -= 1
                        Color = (Violet,"#117767","#905809")[Depth%3] if Character in "()[]{}" else Ink
                        View.Text(68+Column*8,Top+10,Character,Color,13,True,Mono=True)
                        if Character in "([{":
                            Depth += 1
                else:
                    View.Text(68,Top+10,Value,Ink,13,Limit=max(1,Limit-74),Mono=True)
            if Map:
                View.Draw_Box(Limit,31,106,Height-31,Pale)
                for Pixel in range(0,Height-31,2):
                    Row = min(len(Rows)-1,Pixel*len(Rows)//(Height-31))
                    Value = Lines[Rows[Row]-1]
                    Left = Limit+4+min(55,len(Value)-len(Value.lstrip()))
                    View.Line(Left,31+Pixel,min(Width-4,Left+len(Value.strip())),31+Pixel,Violet if Offset<=Row<Offset+Visible else Stroke)
                    View.Action(Limit,31+Pixel,106,2,lambda Item=Row:_Scroll(Item-Offset))
        _Map()
        Offset = max(0,sum(Row<Line for Row in Rows)-Visible//2)
        Surface = self._Dialog = Panel(Host,0,0,Width,Height,_Draw)
        Surface.Bind(On_Mouse_Wheel=lambda Event:_Scroll(-3 if Event.event.GetWheelRotation()>0 else 3))
        Surface.Bind(On_Key=lambda Event:_Close() if Event.event.GetKeyCode()==Toolkit.WXK_ESCAPE else None)
        Surface._Widget.SetFocus()
