# Runtime | How it works | State, themes, timers and tasks
Each application window or browser session owns its controls, timers and dictionaries. Use `Root.State` for data shared by the current application's screens. Use `Root.Screen_State[Root.Active]` for values belonging to the current screen.

## React to lifecycle events

The runtime loads custom Python from Main.py, helper files, screens and component definitions. After it creates the widget tree and selects the first screen it calls `On_Start(Root)`, then `On_Show(Root)` and `On_Ready(Root)`. Screen changes call `On_Hide(Root)` before hiding and `On_Show(Root)` after showing the new screen.

```python
def On_Start(Root):
    Root.State["Visits"] = 0
    Root.Shortcut("ctrl+k", Show_Status)

def On_Show(Root):
    Root.State["Visits"] += 1

def Show_Status(Root):
    print(Root.Active, Root.State["Visits"], Root.Inspect())

def On_Resize(Root):
    print(Root.Inspect()["Size"])

def On_Error(Root, Error):
    print("Callback failed", Error)
```

Use `On_Close(Root)` for ordinary application shutdown. Stop, forced termination and a disconnected browser can interrupt cleanup. Persist important work as it changes. Callback errors appear in Output. Startup errors can prevent a window from finishing initialization.

## Move slow work off the UI thread

```python
def On_Ready(Root):
    Root.Task(Calculate, lambda Answer: Finished(Root, Answer))
    Root.Timer(1000, lambda: print("One second elapsed"))

def Calculate():
    return sum(range(10000))

def Finished(Root, Answer):
    Root.State["Answer"] = Answer
    print(Answer)
```

`Task` runs the first function on a worker thread and sends the returned value to the second function on the UI thread. Keep widget operations in the completion callback. To post a callback from your own worker, use `Root.Dispatch_UI(lambda: print("Completed"))`. Each worker shares the application's process.

Use `Cancel = Root.Timer(500, Tick, Repeat=True)` for a repeated callback that takes no arguments. Call `Cancel()` to stop it. A delay is specified in milliseconds. A busy interface can postpone a callback.

## Change colors at runtime

Call `Root.Set_Theme("Auto")` to follow the system or browser again. `Root.Inspect()["Theme_Mode"]` reports the selected mode and `Root.Inspect()["Theme"]` reports the active palette. See [automatic light and dark themes](05_Appearance.md) for a three-button example and the On_Theme_Change handler.

After [binding properties](05_Components.md), call `Root.Set_Theme("Dark")` to update controls in this session. Read the current primary color through `Root.Theme.Primary`. Keep the same token names in every palette. For custom artwork or dynamically created controls, reapply your colors in On_Theme_Change.
