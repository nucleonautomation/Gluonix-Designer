# Gluonix Python project 1

class Application:
    Name = 'Touch Desk'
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
def Draft(Root, Widget, Event):
    Root.Main.Indicator.Set("Draft")
    Root.Main.Status.Section(2, "Editing")

def Command(Root, Widget, Event):
    Page = Root.Main
    if Event.value == "Check":
        Ready = Page.Phone.Valid() and bool(Page.Customer.Get().strip())
        Page.Indicator.Set("Ready" if Ready else "Draft")
        Page.Status.Section(2, "Details checked" if Ready else "Enter name and phone")
    elif Event.value == "Undo note":
        Page.Notes.Undo()
    elif Event.value == "Redo note":
        Page.Notes.Redo()

def Set_Font(Root, Widget, Event):
    Root.Main.Notes.Config(Value=Root.Main.Notes.Get(), **Event.value)

def Navigate(Root, Widget, Event):
    Root.Main.Status.Section(0, " / ".join(Event.value))
    Widget.Set("Home / Workshop / Job")
