# Runtime | Delivery | Export and distribute
Choose **Export** and set the name and parent folder for your standalone Python application. Review the destination, then confirm. Designer includes unsaved Code edits. Choose a free destination for each export. Native Designer offers **Browse**. Web Designer writes inside the host workspace and offers a ZIP download. Your browser controls where the download goes. Designer prepares the export and ZIP in the background from a snapshot. Choose **Hide** to continue editing and check **Background tasks** to follow the operation.

Choose which runtime the exported app will use. **Build → Output** offers the same choice for folder builds.

| UI and runtime | What to distribute |
| --- | --- |
| **Embed UI and runtime** (default) | Keep the included Runtime folder with the app. The app can use `from Gluonix import UI` without installing Gluonix. Install the third-party packages in requirements.txt on the target machine. |
| **Use installed Gluonix** | The output has no Runtime folder. Run `python -m pip install -r requirements.txt` with the target interpreter to install `Gluonix==10.1.0` and the other project dependencies. |

Ordinary saves leave the runtime outside the project. Both choices support the same Python imports. For native 3D, **Offline Mesa** offers **None**, **Windows**, **Linux** or **Both**. Export downloads missing packs on the Designer host and verifies them before writing the folder. See [native graphics](10_Graphics.md) for supported targets, sizes and notices.

![Export destination, runtime choice and offline Mesa](../Images/Mesa_Export.png)

## Set application identity and startup

Save the project. Open **Studio → Application settings**. Under **Identity**, enter a title, executable name, version and publisher. **Apply & choose icon** saves the current settings and opens a PNG or ICO picker. Confirm the preview to store a PNG in Assets for the native window and browser favicon.

![Application identity and icon settings](../Images/Application_Settings.png)

Open **Window** to choose TK or WB as the default backend. You can override it at launch with `--base TK` or `--base WB`. Native options include startup state, always on top, resize and close controls, decorations, position and size limits. **Block window close** prevents normal window close. **Remember size and position** stores normal geometry separately for the application location. Provide a visible [Close application action](12_Callbacks.md) before deploying fullscreen, borderless or persistent windows. Browsers control their own windows. Choose **Apply settings** to keep your edits.

## Build an application

Use **Build** or **Studio → Build application**. Keep the editable project and test each build on the target operating system, CPU and Python version.

![Build output format and runtime choice](../Images/Application_Build.png)

1. Open **Environment** to choose the project interpreter or create an isolated build Python under Gluonix Temp. Review missing packages before installing them. **Tools & Dependencies → System build tools** offers compiler and Python header setup guidance.
2. Under **Compilation**, choose a preset first if desired. Presets reset per-file overrides. Set the default and select overrides for files and folders. **Inherit** removes an override. Runtime files appear only for embedded builds.
3. In **Output**, choose a format and destination. **Folder** needs Python on the target computer and supports both runtime choices. PyInstaller and cx_Freeze build application directories. **One file** uses PyInstaller. Executables always embed the runtime. Selecting **Use installed Gluonix** switches back to Folder.
4. Under **Options**, switch on **Run the completed app**, **Rebuild without cached files** or the console as needed. Add any dynamically loaded modules to **Extra imports**. Check for private files before including the whole Assets folder.
5. Choose **Review build**. Verify the interpreter, runtime and destination. Only confirm builds for trusted projects. Follow progress in Output or choose **Options → Cancel active build**. Builds use a snapshot and create a fresh output directory.

| Compilation | Result |
| --- | --- |
| Source | Keep Python code readable. Use Export to distribute an editable project. |
| Bytecode | Create interpreter-specific .pyc files. Keep a compatible Python version. |
| Individual | Compile separate Cython extension libraries. |
| Grouped | Link related extensions into libraries by group. |
| Combined | Link all files marked Combined into one native library. |
| PyCeler | Optimize selected application code. The Optimized preset targets Scripts. |

Use **Analyze with PyCeler** to review numeric loop candidates before opting in. PyCeler needs Python 3.11 or newer. Optimizations can change behavior or timing. Compare results with a source run. Use Root.State for state shared between compiled modules. Rebinding a global in one native module may leave another module with an older value. Use Source or Bytecode for incompatible files. A build still contains launcher code, layout data and assets. Keep secrets outside the application.

## Track a build

While a build runs, **Output** shows the stage, elapsed time, current file or group and a progress bar. Click **Details** or the activity in the bottom status bar. You can also open **Background tasks** from Studio or Build. Closing this view keeps the work running.

![The Background tasks panel in dark mode with an example build, a finished Python index and cancelled work](../Images/Background_Tasks.png)

The percentage tracks completed files. The example shows 37 of 60 files processed, including 8 reused from cache, with 23 left. Counts combine the selected files across all compilation modes. Files kept as source are excluded from a mixed build. For a source-only build the count covers the Python files checked in the snapshot. **Analyze with PyCeler** counts the project's Python files.

Parallel workers count each file once as it finishes. One large file may take longer than several small ones. At **100%** of files, linking, packaging or copying may still be underway. Wait for **Completed**. With **Run the completed app**, the stage changes to **Running application** while the application is open. Stages without a measurable total show a moving indicator and elapsed time.

Choose **View Build times** in Studio to see completed files for this project's latest build or analysis. The slowest files appear first. Cache hits are labeled. Parallel file durations can overlap. Linking, packaging and copying contribute to overall elapsed time separately.

Use **Cancel** on an active build or choose **Cancel tool or build**. During snapshot preparation cancellation prevents the worker from starting. Once the worker starts, cancellation requests that the process stop. Check **Output** for error details. Starting a new build uses a new destination.

## Inside the folder

| Item | Purpose |
| --- | --- |
| `Main.py` | Application declarations, the launcher and shared startup code. |
| `Screens/` | One Python file per screen, including layout, event names and screen code. |
| `Components/` | Reusable component definitions, when present. |
| `Scripts/` | Optional [helper files](08_Python_Files.md) in the order recorded in Main.py. |
| `Assets/` | Images collected from widget paths and converted code. |
| `Graphics/` | Optional platform packs for offline Mesa setup. Keep the source archives and licenses. |
| `Runtime/Gluonix.py` | Gives embedded apps the same imports as the pip package. |
| `Runtime/Lib/` | Reads the project, builds screens, applies layouts and connects event handlers. |
| `Runtime/UI/` | Widgets and backends for Native and Web App. |
| `requirements.txt`, `LICENSE.md` | Dependency list and MIT License for the included Gluonix code. |

## Test the export on another machine

**Main.py** is the only launcher in a new export. It loads **Runtime** from the same folder, even when you start it from a different working directory. If Runtime is absent, Main.py uses the Gluonix package installed in the active Python environment. An incomplete Runtime produces an error. Keep the folder together. If you downloaded a ZIP, extract it first.

Open a terminal in the exported folder and install the dependencies. Use `python -B Main.py` for Native or add `--base WB` for Web App.

```powershell
python -m pip install -r requirements.txt
python -B Main.py
python -B Main.py --base WB
```

Use `--no-browser` to read the printed address without opening a tab. The supplied development server binds to loopback.

## Launch from another folder

Pass the path to the launcher, for example `python "D:/My Apps/Photo Studio/Main.py"`. Keep the linked files under `Assets/` with their original subfolders. The export collects linked widget assets and tracked code assets. Copy extra files used only by custom Python yourself. A hard-coded absolute path in your own code still points to the original machine.

Python callers can use `from Gluonix import Run` and `Run("Photo Studio/Main.py", Base="TK")`. Use `Base="WB"` for a browser. Relative project paths passed to Run start at the calling entry script's folder, or the current folder in an interactive session. While a project runs, its folder becomes the working directory for the whole process, so `open("Assets/Desk.png", "rb")` works from any launch folder. Run restores the previous directory on exit. Use separate processes for concurrent apps.

## Keep changes editable

From a checkout, open a [saved project](09_Projects.md) for editing with `python -B Designer.py "Projects/Camera/Main.py"`. To execute its Python directly, put `--service` first and run `python -B Designer.py --service "Projects/Camera/Main.py" --base WB`. A bundled export includes its own application engine. To pick up changes to Gluonix, create a fresh export. Existing exports keep their original files.

Keep custom Python below the marker in Main.py and the screen files. Restart the application to use your edits. Choose **Open** and select the export, browse to its Main.py file or import the folder to continue working visually. Save it under a fresh name.

## Distribution checks

Keep the Gluonix MIT license and copyright notice with the bundled runtime and UI when distributing an export. Your own code and assets can carry their own license, and third-party dependencies and assets retain their license terms. Include any dependencies, modules and resources your code needs. Use `Path(__file__).parent` for files shipped alongside Main.py. Verify event handlers and images in a clean folder on both targets. Review the supplied Git settings and exclude private sessions, credentials and test data.
