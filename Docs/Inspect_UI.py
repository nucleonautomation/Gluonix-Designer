"""Read one backend in an isolated process without starting its event loop."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import UI
from Lib.L_Widget_API import Describe_Widget

if __name__ == "__main__":
    Root = UI.GUI(Base=sys.argv[1])
    Reference = {Name: Describe_Widget(getattr(UI, Name), Root) for Name in UI.__all__}
    print(json.dumps(Reference, ensure_ascii=True))
