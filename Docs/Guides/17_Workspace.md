# Python UI | Start in Python | Shared layout widgets in Python
Use the same five UI classes in TK and WB. Create a container first. Pass the frame returned by `Pane(Name)` to the child constructor. Move or hide the pane without rebuilding its children.

## Try the complete example

Run the bundled example with `python -B Program/Workspace.py --base TK` or `python -B Program/Workspace.py --base WB`.

Save the following script beside the UI package. Run it with `python -B Example.py TK` or `python -B Example.py WB` in separate processes.

```python
import sys
import UI

Mode = sys.argv[1] if len(sys.argv) > 1 else "TK"
Root = UI.GUI(Base=Mode, Title="Workspace", Width=980, Height=560,
              IP="127.0.0.1", Port=0, HTTPS=False)

def Build():
    Dock = UI.Dock(Root, Left=0, Top=0, Width="100%", Height="100%",
                   Side="Left", Split=220).Create()
    Sections = UI.Accordion(Dock.Pane("Panel"), Left=0, Top=0,
                            Width="100%", Height="100%",
                            Choices="Project, Preferences").Create()
    Split = UI.Splitter(Dock.Pane("Main"), Left=0, Top=0, Width="100%",
                        Height="100%", Split="48%").Create()
    Tabs = UI.Tabs(Split.Pane("First"), Left=0, Top=0, Width="100%",
                   Height="100%", Choices="Editor, Notes", Closable=False).Create()
    UI.Entry(Tabs.Pane("Editor"), Left=12, Top=14, Width="85%",
             Value="Switch pages and return").Create()
    UI.Label(Tabs.Pane("Notes"), Left=12, Top=14, Width=180, Value="Project notes").Create()
    UI.Label(Sections.Pane("Project"), Left=10, Top=12, Width=170,
             Value="My workspace").Create()
    UI.Label(Sections.Pane("Preferences"), Left=10, Top=12, Width=170,
             Value="Display settings").Create()
    Commands = UI.Command_Palette(Split.Pane("Second"), Left=0, Top=0,
                                  Width="100%", Height="100%").Create()
    Commands.Add("Open notes", "Page", lambda: Tabs.Select("Notes"))
    Commands.Add("Toggle tools", "Side panel", Dock.Toggle)
    Commands.Add("Equal widths", "Layout", lambda: Split.Set("50%"))
    Commands.Focus()

Root.Page(Build)
Root.Start()
```

## Control a running layout

- [UI.Splitter](../../Help/html/ui-splitter.html) accepts pixels and percentages. `Set("50%")` requests an equal split. `Get()` reports the resolved size in pixels. A drag converts the current setting to pixels.
- [UI.Dock](../../Help/html/ui-dock.html) adds `Collapse()`, `Expand()`, `Toggle()`, `Is_Collapsed()` and `Dock_To("Right")`. The panel returns to its last requested size when reopened.
- [UI.Tabs](../../Help/html/ui-tabs.html) returns the new frame from `Add("History")`. `Reorder("History", 0)` moves it to the first position. `Select("History")` activates it. `Close("History")` destroys that frame and its children.
- [UI.Accordion](../../Help/html/ui-accordion.html) supports `Toggle("Project")` and `Select("Preferences")`. Read `Expanded()` for the actual open sections. With `Multiple=True`, open sections share the available room.

![The same running controls after dragging the divider, moving Reports and filtering commands](../Images/containers-changed.png)

## Search and respond

[UI.Command_Palette](../../Help/html/ui-command_palette.html) accepts strings or rows of three values through `Set_Commands`. Use a label, a right-hand hint and a zero-argument callable. Set the callable to `None` for a selection you handle through **On_Change**. `Search("open")` returns matching labels. `Choose()` accepts the highlighted result. Passing an index chooses that row in the filtered list, starting at zero.

```python
def Connect(Commands, Tabs):
    def Results(Query):
        return [(Name, "Open tab", lambda Key=Name: Tabs.Select(Key))
                for Name in Tabs.Panes() if Query.casefold() in Name.casefold()]
    Commands.Set_Commands([], Provider=Results)
    Commands.Navigation(Dismiss=Commands.Hide)
```

The provider runs during typing. Keep it fast. A row callback runs after **On_Change**. Use one path for each side effect. Keyboard shortcut hints are labels. Bind keyboard actions separately.

## Handle changes

Call `Control.Bind(On_Change=Handler)`. A direct UI handler receives one event. Read `Event.sender`, `Event.action` and `Event.value`. A Designer handler receives `Root, Widget, Event`.

| Widget | Actions | Event value |
| --- | --- | --- |
| Splitter | Resize | First pane width or height in pixels |
| Dock | Resize, Collapse, Expand, Dock | Panel size, zero when collapsed |
| Tabs | Select, Move, Close | Page name. Move includes previous and index. |
| Accordion | Expand, Collapse | Section name |
| Command_Palette | Choose | Command label. The event includes index and detail. |

In a browser, store controls and state inside the page builder or a per-session object. Each browser session needs its own layout. For the visual workflow see [Panes, tabs and command search](05_Containers.md).
