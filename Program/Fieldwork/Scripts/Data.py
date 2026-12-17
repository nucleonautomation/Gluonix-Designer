"""SQLite storage, queries and transactional updates for Fieldwork."""

from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
import csv
import os
import sqlite3
import tempfile

Order_States = ("Open", "Scheduled", "In progress", "Completed", "Cancelled")
Priorities = ("Low", "Normal", "High", "Urgent")
Page_Size = 16
Seed_Counts = dict(sites=250, people=5000, assets=25000, inventory=15000, orders=60000, activity=60000)
_Schema = """
CREATE TABLE sites (id INTEGER PRIMARY KEY, name TEXT NOT NULL, region TEXT NOT NULL,
                    city TEXT NOT NULL, category TEXT NOT NULL);
CREATE TABLE people (id INTEGER PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
                     shift TEXT NOT NULL, site_id INTEGER REFERENCES sites NOT NULL);
CREATE TABLE assets (id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
                     condition TEXT NOT NULL, site_id INTEGER REFERENCES sites NOT NULL);
CREATE TABLE inventory (id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
                        bin TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity >= 0),
                        minimum INTEGER NOT NULL, revision INTEGER NOT NULL DEFAULT 1);
CREATE TABLE orders (id INTEGER PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL,
                     priority TEXT NOT NULL, site_id INTEGER REFERENCES sites NOT NULL,
                     asset_id INTEGER REFERENCES assets, person_id INTEGER REFERENCES people,
                     created TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1);
CREATE TABLE activity (id INTEGER PRIMARY KEY, entity TEXT NOT NULL, record_id INTEGER NOT NULL,
                       action TEXT NOT NULL, detail TEXT NOT NULL, happened TEXT NOT NULL);
CREATE INDEX orders_site ON orders(site_id);
CREATE INDEX orders_status ON orders(status, id);
CREATE INDEX orders_created ON orders(created);
CREATE INDEX assets_site ON assets(site_id);
CREATE INDEX people_site ON people(site_id);
"""
_Tables = {
    "Work_Orders": ("orders", "title", "status", "priority", "created"),
    "Assets": ("assets", "name", "category", "condition", "site_id"),
    "Inventory": ("inventory", "name", "category", "quantity", "bin"),
    "People": ("people", "name", "role", "shift", "site_id"),
    "Sites": ("sites", "name", "region", "city", "category"),
    "Activity": ("activity", "entity", "record_id", "action", "happened"),
}
_Transitions = {
    "Open": {"Scheduled", "In progress", "Cancelled"},
    "Scheduled": {"Open", "In progress", "Cancelled"},
    "In progress": {"Scheduled", "Completed", "Cancelled"},
    "Completed": set(),
    "Cancelled": set(),
}

def _Data_Folder():
    Override = os.environ.get("FIELDWORK_DATA")
    Local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share")
    return Path(Override).expanduser().resolve() if Override else Local / "Gluonix/Fieldwork"

@contextmanager
def _Connect(Database, Write=False):
    Connection = sqlite3.connect(Database, timeout=10)
    Connection.row_factory = sqlite3.Row
    try:
        Connection.execute("PRAGMA foreign_keys = ON")
        Connection.execute("BEGIN IMMEDIATE" if Write else "BEGIN")
        yield Connection
        Connection.commit()
    except BaseException:
        Connection.rollback()
        raise
    finally:
        Connection.close()

def _Seed(Connection):
    for Statement in _Schema.strip().rstrip(";").split(";"):
        Connection.execute(Statement)
    Cities = ("Toronto", "Hamilton", "London", "Ottawa", "Kingston", "Sudbury", "Barrie", "Windsor")
    Regions = ("Central", "West", "East", "North")
    Site_Types = ("Depot", "Plant", "Office", "Distribution")
    Roles = ("Technician", "Electrician", "Mechanic", "Supervisor", "Dispatcher")
    Asset_Types = ("Pump", "Compressor", "Conveyor", "Generator", "Air handler", "Lift")
    Conditions = ("Operational", "Operational", "Service due", "Out of service")
    Parts = ("Drive belt", "Bearing", "Seal kit", "Filter", "Valve", "Contactor", "Pressure gauge")
    Part_Types = ("Mechanical", "Electrical", "Hydraulic", "Consumable")
    Order_Types = ("Quarterly inspection", "Replace worn assembly", "Calibrate controls", "Investigate vibration",
                   "Preventive service", "Repair leak", "Commission after overhaul")
    Status_Weights = (0, 3, 1, 0, 2, 3, 0, 1, 3, 2, 0, 4, 2, 0, 1, 3, 0, 2, 1, 3)
    Start = date(2026, 1, 1)
    Dates = [(Start + timedelta(days=Offset)).isoformat() for Offset in range(365)]
    Site_Count, Asset_Count, People_Count = (Seed_Counts[Key] for Key in ("sites", "assets", "people"))
    Connection.executemany("INSERT INTO sites VALUES (?, ?, ?, ?, ?)", (
        (Number, f"{Cities[Number % 8]} {Site_Types[Number % 4]} {Number:03}",
         Regions[(Number // 3) % 4], Cities[Number % 8], Site_Types[Number % 4])
        for Number in range(1, Site_Count + 1)))
    Connection.executemany("INSERT INTO people VALUES (?, ?, ?, ?, ?)", (
        (Number, f"Crew member {Number:04}", Roles[Number % 5], ("Day", "Evening", "Night")[Number % 3],
         (Number - 1) % Site_Count + 1) for Number in range(1, People_Count + 1)))
    Connection.executemany("INSERT INTO assets VALUES (?, ?, ?, ?, ?)", (
        (Number, f"{Asset_Types[Number % 6]} {Number:05}", Asset_Types[Number % 6], Conditions[(Number // 3) % 4],
         (Number - 1) % Site_Count + 1) for Number in range(1, Asset_Count + 1)))
    Connection.executemany("INSERT INTO inventory VALUES (?, ?, ?, ?, ?, ?, 1)", (
        (Number, f"{Parts[Number % 7]} {Number:05}", Part_Types[Number % 4], f"{chr(65 + Number % 8)}-{Number % 80 + 1:02}",
         Number * 19 % 227, 12 + Number % 18) for Number in range(1, Seed_Counts["inventory"] + 1)))
    Connection.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)", (
        (Number, f"{Order_Types[Number % 7]} {Number:05}", Order_States[Status_Weights[(Number // 3) % 20]], Priorities[(Number // 7) % 4],
         (Number - 1) % Site_Count + 1, (Number - 1) % Asset_Count + 1, (Number - 1) % People_Count + 1,
         Dates[(Number - 1) * len(Dates) // Seed_Counts["orders"]]) for Number in range(1, Seed_Counts["orders"] + 1)))
    Connection.executemany("INSERT INTO activity VALUES (?, 'Work order', ?, 'Imported', ?, ?)", (
        (Number, Number, f"Loaded sample work order {Number:05}",
         Dates[(Number - 1) * len(Dates) // Seed_Counts["activity"]] + " 08:00:00")
        for Number in range(1, Seed_Counts["activity"] + 1)))
    Connection.execute("PRAGMA user_version = 1")

def _Initialize_Store():
    Folder = _Data_Folder()
    Folder.mkdir(parents=True, exist_ok=True)
    Database = Folder / "Fieldwork.sqlite3"
    # The write transaction serializes seeding when browser sessions start together.
    with _Connect(Database, Write=True) as Connection:
        Version = Connection.execute("PRAGMA user_version").fetchone()[0]
        if Version == 0:
            _Seed(Connection)
        elif Version != 1:
            raise ValueError(f"Fieldwork cannot open database version {Version}.")
    return Database

def _Search_Rows(Database, Screen, Text, Status, Offset):
    Table, *Fields = _Tables[Screen]
    Conditions, Parameters = [], []
    Text = Text.strip()
    if Text:
        # An exact numeric ID can use the primary key. Text search treats wildcard characters literally.
        if Text.isascii() and Text.isdecimal() and len(Text) <= 12:
            Conditions.append("id = ?")
            Parameters.append(int(Text))
        else:
            Search_Fields = (*Fields, "detail") if Screen == "Activity" else Fields
            Conditions.append("(" + " OR ".join(f"instr(lower({Field}), lower(?)) > 0" for Field in Search_Fields) + ")")
            Parameters.extend([Text] * len(Search_Fields))
    if Screen == "Work_Orders" and Status in Order_States:
        Conditions.append("status = ?")
        Parameters.append(Status)
    Where = " WHERE " + " AND ".join(Conditions) if Conditions else ""
    with _Connect(Database) as Connection:
        Count = Connection.execute(f"SELECT count(*) FROM {Table}{Where}", Parameters).fetchone()[0]
        Offset = min(max(0, Offset), (max(1, Count) - 1) // Page_Size * Page_Size)
        Rows = Connection.execute(f"SELECT id, {', '.join(Fields)} FROM {Table}{Where} ORDER BY id DESC LIMIT ? OFFSET ?",
                                  (*Parameters, Page_Size, Offset)).fetchall()
    return Count, Offset, Rows

def _Record(Database, Screen, Number):
    Table = _Tables[Screen][0]
    with _Connect(Database) as Connection:
        Record = Connection.execute(f"SELECT * FROM {Table} WHERE id = ?", (Number,)).fetchone()
        if Record is None:
            raise ValueError("This record is no longer available.")
        Values = dict(Record)
        if "site_id" in Values:
            Values["site_name"] = Connection.execute("SELECT name FROM sites WHERE id = ?", (Values["site_id"],)).fetchone()[0]
        if Screen == "Sites":
            for Entity in ("orders", "assets", "people"):
                Values[Entity] = Connection.execute(f"SELECT count(*) FROM {Entity} WHERE site_id = ?", (Number,)).fetchone()[0]
    return Values

def _Overview_Data(Database):
    with _Connect(Database) as Connection:
        Status = dict(Connection.execute("SELECT status, count(*) FROM orders GROUP BY status").fetchall())
        Assets = Connection.execute("SELECT count(*) FROM assets").fetchone()[0]
        Low_Stock = Connection.execute("SELECT count(*) FROM inventory WHERE quantity < minimum").fetchone()[0]
        Sites = Connection.execute("""SELECT s.id, s.name, s.region, count(*) AS total FROM orders o
                                     JOIN sites s ON s.id = o.site_id WHERE o.status IN ('Open', 'Scheduled', 'In progress')
                                     GROUP BY s.id ORDER BY total DESC, s.id LIMIT 10""").fetchall()
    return Status, Assets, Low_Stock, Sites

def _Report_Data(Database):
    with _Connect(Database) as Connection:
        return Connection.execute("""SELECT substr(created, 1, 7), count(*), sum(status = 'Completed'),
                                  sum(status = 'Cancelled'), sum(priority = 'Urgent') FROM orders
                                  GROUP BY substr(created, 1, 7) ORDER BY 1 DESC""").fetchall()

def _Export_Report(Database):
    Temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", prefix="Fieldwork_Report_", suffix=".tmp", dir=Database.parent,
                                         delete=False, encoding="utf-8-sig", newline="") as Output:
            Temporary = Path(Output.name)
            Writer = csv.writer(Output)
            Writer.writerow(("Month", "Orders", "Completed", "Cancelled", "Urgent"))
            Writer.writerows(_Report_Data(Database))
        Report = Temporary.with_suffix(".csv")
        Temporary.replace(Report)
        return Report
    finally:
        if Temporary is not None:
            Temporary.unlink(missing_ok=True)

def Require_Text(Text, Field, Limit):
    Text = Text.strip()
    if not 1 <= len(Text) <= Limit:
        raise ValueError(f"{Field} must contain 1 to {Limit} characters.")
    return Text

def Require_Number(Text, Field, Minimum, Maximum, Optional=False):
    Text = Text.strip()
    if Optional and not Text:
        return None
    try:
        Value = int(Text)
    except ValueError:
        raise ValueError(f"{Field} must be a whole number.") from None
    if not Minimum <= Value <= Maximum:
        raise ValueError(f"{Field} must be between {Minimum:,} and {Maximum:,}.")
    return Value

def _Check_Reference(Connection, Table, Number, Label):
    Record = Connection.execute(f"SELECT * FROM {Table} WHERE id = ?", (Number,)).fetchone()
    if Record is None:
        raise ValueError(f"{Label} {Number} does not exist.")
    return Record

def _Audit(Connection, Entity, Number, Action, Detail):
    Connection.execute("INSERT INTO activity(entity, record_id, action, detail, happened) VALUES (?, ?, ?, ?, datetime('now'))",
                       (Entity, Number, Action, Detail))

def _Write_Order(Database, Number, Revision, Title, Status, Priority, Site, Asset, Person):
    Title = Require_Text(Title, "Title", 100)
    Site = Require_Number(Site, "Site ID", 1, 999999999)
    Asset = Require_Number(Asset, "Asset ID", 1, 999999999, Optional=True)
    Person = Require_Number(Person, "Assignee ID", 1, 999999999, Optional=True)
    if Status not in Order_States or Priority not in Priorities:
        raise ValueError("Choose a status and priority.")
    with _Connect(Database, Write=True) as Connection:
        _Check_Reference(Connection, "sites", Site, "Site")
        if Asset is not None and _Check_Reference(Connection, "assets", Asset, "Asset")["site_id"] != Site:
            raise ValueError("The selected asset belongs to a different site.")
        if Person is not None:
            _Check_Reference(Connection, "people", Person, "Assignee")
        Fields = (Title, Status, Priority, Site, Asset, Person)
        if Number is None:
            if Status != "Open":
                raise ValueError("A new work order must start Open.")
            Number = Connection.execute("""INSERT INTO orders(title, status, priority, site_id, asset_id, person_id, created)
                                          VALUES (?, ?, ?, ?, ?, ?, date('now', 'localtime'))""", Fields).lastrowid
            _Audit(Connection, "Work order", Number, "Created", Title)
        else:
            Old = _Check_Reference(Connection, "orders", Number, "Work order")
            if Old["revision"] != Revision:
                raise ValueError("This order changed in another window. Search and select it again.")
            Previous = tuple(Old[Key] for Key in ("title", "status", "priority", "site_id", "asset_id", "person_id"))
            if Previous == Fields:
                return Number
            if Old["status"] != Status and Status not in _Transitions[Old["status"]]:
                raise ValueError(f"An order cannot move from {Old['status']} to {Status}.")
            Connection.execute("""UPDATE orders SET title=?, status=?, priority=?, site_id=?, asset_id=?, person_id=?,
                               revision=revision+1 WHERE id=?""", (*Fields, Number))
            Detail = f"{Old['status']} -> {Status} | {Title}" if Status != Old["status"] else Title
            _Audit(Connection, "Work order", Number, "Updated", Detail)
    return Number

def _Adjust_Stock(Database, Number, Revision, Change, Reason):
    Change = Require_Number(Change, "Quantity change", -1000000, 1000000)
    Reason = Require_Text(Reason, "Reason", 100)
    if not Change:
        raise ValueError("Enter a nonzero quantity change.")
    with _Connect(Database, Write=True) as Connection:
        Old = _Check_Reference(Connection, "inventory", Number, "Part")
        if Old["revision"] != Revision:
            raise ValueError("This part changed in another window. Search and select it again.")
        Quantity = Old["quantity"] + Change
        if Quantity < 0:
            raise ValueError(f"Only {Old['quantity']} units are in stock.")
        Connection.execute("UPDATE inventory SET quantity=?, revision=revision+1 WHERE id=?", (Quantity, Number))
        _Audit(Connection, "Inventory", Number, "Adjusted", f"{Change:+} to {Quantity} | {Reason}")
    return Quantity
