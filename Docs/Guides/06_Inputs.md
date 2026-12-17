# Designer | Build screens | Forms and navigation
Open [Touch_Desk](03_Templates.md) and run it. Type a customer name and ten phone digits. Choose **Check** to see the light turn green. Change the hours or edit a note to return the job to Draft. To build a similar screen, add these controls from Toolbox.

## Fields

| Control | Try this in Properties |
| --- | --- |
| [Number](../../Help/html/ui-number.html) | Set Precision to 2 first. Set Increment to 0.25, Minimum to 0 and Maximum to 24. Use the step buttons or enter hours directly. |
| [Masked_Entry](../../Help/html/ui-masked_entry.html) | Set Mask to (###) ###-####. Each # accepts one digit. A accepts a letter and * accepts a letter or digit. Use Valid() to test completeness. |
| [Combo_Box](../../Help/html/ui-combo_box.html) | Set Choices to Inspection, Repair, Calibration. Type part of a word or enter a new value. Use the arrow to browse. |
| [Tags](../../Help/html/ui-tags.html) | Start with Workshop, Standard as Value. Type another tag and select +. Click the cross to remove it. Get() returns a list. |
| [Property_Grid](../../Help/html/ui-property_grid.html) | Set Choices to Work.Order=101, Work.Urgent=False, Work.Bay=2. Click a Boolean row to toggle it. For other values, select the row, edit the bottom field and choose Apply. |

Choose a [keyboard](06_Keyboard.md) on any of these fields. In a Combo_Box with a floating keyboard, close the keyboard and use the arrow to open the list. The two panels share space.

## Edit properties in code

Call Set with a dictionary to keep string, integer, decimal and Boolean types. A failed conversion leaves the previous value in place. In a handler for On_Change, read Event.args["key"], Event.args["previous"] and Event.value. The grid edits its own copy. Write the accepted value back to your application when needed.

```python
def Load_Details(Root, Widget, Event):
    Grid = Root.Main.Details
    Grid.Set({"Work.Order": 101, "Work.Hours": 1.5, "Work.Urgent": False})
    Grid.Select("Work.Hours")
```

## Choose a font

Add [Font_Picker](../../Help/html/ui-font_picker.html) from Pickers. Enter a comma-separated list of families in Choices. The sample changes as you choose a family, size and bold weight. Apply sends all three settings to On_Change. Installed fonts can differ by device.

![Font family, size and weight controls with a live sample](../Images/FontPicker.png)

```python
def Set_Font(Root, Widget, Event):
    Notes = Root.Main.Notes
    Notes.Config(Value=Notes.Get(), **Event.value)
```

## Navigation

Add a [Toolbar](../../Help/html/ui-toolbar.html) with Choices set to **Check, |, Undo note, Redo note**. A vertical bar makes a separator. Connect On_Change and check Event.value for the chosen label. Use Add from Python to supply a text icon and a callback.

Place a [Status_Bar](../../Help/html/ui-status_bar.html) at the bottom. For three sections, set Choices to **Ready, Local, Draft**. Update the third with Root.Main.Status.Section(2, "Saved").

Set [Breadcrumb](../../Help/html/ui-breadcrumb.html) Value to **Home / Workshop / Job**. Clicking Workshop shortens the path to the first two levels. Use Event.value to navigate and Set to restore a deeper path.

Use [LED](../../Help/html/ui-led.html) to indicate a state with both a label and a light. Set Choices to **Ready=#139A69, Draft=#DB8424**, then set Value to **Draft**. The current label must exist in Choices. Call Set("Ready") when the job passes validation.
