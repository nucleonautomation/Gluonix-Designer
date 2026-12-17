# Designer | Build screens | Events and the code editor
Events connect a widget to a named Python function. A saved mapping such as `On_Click → Add_Glass` tells the runtime which function to call.

![Events for the Add button with its Add_Glass handler](../Images/events.png)

## Connect or disconnect

1. Select the widget and choose **Events**.
2. Click **+ Handler** for the event. Designer adds a function when needed and opens Code.
3. Replace the generated pass statement. Preserve the function name and its three arguments.
4. Choose **Design** and run. The design surface uses pointer input for editing.
5. To detach a mapping, press **×** beside it. The Python function remains available to other widgets.

When you [delete a widget](05_Layout.md), Designer checks its event mappings for unused handlers. Shared functions stay in the project. You can keep or remove an edited handler that has no other known use.

To add an action visually, click the small **+** beside the event. Choose **Widget and code** to open the Python handler or change a widget. **Window** contains actions such as maximize and close. **Screens and themes** lists destinations and palettes. When an action is added to an event with an existing handler, that handler runs first.

## Pick an event

| Event | Typical use |
| --- | --- |
| Click, Release | Start a command on press or finish it on release. |
| Double Click, Right Click | Open a detailed view or a context menu. |
| Change | React to changes in a value control such as Entry. |
| Hover In, Hover Out | Update a hint while the pointer is over the widget. |
| Key | Inspect a keyboard event when the control has focus. |
| Focus In, Focus Out | Display guidance or validate an input when focus moves. |

Support and event fields vary by control. A callback can receive None when a control reports a programmatic update. Prefer reading the named control directly when possible.

## Jump between a widget and its code

Select **Add** in the water tracker, choose **Code**, then **Widget code**. Designer selects `Add_Glass` in its file. You can also right-click a widget in Design and choose **Go to widget code**.

![Widget code selects Add_Glass in Screens/Main.py with Add highlighted in Explorer](../Images/code.png)

- If the widget has several handlers, choose an event. For a widget without a handler, Designer looks for references such as `Root.Main.Summary.Count`. If neither exists, you can open the screen file or explicitly create a handler.
- To go back, place the cursor on a widget path or inside a connected handler and choose **Show widget**. A path on the line takes priority. If several widgets share the handler, choose the screen and widget from the list. In Split, a match on the current screen stays beside your code.
- Designer reads the source without running it. Unfinished Python and names computed at runtime can prevent a match. Use [project search](08_Python_Files.md) to look for the name directly.

Save, Export and Run collect all files. The workspace Undo and Redo actions track up to 100 changes.

## Insert a widget call

Type a dot after a screen, frame or control to see its children and methods. Use Tab or Enter to accept. See [Parents and children](05_Parent_Child.md) for working examples.

Place the cursor inside a function that receives `Root`. In a new project, choose **On_Start** in the Code toolbar. Designer opens the startup function or creates it and selects `pass` so the first call replaces it. Startup runs after Designer connects the saved events.

Choose **Insert code** or press **Ctrl+Space**. Clicking a widget in **Explorer** while Code is open also opens the picker for that widget.

![The Bind tab shows the existing Add_Glass handler, an inline binding and the Open handler button](../Images/code-picker.png)

1. Find a control by widget name, type or screen on the left. All screens in the project are available.
2. Choose **Methods**, **Bind** or **Options**. Filter by name on the right. The arrows above each list change pages.
3. Review the preview and choose **Insert**. The expression replaces the selected text or goes at the cursor. Type over the highlighted argument. **Insert name** inserts only the widget reference, such as `Root.Main.Summary.Count`.
4. Use **Undo** in the Code toolbar to reverse the insertion. While searching, use Up and Down to choose a row, Enter to confirm and Escape to cancel.

Try typing `Root.Main.Summary.Count.Se` in the water tracker and pressing **Ctrl+Space**, then Enter. Designer completes the `Set` call and selects its value. Replace that value with `"Ready"`. The result is `Root.Main.Summary.Count.Set("Ready")`. Choosing **Options** and filtering for `Foreground` gives a `Config` call with the current design color or the widget default.

## Choose a binding

For a project event, choose **Create handler** to connect a named function and jump to its body. **Open handler** jumps to the existing function. These actions update or reuse the Events mapping without inserting a second binding at the cursor.

For a binding controlled by Python, choose **Insert** on the Bind tab. Replace `None` in the generated lambda with an expression. Some widgets supply a different number of arguments, so the picker uses `*Args` for those callbacks. Place the binding in `On_Start` to register it once per application instance.

```python
def On_Start(Root):
    Root.Main.Add.Bind(On_Hover_In=lambda Event: Root.Main.Hint.Set("Click to add a glass"))
```

A direct binding can replace an existing handler for the same event. Check the connected name in the Bind list before inserting one.

For initialization, define [On_Start](12_Callbacks.md). To control a widget after renaming it, review [Names and references](13_Renaming.md).
