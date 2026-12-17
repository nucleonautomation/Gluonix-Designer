"""Validate worker events with inert compiler stand-ins and disposable source files."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch
from App.A_Build_Progress import Build_Progress, Read_Progress
from App.A_Build_Worker import _Analyze, _Transform
from App.A_Matches import Search, Options
from App.A_Native import Native_Build
from App.A_Progress import Activity, Elapsed
from App.A_Symbols import Project_Index
from Lib.L_Project import Create_Project, Project_Sources

class Progress_Tests(unittest.TestCase):
    def setUp(self):
        Root = Path(__file__).resolve().parents[1]/"Temp"
        Root.mkdir(exist_ok=True)
        Folder = tempfile.TemporaryDirectory(dir=Root)
        self.addCleanup(Folder.cleanup)
        self._Work = Path(Folder.name)
        self._Output = io.StringIO()

    def _Updates(self):
        return [Data for Line in self._Output.getvalue().splitlines() if (Data:=Read_Progress(Line))]

    def test_timing_and_cancel(self):
        self.assertEqual(Elapsed(3672.6),"1:01:12")
        Stop = Event()
        Job = Activity("Find","Demo","Searching",False,Stop.set)
        self.assertFalse(Job.Visible())
        Job.Report("Searching","Test.py",1,3)
        self.assertEqual(Job._Progress.Percent(),33)
        Job.Stop()
        self.assertTrue(Stop.is_set())
        Job.Finish("Process exited")
        Job.Report("Late result","",3,3)
        self.assertEqual(Job._State,"Cancelled")
        self.assertEqual(Job._Progress.Done,1)
        self.assertIsNone(Read_Progress("GLUONIX_BUILD_PROGRESS [1,2,3,4,5]"))
        self.assertIsNone(Read_Progress('GLUONIX_BUILD_PROGRESS ["ok","x",7,4,0]'))
        self.assertIsNone(Read_Progress("GLUONIX_BUILD_PROGRESS not JSON"))

    def test_counts(self):
        Files = {"A.py":"def A(): pass\n","B.py":"# One\n","D.txt":"# One"}
        Job = Activity("Search","Demo","Queued",False,None)
        Hits = Search(Files,Options("One",Filter="*.py"),Report=Job.Report)
        self.assertEqual((len(Hits),Job._Progress.Done,Job._Progress.Total),(1,2,2))
        Index = Project_Index().Update(Files,Report=Job.Report)
        Files["A.py"] += "# Changed\n"
        Index.Update(Files,Report=Job.Report)
        self.assertEqual((Job._Progress.Cached,Job._Progress.Total),(2,3))

    def test_analysis(self):
        Document = Create_Project()
        Document["scripts"] = [{"name":"Count.py","code":"raise AssertionError()"}]
        Files = Project_Sources(Document)
        with patch.dict(sys.modules,{"PyCeler":SimpleNamespace(Analyze=lambda File:[])}),redirect_stdout(self._Output):
            _Analyze(Document,self._Work,Build_Progress(Files))
        Updates = self._Updates()
        self.assertEqual([Row[2] for Row in Updates if Row[0]=="Processed"],list(range(1,len(Files)+1)))
        self.assertEqual(Updates[-1][2:],[len(Files),len(Files),0])

    def test_mixed_profile(self):
        Document = Create_Project()
        Document["scripts"] = [{"name":"Fast.py","code":"pass"}]
        Stage = self._Work/"Stage"
        (Stage/"Scripts").mkdir(parents=True)
        (Stage/"Screens").mkdir()
        for Name in Project_Sources(Document):
            Source = Name if Name.startswith("Screens/") else "Main.py" if Name=="main.py" else "Scripts/"+Name
            (Stage/Source).touch()
        Profile = {"files":{"main.py":"Bytecode","Scripts/Fast.py":"PyCeler"},"packager":"Folder"}
        Job = Build_Progress(Profile["files"])
        with redirect_stdout(self._Output),patch("App.A_Build_Worker._Bytecode",side_effect=lambda File:File),patch("App.A_Build_Worker.Optimize",return_value="mock"):
            _Transform(Document,Stage,self._Work,Profile,Job)
            Job.Check()
        self.assertEqual(self._Updates()[-1][2:],[2,2,0])
        self.assertIn(["Optimizing with PyCeler","Scripts/Fast.py",1,2,0],self._Updates())

    def test_parallel_and_cache(self):
        Stage = self._Work/"Stage"
        (Stage/"Code").mkdir(parents=True)
        (Stage/"Runtime").mkdir()
        Files = ["Main.py","Runtime/Other.py"]
        Tasks = [("Main",Stage/"Code/Main.py","Combined",False,True),("Other",Stage/"Runtime/Other.py","Combined",False,False)]
        for Item in Tasks:
            Item[1].write_text("pass",encoding="utf8")
        Profile = {"clean":False,"cache":str(self._Work/"Cache")}
        def _Object(Inputs, **Options):
            File = Path(Inputs[0]).with_suffix(".txt")
            File.write_text("placeholder",encoding="utf8")
            return [str(File)]
        def _Link(Objects, File, **Options):
            self.assertEqual(len(Objects),2)
            Path(File).write_text("placeholder",encoding="utf8")
        Compiler = SimpleNamespace(compiler_type="test",compile=_Object,link_shared_object=_Link)
        Tools = {"Cython":SimpleNamespace(__version__="test"),"Cython.Compiler":SimpleNamespace(Options=SimpleNamespace()),
                 "Cython.Compiler.Main":SimpleNamespace(CompilationOptions=lambda *Args,**Keys:None,default_options={},
                    compile=lambda *Args,**Keys:SimpleNamespace(num_errors=0)),
                 "setuptools":SimpleNamespace(Distribution=lambda:None),
                 "setuptools.command.build_ext":SimpleNamespace(build_ext=lambda Value:SimpleNamespace(ensure_finalized=lambda:None,library_dirs=[])),
                 "setuptools._distutils.ccompiler":SimpleNamespace(new_compiler=lambda:Compiler),
                 "setuptools._distutils.sysconfig":SimpleNamespace(customize_compiler=lambda Value:None)}
        with patch.dict(sys.modules,Tools),redirect_stdout(self._Output):
            for Attempt in range(2):
                Job = Build_Progress(Files)
                Native_Build(Tasks,Stage,self._Work,Profile,Job)
                Job.Check()
        self.assertEqual([Row[2:] for Row in self._Updates() if Row[0]=="Processed"],[[1,2,0],[2,2,0]])
        self.assertEqual(self._Updates()[-1][2:],[2,2,2])
