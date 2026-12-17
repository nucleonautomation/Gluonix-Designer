# Designer | Build screens | Components and responsive layouts
Select a frame containing a label and a button. Open **Studio +**, choose **Components** and select **Create from selected frame**. Give it a Python name such as `Order_Card`.

## Reuse a frame

1. Select **Components** and **Insert Order_Card**. Move the new frame beside the first.
2. Change a child label. Every linked copy receives the edit. The containing frame keeps its own position and name.
3. Access each child through its own parent. Inside a shared click handler use `Widget.Parent` to find the current instance. The running copies hold independent values.
4. Choose **Detach selected frame** before customizing only one copy. Detach inner components before creating a larger component.

Keep the definition in `Components/Order_Card.py` with the project. The screen file stores instance identities. Component Python runs once in the common project namespace. A shared definition does not create a separate Python module for every instance.

## Arrange controls

Ctrl-click or Shift-click siblings to select them. Apply a common property to update the selected controls that support it. Drag an Explorer row onto another frame or the screen to reparent it. Literal paths starting at `Root`, `App` or `app` are updated on a move. Check dynamic lookups and variables that refer to the old parent yourself.

Use **Arrange selection** to group, ungroup, move a branch to the front or back, distribute at least three siblings, zoom, lock movement or hide controls. Pink guides mark matching edges and centers as you drag. Lock and hide affect your editing session. Use **Unlock all** and **Show all** to clear them.

## Move a design between projects

- **Frame library** saves a selected frame under `Library` in the projects folder. Insert an independent copy from that menu in a different project.
- For a second window using the same projects folder, select controls and choose **Copy to another window**. Copy the key and choose **Paste from another window** in the destination. The key works for 15 minutes. Transfers stay under private Temp until cleared.
- Use [Compare](09_Compare.md) for side-by-side review. Cross-project copies use independent controls and resolved colors. Review copied handlers for imports, application state and references outside the selection.
- Choose **Assets** to find tracked image references, duplicates, missing files and files without a tracked use. Click a usage to select the control. Replacing an image updates visual references. Python-only paths may still need editing.

## Resize controls with the window

Controls keep their design size by default. Choose **Studio +** and **Responsive layout** to change how a widget or container follows its parent. The dialog shows the current rule. For a group it shows the selection count and either the shared rule or **Mixed settings**.

1. Ctrl-click siblings or hold Ctrl and drag a selection rectangle around them in the same container or pane.
2. Choose **Studio +**, **Responsive layout**, then a preset in **Size and position**. For a row, column, grid or **Custom layout**, open **Flow and custom rules**. One choice applies to every selected item. **Undo** reverses that change for the group.
3. Choose **Studio +** and **Preview size**. Compare **Laptop** and **Mobile**, then choose **Design size** to resume editing. Run the app and drag a window edge to check intermediate sizes.

![Size and position presets for a selected frame](../Images/responsive_selection.png)

| Choose | What changes |
| --- | --- |
| Stretch width | Keeps the left and right margins. Height stays the same. |
| Stretch both | Keeps all four margins as the parent changes size. |
| Bottom right | Keeps the bottom and right margins while the item stays the same size. |
| Scale proportionally | Sets the width to half the parent and preserves the item's aspect ratio. |
| Half to full | Starts at the left edge with half the available width. At 600 pixels or less it fills the width. |
| Row, Column or Grid | Arranges selected siblings together. Grid switches from two columns to one at 600 pixels or less. |
| Fixed | Keeps the design geometry even when a parent supplies a different rule. |

## Make children follow a container

Select a Frame, Splitter, Dock, Tabs or Accordion. First choose **Responsive layout** and set how the container itself resizes. Then open **Studio +** and **Child layout**. You can also reach it from **Responsive layout** under **Flow and custom rules**. Choose **Arrange** for a row, column or grid. Open **Defaults and overrides** to reset rules. With several containers selected, this choice applies to each of them. In a mixed selection, Child layout acts only on the containers.

![Child layout inheritance and scaling options for a frame](../Images/child_layout.png)

Try a frame named **Outer** with another frame **Inner** inside it and a button inside **Inner**.

1. Give **Outer** the **Stretch width** rule. Initially, **Inner** and its button keep their own sizes.
2. Select **Outer**, choose **Child layout** and **Direct children inherit**. Make the window 100 pixels wider. **Inner** gains 100 pixels. The button keeps its design width.
3. Switch to **All descendants inherit**. Now both **Inner** and the button gain 100 pixels. Changing the rule on **Outer** updates the branch, including controls added later.
4. For a different result, choose **Scale all descendants**. Doubling the width of **Outer** doubles horizontal positions and widths at each level. Vertical positions and heights follow the height ratio. **Scale direct children** stops after one level. Font sizes stay unchanged.

Inheritance uses the same rule at each level. Percentages and breakpoints use the immediate container or named pane. A 50% rule inside a frame that is itself 50% wide produces a child one quarter of the outer width. Stretching side-by-side controls can make them overlap. To arrange direct children together, choose **Row**, **Column** or **Grid** in **Child layout**.

## Keep or reset exceptions

A child's own responsive rule takes priority. For example, choose **Fixed** for a button that should stay the same size. A local rule affects that item alone. An **All descendants inherit** setting continues below it until a nested container specifies its own child layout.

- To reset selected controls, choose **Responsive layout** and **Use inherited layout**. Without a parent rule they return to fixed geometry.
- To reset one level, choose **Child layout** and **Clear direct overrides**. This keeps nested containers' child settings.
- To reset the entire branch, choose **Clear all descendant overrides**. It removes local rules and nested child settings below the selected containers. The selected containers keep their own settings. These reset actions appear when there are overrides to clear. Use **Undo** to restore them.
- Choose **Independent children** on a nested container to stop inheritance below it. **Default child layout** removes that choice and follows any applicable ancestor setting.

## Write a custom rule

**Custom layout** accepts a Python dictionary. This example stretches across half the parent, then uses the full parent width at 600 pixels or less.

```python
{"left": 0, "width": "50%", "min_width": 80, "breakpoint": 600, "compact": {"width": "100%"}}
```

Use `left`, `top`, `width` and `height` with integer pixels or percentages. In `anchor`, the letters l, r, t and b refer to the four edges. Opposing edges stretch the dimension. Set `aspect` to `True` for a proportional height. Limits include `min_width`, `max_width`, `min_height` and `max_height`. Use `gap` for flow spacing and `columns` for a grid. Use **Child layout** separately to decide which children follow this rule.

Projects with responsive controls follow the browser viewport. Native windows start at the design size. Test the smallest size you intend to support. Fixed controls can still overlap or fall outside the page.

## Share a palette

New projects use [automatic light and dark themes](05_Appearance.md). Choose **Use Auto** in Application themes to enable it on an older project.

Choose **Application themes**, open **Bindings and defaults**, then bind Background, Foreground or Font_Size to a token. Try **Primary** on a button, **Background** on the screen and **Font_Title** on a heading. Change the application palette to see all bound properties update together. Select siblings to bind a property they share in one action. **Use literal property** removes that binding from the selection.

Choose **Edit or copy palettes** to transfer the dictionary or add your own names. Include every bound token in each palette. Use six-digit hex colors and integer sizes named with `Font_`. The Designer light and dark switch controls your workspace separately.
