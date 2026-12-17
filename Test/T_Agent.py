"""Real MCP stdio session, live Designer and disposable projects. Run once per backend."""

import asyncio
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from T_Launches import Source_Root, Client
import Designer
import UI
from Lib.L_Project import Read_Project

Backend = sys.argv[1]
Done = threading.Event()
Passed = []
Frames = []

async def _Read_Preview(Runner, Stack, Text):
    Deadline = time.monotonic() + 18
    while time.monotonic() < Deadline:
        for Message in Runner.Drain():
            if Message.startswith("Listening at "):
                Stack.enter_context(Client(Message.split()[-1], Drain=True))
            if Message.startswith("Probe " + Text + " "):
                return int(Message.split()[-1])
            if "Traceback" in Message or "Error" in Message:
                raise AssertionError(Message)
        await asyncio.sleep(.05)
    raise AssertionError("Preview did not show " + Text)

async def _Exercise(Session, Runner):
    async def _Call(Tool, Error="", **Arguments):
        Result = await Session.call_tool(Tool, Arguments)
        Is_Error = Result.is_error if hasattr(Result, "is_error") else Result.isError
        if Error:
            assert Is_Error and Error.lower() in Result.content[0].text.lower(), Result
            return
        assert not Is_Error, Result
        return Result.structured_content if hasattr(Result, "structured_content") else Result.structuredContent
    await Session.initialize()
    Tools = await Session.list_tools()
    assert len(Tools.tools) == 9
    First = await _Call("inspect_designer")
    assert First["permission"] == "Inspect"
    await _Call("new_app", "enable editing", revision=First["revision"], title="Blocked")
    Promote.set()
    while not Editing.is_set():
        await asyncio.sleep(.05)
    State = await _Call("inspect_designer")
    with ExitStack() as Stack:
        Start = await _Read_Preview(Runner, Stack, "Water tracker")
        Preview = await _Call("edit_screen",revision=State["revision"],screen="Main",
                              widgets=[dict(path="Main.Title",properties=dict(Value="Running"))])
        Changed = await _Read_Preview(Runner, Stack, "Running")
        State = await _Call("undo_edit",revision=Preview["revision"])
        assert await _Read_Preview(Runner, Stack, "Water tracker") > Changed > Start
    Runner.Stop()
    New = await _Call("new_app", title="Probe", revision=State["revision"])
    assert "Value" in (await _Call("widget_catalog", kind="Label"))["properties"]
    Bad = dict(path="Main.Bad", kind="Button", properties=dict(Width=-1))
    Label = dict(path="Main.Caption", kind="Label", properties=dict(Value="Live"))
    await _Call("edit_screen","negative", revision=New["revision"], screen="Main", widgets=[Label,Bad])
    assert not (await _Call("inspect_designer"))["widgets"]
    Added = await _Call("edit_screen", revision=New["revision"], screen="Main", widgets=[Label])
    await _Call("save_app","Save access",revision=Added["revision"])
    await _Call("edit_screen","stale", revision=New["revision"], screen="Main", widgets=[Label])
    await _Call("edit_source","Python line", revision=Added["revision"], source="main.py", python="def !")
    await asyncio.sleep(.2)
    assert ("Main", "Live") in Frames, Frames
    Updated = await _Call("edit_screen", revision=Added["revision"], screen="Main",
                          widgets=[dict(path="Main.Caption",properties=dict(Value="Changed"))])
    await asyncio.sleep(.25)
    assert ("Main", "Changed") in Frames, Frames
    Restored = await _Call("undo_edit", revision=Updated["revision"])
    assert Restored["revision"] == Added["revision"]
    await _Call("navigate", screen="Main", path="Main.Caption", mode="Split")
    Code = "raise RuntimeError('Must remain inert')\n"
    Edited = await _Call("edit_source", source="Screens/Main.py", python=Code, revision=Restored["revision"])
    assert (await _Call("inspect_designer", source="Screens/Main.py"))["python"] == Code
    Other = await _Call("edit_screen", revision=Edited["revision"], screen="Other", create=True,
                        widgets=[dict(path="Other.Send",kind="Button",events=dict(On_Click="Missing"))])
    assert Other["screen"] == "Other"
    assert (await _Call("audit_design"))["undefined_handlers"] == ["Missing"]
    await _Call("edit_screen", revision=Other["revision"], screen="Other", remove=["Other.Send"])
    await _Call("navigate",screen="Main",mode="Design")
    Allow_Save.set()
    while not Saving.is_set():
        await asyncio.sleep(.05)
    Current = await _Call("inspect_designer")
    Saved = await _Call("save_app",revision=Current["revision"])
    assert Saved["saved"] and not Saved["dirty"]
    Project = Folder/"Probe"/"Main.py"
    assert Read_Project(Project)["screens"][0]["code"] == Code
    Screen = Project.parent/"Screens"/"Main.py"
    Screen.write_text(Screen.read_text(encoding="utf-8")+"# outside edit\n",encoding="utf-8")
    await _Call("save_app","Save failed",revision=Saved["revision"])
    assert "outside edit" in Screen.read_text(encoding="utf-8")
    Disconnect.set()
    while Ticket.exists():
        await asyncio.sleep(.05)
    await _Call("inspect_designer","unavailable")

async def _Run(Runner):
    Parameters = StdioServerParameters(command=sys.executable, args=["-B","-m","App.A_MCP","--session",str(Ticket)],cwd=Source_Root)
    async with stdio_client(Parameters) as Streams:
        async with ClientSession(*Streams) as Session:
            await asyncio.wait_for(_Exercise(Session, Runner), 65)

def _Client(Runner):
    try:
        asyncio.run(_Run(Runner))
        Passed.append(True)
    except Exception:
        traceback.print_exc()
    finally:
        Done.set()

def _Build(View):
    def _Watch():
        if Done.is_set() or time.monotonic() > Deadline:
            View._Stop_Agent()
            if Backend == "TK":
                View._Root.Close()
                View._Root._App.ExitMainLoop()
            return
        if Promote.is_set() and not Editing.is_set():
            View._Start_Agent("Edit", Ticket)
            Editing.set()
        if Allow_Save.is_set() and not Saving.is_set():
            View._Start_Agent("Save", Ticket)
            Saving.set()
        if Disconnect.is_set() and View._Agent:
            View._Stop_Agent()
        for Node in View._Page["nodes"]:
            if Node["name"] == "Caption" and Node["id"] in View._Items:
                Frames.append((View._Page["name"], View._Items[Node["id"]].Get()))
        View._Root.After(40, _Watch)
    # Only this trusted fixture is launched. Agent-authored text must remain inert.
    View._Document["code"] += """
def On_Ready(Root):
    Root.State["ticks"] = 0
    def _Tick():
        Root.State["ticks"] += 1
        print("Probe", Root.Main.Title.Get(), Root.State["ticks"], flush=True)
        Root.After(100, _Tick)
    _Tick()
"""
    View._Live_Properties = True
    View._Running_Tab = View._Recovery
    View._Runner.Start(View._Document, None, Folder, Backend)
    View._Start_Agent("Inspect", Ticket)
    View._Root.After(100, _Watch)
    threading.Thread(target=_Client,args=(View._Runner,),daemon=True).start()

with tempfile.TemporaryDirectory(dir=Source_Root/"Temp") as Work:
    Folder = Path(Work)
    Ticket = Folder/"session.json"
    Promote, Editing, Allow_Save, Saving, Disconnect = [threading.Event() for Index in range(5)]
    Deadline = time.monotonic()+75
    if Backend == "TK":
        Designer.Launch("TK",Folder,Browser=False,On_Build=_Build)
    else:
        Root = UI.GUI(Base="WB",Width="100%",Height="100%",IP="127.0.0.1",Port=0,HTTPS=False)
        from App.A_Workspace import Workspace
        Root.Page(lambda:_Build(Workspace(Root,Backend,Folder,Browser=False)))
        Server = Root.Serve()
        try:
            with Client(Server.url,Drain=True):
                assert Done.wait(75)
        finally:
            Server.stop()
    assert Passed and not Ticket.exists()
    print("PASS",Backend,"MCP permissions, running preview, active controls, undo, code, navigation, save conflict and disconnect")
