# Designer | Get started | Make a counter
Build a screen from scratch and test it with the same code on TK and WB.

## Arrange the screen

1. Choose **New**, enter `Counter`, choose a parent folder and confirm. The first screen is Main.
2. Click **Label**. Set **Name** to `Count` and **Value** to `0`. Apply the changes.
3. Drag **Button** below the label. Name it `Increment`, set Value to `Add one` and apply.
4. Select Increment. Choose **Events**, then **+ Handler** beside Click.

## Write the callback

Designer creates a function in Code. Replace that function with this one. Keep a single definition with this name.

```python
def Increment_On_Click(Root, Widget, Event):
    Root.State['count'] = Root.State.get('count', 0) + 1
    Widget.Parent.Count.Set(str(Root.State['count']))
```

Click **Design** to return to the layout. Choose **Save**. A preview only uses the latest edits when you start it again.

## Verify the result

Run and press Add one twice. The label should display 2. Stop, switch the target in **Settings** → **Run & Debug**, save and press **Play** again. You should see 0 in the new instance. If it stays at 0 after clicking, check the **Click** binding and the exact capitalization of Count in Explorer.

## Add a reset button

Add another Button named `Reset` with a Click handler. Replace its generated body with the following.

```python
def Reset_On_Click(Root, Widget, Event):
    Root.State['count'] = 0
    Widget.Parent.Count.Set('0')
```

For a two-screen version, follow [Screen navigation](07_Screens.md).
