# Gluonix Python project 1

class Application:
    Name = 'Navigation'
    Designer = '10.1.0'
    Screens = ['Main', 'Details']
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
def Go_Next(Root, Widget, Event):
    Root.Show("Details")

def Go_Back(Root, Widget, Event):
    Root.Show("Main")
