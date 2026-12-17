"""Exercise the Fieldwork project with SQLite, native events and real browser input."""

import argparse
import csv
import json
import os
import re
import runpy
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

Source_Root = Path(__file__).resolve().parents[1]
Project = Source_Root / "Program/Fieldwork/Main.py"
sys.path.insert(0, str(Source_Root))

def _Database_Check(Database, Orders=60000, Activity=60000):
    with sqlite3.connect(Database) as Connection:
        Counts = dict(sites=250, people=5000, assets=25000, inventory=15000, orders=Orders, activity=Activity)
        for Table, Count in Counts.items():
            assert Connection.execute(f"SELECT count(*) FROM {Table}").fetchone()[0] == Count, Table
        assert Connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not Connection.execute("PRAGMA foreign_key_check").fetchall()
    return sum(Counts.values())

def _Report_Check(Folder, Total):
    Reports = list(Folder.glob("Fieldwork_Report_*.csv"))
    assert len(Reports) == 1, Reports
    with Reports[0].open(encoding="utf-8-sig", newline="") as Stream:
        Rows = list(csv.DictReader(Stream))
    assert len(Rows) >= 12 and sum(int(Row["Orders"]) for Row in Rows) == Total, Rows

def _Data(Folder):
    from Lib.L_Project import Read_Project, Save_Project
    Document = Read_Project(Project)
    assert len(Document["screens"]) == 8
    assert sum(len(Page["nodes"]) for Page in Document["screens"]) == 235
    Copy = Folder / "Round_Trip/Main.py"
    Save_Project(Document, Copy)
    assert Read_Project(Copy) == Document
    Database = Folder / "Fieldwork.sqlite3"
    assert not Database.exists(), "Opening and saving a design executed application Python"
    Scope = runpy.run_path(str(Project.parent / "Scripts/Data.py"))
    Initialize = Scope["_Initialize_Store"]
    Started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as Workers:
        assert all(Path(Item) == Database for Item in Workers.map(lambda Index: Initialize(), range(4)))
    Count = _Database_Check(Database)
    print(f"PASS inert save/reopen and four simultaneous initializers, {Count:,} records in {time.perf_counter() - Started:.2f}s")
    Search = Scope["_Search_Rows"]
    for Screen, Expected in (("Assets", 25000), ("Inventory", 15000), ("People", 5000), ("Sites", 250), ("Activity", 60000)):
        Total, Offset, Rows = Search(Database, Screen, "", None, 999999)
        assert Total == Expected and Offset + len(Rows) == Total and Rows[-1][0] == 1
    assert Search(Database, "Work_Orders", "%", None, 0)[0] == 0
    assert Search(Database, "Work_Orders", "' OR 1=1 --", None, 0)[0] == 0
    assert Search(Database, "Work_Orders", "123", None, 0)[2][0][0] == 123
    Status_Total = sum(Search(Database, "Work_Orders", "", Status, 0)[0] for Status in Scope["Order_States"])
    assert Status_Total == 60000
    Latencies = []
    for Index in range(60):
        Start = time.perf_counter()
        Count, Offset, Rows = Search(Database, "Work_Orders", "inspection" if Index % 3 == 0 else "", None, 16 * Index)
        assert Count >= 8000 and Offset == 16 * Index and len(Rows) == 16
        Latencies.append((time.perf_counter() - Start) * 1000)
    Latencies.sort()
    print(f"PASS pagination and status filters, 60 queries, median {Latencies[29]:.1f} ms, p95 {Latencies[56]:.1f} ms")
    Write = Scope["_Write_Order"]
    Adjust = Scope["_Adjust_Stock"]
    New = Write(Database, None, None, "Concurrent test", "Open", "High", "1", "1", "1")
    assert New == 60001
    for Operation, Expected in (
        (lambda: Write(Database, New, 1, "Wrong asset", "Open", "High", "1", "2", ""), "different site"),
        (lambda: Write(Database, New, 1, "Invalid transition", "Completed", "High", "1", "1", ""), "cannot move"),
        (lambda: Adjust(Database, 1, 1, "-100", "Invalid deduction"), "Only 19"),
    ):
        try:
            Operation()
        except ValueError as Error:
            assert Expected in str(Error), Error
        else:
            raise AssertionError(Expected)
    def _Concurrent(Index):
        try:
            return Adjust(Database, 1, 1, "+3", f"Count check {Index}")
        except ValueError as Error:
            assert "changed in another window" in str(Error)
            return None
    with ThreadPoolExecutor(max_workers=8) as Workers:
        Results = list(Workers.map(_Concurrent, range(8)))
    assert Results.count(22) == 1 and Results.count(None) == 7, Results
    assert _Database_Check(Database, 60001, 60002) == 165253
    print("PASS stock transaction, one winning concurrent write, seven conflicts, invalid changes rolled back")

def _Pointer(Control, X=10, Y=10):
    Window = Control.native if hasattr(Control, "native") else Control.Widget().native
    Window.update_idletasks()
    Window.event_generate("<ButtonPress-1>", x=X, y=Y)
    Window.event_generate("<ButtonRelease-1>", x=X, y=Y)

def _Native(Folder, File):
    from Lib.L_Project import Read_Project
    from Lib.L_Runtime import Run
    Passed = []
    Started = time.perf_counter()
    def _Build(App):
        def _Exercise():
            try:
                if not App.State.get("Database"):
                    assert time.perf_counter() - Started < 30, App.Overview.Feedback.Get()
                    App.After(100, _Exercise)
                    return
                assert App.Overview.Summary.Orders.Number.Get() == "60,000"
                print(f"TK first usable dashboard {time.perf_counter() - Started:.2f}s", flush=True)
                _Native_Actions(App)
                assert not App.Root._Error, App.Root._Error
                Passed.append(True)
            except Exception:
                traceback.print_exc()
            if Passed or App.State.get("Database") or time.perf_counter() - Started >= 30:
                App.Close()
        App.After(100, _Exercise)
    Run(Read_Project(File), "TK", File.parent, Browser=False, On_Build=_Build)
    assert Passed
    Count = _Database_Check(Folder / "Fieldwork.sqlite3", 60001, 60003)
    _Report_Check(Folder, 60001)
    print(f"PASS native workspace, orders, stock, directories, audit, report and database integrity ({Count:,} rows)")

def _Native_Actions(App):
    Overview = App.Overview
    _Pointer(Overview.Navigation.Go_Work_Orders)
    Orders = App.Work_Orders
    assert App.Active == "Work_Orders" and Orders.Listing.Results.Get(0, 0) == "60000"
    _Pointer(Orders.Listing.Next)
    assert Orders.Listing.Results.Get(0, 0) == "59984", (Orders.Listing.Page_Label.Get(), App.Screen_State["Work_Orders"]["Offset"])
    Orders.Tools.Query.Set("Quarterly")
    Orders.Tools.Filter.Set("Open")
    _Pointer(Orders.Tools.Search)
    assert "Quarterly" in Orders.Listing.Results.Get(0, 1) and Orders.Listing.Results.Get(0, 2) == "Open"
    Orders.Tools.Query.Set("unsent search draft")
    _Pointer(Orders.Listing.Next)
    assert "Quarterly" in Orders.Listing.Results.Get(0, 1) and Orders.Listing.Results.Get(0, 2) == "Open"
    _Pointer(Orders.Tools.New)
    Detail = Orders.Detail
    Detail.Title_Input.Set("Native compressor inspection")
    Detail.Site_ID.Set("1")
    Detail.Asset_ID.Set("2")
    _Pointer(Detail.Save)
    assert "different site" in Orders.Feedback.Get()
    Detail.Asset_ID.Set("1")
    Detail.Person_ID.Set("1")
    _Pointer(Detail.Save)
    assert Orders.Feedback.Get() == "Saved work order #60,001"
    assert Orders.Listing.Results.Get(0, 1) == "Native compressor inspection"
    Detail.Status.Set("In progress")
    _Pointer(Detail.Save)
    assert Orders.Listing.Results.Get(0, 2) == "In progress"
    _Pointer(Orders.Navigation.Go_Inventory)
    Inventory = App.Inventory
    Inventory.Tools.Query.Set("1")
    _Pointer(Inventory.Tools.Search)
    Grid = Inventory.Listing.Results.Control._Grid.GetGridWindow()
    _Pointer(Grid, X=12, Y=Grid.top + 10)
    assert Inventory.Detail.Stock.Get() == "19 on hand / minimum 13"
    Inventory.Detail.Change.Set("-25")
    Inventory.Detail.Reason.Set("QA overdraw")
    _Pointer(Inventory.Detail.Apply)
    assert Inventory.Feedback.Get() == "Only 19 units are in stock."
    Inventory.Detail.Change.Set("+5")
    Inventory.Detail.Reason.Set("QA receipt")
    _Pointer(Inventory.Detail.Apply)
    assert Inventory.Detail.Stock.Get() == "24 on hand / minimum 13"
    Checks = (("Assets", "25,000"), ("People", "5,000"), ("Sites", "250"), ("Activity", "60,003"), ("Reports", None))
    for Screen, Total in Checks:
        Visible = App.Children[App.Active]
        _Pointer(Visible.Navigation.Children["Go_" + Screen])
        assert App.Active == Screen
        if Total:
            assert App.Children[Screen].Listing.Page_Label.Get().endswith("of " + Total)
    _Pointer(App.Reports.Export)
    assert App.Reports.Feedback.Get().startswith("Saved in the data folder")

def _Browser_Server(File):
    # The CLI and renderer run normally. Poll visible control values on the owning UI thread
    # because Windows rasterizes its browser text and exposes no DOM text nodes for these controls.
    Bundled = File.parent / "Runtime"
    if Bundled.is_dir():
        sys.path.insert(0, str(Bundled))
    from Lib import L_Runtime
    Run = L_Runtime.Run
    Sessions = []
    def _Observe(App):
        Session = object()
        Sessions.append(Session)
        Index = Sessions.index(Session)
        Previous = {}
        def _Snapshot():
            Screen = App.Active
            Page = App.Children[Screen]
            Values = dict(Index=Index, Screen=Screen, Surface=Page.Widget().handle, Feedback=Page.Feedback.Get(),
                          Error=list(App.Root._Error))
            if Screen == "Overview":
                Values["Count"] = Page.Summary.Orders.Number.Get()
            if "Page_Label" in Page.Listing.Children:
                Values["Range"] = Page.Listing.Page_Label.Get()
                Values["First"] = Page.Listing.Results.Get(0, 1)
                Values["Detail"] = Page.Detail.Record_Title.Get()
            if Screen == "Activity":
                Values["Facts"] = Page.Detail.Facts.Get()
            if Screen == "Inventory":
                Values["Stock"] = Page.Detail.Stock.Get()
            if Screen == "Reports":
                Values["Export"] = Page.Export.Widget().handle
            if Screen == "Work_Orders":
                Status = Page.Detail.Status.Control
                Values["Status"] = Status.Get()
                Values["Saved_Status"] = Page.Listing.Results.Get(0, 2)
                if Status._Popup_Visible:
                    Position = Status._Popup.GetScreenPosition()
                    Height = Status._Popup_Size_Info()["Row_Height"]
                    Values["Choice"] = [Position.x + 20, Position.y + 2 * Height + Height // 2 + 1]
            if Values != Previous:
                Previous.clear()
                Previous.update(Values)
                sys.stdout.write("FIELDWORK_VIEW " + json.dumps(Values) + "\n")
                sys.stdout.flush()
        App.Timer(65, _Snapshot, Repeat=True)
    def _Run(Document, Backend, Folder, Port=0, Browser=True, On_Build=None, Debug=False):
        return Run(Document, Backend, Folder, Port, Browser, _Observe, Debug)
    L_Runtime.Run = _Run
    sys.argv = [str(File), "--base", "WB", "--no-browser"]
    runpy.run_path(str(File), run_name="__main__")

def _Wait_View(Page, Log, Index=0, **Expected):
    Limit = time.perf_counter() + 12
    Last = {}
    while time.perf_counter() < Limit:
        for Line in reversed(Log.read_text(encoding="utf-8").splitlines()):
            if Line.startswith("FIELDWORK_VIEW ") and Line.endswith("}"):
                Candidate = json.loads(Line.removeprefix("FIELDWORK_VIEW "))
                if Candidate["Index"] == Index:
                    Last = Candidate
                    break
        assert not Last.get("Error"), Last
        if Last and all((Value(Last.get(Key)) if callable(Value) else Last.get(Key) == Value)
                        for Key, Value in Expected.items()):
            _Surface(Page, Last["Surface"]).wait_for(state="visible", timeout=5000)
            return Last
        Page.wait_for_timeout(70)
    raise AssertionError(f"Expected {Expected!r}. Last observed browser view: {Last!r}")

def _Nav(Page, Log, Number, Screen, Session=0, **View):
    Page.bring_to_front()
    Page.mouse.click(80, 132 + 46 * Number)
    return _Wait_View(Page, Log, Session, Screen=Screen, **View)

def _Surface(Page, Handle):
    return Page.locator(f'[data-id="{Handle}"]')

def _Type(Page, X, Y, Text):
    Page.mouse.click(X, Y)
    Page.keyboard.press("Control+a")
    if Text:
        Page.keyboard.insert_text(Text)
    else:
        Page.keyboard.press("Backspace")

def _Browser_Order(Page, Log):
    _Nav(Page, Log, 1, "Work_Orders", Range="1–16 of 60,000")
    Started = time.perf_counter()
    Page.mouse.click(741, 667)
    _Wait_View(Page, Log, Range="17–32 of 60,000")
    print(f"WB first page change {1000 * (time.perf_counter() - Started):.0f} ms", flush=True)
    _Type(Page, 315, 139, "Quarterly")
    Page.mouse.click(543, 139)
    _Wait_View(Page, Log, First=lambda Text: Text.startswith("Quarterly inspection"))
    Page.mouse.click(1089, 138)
    _Wait_View(Page, Log, Detail="New work order")
    _Type(Page, 910, 280, "Browser compressor inspection")
    _Type(Page, 910, 415, "1")
    _Type(Page, 1060, 415, "1")
    Page.mouse.click(986, 538)
    _Wait_View(Page, Log, Feedback="Saved work order #60,001", First="Browser compressor inspection")
    Page.mouse.click(913, 350)
    Choice = _Wait_View(Page, Log, Choice=bool)["Choice"]
    Page.mouse.click(*Choice)
    _Wait_View(Page, Log, Status="In progress")
    Page.mouse.click(986, 538)
    _Wait_View(Page, Log, Feedback="Saved work order #60,001", Saved_Status="In progress")

def _Stock_Select(Page, Log, Session):
    _Nav(Page, Log, 3, "Inventory", Session, Range="1–16 of 15,000")
    _Type(Page, 315, 139, "1")
    Page.mouse.click(543, 139)
    _Wait_View(Page, Log, Session, Range="1–1 of 1")
    Page.mouse.click(275, 228)
    _Wait_View(Page, Log, Session, Stock="19 on hand / minimum 13")

def _Stock_Apply(Page, Change, Reason):
    _Type(Page, 936, 383, Change)
    _Type(Page, 935, 454, Reason)
    Page.mouse.click(979, 509)

def _Serve(File, Folder):
    Log = Folder / "Runtime.log"
    with Log.open("w", encoding="utf-8") as Output:
        Process = subprocess.Popen([sys.executable, "-IBu", str(Path(__file__).resolve()), "_Browser_Server", str(File)],
                                   cwd=Folder, env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                                   stdout=Output, stderr=subprocess.STDOUT)
    Limit = time.perf_counter() + 20
    while Process.poll() is None and time.perf_counter() < Limit:
        Address = re.search(r"Listening at (http://127\.0\.0\.1:\d+/\S*)", Log.read_text(encoding="utf-8"))
        if Address:
            return Process, Address[1], Log
        time.sleep(.05)
    if Process.poll() is None:
        Process.kill()
        Process.wait()
    raise RuntimeError(Log.read_text(encoding="utf-8"))

def _Browser(Folder, File):
    from playwright.sync_api import sync_playwright
    Process, Address, Log = _Serve(File, Folder)
    try:
        with sync_playwright() as Engine:
            Browser = Engine.chromium.launch(headless=True, channel=os.environ.get("BROWSER_CHANNEL") or None)
            Started = time.perf_counter()
            First = Browser.new_page(viewport={"width": 1220, "height": 790})
            Second = Browser.new_page(viewport={"width": 1220, "height": 790})
            Errors = []
            for Page in (First, Second):
                Page.on("pageerror", lambda Error: Errors.append(str(Error)))
                Page.on("console", lambda Message: Errors.append(Message.text) if Message.type == "error" else None)
            try:
                First.goto(Address)
                _Wait_View(First, Log, Feedback="Sample database ready", Count="60,000")
                Second.goto(Address)
                _Wait_View(Second, Log, 1, Feedback="Sample database ready", Count="60,000")
                print(f"WB two usable dashboards {time.perf_counter() - Started:.2f}s", flush=True)
                First.screenshot(path=Folder / "Overview.png")
                First.bring_to_front()
                First.mouse.click(767, 390)
                _Wait_View(First, Log, Screen="Sites", Range="1–1 of 1", Detail=lambda Text: Text.startswith("Record #"))
                _Browser_Order(First, Log)
                First.screenshot(path=Folder / "Work_Orders.png")
                _Stock_Select(First, Log, 0)
                _Stock_Select(Second, Log, 1)
                First.screenshot(path=Folder / "Inventory.png")
                First.bring_to_front()
                _Stock_Apply(First, "+7", "Browser parts receipt")
                _Wait_View(First, Log, Feedback="Stock adjustment saved for part #1", Stock="26 on hand / minimum 13")
                Second.bring_to_front()
                _Stock_Apply(Second, "+2", "Stale browser draft")
                _Wait_View(Second, Log, 1, Feedback=lambda Text: "changed in another window" in Text)
                _Nav(First, Log, 2, "Assets", Range="1–16 of 25,000")
                _Nav(First, Log, 4, "People", Range="1–16 of 5,000")
                _Nav(First, Log, 5, "Sites", Range="1–1 of 1")
                _Type(First, 315, 139, "")
                First.mouse.click(543, 139)
                _Wait_View(First, Log, Range="1–16 of 250")
                _Nav(First, Log, 7, "Activity", Range="1–16 of 60,003")
                First.mouse.click(275, 228)
                _Wait_View(First, Log, Facts=lambda Text: "Browser parts receipt" in Text)
                Reports = _Nav(First, Log, 6, "Reports")
                _Surface(First, Reports["Export"]).click()
                _Wait_View(First, Log, Feedback=lambda Text: Text.startswith("Saved in the data folder"))
                First.screenshot(path=Folder / "Reports.png")
                assert not Errors, Errors
            finally:
                First.screenshot(path=Folder / "Last.png", timeout=5000)
                Browser.close()
    finally:
        Process.terminate()
        Process.wait(timeout=10)
        for Line in Log.read_text(encoding="utf-8").splitlines():
            if not Line.startswith("FIELDWORK_VIEW "):
                print(Line)
    Runtime_Log = Log.read_text(encoding="utf-8")
    assert Runtime_Log.count("Application ready (WB)") == 2, Runtime_Log
    assert "Traceback" not in Runtime_Log and "RuntimeError" not in Runtime_Log, Runtime_Log
    Database = Folder / "Fieldwork.sqlite3"
    Count = _Database_Check(Database, 60001, 60003)
    _Report_Check(Folder, 60001)
    with sqlite3.connect(Database) as Connection:
        assert Connection.execute("SELECT status, revision FROM orders WHERE id=60001").fetchone() == ("In progress", 2)
        assert Connection.execute("SELECT quantity, revision FROM inventory WHERE id=1").fetchone() == (26, 2)
    print(f"PASS browser navigation, entries, picker, paging, reports, audit and two-session conflict ({Count:,} rows)")

def _Designer(Folder, Backend):
    import Designer
    import UI
    from Lib.L_Project import Read_Project, Save_Project
    from T_Launches import Client, _Verify
    Scratch = Folder / "Workspace"
    Scratch.mkdir()
    Copy = Scratch / "Fieldwork/Main.py"
    Original = Read_Project(Project)
    Save_Project(Original, Copy)
    Done = threading.Event()
    Passed = []
    def _Build(Workspace_View):
        def _Exercise():
            try:
                assert Workspace_View._Document == Original
                assert not (Folder / "Fieldwork.sqlite3").exists()
                for Index, Screen in enumerate(Original["screens"]):
                    Workspace_View._Navigate(Index, "Design")
                    assert Workspace_View._Page["name"] == Screen["name"]
                    assert all(Node["id"] in Workspace_View._Items for Node in Screen["nodes"])
                assert not Workspace_View._Root._Error, Workspace_View._Root._Error
                for Target in ("TK", "WB"):
                    Data = Folder / Target
                    os.environ["FIELDWORK_DATA"] = str(Data)
                    Workspace_View._Change_Target(Target)
                    Workspace_View._Run()
                    _Verify(Workspace_View._Runner, Target)
                    Limit = time.perf_counter() + 12
                    Database = Data / "Fieldwork.sqlite3"
                    while time.perf_counter() < Limit:
                        if Database.is_file():
                            with sqlite3.connect(Database) as Connection:
                                if Connection.execute("PRAGMA user_version").fetchone()[0] == 1:
                                    break
                        time.sleep(.05)
                    assert _Database_Check(Database) == 165250
                    Workspace_View._Run()
                    assert not Workspace_View._Runner.Running()
                    print(f"PASS {Backend} Designer via its Run command to {Target}", flush=True)
                assert Read_Project(Copy) == Original
                Passed.append(True)
            except Exception:
                traceback.print_exc()
            finally:
                Workspace_View._Runner.Stop()
                Done.set()
                if Backend == "TK":
                    Workspace_View._Root.Close()
        Workspace_View._Root.After(500, _Exercise)
    if Backend == "TK":
        Designer.Launch("TK", Scratch, Copy, Browser=False, On_Build=_Build)
    else:
        Root = UI.GUI(Base="WB", Port=0, IP="127.0.0.1", HTTPS=False, Use_Client_Area=True,
                      Width="100%", Height="100%")
        from App.A_Workspace import Workspace
        Root.Page(lambda: _Build(Workspace(Root, Backend, Scratch, Copy, Browser=False)))
        Server = Root.Serve()
        try:
            with Client(Server.url):
                assert Done.wait(110)
        finally:
            Server.stop()
    assert Passed

def _Main():
    Parser = argparse.ArgumentParser(description=__doc__)
    Parser.add_argument("Mode", choices=("Data", "TK", "WB", "Designer_TK", "Designer_WB"))
    Parser.add_argument("Folder", type=Path, help="A new scratch directory under Temp")
    Parser.add_argument("--project", type=Path, default=Project)
    Options = Parser.parse_args()
    Folder = Options.Folder.resolve()
    if not Folder.is_relative_to(Source_Root / "Temp") or Folder == Source_Root / "Temp":
        Parser.error("Use a scratch directory under Temp.")
    Folder.mkdir(parents=True, exist_ok=False)
    os.environ["FIELDWORK_DATA"] = str(Folder)
    if Options.Mode == "Data":
        _Data(Folder)
    elif Options.Mode == "TK":
        _Native(Folder, Options.project.resolve())
    elif Options.Mode == "WB":
        _Browser(Folder, Options.project.resolve())
    else:
        _Designer(Folder, Options.Mode.removeprefix("Designer_"))

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "_Browser_Server":
        _Browser_Server(Path(sys.argv[2]))
    else:
        _Main()
