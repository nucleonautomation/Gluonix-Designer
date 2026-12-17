"""Run help examples against the live UI classes, without editing host settings."""

import sys
import textwrap
import traceback
from pathlib import Path

Base_Path = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Base_Path)]
from T_Launches import Client

import UI
from Docs.Components import Components

Mode = sys.argv[1]
Root = UI.GUI(Base=Mode, Title="Gluonix examples", Width=610, Height=380, IP="127.0.0.1", Port=0, HTTPS=False)
Passed = []
Errors = []

def _Run():
    for Group in Components.values():
        for Name, (Summary, Advice, Body) in Group.items():
            if Name in ("Scene", "Explorer", "Network"):
                continue
            try:
                Before = len(Root._Error)
                Namespace = {"Root": Root, "UI": UI}
                exec("def build():\n" + textwrap.indent(Body, "    "), Namespace)
                Namespace["build"]()
                assert len(Root._Error) == Before, Root._Error[Before:]
                Passed.append(Name)
            except Exception:
                traceback.print_exc()
                Errors.append(Name)
    print(Mode, len(Passed), "passed", Errors, flush=True)
    if Mode == "TK":
        Root.After(350, Root.Close)

Root.Page(_Run)
if Mode == "WB":
    Server = Root.Serve()
    try:
        with Client(Server.url):
            pass
    finally:
        Server.stop()
else:
    Root.Start()
Expected = set(UI.__all__)-{"Scene","Explorer","Network"}
assert not Errors and set(Passed)==Expected and len(Passed)==len(Expected) and not Root._Error, Root._Error[-2:]
