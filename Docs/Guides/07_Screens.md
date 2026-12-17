# Designer | Build screens | Screen navigation
Use the **+** at the right of the screen tabs to add a new screen. Select the screen itself in Explorer and rename it, for example to `Settings`. Give buttons descriptive names such as `Open_Settings` and `Back_Home`.

## Connect two screens

On Main, create a Click handler for Open_Settings in `Screens/Main.py`. On Settings, create one for Back_Home in `Screens/Settings.py`. Edit each function in its own file.

```python
def Open_Settings_On_Click(Root, Widget, Event):
    Root.Show('Settings')

def Back_Home_On_Click(Root, Widget, Event):
    Root.Show('Main')
```

The first screen appears on startup. All screens are created up front, so switching keeps current field contents. A screen is a frame inside the application window. Use [UI.Popup](../../Help/html/ui-popup.html) from Python for a separate popup.

## Manage screens

- **Explorer → Pages** lists every screen, including those with closed tabs. Click a screen to open its design. **Design** and **Split** show screen tabs. From Design, **Code** and **Split** open the current screen’s Python file. In Code, use the file tabs or **Files** to open another screen’s Python.
- **×** closes the tab and keeps the screen, its widgets and its code. Reopen it from Explorer.
- Right-click a screen tab or a screen in Explorer. Choose **Rename**, **Duplicate Screen** or **Set as Startup Screen**. The startup screen has a star. A duplicate gets a new layout and retains event bindings to existing handlers. Check any references to the original screen in those handlers.
- To remove a screen, right-click it and choose **Delete Screen**, then confirm. This removes the layout and its screen Python file. Check other files for references and calls to Root.Show. A project keeps at least one screen. Undo restores a deleted screen.

![The screen menu includes separate Close Tab and Delete Screen actions](../Images/screen-menu.png)
