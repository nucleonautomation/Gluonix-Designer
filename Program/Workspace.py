"""Direct example using all five workspace controls. Run with --base TK or --base WB."""

import argparse
import sys
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
if (Source_Root/"UI").is_dir():
    sys.path.insert(0,str(Source_Root))
import UI

def Build(Root):
    Dock = UI.Dock(Root, Left=0, Top=0, Width="100%", Height="100%",
                   Side="Left", Split=220).Create()
    Sections = UI.Accordion(Dock.Pane("Panel"), Left=0, Top=0,
                            Width="100%", Height="100%",
                            Choices="Project, Preferences").Create()
    Split = UI.Splitter(Dock.Pane("Main"), Left=0, Top=0, Width="100%",
                        Height="100%", Split="48%").Create()
    Tabs = UI.Tabs(Split.Pane("First"), Left=0, Top=0, Width="100%",
                   Height="100%", Choices="Editor, Notes", Closable=False).Create()
    UI.Entry(Tabs.Pane("Editor"), Left=12, Top=14, Width="85%",
             Value="Switch pages and return").Create()
    UI.Label(Tabs.Pane("Notes"), Left=12, Top=14, Width=180, Value="Project notes").Create()
    UI.Label(Sections.Pane("Project"), Left=10, Top=12, Width=170,
             Value="My workspace").Create()
    UI.Label(Sections.Pane("Preferences"), Left=10, Top=12, Width=170,
             Value="Display settings").Create()
    Commands = UI.Command_Palette(Split.Pane("Second"), Left=0, Top=0,
                                  Width="100%", Height="100%").Create()
    Commands.Add("Open notes", "Page", lambda: Tabs.Select("Notes"))
    Commands.Add("Toggle tools", "Side panel", Dock.Toggle)
    Commands.Add("Equal widths", "Layout", lambda: Split.Set("50%"))
    Commands.Focus()
    return Dock,Sections,Split,Tabs,Commands

def Main():
    Parser = argparse.ArgumentParser()
    Parser.add_argument("--base",type=str.upper,choices=["TK","WB"],default="TK")
    Options = Parser.parse_args()
    Root = UI.GUI(Base=Options.base,Title="Workspace",Width=980,Height=560,
                  IP="127.0.0.1",Port=0,HTTPS=False)
    Root.Page(lambda: Build(Root))
    Root.Start()

if __name__=="__main__":
    Main()
