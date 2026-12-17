"""Persisted application preferences and native startup. No UI imports during project validation."""

import base64
import hashlib
import json
import os
from pathlib import Path
import re

Defaults = {"title":"","version":"1.0.0","publisher":"","description":"","copyright":"","executable":"","icon":"",
            "backend":"TK","startup":"Normal","position":"Center","remember":False,"resizable":True,
            "decorations":True,"closable":True,"persistent":False,"topmost":False,"minimum":"","maximum":""}

def Require_Window(Options):
    if not isinstance(Options,dict):
        raise ValueError("Application settings must be a dictionary.")
    for Name,Value in Options.items():
        if Name not in Defaults or type(Defaults[Name]) is not type(Value):
            raise ValueError("Invalid application setting "+str(Name))
        if isinstance(Value,str) and (len(Value)>255 or any(ord(Char)<32 for Char in Value)):
            raise ValueError("Use a single line of at most 255 characters.")
    Values = {**Defaults,**Options}
    if Values["backend"] not in ("TK","WB") or Values["startup"] not in ("Normal","Maximized","Minimized","Fullscreen"):
        raise ValueError("Invalid application backend or startup mode.")
    if Values["icon"] and not re.fullmatch(r"Assets/[a-f0-9]{24}\.png",Values["icon"]):
        raise ValueError("Import the application icon into Assets.")
    if Values["executable"] and not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9 _-]{0,70}",Values["executable"]):
        raise ValueError("Use letters, numbers, spaces, dashes and underscores for the executable.")
    if not re.fullmatch(r"\d+(?:\.\d+){0,3}",Values["version"]):
        raise ValueError("Enter a numeric version such as 1.0.0.")
    for Key in ("minimum","maximum"):
        if Values[Key] and not re.fullmatch(r"[1-9]\d{0,4}x[1-9]\d{0,4}",Values[Key]):
            raise ValueError("Use a size such as 800x600.")
    if Values["minimum"] and Values["maximum"] and any(int(A)>int(B) for A,B in zip(Values["minimum"].split("x"),Values["maximum"].split("x"))):
        raise ValueError("Minimum size exceeds maximum.")
    if Values["position"]!="Center" and not re.fullmatch(r"\d{1,5},\d{1,5}",Values["position"]):
        raise ValueError("Enter Center or left,top.")
    return Values

def Window_Options(Document):
    return Require_Window(Document.get("options",{}).get("window",{}))

def _State_File(Folder, Values):
    Identity = hashlib.sha256(str(Folder.resolve()).encode()).hexdigest()[:24]
    Home = Path(os.environ.get("GLUONIX_HOME") or Path.home()/"Gluonix")
    return Home/"Windows"/(Identity+".json")

def Apply_Window(Root, Backend, Folder, Values):
    if Backend!="TK":
        return
    Window = Root.Widget().native
    Window.resizable(Values["resizable"],Values["resizable"])
    if not Values["decorations"]:
        Window.overrideredirect(True)
    for Key,Method in (("minimum",Window.minsize),("maximum",Window.maxsize)):
        if Values[Key]:
            Method(*map(int,Values[Key].split("x")))
    if Values["position"]!="Center":
        Left,Top = Values["position"].split(",")
        Window.geometry(f"+{Left}+{Top}")
    if Values["remember"]:
        File = _State_File(Folder,Values)
        try:
            Layout = json.loads(File.read_text(encoding="utf8"))
            if isinstance(Layout,str) and re.fullmatch(r"\d{1,5}x\d{1,5}\+\d{1,5}\+\d{1,5}",Layout):
                Size,Left,Top = Layout.split("+")
                if int(Left)<Window.winfo_screenwidth()-40 and int(Top)<Window.winfo_screenheight()-40:
                    Window.geometry(Layout)
        except (OSError,ValueError):
            pass
        def _Remember():
            try:
                if Window.state()=="normal" and not Root._Full_Screen:
                    File.parent.mkdir(parents=True,exist_ok=True)
                    File.write_text(json.dumps(Window.geometry()),encoding="utf8")
            except OSError as Error:
                Root.Error(str(Error))
        Root._Remember_Application = _Remember
    if Values["topmost"]:
        Root.Always_On_Top(True)
    if Values["startup"]!="Normal":
        Method = {"Fullscreen":Root.Full_Screen,"Maximized":Root.Maximize,"Minimized":Root.Minimize}[Values["startup"]]
        Root.After(100,Method)

def Set_Icon(Root, Folder, Values, Backend):
    if not Values["icon"]:
        return
    Icon = (Folder/Values["icon"]).resolve()
    if Icon.is_relative_to(Folder.resolve()) and Icon.is_file():
        if Backend=="TK":
            Root.Icon(str(Icon))
        elif Icon.stat().st_size<2_000_000:
            Root._Application_Icon = base64.b64encode(Icon.read_bytes()).decode("ascii")
