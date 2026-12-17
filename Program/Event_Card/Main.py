# Gluonix Python project 1

class Application:
    Name = 'Event Card'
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
from datetime import datetime, timedelta

def On_Start(Root):
    Tomorrow = datetime.now()+timedelta(days=1)
    Root.Main.When.Set(Tomorrow.replace(hour=10,minute=0,second=0,microsecond=0))
    Update(Root,None,None)

def Update(Root, Widget, Event):
    Main = Root.Main
    Color = Main.Accent.Get() or "#226456"
    Red, Green, Blue = bytes.fromhex(Color[1:])
    Text = "#15233B" if 299*Red+587*Green+114*Blue>150000 else "#FFFFFF"
    Main.Card.Config(Background=Color)
    for Label in Main.Card.Children.values():
        Label.Config(Background=Color,Foreground=Text)
    Main.Card.Headline.Set(Main.Title.Get().strip() or "Your event")
    Date = datetime.fromisoformat(Main.When.Get()) if Main.When.Get() else None
    Main.Card.Day.Set(Date.strftime("%A, %B %d") if Date else "Date to come")
    Main.Card.Hour.Set(Date.strftime("%I:%M %p") if Date else "")
