"""Screen navigation, table population and operator workflows."""

import math

_Headings = {
    "Work_Orders": ("ID", "Work order", "Status", "Priority", "Created"),
    "Assets": ("ID", "Equipment", "Category", "Condition", "Site"),
    "Inventory": ("ID", "Part", "Category", "On hand", "Bin"),
    "People": ("ID", "Crew member", "Role", "Shift", "Site"),
    "Sites": ("ID", "Facility", "Region", "City", "Type"),
    "Activity": ("ID", "Record type", "Record ID", "Action", "When (UTC)"),
    "Overview": ("ID", "Facility", "Region", "Active orders"),
    "Reports": ("Month", "Orders", "Completed", "Cancelled", "Urgent"),
}
_Widths = {
    "Overview": (44, 192, 66, 90),
    "Activity": (70, 118, 84, 105, 174),
    "Reports": (177, 175, 175, 175, 176),
    "Inventory": (60, 214, 105, 82, 90),
    "Work_Orders": (60, 211, 104, 61, 115),
    "Assets": (60, 182, 107, 132, 70),
    "People": (60, 188, 117, 109, 77),
    "Sites": (60, 190, 85, 100, 116),
}
_Detail_Fields = {
    "Assets": (("Category", "category"), ("Condition", "condition"), ("Site ID", "site_id"), ("Facility", "site_name")),
    "People": (("Role", "role"), ("Shift", "shift"), ("Site ID", "site_id"), ("Facility", "site_name")),
    "Sites": (("Region", "region"), ("City", "city"), ("Type", "category"),
              ("Work orders", "orders"), ("Assets", "assets"), ("Crew members", "people")),
    "Activity": (("Record type", "entity"), ("Record ID", "record_id"), ("When (UTC)", "happened"), ("Details", "detail")),
}
_Order_Inputs = (
    ("Title_Input", "title"), ("Status", "status"), ("Priority", "priority"),
    ("Site_ID", "site_id"), ("Asset_ID", "asset_id"), ("Person_ID", "person_id"),
)

def On_Start(Root):
    for Screen, Headings in _Headings.items():
        Page = Root.Children[Screen]
        Table = Page.Listing.Results
        Table.Begin_Update()
        try:
            for Index, Heading in enumerate(Headings):
                Table.Set_Heading(Heading, Column=Index, Axis="Column")
        finally:
            Table.End_Update()
        if Screen in _Tables:
            Root.Screen_State[Screen].update(Offset=0, Rows=[], Record=None, Query="", Filter="All statuses")
        if Screen in _Tables or Screen == "Overview":
            Table.Bind(On_Select=Select_Record)
    for Screen in ("Work_Orders", "Inventory"):
        _Clear_Detail(Root, Screen)
    _Start_Store(Root)

def _Start_Store(Root):
    if Root.State.get("Loading"):
        return
    Root.State["Loading"] = True
    Root.Overview.Feedback.Set("Preparing the sample database…")
    def _Open():
        try:
            return _Initialize_Store(), ""
        except (OSError, sqlite3.Error, ValueError) as Error:
            return None, str(Error)
    def _Ready(Result):
        Root.State["Loading"] = False
        Database, Problem = Result
        if Problem:
            Root.Overview.Feedback.Set("Database unavailable. " + Problem)
            return
        Root.State["Database"] = Database
        _Dashboard(Root)
    Root.Task(_Open, _Ready)

def Navigate(Root, Widget, Event):
    if Root.State.get("Database") is None:
        return
    Screen = Widget.Name.removeprefix("Go_")
    if Screen != Root.Active:
        Root.Show(Screen)
        _Refresh(Root, Screen)

def Refresh_Screen(Root, Widget, Event):
    if Root.State.get("Database") is None:
        _Start_Store(Root)
    else:
        _Refresh(Root, Root.Active)

def _Refresh(Root, Screen):
    if Screen == "Overview":
        _Dashboard(Root)
    elif Screen == "Reports":
        _Reports(Root)
    else:
        _Browse(Root, Screen)

def _Table_Rows(Screen, Table, Rows, Fixed=None):
    Table.Begin_Update()
    try:
        Table.Clear()
        Table.Shape(Fixed or max(1, len(Rows)), len(_Widths[Screen]))
        for Index, Width in enumerate(_Widths[Screen]):
            Table.Config_Column(Index, Width=Width)
        if Rows:
            Table.Set_Range([tuple(Row) for Row in Rows])
    finally:
        Table.End_Update()

def _Dashboard(Root):
    Page = Root.Overview
    Status, Assets, Low_Stock, Sites = _Overview_Data(Root.State["Database"])
    Active = sum(Status.get(Key, 0) for Key in Order_States[:3])
    for Name, Value in zip(("Orders", "Active_Orders", "Assets", "Low_Stock"), (sum(Status.values()), Active, Assets, Low_Stock)):
        Page.Summary.Children[Name].Number.Set(f"{Value:,}")
    Values = [Status.get(Key, 0) for Key in Order_States]
    Page.Analysis.Status_Chart.Config(Y_Ticks=_Count_Ticks(max(Values)))
    Page.Analysis.Status_Chart.Set(Labels=list(Order_States), Series=[dict(Name="Work orders", Values=Values, Color="#087F76")])
    Root.Screen_State["Overview"]["Rows"] = Sites
    _Table_Rows("Overview", Page.Listing.Results, Sites)
    Page.Feedback.Set("Sample database ready")

def _Reports(Root):
    Page = Root.Reports
    Rows = _Report_Data(Root.State["Database"])
    _Table_Rows("Reports", Page.Listing.Results, Rows)
    Recent = list(reversed(Rows[:12]))
    Totals = [Row[1] for Row in Recent]
    Page.Analysis.Trend.Config(Y_Ticks=_Count_Ticks(max(Totals, default=0)))
    Page.Analysis.Trend.Set(Labels=[Row[0] for Row in Recent],
                            Series=[dict(Name="Orders", Values=Totals, Color="#087F76"),
                                    dict(Name="Completed", Values=[Row[2] for Row in Recent], Color="#BD7227")])
    Page.Feedback.Set(f"{len(Rows)} months available")

def _Count_Ticks(Maximum):
    Step = max(1, math.ceil(Maximum / 5))
    Unit = 10 ** (len(str(Step)) - 1)
    Step = math.ceil(Step / Unit) * Unit
    return list(range(0, Maximum + 1, Step))

def Search(Root, Widget, Event):
    Page = Root.Children[Root.Active]
    State = Root.Screen_State[Root.Active]
    Filter = Page.Tools.Filter.Get() if Root.Active == "Work_Orders" else None
    State.update(Offset=0, Query=Page.Tools.Query.Get(), Filter=Filter)
    _Browse(Root, Root.Active)

def Page_Rows(Root, Widget, Event):
    State = Root.Screen_State[Root.Active]
    State["Offset"] += Page_Size if Widget.Name == "Next" else -Page_Size
    _Browse(Root, Root.Active)

def _Browse(Root, Screen):
    Page, State = Root.Children[Screen], Root.Screen_State[Screen]
    Count, Offset, Rows = _Search_Rows(Root.State["Database"], Screen, State["Query"], State["Filter"], State["Offset"])
    State.update(Offset=Offset, Rows=Rows)
    _Table_Rows(Screen, Page.Listing.Results, Rows, Page_Size)
    Page.Listing.Page_Label.Set(f"{Offset + 1:,}–{Offset + len(Rows):,} of {Count:,}" if Count else "No matching records")
    (Page.Listing.Previous.Enable if Offset else Page.Listing.Previous.Disable)()
    (Page.Listing.Next.Enable if Offset + len(Rows) < Count else Page.Listing.Next.Disable)()
    _Clear_Detail(Root, Screen)
    Page.Feedback.Set("")

def _Clear_Detail(Root, Screen):
    Panel = Root.Children[Screen].Detail
    Root.Screen_State[Screen]["Record"] = None
    Panel.Record_Title.Set("Select a record")
    if Screen == "Work_Orders":
        _Order_Form(Panel, None)
        Panel.Save.Disable()
    elif Screen == "Inventory":
        Panel.Stock.Set("")
        Panel.Location.Set("")
        Panel.Change.Set("")
        Panel.Reason.Set("")
        Panel.Apply.Disable()
    else:
        Panel.Facts.Set("")

def Select_Record(Root, Widget, Event):
    Screen = Root.Active
    if Widget.Parent.Parent.Name != Screen or not Event.cells:
        return
    Rows = Root.Screen_State[Screen]["Rows"]
    Row = Event.cells[0][0]
    if Row >= len(Rows):
        return
    Number = Rows[Row][0]
    if Screen == "Overview":
        Root.Sites.Tools.Query.Set(str(Number))
        Root.Show("Sites")
        Search(Root, Widget, Event)
        Root.Sites.Listing.Results.Select_Range(0, 0)
        return
    Record = _Record(Root.State["Database"], Screen, Number)
    Root.Screen_State[Screen]["Record"] = Record
    Page = Root.Children[Screen]
    Page.Feedback.Set("")
    Panel = Page.Detail
    Panel.Record_Title.Set(f"{'Work order' if Screen == 'Work_Orders' else 'Record'} #{Number:,}")
    if Screen == "Work_Orders":
        _Order_Form(Panel, Record)
        Panel.Save.Enable()
    elif Screen == "Inventory":
        Panel.Stock.Set(f"{Record['quantity']:,} on hand / minimum {Record['minimum']:,}")
        Panel.Location.Set(f"{Record['name']}  •  Bin {Record['bin']}")
        Panel.Change.Set("")
        Panel.Reason.Set("")
        Panel.Apply.Enable()
    else:
        Lines = [Record.get("name", Record.get("action", ""))]
        Lines.extend(f"{Label}\n{Record[Key]}" for Label, Key in _Detail_Fields[Screen])
        Panel.Facts.Set("\n\n".join(Lines))

def _Order_Form(Panel, Record):
    Values = Record or dict(title="", status="Open", priority="Normal", site_id="", asset_id="", person_id="")
    for Name, Key in _Order_Inputs:
        Value = Values[Key]
        Panel.Children[Name].Set("" if Value is None else str(Value))

def New_Order(Root, Widget, Event):
    _Clear_Detail(Root, "Work_Orders")
    Panel = Root.Work_Orders.Detail
    Panel.Record_Title.Set("New work order")
    Panel.Save.Enable()
    Panel.Title_Input.Focus()

def Save_Order(Root, Widget, Event):
    Page = Root.Work_Orders
    Record = Root.Screen_State["Work_Orders"]["Record"] or {}
    Inputs = [Page.Detail.Children[Name].Get() for Name, Key in _Order_Inputs]
    try:
        Number = _Write_Order(Root.State["Database"], Record.get("id"), Record.get("revision"), *Inputs)
    except (ValueError, sqlite3.Error) as Error:
        Page.Feedback.Set(str(Error))
        return
    Page.Tools.Query.Set(str(Number))
    Page.Tools.Filter.Set("All statuses")
    Search(Root, Widget, Event)
    Page.Listing.Results.Select_Range(0, 0)
    Page.Feedback.Set(f"Saved work order #{Number:,}")

def Apply_Stock(Root, Widget, Event):
    Page = Root.Inventory
    Record = Root.Screen_State["Inventory"]["Record"]
    if Record is None:
        return
    Panel = Page.Detail
    Number = Record["id"]
    try:
        _Adjust_Stock(Root.State["Database"], Number, Record["revision"], Panel.Change.Get(), Panel.Reason.Get())
    except (ValueError, sqlite3.Error) as Error:
        Page.Feedback.Set(str(Error))
        return
    Page.Tools.Query.Set(str(Number))
    Search(Root, Widget, Event)
    Page.Listing.Results.Select_Range(0, 0)
    Page.Feedback.Set(f"Stock adjustment saved for part #{Number:,}")

def Export_Report(Root, Widget, Event):
    try:
        Report = _Export_Report(Root.State["Database"])
    except (OSError, sqlite3.Error) as Error:
        Root.Reports.Feedback.Set(str(Error))
        return
    Root.Reports.Feedback.Set(f"Saved in the data folder • {Report.name}")

def On_Error(Root, Error):
    Root.Children[Root.Active].Feedback.Set("Fieldwork could not complete the operation. See the runtime output.")
