"""WB handshake, client isolation and teardown with disposable local sessions."""

from contextlib import ExitStack
import json
from pathlib import Path
import sys
import time
from unittest.mock import Mock, patch
import urllib.request
from websockets.sync.client import connect

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import UI
UI.X_Platform.Select("WB")
from UI.X_Platform import Toolkit

def _Wait(Check):
    Deadline = time.monotonic()+8
    while not Check():
        assert time.monotonic()<Deadline,"WB state change timed out"
        time.sleep(.025)

def _Window():
    Toolkit.App()
    return UI.GUI(Base="WB",IP="127.0.0.1",Port=0,HTTPS=False,Theme_Mode="Auto",Width=640,Height=400)

def _Connect(Stack, Server, Dark=False, Cookie=None, Key=None):
    if Cookie is None:
        with urllib.request.urlopen(Server.url,timeout=10) as Response:
            Cookie = Response.headers["Set-Cookie"].split(";")[0]
    Host = Server.url.split("/")[2]
    Socket = Stack.enter_context(connect("ws://"+Host+"/_socket",origin="http://"+Host,additional_headers={"Cookie":Cookie},proxy=None,close_timeout=1))
    Socket.send(json.dumps(dict(width=640,height=400,dark=Dark,resume=Key)))
    Socket.recv(timeout=10)
    return Socket,Cookie

def _Admission():
    from websockets.exceptions import InvalidStatus
    Root = _Window()
    Root.Page(lambda:None)
    Server = Root.Serve()
    try:
        with urllib.request.urlopen(Server.url,timeout=10) as Response:
            Cookie = Response.headers["Set-Cookie"]
        assert "HttpOnly" in Cookie and "SameSite=Strict" in Cookie and Cookie.startswith("Gluonix")
        Host = Server.url.split("/")[2]
        for Origin, Header in (("https://example.invalid",Cookie.split(";")[0]), ("http://"+Host,"")):
            try:
                with connect("ws://"+Host+"/_socket",origin=Origin,additional_headers={"Cookie":Header},proxy=None):
                    raise AssertionError("Unexpected browser admission")
            except InvalidStatus as Error:
                assert Error.response.status_code == 403
        assert not Server.clients
    finally:
        Server.stop()

def _Unclaimed():
    Root = _Window()
    Root.Create()
    Server = Root.Serve()
    Application = Root._App
    assert Application.running
    Server.stop()
    Server.stop()
    assert not Application.running and not Server.clients
    Late = Mock()
    Late.recv.return_value = "{}"
    with patch("UI.X_Server.active",return_value=True):
        Server.connect(Late)
    Late.close.assert_called_once_with(1001,"Server stopped")

def _Clients(Stack):
    Root = _Window()
    def _Build():
        Root.Field = UI.Entry(Root,Value="unchanged",Background="#ABCDEF").Create()
        Root.Caption = UI.Label(Root,Top=50,Theme_Tokens={"Foreground":"Primary"}).Create()
    Root.Page(_Build)
    Server = Root.Serve()
    try:
        First,Cookie = _Connect(Stack,Server,True)
        Key,App = next(iter(Server.clients.items()))
        Second,Other_Cookie = _Connect(Stack,Server,False)
        Other = next(Value for Value in Server.clients.values() if Value is not App)
        assert App.gui.Inspect()["Theme"]=="Dark" and Other.gui.Inspect()["Theme"]=="Light"
        assert App.gui._File_Clipboard is not Other.gui._File_Clipboard and App.gui._Popups is not Other.gui._Popups
        assert App.gui.Caption._Foreground!=Other.gui.Caption._Foreground
        First.send(json.dumps([dict(k="appearance",dark=False)]))
        _Wait(lambda:App.gui.Inspect()["Theme"]=="Light")
        assert App.gui.Field._Background=="#ABCDEF" and App.gui.Field._Value=="unchanged"
        Server._Release(Key,Other)
        assert Server.clients[Key] is App and Other.running
        First.close()
        _Wait(lambda:not App.connected)
        First,Cookie = _Connect(Stack,Server,True,Cookie,Key)
        assert Server.clients[Key] is App and App.gui.Inspect()["Theme"]=="Dark"
        Second.close()
        _Wait(lambda:not Other.connected)
        assert not App.errors and not Other.errors
    finally:
        Server.stop()
    _Wait(lambda:not Server.clients)
    assert not App.running and not Other.running
    First.close()

_Admission()
_Unclaimed()
with ExitStack() as Stack:
    _Clients(Stack)
print("PASS WB unclaimed, late hello, two clients, live preference update, reconnect and shutdown")
