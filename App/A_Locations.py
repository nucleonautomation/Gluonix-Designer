"""Explicit project, export and package destinations."""

import os
import shutil
import tempfile
from pathlib import Path
from App.A_Panel import Panel, Create_Entry, Ink, Muted, Pale, Violet, White, Stroke
from Lib.L_Preview import Temporary_Root
from Lib.L_Project import Project_Filename

class Locations_Mixin:
    def _Require_Destination(self, Folder, Name, Package=False):
        if not str(Folder).strip():
            raise ValueError("Choose a location.")
        Base = Path(str(Folder).strip()).expanduser()
        Base = (Base if Base.is_absolute() else self._Folder/Base).resolve()
        if self._Backend=="WB" and not Base.is_relative_to(self._Folder.resolve()):
            raise ValueError("Choose a folder inside the web workspace or download a copy.")
        if Package:
            Name = Name.strip().removesuffix(".gxt")
            if not Name or Path(Name).name!=Name or Name in (".","..") or any(Char in Name for Char in '<>:"/\\|?*'):
                raise ValueError("Choose a package filename.")
            Name += ".gxt"
        else:
            Name = Path(Project_Filename(Name)).stem
        Target = Base/Name
        if Target.exists() or Target.is_symlink():
            raise FileExistsError("Destination already exists. Choose a new name or location.")
        return Target

    def _Location(self, Title, Action, Default, Key, Submit, Package=False):
        self._Close_Dialog()
        Base = self._Preferences.get(Key,str(self._Folder/("Exports" if Key=="export_folder" else "Template_Exports" if Package else "")))
        Error = ""
        Export = Key == "export_folder"
        Include_Runtime = True
        Targets = ()
        Busy = False
        def _Choose(Platforms):
            nonlocal Targets
            if not Busy:
                Targets = Platforms
                View.Redraw()
        def _Runtime(Value):
            nonlocal Include_Runtime
            if not Busy:
                Include_Runtime = Value
                View.Redraw()
        def _Browse():
            Location = self._Root.Folder()
            if Location:
                Folder.Set(Location)
                View.Redraw()
        def _Finish(Target, Problem):
            nonlocal Busy, Error
            Busy = False
            if Problem:
                Error = str(Problem)
                self._Log(Error)
                if self._Dialog is View:
                    View.Redraw()
                return
            self._Preferences[Key] = str(Target.parent)
            self._Remember_Workspace()
            if self._Dialog is View:
                self._Close_Dialog()
        def _Accept():
            nonlocal Busy, Error
            if Busy:
                return
            try:
                Target = self._Require_Destination(Folder.Get(),Name.Get(),Package)
                Target.parent.mkdir(parents=True,exist_ok=True)
                with tempfile.TemporaryFile(dir=Target.parent):
                    pass
                if Export:
                    Busy, Error = True, ""
                    View.Redraw()
                    Submit(Target, Include_Runtime, Targets, lambda Problem:_Finish(Target, Problem))
                else:
                    Submit(Target)
                    _Finish(Target, None)
            except Exception as Problem:
                _Finish(None, Problem)
        def _Draw(Panel_View):
            Panel_View.Draw_Box(0,0,590,315,White,8,Stroke)
            Panel_View.Text(22,28,Title,Ink,17,True)
            Panel_View.Text(22,61,"Package filename" if Package else "Name",Muted,12)
            Panel_View.Text(22,126,"Location" if self._Backend=="TK" else "Location on the Designer host (inside the web workspace)",Muted,12)
            if self._Backend=="TK":
                Panel_View.Button(476,143,92,33,"Browse",_Browse,Pale,Violet,True)
            Panel_View.Text(22,199,str(Path(Folder.Get().strip())/Name.Get().strip()),Ink,12,Limit=546)
            Panel_View.Text(22,230,Error,"#B33342",12,Limit=546)
            Panel_View.Button(22,260,90,34,"Cancel",self._Close_Dialog,Pale)
            Panel_View.Button(389,260,179,34,Action,_Accept,Violet,White,True)
        def _Export_View(Panel_View):
            Panel_View.Text(24,78,"Project name",Ink,13,True)
            Panel_View.Text(24,145,"Destination" if self._Backend=="TK" else "Destination inside the web workspace",Ink,13,True)
            if self._Backend=="TK":
                Panel_View.Button(608,161,108,34,"Browse",_Browse if not Busy else None,Pale,Violet,True)
            Runtime_Choice(Panel_View,24,221,692,Include_Runtime,_Runtime)
            Panel_View.Text(24,332,"Offline Mesa",Ink,13,True)
            Choices = {"None":(),"Windows":("Windows",),"Linux":("Linux",),"Both":("Windows","Linux")}
            Current = next(Key for Key,Items in Choices.items() if Items==Targets)
            Options(Panel_View,171,315,545,tuple(Choices),Current,lambda Key:_Choose(Choices[Key]))
            Size = {"None":0,"Windows":67,"Linux":59,"Both":126}[Current]
            Note = f"Download or reuse {Size} MB for native 3D on x64 computers." if Size else "Optional software rendering for native 3D on x64 computers."
            Panel_View.Text(24,370,Note,Muted,12)
            Status = "Preparing and verifying export…" if Busy else str(Path(Folder.Get().strip())/Name.Get().strip())
            Panel_View.Text(24,406,Error or Status,"#B33342" if Error else Ink,12,Limit=688)
            Panel_View.Button(24,451,102,34,"Hide" if Busy else "Cancel",self._Close_Dialog,Pale)
            Panel_View.Button(502,451,214,34,"Exporting…" if Busy else Action,None if Busy else _Accept,Violet,White,True,Icon="Export")
        if Export:
            from App.A_Delivery import Sheet, Options, Runtime_Choice
            View = Sheet(self,Title,740,499,_Export_View)
            Name = self._Prompt_Entry = Create_Entry(View,24,94,692,34,Default,"Project name")
            Folder = self._Location_Entry = Create_Entry(View,24,161,572 if self._Backend=="TK" else 692,34,Base,"Export folder")
        else:
            View = self._Dialog = Panel(self._Host,(self._Width-590)//2,(self._Height-315)//2,590,315,_Draw)
            Name = self._Prompt_Entry = Create_Entry(View,22,76,546,33,Default,"Project name")
            Folder = self._Location_Entry = Create_Entry(View,22,143,444 if self._Backend=="TK" else 546,33,Base)
        self._Submit_Location = _Accept
        for Field in (Name,Folder):
            Field.Bind(On_Change=lambda Event:View.Redraw())
        Name.Focus()
        Name._Input.SetSelection(0,-1)

    def _Folder_Actions(self):
        def _Open(Folder):
            if not Folder.is_dir():
                raise ValueError("Folder is no longer available.")
            if self._Backend=="TK" and hasattr(os,"startfile"):
                os.startfile(str(Folder))
            else:
                import webbrowser
                webbrowser.open(Folder.as_uri())
        Rows = []
        if self._Path:
            Folder = self._Path.parent
            if self._Backend=="TK":
                Rows.append(("Open project folder",str(Folder),lambda:_Open(Folder)))
            else:
                Rows.append(("Download project","ZIP of saved project files",self._Download_Project))
        Export = getattr(self,"_Last_Export",None)
        if Export and self._Backend=="TK":
            Rows.append(("Open export folder",str(Export),lambda:_Open(Export)))
        return Rows

    def _Download_Project(self):
        from Lib.L_Project import Save_Project
        if not self._Apply():
            return
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            Target = Path(Folder)/"Source"
            Save_Project(self._Document,Target/"Main.py",Resources=self._Path.parent if self._Path else self._Folder)
            self._Download_Folder(Target,self._Document["title"])

    def _Download_Folder(self, Target, Name):
        with tempfile.TemporaryDirectory(dir=Temporary_Root) as Folder:
            File = shutil.make_archive(str(Path(Folder)/"Bundle"),"zip",Target)
            self._Root.Download(File,Name+".zip")
