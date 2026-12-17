"""Preview console controls and static, navigable diagnostics."""

import ast
import json
from App.A_Panel import Violet, White, Tint
from Lib.L_Project import Project_Sources

def Diagnostics(Document, Folder):
    Problems, Names = [], set()
    for Name, Source in Project_Sources(Document).items():
        try:
            compile(Source["code"], Name, "exec")
            Module = ast.parse(Source["code"])
            Names.update(Item.name for Item in Module.body if isinstance(Item, (ast.FunctionDef, ast.AsyncFunctionDef)))
        except SyntaxError as Error:
            Problems.append((Error.msg, Name, Error.lineno or 1, None))
    for Index, Page in enumerate(Document["screens"]):
        for Node in Page["nodes"]:
            Location = (Index, Node["id"])
            for Handler in Node["events"].values():
                if Handler and Handler not in Names:
                    Problems.append(("Check handler "+Handler, Page["name"]+" / "+Node["name"], 0, Location))
            Image = Node["props"].get("Path")
            if Image and not (Folder / Image).is_file():
                Problems.append(("Missing "+Image, Page["name"]+" / "+Node["name"], 0, Location))
    return Problems

class Debug_Mixin:
    def _Show_Output(self):
        self._Panel_Tab("Output")

    def _Preview_Input(self):
        self._Show_Output()
        if not self._Runner.Running() or getattr(self, "_Debugging", False):
            self._Log("Start a regular preview to send input to the application.")
            return
        self._Ask("Preview terminal", "", self._Runner.Send, "Send one line to the running application's standard input.", "Send")

    def _Locate_Widget(self, Index, Key):
        self._Switch(Index)
        self._Select(Key)

    def _Output_Target(self, Text):
        import re
        Match = re.search(r'File "([^"]+)", line (\d+)', Text)
        if Match and getattr(self,"_Running_Tab",None) == self._Recovery:
            Path = Match[1].replace(chr(92),"/").casefold()
            for Name in Project_Sources(self._Document):
                Key = Name if Name=="main.py" or Name.startswith(("Components/","Screens/")) else "Scripts/"+Name
                if Path.endswith("/"+Key.casefold()):
                    return lambda: self._Jump(Name,int(Match[2]))
        return None

    def _Problems(self):
        self._Sync_Code()
        self._Warnings = Diagnostics(self._Document, self._Path.parent if self._Path else self._Folder)
        for File,Source in Project_Sources(self._Document).items():
            self._Warnings.extend((Mark[1],File,Mark[0],None) for Mark in self._Import_Marks(Source["code"]))
        Rows = [(Message, Name + (f"   ·   {Line}" if Line else ""),
                 lambda N=Name,L=Line,W=Widget: self._Locate_Widget(*W) if W else self._Jump(N,L))
                for Message, Name, Line, Widget in self._Warnings]
        if not self._Preferences.get("light_editor"):
            from App.A_Issues import Inspect
            Index = self._Index()
            if not Index:
                Rows.append(("More checks need the project index","Open Code and try again after indexing",self._Open_Code))
            if Index:
                from App.A_Assist import Widget_Issues
                for File,Source in Index._Files.items():
                    for Line,Message,First,Last,Level,Name in Inspect(Index,File)+Widget_Issues(Index,File,self._Document):
                        Column = First-Source._Offsets[Line-1]
                        Rows.append((Message,f"{File}   ·   {Line}:{Column+1}",lambda Key=File,Row=Line,Start=Column,Length=Last-First:self._Jump(Key,Row,Start,Length)))
        if any("import " in Row[0] for Row in Rows):
            Rows.append(("Resolve imports","Choose packages or a Python environment",self._Missing_Imports))
        self._Menu("Problems   /   "+str(len(Rows)), Rows or [("No issues found", "Syntax, named handlers and image paths", None)],"","Report")

    def _Breakpoint(self):
        self._Open_Code()
        Row = self._Code.Get().count("\n",0,self._Code._Editor.GetSelection()[0])+1
        Points = self._Breakpoints.setdefault(self._Active_File, [])
        if Row in Points:
            Points.remove(Row)
        else:
            Points.append(Row)
        self._Rules.pop(self._Active_File+"#"+str(Row),None)
        self._Publish_Debug()
        self._Mark_Editor()
        self._Log(f"{self._Active_File}   ·   Breakpoints {sorted(Points)}")

    def _Debug_Settings(self):
        return dict(points=self._Breakpoints,watch=self._Watch,rules=self._Rules,exceptions=self._Exceptions,
                    functions=getattr(self._History,"_Functions",[]),exception_names=getattr(self._History,"_Exception_Names",[]))

    def _Publish_Debug(self):
        if self._Runner.Running() and getattr(self,"_Debugging",False) and self._Running_Tab==self._Recovery:
            self._Runner.Configure_Preview(self._Debug_Settings(),True)
            if self._Paused and not self._Runner.Suspended():
                self._Runner.Send(json.dumps(dict(settings=self._Debug_Settings())))

    def _Breakpoint_Options(self):
        self._Open_Code()
        File = self._Active_File
        Row = self._Code.Get().count("\n",0,self._Code._Editor.GetSelection()[0])+1
        Key = File+"#"+str(Row)
        from App.A_Forms import Settings
        Rules = self._Rules.get(Key,{})
        def _Save(Draft):
            Values = {Name:Value.strip() for Name,Value in Draft.items()}
            if not Values["hit"].isdecimal() or int(Values["hit"])<1:
                raise ValueError("Enter a positive hit count.")
            Values["hit"] = int(Values["hit"])
            if Values["if"]:
                ast.parse(Values["if"],mode="eval")
            self._Rules[Key] = Values
            Points = self._Breakpoints.setdefault(File,[])
            if Row not in Points:
                Points.append(Row)
            self._Publish_Debug()
            self._Mark_Editor()
        Settings(self,"Breakpoint options",f"{File}   ·   Line {Row}    /    A log message prints instead of pausing.",
                 [("if","Condition",Rules.get("if",""),"Count >= 3"),
                  ("hit","Break from hit",Rules.get("hit",1),"1 or higher"),
                  ("log","Log message",Rules.get("log",""),"Leave blank to pause")],_Save)

    def _Debug_Request(self, **Request):
        if not getattr(self,"_Paused",False) or not self._Runner.Running() or self._Running_Tab!=self._Recovery:
            return self._Log("Pause this project's debug preview first.")
        self._Runner.Send(json.dumps(Request))

    def _Debug_Console(self):
        def _Send(Value):
            Node = ast.parse(Value.strip()).body
            if len(Node)==1 and isinstance(Node[0],ast.Assign) and len(Node[0].targets)==1 and isinstance(Node[0].targets[0],ast.Name):
                self._Debug_Request(set=Node[0].targets[0].id,value=ast.unparse(Node[0].value))
            else:
                self._Debug_Request(inspect=Value.strip())
        self._Ask("Debug console","",_Send,"Inspect a name or index, compare values or assign a literal to a local.","Send")

    def _Run_To_Cursor(self):
        if not self._Code or not getattr(self,"_Paused",False):
            return self._Log("Pause the preview and select an executable line in the editor.")
        Row = self._Code.Get().count("\n",0,self._Code._Editor.GetSelection()[0])+1
        self._Debug_Send(json.dumps(dict(until=[self._Active_File,Row])))

    def _Debug_Filter(self, Field, Title):
        def _Set(Text):
            Entries = [Name.strip() for Name in Text.split(",") if Name.strip()]
            if not all(Name.isidentifier() for Name in Entries):
                raise ValueError("Use comma-separated Python names.")
            setattr(self._History,Field,Entries)
            if Field=="_Exception_Names" and Entries:
                self._Exceptions = True
            self._Publish_Debug()
        self._Ask(Title,", ".join(getattr(self._History,Field,[])),_Set,"Comma-separated names. Leave empty to clear the filter.")

    def _Debug_Note(self):
        if not self._Code:
            return
        Note = None
        Data = getattr(self,"_Pause_Data",{})
        if getattr(self,"_Paused",False) and self._Running_Tab==self._Recovery and Data.get("file")==self._Active_File:
            Changed = Data.get("changed",[])
            # Object addresses take up the space needed for watches and local values.
            Items = [(Key,Value) for Key,Value in Data["values"].items() if Key in self._Watch or not Value.startswith("<")]
            Items.sort(key=lambda Item:(Item[0] not in Changed,Item[0] not in self._Watch))
            Text = "   ".join(("*" if Key in Changed else "")+Key+"="+Value[:36] for Key,Value in Items[:3])
            Note = [Data["line"],Text[:115] or Data.get("reason","Paused")]
        Editor = self._Code._Editor
        if self._Backend=="TK":
            Editor._Debug_Note = Note
            Editor._lines()
        else:
            Editor.extra["debug_note"] = Note
            Editor.dirty()

    def _Debug_Rows(self):
        Data = getattr(self,"_Pause_Data",{})
        if not self._Runner.Running():
            return [("Click a line number in Code to toggle a breakpoint","F9",self._Open_Code)]
        if self._Running_Tab!=self._Recovery:
            return [("Switch to the project running this preview","",None)]
        if self._Runner._Preparing:
            return [("Preparing preview","",None)]
        if self._Runner.Suspended():
            return [("Preview suspended","Resume before debugging",self._Resume_Preview)]
        if not getattr(self,"_Debugging",False):
            return [("Ordinary preview","Attach debugger",self._Attach_Debug)]
        if not getattr(self,"_Paused",False) or not Data:
            return [("Waiting for a breakpoint","",None)]
        Rows = [(Data.get("reason","Paused"),"Debug console",self._Debug_Console)]
        if "pid" in Data:
            Rows.append((Data["thread"],"Paused   ·   PID "+str(Data["pid"]),None))
        for Thread,File,Line,Function in Data.get("thread_stacks",[]):
            Rows.append((Thread+"   ·   "+Function,f"{File}   ·   {Line}",lambda F=File,L=Line:self._Jump(F,L)))
        if Data.get("message"):
            Rows.append((Data["message"],"Inspect",self._Debug_Console))
        for Index,(File,Row,Name) in enumerate(Data.get("stack",[])):
            Rows.append((("> " if Index==Data["frame"] else "  ")+Name,f"{File}   ·   {Row}",lambda Number=Index:self._Debug_Request(frame=Number)))
        for Key,Value in {**Data.get("children",{}),**Data["values"]}.items():
            Rows.append((Key+" = "+Value,"Changed" if Key in Data.get("changed",[]) else "Inspect",lambda Path=Key:self._Debug_Request(inspect=Path)))
        Rows.extend((Name,"Thread snapshot   ·   "+Function+"   ·   "+str(Row),None) for Name,Function,Row in Data.get("threads",[]))
        Rows.extend((str(Key)+" = "+str(Value),"Application",None) for Key,Value in Data["application"].items())
        return Rows

    def _Debug_Controls(self, View, Top):
        Width = View._Canvas_Width
        Running = self._Runner.Running()
        Paused = Running and getattr(self,"_Paused",False) and self._Running_Tab==self._Recovery
        Buttons = []
        if not Running or Paused:
            Buttons.append(("Continue" if Paused else "Start debugging","F5",lambda:self._Debug_Send("continue")))
        if Paused:
            Buttons.extend([("Step over","F10",lambda:self._Debug_Send("next")),
                            ("Step into","F11",lambda:self._Debug_Send("step")),
                            ("Step out","Shift+F11",lambda:self._Debug_Send("out")),
                            ("Run to cursor","",self._Run_To_Cursor)])
        Buttons.append(("Debug controls","",self._Debug_Menu))
        if Width<sum(26+len(Label)*7 for Label,Key,Action in Buttons)+14:
            Buttons = Buttons[:1]+Buttons[-1:] if len(Buttons)>1 and Width>=300 else Buttons[-1:]
        Left = 9
        for Label,Key,Action in Buttons:
            Size = min(22+len(Label)*7,max(1,Width-Left-9))
            Primary = Left==9 and bool(Key)
            View.Button(Left,Top+2,Size,25,Label,Action,Violet if Primary else Tint,White if Primary else Violet,
                        Size=12,Tip=(Label+"   "+Key).rstrip())
            Left += Size+4
        return Top+31

    def _Debug_Send(self, Command):
        if Command!="continue" and not getattr(self,"_Paused",False):
            return self._Log("Stop at a breakpoint before stepping. Press F5 to start debugging.")
        if not self._Runner.Running():
            self._Run(Debug=self._Debug_Settings())
        elif self._Running_Tab!=self._Recovery:
            self._Log("Switch to the project running this preview to continue.")
        elif self._Runner.Suspended():
            self._Resume_Preview()
        elif getattr(self, "_Paused", False):
            self._Runner.Send(Command)
            self._Paused = False
            self._Top.Redraw()
            self._Debug_Note()
            self._Refresh_Tools()
            if Command=="continue":
                self._Show_Output()
            else:
                self._Output.Redraw()
        else:
            self._Log("Waiting for a debug breakpoint. Use Attach debugger for a normal preview.")

    def _Debug_Message(self, Line):
        if Line.startswith("@Gluonix ") and getattr(self, "_Debugging", False):
            try:
                Data = json.loads(Line[9:])
                Name, Number = Data["file"], int(Data["line"])
                self._Debug_Lines = [f"{Name}   ·   {Number}     F5 Continue    F10 Next    F11 Step"]
                self._Debug_Lines += [str(Key)+" = "+str(Value) for Key, Value in {**Data["values"], **Data["application"]}.items()]
                Scope = (Data.get("thread_id"),Name,tuple(Entry[2] for Entry in Data.get("stack",[])),Data.get("frame",0))
                Prior = self._Debug_Values.get(Scope,{})
                Data["changed"] = [Key for Key,Value in Data["values"].items() if Key in Prior and Prior[Key]!=Value]
                if len(self._Debug_Values)>60:
                    self._Debug_Values.clear()
                self._Debug_Values[Scope] = Data["values"]
                self._Pause_Data = Data
                self._Paused = True
                self._Top.Redraw()
                self._Refresh_Tools()
                if self._Running_Tab == self._Recovery and Name in Project_Sources(self._Document):
                    self._Jump(Name, Number)
                    self._Panel_Tab("Debug")
                    self._Debug_Note()
                else:
                    self._Log("Debug preview paused. Switch to the running project to inspect it.")
                return
            except (ValueError, KeyError, TypeError):
                pass
        self._Log(Line)

    def _Debug_Preferences(self, Section=None):
        from App.A_Forms import Settings
        def _Save(Draft):
            if "target" in Draft:
                self._Change_Target("TK" if Draft["target"]=="Native" else "WB")
                self._Store_Preview_Target()
            self._Exceptions = Draft["exceptions"]
            self._Live = Draft["live"]
            self._Watch = [Word.strip() for Word in Draft["watch"].split(",") if Word.strip()][:40]
            self._Publish_Debug()
        Extra = ("Run configurations",self._Profiles) if self._Path else ("Save project",self._Save)
        Rows = [("target","Play preview as",self._Target_Label(),("Native","Web app"))] if Section else []
        Summary = "Play uses this choice for this project on this computer. Export settings stay unchanged." if Section else "Watch up to 40 names or indexes. Separate them with commas."
        Settings(self,"Debug settings",Summary,
                 Rows+[("watch","Watch expressions",", ".join(self._Watch),"Count, Items[0]"),
                  ("exceptions","Break on exceptions",self._Exceptions,None),
                  ("live","Restart preview on save",self._Live,None)],_Save,Extra=Extra if Section else None,Section=Section)

    def _Debug_Menu(self):
        Rows = [("Start or continue", "F5", lambda: self._Debug_Send("continue")),
                ("Step over", "F10", lambda: self._Debug_Send("next")),
                ("Step into", "F11", lambda: self._Debug_Send("step")),
                ("Step out","Shift+F11",lambda:self._Debug_Send("out")),
                ("Run to cursor","While paused",self._Run_To_Cursor),
                ("Function breakpoints","Python names",lambda:self._Debug_Filter("_Functions","Function breakpoints")),
                ("Exception filter","Python names",lambda:self._Debug_Filter("_Exception_Names","Exception names")),
                ("Debug console","Inspect or edit locals",self._Debug_Console),
                ("Debug panel","Frames and variables",lambda:self._Panel_Tab("Debug")),
                ("Breakpoint options","Condition, hit count, logpoint",self._Breakpoint_Options),
                ("Toggle breakpoint", "F9", self._Breakpoint),
                ("Debug settings","Exceptions, watches and restart on save",self._Debug_Preferences)]
        Controls = Rows[:5]
        Settings_Rows = Rows[5:]
        Rows = self._Debug_Rows()
        Rows += [(File, f"Breakpoint   ·   {Line}", lambda F=File,L=Line: self._Jump(F,L))
                 for File, Lines in self._Breakpoints.items() for Line in sorted(Lines)]
        self._Menu("Debug preview",Controls,"","Cards",None,[("Execution",Controls),("Settings",Settings_Rows),("Session",Rows)])
