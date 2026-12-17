# Gluonix Python project 1

class Application:
    Name = 'Camera panels'
    Designer = '10.1.0'
    Screens = ['Main']
    Scripts = []

if __name__ == "__main__":
    import sys
    from pathlib import Path
    for Folder in Path(__file__).resolve().parents:
        if (Folder / "Lib/L_Runtime.py").is_file():
            sys.path.insert(0, str(Folder))
            break
    from Lib.L_Runtime import Main
    Main(__file__)
    raise SystemExit

# --- Custom Python ---
# Each button acts on the panel it belongs to.
def Start_Click(Root, Widget, Event):
    Camera = Widget.Parent
    Camera.Status.Set("Running")
    Camera.Status.Config(Background="#DDF7EC", Foreground="#137352")
    Widget.Disable()
    Camera.Stop.Enable()

def Stop_Click(Root, Widget, Event):
    Camera = Widget.Parent
    Camera.Status.Set("Stopped")
    Camera.Status.Config(Background="#EFF1FA", Foreground="#586786")
    Widget.Disable()
    Camera.Start.Enable()

def On_Start(Root):
    for Panel in Root.Main.Children.values():
        if "Stop" in Panel.Children:
            Panel.Stop.Disable()
