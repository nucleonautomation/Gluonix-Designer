"""Gluonix app."""
from pathlib import Path

Designer_Icon = Path(__file__).resolve().with_name("Icon.ico")

def _Connect_Runtime():
    # A pip installation has only the editor modules. UI and Lib are owned by Gluonix.
    Source = Designer_Icon.parents[1]
    if (Source/"UI/__init__.py").is_file():
        return
    try:
        import Gluonix
    except ModuleNotFoundError as Error:
        if Error.name!="Gluonix":
            raise
        raise SystemExit("Install the matching Gluonix package with python -m pip install -r requirements.txt.") from None
    Library = str(Source/"Lib")
    if Library not in Gluonix.Lib.__path__:
        Gluonix.Lib.__path__.append(Library)

_Connect_Runtime()

def Designer_Title(Document):
    return "Gluonix Designer - "+Document["title"]
