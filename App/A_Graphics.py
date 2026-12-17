"""Graphics preferences and optional native Scene support on the Designer host."""

import os
from App.A_Panel import Panel, Ink, Muted, Pale, Violet, White, Stroke
from UI import X_Mesa as Mesa

class Graphics_Mixin:
    def _Check_Graphics(self):
        Target = Mesa.Host()
        Mode, Skip = Mesa.Preferences()
        if not Target or Skip or Mode == "Hardware":
            return
        def _Checked(Choice, Error):
            if Error:
                self._Log(Error)
            elif Mesa.Offer(Choice):
                self._Log("Native 3D · "+Choice[2]+" · See Studio > Graphics manager.")
                if not self._Dialog:
                    self._Graphics_Offer(Target)
        Mesa.Background(self._Root, Mesa.Resolve, _Checked)

    def _Graphics_Offer(self, Target):
        def _Skip():
            Mesa.Configure(Mesa.Preferences()[0], True)
            self._Close_Dialog()
        def _Draw(View):
            View.Draw_Box(0,0,558,203,White,8,Stroke)
            View.Text(22,30,"Enable native 3D with Mesa?",Ink,17,True)
            View.Text(22,68,"OpenGL 3.3 is unavailable. Other controls and Web App still work.",Ink,13)
            View.Text(22,95,f"{Target} x64   ·   {Mesa.Sizes[Target]}   ·   Saved in your Gluonix graphics cache",Muted,12)
            View.Text(22,119,"You can change this later in Studio > Graphics manager.",Muted,12)
            View.Button(22,149,143,34,"Don't ask again",lambda:self._Guard(_Skip),Pale)
            View.Button(262,149,87,34,"Later",self._Close_Dialog,Pale)
            View.Button(361,149,175,34,"Download Mesa",lambda:self._Graphics_Manager(Target),Violet,White,True)
        self._Dialog = Panel(self._Host,(self._Width-558)//2,(self._Height-203)//2,558,203,_Draw)
        self._Dialog.Navigation(self._Close_Dialog)

    def _Graphics_Manager(self, Download=None):
        self._Close_Dialog()
        Host = Mesa.Host()
        Status = "Choose Check to test OpenGL on the Designer host."
        Busy = False
        Removing = None
        def _Save(Mode=None):
            nonlocal Status
            Current, Skip = Mesa.Preferences()
            Mesa.Configure(Mode or Current, Skip if Mode else not Skip)
            Status = "Saved for the next native launch. Web App uses WebGL 2."
            View.Redraw()
        def _Remove(Target):
            nonlocal Removing, Status
            if Removing != Target:
                Removing = Target
                Status = f"Remove the cached {Target} pack? Exports keep their own copies."
            else:
                Mesa.Remove(Target)
                Status = Target+" pack removed."
                Removing = None
            View.Redraw()
        def _Run(Target=None):
            nonlocal Status, Busy, Removing
            if Busy:
                return
            Removing = None
            Busy = True
            Status = "Checking OpenGL…" if not Target else f"Downloading and verifying Mesa for {Target}…"
            View.Redraw()
            Task = self._Activities.Start("Graphics",Status)
            def _Work():
                if Target:
                    Mesa.Install(Target, Refresh=True)
                    if Target != Host:
                        return Target+" pack verified and ready for export."
                Folder, Driver, Problem = Mesa.Resolve(Mode="Software" if Target else None)
                if Problem:
                    raise RuntimeError(Problem)
                return ("Mesa" if Folder else "System")+" · OpenGL "+Driver
            def _Done(Result, Error):
                nonlocal Status, Busy
                Task.Finish(Error)
                Status = Error or Result
                Busy = False
                self._Log("Graphics · "+Status)
                if self._Dialog is View:
                    View.Redraw()
            Mesa.Background(self._Root, _Work, _Done)
        def _Draw(Panel_View):
            Mode, Skip = Mesa.Preferences()
            Panel_View.Draw_Box(0,0,634,409,White,8,Stroke)
            Panel_View.Text(22,31,"Graphics manager",Ink,18,True)
            Panel_View.Text(22,63,"Native Scene   /   "+(Host+" x64" if Host else "No matching host pack")+"   ·   Applies to new native processes",Muted,12)
            for Index, Name in enumerate(Mesa.Modes):
                Selected = Mode == Name
                Panel_View.Button(22+Index*149,83,140,34,Name,None if Busy else lambda M=Name:self._Guard(lambda:_Save(M)),
                                  Violet if Selected else Pale, White if Selected else Ink,True)
            Panel_View.Button(489,83,123,34,"Check",None if Busy else _Run,Pale,Violet,True)
            Panel_View.Text(22,141,Status,Ink,12,Limit=586)
            Panel_View.Text(22,179,"Offline Mesa packs",Ink,14,True)
            for Index, Target in enumerate(Mesa.Versions):
                Top = 198+Index*49
                Cached = Mesa.Installed(Target)
                Label = f"{Target} x64   ·   {Mesa.Versions[Target]}   ·   {Mesa.Sizes[Target]}"
                Panel_View.Text(22,Top+17,Label,Ink,13)
                Panel_View.Text(282,Top+17,"Cached" if Cached else "Available",Muted,12)
                Panel_View.Button(374,Top,120,34,"Update" if Cached else "Download",
                                  None if Busy else lambda T=Target:_Run(T),Pale,Violet,True)
                if Cached:
                    Panel_View.Button(502,Top,110,34,"Confirm" if Removing == Target else "Remove",
                                      None if Busy else lambda T=Target:self._Guard(lambda:_Remove(T)),Pale)
            Panel_View.Text(22,311,"Update refreshes the versions supported by this Gluonix release.",Muted,12)
            Location = "GLUONIX_HOME/Graphics" if os.environ.get("GLUONIX_HOME") else "~/Gluonix/Graphics"
            Panel_View.Text(22,333,"Cache   ·   "+Location,Muted,12,Limit=586)
            Panel_View.Button(22,358,246,32,"Ask about native 3D in apps",None if Busy else lambda:self._Guard(_Save),
                              Pale,Violet if not Skip else Muted,True,Icon="Check" if not Skip else None)
            Panel_View.Button(277,358,214,32,"Tools & Dependencies",None if Busy else self._Manager,Pale,Violet,True)
            Panel_View.Button(502,358,110,32,"Close",self._Close_Dialog,Violet,White,True)
        View = self._Dialog = Panel(self._Host,(self._Width-634)//2,(self._Height-409)//2,634,409,_Draw)
        View.Navigation(self._Close_Dialog)
        if Download:
            _Run(Download)
