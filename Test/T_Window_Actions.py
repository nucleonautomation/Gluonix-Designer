"""Launch a real exported project and exercise startup options and generated callbacks."""

import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen

from PIL import Image
from T_Launches import Client, Source_Root
from Lib.L_Preview import Export_Project
from Lib.L_Project import Create_Project, Create_Widget

def Main(Mode):
    with tempfile.TemporaryDirectory(dir=Source_Root/"Temp") as Temporary:
        Home = Path(Temporary)
        (Home/"Assets").mkdir()
        Picture = Home/"Icon.png"
        Image.new("RGBA",(72,72),"#3455ca").save(Picture)
        Bytes = Picture.read_bytes()
        Icon = "Assets/"+hashlib.sha256(Bytes).hexdigest()[:24]+".png"
        (Home/Icon).write_bytes(Bytes)
        Document = Create_Project()
        Document["code_assets"] = [Icon]
        Document["options"]["window"] = dict(title="Window test",icon=Icon,topmost=True,persistent=True,
                                          backend=Mode,startup="Fullscreen",minimum="420x260",maximum="1500x960",remember=True)
        Button = Create_Widget("Button","Toggle",20,20,150,50)
        Button["events"]["On_Click"] = "Toggle_Action"
        Document["screens"][0]["nodes"] = [Button]
        Document["screens"][0]["code"] = """
def Existing(Root, Event):
    Root.State["called"] = True

def Toggle_Action(Root, Widget, Event):
    Root._Invoke_Handler(Existing, Widget, Event)
    Widget.Config(Value="Done")
"""
        Document["code"] = """
def On_Start(Root):
    def Verify():
        assert Root.Root.Title()=="Window test"
        Toggle_Action(Root,Root.Main.Toggle,None)
        assert Root.State["called"]
        if Native:
            assert Root.Root._Full_Screen
            assert Root.Root._Persistent
            assert Root.Root._Always_On_Top
            assert Root.Root._Close_Request()=="break"
            Root.Root.Full_Screen_Toggle()
            Root.Root.Persistent_Toggle()
            Root.Root.Always_On_Top_Toggle()
            assert not Root.Root._Full_Screen and not Root.Root._Persistent and not Root.Root._Always_On_Top
            assert Root.Root.Icon().endswith(".png")
            Root.After(300,Root.Close)
        print("WINDOW ACTIONS PASSED",flush=True)
    Root.After(450,Verify)
""" + "\nNative = "+str(Mode=="TK")+"\n"
        Destination = Export_Project(Document,None,Home,Home/"Standalone")
        Process = subprocess.Popen([sys.executable,"-Bu",str(Destination/"Main.py"),"--no-browser"],cwd=Home,
                                   stdout=subprocess.PIPE,text=True,env=dict(os.environ,GLUONIX_HOME=str(Home)))
        try:
            if Mode=="TK":
                Output = Process.communicate(timeout=70)[0]
                assert Process.returncode==0 and "WINDOW ACTIONS PASSED" in Output,Output
                assert list((Home/"Windows").glob("*.json"))
            else:
                Header = Process.stdout.readline()
                assert Header.startswith("Listening at "),Header
                Address = Header.split()[-1]
                with urlopen(Address,timeout=4) as Response:
                    assert base64.b64encode(Bytes) in Response.read()
                with Client(Address,Drain=True):
                    assert "Application ready" in Process.stdout.readline()
                    assert "WINDOW ACTIONS PASSED" in Process.stdout.readline()
        finally:
            if Process.poll() is None:
                Process.terminate()
            Process.wait(8)
        print("PASS",Mode,"export backend, identity, title, callbacks and window behavior")

if __name__=="__main__":
    Main(sys.argv[1])
