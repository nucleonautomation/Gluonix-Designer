# Designer | Project files | Save, reopen and recover
Choose **Save** and enter a name such as `Camera`. Set **Location** to the parent folder. Designer creates `Camera/Main.py` and a Python file for each screen. Keep the whole Camera folder together.

**New**, first **Save** and **Save as** let you choose a name and parent folder. Native Designer offers **Browse**. Web Designer saves inside the host workspace configured with `--projects`. Use a relative path there or a full path inside the workspace. To take a ZIP to your computer, save the project and search Studio for **Download project**. Later saves update the chosen project. To keep a separate copy, choose **Save as** and a free destination.

Use **New** or **Open** to keep several projects in tabs. See [Compare designs and copy between projects](09_Compare.md). For a database-backed design or runtime, use **Open** and **Import 7.x folder** to [create a converted copy](14_Migration.md).

## What to keep in Git

Designer writes generated properties in a consistent order and uses separate lines for individual values. After an older project is first saved, you may see a one-time formatting diff. Review that change separately from design edits. Moving a widget by one pixel should then affect only the relevant coordinate. Widget stacking order, screen order and application data sequences stay intact. Designer skips unchanged files. See [Source Control and terminal commands](10_Development.md).

| Path | What belongs there |
| --- | --- |
| `Main.py` | The application name, screen and script lists, launcher and custom startup code. |
| `Screens/Main.py` | The Main screen, its widget tree, properties, event mappings and custom code. Each extra screen gets its own file. |
| `Components/Order_Card.py` | An optional [linked frame definition](05_Components.md) with its custom Python. |
| `Scripts/Helpers.py` | An optional file created with **+** in [Code](08_Python_Files.md). |
| `Assets/` | Referenced images. Include any extra resources your own Python needs separately. |

Track these files in your application repository. Keep private sessions, recovery files and previews local. Use `python -B Designer.py --projects "My apps"` to choose a different parent folder for new projects.

## Edit outside Designer

1. Save the project. For a separate copy choose **Save as** and a fresh name. Use letters, numbers, spaces, underscores and hyphens.
2. Add Python below `# --- Custom Python ---` in Main.py or a screen file. The Code tabs show that portion. Helper tabs show the complete file. Keep the generated launcher and markers intact.
3. Designer reads the class declarations without running them. You can change literal widget values such as `Width=220`. Keep the widget IDs and parent paths intact. Leave the declaration area to Designer for structural changes. Saving regenerates that area, including formatting and comments. Arbitrary Python scripts cannot be opened as visual designs.
4. Choose **Open** again to load disk changes into a clean tab. If the tab also has edits, use **Save as** before merging. Designer checks the saved project before it writes over a changed file.
5. Choose **Check syntax**, review the code and test both targets. Only run trusted projects.

## Recover work

Designer takes a recovery snapshot of changed project data approximately every four seconds under `Temp/Recovery`. Use **Open** and find a **Recover** entry in the same project folder. Keep the original image files available. Check the contents and save the recovered copy with a new name. A normal save clears that session's draft. Apply property edits before changing selections.

## Reopen a folder

```powershell
python -B Designer.py "Projects/Camera"
python -B Designer.py "Projects/Camera/Main.py" --base WB
```

Use **Open** to import an [exported application](15_Export.md) from the list or choose its folder. It opens as a copy. Save under a new name to keep your edits.
