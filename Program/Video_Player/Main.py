# Gluonix Python project 1

class Application:
    Name = 'Video Player'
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
import math
import cv2
from PIL import Image, ImageDraw
from UI.X_Platform import Base

def On_Start(Root):
    Root.State.update(Source=None, Frame=0, Total=240, Rate=24, Playing=False)
    _Draw(Root)
    Root.Main.Progress.Bind(On_Drag=lambda Event: Seek(Root,Root.Main.Progress,Event))

def _Orbit(Index):
    Picture = Image.new("RGB", (672,316), "#0D1124")
    Brush = ImageDraw.Draw(Picture)
    Angle = math.tau*Index/240
    for Ring in range(14):
        Phase = Angle+Ring*0.26
        X,Y = 336+115*math.cos(Phase),158+54*math.sin(Phase*2)
        Radius = 78-Ring*3
        Color = (110+Ring*4,88+Ring*10,230)
        Brush.ellipse((X-Radius,Y-Radius,X+Radius,Y+Radius),outline=Color,width=3)
    return Picture

def _Draw(Root):
    State = Root.State
    Index, Source = State["Frame"], State["Source"]
    if Source is None:
        Root.Main.Video.Set(_Orbit(Index))
    else:
        Ready, Frame = Source.read()
        if not Ready:
            Root.Main.Clip.Set("Cannot decode this frame")
            _Play(Root,False)
            return
        Root.Main.Video.Set_Frame(Frame, Color="BGR", Stream=True)
    Root.Main.Progress.Set(100*Index/(State["Total"]-1))
    def _Clock(Frame):
        Minutes, Seconds = divmod(int(Frame/State["Rate"]),60)
        return f"{Minutes:02d}:{Seconds:02d}"
    Root.Main.Counter.Set(_Clock(Index)+"  /  "+_Clock(State["Total"]))

def _Next(Root):
    State = Root.State
    if State["Frame"]+1 >= State["Total"]:
        _Jump(Root,0)
    else:
        State["Frame"] += 1
        _Draw(Root)

def _Play(Root, Playing):
    State = Root.State
    if State["Playing"]:
        State["Cancel"]()
    State["Playing"] = Playing
    Root.Main.Play.Set("Pause" if Playing else "Play")
    if Playing:
        State["Cancel"] = Root.Timer(max(1,round(1000/State["Rate"])),lambda:_Next(Root),Repeat=True)

def Toggle(Root, Widget, Event):
    _Play(Root,not Root.State["Playing"])

def _Jump(Root, Index):
    Root.State["Frame"] = Index
    if Root.State["Source"] is not None:
        Root.State["Source"].set(cv2.CAP_PROP_POS_FRAMES,Index)
    _Draw(Root)

def Restart(Root, Widget, Event):
    _Jump(Root,0)

def Seek(Root, Widget, Event):
    Ratio = min(1,max(0,Event.x/Widget.Size()[0]))
    _Jump(Root,round(Ratio*(Root.State["Total"]-1)))

def Open_Video(Root, Widget, Event):
    _Play(Root,False)
    File = Root.Root.File(Accept="video/*" if Base=="WB" else "*.*")
    if not File:
        return
    Source = cv2.VideoCapture(File,cv2.CAP_FFMPEG)
    Rate, Total = Source.get(cv2.CAP_PROP_FPS), int(Source.get(cv2.CAP_PROP_FRAME_COUNT))
    if not Source.isOpened() or Rate<=0 or Total<2:
        Source.release()
        Root.Main.Clip.Set("Choose a supported video")
        return
    On_Close(Root)
    Root.State.update(Source=Source,Frame=0,Rate=Rate,Total=Total)
    Root.Main.Clip.Set(Path(File).name)
    _Draw(Root)

def On_Close(Root):
    if Root.State["Source"] is not None:
        Root.State["Source"].release()
