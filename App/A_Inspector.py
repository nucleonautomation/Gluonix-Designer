"""Designer inspector commands and event handlers."""

import hashlib
import re
import shutil
from copy import deepcopy
from pathlib import Path

import UI
from App.A_Scrolling import Scroll_List
from UI.X_Platform import Toolkit
from UI.X_Regions import Pane_Names
from UI.X_Control_Values import Defaults as Control_Defaults
from UI.X_Picker_Values import Pickers, Require_Value
from App.A_Code_Picker import Focus_Code
from Lib.L_Deletion import Handler_Stub
from App.A_Panel import (
    Create_Entry, Panel,
    Ink,
    Muted,
    Pale,
    Stroke,
    Tint,
    Violet,
    White,
)
from Lib.L_Project import (
    Geometry_Keys,
    Project_Sources,
    Require_Identifier,
    Widget_Events,
    Widget_Paths,
)

class Inspector_Mixin:
    def _Template_Fields(self):
        from Lib.L_Template import Contract
        return Contract(self._Document,self._Node)

    def _Event_List(self):
        return list(dict.fromkeys([*self._Template_Fields()[1],*Widget_Events]))

    def _Property_List(self):
        Node = self._Node
        if self._Events and self._Selected:
            return self._Event_List()
        if Node is self._Page:
            return ["Name", "Width", "Height", "Background"]
        from UI.X_Scene_Defaults import Defaults as Scene_Defaults
        Defaults = Scene_Defaults if Node["kind"]=="Scene" else getattr(UI, Node["kind"])._Config_Default
        Order = (
            "Pane Orientation Side Split Collapsed Active Title Path Value Format_24 Text Placeholder Mask Keyboard Precision Increment Choices "
            "Closable Reorderable Multiple Header_Size Divider_Size Tab_Width Row_Height Other_Minimum "
            "Background Foreground Accent Surface_Color Highlight Muted Font_Size Font_Weight Align "
            "Border_Radius Progress Mode Font_Family Border_Color Border_Size Padding Display "
            "Disable Secure Minimum Maximum Size Scroll Scroll_X Scroll_Y Shadow_X Shadow_Y "
            "Shadow_Color Shadow_Blur Hover_Background Hover_Foreground Animate_Time Animate_Ease "
            "Animate_Left Animate_Top Animate_Width Animate_Height Wrap_Lines Language Theme "
            "Rows Columns"
        ).split()
        if Node["kind"]=="Tree":
            Order = ["Node_Tooltip","Tooltip_Delay","Tooltip_On_Click","Tooltip_Max_Width",
                     "Tooltip_Background","Tooltip_Foreground","Tooltip_Border_Color",*Order]
        return ["Name", *Geometry_Keys,*self._Template_Fields()[0]] + [
            Key_Name
            for Key_Name in Order
            if (Key_Name in Node["props"] or Key_Name in Defaults)
            and not (Key_Name=="Format_24" and Node["kind"] not in ("Time_Picker","Date_Time_Picker"))
            and not (Key_Name=="Header_Size" and Node["kind"] in (*Pickers,*Control_Defaults))
            and not isinstance(Defaults.get(Key_Name), (dict, list, tuple))
        ]

    def _Value(self, Key):
        if self._Events and self._Selected:
            return self._Node["events"].get(Key, "")
        if Key == "Name":
            return self._Node["name"]
        Values = self._Template_Fields()[0]
        if Key in Values:
            return self._Node["template"]["values"].get(Key,Values[Key])
        if Key in self._Node["props"]:
            return self._Node["props"][Key]
        if self._Node["kind"]=="Scene":
            from UI.X_Scene_Defaults import Defaults
            return Defaults.get(Key,"")
        return getattr(UI, self._Node["kind"])._Config_Default.get(Key, "")

    def _Build_Properties(self, View):
        Scroll_List(self,View,"_Property_Scroll",42,47,lambda Panel_View:None)

    def _Update_Coordinates(self):
        if self._Events:
            return
        for Name in (*Geometry_Keys,"Mode"):
            if Name in self._Fields:
                Field,Old = self._Fields[Name]
                Value = str(self._Value(Name))
                if Old!=Value:
                    if Field.Get()==Old:
                        Field.Set(Value)
                    self._Fields[Name] = Field,Value
        self._Inspector.Redraw()

    def _Rebuild_Fields(self):
        View = self._Inspector
        List_View = View._List
        if List_View._Content:
            List_View._Content.Delete()
        self._Fields = {}
        self._Focused_Toggle = None
        if self._Events and not self._Selected:
            self._Events = False
        Shown = self._Property_List()
        Height = len(Shown)*34+8
        Width = List_View.Measure(Height)
        Panel_View = List_View._Content = Panel(List_View,0,-List_View._Offset,Width,Height,self._Property_Rows)
        List_View.Bind_Wheel(Panel_View._Widget)
        Panel_View._Widget.Bind(Toolkit.EVT_KEY_DOWN,lambda Event:self._Navigate_Fields(Event,self._Focused_Toggle))
        Panel_View._Widget.Bind(Toolkit.EVT_KILL_FOCUS,lambda Event:self._Leave_Toggle(Event,Panel_View))
        if not self._Events:
            for I, Key_Name in enumerate(Shown):
                Field_Value = self._Value(Key_Name)
                if (
                    not isinstance(Field_Value, bool)
                    or Key_Name
                    in (
                        "Path",
                        "Background",
                        "Foreground",
                        "Hover_Background",
                        "Hover_Foreground",
                        "Value",
                    )
                    and self._Node.get("kind") not in ("Switch", "Radio")
                ):
                    Field = Create_Entry(
                        Panel_View,
                        110,
                        7 + I * 34,
                        Panel_View._Canvas_Width - 124,
                        28,
                        "" if Field_Value is None or Field_Value is False else Field_Value,
                    )
                    self._Fields[Key_Name] = (Field, Field.Get())
                    Field.Bind(On_Key_Release=self._Field_Key)
                    List_View.Bind_Wheel(Field._Frame,Field._Input)
                    if self._Backend=="WB":
                        Field._Input.extra["property_field"] = True
                    Field._Input.Bind(Toolkit.EVT_KEY_DOWN,lambda Event,Key=Key_Name:self._Navigate_Fields(Event,Key))
        View.Redraw()

    def _Leave_Toggle(self, Event, View):
        if self._Inspector._List._Content is View:
            self._Focused_Toggle = None
            View.Redraw()
        Event.Skip()

    def _Focus_Property(self, Key):
        Keys = self._Property_List()
        if Key not in Keys or self._Events:
            return
        List_View = self._Inspector._List
        List_View.Reveal(4+Keys.index(Key)*34,34)
        if Key in self._Fields:
            Input = self._Fields[Key][0]._Input
            Input.SetFocus()
            Input.SetSelection(0,-1)
        else:
            self._Focused_Toggle = Key
            List_View._Content._Widget.SetFocus()
            List_View._Content.Redraw()

    def _Navigate_Fields(self, Event, Key):
        Code = Event.GetKeyCode()
        if Key and Code==Toolkit.WXK_TAB and not Event.ControlDown() and not Event.AltDown():
            Keys = self._Property_List()
            Step = -1 if Event.ShiftDown() else 1
            self._Focus_Property(Keys[(Keys.index(Key)+Step)%len(Keys)])
        elif Key and Key==self._Focused_Toggle and Code in (Toolkit.WXK_SPACE,Toolkit.WXK_RETURN):
            self._Toggle_Prop(Key)
            self._Focus_Property(Key)
        else:
            Event.Skip()

    def _Field_Key(self, Input_Event):
        if Input_Event.event.GetKeyCode() == 13:
            self._Root.After(20, self._Apply)

    def _Properties(self, Panel_View):
        Panel_View.Button(
            7,
            6,
            93,
            30,
            "Properties",
            lambda: self._Set_Tab(False),
            Tint if not self._Events else None,
            Violet if not self._Events else Ink,
            True,
        )
        Panel_View.Button(
            101,
            6,
            56,
            30,
            "Events",
            lambda: self._Set_Tab(True) if self._Selected else None,
            Tint if self._Events else None,
            Violet if self._Events else Ink,
            True,
            Size=12,
        )
        Panel_View.Line(0,41,Panel_View._Canvas_Width,41)
        if Panel_View._Canvas_Width>=235:
            Label = "Stack" if self._Columns else "Split"
            Panel_View.Button(Panel_View._Canvas_Width-74,7,66,28,Label,self._Toggle_Columns,Pale,Violet,True,
                              Size=11,Icon="Design" if self._Columns else "Split",Tip="Stack or split Explorer and Properties")
        if not self._Events:
            Panel_View.Button(
                13,
                Panel_View._Canvas_Height - 41,
                Panel_View._Canvas_Width - 26,
                31,
                "Apply changes",
                self._Apply,
                Violet,
                White,
                True,
            )
        else:
            Panel_View.Button(12,Panel_View._Canvas_Height-36,Panel_View._Canvas_Width-24,29,"Visual actions",self._Actions,Pale,Violet,True)

    def _Property_Rows(self, Panel_View):
        Shown = self._Property_List()
        for I, Key_Name in enumerate(Shown):
            Y = 7 + I * 34
            Current_Value = self._Value(Key_Name)
            if self._Events:
                Panel_View.Text(12, Y + 14, Key_Name.replace("On_", "").replace("_", " "), Ink, 12, Limit=95)
                Panel_View.Button(
                    108,
                    Y,
                    Panel_View._Canvas_Width - 149,
                    28,
                    Current_Value or "+ Handler",
                    lambda Key=Key_Name: self._Handler(Key),
                    Pale,
                    Violet,
                    Size=12,
                )
                if not Current_Value:
                    Panel_View.Button(Panel_View._Canvas_Width-39,Y,30,28,"+",lambda Key=Key_Name:self._Actions(Key),Pale,Violet,True,Tip="Add a visual action")
                if Current_Value:
                    Panel_View.Button(
                        Panel_View._Canvas_Width - 39,
                        Y,
                        30,
                        28,
                        "×",
                        lambda Key=Key_Name: self._Unbind(Key),
                        Size=17,
                    )
            else:
                Panel_View.Text(14, Y + 14, Key_Name.replace("_", " "), Muted, 12, Limit=94)
                if Key_Name not in self._Fields:
                    Panel_View.Button(
                        110,
                        Y,
                        Panel_View._Canvas_Width - 124,
                        28,
                        "True" if Current_Value else "False",
                        lambda Key=Key_Name: self._Toggle_Prop(Key),
                        Tint if Current_Value else Pale,
                        Violet if Current_Value else Muted,
                    )
                    if self._Focused_Toggle==Key_Name:
                        Panel_View._Drawing.rounded_rectangle((108,Y-2,Panel_View._Canvas_Width-12,Y+30),5,
                                                               outline=self._Theme.Foreground(Violet),width=2)
                if Key_Name == "Value" and self._Node.get("kind") in Pickers and self._Node["kind"]!="Color_Picker":
                    Panel_View.Button(58,Y,48,26,"Pick…",lambda:self._Pick_Value("Value",self._Node["kind"]),Tint,Violet,Size=12)
                if Key_Name == "Value" and self._Node.get("kind")=="Color_Picker" and not Current_Value:
                    Panel_View.Button(58,Y,48,26,"Pick…",lambda:self._Pick_Color("Value"),Tint,Violet,Size=12)
                if Key_Name == "Path":
                    Panel_View.Button(52, Y, 54, 26, "Pick…", self._Pick_Asset, Tint, Violet, Size=12)
                if Key_Name in ("Mode","Align","Font_Weight","Pane","Orientation","Side","Active","Keyboard"):
                    Panel_View.Button(
                        82, Y, 24, 26, "›", lambda Key=Key_Name: self._Cycle(Key), Pale, Violet, Size=16
                    )
                if isinstance(Current_Value, str) and re.fullmatch("#[0-9a-fA-F]{6}", Current_Value):
                    Panel_View.Draw_Box(90, Y + 6, 16, 16, Current_Value, 3, Stroke, Swatch=True)
                    Panel_View.Action(87, Y, 23, 28, lambda Key=Key_Name: self._Pick_Color(Key))

    def _Cycle(self, Key):
        Choices = {
            "Mode": ["Place", "Flow"],
            "Align": ["left", "center", "right"],
            "Font_Weight": ["normal", "bold"],
            "Side":["Left","Right","Top","Bottom"],
            "Orientation":["Horizontal","Vertical"],
            "Keyboard":["Off","Full","Numeric"],
        }.get(Key,[])
        if Key in ("Pane","Active"):
            Node = self._Node if Key=="Active" else next(Item for Item in self._Page["nodes"] if Item["id"]==self._Node["parent_id"])
            Choices = Pane_Names(Node["kind"],Node["props"])
        Old = self._Fields[Key][0].Get()
        self._Fields[Key][0].Set(Choices[(Choices.index(Old) + 1) % len(Choices)] if Old in Choices else Choices[0])
        self._Apply()

    def _Pick_Color(self, Key):
        self._Pick_Value(Key, "Color_Picker")

    def _Pick_Value(self, Key, Kind):
        if Key not in self._Fields:
            return
        Field = self._Fields[Key][0]
        def _Choose(Event):
            if Key in self._Fields and self._Fields[Key][0] is Field:
                Field.Set(Event.value)
                self._Apply()
        try:
            Initial = Require_Value(Kind, Field.Get())
        except ValueError:
            Initial = ""
        self._Close_Dialog()
        self._Root.Pick(Kind, Field, _Choose, Initial, Format_24=self._Node["props"].get("Format_24",True),
                        **self._Theme.Workbench_Colors())

    def _Pick_Asset(self):
        def _Pick():
            Source = self._Root.File(Accept="image/*" if self._Backend == "WB" else "*.*")
            if not Source:
                return
            File_Path = Path(Source)
            from PIL import Image
            with Image.open(File_Path) as Bitmap:
                Bitmap.verify()
            Destination = (self._Path.parent if self._Path else self._Folder) / "Assets"
            Destination.mkdir(exist_ok=True, parents=True)
            Name = hashlib.sha256(File_Path.read_bytes()).hexdigest()[:24] + File_Path.suffix.lower()
            if not (Destination / Name).exists():
                shutil.copyfile(File_Path, Destination / Name)
            self._Fields["Path"][0].Set("Assets/" + Name)
            self._Apply()
        self._Guard(_Pick)

    def _Set_Tab(self, Events):
        if not self._Apply():
            return
        self._Events = Events
        self._Property_Scroll = 0
        self._Rebuild_Fields()

    def _Toggle_Prop(self, Key):
        if self._Apply():
            Before = deepcopy(self._Document)
            Values = self._Node["template"]["values"] if Key in self._Template_Fields()[0] else self._Node["props"]
            Values[Key] = not self._Value(Key)
            self._History.Commit(Before)
            self._Refresh()

    def _Parse(self, Key_Name, Text):
        Current_Value = self._Value(Key_Name)
        if Key_Name == "Name":
            return Require_Identifier(Text.strip())
        if self._Node.get("kind")=="Number" and Key_Name in ("Value","Minimum","Maximum","Increment"):
            Value = float(Text)
            return int(Value) if Value.is_integer() else Value
        if Key_Name in Geometry_Keys or type(Current_Value) == int:
            Value = int(Text)
            if Key_Name in ("Height", "Width") and not 1 <= Value <= 8192:
                raise ValueError("Dimensions must be 1–8192 px")
            if Key_Name == "Font_Size" and not 1 <= Value <= 200:
                raise ValueError("Font size must be 1–200")
            return Value
        if type(Current_Value) == float:
            return float(Text)
        if Key_Name == "Value" and self._Node.get("kind") in Pickers:
            return Require_Value(self._Node["kind"],Text)
        if Key_Name == "Mode" and Text not in ("Flow", "Place"):
            raise ValueError("Mode must be Flow or Place")
        if "Color" in Key_Name or "ground" in Key_Name or Key_Name in ("Accent","Highlight","Muted"):
            if not Text and self._Node is not self._Page:
                return False
            if not re.fullmatch("#[0-9A-Fa-f]{6}", Text):
                raise ValueError("Use a six-digit color such as #5549E8")
        return Text

    def _Apply(self):
        self._Sync_Code()
        Before = deepcopy(self._Document)
        try:
            Changes = {
                Key_Name: self._Parse(Key_Name, F.Get())
                for Key_Name, (F, Old) in self._Fields.items()
                if F.Get() != Old
            }
            if not Changes:
                return True
            Node = self._Node
            if "Name" in Changes:
                self._History.Rename(Node, Changes.pop("Name"))
            if Node.get("kind") in ("Tabs","Accordion") and "Choices" in Changes:
                Old = Pane_Names(Node["kind"],Node["props"])
                New = Pane_Names(Node["kind"],Changes)
                Matches = dict(zip(Old,New))
                if "Active" not in Changes and Node["props"]["Active"] not in New:
                    Changes["Active"] = Matches.get(Node["props"]["Active"], New[0] if New else "")
                for Child in self._Page["nodes"]:
                    if Child["parent_id"]==Node["id"] and Child["props"]["Pane"] not in New:
                        Current = Child["props"]["Pane"]
                        Child["props"]["Pane"] = Matches.get(Current,Current)
            for Key in self._Template_Fields()[0].keys() & Changes.keys():
                Node["template"]["values"][Key] = Changes.pop(Key)
            Node["props"].update(Changes)
            for Other in self._Page["nodes"]:
                if Other["id"] in self._Selected and Other is not Node:
                    Other["props"].update({Key: Value for Key, Value in Changes.items() if Key in Other["props"]})
            self._History.Commit(Before)
            if self._Code and self._Active_File not in Project_Sources(self._Document):
                self._Active_File = "Screens/" + self._Page["name"] + ".py"
            self._Refresh()
            if self._Code:
                self._Load_File(self._Active_File)
            self._Log("Changes applied to " + Node["name"] + ".")
            return True
        except Exception as Error:
            self._History._Document = Before
            self._Log("Cannot apply changes. " + str(Error))
            return False

    def _Handler(self, Key, Node=None):
        self._Sync_Code()
        Before = deepcopy(self._Document)
        Node = Node or self._Node
        Name = Node["events"].get(Key)
        if not Name:
            Name = Node["name"] + "_" + Key
            if self._Function_File(Name):
                Name = Widget_Paths(self._Document)[Node["id"]].replace(".", "_") + "_" + Key
        Node["events"][Key] = Name
        File = self._Function_File(Name)
        if not File:
            # A picker can target a widget on a different screen from the active editor.
            Owner = next(Page for Page in self._Document["screens"] if any(Item["id"]==Node["id"] for Item in Page["nodes"]))
            File = self._Screen_File(Owner)
            Project_Sources(self._Document)[File]["code"] += "\n\n"+Handler_Stub(Name)
        self._Open_Function(Name, Before, File)
        self._Inspector._List._Content.Redraw()
        self._Log("Bound " + Key + " to " + Name + ".")

    def _Startup(self):
        self._Sync_Code()
        Before = deepcopy(self._Document)
        Name = "On_Start" if self._Function_File("On_Start") or not self._Function_File("on_start") else "on_start"
        File = self._Function_File(Name)
        if not File:
            File = "main.py"
            Project_Sources(self._Document)[File]["code"] += "\n\ndef On_Start(Root):\n    pass\n"
        self._Open_Function(Name, Before, File)
        self._Log("Startup runs once per app window or browser tab. Use Insert code to add widget calls.")

    def _Open_Function(self, Name, Before, File):
        self._Close_Dialog()
        self._History.Commit(Before)
        Source = Project_Sources(self._Document)[File]["code"]
        self._Open_Code()
        self._Load_File(File)
        Header = re.search(r"(?m)^def\s+" + re.escape(Name) + r"\s*\(.*", Source)
        if Header:
            Body = re.match(r"\n(?:[ \t]*#.*\n|[ \t]*\n)*[ \t]+", Source[Header.end():])
            Start = Header.end() + Body.end() if Body else Header.start()
            End = Start + 4 if re.match(r"pass\b", Source[Start:]) else Start
            Focus_Code(self._Code._Editor, Start, End)

    def _Unbind(self, Key):
        Before = deepcopy(self._Document)
        self._Node["events"].pop(Key, None)
        self._Finish(Before)
