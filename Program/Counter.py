"""Direct UI example. Run from the source tree or copy UI next to this script."""

import argparse
import sys
from pathlib import Path

Source_Folder = Path(__file__).resolve().parents[1]
if Source_Folder.is_dir():
    sys.path.insert(0, str(Source_Folder))
import UI

def Main():
    Parser = argparse.ArgumentParser()
    Parser.add_argument("--base", type=str.upper, choices=["TK", "WB"], default="TK")
    Arguments = Parser.parse_args()
    Root = UI.GUI(
        Base=Arguments.base,
        Title="Counter",
        Width=380,
        Height=250,
        Background="#F5F6FC",
        IP="127.0.0.1",
        Port=0,
        HTTPS=False,
    )
    def _Build():
        Count = 0
        Label = UI.Label(
            Root,
            Left=48,
            Top=32,
            Width=264,
            Height=60,
            Value="0",
            Font_Size=34,
            Font_Weight="bold",
            Foreground="#182442",
        ).Create()
        Plus = UI.Button(
            Root,
            Left=48,
            Top=112,
            Width=166,
            Height=44,
            Value="Add one",
            Background="#5146DE",
            Foreground="#FFFFFF",
            Border_Radius=8,
        ).Create()
        Reset = UI.Button(
            Root,
            Left=226,
            Top=112,
            Width=86,
            Height=44,
            Value="Reset",
            Background="#E9E7FF",
            Border_Radius=8,
        ).Create()
        def _Update(Increment):
            nonlocal Count
            Count = Count + 1 if Increment else 0
            Label.Set(str(Count))
        Plus.Bind(On_Click=lambda Input_Event: _Update(True))
        Reset.Bind(On_Click=lambda Input_Event: _Update(False))
    Root.Page(_Build)
    Root.Start()

if __name__ == "__main__":
    Main()
