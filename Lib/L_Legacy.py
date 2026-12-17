"""Read Gluonix 7.x project data without loading its framework or running its Python."""

import hashlib
import re
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from Lib.L_Project import (
    Create_Project, Create_Screen, Create_Widget, Project_Filename, Require_Identifier, Require_Project,
    Unique_Name, Widget_Kinds,
)

_Shapes = {"Canvas_Rectangle", "Canvas_RectangleR", "Canvas_Circle", "Canvas_Oval"}
_Kinds = {"Canvas": "Frame", "Group": "Frame", "Scroll": "Frame", "Roubel": "Button",
          "Dynamic_Image": "Image", "Canvas_Image": "Image", "Canvas_Text": "Label"}
_Reserved = {"Name", "Parent", "Children", "Control", "Config", "Bind", "Root", "Path"}

def _Require_Size(Width, Height):
    Size = (int(Width), int(Height))
    if any(Value < 1 or Value > 8192 for Value in Size):
        raise ValueError("Use dimensions between 1 and 8192 pixels.")
    return Size

def _Percent(Row):
    return str(Row.get("Alignment")).casefold() in ("percentage", "percent", "%")

def _Name(Text, Used):
    Name = re.sub(r"\W+", "_", str(Text)).strip("_") or "Item"
    try:
        Require_Identifier(Name)
    except ValueError:
        Name = "Item_" + Name
    if Name in Used or Name in _Reserved:
        Name = Unique_Name(Name, Used)
    Used.add(Name)
    return Name

@dataclass
class Legacy:
    Folder: Path
    Data: Path
    Script: Path | None
    Displays: list
    Rows: list
    Size: tuple
    Reference: tuple

def Inspect_Legacy(Source, Reference=(1920, 1080)):
    Reference = tuple(int(Value) for Value in Reference)
    if len(Reference) != 2 or min(Reference) <= 0:
        raise ValueError("The reference screen must have positive dimensions.")
    Source = Path(Source).resolve(strict=True)
    if Source.is_file() and Source.suffix.lower() not in (".py", ".ng") and Source.name.lower() != "ngd.dll":
        raise ValueError("Choose a Gluonix folder, .ng marker, runtime .py or NGD.dll.")
    Folder = Source if Source.is_dir() else Source.parent
    if Folder.name.lower() == "data" and (Folder / "NGD.dll").is_file():
        Folder = Folder.parent
    if Folder.name.lower() == "nucleon" and (Folder / "Data/NGD.dll").is_file():
        Folder = Folder.parent
    Script = Source if Source.suffix.lower() == ".py" and Source.is_file() else None
    Paths = ["Data/NGD.dll", "Nucleon/Data/NGD.dll", "NGD.dll"]
    if Source.is_file():
        if Source.name.lower() == "ngd.dll":
            Paths = [Source.relative_to(Folder)]
        else:
            Paths = ["Nucleon/Data/NGD.dll"] if Script else ["Data/NGD.dll"]
    Database = next((Folder / Item for Item in Paths if (Folder / Item).is_file()), None)
    if Database is None or not Database.resolve().is_relative_to(Folder):
        raise ValueError("Choose the original project folder containing Data/NGD.dll or Nucleon/Data/NGD.dll.")
    for Suffix in ("-wal", "-journal"):
        Journal = Path(str(Database) + Suffix)
        if Journal.exists() and Journal.stat().st_size:
            raise ValueError("Save and close the old project before importing its database.")
    with Database.open("rb") as File:
        if File.read(16) != b"SQLite format 3\0":
            raise ValueError("NGD.dll is not a Gluonix SQLite design.")
    import sqlite3
    with closing(sqlite3.connect(Database.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as Connection:
        Connection.row_factory = sqlite3.Row
        Connection.execute("PRAGMA trusted_schema=OFF")
        Tables = {Row[0] for Row in Connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"Display", "Frame", "Widget"} <= Tables:
            raise ValueError("Missing Gluonix display or widget tables.")
        def _Read(Table):
            return [dict(Row) for Row in Connection.execute(f'SELECT * FROM "{Table}"')]
        Displays = sorted(_Read("Display"), key=lambda Row: Row.get("ID") != "Root")
        Rows = _Read("Frame") + (_Read("Item") if "Item" in Tables else []) + _Read("Widget")
    if not Displays:
        raise ValueError("Missing display dimensions.")
    Ids = set()
    for Row in Displays + Rows:
        if not {"Width", "Height", "ID"} <= Row.keys() or str(Row["ID"]) in Ids:
            raise ValueError("Missing dimensions or duplicate record ID.")
        Ids.add(str(Row["ID"]))
    if Database.parent.parent.name.lower() == "nucleon" and not Script:
        Candidates = list(Folder.glob("*.py"))
        Preferred = Folder / (Folder.name + ".py")
        Script = Preferred if Preferred.is_file() else Candidates[0] if len(Candidates) == 1 else None
    if Script and not Script.resolve().is_relative_to(Folder):
        raise ValueError("The runtime file must be inside the project.")
    if any(not {"Type", "Name", "Root", "Left", "Top"} <= Row.keys() for Row in Rows):
        raise ValueError("Missing widget type, name, position or parent.")
    return Legacy(Folder, Database.parent, Script, Displays, Rows, _Display_Size(Displays[0], Reference), Reference)

def _Display_Size(Row, Reference):
    Width, Height = float(Row["Width"]), float(Row["Height"])
    if _Percent(Row):
        Width, Height = Width * Reference[0] / 100, Height * Reference[1] / 100
    return _Require_Size(round(Width), round(Height))

def _Box(Row, Parent_Size, Scale):
    X, Y = (Value / 100 for Value in Parent_Size) if _Percent(Row) else Scale
    Left, Top = float(Row["Left"]) * X, float(Row["Top"]) * Y
    Width, Height = float(Row["Width"]) * X, float(Row["Height"]) * Y
    Kind = Row["Type"]
    if Kind == "Canvas_Text":
        Height = 1.65 * float(Row["Size"]) * min(Scale)
    if Kind in _Shapes or Kind in ("Canvas_Image", "Canvas_Text") and Row.get("Anchor") == "center":
        Left -= Width / 2
        Top -= Height / 2
    return round(Left), round(Top), max(1, round(Width)), max(1, round(Height))

def _Properties(Row, Kind, Factor, Background):
    Type = Row["Type"]
    def _Scaled(Key, Default=0):
        Value = float(Row.get(Key) or Default)
        return max(1, round(Value * Factor)) if Value > 0 else 0
    Props = dict(Display=bool(Row.get("Display", True)), Disable=bool(Row.get("Disabled", False)),
                 Border_Size=_Scaled("Border_Size"), Border_Radius=_Scaled("Radius") if not Type.startswith("Canvas_") else 0)
    for Key in ("Background", "Foreground", "Border_Color"):
        if Row.get(Key) and Row[Key] != "False":
            Props[Key] = Row[Key]
    Props.setdefault("Background", Background)
    if Type == "Group":
        Props.update(Background=Background, Border_Size=0, Border_Radius=0)
    if Kind in ("Label", "Button", "Compound", "Entry", "Text", "Select", "Radio", "Check"):
        Props.update(Font_Family=Row.get("Font_Family") or Row.get("Font") or "Segoe UI",
                     Font_Size=_Scaled("Font_Size" if "Font_Size" in Row else "Size", 11),
                     Font_Weight=Row.get("Font_Weight") or Row.get("Weight") or "normal")
        Props["Text" if Kind in ("Radio", "Check") else "Value"] = str(Row.get("Value") or "")
        if Row.get("Align"):
            Props["Align"] = Row["Align"]
    if Type == "Canvas_Text":
        Props.update(Foreground=Row.get("Color") or "#000000", Align="left" if Row.get("Anchor") == "nw" else "center")
    if Type in _Shapes:
        Props.update(Value="", Z_Index=-1, Border_Color=Row.get("Outline") or Background, Background=Row.get("Fill") or Background,
                     Border_Size=_Scaled("Thickness"), Border_Radius=_Scaled("Radius"))
    if Kind == "Entry":
        Props.update(Secure=bool(Row.get("Secure")), Value="", Placeholder="", Padding=_Scaled("Padding", 3))
    if Kind in ("Select", "List"):
        Props["Choices"] = ""
    if Kind in ("Scale", "Bar", "Knob", "Circular"):
        Props.update({Key: Row[Key] for Key in ("Progress", "Minimum", "Maximum", "Increment", "Orient") if Key in Row})
    if Kind in ("Image", "Compound"):
        Props["Aspect_Ratio"] = bool(Row.get("Aspect_Ratio", True))
        if Kind == "Compound":
            Props["Compound"] = Row.get("Compound", "center")
    return Props

class _Conversion:
    def __init__(self, Design, Reference):
        self._Design = Design
        self._Reference = Reference
        self._Warnings, self._Paths, self._Images = {}, {}, {}
        self._Children = defaultdict(list)
        for Row in Design.Rows:
            self._Children[str(Row["Root"])].append(Row)
        self._Count = 0

    def _Warn(self, Message):
        self._Warnings[Message] = None

    def _Image(self, Source):
        if not Source.resolve().is_relative_to(self._Design.Folder) or not Source.is_file():
            return None
        try:
            with Image.open(Source, formats=("PNG", "JPEG", "GIF", "BMP", "WEBP")) as Picture:
                Extension = Picture.format.lower()
                Picture.verify()
            Data = Source.read_bytes()
        except (ValueError, OSError, Image.DecompressionBombError, SyntaxError):
            return None
        Key = "Assets/" + hashlib.sha256(Data).hexdigest()[:24] + "." + Extension
        self._Images[Key] = Data
        return Key

    def _Video(self, Source):
        if not Source.resolve().is_relative_to(self._Design.Folder) or not Source.is_file():
            return None
        if Source.stat().st_size > 64 * 1024 * 1024:
            return None
        Data = Source.read_bytes()
        if Data[4:8] != b"ftyp":
            return None
        Key = "Assets/" + hashlib.sha256(Data).hexdigest()[:24] + ".mp4"
        self._Images[Key] = Data
        return Key

    def _Layout(self, Owner, Size, Scale):
        Children = []
        for Row in sorted(self._Children[Owner], key=lambda Item: Item["Type"] not in _Shapes):
            Box = _Box(Row, Size, Scale)
            Group = Row["Type"] == "Group"
            Nested = self._Layout(str(Row["ID"]), Size if Group else Box[2:], Scale)
            if Group and Nested:
                # Keep the text of a framed input immediately above its field. Old captions
                # could overlap the previous group because a 7.x group had no background.
                Types = [Item[0]["Type"] for Item in Nested]
                Lines = [Item[1] for Item in Nested if Item[0]["Type"] in _Shapes]
                if "Entry" in Types and Types.count("Canvas_Text") == 1 and len(Lines) == 1:
                    Index = Types.index("Canvas_Text")
                    Child, (X, Y, W, H), Items = Nested[Index]
                    Field_X, Field_Y, Field_W, Field_H = Lines[0]
                    if Y + H < Field_Y:
                        Nested[Index] = (Child, (Field_X, Field_Y - H, W, H), Items)
                        self._Warn("Grouped field captions were aligned above their inputs to prevent overlap.")
                # A 7.x group shared its container's coordinate system.
                Left = min(Item[1][0] for Item in Nested)
                Top = min(Item[1][1] for Item in Nested)
                Right = max(Item[1][0] + Item[1][2] for Item in Nested)
                Bottom = max(Item[1][1] + Item[1][3] for Item in Nested)
                Box = (Left, Top, Right - Left, Bottom - Top)
                Nested = [(Child, (X - Left, Y - Top, W, H), Items) for Child, (X, Y, W, H), Items in Nested]
            Children.append((Row, Box, Nested))
        return Children

    def _Build(self, Page, Parent, Children, Old, New, Factor):
        Used = set()
        for Row, Box, Nested in Children:
            Type = Row["Type"]
            Kind = "Label" if Type in _Shapes else _Kinds.get(Type, Type.removesuffix("_Lite"))
            if Type.startswith("Canvas_") or Type in ("Canvas", "Scroll", "Group", "Roubel"):
                self._Warn(f"Check {Type} appearance, layering and interaction after conversion to {Kind}.")
            if Kind not in Widget_Kinds or Nested and Kind != "Frame":
                Kind = "Frame" if Nested else "Label"
                self._Warn(f"Unsupported {Type} ({Row['Name']}) has a {Kind} placeholder.")
            Name = _Name(Row["Name"], Used)
            Before, After = Old + "." + str(Row["Name"]), New + "." + Name
            if Name != Row["Name"]:
                self._Warn(f"Renamed {Before} to {After}. Check aliases and dynamic references.")
            self._Paths.setdefault(Before, After)
            Node = Create_Widget(Kind, Name, *Box, Parent=Parent["name"] if Parent else "")
            Node["parent_id"] = Parent["id"] if Parent else ""
            Background = (Parent or Page)["props"]["Background"]
            Props = _Properties(Row, Kind, Factor, Background)
            if Kind in ("Image", "Compound"):
                Key = str(Row["ID"])
                File = self._Image(self._Design.Data / "File" / Key) if re.fullmatch(r"[\w-]+", Key) else None
                if File:
                    Props["Path"] = File
                else:
                    self._Warn(f"Choose a local image for {After}. No supported embedded image was found.")
            Node["props"].update(Props)
            Page["nodes"].append(Node)
            self._Count += 1
            self._Build(Page, Node, Nested, Before, After, Factor)

    def _Convert(self, Target):
        from Lib.L_Legacy_Code import Convert_Code
        Design = self._Design
        Document = Create_Project(Auto_Theme=False)
        Document["screens"] = []
        Scale = tuple(New / Old for New, Old in zip(Target, Design.Size))
        Names = set()
        for Index, Display in enumerate(Design.Displays):
            Width, Height = _Display_Size(Display, self._Reference)
            Size = _Require_Size(round(Width * Scale[0]), round(Height * Scale[1]))
            if _Percent(Display):
                self._Warn(f"Percentage display uses a {self._Reference[0]} × {self._Reference[1]} reference screen.")
            if Index:
                self._Warn("Secondary windows are separate screens. Connect them with Root.Show().")
            Name = _Name((Display.get("Name") or "Window") if Index else "Main", Names)
            Page = Create_Screen(Name)
            Page["props"].update(Width=Size[0], Height=Size[1], Background=Display.get("Background") or "#FFFFFF")
            Document["screens"].append(Page)
            Layout = self._Layout(str(Display["ID"]), Size, Scale)
            self._Build(Page, None, Layout, "Root" if not Index else "Root." + Name, "Root." + Name, min(Scale))
        if self._Count != len(Design.Rows):
            raise ValueError("The design contains a missing parent or cycle. No project was created.")
        if Design.Script:
            Convert_Code(Document, Design.Script, self._Paths, Scale, self._Warn, self._Image, self._Video)
        elif Design.Data.parent.name.lower() == "nucleon":
            self._Warn("No single runtime script was identified. Select the entry .py from the command line.")
        Document["migration"] = dict(source_size=list(Design.Size), target_size=list(Target), warnings=list(self._Warnings))
        Notes = [f"Gluonix 7.x import | {self._Count} controls | {Design.Size[0]} x {Design.Size[1]} to {Target[0]} x {Target[1]}",
                 "Check the layout, custom drawing, resize rules and code before distribution.",
                 "Review imported Python before Run. Only run projects you trust.", ""] + list(self._Warnings)
        Document.setdefault("scripts", []).append(dict(name="Import_Notes.py", code="".join("# " + Line + "\n" for Note in Notes for Line in Note.splitlines() or [""])))
        return Document

    def Save(self, Folder, Size):
        Document = Require_Project(self._Convert(_Require_Size(*Size) if Size else self._Design.Size))
        Title = self._Design.Displays[0].get("Title") or self._Design.Folder.name
        Prefix = re.sub(r"[^\w -]", " ", str(Title)).strip()[:50] or "Project"
        Folder = Path(Folder).resolve()
        if Folder.is_relative_to(self._Design.Folder):
            raise ValueError("Choose a project destination outside the original folder.")
        from Lib.L_Source import Save_Source
        Index = 1
        while True:
            Document["title"] = Prefix + " Converted" + (f" {Index}" if Index > 1 else "")
            File = Folder / Path(Project_Filename(Document["title"])).stem / "Main.py"
            try:
                Save_Source(Document, File, Images=self._Images)
                return File
            except FileExistsError:
                if not File.parent.exists():
                    raise
                Index += 1

def Convert_Legacy(Source, Folder, Size=None, Reference=(1920, 1080)):
    Design = Source if isinstance(Source, Legacy) else Inspect_Legacy(Source, Reference)
    return _Conversion(Design, Design.Reference).Save(Folder, Size)
