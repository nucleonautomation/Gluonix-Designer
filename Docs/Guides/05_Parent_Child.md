# Designer | Build screens | Parents, children and duplicate panels
Give controls a name that makes sense inside their frame. Two frames can both contain `Start`, `Stop` and `Status`. The path from `Root` identifies which one you mean.

![Camera 2 is running while Camera 1 is stopped](../Images/camera-panels.png)

## Try the sample

From the Gluonix folder, open the example using either command.

```powershell
python -B Designer.py Program/Camera_Panels/Main.py
python -B Designer.py --base WB Program/Camera_Panels/Main.py
```

Choose **Save as** to work on your own copy. Run the project. Click **Start** on the second panel. Only its status changes. The sample simulates a status display and uses no camera hardware.

## Duplicate an entire frame

1. In Explorer, select `Camera_2`, the frame that contains the four child controls.
2. Choose **Duplicate**. The new frame becomes `Camera_3`. Its children keep their names, positions inside the frame, properties and event bindings.
3. Move the new frame away from the original. Increase the screen width or height first if you need more room. Select its `Title` label and change **Value** to `Camera 3`.
4. Run again. All three panels use the same Python handlers. Duplicate also works on frames inside frames.

To copy a branch into another frame, use **Copy**, select a different destination frame and choose **Paste**. Only a name that conflicts with another child at the destination needs to change. The editor stores separate IDs for each copy, including children that keep their display names.

## Choose between a fixed path and a relative path

Use an absolute path to address a particular panel. In a shared function use `Widget.Parent` to reach the panel that received the click.

```python
def Start_Click(Root, Widget, Event):
    Camera = Widget.Parent
    Camera.Status.Set("Running")
    Widget.Disable()
    Camera.Stop.Enable()
```

If this function always used `Root.Main.Camera_1.Status`, clicking a button in any copy would update Camera 1. Duplicating controls preserves their handler connections. It does not rewrite the logic inside a shared function.

## Complete a path

Type `Root.Main.Camera_2.` inside a function. The suggestion list shows that frame's children and methods. Keep typing to filter. Use the arrow keys and Tab or Enter to accept a result. Escape closes the list.

![Member suggestions for Camera 2 with its own Title, Status, Start and Stop](../Images/child-completion.png)

Use **Ctrl+Space** for the full [widget picker](08_Events.md). The parent path distinguishes identically named controls. For a shared handler, type `Widget.Parent.` to find siblings. The editor uses a connected widget as the example. Verify that all copies contain the sibling your function needs.

See [Root, Widget and Event](12_Callbacks.md) for navigation and [Renaming safely](13_Renaming.md) for changes to existing projects.
