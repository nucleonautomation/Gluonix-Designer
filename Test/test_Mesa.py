"""Exercise graphics choices and offline exports without fetching or loading external drivers."""

import hashlib
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from Lib.L_Preview import Export_Project
from Lib.L_Project import Create_Project, Read_Project
from UI import X_Mesa as Mesa

class Graphics(unittest.TestCase):
    def setUp(self):
        Temporary = Path(__file__).resolve().parents[1]/"Temp"
        Temporary.mkdir(exist_ok=True)
        Stack = ExitStack()
        self.addCleanup(Stack.close)
        self._Folder = Path(Stack.enter_context(tempfile.TemporaryDirectory(dir=Temporary))).resolve()
        Stack.enter_context(patch.dict(os.environ, GLUONIX_HOME=str(self._Folder/"Home"), NATIVE_MESA=""))
        Stack.enter_context(patch.object(Mesa, "Host", return_value="Linux"))
        self._Content = b"fixture"
        self._Files = {"Mesa.conda":("https://example.invalid/", hashlib.sha256(self._Content).hexdigest())}
        Stack.enter_context(patch.object(Mesa, "_Packages_For", return_value=self._Files))

    def test_Automatic(self):
        with patch.object(Mesa, "Probe", return_value="4.6 Hardware"), patch.object(Mesa, "Prepare") as Prepare:
            self.assertEqual(Mesa.Resolve(self._Folder), (None, "4.6 Hardware", None))
            Prepare.assert_not_called()
        (self._Folder/"Graphics/Linux").mkdir(parents=True)
        with patch.object(Mesa, "Probe", side_effect=[RuntimeError("No GPU"),"4.6 llvmpipe"]):
            with patch.object(Mesa, "Prepare", return_value=self._Folder) as Prepare:
                self.assertEqual(Mesa.Resolve(self._Folder),(self._Folder, "4.6 llvmpipe", None))
                Prepare.assert_called_once_with("Linux",self._Folder/"Graphics/Linux")

    def test_Modes(self):
        Mesa.Configure("Software")
        with patch.object(Mesa, "Probe") as Probe:
            Choice = Mesa.Resolve()
            Probe.assert_not_called()
        self.assertTrue(Mesa.Offer(Choice))
        Mesa.Configure("Automatic", True)
        self.assertFalse(Mesa.Offer(Choice))
        Mesa.Configure("Hardware")
        with patch.object(Mesa, "Probe", side_effect=RuntimeError("No GPU")):
            self.assertEqual(Mesa.Resolve()[2],"No GPU")
            self.assertFalse(Mesa.Offer(Choice))
        with self.assertRaises(ValueError):
            Mesa.Configure("Other")
        with self.assertRaises(ValueError):
            Mesa.Install("../other")

    def test_Cache_And_Export(self):
        Document = Create_Project()
        def _Download(Address, File, Digest):
            File.write_bytes(self._Content)
        with patch.object(Mesa, "_Download", side_effect=_Download) as Download:
            for Include in (True,False):
                File = Export_Project(Document, None, self._Folder, Include_Runtime=Include, Mesa_Targets=("Linux","Windows"))
                self.assertEqual((File/"Runtime").exists(), Include)
                self.assertEqual(Read_Project(File),Document)
                for Target in Mesa.Versions:
                    self.assertEqual((File/"Graphics"/Target/"Mesa.conda").read_bytes(), self._Content)
            self.assertEqual(Download.call_count,2)
        Mesa.Remove("Linux")
        self.assertFalse(Mesa.Installed("Linux"))
        self.assertTrue(Mesa.Installed("Windows"))
        with patch.object(Mesa,"_Download",side_effect=AssertionError("Unexpected network")):
            Mesa.Install("Linux", File/"Graphics/Linux")
        self.assertTrue(Mesa.Installed("Linux"))

    def test_Integrity(self):
        Pack = self._Folder/"Bundle"
        Pack.mkdir()
        (Pack/"Mesa.conda").write_bytes(self._Content)
        Mesa.Install("Linux", Pack)
        (Pack/"Mesa.conda").write_bytes(b"damaged")
        with self.assertRaises(ValueError):
            Mesa.Install("Linux", Pack, Refresh=True)
        self.assertEqual((Mesa.Install("Linux")/"Mesa.conda").read_bytes(), self._Content)
        Destination = self._Folder/"Failed"
        with patch.object(Mesa,"_Download",side_effect=OSError("Offline")):
            with self.assertRaises(OSError):
                Export_Project(Create_Project(),None,self._Folder,Destination,Mesa_Targets=("Windows",))
        self.assertFalse(Destination.exists())
