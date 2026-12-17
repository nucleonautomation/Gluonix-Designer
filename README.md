# Gluonix Designer 10.1.0

Design a Python app once and run it on the desktop or in a browser. Drag controls onto a screen, wire up Python events and test both versions in the same workspace. Your project stays in editable Python files.

[Designer on PyPI](https://pypi.org/project/GluonixDesigner/) · [Runtime on PyPI](https://pypi.org/project/Gluonix/) · [Guides](Docs/README.md) · [Examples](Program) · [Release notes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

![Gluonix workspace showing a water tracker, toolbox and property editor](Docs/Images/workspace.png)

## Configure Designer and build applications

Open **Studio → Tools & Dependencies** to review optional Scene, PyInstaller, cx_Freeze, Cython, PyCeler and Bandit packages. Terminal support is included by default. On supported 64-bit platforms, Designer includes basedpyright and starts it in the background when you open Code. Toggle **Python language server** in Studio to change this workspace preference. **Resolve imports** checks the project interpreter. **Application settings** controls startup, icon and window options. **Build application** supports source, bytecode, selective native compilation and packaging on the build host. Review the selected environment before confirming a build or package installation.

## Start with pip

Use Python 3.10 or newer with Tkinter. A fresh virtual environment keeps this release separate from earlier projects. Designer installs the matching runtime automatically.

```text
python -m pip install GluonixDesigner==10.1.0
python -m GluonixDesigner --version
python -m GluonixDesigner
```

| What you want to do | Command |
| --- | --- |
| Open Designer in your browser | `python -m GluonixDesigner --web` |
| Install just the runtime and Python widgets | `python -m pip install Gluonix==10.1.0` |
| Run a saved desktop project | `python -m Gluonix MyProject/Main.py` |
| Run the same project in a browser | `python -m Gluonix MyProject/Main.py --base WB` |

For browser sessions, keep the terminal open and press Ctrl+C there to stop the server. The [install guide](Docs/Guides/02_Install.md) also covers local archives and project folders. If pip cannot find this release yet, [run the checkout directly](#run-from-source). Coming from 7.7? Keep your existing environment and [import a copy](Docs/Guides/14_Migration.md).

## What you can build

| Example | What to try |
| --- | --- |
| [Fieldwork](Program/Fieldwork) | Browse 165,250 simulated SQLite records across eight screens, assign a work order and export a monthly CSV. |
| [Photo Studio](Program/Photo_Studio) | Edit a photo, preview your changes and save a new PNG. |
| [Touch Desk](Program/Touch_Desk) | Try an on-screen keyboard, number pad and input validation. |
| [Camera Panels](Program/Camera_Panels) | Reuse the same panel with separate state and event handlers. |

Choose **Studio → Welcome and templates** to open an editable example. The installed Designer saves projects in `Gluonix/Projects` in your user folder. Use `GLUONIX_HOME` to relocate the workspace or `--projects` for a specific project folder.

Open [Studio](Docs/Guides/03_Studio.md) with **Ctrl+Shift+P** or the Gluonix logo. Work side by side in design and code, build [responsive components](Docs/Guides/05_Components.md), or [debug a preview](Docs/Guides/10_Debug.md). The project folder includes all screen, component, script and asset files.

Add [split panes, tabs and searchable commands](Docs/Guides/05_Containers.md) from the Workspace group, or use the [same controls from Python](Docs/Guides/17_Workspace.md).

## Your first edit

1. In the water tracker, select **Add** in Explorer. Edit **Value** and choose **Apply changes**.
2. Choose **Events** and open the Click function. Find the statement that changes the glass count.
3. Open **Settings** → **Run & Debug**. Under **Play preview as**, choose **Native** and save. Press **Play** and try your button. Press **Stop**, choose **Web app** in the same settings, save and press **Play** again.
4. Save in `Projects`. Track `Main.py`, `Screens`, optional `Scripts` and `Assets` together in your own repository. Export bundles `Runtime/Lib` and `Runtime/UI` by default. Choose **Use installed Gluonix** in Export or Build → Output for a smaller folder that uses pip. Launch the exported Main.py from any folder and keep [linked assets](Docs/Guides/15_Export.md) with it. Use **Open** to import a changed export as a separate project.

Switch the [workspace](Docs/Guides/03_Tour.md) between light and dark without changing the colors of your application. The [Python editor](Docs/Guides/08_Python_Files.md) follows the workspace theme and supports block indentation, syntax checks and a movable search popup. Use **Open** and **Import 7.x folder** to [convert old database projects](Docs/Guides/14_Migration.md).

Open multiple projects in tabs. Use [Compare](Docs/Guides/09_Compare.md) to review screens and Python side by side, copy complete panels or apply properties to matching controls.

## Native 3D and offline exports

Native Scene uses OpenGL 3.3 or newer. If it is unavailable, Designer can download Mesa for software rendering. Open **Studio → Graphics manager** to check your driver, switch rendering modes or manage cached packs. In **Export**, choose **Windows**, **Linux** or **Both** to take Mesa with you. The optional packs target Windows x64 and Linux x86-64 with glibc and X11. Web App uses WebGL 2. [Graphics setup and requirements](Docs/Guides/10_Graphics.md)

## Run from source

Clone this repository or extract **Code → Download ZIP**. In its root folder, run

```text
python -m pip install -r requirements.txt
python -B Designer.py
```

This works independently of the Gluonix releases on PyPI. To install the checkout as a package once the matching runtime is on PyPI, use `python -m pip install .`.

| Task | Command |
| --- | --- |
| Desktop Designer | `python -B Designer.py --base TK` |
| Browser Designer | `python -B Designer.py --base WB` |
| Run a project without the editor | `python -B Designer.py --service Program/Fieldwork/Main.py` |
| Maintenance and inventory | `python -B Program/Fieldwork/Main.py` |
| Editable event invitation | `python -B Program/Event_Card/Main.py` |
| Photo editor | `python -B Program/Photo_Studio/Main.py` |
| Touch form with two keyboards | `python -B Program/Touch_Desk/Main.py` |
| Silent video player | `python -B Program/Video_Player/Main.py` |
| Reusable camera panels | `python -B Designer.py Program/Camera_Panels/Main.py` |
| Two-screen project | `python -B Designer.py Program/Navigation/Main.py` |
| Direct Python example | `python -B Program/Counter.py --base TK` |
| Same example in the browser | `python -B Program/Counter.py --base WB` |

Open [Help/index.html](Help/index.html) locally or press **Help** in Designer. Keep the complete Help folder together. Search covers 99 topics and 57 UI classes. For repository browsing, start with the [guide index](Docs/README.md).

## The application runtime

Each project contains screen layouts, event mappings and Python. The editor gives new controls names such as `Button_1`. Choose a meaningful name in Properties. Names are local to their parent. Use Root to follow the screen hierarchy or Widget.Parent to address siblings in a reusable handler.

```python
def Increment_On_Click(Root, Widget, Event):
    Root.State["Count"] = Root.State.get("Count", 0) + 1
    Widget.Parent.Count.Set(str(Root.State["Count"]))
```

After installation, use `from Gluonix import UI` for your own Python interfaces. See [Make a counter](Docs/Guides/04_Counter.md) for the required Label and Button. Direct Python users can import the [UI package](UI) independently.

Both targets execute Python on the host. Run only projects whose Python you trust. The local browser server is intended for development. Scene requires graphics support and shows a placeholder in the editor. Use **Open** and **Import 7.x folder** to [convert a 7.7 design or runtime](Docs/Guides/14_Migration.md). Review the conversion notes and test custom code before distribution.

## License

Gluonix Designer and its bundled examples are released under the [MIT License](LICENSE.md).
