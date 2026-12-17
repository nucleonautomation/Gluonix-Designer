"""Explicit local transfer, reusable frame templates and inert snippet files."""

import ast
import re
import secrets
import time
from Lib.L_Project import Read_Project, Save_Project, Project_Filename, Create_Project, Require_Identifier
from Lib.L_Transfer import Transfer

def Read_Snippets(File):
    Values = ast.literal_eval(File.read_text(encoding="utf-8-sig"))
    if not isinstance(Values, dict) or not all(isinstance(Key,str) and isinstance(Value,str) for Key, Value in Values.items()):
        raise ValueError("Expected a dictionary of snippet names and Python strings.")
    return Values

class Sharing_Mixin:
    def _Share_Window(self):
        if not self._Selected or not self._Copy():
            raise ValueError("Select a widget or frame to share.")
        Key = secrets.token_hex(8)
        Folder = self._Settings.parent/"Transfers"/Key
        Folder.mkdir(parents=True)
        Document = Create_Project()
        Document, Index, Selected, Message = Transfer(self._Copied_Document,self._Copied_Page,self._Selected,
            self._Copied_Folder,Document,0,Folder)
        Save_Project(Document,Folder/"Selection.gluonix")
        if Message:
            self._Log(Message)
        self._Ask("Copy to another window", Key, lambda Value: None, "Copy this key into Paste from another window in the same workspace within 15 minutes.", "Done")

    def _Receive_Window(self):
        def _Paste(Key):
            if not re.fullmatch("[a-f0-9]{16}",Key):
                raise ValueError("Enter the 16 characters shown in the other window.")
            File = self._Settings.parent/"Transfers"/Key/"Selection.gluonix"
            if not File.is_file() or time.time()-File.stat().st_mtime>900:
                raise ValueError("Transfer expired or unavailable in this workspace.")
            Document = Read_Project(File)
            self._Paste_Library(Document,File.parent)
        self._Ask("Paste from another window", "", _Paste, "Only accept keys from a project you trust.", "Paste")

    def _Paste_Library(self, Document, Folder):
        if not self._Apply():
            return
        Keys = [Item["id"] for Item in Document["screens"][0]["nodes"]]
        Owner = self._Node["id"] if self._Node.get("kind") == "Frame" else ""
        Result = Transfer(Document,0,Keys,Folder,self._Document,self._Screen_Index,
                          self._Path.parent if self._Path else self._Folder,Parent=Owner)
        self._Commit_Transfer(self._Project_Index,Result)

    def _Frame_Library(self):
        Folder = self._Folder/"Library"
        def _Save(Name):
            Require_Identifier(Name)
            Project_Filename(Name)
            if self._Node.get("kind") != "Frame" or not self._Apply():
                raise ValueError("Select a frame to save.")
            Destination = Folder/Name
            Destination.mkdir(parents=True,exist_ok=False)
            Copy = Create_Project()
            Copy["title"] = Name
            Document, Index, Selected, Message = Transfer(self._Document,self._Screen_Index,[self._Node["id"]],
                self._Path.parent if self._Path else self._Folder,Copy,0,Destination)
            self._Write_Library(Document,Destination)
            self._Log("Saved frame library item "+Name+". Review any external handler dependencies.")
        Rows = [("Save selected frame", "New reusable Python folder",
                 lambda: self._Ask("Save to frame library",self._Node["name"],_Save,"Saved inside Library in this workspace."))]
        Rows += [(File.parent.name,"Insert independent copy",lambda F=File: self._Paste_Library(Read_Project(F),F.parent))
                 for File in sorted(Folder.glob("*/Main.py"))]
        self._Menu("Frame library",Rows,"Choose a saved frame to insert an independent copy.","Cards")

    def _Write_Library(self, Document, Destination):
        from Lib.L_Source import _Sources
        for Name, Text in _Sources(Document).items():
            File = Destination/Name
            File.parent.mkdir(parents=True, exist_ok=True)
            with File.open("x",encoding="utf-8",newline="\n") as Stream:
                Stream.write(Text)
        if Read_Project(Destination/"Main.py") != Document:
            raise ValueError("Could not verify the library item.")

    def _Snippets(self):
        Items = {"One-shot timer":"Root.Timer(1000, lambda: print('Ready'))",
                 "Run a background task":"Root.Task(lambda: 6 * 7, lambda Result: print(Result))",
                 "Application shortcut":"Root.Shortcut('ctrl+k', lambda Root: print(Root.Active))",
                 "Inspect running app":"print(Root.Inspect())",
                 "Show a screen":"Root.Show('Main')"}
        def _Insert(Text):
            self._Open_Code()
            Editor = self._Code._Editor
            Start, End = Editor.GetSelection()
            Prefix = self._Code.Get()[:Start].split("\n")[-1]
            Indent = Prefix[:len(Prefix)-len(Prefix.lstrip())]
            Editor.Replace(Start,End,Text.replace("\n","\n"+Indent))
            Editor.SetFocus()
        for File in sorted((self._Folder/"Snippets").glob("*.py")):
            try:
                Items.update(Read_Snippets(File))
            except (ValueError,SyntaxError,OSError) as Error:
                self._Log(File.name+"   "+str(Error))
        self._Menu("Insert snippet", [(Name,Text,lambda V=Text: _Insert(V)) for Name,Text in Items.items()])
