"""Examples for the public TK and WB reference. Each runs in a page builder."""

Components = {
    "Windows and layout": {
        "GUI": (
            "Create the application window and choose its backend.",
            "Select TK or WB once, before accessing concrete widget classes. Register Page before Start. In WB the page builder runs for each connected client. After delays are milliseconds. Use a free port for each server.",
            """UI.Label(Root, Left=24, Top=24, Width=250, Value='Hello from Gluonix').Create()""",
        ),
        "Popup": (
            "Open a secondary window for a short task.",
            "Pass the owning window to Popup. Create its children inside the popup and use Show or Hide to reuse them. A Designer screen is a frame within the application, so app.show changes screens without creating popups.",
            """Dialog = UI.Popup(Root, Title='About', Width=320, Height=180).Create()
UI.Label(Dialog, Left=20, Top=30, Width=240, Value='Gluonix Designer').Create()
Dialog.Show()""",
        ),
        "Frame": (
            "Keep related controls together and move them as a group.",
            "Left and Top on children are relative to the frame. Enable Scroll_Y when a frame must contain controls below its visible area. Clear removes child controls. Set Name on a direct UI child to access it from its parent.",
            """Box = UI.Frame(Root, Left=20, Top=20, Width=280, Height=130, Background='#EAE8FF', Border_Radius=12).Create()
UI.Label(Box, Name='Title', Left=16, Top=16, Width=230, Value='Overview').Create()
Box.Title.Set('Today')""",
        ),
        "Splitter": (
            "Resize two child frames with a draggable divider.",
            "Horizontal puts First and Second side by side. Vertical stacks them. Split accepts pixels or a percentage of the room left after the divider. Use Get for the current size in pixels. Bind On_Change to persist the size when the drag ends.",
            """Split = UI.Splitter(Root, Left=16, Top=16, Width=540, Height=260, Split='40%').Create()
UI.Label(Split.Pane('First'), Left=12, Top=18, Width=120, Value='Navigator').Create()
UI.Entry(Split.Pane('Second'), Left=12, Top=18, Width=200, Value='Details').Create()
Split.Bind(On_Change=lambda Event: print(Event.action, Event.value))""",
        ),
        "Dock": (
            "Dock a collapsible panel beside the main view.",
            "Use Panel and Main as parents. Drag the handle to resize or click it to collapse and restore. Dock_To accepts Left, Right, Top or Bottom. Changing the edge preserves the child frames. Get returns the current panel size in pixels.",
            """Dock = UI.Dock(Root, Left=16, Top=16, Width=540, Height=260, Side='Right', Split=170).Create()
UI.Label(Dock.Pane('Panel'), Left=12, Top=16, Width=130, Value='Inspector').Create()
Toggle = UI.Button(Dock.Pane('Main'), Left=12, Top=16, Width=150, Height=38, Value='Toggle panel').Create()
Toggle.Bind(On_Click=lambda Event: Dock.Toggle())""",
        ),
        "Workspace": (
            "Tile independent child frames into editor groups.",
            "Create the host first. Tile takes direct children and lays them out in rows. Specify Columns and Gap in pixels for spacing. Call Tile again after changing the available area.",
            """Desk = UI.Workspace(Root, Left=16, Top=16, Width=540, Height=260).Create()
Groups = [UI.Frame(Desk, Width=100, Height=90).Create() for Index in range(3)]
Desk.Tile(Groups, Columns=2, Gap=6)
UI.Label(Groups[0], Left=10, Top=10, Width=140, Value='Design').Create()""",
        ),
        "Document_Tabs": (
            "Drag a document beyond the tab strip to request a new view.",
            "Use Header_Only for an editor with shared content. Bind On_Change and handle Drop using Event.value, Event.x_root and Event.y_root. The tab stays available until the application explicitly closes it.",
            """Strip = UI.Document_Tabs(Root, Left=12, Top=15, Width=490, Height=38, Header_Only=True,
                         Choices='Main.py, Screen.py', Closable=False).Create()
Strip.Bind(On_Change=lambda Event: print(Event.action, Event.value))""",
        ),
        "Dock_Manager": (
            "Host a panel in a frame or an independent native or browser window.",
            "Create mounts in the parent. Float mounts a fresh host in a separate window on the same UI session. Keep the document outside the host. In On_Dock recreate the view in the original window and delete the floating host. A browser may require popup permission.",
            """def _Detach(Event):
    Host = UI.Dock_Manager(Root, Left=0, Top=0, Width=410, Height=260)
    Host.Float('Details')
    UI.Label(Host, Left=12, Top=12, Width=260, Value='Same application session').Create()
Button = UI.Button(Root, Left=20, Top=20, Width=180, Height=36, Value='Open window').Create()
Button.Bind(On_Click=_Detach)""",
        ),
        "Tabs": (
            "Switch, reorder and close named pages inside one control.",
            "Choices accepts a comma-separated string or a list. Pass a page name to Pane to add children. Reorder takes a zero-based destination index. Close deletes the page and its children. Set Closable=False to protect unsaved forms. Bind On_Change to inspect Event.action and Event.value.",
            """Tabs = UI.Tabs(Root, Left=16, Top=16, Width=540, Height=260, Choices='Editor, Preview').Create()
UI.Entry(Tabs.Pane('Editor'), Left=16, Top=20, Width=240, Value='Keep this text').Create()
UI.Label(Tabs.Pane('Preview'), Left=16, Top=20, Value='Preview').Create()
Tabs.Add('Notes')
Tabs.Select('Editor')""",
        ),
        "Accordion": (
            "Organize related settings under expandable headings.",
            "Select opens a section. Toggle opens or closes it. Multiple=True allows several open sections to share the available height. Expanded returns the open names. Collapsing a section preserves its controls.",
            """Sections = UI.Accordion(Root, Left=16, Top=16, Width=540, Height=300, Choices='General, Display', Multiple=True).Create()
UI.Entry(Sections.Pane('General'), Left=12, Top=12, Width=180, Value='My project').Create()
UI.Label(Sections.Pane('Display'), Left=12, Top=12, Width=180, Value='Appearance').Create()
Sections.Select('Display')""",
        ),
        "Command_Palette": (
            "Find and run a command using a search box, arrow keys and Enter.",
            "Pass strings or rows containing a label, a detail and a zero-argument callback. Search matches words in both columns. Details such as Ctrl+S are display hints. Use your own shortcut binding to handle them. Escape hides the palette unless Navigation supplies a dismissal callback.",
            """Palette = UI.Command_Palette(Root, Left=16, Top=16, Width=540, Height=315, Title='Actions').Create()
Palette.Add('Print report', 'Output', lambda: print('Report requested'))
Palette.Add('Show settings', 'Preferences', lambda: print('Open settings'))
Palette.Focus()""",
        ),
        "Line": (
            "Draw a simple horizontal or vertical divider.",
            "Set Background for the line color. Swap width and height for a vertical rule. A line is a layout control with its own bounds, so leave a few pixels between it and adjacent text.",
            """UI.Line(Root, Left=20, Top=64, Width=280, Height=2, Background='#5549E8').Create()""",
        ),
        "Menu": (
            "Open a contextual menu from a widget event.",
            "Use a dictionary of labels and callbacks for Layout. Nested dictionaries describe submenus. Pass the triggering event to Open for pointer positioning. Keep the menu object alive with the control that opens it. Escape closes the whole menu, including any open submenu.",
            """Trigger = UI.Button(Root, Value='Actions', Left=20, Top=20).Create()
Menu = UI.Menu(Root, Layout={'Reset': lambda: Trigger.Set('Reset done')}).Create()
Trigger.Bind(On_Click=lambda Event: Menu.Open(Widget=Trigger, Event=Event))""",
        ),
    },
    "Text and actions": {
        "Label": (
            "Display a title, hint or changing status message.",
            "Set replaces the visible text. Use Get to read it. In Designer, edit Value for the initial text and use app.Status.Set in the event handler when the label is named Status.",
            """Status = UI.Label(Root, Left=24, Top=28, Width=260, Value='Starting').Create()
Root.After(800, lambda: Status.Set('Ready'))""",
        ),
        "Button": (
            "Run a Python callback when a user presses a control.",
            "On_Click fires on press. Use On_Release for work that should happen on release. Get returns a pair containing text and icon. To change only the text, pass just the first argument to Set.",
            """Button = UI.Button(Root, Left=24, Top=24, Width=160, Height=40, Value='Save', Background='#5146DE', Foreground='#FFFFFF').Create()
Button.Bind(On_Click=lambda Event: Button.Set('Saved'))""",
        ),
        "Entry": (
            "Read and edit a single line of text.",
            "Placeholder is a hint when the field is empty. Get returns the current text. Convert numeric input explicitly and handle invalid values. Secure masks the display. It does not encrypt the underlying text.",
            """Field = UI.Entry(Root, Left=20, Top=20, Width=220, Placeholder='Your name').Create()
Greet = UI.Button(Root, Left=20, Top=80, Width=220, Value='Say hello').Create()
Greet.Bind(On_Click=lambda Event: Greet.Set('Hello ' + Field.Get()))""",
        ),
        "Text": (
            "Collect notes or display multiline output.",
            "Set replaces the document, Add appends and Clear empties the editor. Read Get before replacing content. For a programming editor, use Code.",
            """Notes = UI.Text(Root, Left=20, Top=20, Width=380, Height=180).Create()
Notes.Set('First line')
Notes.Add('\\nSecond line')""",
        ),
        "Code": (
            "Edit source text with syntax highlighting and line numbers.",
            "Designer uses this same control. Python colors distinguish definitions, calls, built-ins, strings, numbers, decorators and comments in both TK and WB. Enter keeps indentation and adds a level after a block opener. Tab indents selected lines and Shift+Tab moves them back. Set Tab_Size to choose the step. Switch with Theme('basicDark') or Theme('basicLight'). Get returns text without running it. For Python, Editing_Aids=True enables automatic bracket pairing and shortcuts for comment, duplicate and moving lines. Call Edit_Lines with Comment, Duplicate, Up or Down. Refresh Mark_Code after text or caret changes with the saved text and one-based breakpoint numbers. It returns a syntax problem or None. The caller owns breakpoints.",
            """Editor = UI.Code(Root, Left=20, Top=20, Width=500, Height=270, Language='Python', Line_Numbers=True, Editing_Aids=True).Create()
Editor.Set("def Greet(Name):\\n    return 'Hello ' + Name")
Editor.Mark_Code(Original=Editor.Get(), Breakpoints=[2])""",
        ),
        "Compound": (
            "Combine an image and a caption in one control.",
            "Value supplies text and Path supplies the image. Set can update both. Get returns the caption. In Designer use Pick on the Path row to include an image in the export.",
            """Badge = UI.Compound(Root, Left=20, Top=20, Width=180, Height=70, Value='Online').Create()
Badge.Set(Value='Available')""",
        ),
    },
    "Pickers": {
        "Color_Picker": (
            "Choose a six-digit RGB color from swatches, a spectrum or hex text.",
            "Drag the hue strip and color area, then choose Apply. Cancel and Escape preserve the old value. Get returns #RRGGBB or an empty string. Bind On_Change to react to a confirmed change.",
            """Field = UI.Color_Picker(Root, Left=20, Top=24, Width=220, Value="#226456").Create()
Field.Bind(On_Change=lambda Event: print(Event.value))""",
        ),
        "Date_Picker": (
            "Select a local calendar date.",
            "Single arrows change the month. Double arrows change the year. Today selects the current date. Get returns YYYY-MM-DD or an empty string. Call Open with optional Left and Top in screen or browser viewport pixels.",
            """Field = UI.Date_Picker(Root, Left=20, Top=24, Width=220, Value="2028-02-29").Create()
Field.Bind(On_Change=lambda Event: print(Field.Get()))""",
        ),
        "Time_Picker": (
            "Choose local hours and minutes, with optional AM and PM display.",
            "Set Format_24 to False to show a twelve-hour clock. Values always use 24-hour HH:MM. Clear removes the selection. Set and Clear do not fire On_Change.",
            """Field = UI.Time_Picker(Root, Left=20, Top=24, Width=210, Format_24=False, Value="14:30").Create()
Field.Bind(On_Change=lambda Event: print(Event.value))""",
        ),
        "Date_Time_Picker": (
            "Select a date and a time in two steps.",
            "Choose Next to review the time or Back to adjust the day. Apply confirms the complete YYYY-MM-DD HH:MM value. Only one picker opens in each window. Open flips above the field or fits the available area.",
            """Field = UI.Date_Time_Picker(Root, Left=20, Top=24, Width=260, Value="2028-02-29 15:45").Create()
Field.Bind(On_Change=lambda Event: print(Event.value))""",
        ),
    },
    "Fields and keyboards": {
        "Number": (
            "Type a number or step through a range.",
            "Set Minimum, Maximum and a positive Increment that fit Precision. Enter or Done commits the draft. Values outside the limits move to the nearest bound. Invalid text restores the previous value.",
            """Hours = UI.Number(Root, Left=20, Top=24, Value=1, Maximum=24, Increment=0.25, Precision=2, Keyboard='Numeric').Create()
Hours.Step(2)""",
        ),
        "Combo_Box": (
            "Filter suggestions and accept free text.",
            "Type to filter by a case-insensitive match. Use the arrow to open all choices. With a popup keyboard enabled, use the arrow after typing to switch panels.",
            """Service = UI.Combo_Box(Root, Left=20, Top=24, Choices='Inspection, Repair, Calibration').Create()
Service.Add('Maintenance')
print(Service.Search('air'))""",
        ),
        "Masked_Entry": (
            "Guide input with a fixed format.",
            "Use # for a digit, A for a letter and * for a letter or digit. Other characters are inserted literally. Check Valid before accepting the formatted string.",
            """Phone = UI.Masked_Entry(Root, Left=20, Top=24, Mask='(###) ###-####', Keyboard='Numeric').Create()
Phone.Set('5551234567')
print(Phone.Valid(), Phone.Get())""",
        ),
        "Tags": (
            "Create a list with removable labels.",
            "Press Enter or + to add a tag. Use the small cross on each label to remove it. Duplicates are folded into one item. Get returns a list.",
            """Labels = UI.Tags(Root, Left=20, Top=24, Value='Repair, Urgent').Create()
Labels.Add('Workshop').Remove('Urgent')""",
        ),
        "Font_Picker": (
            "Preview a typeface, size and weight before applying it.",
            "Choose families available on the display device. The sample uses a limited size to fit the panel. Apply returns Font_Family, Font_Size and Font_Weight together in Event.value.",
            """Sample = UI.Label(Root, Left=20, Top=80, Width=380, Height=72, Value='Sample').Create()
Fonts = UI.Font_Picker(Root, Left=20, Top=24, Choices='Segoe UI, Georgia, Consolas').Create()
Fonts.Bind(On_Change=lambda Event: Sample.Config(**Event.value))""",
        ),
        "Property_Grid": (
            "Edit related settings in groups.",
            "Use Group.Name keys. Select a row and press Apply or Enter to commit a typed value. Click a Boolean row to toggle it. On_Change includes the key and previous value in Event.args.",
            """Details = UI.Property_Grid(Root, Left=20, Top=24).Create()
Details.Set({'Work.Order': 101, 'Work.Urgent': False, 'Work.Hours': 1.5})
Details.Select('Work.Hours')""",
        ),
        "Toolbar": (
            "Arrange commands and separators in a row.",
            "Separate commands with commas and use | for a divider. Add accepts a text icon and a callback with no arguments. On_Change reports the label and a zero-based index including dividers.",
            """Tools = UI.Toolbar(Root, Left=20, Top=24, Choices='New, Open').Create()
Tools.Separator().Add('Save', lambda: print('Save'), '↓')""",
        ),
        "Status_Bar": (
            "Keep several status messages visible.",
            "Place the bar along the bottom of the screen. Each section has an index starting from zero. Update a single section as work proceeds.",
            """Status = UI.Status_Bar(Root, Left=20, Top=305, Choices='Ready, Local, Draft').Create()
Status.Section(2, 'Saved')""",
        ),
        "Breadcrumb": (
            "Navigate to an earlier part of a path.",
            "Separate levels with a slash. Choose a level to shorten the path. Handle On_Change to update the content and call Set to show another path.",
            """Trail = UI.Breadcrumb(Root, Left=20, Top=24, Value='Home / Projects / Invoice').Create()
Trail.Bind(On_Change=lambda Event: print(Event.value))""",
        ),
        "LED": (
            "Show a named state with a colored light.",
            "Define each label with its #RRGGBB color and set Value to one of those labels. Use an application event to update the state.",
            """Light = UI.LED(Root, Left=20, Top=24, Choices='Idle=#8090A5, Running=#139A69', Value='Idle').Create()
Light.Set('Running')""",
        ),
        "Keyboard": (
            "Share one full keyboard between short fields and multiline editors.",
            "Tap an input, then tap keys. Focus moves to the keyboard while edits go to the selected range in the original field. Done returns focus. Attach with no argument resumes following the last focused input.",
            """Notes = UI.Text(Root, Left=20, Top=16, Width=550, Height=75).Create()
Keys = UI.Keyboard(Root, Left=20, Top=105, Width=550, Target=Notes).Create()
Keys.Attach()""",
        ),
        "Number_Pad": (
            "Use a compact keypad with digits, a decimal point and a minus sign.",
            "Use Target or Attach to pin the keypad to one field. The field applies its own validation. For a floating keypad, set Keyboard to Numeric on the input and omit the fixed keypad.",
            """Amount = UI.Number(Root, Left=20, Top=20, Precision=2).Create()
Pad = UI.Number_Pad(Root, Left=20, Top=80).Create()
Pad.Attach(Amount)""",
        ),
    },
    "Choices and values": {
        "Check": (
            "Represent a single yes or no choice.",
            "Text sets the caption. Get returns the checked state. Set assigns a state and Toggle flips it. Use a group of Check controls when more than one item may be selected.",
            """Check = UI.Check(Root, Left=20, Top=24, Width=210, Text='Show details').Create()
Check.Set(True)""",
        ),
        "Switch": (
            "Toggle a setting immediately.",
            "Value is a Boolean. Get and Set read and assign the current state. An On_Change callback may also run after a programmatic assignment, so avoid calling Set recursively.",
            """Switch = UI.Switch(Root, Left=20, Top=20, Width=76, Height=36).Create()
Switch.Set(True)
Switch.Bind(On_Change=lambda Event: print(Switch.Get()))""",
        ),
        "Radio": (
            "Choose one value from a group of options.",
            "Share one UI.Variable across the buttons and give each a distinct Value. Radio.Get tells whether that option is selected. Variable.Get returns the selected value. Configure a shared variable from on_start for radio groups made in Designer.",
            """Mode = UI.Variable()
for I, Name in enumerate(['Low', 'High']):
    UI.Radio(Root, Left=24, Top=24 + I * 44, Width=150, Text=Name, Variable=Mode, Value=Name).Create()
Mode.Set('Low')""",
        ),
        "Variable": (
            "Share the selected value across radio controls.",
            "Create the variable after GUI and inside the page builder so each browser tab has its own group. It has no visible surface. Use Set to refresh the controls that share this value.",
            """Group = UI.Variable()
UI.Radio(Root, Left=20, Top=20, Width=200, Text='Standard', Value='standard', Variable=Group).Create()
Group.Set('standard')
print(Group.Get())""",
        ),
        "Select": (
            "Choose a value from a drop-down list.",
            "Add items before setting the selection. In Designer, Choices is a comma-separated list. The runtime adds the entries to Select when it builds the screen. Use Add for values that contain a comma. Read the chosen value with Get inside On_Change. Escape dismisses the list without changing the selection.",
            """Choice = UI.Select(Root, Left=24, Top=24, Width=210, Height=38).Create()
Choice.Add(['Small', 'Medium', 'Large'])
Choice.Set('Medium')""",
        ),
        "List": (
            "Show several choices at once.",
            "Add populates the list and Set selects a value. Use Multiple for multi-selection. Check the shape of Get before formatting a multi-selection for display.",
            """Items = UI.List(Root, Left=24, Top=24, Width=200, Height=145).Create()
Items.Add(['Design', 'Build', 'Review'])
Items.Set('Design')""",
        ),
        "Scale": (
            "Choose a number on a linear scale.",
            "Minimum, Maximum and Increment define the available positions. Get returns a number in single-value mode and a pair in range mode. Range(True) enables two endpoints.",
            """Slider = UI.Scale(Root, Left=24, Top=24, Width=320, Height=42, Minimum=0, Maximum=100, Increment=5).Create()
Slider.Set(45)""",
        ),
        "Knob": (
            "Adjust a number with a rotary control.",
            "Knob inherits circular value methods. Give it a square box. Set the limits explicitly if you want units such as volume from zero to one hundred.",
            """Dial = UI.Knob(Root, Left=24, Top=24, Width=110, Height=110, Minimum=0, Maximum=100).Create()
Dial.Set(65)""",
        ),
        "Bar": (
            "Display progress on a horizontal or vertical track.",
            "Progress and Set use a percentage from 0 to 100. Zero sets the starting side. Convert completed units before calling Set. For example, three of eight units is 37.5.",
            """Bar = UI.Bar(Root, Left=24, Top=28, Width=320, Height=14, Foreground='#5549E8', Background='#E9E7FF').Create()
Bar.Set(100 * 3 / 8)""",
        ),
        "Circular": (
            "Visualize a measurement as a circular gauge.",
            "Minimum and Maximum default to zero and one. Pass a fraction for that range or set Maximum to 100 for a percentage. Use a square drawing area.",
            """Gauge = UI.Circular(Root, Left=24, Top=24, Width=120, Height=120, Minimum=0, Maximum=100).Create()
Gauge.Set(75)""",
        ),
    },
    "Data and diagrams": {
        "Tree": (
            "Display a hierarchy with expandable nodes.",
            "Add returns an ID to pass as Parent. Set Node_Tooltip=True for names and descriptions, or give an individual row a Tooltip. Use Remove for one branch and Remove_All to clear every branch. Older calls to RemoveAll work too.",
            """Tree = UI.Tree(Root, Left=24, Top=24, Width=320, Height=230, Node_Tooltip=True).Create()
Parent = Tree.Add(Name='Documents', Tooltip='Browse project files')
Tree.Add(Name='Notes', Description='Today', Parent=Parent)
Tree.Expand(Parent)""",
        ),
        "Table": (
            "Edit data in rows and columns.",
            "Use zero-based row and column indexes. Clear_Selection clears all ranges and resets the anchor. Cell_Text_Mode can show Indicator marks or an Ellipsis for long text without changing the copied value. Set takes the value first. Get reads the specified cell. Wrap a large batch of changes in Begin_Update and End_Update, using finally for the latter.",
            """Grid = UI.Table(Root, Left=20, Top=20, Width=500, Height=250, Rows=4, Columns=3).Create()
Grid.Set('Water', Row=0, Column=0)
Grid.Set('8', Row=0, Column=1)
print(Grid.Get(Row=0, Column=0))""",
        ),
        "Terminal": (
            "Display an interactive shell with a scrollable color screen.",
            "Create is inert by default. Only call Start on explicit user action in a trusted application. The shell runs on the host. Web sessions require GLUONIX_ALLOW_TERMINAL=1 on that host. Use Ctrl+Shift+C to copy and Ctrl+V to paste without pressing Enter. Send accepts one line and presses Enter. You can bind On_Key without replacing terminal input. Ctrl+C interrupts a process without a selection.",
            """Console = UI.Terminal(Root, Left=20, Top=20, Width=520, Height=200).Create()
Start = UI.Button(Root, Left=20, Top=232, Width=134, Height=34, Value="Start shell").Create()
Start.Bind(On_Click=lambda Event: Console.Start())""",
        ),
        "Log": (
            "Keep a scrollable record of application activity.",
            "Use Add to append a row in the order of your columns. The default columns show time, level, source and message. Scroll_To_End follows the newest entry. This log belongs to your app and is independent of Designer Output.",
            """Log = UI.Log(Root, Left=20, Top=20, Width=550, Height=230).Create()
Log.Add(Cells=['09:00', 'Info', 'Startup', 'Ready'])""",
        ),
        "Chart": (
            "Compare values using a chart.",
            "Labels identify categories. Each data series should have one value per label. Set replaces chart data and Add_Series appends another series. Change Chart_Type in configuration for a different display.",
            """Chart = UI.Chart(Root, Left=20, Top=20, Width=510, Height=290).Create()
Chart.Set(Labels=['Mon', 'Tue', 'Wed'], Series={'Glasses': [4, 6, 8]})""",
        ),
        "Flowchart": (
            "Build a diagram from connected nodes and ports.",
            "Add_Node returns a node ID. Pass IDs to Add_Edge with the appropriate sides and port indexes. Export and Import move diagram data between sessions. The diagram does not execute your application logic.",
            """Flow = UI.Flowchart(Root, Left=12, Top=12, Width=560, Height=320).Create()
A = Flow.Add_Node(X=45, Y=90, Title='Start')
B = Flow.Add_Node(X=320, Y=90, Title='Review')
Flow.Add_Edge(From_Node=A, To_Node=B)""",
        ),
    },
    "Media and utilities": {
        "Image": (
            "Display a still image or animated file.",
            "Set accepts a path. Rotate changes orientation. Pass a local path anchored to your script when using UI directly. In Designer use Pick to let Export copy the file.",
            """from PIL import Image
Picture = UI.Image(Root, Left=20, Top=20, Width=200, Height=120).Create()
Picture.Set(Image.new('RGB', (200, 120), '#5146DE'))""",
        ),
        "Dynamic": (
            "Inspect an image by panning and zooming.",
            "Set the image first, then use Zoom_In or Zoom_Out. Reset_View restores the view. Use Editor when you need to keep annotation shapes.",
            """from PIL import Image
View = UI.Dynamic(Root, Left=20, Top=20, Width=400, Height=240).Create()
View.Set(Image.new('RGB', (320, 200), '#177F84'))
View.Zoom_In()""",
        ),
        "Editor": (
            "Draw and revise shapes over an image.",
            "Start with a source image. Use Shape_Mode to choose a drawing tool, Shapes to read the model, and Undo or Redo to navigate changes. Save annotation data separately from the original image.",
            """from PIL import Image
Editor = UI.Editor(Root, Left=20, Top=20, Width=480, Height=300).Create()
Editor.Set(Image.new('RGB', (480, 300), '#E5E8F6'))
print(Editor.Shapes())""",
        ),
        "Scene": (
            "View 3D geometry, meshes and point clouds.",
            "The Designer uses a placeholder so the artboard retains drag gestures. Run with a working OpenGL 3.3 driver on Windows or WebGL 2 in the browser. If the runtime shows an unavailable label, Scene methods will not be present on it. Check with hasattr before calling Add_Box.",
            """Scene = UI.Scene(Root, Left=20, Top=20, Width=480, Height=300).Create()
Scene.Add_Box(Width=1, Depth=1, Height=1, Color='#5549E8')
Scene.Reset_Camera()""",
        ),
        "Explorer": (
            "Display a file explorer window.",
            "Show opens the explorer. Use Open with an existing folder, Selection for the current selection, and Refresh after a change. Paths refer to the Python host. Use GUI.File to let a browser user choose a local file.",
            """from pathlib import Path
Files = UI.Explorer(Root, Title='Project files').Create()
Files.Show(Path=str(Path.cwd()))""",
        ),
        "Network": (
            "Inspect the network settings panel on the Python host.",
            "This optional utility is separate from the Web app launch switch. Administrative operations can affect the host connection. The example selects Dry_Run so changes can be previewed. Keep the panel restricted to trusted local users.",
            """Panel = UI.Network(Root, Dry_Run=True, Show_Dry_Run=True).Create()
Panel.Show()""",
        ),
    },
}
