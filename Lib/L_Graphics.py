"""Select native graphics before constructing any Scene or running project code."""

import UI
from UI import X_Mesa as Mesa

def Start_Graphics(Root, Folder, Width, Height, Build, Report, Interactive):
    from UI import X_GL
    Target = Mesa.Host()
    Window = Root.Widget()
    Outer, Inner = Window.GetSize(), Window.GetClientSize()
    Window.SetSize((max(470, Width)+Outer.width-Inner.width, max(190, Height)+Outer.height-Inner.height))
    Panel = UI.Frame(Root, Left=max(0,(Width-462)//2), Top=max(0,(Height-176)//2),
                     Width=462, Height=176, Background="#F5F6FC").Create()
    def _Label(Top, Text, Size):
        return UI.Label(Panel, Left=12, Top=Top, Width=438, Height=31, Background="#F5F6FC",
                        Foreground="#202943", Font_Size=Size, Value=Text).Create()
    Title = _Label(10, "Checking 3D graphics", 17)
    Status = _Label(49, "Checking OpenGL 3.3…", 13)
    Detail = _Label(78, "", 12)
    Buttons = []
    def _Continue(Choice, Skip=False):
        if Skip:
            try:
                Mesa.Configure(Mesa.Preferences()[0], True)
            except OSError as Error:
                Report(str(Error))
        Panel.Delete()
        X_GL.Select_Graphics(Choice)
        Build()
    def _Button(Left, Text, Action, Primary=False):
        Control = UI.Button(Panel, Left=Left, Top=119, Width=140, Height=37, Value=Text,
                            Foreground="#FFFFFF" if Primary else "#202943", Font_Size=12,
                            Background="#5146DE" if Primary else "#E2E6F5", Border_Radius=6).Create()
        Control.Bind(On_Click=lambda Event: Action())
        Buttons.append(Control)
    def _Install():
        Mesa.Install(Target, Refresh=True)
        return Mesa.Resolve(Mode="Software")
    def _Download():
        while Buttons:
            Buttons.pop().Delete()
        Title.Set("Preparing Mesa")
        Status.Set("Downloading and verifying the graphics pack…")
        Detail.Set("Only your Gluonix cache will change.")
        Mesa.Background(Root, _Install, _Downloaded)
    def _Downloaded(Choice, Error):
        if Error or Choice[2]:
            Problem = Error or Choice[2]
            Report(Problem)
            _Offer((None, "", Problem), True)
        else:
            _Continue(Choice)
    def _Offer(Choice, Failed=False):
        Title.Set("Mesa setup failed" if Failed else "Enable software 3D?")
        Status.Set(Choice[2][:60] if Failed else "This app needs OpenGL 3.3 for its 3D view.")
        Detail.Set(f"Mesa for {Target} x64 · {Mesa.Sizes[Target]} · Continue without 3D to skip.")
        _Button(12, "Try again" if Failed else "Download Mesa", _Download, True)
        _Button(161, "Without 3D", lambda: _Continue(Choice))
        _Button(310, "Don't ask again", lambda: _Continue(Choice, True))
    def _Checked(Choice, Error):
        if Error:
            Choice = (None, "", Error)
        if Interactive and Mesa.Offer(Choice):
            _Offer(Choice)
        else:
            _Continue(Choice)
    Mesa.Background(Root, lambda: Mesa.Resolve(Folder), _Checked)
