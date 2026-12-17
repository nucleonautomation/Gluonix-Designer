# Gluonix Python project 1

class Application:
    Name = 'Photo Studio'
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
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageEnhance, ImageOps
from UI.X_Platform import Base

def On_Start(Root):
    _Load(Root, Root.Main.Photo.Config_Get("Path")["Path"])

def _Load(Root, File):
    try:
        with Image.open(File) as Source:
            Original = ImageOps.exif_transpose(Source).convert("RGBA")
        Root.State.update(Original=Original, Image=Original, Name=Path(File).name)
        _Show(Root)
    except (OSError, Image.DecompressionBombError):
        Root.Main.Status.Set("Choose a readable image.")

def _Show(Root):
    Picture = Root.State["Image"]
    Root.Main.Photo.Set(Picture)
    Root.Main.Status.Set(f'{Root.State["Name"]}    /    {Picture.width} × {Picture.height} px')

def Open_Image(Root, Widget, Event):
    File = Root.Root.File(Accept="image/*" if Base=="WB" else "*.*")
    if File:
        _Load(Root, File)

def Edit_Image(Root, Widget, Event):
    Picture = Root.State["Image"]
    if Widget.Name == "Rotate":
        Picture = Picture.transpose(Image.Transpose.ROTATE_270)
    elif Widget.Name == "Mirror":
        Picture = ImageOps.mirror(Picture)
    elif Widget.Name == "Mono":
        Gray = ImageOps.grayscale(Picture)
        Picture = Image.merge("RGBA", (Gray, Gray, Gray, Picture.getchannel("A")))
    elif Widget.Name == "Bright":
        Picture = ImageEnhance.Brightness(Picture).enhance(1.15)
    else:
        Picture = Root.State["Original"]
    Root.State["Image"] = Picture
    _Show(Root)

def Save_Copy(Root, Widget, Event):
    Picture = Root.State["Image"]
    try:
        if Base == "WB":
            with TemporaryDirectory() as Folder:
                Target = Path(Folder) / "Photo.png"
                Picture.save(Target)
                Root.Root.Download(str(Target))
            Root.Main.Status.Set("Photo.png sent to your browser.")
        else:
            Folder = Root.Root.Folder()
            if not Folder:
                return
            for Number in range(1, 10000):
                Target = Path(Folder) / f"Photo-{Number}.png"
                try:
                    with Target.open("xb") as Stream:
                        Picture.save(Stream, format="PNG")
                    Root.Main.Status.Set(f"Saved {Target.name}")
                    return
                except FileExistsError:
                    continue
            Root.Main.Status.Set("Choose another folder.")
    except OSError as Error:
        Root.Main.Status.Set(str(Error))
