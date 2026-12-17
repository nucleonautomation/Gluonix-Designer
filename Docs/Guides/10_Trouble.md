# Designer | Project files | Troubleshooting and shortcuts
When a Designer command fails, check **Output**. Choose **Details** beside the error to read the full message. For preview errors, correct the project, then stop and relaunch the preview.

## Common problems

| Symptom | Check |
| --- | --- |
| Missing PIL or websockets | Install requirements with the same interpreter that launches Designer. |
| Terminal cannot start | Check **Output → Details**. For missing terminal packages, install the [Designer requirements](02_Install.md) in the Python environment that launches Designer. Web terminals also need [host permission](10_Development.md). |
| TK cannot start | Check that Python includes Tkinter and a graphical desktop is available. |
| Browser says not found | Use the current launch URL, including its unique path. Closing the server invalidates that address. |
| Browser is blank | Check that the server is still running and that JavaScript and WebSockets are available. Restart on a free port. |
| Button does nothing | Test in Run. Check Events, the callback name and its arguments. New handlers take Root, Widget and Event. |
| Change seems lost | Apply field edits before switching widgets. Restart a running preview to load new code. |
| Widget not visible | Check the selected screen, Display, parent bounds, coordinates and zoom. Use Explorer to select it. |
| Control moved after changing mode | Flow sets vertical positions. Use Place for independent coordinates. |
| Image missing | Pick the image again and keep its Assets folder with your project. |
| Unavailable Scene | Use [Graphics manager](10_Graphics.md) to check OpenGL 3.3 or download Mesa. WB uses WebGL 2. The design surface shows a placeholder. |
| Save detects a conflict | Save as a separate file and compare the other session's changes. |
| Legacy file does not appear | Use Open and Import 7.x folder. Choose the project containing the [legacy database](14_Migration.md). |

## Keyboard shortcuts

Give the design surface focus first. In an input field or Code the shortcuts may edit text instead. Browsers may reserve some combinations. The toolbar offers the same main editing commands.

| Shortcut | Command |
| --- | --- |
| Ctrl+S | Save |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| Ctrl+C, Ctrl+V | Copy, paste |
| Ctrl+D | Duplicate |
| Delete | Delete selected controls |
| Arrow, Shift+Arrow | Move by one or ten pixels |
| Ctrl-click or Shift-click | Add or remove from a selection |
| Enter in a property | Apply the edit |
| Ctrl+F, Ctrl+H in Code | [Find or replace](08_Python_Files.md) in the active file |
| F3, Shift+F3 | Next or previous match |
| Ctrl+G in Code | Go to a line number |
| Ctrl+Space in Code | Open the [widget code picker](08_Events.md) |
| / in Help | Search all sections |
| Escape in Help | Close search, the image viewer or the mobile drawer |
