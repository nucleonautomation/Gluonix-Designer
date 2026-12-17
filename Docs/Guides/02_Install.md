# Designer | Get started | Install and launch
Choose the Gluonix GitHub source for a complete editable copy or the GluonixDesigner source distribution for a pip installation. Both include the offline manual and example projects.

Use Python 3.10 or newer with Tkinter. You can use your regular Python installation. A virtual environment is optional. Use the same interpreter for installation and launch.

Both installation methods include psutil so Designer can pause and resume previews. Exported applications can run without it.

## Run from GitHub

Clone the repository or choose **Code → Download ZIP** and extract the archive. In the folder containing `Designer.py`, run

```text
python -m pip install -r requirements.txt
python -B Designer.py
```

This works before the matching version appears on PyPI. To use `python -m pip install .`, the matching Gluonix runtime must already be installed or available to pip.

## Install with pip

Once both packages are published, install Designer and verify the version.

```text
python -m pip install GluonixDesigner==10.1.0
python -m GluonixDesigner --version
python -m GluonixDesigner
```

If you downloaded both source archives, open their folder and run `python -m pip install ./gluonix-10.1.0.tar.gz ./gluonixdesigner-10.1.0.tar.gz`.

Both installation methods include the editor, terminal and ordinary controls. The terminal uses `pyte` with `pywinpty` on Windows or `ptyprocess` on other systems. Git commands need Git on the host. Scene and application build tools are optional.

## Choose optional tools

Open **Studio → Tools & Dependencies**. Select one or more groups and choose **Install selected**. Check the interpreter and package list before confirming. The group installer changes Designer Python. For a separate project interpreter, use **Resolve imports**. For a separate build interpreter, use **Build application → Environment**.

![Optional groups in Tools and Dependencies](../Images/Dependencies.png)

**Individual packages** offers version checks, updates, repair, removal for selected add-ons and offline installation from a trusted wheel folder. Include dependencies for your Python and platform. Other projects may share this environment. Restart Designer after changing loaded packages. For 3D see [Scene and Mesa](10_Graphics.md).

You can also request pip extras such as `python -m pip install "GluonixDesigner[build,compile]"`. Available Designer extras are [agent](03_Agent.md), `graphics`, `webscene`, `build`, `compile`, `optimize`, `quality` and `all`. Native compilation needs system tools too.

**Check for updates** compares the installed release with PyPI and offers a matching Designer and runtime upgrade when both are available. Startup checking is optional in **Preferences**. Review updates before installation. A pip upgrade changes the selected Python installation. A source checkout must be updated separately. **System diagnostics** lets you copy or save a report locally for review before sharing.

## Start the Designer

| Task | Installed command | Python command |
| --- | --- | --- |
| Desktop | `GluonixDesigner` | `python -m GluonixDesigner` |
| Browser | `GluonixDesigner --web` | `python -m GluonixDesigner --web` |
| Open a project | `GluonixDesigner MyProject/Main.py` | `python -m GluonixDesigner MyProject/Main.py` |
| Run a project | `Gluonix MyProject/Main.py` | `python MyProject/Main.py` for newly saved projects |

The Designer pip package depends on the matching **Gluonix** package. Gluonix supplies the shared UI and runtime. The GitHub checkout keeps one editable copy of these sources for contributors. For a runtime-only installation, use `python -m pip install Gluonix==10.1.0` once published. Use the capital G in `from Gluonix import Run, UI, Lib`. For web applications, add **--base WB** to the Gluonix command. Review a project's Python before running it.

The source tree also supports **python Designer.py** and **python Designer.py --base WB** after installing the dependencies. From any other folder, pass the path to the file, for example `python "D:/Tools/Gluonix/Designer.py"`. The native workspace needs at least 920 x 580 pixels.

Use `python Designer.py Program/Fieldwork/Main.py` to edit an example. Use `python Designer.py --service Program/Fieldwork/Main.py` to run it without opening the editor. Put `--service` first. Add `--base WB` to run in a browser. Designer uses the same command for previews.

## Open a browser session

On Windows Server Core without a taskbar, Native skips taskbar integration. Use Web Designer if the host has no interactive desktop.

WB starts a local server. Use the full address printed in the terminal if no tab appears. It includes a path specific to this run. Keep the terminal open. Press Ctrl+C there when you finish.

```text
python -m GluonixDesigner --web --port 17800 --no-browser
```

## Choose a project folder

An installed copy keeps projects under **Gluonix/Projects** in your user folder. Running from source uses **Projects** alongside Designer.py. Set the GLUONIX_HOME environment variable to choose a different folder for both Projects and Temp. Use **--projects** to change only the project folder.

```text
python -m GluonixDesigner --projects "My apps"
python -m GluonixDesigner "My apps/Daily goal/Main.py"
```

The first command changes the folder used by Open, Save as and Export. The second opens a project. Keep image assets alongside your projects. [Understand project files](09_Projects.md).
