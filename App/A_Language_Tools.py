"""Python intelligence for the primary editor and linked views."""
import ast
import os
import re
from threading import Thread
from time import monotonic
from urllib.parse import unquote
from App.A_Language import Language
from Lib.L_Project import Require_Identifier

def _Same(Left, Right):
    return unquote(Left).casefold()==unquote(Right).casefold()

class Language_Tools:
    def _Language_Commands(self):
        Status = "Off   ·   Turn on"
        if self._Language_Enabled():
            Service = getattr(self,"_Language_Service",None)
            Status = "On   ·   Starts with Code"
            if Service and Service._Source is not None:
                Status = "On   ·   Running"
            elif getattr(self,"_Language_Retry",0):
                Status = "On   ·   Built-in fallback"
            elif Service:
                Status = "On   ·   Starting"
        return [("Python language server",Status,self._Toggle_Language),
                ("Python documentation","Type and docstring",lambda:self._Language_Action("hover")),
                ("Python signature","Parameters at cursor",lambda:self._Language_Action("signatureHelp")),
                ("Python references","Resolved by Python language server",lambda:self._Language_Action("references")),
                ("Python definition","Resolved by Python language server",lambda:self._Language_Action("definition")),
                ("Python semantic rename","Review across files",self._Semantic_Rename),
                ("Python auto imports","Review suggested import and completion",lambda:self._Language_Action("completion"))]

    def _Language_Enabled(self):
        return self._Preferences.get("python_language_server",True) is not False

    def _Refresh_Language(self, Sources, Templates, File):
        if not self._Language_Enabled() or getattr(self,"_Language_Retry",0):
            return
        if self._Preferences.get("light_editor") or len(Sources[File])>1000000:
            return
        Service = self._Start_Language()
        self._Language_Load = Service.Request("refresh",Sources,Templates,File,0)

    def _Disconnect_Language(self):
        Service = getattr(self,"_Language_Service",None)
        self._Language_Service = self._Language_Load = self._Last_Diagnostics = None
        if Service:
            Thread(target=Service.Close,daemon=True,name="Closing language server").start()
        self._History._Semantic = None,[]
        self._Output.Redraw()
        self._Refresh_Tools()

    def _Language_Diagnostics(self):
        Service = getattr(self,"_Language_Service",None)
        Retry = getattr(self,"_Language_Retry",0)
        if Retry and monotonic()>=Retry and self._Code:
            self._Language_Retry = 0
            return self._Refresh_Language(*self._Snapshot(),self._Active_File)
        if not Service:
            return
        Load = getattr(self,"_Language_Load",None)
        if Load and not Load.done():
            return
        Error = Load.exception() if Load and not Load.cancelled() else None
        if Error or Service._Process and Service._Process.poll() is not None:
            self._Disconnect_Language()
            Failures = self._Language_Failures = getattr(self,"_Language_Failures",0)+1
            self._Language_Retry = float("inf") if isinstance(Error,FileNotFoundError) or Failures>2 else monotonic()+2**Failures
            self._Log(str(Error) if Error else "Python language server stopped. Built-in suggestions remain available.")
            return
        if Load:
            self._Language_Load = None
            self._Language_Failures = 0
        Reply = Service._Diagnostics
        if not Reply or Reply is getattr(self,"_Last_Diagnostics",None) or not self._Code:
            return
        (Version,Document,Sources,Templates),Issues = Reply
        if (Sources,Templates)!=self._Snapshot() or Service._Version!=Version:
            return
        self._Last_Diagnostics = Reply
        from App.A_Workbench import _Locations
        from bisect import bisect_right
        Boundaries = []
        First = 0
        for Name,Text in Sources.items():
            if Name in Document._Parts:
                Boundaries.append((First,Name))
                First += Text.count("\n")+1
        Starts = [Item[0] for Item in Boundaries]
        Rows = []
        for Issue in Issues:
            At = Issue["range"]["start"]["line"]
            Start,Name = Boundaries[bisect_right(Starts,At)-1]
            Rows.append((Issue["message"],Name,At-Start+1))
        self._History._Semantic = Sources,_Locations(self,Rows)[:]
        if self._Console_Tab=="Problems":
            self._Output.Redraw()
        self._Refresh_Tools()

    def _Toggle_Language(self):
        Enabled = not self._Language_Enabled()
        self._Preferences["python_language_server"] = Enabled
        self._Remember_Workspace()
        self._Language_Retry = self._Language_Failures = 0
        if not Enabled:
            self._Disconnect_Language()
            return self._Log("Python language server disabled. Built-in suggestions remain available.")
        if self._Code:
            self._Refresh_Language(*self._Snapshot(),self._Active_File)
        self._Log("Python language server enabled for Code.")

    def _Start_Language(self):
        if not self._Language_Enabled():
            raise ValueError("Enable Python language server in Studio first.")
        if not getattr(self,"_Language_Service",None):
            self._Language_Retry = 0
            Allow_Path = self._Backend=="TK" or os.environ.get("GLUONIX_ALLOW_TERMINAL")=="1"
            self._Language_Service = Language(Allow_Path=Allow_Path)
        return self._Language_Service

    def _Semantic_Rename(self):
        self._Open_Code()
        Old = self._Word()
        def _Rename(New):
            Require_Identifier(New)
            if not Old or New==Old:
                return
            Sources,Templates = self._Snapshot()
            if any(re.search(r"\b"+re.escape(New)+r"\b",Text) for Text in Sources.values()):
                raise ValueError("Choose a name that is not already used in this project.")
            self._Language_Action("rename",dict(newName=New),Old)
        self._Ask("Semantic rename",Old,_Rename,"Review changes before applying. Check dynamic references separately.")

    def _Language_Action(self, Method, Extra=None, Old=None):
        self._Open_Code()
        Service = self._Start_Language()
        File = self._Active_File
        Sources,Templates = self._Snapshot()
        Cursor = self._Code._Editor.GetSelection()[0]
        History = self._History
        if Method=="references":
            Extra = dict(context=dict(includeDeclaration=True))
        Job = Service.Request(Method,Sources,Templates,File,Cursor,Extra)
        Task = self._Activities.Start("Python language server",Method)
        def _Jump(Name,At):
            Text = Sources[Name]
            return self._Jump(Name,Text.count("\n",0,At)+1,At-Text.rfind("\n",0,At)-1)
        def _Finish(Answer,Unit,Uri):
            if not Answer:
                return self._Log("Python language server ready. No "+Method+" at this location.")
            if Method=="rename":
                Documents = Answer.get("documentChanges",[])
                Documents += [dict(textDocument={"uri":Key},edits=Items) for Key,Items in Answer.get("changes",{}).items()]
                if not Documents or any(not _Same(Item.get("textDocument",{}).get("uri",""),Uri) for Item in Documents):
                    raise ValueError("Rename would affect another document. No changes applied.")
                Edits = [Edit for Item in Documents for Edit in Item["edits"]]
                Changes = Unit.Apply(Sources,Edits)
                Rename = None
                for Name in Changes:
                    if any(isinstance(Node,(ast.FunctionDef,ast.AsyncFunctionDef)) and Node.name==Old for Node in ast.parse(Sources[Name]).body) and any(isinstance(Node,(ast.FunctionDef,ast.AsyncFunctionDef)) and Node.name==Extra["newName"] for Node in ast.parse(Changes[Name]).body):
                        Rename = Old,Extra["newName"]
                return self._Review_Changes("Review semantic rename",Changes,Rename)
            Rows = []
            if Method=="completion":
                for Item in Answer.get("items",[]) if isinstance(Answer,dict) else Answer:
                    if Item.get("additionalTextEdits") and "textEdit" in Item:
                        Edits = [Item["textEdit"],*Item["additionalTextEdits"]]
                        Rows.append((Item["label"],Item.get("detail","Import"),lambda Changes=Edits:self._Review_Changes("Auto import",Unit.Apply(Sources,Changes)) if self._Snapshot()[0]==Sources else self._Log("Code changed. Request a fresh completion.")))
            elif Method in ("definition","references"):
                for Entry in Answer if isinstance(Answer,list) else [Answer]:
                    if _Same(Entry.get("uri",""),Uri):
                        Name,At = Unit.Locate(Entry["range"]["start"])
                        Line = Sources[Name].count("\n",0,At)+1
                        Rows.append((Name,"Line "+str(Line),lambda Key=Name,Point=At:_Jump(Key,Point)))
            else:
                Value = Answer.get("contents",{})
                Content = Value.get("value","") if isinstance(Value,dict) else str(Value)
                if Method=="signatureHelp":
                    Content = "\n".join(Item["label"] for Item in Answer["signatures"])
                Rows.extend((Line,File,None) for Line in Content.splitlines() if Line)
                self._Log(Content)
            self._Menu("Python   /   "+Method,Rows or [("No project results",File,None)])
        def _Poll():
            if not Job.done():
                return self._Root.After(40,_Poll)
            if Job.cancelled() or Service is not self._Language_Service or self._History is not History or self._Snapshot()!=(Sources,Templates) or self._Active_File!=File or not self._Code or self._Code._Editor.GetSelection()[0]!=Cursor:
                return Task.Finish(Cancelled=True)
            try:
                _Finish(*Job.result())
                Task.Finish()
            except Exception as Error:
                Task.Finish(Error)
                self._Log(str(Error))
        self._Root.After(30,_Poll)
