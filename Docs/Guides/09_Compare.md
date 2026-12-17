# Designer | Project files | Compare designs and copy between projects

Keep several projects open in one window. Each project has its own screens, Python files, selections, zoom, undo history and recovery copy. Choose **Compare** to see two screens together.

![Three projects open above the screen tabs](../Images/project-tabs.png)

## Open several projects

1. Choose **Open**. Click a row to select it. Choose **Open**, press Enter or double-click to open it. Repeat to add another tab. **New** also creates a tab. Existing tabs stay open.
2. In Native Designer, choose **Browse files** to select several Main.py files from your projects. In Web Designer, **Import folder** uploads the selected folder to the host and opens a project or its immediate project subfolders as unsaved copies. Include referenced images in `Assets`. Choose a folder containing only the files you intend to upload.
3. Click a project in the top bar. The number beside the tabs opens a list with paths, including tabs hidden in smaller windows. Choose a screen in the row above the design area. Returning to a screen restores its selection and view.
4. A dot indicates an unsaved project. **Save** applies to the active tab. Click **×** on a tab or beside a row in the project list. You can also select a row and choose **Close project** without switching projects. Choose **Keep open** to return and save before closing. **Discard changes** removes that tab’s recovery copy.

Opening an already open file returns to its tab. If the file changed outside Designer and the tab has no edits, opening it again reloads the file. For a conflict, use [Save as](09_Projects.md) to keep a separate copy. The preview process is shared across tabs. Stop it before running another project.

## Compare two screens

Choose **Compare** on the design toolbar. Select the **Source** on the left and the **Target** on the right. Choose any screen from an open tab, including another screen in the same project. **Swap** changes the direction. The active project's saved copy is available as a read-only source when a baseline exists.

![Compare the Camera panels design with Studio monitor and select the missing second camera](../Images/compare-design.png)

The table matches controls by their path within each screen. For example, `Camera_1.Start` and `Camera_2.Start` are separate controls. **Changes only** hides equal rows. The property counter cycles through changed values, including event names. Use the page arrows or mouse wheel to see additional rows. Renaming or moving a control to a different parent changes the path and may show two separate rows.

## Choose what to transfer

| Action | What happens in the target |
| --- | --- |
| **Copy selected** | Click source controls or their table rows to select several. A selected frame brings all its children. A matching parent frame receives the copy when available. Otherwise the control goes on the screen. A duplicate sibling gets a new name. |
| **Apply properties** | Select controls with matching paths and types. Replace all their properties, including position and size. The target keeps its IDs, events and children. |
| **Copy screen** | Add a separate screen with the complete layout and fresh IDs. An existing screen with the same name stays intact. |
| **Copy** and **Paste** | For a quick transfer outside Compare, select controls, click Copy, switch project tabs, select a destination frame or the screen and click Paste. |

The receiving project becomes active. Use **Undo** to reverse the transfer in one step or **Redo** to restore it. Save after you have reviewed the result. You can repeat the process with different sources. Assets copied into a project folder remain on disk after Undo so other controls can still use them.

## Review Python

Choose **Python** in Compare, select a filename and use **Changes only** to isolate edits. **Copy as new file** adds an editable Python tab to the target. Filename conflicts receive a numeric suffix. All Python files run in the same namespace. Review duplicate definitions and startup code before running.

![Compare two versions of the same Python handler](../Images/compare-python.png)

When copying controls between projects, Designer brings over ordinary bound functions and directly called helper functions. It renames conflicting functions and adjusts explicit control paths where possible. A missing handler is disconnected and reported in Output. Check imports, globals, decorators, dynamic references, startup hooks and dependencies outside the selection. Copies inside one project share the existing functions. Prefer [handlers using Widget.Parent](05_Parent_Child.md) when a panel needs to work in several places.

Opening, comparing and copying do not run project Python. Only run trusted projects. Check both targets before distributing a merged design.

