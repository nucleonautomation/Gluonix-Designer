"""Offline boundaries for local agent connections and browser storage."""

from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
import base64
import json
import tempfile

from App.A_Agent_Link import Agent_Link, Exchange
from UI.X_Sessions import Sessions
from UI.X_Web_Access import Browser_TLS

class Agent_Tests(TestCase):
    def setUp(self):
        Root = Path(__file__).resolve().parents[1]/"Temp"
        Root.mkdir(exist_ok=True)
        Work = tempfile.TemporaryDirectory(dir=Root)
        self.addCleanup(Work.cleanup)
        self._Folder = Path(Work.name)

    def test_Wrong_Identity(self):
        Ticket = self._Folder/"access.json"
        Link = Agent_Link("Inspect", object(), Ticket)
        self.addCleanup(Link.Close)
        Other = self._Folder/"other.json"
        Other.write_text(json.dumps(dict(json.loads(Ticket.read_bytes()),key="00"*32)),encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "identity changed"):
            Exchange("inspect",{},Other)
        self.assertTrue(Link._Pending.empty())
        Link.Close()
        self.assertFalse(Ticket.exists())

    def test_Upload_Batch(self):
        Window = Sessions()
        Window._init_sessions()
        Window._Upload_Limit = 8
        Window._App = Mock()
        Window._workspace = lambda:self._Folder
        Encoded = base64.b64encode(b"hello").decode()
        for Name in ("../outside","two","LPT1.txt","bad."):
            Window._App.ask.return_value = [("one",Encoded),(Name,Encoded)]
            with self.assertRaises(ValueError):
                Window._pick(True,"",False,5)
            self.assertFalse(Window._uploads)
            self.assertFalse(list(self._Folder.iterdir()))
        Window._App.ask.return_value = [("one",Encoded)]
        Path_Name, = Window._pick(False,"",False,5)
        self.assertEqual(Path(Path_Name).read_bytes(), b"hello")

    def test_Generated_Identity(self):
        try:
            import cryptography
        except ImportError:
            self.skipTest("Optional TLS dependency unavailable")
        self.assertTrue(cryptography)
        Window = SimpleNamespace(_IP="127.0.0.1",_Certificate_Hosts=(),_Certificate_Path=self._Folder,
                                 _Certificate=None,_Private_Key=None,_Require_HTTPS=True)
        self.assertTrue(Browser_TLS(Window))
        Bundle, = self._Folder.glob("gluonix-*.pem")
        Time = Bundle.stat().st_mtime_ns
        self.assertTrue(Browser_TLS(Window))
        self.assertEqual(Bundle.stat().st_mtime_ns,Time)
