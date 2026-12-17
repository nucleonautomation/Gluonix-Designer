# Gluonix Python project 1

class Application:
    Name = 'Daily goal'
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
# State belongs to this window or browser tab.
def Update(Root, Glasses):
    Root.State['count'] = Glasses
    Root.Main.Summary.Count.Set(f'{Glasses} of 8 glasses')
    Root.Main.Summary.Percent.Set(f'{Glasses / 8:.0%}')
    Root.Main.Summary.Meter.Set(100 * Glasses / 8)

def Add_Glass(Root, Widget, Event):
    Update(Root, min(8, Root.State.get('count', 3) + 1))

def Reset_Goal(Root, Widget, Event):
    Update(Root, 0)
