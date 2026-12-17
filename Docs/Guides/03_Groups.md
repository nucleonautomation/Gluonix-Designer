# Designer | Get started | Editor groups and floating tools
Use one project in several views. Keep a design beside its Python handler, compare screens, or move an editor to a second monitor. Each group has a view of the same open project. Saving from a linked editor saves the project.

![Primary design with a linked Python group and editable properties](../Images/groups.png)

## Try two views

1. Open **View** beside the screen tabs, or press **Ctrl+Shift+P** and search for **New code group**.
2. Use the new strip to select a Python file or a design. Add another group to see two files or two designs. Ctrl+wheel changes the view underneath the pointer.
3. Select **Float** to move that group to another window. On desktop, use **Pin** to keep it above other windows. In the browser, allow popups on the Designer origin. A detached tab needs the original Designer page open.
4. Close the floating window or choose **Dock** to return its tabs. The × within a group removes just that view. **Close extra views** returns to the original workspace.
5. Use **···** for the group menu. **Show in primary editor** opens the full set of Designer commands. Use **Max** to enlarge a docked group, then press it again to restore the other groups.

For a second monitor, choose **Detach code** or **Detach design** in Studio. Move the new window to the other monitor. In that window press **Ctrl+Shift+P** for Explorer, **Split this window**, **Full screen** and **Dock**. In a browser use F11 for full screen. Your browser decides where to place a popup.

Code windows have their own Find, project Search, suggestions and Problems. A change in a shared file appears in the other view. Undo also affects the shared project. Design windows offer **Properties** and **Events** for the selected control. Use the primary editor for the full debugger and refactoring tools.

Drag a screen tab off the strip or drag a Python tab vertically out of its row to open a linked view. A drop inside the window chooses the nearest edge. A drop outside requests a floating window. A browser can prevent pointer input outside its viewport, so **Float** is the reliable alternative. Reorder screen tabs on the original strip to change startup order.

## Arrange a workspace

The extra groups share a tiled area on one side of the primary editor. Choose **Split editor right**, **left**, **above** or **below** to move the area and add a view. Drag the divider to change its share of the screen. For a second project, add a group before switching the primary project tab. Project views keep their own history. A linked view shares undo with its source.

Choose **Dock panels** and select a tool. The group title bar supports docking or floating. Open **···** and choose **Auto-hide** for a tool. Its button on the status bar reveals it until the pointer leaves. Use **Dock** to keep it visible. The main inspector and tool panels follow the primary editor.

Choose **Workspace presets** to start with Designer, Developer, Split, Debug or Dual monitor. Save a named arrangement for later. After a normal close, **Restore saved workspace** reopens saved projects and the recorded groups. A native floating window returns to a visible monitor when the previous position is unavailable. The browser controls its own window placement.

## Check responsive layouts

Choose **Device previews** to inspect desktop, tablet and mobile sizes side by side. These are design previews. Edit the original screen and check the result at each size. Use **Layout validation** to locate overlaps, clipped controls, matching text and background colors or small targets at the original design size. Intentional overlaps may appear in this list. Run the project to test real interaction.

## Reuse a style

1. Select a widget and apply its appearance in Properties.
2. Open **Shared widget styles** and choose **Create or update style**. Supply a Python identifier such as Primary.
3. Select more controls and choose **Apply Primary**. A style copies compatible colors, font, border and padding properties and replaces theme bindings for those properties.
4. To change all linked controls, adjust one and update the same style name. **Detach style** leaves its current appearance in place.

Styles travel with the Python project. View positions, panel sizes and zoom remain private to the workstation.
