# Designer | Build screens | On-screen keyboards
Start with **Studio +** and open **Touch_Desk** under **Welcome and templates** > **Examples**. Run the example, select part of the customer name, then tap a key. Try the same thing in Job notes. Each key edits the original field at its cursor or replaces its selection. You can see the change as you type.

## Choose a keyboard

| Layout | How to set it up |
| --- | --- |
| Floating letters and numbers | Select an input in Designer. Change **Keyboard** to **Full** in Properties. |
| Floating digits | Select **Numeric** for a phone number or amount. The field still controls which values are valid. |
| Permanently visible | Leave the fields on **Off** and insert [Keyboard](../../Help/html/ui-keyboard.html) or [Number_Pad](../../Help/html/ui-number_pad.html) from Keyboards. Size it to fit your screen. |

Off is the default. A fixed keyboard follows the most recently focused input in its window. Both layouts work with Entry, Text, Code and the editable areas of Number, Masked_Entry, Combo_Box, Tags and Property_Grid.

## Type and move between fields

Tap the field where you want to type. Focus moves to the floating keyboard when it opens, or to a fixed keyboard when you press a key. **Done** returns focus to the field. Use it to confirm a number, tag or property. Tapping another field switches the target. Closing a keyboard leaves completed edits in place.

Use **Back** to delete a selection or the preceding character. The arrows move the cursor. **Shift** changes the next letter. **#+=** shows symbols and the multiline Undo and Redo keys. In Text and Code, Enter adds a line. Tab inserts a tab in Text and four spaces in Code. In a single-line field, Enter and Tab finish input.

![A floating keyboard above line 351 in the Code editor](../Images/CodeKeyboard.png)

The floating panel tries to fit below or above the field. In a large editor it also checks the cursor line. A fixed keyboard is a good choice when the screen has very little spare space. The full layout uses English QWERTY. The numeric layout includes Clear, a decimal point and minus.

## Connect a fixed keyboard in Python

In a direct UI page builder, leave out Target to share the keys. Pass a widget to Attach to keep typing in a particular field.

```python
Name = UI.Entry(Root, Left=12, Top=12, Width=420).Create()
Notes = UI.Text(Root, Left=12, Top=60, Width=546, Height=120).Create()
Keys = UI.Keyboard(Root, Left=12, Top=192, Width=546).Create()
Keys.Attach(Notes)
Keys.Attach()
```

## Open a floating panel from code

In a Touch_Desk button handler, use Root.Main.Notes.Open_Keyboard() or Root.Main.Hours.Open_Keyboard(Numeric=True). Use Left and Top for a preferred desktop position or browser viewport position. The panel fits within the work area. Opening another panel in that window closes the previous popup.

For a simple direct UI form, set Keyboard on each field.

```python
Name = UI.Entry(Root, Left=16, Top=12, Keyboard="Full").Create()
Hours = UI.Number(Root, Left=16, Top=64, Keyboard="Numeric", Precision=2).Create()
```
