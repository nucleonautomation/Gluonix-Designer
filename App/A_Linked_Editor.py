"""Code tools hosted inside an editor group, including a detached surface."""
from App.A_Code_Picker import Focus_Code
from App.A_Editor import Bind_Breakpoint_Gutter, Editor_Mixin
from App.A_Geometry import Place_Box
from App.A_Development import Development_Mixin
from Lib.L_Project import Project_Sources
from UI.X_Platform import Toolkit, Syntax

class Linked_Editor(Editor_Mixin):
    _Find_Project = Development_Mixin._Find_Project
    _Word = Development_Mixin._Word
    _Queue_Marks = Development_Mixin._Queue_Marks

    @property
    def _Active_File(self):
        return self._Name

    @property
    def _Host(self):
        return self._Surface

    @property
    def _Width(self):
        return int(self._Surface._Width)

    @property
    def _Height(self):
        return int(self._Frame._Height)

    def _Editor_State(self):
        self._Pending_Marks = self._Hints = self._Results = self._Find_Bar = None
        self._Search_Position = None
        self._Query = self._Replacement = ""
        self._Case = self._Whole = False
        self._Output_Height = 0

    def _End_Editor(self):
        if self._Code:
            self._Dismiss_Hints()
            self._Close_Search()
            self._Close_Dialog()
        if self._Results:
            self._Results.Unmount()

    def _Bind_Editor(self):
        Editor = self._Code._Editor
        self._File_Tabs = self._Header
        if self._Backend=="WB":
            Editor.extra["designer_keys"] = True
        else:
            Bind_Breakpoint_Gutter(Editor,lambda:self._Python_Key(None,348))
        def _Shortcut(Event):
            if Event.ControlDown() and Event.ShiftDown() and Event.GetKeyCode()==80:
                self._Studio()
            elif Event.ControlDown() and Event.ShiftDown() and Event.GetKeyCode() in (70,72):
                self._Find_Project(Replace=Event.GetKeyCode()==72)
            else:
                Event.Skip()
        Editor.Bind(Toolkit.EVT_CHAR_HOOK,_Shortcut)
        Editor.Bind(Toolkit.EVT_KEY_UP,self._Suggest)
        Editor.Bind(Toolkit.EVT_LEFT_DOWN,self._Dismiss_Hints)
        Editor.Bind(Toolkit.EVT_LEFT_DOWN,self._End_Ranges)
        Editor.Bind(Syntax.EVT_STC_UPDATEUI,self._Update_Linked)
        self._Queue_Index()
        self._Queue_Marks()
        if self._Output_Height:
            self._Show_Results()

    def _Update_Linked(self, Event):
        Event.Skip()
        self._Queue_Marks()

    def _Close_Dialog(self):
        Dialog = self._Dialog
        self._Dialog = None
        if Dialog:
            Dialog.Delete()

    def _Handler(self, *Arguments):
        self._Owner._Inspect_Group(self)
        self._Owner._Handler(*Arguments)

    def _Mark_Editor(self):
        self._Pending_Marks = False
        if not self._Code or not self._Tab():
            return
        File,Source,Issues = getattr(self,"_Static_Issues",("","",[]))
        Original = self._Tab()._Saved
        Saved = Project_Sources(Original).get(self._Name,{}).get("code") if Original else None
        Points = self._Tab()._Breakpoints.get(self._Name,())
        self._Code.Mark_Code(Saved,Points,Issues if File==self._Name and Source==self._Code.Get() else ())
        self._Selection_Marks()

    def _Show_Results(self):
        if not self._Code:
            return
        self._Output_Height = min(255,max(120,(self._Height-66)//2))
        Height = self._Height-self._Output_Height
        Place_Box(self._Code,0,66,self._Width,max(1,Height-66))
        self._Results_Panel().Mount(self._Surface,Height,self._Width,self._Output_Height)

    def _Hide_Results(self):
        self._Output_Height = 0
        self._Results.Unmount()
        Place_Box(self._Code,0,66,self._Width,max(1,self._Height-66))

    def _Sync_Code(self):
        self._Edit()

    def _Jump(self, Name, Line=1, Column=0, Length=0):
        self._Remember_Jump()
        Text = Project_Sources(self._Document)[Name]["code"]
        Start = sum(map(len,Text.splitlines(True)[:Line-1]))+Column
        if Name!=self._Name:
            self._Remember()
            self._End_Editor()
            self._Code = None
            self._Name = Name
            self._Build()
        Focus_Code(self._Code._Editor,Start,Start+Length)
        if self._Results:
            self._Results.Mark()

    def _Apply_Buffers(self, Changes):
        self._Sync_Code()
        if self._History.Edit_Code(Changes):
            self._Owner._Broadcast(self._History)

    def _Python_Key(self, Event, Key):
        if Event and Event.AltDown() and Key in (Toolkit.WXK_LEFT,Toolkit.WXK_RIGHT):
            self._Travel(Key==Toolkit.WXK_RIGHT)
            return True
        if Key==351:
            if Event.ShiftDown():
                self._References()
            else:
                Item = self._Symbol()
                if Item and Item.File in Project_Sources(self._Document):
                    self._Jump(Item.File,Item.Line,Item.Column,len(Item.Name))
            return True
        if Key==348:
            Points = self._Tab()._Breakpoints.setdefault(self._Name,[])
            Line = self._Code.Get().count("\n",0,self._Code._Editor.GetSelection()[0])+1
            Points.remove(Line) if Line in Points else Points.append(Line)
            self._Tab()._Rules.pop(self._Name+"#"+str(Line),None)
            if self._Tab() is self._Owner:
                self._Owner._Publish_Debug()
            self._Queue_Marks()
            self._Owner._Queue_Marks()
            return True
        if Key==341 or Key==70 and Event.AltDown() and Event.ShiftDown():
            self._Owner._Inspect_Group(self)
            self._Owner._Code._Editor.SetSelection(*self._Code._Editor.GetSelection())
            return self._Owner._Python_Key(Event,Key)
        if Event.ControlDown() and Event.ShiftDown() and Key in (70,72):
            self._Find_Project(Replace=Key==72)
            return True
        return False
