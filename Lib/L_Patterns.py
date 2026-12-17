"""Built-in template designs. Build ordinary Python projects without running their scripts."""
from pathlib import Path
from textwrap import dedent, indent
from Lib.L_Project import Create_Project, Create_Widget, Require_Project, Require_Identifier
from Lib.L_Template import Contract

Groups = {
    "Feedback":"Loading_Panel Progress_Panel Splash_Screen Task_Manager Loading_Overlay",
    "Accounts":"Login_Form Registration_Form Password_Change PIN_Access User_Profile",
    "Dialogs":"Message_Box Confirmation Notification_Center Input_Dialog Error_Report",
    "Navigation":"Application_Shell Navigation_Sidebar Navigation_Header Multi_Step_Wizard List_Details",
    "Data":"Data_Browser Record_Manager CSV_Manager JSON_Editor Filter_Panel",
    "Dashboard":"Metric_Card Live_Chart Dashboard_Grid Statistics_Panel Activity_Timeline",
    "Files":"File_Selector File_Queue Image_Viewer Image_Gallery Media_Controller",
    "Settings":"Settings_Panel Theme_Settings Connection_Settings Preferences_Editor About_Panel",
    "Industrial":"Sensor_Card Alarm_Manager Equipment_Status Trend_Viewer Production_Counter",
    "Developer":"Log_Viewer System_Monitor Process_Viewer Code_Editor_Panel Data_Inspector"
}
Catalog = {Name:Group for Group,Names in Groups.items() for Name in Names.split()}
Variants = ("Studio","Compact","Touch")

class Design:
    def __init__(self, Name, Variant):
        self._Name = Name
        self._Document = Create_Project()
        self._Document["title"] = Name.replace("_"," ")
        self._Document["options"]["template_editor"] = True
        self._Page = self._Document["screens"][0]
        self._Width,self._Row,self._Gap,self._Accent = {
            "Compact":(354,30,6,"#126D69"),"Studio":(432,36,9,"#5146DE"),"Touch":(504,46,11,"#235AAF")
        }[Variant]
        self._Margin = self._Gap*2
        self._Top = self._Margin
        self._Frame = Create_Widget("Frame",Name,0,0,self._Width,300)
        self._Frame.update(parent_id="",template={"class":Name,"file":Name+".py","values":{},"version":"1.0.0",
            "author":"Gluonix" if Name in Catalog else "","category":Catalog.get(Name,"Personal"),
            "license":"MIT" if Name in Catalog else "","variant":Variant,"dependencies":"","description":""})
        self._Page["nodes"].append(self._Frame)
        self._Actions = []
        self.Row(("Label","Section",self._Frame["template"]["category"].upper(),dict(Font_Size=9,Foreground=self._Accent)),Height=19)
        self.Row(("Label","Title",self._Document["title"],dict(Font_Size=15)),Height=31)

    def Row(self, *Fields, Height=None):
        Height = Height or self._Row
        Width = (self._Width-2*self._Margin+self._Gap)//len(Fields)-self._Gap
        for Index,Field in enumerate(Fields):
            Kind,Name,Text,*More = Field
            Options = dict(More[0]) if More else {}
            if Kind in ("Button","Label"):
                Options["Value"] = Text
            if Kind=="Entry":
                Options["Placeholder"] = Text
            Node = Create_Widget(Kind,Name,self._Margin+(Width+self._Gap)*Index,self._Top,Width,Height,self._Name,**Options)
            Node["parent_id"] = self._Frame["id"]
            self._Page["nodes"].append(Node)
        self._Top += Height+self._Gap

    def Note(self, Text):
        self.Row(("Label","Status",Text,dict(Font_Size=10)),Height=27)

    def Actions(self, *Pairs):
        Buttons = []
        for Index,(Text,Method) in enumerate(Pairs):
            Name = "Action_"+str(len(self._Actions)+1)
            Style = dict(Background=self._Accent) if not Index else dict(Background="#E5E9F6",Foreground="#182442")
            Buttons.append(("Button",Name,Text,Style))
            self._Actions.append(f"self.Listen(self.{Name},self.{Method})")
        self.Row(*Buttons)

    def Finish(self, Description, Body, Events="", Setup="", **Properties):
        Height = self._Top+self._Margin-self._Gap
        self._Frame["props"]["Height"] = Height
        self._Frame["template"]["description"] = Description
        self._Page["props"].update(Width=self._Width,Height=Height)
        Code = f"# Gluonix template class\nclass {self._Name}(Template):\n    Properties = {Properties!r}\n    Events = {Events.split()!r}\n\n"
        Code += "    def On_Create(self):\n"+indent("\n".join(self._Actions+([Setup] if Setup else [])) or "pass","        ")+"\n\n"
        Code += indent(dedent(Body).strip(),"    ")+"\n"
        if self._Name in Catalog:
            # Keep the notice with the class when it is inserted or shared on its own.
            License = (Path(__file__).resolve().parents[1] / "LICENSE.md").read_text(encoding="utf-8").rstrip()
            Code += "\n" + "\n".join("# " + Line if Line else "#" for Line in License.splitlines()) + "\n"
        self._Document["scripts"] = [dict(name=self._Name+".py",code=Code)]
        Contract(self._Document,self._Frame,True)
        return Require_Project(self._Document)

def _Feedback(Card, Name):
    if Name=="Task_Manager":
        for Index,Text in enumerate(("Prepare","Process","Save")):
            Card.Row(("Label","Task_"+str(Index),Text),("Bar","Bar_"+str(Index),"",dict(Progress=0)))
        Card.Actions(("Advance","Advance"),("Cancel all","Cancel"))
        return Card.Finish("Track three tasks and cancel the queue.",'''
            def Set_Task(self, Index, Percent):
                self._Progress[Index] = min(100,max(0,Percent))
                getattr(self,"Bar_"+str(Index)).Set(self._Progress[Index])
                if all(Value==100 for Value in self._Progress):
                    self.Emit("On_Complete")

            def Advance(self):
                for Index,Value in enumerate(self._Progress):
                    if Value<100:
                        self.Set_Task(Index,Value+25)
                        break

            def Cancel(self):
                for Index in range(3):
                    self.Set_Task(Index,0)
                self.Emit("On_Cancel")
        ''',"On_Complete On_Cancel","self._Progress = [0,0,0]")
    Card.Note("Preparing your workspace")
    Card.Row(("Bar","Indicator","",dict(Progress=0)),Height=14)
    Card.Row(("Label","Detail","Starting…"),Height=25)
    Card.Actions(("Start","Start"),("Cancel","Cancel"))
    Mode = {"Splash_Screen":"Stages","Progress_Panel":"Progress","Loading_Overlay":"Overlay"}.get(Name,"Loading")
    return Card.Finish({"Stages":"Step through startup stages.","Progress":"Show completion and estimated seconds remaining.",
        "Overlay":"Cover the parent while work runs.","Loading":"Animate a message until stopped."}[Mode],'''
        def Start(self, Message=None):
            """Show the panel and start a new operation."""
            import time
            self._Cancel_Timer()
            self._Started = time.monotonic()
            self._Percent = 0
            self._Frame.Show()
            if self.Mode_Name=="Overlay":
                self._Frame.Config(Left=0,Top=0,Width="100%",Height="100%")
            self.Status.Set(Message or self.Message)
            self.Set_Progress(0)
            if self.Mode_Name in ("Loading","Overlay"):
                self._Timer = self.Root.Timer(120,self._Tick,Repeat=True)

        def _Tick(self):
            self.Set_Progress((self._Percent+4)%100)

        def Set_Progress(self, Percent):
            import time
            self._Percent = min(100,max(0,int(Percent)))
            self.Indicator.Set(self._Percent)
            Elapsed = time.monotonic()-self._Started
            Remaining = int(Elapsed*(100-self._Percent)/max(1,self._Percent))
            self.Detail.Set(f"{self._Percent}%   •   {Remaining}s left" if self.Mode_Name=="Progress" else "• "*(1+self._Percent//20))
            if self._Percent==100:
                self.Stop()

        def Stage(self, Message, Number, Total):
            self.Status.Set(Message)
            self.Set_Progress(100*Number/max(1,Total))

        def _Cancel_Timer(self):
            if self._Timer:
                self._Timer()
                self._Timer = None

        def Stop(self):
            self._Cancel_Timer()
            self.Dismiss_Panel("Complete")
            self.Emit("On_Complete")

        def Cancel(self):
            self._Cancel_Timer()
            self.Dismiss_Panel("Cancelled")
            self.Emit("On_Cancel")
    ''',"On_Cancel On_Complete","self._Timer = None\nself.Start()",Message="Preparing your workspace",Mode_Name=Mode)

def _Accounts(Card, Name):
    Fields,Submit,Event = {
        "Login_Form":("Email Password","Sign in","On_Login"),
        "Registration_Form":("Full_Name Email Password Confirm","Register","On_Register"),
        "Password_Change":("Current_Password Password Confirm","Change password","On_Change_Password"),
        "PIN_Access":("PIN","Unlock","On_Unlock"),
        "User_Profile":("Full_Name Email Company","Save profile","On_Save")
    }[Name]
    for Key in Fields.split():
        Card.Row(("Entry",Key,Key.replace("_"," "),dict(Secure=Key in ("PIN","Password","Current_Password","Confirm"))))
    Card.Note("All fields are required")
    Card.Actions((Submit,"Submit"),("Clear","Reset"))
    return Card.Finish("Validate fields and send values to "+Event+".",'''
        def Get_Values(self):
            return {Key:getattr(self,Key).Get() for Key in self._Fields}

        def Reset(self):
            for Key in self._Fields:
                getattr(self,Key).Set("")
            self.Status.Set("")

        def Submit(self):
            Values = self.Get_Values()
            Email = Values.get("Email","a@b.c").strip()
            if not all(Value.strip() for Value in Values.values()):
                self.Status.Set("Complete every field")
            elif Email.count("@")!=1 or not Email.split("@")[0] or "." not in Email.split("@")[1] or " " in Email:
                self.Status.Set("Check the email address")
            elif "PIN" in Values and (not Values["PIN"].isdigit() or len(Values["PIN"])!=self.Minimum):
                self.Status.Set(f"Enter {self.Minimum} digits")
            elif "Confirm" in Values and len(Values["Password"])<self.Minimum:
                self.Status.Set(f"Use at least {self.Minimum} characters")
            elif "Confirm" in Values and Values.pop("Confirm")!=Values["Password"]:
                self.Status.Set("Passwords do not match")
            else:
                self.Status.Set("Submitted")
                self.Emit(self.Events[0],Values)
                return True
            return False
    ''',Event,f"self._Fields = {Fields.split()!r}",Minimum=4 if Name=="PIN_Access" else 8)


def _Dialogs(Card, Name):
    if Name=="Notification_Center":
        Card.Row(("Text","Messages",""),Height=108)
        Card.Actions(("Add notice","Notify"),("Dismiss all","Clear_All"))
        return Card.Finish("Stack timed notices and dismiss them individually.",'''
            def Notify(self, Message="Changes saved"):
                self._Index += 1
                Key = self._Index
                self._Stack[Key] = Message
                self._Refresh()
                if self.Timeout>0:
                    self.Root.Timer(self.Timeout,lambda:self.Dismiss(Key))
                return Key

            def _Refresh(self):
                self.Messages.Set("\\n".join(self._Stack.values()))

            def Dismiss(self, Key):
                if Key in self._Stack:
                    self.Emit("On_Dismiss",self._Stack.pop(Key))
                    self._Refresh()

            def Clear_All(self):
                for Key in list(self._Stack):
                    self.Dismiss(Key)
        ''',"On_Dismiss","self._Stack = {}\nself._Index = 0",Timeout=4000)
    Question = {"Confirmation":"Continue with this action?","Message_Box":"Your changes were saved.",
                "Input_Dialog":"Enter a new value","Error_Report":"Something went wrong."}[Name]
    Card.Note(Question)
    if Name=="Input_Dialog":
        Card.Row(("Entry","Response","Value"))
    if Name=="Error_Report":
        Card.Row(("Text","Details",""),Height=108)
        Card.Actions(("Select details","Select_Details"),("Close","Cancel"))
    else:
        Card.Actions(("OK","Accept"),*([("Cancel","Cancel")] if Name!="Message_Box" else []))
    return Card.Finish(Question,'''
        def Open(self, Message=None, Details=""):
            self.Status.Set(Message or self.Message)
            if "Details" in self.Children:
                self.Details.Set(Details)
            if "Response" in self.Children:
                self.Response.Set("")
            self._Frame.Show()

        def Accept(self):
            Value = self.Response.Get() if "Response" in self.Children else True
            if not Value:
                self.Status.Set("Enter a value first")
                return
            self.Dismiss_Panel("Accepted")
            self.Emit("On_Accept",Value)

        def Cancel(self):
            self.Dismiss_Panel("Cancelled")
            self.Emit("On_Cancel")
    '''+('''
        def Select_Details(self):
            self.Details.Focus()
            self.Details.Control._Input_Target().SetSelection(0,len(self.Details.Get()))
            self.Status.Set("Press Ctrl+C to copy")
    ''' if Name=="Error_Report" else ""),"On_Accept On_Cancel","self.Open()",Message=Question)

def _Navigation(Card, Name):
    Wizard = Name=="Multi_Step_Wizard"
    Sidebar = Name in ("Application_Shell","Navigation_Sidebar","List_Details")
    Items = ["Account","Details","Review"] if Wizard else ["Overview","Projects","Settings"]
    if Sidebar:
        for Text in Items:
            Card.Actions((Text,"_"+Text))
        if Name!="Navigation_Sidebar":
            Card.Row(("Frame","Content",""),Height=60)
            Panel = Card._Page["nodes"][-1]
            Panel["props"].update(Left=Card._Width//3,Width=Card._Width*2//3-Card._Margin,Height=3*Card._Row+2*Card._Gap,Top=Card._Page["nodes"][-4]["props"]["Top"])
            for Item in Card._Page["nodes"][-4:-1]:
                Item["props"]["Width"] = Card._Width//3-Card._Margin-Card._Gap
            Card._Top = Panel["props"]["Top"]+Panel["props"]["Height"]+Card._Gap
    elif Wizard:
        Card.Row(("Bar","Progress",""),Height=12)
        Card.Row(("Frame","Content",""),Height=94)
        Card.Actions(("Next","Next_Step"),("Back","Previous"))
    else:
        Card.Actions(*[(Text,"_"+Text) for Text in Items])
    Card.Note("Overview")
    return Card.Finish("Switch views and publish the active selection.",'''
        def Navigate(self, Index):
            self._Index = max(0,min(len(self._Items)-1,Index))
            Current = self._Items[self._Index]
            self.Status.Set(f"{self._Index+1}  /  {len(self._Items)}    •    {Current}")
            if "Progress" in self.Children:
                self.Progress.Set((self._Index+1)*100/len(self._Items))
                self.Action_1.Set("Finish" if self._Index==len(self._Items)-1 else "Next")
            if "Content" in self.Children:
                for Name,Child in self.Content.Children.items():
                    if Name in self._Items:
                        Child.Show() if Name==Current else Child.Hide()
            self.Emit("On_Navigate",Current)
    '''+('''
        def Next_Step(self):
            if self._Index==len(self._Items)-1:
                self.Emit("On_Finish")
            else:
                self.Navigate(self._Index+1)

        def Previous(self):
            self.Navigate(self._Index-1)
    ''' if Wizard else "".join(f"\n        def _{Text}(self):\n            self.Navigate({Index})\n" for Index,Text in enumerate(Items))),
        "On_Navigate On_Finish" if Wizard else "On_Navigate",f"self._Items = {Items!r}\nself.Navigate(0)")

def _Data(Card, Name):
    if Name in ("JSON_Editor","CSV_Manager","Code_Editor_Panel","Data_Inspector"):
        Format = {"JSON_Editor":"JSON","CSV_Manager":"CSV","Code_Editor_Panel":"Python","Data_Inspector":"Inspect"}[Name]
        Card.Row(("Code" if Format=="Python" else "Text","Source",""),Height=Card._Row*4)
        Card.Note("Ready")
        Card.Actions(("Check" if Format=="Python" else "Format","Validate"),("Open","Open_File"),("Save copy","Save_Copy"))
        return Card.Finish("Open, validate and export "+Format+" content.",r'''
            def Load(self, Value):
                import json
                self.Source.Set(Value if isinstance(Value,str) else json.dumps(Value,indent=2,default=str))

            def Open_File(self):
                from pathlib import Path
                File = self.Root.Root.File()
                if File:
                    self.Load(Path(File).read_text(encoding="utf-8-sig"))
                    self.Validate()

            def Validate(self):
                import ast, csv, io, json
                Text = self.Source.Get()
                try:
                    if self.Format_Name=="Python":
                        ast.parse(Text)
                        Result = Text
                    elif self.Format_Name=="CSV":
                        Result = list(csv.reader(io.StringIO(Text),strict=True))
                        if len({len(Row) for Row in Result})>1:
                            raise ValueError("Unequal column counts")
                        Buffer = io.StringIO()
                        csv.writer(Buffer,lineterminator="\n").writerows(Result)
                        self.Source.Set(Buffer.getvalue())
                    else:
                        Result = json.loads(Text)
                        self.Load(json.dumps(Result,indent=2,ensure_ascii=False))
                    self.Status.Set(f"{type(Result).__name__}   •   {len(Text)} characters")
                except (ValueError,SyntaxError,csv.Error) as Error:
                    self.Status.Set(str(Error))
                    return False
                self.Emit("On_Valid",Result)
                return True

            def Save_Copy(self):
                import tempfile
                from contextlib import nullcontext
                from pathlib import Path
                if self.Validate():
                    Extension = {"Python":"py","CSV":"csv"}.get(self.Format_Name,"json")
                    from UI.X_Platform import Base
                    with (tempfile.TemporaryDirectory() if Base=="WB" else nullcontext(self.Root.Root.Folder())) as Folder:
                        if not Folder:
                            return
                        File = Path(Folder)/("Copy."+Extension)
                        Index = 1
                        while File.exists():
                            File = Path(Folder)/f"Copy_{Index}.{Extension}"
                            Index += 1
                        with File.open("x",encoding="utf-8") as Output:
                            Output.write(self.Source.Get())
                        self.Root.Root.Download(str(File),File.name)
                        self.Status.Set(File.name+" saved")
        ''',"On_Valid","self.Load("+repr({"Python":"# Write Python here","CSV":"Name,Value\nExample,1"}.get(Format,'{"example": 1}'))+")",Format_Name=Format)
    if Name=="Record_Manager":
        Card.Row(("Entry","Key_Field","Record ID"),("Entry","Value_Field","Value"))
        Card.Row(("Text","Records",""),Height=106)
        Card.Note("Enter an ID to load a record")
        Card.Actions(("Save","Save_Record"),("Load","Read_Record"),("Delete","Delete_Record"))
        return Card.Finish("Add, read, edit or remove records in memory.",r'''
            def Set_Records(self, Values):
                self._Records = dict(Values)
                self.Records.Set("\n".join(f"{Key}    •    {Value}" for Key,Value in self._Records.items()))
                self.Status.Set(f"{len(self._Records)} records")

            def Save_Record(self):
                Key = self.Key_Field.Get().strip()
                if not Key:
                    self.Status.Set("Enter an ID")
                    return
                self._Records[Key] = self.Value_Field.Get()
                self._Changed()

            def Read_Record(self):
                Key = self.Key_Field.Get().strip()
                self.Value_Field.Set(self._Records.get(Key,""))
                self.Status.Set("Loaded" if Key in self._Records else "Unknown ID")

            def Delete_Record(self):
                Key = self.Key_Field.Get().strip()
                if Key in self._Records:
                    del self._Records[Key]
                    self._Changed()

            def _Changed(self):
                self.Set_Records(self._Records)
                self.Emit("On_Change_Records",self._Records.copy())
        ''',"On_Change_Records","self.Set_Records({})")
    Card.Row(("Entry","Query","Search records"),("Entry","Column","Column name"))
    Card.Row(("Text","Results",""),Height=Card._Row*3)
    Card.Note("All records")
    Card.Actions(("Filter","Search"),("Sort","Sort"),("Back","Back"),("Next","Next_Page"))
    return Card.Finish("Search, choose a column, sort and page through dictionaries.",r'''
        def Load(self, Records):
            self._Records = list(Records)
            self._Reverse = False
            self.Search()

        def Search(self):
            self._Page = 0
            self._Refresh()

        def Sort(self):
            self._Reverse = not self._Reverse
            self.Search()

        def Back(self):
            self._Page = max(0,self._Page-1)
            self._Refresh()

        def Next_Page(self):
            self._Page += 1
            self._Refresh()

        def _Refresh(self):
            Column = self.Column.Get().strip()
            Query = self.Query.Get().casefold()
            Rows = [Row for Row in self._Records if Query in str(Row).casefold()]
            Rows.sort(key=lambda Row:str(Row.get(Column,"") if Column else list(Row.values())).casefold(),reverse=self._Reverse)
            Count = max(1,self.Page_Size)
            self._Page = min(self._Page,max(0,(len(Rows)-1)//Count))
            Start = self._Page*Count
            Lines = [str(Row.get(Column,"")) if Column else "   •   ".join(map(str,Row.values())) for Row in Rows[Start:Start+Count]]
            self.Results.Set("\n".join(Lines))
            self.Status.Set(f"{len(Rows)} matches   •   Page {self._Page+1}")
            self.Emit("On_Filter",Rows)
    ''',"On_Filter","self.Load([{'Name':Name,'ID':Index+1} for Index,Name in enumerate(('Amber','Blue','Coral','Green','Indigo','Rose'))])",Page_Size=4)


def _Dashboard(Card, Name):
    if Name in ("Live_Chart","Trend_Viewer"):
        Card.Row(("Chart","Graph",""),Height=Card._Row*4)
        Card.Note("Recent samples")
        Card.Actions(("Simulate","Toggle"),("Clear","Clear_Data"))
        return Card.Finish("Plot a rolling series or simulate live samples.",'''
            def Add_Sample(self, Value):
                self._Samples.append(float(Value))
                self._Samples = self._Samples[-max(2,self.Window_Size):]
                self.Graph.Set(Type="Line",Labels=[str(Index+1) for Index in range(len(self._Samples))],
                    Series=[dict(Name=self.Legend,Values=self._Samples,Color="#5146DE")])
                self.Status.Set(f"{self.Legend}   •   {Value:.2f}")
                self.Emit("On_Sample",Value)

            def Clear_Data(self):
                self.Graph.Clear()
                self._Samples = []
                self.Status.Set("Waiting for data")

            def Toggle(self):
                import random
                if self._Timer:
                    self._Timer()
                    self._Timer = None
                else:
                    self._Timer = self.Root.Timer(600,lambda:self.Add_Sample(random.uniform(10,40)),Repeat=True)
                self.Action_1.Set("Pause" if self._Timer else "Simulate")
        ''',"On_Sample","self._Timer = None\nself._Samples = [12,16,14,17,25,21]\nself.Add_Sample(29)",Window_Size=24,Legend="Value")
    if Name in ("Activity_Timeline","Log_Viewer","Alarm_Manager","Process_Viewer","System_Monitor"):
        Card.Row(("Entry","Query","Filter by message or level"))
        Card.Row(("Text","Output",""),Height=Card._Row*4)
        Card.Note("No messages")
        Card.Actions(("Filter","Refresh"),("Clear","Clear_All"))
        Extra,Setup = "",""
        if Name=="Alarm_Manager":
            Card.Actions(("Acknowledge","Acknowledge"))
            Extra = '''
            def Acknowledge(self):
                self.Emit("On_Acknowledge",list(self._Lines))
                self.Clear_All()
            '''
        if Name in ("System_Monitor","Process_Viewer"):
            Card.Actions(("Sample","Sample"))
            Setup = "\nself.Sample()"
            Extra = '''
            def Sample(self):
                import os, time, threading, platform
                self.Add_Line(f"PID {os.getpid()}   •   {threading.active_count()} threads   •   CPU {time.process_time():.2f}s",platform.system())
            ''' if Name=="System_Monitor" else '''
            def Sample(self):
                import os, multiprocessing
                self.Clear_All()
                self.Add_Line(f"{os.getpid()}   •   {multiprocessing.current_process().name}")
                for Child in multiprocessing.active_children():
                    self.Add_Line(f"{Child.pid}   •   {Child.name}")
            '''
        return Card.Finish("Filter timestamped entries"+(" from this Python application." if Setup else "."),r'''
            def Add_Line(self, Message, Level="Info"):
                from datetime import datetime
                self._Lines.insert(0,f"{datetime.now():%H:%M:%S}  {Level}  {Message}")
                self._Lines = self._Lines[:max(1,self.Limit)]
                self.Refresh()
                self.Emit("On_Message",Message,Level)

            def Refresh(self):
                Filter = self.Query.Get().casefold()
                Rows = [Line for Line in self._Lines if Filter in Line.casefold()]
                self.Output.Set("\n".join(Rows))
                self.Status.Set(f"{len(Rows)} of {len(self._Lines)} entries")

            def Clear_All(self):
                self._Lines = []
                self.Refresh()
        '''+Extra,"On_Message"+(" On_Acknowledge" if Name=="Alarm_Manager" else ""),"self._Lines = []"+Setup,Limit=200)
    if Name in ("Dashboard_Grid","Statistics_Panel"):
        for Index in range(2):
            Card.Row(*[("Label","Metric_"+str(Index*2+Offset),Text,dict(Font_Size=12,Background="#E5E9F6"))
                for Offset,Text in enumerate(("Count","Average") if Index==0 else ("Low","High"))],Height=Card._Row*2)
        return Card.Finish("Compute summary statistics or set four custom metrics.",'''
            def Set_Data(self, Values):
                Rows = list(map(float,Values))
                self.Set_Metrics({"Count":len(Rows),"Average":round(sum(Rows)/max(1,len(Rows)),2),"Low":min(Rows,default=0),"High":max(Rows,default=0)})

            def Set_Metrics(self, Metrics):
                for Index in range(4):
                    Text = list(Metrics.items())[Index] if Index<len(Metrics) else ("","")
                    getattr(self,"Metric_"+str(Index)).Set(f"{Text[0]}   {Text[1]}")
                self.Emit("On_Metrics",Metrics)
        ''',"On_Metrics","self.Set_Data([17,45,28,36])")
    Card.Row(("Label","Reading","0",dict(Font_Size=23)),Height=52)
    Card.Row(("Bar","Indicator",""),Height=14)
    Card.Note("Within range")
    if Name=="Production_Counter":
        Card.Actions(("+ One","Increment"),("Reset","Reset"))
    if Name=="Equipment_Status":
        Card.Actions(("Running","Running"),("Idle","Idle"),("Fault","Fault"))
    return Card.Finish("Display a reading and signal when it reaches the target.",'''
        def Update_Value(self, Value):
            self._Reading = Value
            self.Reading.Set(f"{Value} {self.Unit}")
            self.Indicator.Set(max(0,min(100,100*Value/max(self.Target,1))))
            self.Status.Set("Limit reached" if Value>=self.Target else f"Target   {self.Target} {self.Unit}")
            if Value>=self.Target:
                self.Emit("On_Limit",Value)

        def Increment(self):
            self.Update_Value(self._Reading+1)

        def Reset(self):
            self.Update_Value(0)
    '''+('''
        def Set_State(self, State):
            self.Status.Set(State)
            self.Indicator.Set({"Running":100,"Idle":50,"Fault":0}[State])
            self.Reading.Set(State)
            self.Emit("On_State",State)

        def Running(self):
            self.Set_State("Running")

        def Idle(self):
            self.Set_State("Idle")

        def Fault(self):
            self.Set_State("Fault")
    ''' if Name=="Equipment_Status" else ""),"On_Limit"+(" On_State" if Name=="Equipment_Status" else ""),
        "self.Idle()" if Name=="Equipment_Status" else "self.Update_Value(self.Initial)",Initial=0 if Name=="Production_Counter" else 42,Target=100,Unit="")

def _Files(Card, Name):
    if Name=="Media_Controller":
        Card.Row(("Bar","Progress",""),Height=15)
        Card.Note("00:00")
        Card.Actions(("Play","Toggle"),("− 10 s","Rewind"),("+ 10 s","Forward"),("Stop","Stop"))
        return Card.Finish("Drive a player with transport and seek events.",'''
            def Toggle(self):
                if self._Timer:
                    self._Timer()
                    self._Timer = None
                else:
                    self._Timer = self.Root.Timer(1000,self._Tick,Repeat=True)
                self.Action_1.Set("Pause" if self._Timer else "Play")
                self.Emit("On_Play",bool(self._Timer))

            def _Tick(self):
                self.Seek(self._Time+1)
                if self._Time>=self.Duration and self._Timer:
                    self.Toggle()

            def Seek(self, Seconds):
                self._Time = int(min(self.Duration,max(0,Seconds)))
                self.Status.Set(f"{self._Time//60:02}:{self._Time%60:02}   /   {self.Duration//60:02}:{self.Duration%60:02}")
                self.Progress.Set(100*self._Time/max(1,self.Duration))
                self.Emit("On_Seek",self._Time)

            def Forward(self):
                self.Seek(self._Time+10)

            def Rewind(self):
                self.Seek(self._Time-10)

            def Stop(self):
                if self._Timer:
                    self.Toggle()
                self.Seek(0)
        ''',"On_Play On_Seek","self._Timer = None\nself.Seek(0)",Duration=180)
    Images = Name.startswith("Image")
    Multiple = Name in ("File_Queue","Image_Gallery")
    if Images:
        Card.Row(("Image","Preview",""),Height=Card._Row*4)
    elif Multiple:
        Card.Row(("Text","Queue",""),Height=Card._Row*3)
    Card.Note("Choose a file to begin")
    Card.Actions(("Browse","Browse"),*([("Next","Advance"),("Remove","Remove_File")] if Multiple else [("Clear","Remove_File")]))
    return Card.Finish("Choose "+("images to preview." if Images else "files and emit selected paths."),r'''
        def Browse(self):
            Paths = self.Root.Root.File(Multiple=self.Multiple)
            if Paths:
                self.Load([Paths] if isinstance(Paths,str) else list(Paths))

        def Load(self, Paths):
            self._Paths = list(Paths)
            self._Index = 0
            self._Refresh()
            self.Emit("On_Files",self._Paths.copy())

        def Advance(self):
            self._Index = (self._Index+1)%max(1,len(self._Paths))
            self._Refresh()

        def Remove_File(self):
            if self._Paths:
                self._Paths.pop(self._Index)
                self.Load(self._Paths)

        def _Refresh(self):
            from pathlib import Path
            Current = self._Paths[self._Index] if self._Paths else ""
            self.Status.Set(Path(Current).name if Current else "Choose a file to begin")
            if "Preview" in self.Children:
                if Current:
                    self.Preview.Show()
                    self.Preview.Set(Current)
                else:
                    self.Preview.Hide()
            if "Queue" in self.Children:
                self.Queue.Set("\n".join(Path(File).name for File in self._Paths))
    ''',"On_Files","self.Load([])",Multiple=Multiple)


def _Settings(Card, Name):
    if Name=="Theme_Settings":
        Card.Note("Use system appearance")
        Card.Actions(("Auto","Auto"),("Light","Light"),("Dark","Dark"))
        return Card.Finish("Change the theme of the running application.",'''
            def Apply(self, Theme):
                self.Root.Set_Theme(Theme)
                self.Status.Set(Theme)
                self.Emit("On_Theme",Theme)

            def Auto(self):
                self.Apply("Auto")

            def Light(self):
                self.Apply("Light")

            def Dark(self):
                self.Apply("Dark")
        ''',"On_Theme")
    if Name=="About_Panel":
        Card.Note("Application information")
        Card.Row(("Label","Publisher","Author"))
        Card.Actions(("More information","More"))
        return Card.Finish("Show editable product information.",'''
            def Refresh(self):
                self.Title.Set(self.Product)
                self.Status.Set("Version "+self.Release)
                self.Publisher.Set(self.Author)

            def On_Property(self, Key, Value):
                self.Refresh()

            def More(self):
                self.Emit("On_More")
        ''',"On_More","self.Refresh()",Product="My application",Release="1.0",Author="Your team")
    Keys = ["Host","Port"] if Name=="Connection_Settings" else ["Language","Region","Display_Name"]
    for Key in Keys:
        Card.Row(("Entry",Key,Key.replace("_"," ")))
    Card.Note("Edit preferences")
    Card.Actions(("Apply","Apply"),("Revert","Revert"))
    return Card.Finish("Validate changes, revert or send settings to your app.",'''
        def Load(self, Values):
            self._Saved = Values.copy()
            self.Revert()

        def Revert(self):
            for Key,Value in self._Saved.items():
                getattr(self,Key).Set(str(Value))
            self.Status.Set("Edit settings")

        def Apply(self):
            Values = {Key:getattr(self,Key).Get().strip() for Key in self._Saved}
            if "Port" in Values:
                if not Values["Host"] or not Values["Port"].isdecimal() or not 1<=int(Values["Port"])<=65535:
                    self.Status.Set("Enter a host and port 1–65535")
                    return
                Values["Port"] = int(Values["Port"])
            self._Saved = Values
            self.Status.Set("Applied")
            self.Emit("On_Apply",Values.copy())
    ''',"On_Apply",f"self.Load({dict.fromkeys(Keys,'')!r})")

def Build(Name, Variant="Studio"):
    Card = Design(Require_Identifier(Name),Variant)
    Group = Catalog.get(Name)
    if Group is None:
        Card.Note("Your template")
        Card.Actions(("Continue","Submit"))
        return Card.Finish("Custom panel with a working action.",'''
            def Submit(self):
                self.Status.Set(self.Message)
                self.Emit("On_Submit",self.Message)
        ''',"On_Submit",Message="Ready")
    if Name=="Filter_Panel":
        return _Filter_Panel(Card)
    if Name=="Preferences_Editor":
        return _Preferences(Card)
    if Name in ("Code_Editor_Panel","Data_Inspector"):
        return _Data(Card,Name)
    Factory = {"Feedback":_Feedback,"Accounts":_Accounts,"Dialogs":_Dialogs,"Navigation":_Navigation,
        "Dashboard":_Dashboard,"Industrial":_Dashboard,"Developer":_Dashboard,"Settings":_Settings,"Files":_Files,"Data":_Data}
    return Factory[Group](Card,Name)


def _Filter_Panel(Card):
    Card.Row(("Entry","Query","Search all fields"))
    Card.Row(("Entry","Column","Numeric field"),("Entry","Low","Minimum"),("Entry","High","Maximum"))
    Card.Note("Set an optional range")
    Card.Actions(("Apply","Search"),("Reset","Reset"))
    return Card.Finish("Combine text and range filters for another view.",'''
        def Load(self, Records):
            self._Records = list(Records)
            self.Search()

        def Search(self):
            Query = self.Query.Get().casefold()
            Column = self.Column.Get().strip()
            Rows = [Row for Row in self._Records if Query in str(Row).casefold()]
            if self.Low.Get() or self.High.Get():
                try:
                    Low = float(self.Low.Get() or "-inf")
                    High = float(self.High.Get() or "inf")
                    Rows = [Row for Row in Rows if Low<=float(Row[Column])<=High]
                except (ValueError,TypeError,KeyError):
                    self.Status.Set("Check the numeric field name and limits")
                    return []
            self.Status.Set(f"{len(Rows)} of {len(self._Records)} records")
            self.Emit("On_Filter",Rows)
            return Rows

        def Reset(self):
            for Field in (self.Query,self.Column,self.Low,self.High):
                Field.Set("")
            self.Search()
    ''',"On_Filter","self.Load([{'ID':1},{'ID':2},{'ID':3}])")

def _Preferences(Card):
    Card.Row(("Entry","Preference","Preference name"),("Entry","Setting","Value"))
    Card.Row(("Text","Summary",""),Height=100)
    Card.Note("Add or change a preference")
    Card.Actions(("Apply","Apply"),("Remove","Remove_Key"),("Reset","Reset"))
    return Card.Finish("Edit arbitrary preferences and restore a snapshot.",r'''
        def Load(self, Values):
            self._Original = dict(Values)
            self.Reset()

        def Reset(self):
            self._Preferences = dict(self._Original)
            self._Refresh()

        def Apply(self):
            Key = self.Preference.Get().strip()
            if not Key:
                self.Status.Set("Enter a preference name")
                return
            self._Preferences[Key] = self.Setting.Get()
            self._Refresh()

        def Remove_Key(self):
            self._Preferences.pop(self.Preference.Get().strip(),None)
            self._Refresh()

        def _Refresh(self):
            self.Summary.Set("\n".join(f"{Key}   •   {Value}" for Key,Value in self._Preferences.items()))
            self.Status.Set(f"{len(self._Preferences)} preferences")
            self.Emit("On_Apply",self._Preferences.copy())
    ''',"On_Apply","self.Load({'Language':'English'})")

