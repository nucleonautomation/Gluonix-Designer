# Runtime | How it works | Root, Widget and Event
Each application window or browser session has its own `Root`. Designer connects an event to a function that receives `Root`, the specific `Widget` that fired, and the underlying `Event`.

## Connect a control to an action

Select a widget and open **Events**. Choose **+** for an event. For example, assign **Toggle fullscreen** to a button click, or bind **Always On Top** to the change event of a switch. Use **Close application** for a visible exit. Window actions apply to Native. You can also show a screen, change a theme or update a compatible widget.

Designer adds a named Python function to the screen. If the event already has a handler, the new function calls it first. Review the result in Code or use Undo. Test the target widget with the chosen operation and value type.

## Navigate a project

| Expression | Result |
| --- | --- |
| `Root.Main.Camera_1.Status` | Status in the first camera frame on Main. |
| `Root.Children["Main"]` | The screen named Main. |
| `Widget.Parent` | The immediate frame or screen. A screen's parent is Root. |
| `Widget.Parent.Status` | A sibling named Status. |
| `Widget.Children` | Read-only mapping of direct child names to controls. |
| `Widget.Name` | Local name such as Start. |
| `Widget.Path` | Full runtime path such as Root.Main.Camera_2.Start. |
| `Widget.Root` | The application instance. |
| `Widget.Control` | The underlying UI object. Use this when a UI method shares a navigation name, such as Tree.Parent or Compound.Path. |
| `Root.Show("Main")` | Switch screens while keeping their contents. |
| `Root.Active` | Name of the visible screen. |
| `Root.State` | Dictionary for this application instance. |
| `Root.After(2000, Function)` | Schedule a callable after a delay in milliseconds. |
| `Root.Close()` | Request window closure. |
| `Root.Root` | The underlying UI.GUI window, retained for compatibility. |

## Initialize and handle a click

On Main, create a label named Status, an entry named Email and a button named Submit. Connect Submit's Click event. All three widgets should be siblings.

```python
def On_Start(Root):
    Root.State["attempts"] = 0
    Root.Main.Status.Set("Enter an email address")

def Submit_On_Click(Root, Widget, Event):
    Form = Widget.Parent
    Value = Form.Email.Get().strip()
    Root.State["attempts"] += 1
    if not Value:
        Form.Status.Set("Email is required")
        return
    Form.Status.Set("Thanks, " + Value)
    Root.After(2000, lambda: Form.Status.Set("Ready"))
```

The runtime loads every Python file, creates the screens, connects the saved handlers, shows the first screen and then calls `On_Start`. Keep widget access inside functions. Use `Root.Bind(Widget, "On_Click", Function)` for a runtime handler connected in code. Direct `Widget.Bind` also accepts a three-argument handler or an ordinary UI callback.

Some change events have no event data. Read `Widget.Get()` when appropriate. Setting a control from its own change callback can fire that callback again. Compare values before assigning. See [the panel example](05_Parent_Child.md) for a reusable handler.

## Earlier 10.1 projects

Existing two-argument handlers, `App.Show`, `app.show`, `App.State`, `app.state` and `on_start` remain supported. If both startup functions exist, `On_Start` wins. The old `App.Count` shortcut and `App.Widgets` lookups work for unique names. An original control from a pre-ID project keeps its old shortcut after duplication. Code that names that original still targets it. Use `Widget.Parent` for shared behaviour.

Opening an old 10.1 document assigns internal identities in memory. Save a copy to persist them. Use the updated runtime and Designer for projects containing repeated names. For 7.7, [import the original project folder](14_Migration.md) and review the converted code.
