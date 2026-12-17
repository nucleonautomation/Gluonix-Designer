"""Render saved template classes in separate TK and WB sessions."""
import sys
import threading
import traceback
from pathlib import Path
from tempfile import TemporaryDirectory
from T_Launches import Client, Source_Root
from Lib.L_Patterns import Build,Catalog
from Lib.L_Project import Save_Project, Read_Project
from Lib.L_Runtime import Application
import UI

Mode = sys.argv[1]
Variant = sys.argv[2] if len(sys.argv)>2 else "Studio"
Done, Passed = threading.Event(), []
Root = UI.GUI(Base=Mode,Width=580,Height=430,Use_Client_Area=True,Port=0,IP="127.0.0.1",HTTPS=False,Error_Log=False)

def _Build():
    def _Run():
        try:
            for Name in Catalog:
                print("Testing",Name,flush=True)
                File = Folder/Name/"Main.py"
                Save_Project(Build(Name,Variant),File)
                Window = Application(Root,Read_Project(File),File.parent,File)
                Panel = getattr(Window.Main,Name)
                _Check(Panel,Name)
                assert not Root._Error,Root._Error[-4:]
                Window.Main.Hide()
                Passed.append(Name)
            print("PASS",Mode,Variant,len(Passed),"templates")
        except Exception:
            traceback.print_exc()
        finally:
            Done.set()
            if Mode=="TK":
                Root.Close()
                Root._App.ExitMainLoop()
    Root.After(400,_Run)

def _Check(Panel,Name):
    if Name in ("Loading_Panel","Loading_Overlay","Progress_Panel","Splash_Screen"):
        Panel.Start("Working")
        Panel.Stage("Next",1,2)
        Panel.Cancel()
    elif Name=="Task_Manager":
        Panel.Advance()
        Panel.Cancel()
    elif Name in ("Login_Form","Registration_Form","Password_Change","PIN_Access","User_Profile"):
        assert not Panel.Submit()
        for Key in Panel.Get_Values():
            getattr(Panel,Key).Set({"Email":"example@test.com","PIN":"1234"}.get(Key,"12345678"))
        Result = []
        Panel.Bind(**{Panel._Controller.Events[0]:lambda Event:Result.append(Event.value)})
        assert Panel.Submit() and Result
        Panel.Reset()
    elif Name=="Notification_Center":
        Panel.Notify()
        Panel.Clear_All()
    elif Name=="Error_Report":
        Panel.Open("Problem","Sample details")
        Panel.Select_Details()
    elif Name in ("Confirmation","Message_Box","Input_Dialog"):
        Panel.Open()
        Panel.Cancel()
    elif Catalog[Name]=="Navigation":
        Panel.Navigate(2)
    elif Name=="Filter_Panel":
        Panel.Column.Set("ID")
        Panel.Low.Set("2")
        assert Panel.Search()==[{"ID":2},{"ID":3}]
        Panel.Reset()
    elif Name=="Preferences_Editor":
        Panel.Preference.Set("Mode")
        Panel.Setting.Set("Live")
        Panel.Apply()
        assert "Live" in Panel.Summary.Get()
        Panel.Remove_Key()
        assert "Live" not in Panel.Summary.Get()
    elif Name=="Data_Browser":
        Panel.Sort()
        Panel.Next_Page()
    elif Name=="Record_Manager":
        Panel.Key_Field.Set("123")
        Panel.Save_Record()
        Panel.Read_Record()
        Panel.Delete_Record()
    elif Name in ("CSV_Manager","JSON_Editor","Code_Editor_Panel","Data_Inspector"):
        assert Panel.Validate()
        from unittest.mock import patch
        with patch.object(type(Root),"Folder",return_value=str(Folder)), patch.object(type(Root),"Download") as Download:
            Panel.Save_Copy()
            Download.assert_called_once()
    elif Name in ("Trend_Viewer","Live_Chart"):
        Panel.Add_Sample(5)
        Panel.Toggle()
        Panel.Toggle()
    elif Name in ("Statistics_Panel","Dashboard_Grid"):
        Panel.Set_Data([1,2,3])
    elif Name in ("Activity_Timeline","Log_Viewer","Alarm_Manager","Process_Viewer","System_Monitor"):
        Panel.Add_Line("Record")
        assert "Record" in Panel.Output.Get()
        Panel.Clear_All()
    elif Name=="Equipment_Status":
        Panel.Fault()
    elif Name in ("Sensor_Card","Production_Counter","Metric_Card"):
        Panel.Increment()
    elif Name=="Media_Controller":
        Panel.Forward()
        Panel.Stop()
    elif Catalog[Name]=="Files":
        Panel.Load([str(Source_Root/"Docs"/"Images"/"Template_Preview.png")])
        Panel.Advance()
        Panel.Remove_File()
    elif Name=="Theme_Settings":
        Panel.Dark()
        Panel.Light()
    elif Name=="About_Panel":
        Panel.Config(Product="Test")
        assert Panel.Title.Get()=="Test"
    else:
        Panel.Apply()

Root.Page(_Build)
with TemporaryDirectory(dir=Source_Root/"Temp") as Directory:
    Folder = Path(Directory)
    if Mode=="TK":
        Root.Start()
    else:
        Server = Root.Serve()
        try:
            with Client(Server.url):
                assert Done.wait(90)
        finally:
            Server.stop()
assert len(Passed)==len(Catalog)

