"""Named, private launch settings and independently stoppable previews."""
from copy import deepcopy
import csv
from io import StringIO
from pathlib import Path
from Lib.L_Preview import Preview

def Require_Profile(Data):
    if not isinstance(Data,dict) or set(Data)-{"backend","python","directory","arguments","variables","save"}:
        raise ValueError("Use backend, python, directory, arguments, variables and save.")
    if Data.get("backend") not in ("TK","WB"):
        raise ValueError("Choose TK or WB.")
    for Name in ("arguments","variables"):
        Items = Data.get(Name,[])
        if not isinstance(Items,list) or not all(isinstance(Item,str) and "\0" not in Item for Item in Items):
            raise ValueError("Use an array of strings for "+Name+".")
    if any(not Key.isidentifier() for Key in Data.get("variables",[])):
        raise ValueError("Specify environment names only. Values are entered for this session.")
    if type(Data.get("save",False)) is not bool:
        raise ValueError("Save must be true or false.")
    for Name in ("python","directory"):
        Value = Data.get(Name)
        if Name in Data and (not isinstance(Value,str) or "\0" in Value):
            raise ValueError("Use a string path for "+Name+".")
        if Value and (not Path(Value).is_absolute() or not (Path(Value).is_file() if Name=="python" else Path(Value).is_dir())):
            raise ValueError("Choose an existing absolute path for "+Name+".")
    return Data

class Profiles:
    def _Profiles(self):
        Key = str(self._Directory())
        Profiles_Data = self._Preferences.setdefault("launch_profiles",{}).setdefault(Key,{})
        def _Edit(Name=""):
            from App.A_Forms import Settings
            Initial = Profiles_Data.get(Name,{})
            def _Arguments():
                Stream = StringIO()
                csv.writer(Stream).writerow(Initial.get("arguments",[]))
                return Stream.getvalue().removesuffix("\r\n")
            def _Accept(Draft):
                if str(self._Directory())!=Key:
                    raise ValueError("The active project changed.")
                Label = Name or Draft.pop("name").strip()
                if not Label or len(Label)>70:
                    raise ValueError("Choose a profile name of up to 70 characters.")
                if not Name and Label in Profiles_Data:
                    raise ValueError("That profile exists. Open it to edit its settings.")
                Draft["arguments"] = next(csv.reader([Draft["arguments"]],strict=True))
                Draft["variables"] = [Item.strip() for Item in Draft["variables"].split(",") if Item.strip()]
                Profiles_Data[Label] = Require_Profile(Draft)
                self._Remember_Workspace()
                self._Profiles()
            Rows = [] if Name else [("name","Profile name","","My preview")]
            Rows += [("backend","Backend",Initial.get("backend",self._Target),("TK","WB")),
                     ("python","Python executable",Initial.get("python",""),"Leave blank for the selected interpreter"),
                     ("directory","Working directory",Initial.get("directory",""),"Leave blank for the project default"),
                     ("arguments","Arguments",_Arguments(),'Comma-separated, e.g. --name,"Jones, Sam"'),
                     ("variables","Environment names",", ".join(Initial.get("variables",[])),"API_URL, LOG_LEVEL"),
                     ("save","Save the project before running",Initial.get("save",False),None)]
            Settings(self,"Edit profile   /   "+Name if Name else "New run configuration",
                     "Use absolute paths. Separate arguments and names with commas. Never save secrets in arguments.",
                     Rows,_Accept,"Save profile",Back=self._Profiles)
        def _Select(Name):
            Data = Profiles_Data[Name]
            def _Start(Debug=False, Separate=False):
                if str(self._Directory())!=Key:
                    raise ValueError("The active project changed.")
                self._Require_Tool_Host()
                if not self._Apply():
                    return
                Options = Require_Profile(deepcopy(Data))
                Options["environment"] = {}
                def _Variable(Index):
                    if Index==len(Options.get("variables",[])):
                        return _Launch(Options,Debug,Separate)
                    Var = Options["variables"][Index]
                    def _Set(Value):
                        if "\0" in Value:
                            raise ValueError("Invalid variable value.")
                        if Value:
                            Options["environment"][Var] = Value
                        _Variable(Index+1)
                    self._Ask(Var,"",_Set,"Session value. Leave blank to inherit. Input is visible, avoid secrets.","Next")
                _Variable(0)
            def _Launch(Options,Debug,Separate):
                if str(self._Directory())!=Key:
                    raise ValueError("The active project changed.")
                if Options.get("save") and not self._Save():
                    return
                if Separate:
                    if (self._Document.get("migration") or self._Document.get("options",{}).get("imported_templates")) and self._Recovery not in self._Trusted:
                        return self._Log("Run and confirm this imported project before opening additional instances.")
                    return self._Extra_Preview(Name,Options)
                if self._Runner.Running():
                    return self._Log("Stop the primary preview or choose Run another instance.")
                self._Run(self._Debug_Settings() if Debug else None,Options)
            def _Remove():
                Profiles_Data.pop(Name,None)
                self._Remember_Workspace()
            self._Menu(Name,[("Run",Data["backend"],_Start),("Debug",Data["backend"],lambda:_Start(True)),
                ("Run another instance","Independent output and stop",lambda:_Start(Separate=True)),
                ("Edit","Arguments, paths, host environment names",lambda:_Edit(Name)),("Remove profile","Private settings",lambda:self._Menu("Remove profile?",[("Remove profile",Name,_Remove)],"","Review"))],"","Cards")
        Rows = [("New profile","Run or debug",_Edit),("Running previews","Separate sessions",self._Preview_Sessions)]
        Rows.extend((Name,Item["backend"],lambda Label=Name:_Select(Label)) for Name,Item in Profiles_Data.items())
        self._Menu("Run configurations",Rows,"","Cards")

    def _Extra_Preview(self, Name, Options):
        Runner = Preview(self._Runner._Browser)
        Runner._Owner_Tab = self._Recovery
        Session = (Name,Runner,[])
        if sum(Item[1].Running() for Item in self._Extras)>=6:
            return self._Log("Stop an additional preview before launching another.")
        self._Extras.append(Session)
        Runner.Prepare(deepcopy(self._Document),self._Path,self._Folder,Options["backend"],Interpreter=Options.get("python") or self._Interpreter(),Options=Options)
        Task = self._Activities.Start("Preview   "+Name,"Starting",True,Runner.Stop)
        def _Poll():
            if getattr(Runner,"_Adopted",False):
                Task.Finish()
                return
            for Message in Runner.Drain():
                Session[2].append(Message)
                if Message.startswith(("Traceback (","Preview error")):
                    Task.Finish("Preview failed. See "+Name+" output.")
                    self._Log(Name+"   ·   Preview failed. See additional previews for details.")
                if Message.startswith("Application ready"):
                    Task.Finish()
            del Session[2][:-500]
            if Runner.Running():
                return self._Root.After(160,_Poll)
            Task.Finish(Runner._Preparation_Error or "Stopped before startup")
            Runner.Dispose()
            self._Extras = [Item for Item in self._Extras if Item[1].Running() or Item in self._Extras[-8:]]
        self._Root.After(100,_Poll)

    def _Adopt_Preview(self, Runner):
        if Runner._Owner_Tab!=self._Recovery or Runner._Preparing or not Runner.Running():
            raise ValueError("Choose a running preview from this project.")
        if self._Runner.Running():
            raise ValueError("Stop the main preview before attaching to another.")
        self._Runner.Dispose()
        Runner._Adopted = True
        self._Extras = [Item for Item in self._Extras if Item[1] is not Runner]
        self._Runner,self._Running_Tab = Runner,self._Recovery
        self._Debugging,self._Monitoring,self._Monitor_Data = False,False,{}
        self._Attach_Debug()
        self._Top.Redraw()
        self._Poll(Runner._Process)

    def _Preview_Sessions(self):
        Rows = []
        for Name,Runner,Lines in self._Extras:
            if Runner.Running():
                Rows.append(("Attach   "+Name,"Use as the main debug preview",lambda R=Runner:self._Adopt_Preview(R)))
                Rows.append(("Stop   "+Name,"Separate preview",Runner.Stop))
            Rows.append((Name+"   ·   Output",str(len(Lines))+" lines",lambda Title=Name,Log=Lines:self._Menu(Title,[(Line,"",None) for Line in Log] or [("No output yet","",None)])))
        self._Menu("Additional previews",Rows or [("No additional previews","Run configurations",self._Profiles)],"","Cards")
