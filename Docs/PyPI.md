# Gluonix Designer 10.1.0

Arrange a Python interface visually, connect a button to a function and run the same project on the desktop or in a browser. Gluonix Designer includes the editor, eight editable examples and a searchable offline manual. Pip installs the matching [Gluonix runtime](https://pypi.org/project/Gluonix/) for the UI and application engine. Export and folder builds let you embed the runtime or use an installed copy.

[GitHub](https://github.com/nucleonautomation/Gluonix) · [Install guide](https://github.com/nucleonautomation/Gluonix/blob/main/Docs/Guides/02_Install.md) · [Examples](https://github.com/nucleonautomation/Gluonix/tree/main/Program) · [Release notes](https://github.com/nucleonautomation/Gluonix/blob/main/CHANGELOG.md)

![Gluonix Designer with a water tracker open in the visual editor](https://raw.githubusercontent.com/nucleonautomation/Gluonix/main/Docs/Images/workspace.png)

## Configure Designer and build applications

Open **Studio → Tools & Dependencies** to review optional Scene, PyInstaller, cx_Freeze, Cython, PyCeler and Bandit packages. Terminal support is included by default. **Resolve imports** checks the project interpreter. **Application settings** controls startup, icon and window options. **Build application** supports source, bytecode, selective native compilation and packaging on the build host. Review the selected environment before confirming a build or package installation.

## Install and start

Use Python 3.10 or newer with Tkinter. In a fresh virtual environment, run

```console
python -m pip install GluonixDesigner==10.1.0
python -m GluonixDesigner --version
python -m GluonixDesigner
```

Prefer a browser workspace? Run `python -m GluonixDesigner --web`. The Python process stays on your computer. Keep the terminal open and use Ctrl+C there to stop the server.

## Try your first edit

1. Open the **Daily goal** example that appears at startup. Select **Add** in Explorer, edit **Value** and apply the change.
2. Open **Events** to see the click handler. Open **Settings** → **Run & Debug**, choose **Native** under **Play preview as** and save. Press **Play** and try your button. Press **Stop**, choose **Web app** in the same settings, save and press **Play** again.
3. Choose **Save** to keep the Python files, or [export the app](https://github.com/nucleonautomation/Gluonix/blob/main/Docs/Guides/15_Export.md) with its own runtime.

Press **Ctrl+Shift+P** and choose **Welcome and templates** to explore [Fieldwork](https://github.com/nucleonautomation/Gluonix/tree/main/Program/Fieldwork), an eight-screen SQLite app with 165,250 simulated records. Try assigning a work order or recording a stock adjustment.

## Next steps

- [Build a counter](https://github.com/nucleonautomation/Gluonix/blob/main/Docs/Guides/04_Counter.md) with your own event handler.
- [Configure native 3D](https://github.com/nucleonautomation/Gluonix/blob/main/Docs/Guides/10_Graphics.md) with optional Mesa packs for Windows and Linux x86-64. Ordinary controls need no Mesa download.
- [Migrate a 7.7 project](https://github.com/nucleonautomation/Gluonix/blob/main/Docs/Guides/14_Migration.md) into a new folder before switching environments.
- [Browse the source](https://github.com/nucleonautomation/Gluonix) or [report an issue](https://github.com/nucleonautomation/Gluonix/issues) with the Python version, operating system and backend.

Run only trusted projects. Both backends execute project Python on the host. Gluonix Designer and its examples use the [MIT License](https://github.com/nucleonautomation/Gluonix/blob/main/LICENSE.md).
