# Designer | Get started | Studio commands and workspace
Choose **Studio +** or click the Gluonix logo at the top left. With keyboard focus in Designer, press **Ctrl+Shift+P**. Type a few words, move with the arrow keys, then press **Enter**. You can also select a result and choose **Open**, or double-click it. Use **Esc** to dismiss the list.

![Searchable Studio commands in the native and web workspace](../Images/studio.png)

Use the **Settings** gear beside Help for [Designer and project settings](03_Tour.md). Studio finds commands. When a command opens a gallery, click a sample to choose it. Use the tabs to change categories. Longer lists have a filter or page controls. Use the mouse wheel to change pages and the arrow keys to highlight an item. Press Enter to open it. In a review, read the changes and choose the named button to confirm.

See [Editor groups and floating tools](03_Groups.md) for multiple monitors, independent views and layout presets. See [Development tools](10_Development.md) for environments, Git, terminal and live updates.

For [responsive layouts](05_Components.md), select one or more siblings and choose **Responsive layout**. Select a container to see **Child layout**. Choose whether its direct children or all descendants should follow it, then check **Preview size**.

Use [Agent access](03_Agent.md) to connect a local MCP client to the current Designer tab.

## Set up a workspace

1. Choose **Welcome and templates**. Start a clean project, use **Recent** to reopen a folder or **Examples** to make a new copy of a [supplied example](03_Templates.md). Put your own saved Python project inside `Templates/Name/` in the projects folder to add a template.
2. Choose **Split** above the artboard to see a screen beside its Python. The screen and file tabs sit above their respective panes. Choose **Code** for file tabs alone or **Design** for screen tabs. Select a widget and use **Code → Widget code** to find its handler. Use **Show widget** to return.
3. Drag the dividers beside Toolbox and Explorer, between Explorer and Properties or above Output. A line shows where the panel edge will land. Release to apply the size or press Esc to cancel. **Workspace layout** collapses panels and resets sizes. On narrow windows the split view hides side panels to give both editors enough room.
4. Choose **Split** beside Events for [two full-height panels](03_Tour.md). Choose **Stack** to restore the vertical layout. In the stacked layout, click the horizontal divider between Explorer and Properties to collapse Explorer. Click the small handle to reopen it. Choose **Workspace layout** and **Panel settings** for preset sizes. Drag a screen tab to reorder screens. The first screen is the application startup screen.
5. Use the [workspace controls](05_Containers.md) to add the same interactions to your own project.
6. Save your projects before closing. Choose **Restore saved workspace** to reopen saved projects, screen selections, code positions, bookmarks and breakpoints after a normal close. Designer stores preferences privately under Temp for that projects folder. An open project has its own undo history.
7. Choose [Graphics manager](10_Graphics.md) to check native OpenGL, change the 3D renderer or prepare Mesa packs for offline exports.

![Design beside the live Python code editor](../Images/split.png)

![Panel settings uses an accordion to select a panel and a size](../Images/panel-settings.png)

## Choose a panel

Use the three dots beside the bottom tabs to see every panel. **Float** opens the selected tool in a separate window. Use **Dock panels** in Studio for more placements. **View Outline** lists definitions with the current file first. **View Dependencies** lists imports and statically resolved links to other files. Select a row to jump to its source.

**View Layout** lists geometry and layout warnings for the current project. **Refresh layout** updates the list after a design change. **Backend compatibility** highlights optional controls and code that may rely on a particular platform. Run the project on both targets to verify its behavior.

## Follow background work

Click the activity on the bottom status bar or choose **Studio → Background tasks**. The panel lists running work and up to twelve recent results for this Designer session. Use the arrows to page through tasks. **Show output** opens the console. Hide the task panel with **×** or Esc.

Builds, tools and exports report their status immediately. Quick searches and Python indexing stay quiet for the first half second. Longer tasks show elapsed time and file counts when available. Other operations include starting previews, checking packages, working with Git and setting up graphics. **Cancel** appears on tasks that support it. See [Track a build](15_Export.md) for compilation and PyCeler.

## Find a file or a symbol

| Command | What happens |
| --- | --- |
| Ctrl+P | Search project screens and Python files. Choose a design row to open the screen. The Project tools tab contains file creation, assets and folder actions. |
| Ctrl+Shift+F or Ctrl+Shift+H | [Search or replace across files](08_Python_Files.md). Click a line and column in Search to select the match. |
| F12 or Alt+F12 | Go to a definition or peek at its source. F12 also follows recognized widget paths to Design. |
| Alt+Left or Alt+Right | Return to a previous location or go forward again. |
| Shift+F12 | Look for references to the symbol. Unresolved names fall back to whole-word project search. |
| F2 | Review a symbol rename. Renaming a shared handler includes matching event bindings and shortcuts. |
| Ctrl+Shift+Space | Show Python suggestions on demand. Ctrl+Space opens the widget picker. |
| Ctrl+. | Review available quick fixes on this line. |
| Ctrl+Alt+N or Ctrl+Shift+L | Add the next occurrence or select all occurrences in this file. Type to edit the selected ranges. Esc ends multiple selection. |
| Shift+Alt+F | Format the current Python buffer using Ruff with isolated settings. Save to keep the result. |
| Ctrl+/ | Comment or uncomment the selected lines. |
| Ctrl+D | Duplicate the current line or selection of lines. |
| Alt+Up or Alt+Down | Move the selected lines one row. |

Some browsers and operating systems reserve shortcuts. The same commands are available through **Studio +**. Use **Project outline** for functions, classes and their first docstring line. **Folded file outline** lets you expand a function or class and jump to a source line. **Toggle bookmark** and **Go to bookmark** remember line numbers for the project.

**Rename identifier by spelling** matches spelling across all scopes. A local variable in another function may share that spelling. Check references first. Strings and comments stay intact. To rename a visual control, change **Name** in Properties. Use **Undo** to reverse a change.

## Keep reusable code nearby

Choose **Insert snippet** at a Python insertion point. You can extend the list with a file such as `Snippets/Examples.py` in your projects folder. Use a literal dictionary. Designer reads the strings without running the file.

```python
{"Report current page": "print(Root.Active)", "Show main": "Root.Show('Main')"}
```

Review the inserted code in context. In a handler, `Root` is the running application. [Runtime services](12_Services.md) covers timers, tasks and shortcuts.

## Recover or compare work

**Local history** keeps up to 30 earlier saved versions for a project path. Select a timestamp to view changes. Minus lines belong to the current version. Plus lines come from the earlier save. Restore one Python buffer or the whole project, review the result, then save. **Undo** reverses a restore.

**New checkpoint** saves a named milestone in the private history folder. Choose design and Python alone or include referenced assets. Named checkpoints remain outside the 30-save rotation. Select one to compare designs. Restoring an asset checkpoint creates a separate project so existing images remain intact.

Automatic history records design and code in Temp. Images remain separate. Keep your complete project folder in source control. If another program edits the same project, reopen the clean tab to reload it or use **Save as** to preserve competing work. See [project folders](09_Projects.md), [responsive components](05_Components.md) and [debugging](10_Debug.md).
