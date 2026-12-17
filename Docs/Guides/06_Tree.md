# Designer | Build screens | Tree rows and tooltips
Add a **Tree** from **Data** in the Toolbox. Name it **Files**. Turn on **Node Tooltip** in Properties to show each row's full name and description. Set **Tooltip Delay** in seconds. Choose **Tooltip On Click** to also show a hint when a user clicks a row.

![The Notes row showing its name and description](../Images/TreeHint.png)

## Fill a tree from Python

This example uses a screen named Main. Place the code in Main.py. If you already have an On_Ready function, add the statements inside it.

```python
def On_Ready(Root):
    Files = Root.Main.Files
    Parent = Files.Add("Documents", Tooltip="Browse project files")
    Files.Add("Notes", Parent=Parent, Description="Today")
    Files.Add("Archive", Tooltip="")
    Files.Expand(Parent)
```

Hover over Documents to see the custom message. Move to Notes to see the automatic label and description. Archive has an empty hint, so it stays quiet. Each call to Add returns an ID. Use that ID to address a specific row even if two labels are identical.

## Change a hint

Use **Tooltip** on Add or Edit for one row. Set **Node_Tooltip=True** on the tree for automatic hints. Both are optional. A string in the tree's **Tooltip** setting supplies a fallback when automatic hints are off. Use **Tooltip_Max_Width** to control wrapping. Very long hints end with an ellipsis when space runs out. The full text stays in the tree.

```python
Files.Edit(ID=Parent, Tooltip="Open documents")
Files.Edit(ID=Parent, Tooltip=False)
```

The second call restores the default hint for this row. To suppress it entirely use Tooltip="". Tooltips follow a row through export, import and undo.

## Clear or reload

Use **Remove(Parent)** to delete one branch with its descendants. **Remove_All()** clears every root, including collapsed branches, and resets selection and scrolling. Older scripts can use **RemoveAll()**. Both names call the same method. **Clear()** is also supported.

```python
Files.Remove_All()
Files.Undo()
Files.Redo()
```

With history enabled, one Undo restores the previous tree after clearing it. Repeating a clear on an empty tree leaves that undo step intact. To reload without taking a snapshot use **Remove_All(Push=False)**. Tags are retained so the next set of rows can reuse their styles.

See the [Tree SDK reference](../../Help/html/ui-tree.html) for all methods and style settings.
