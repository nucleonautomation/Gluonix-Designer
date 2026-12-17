# Gluonix documentation

Open [the manual](../Help/index.html) from an extracted copy for full-text search. The web Designer serves the same pages. The source articles below are also readable on a repository host.

## Guides

### Designer

- [Gluonix Designer](Guides/01_Home.md)
- [Install and launch](Guides/02_Install.md)
- [Tour the workspace](Guides/03_Tour.md)
- [Studio commands and workspace](Guides/03_Studio.md)
- [Try the Python examples](Guides/03_Templates.md)
- [Tree rows and tooltips](Guides/06_Tree.md)
- [Forms and navigation](Guides/06_Inputs.md)
- [On-screen keyboards](Guides/06_Keyboard.md)
- [Color, date and time pickers](Guides/06_Pickers.md)
- [Panes, tabs and command search](Guides/05_Containers.md)
- [Automatic light and dark themes](Guides/05_Appearance.md)
- [Components and responsive layouts](Guides/05_Components.md)
- [Make a counter](Guides/04_Counter.md)
- [Place, resize and align](Guides/05_Layout.md)
- [Edit properties and images](Guides/06_Properties.md)
- [Screen navigation](Guides/07_Screens.md)
- [Events and the code editor](Guides/08_Events.md)
- [Save, reopen and recover](Guides/09_Projects.md)
- [Troubleshooting and shortcuts](Guides/10_Trouble.md)
- [Native graphics and Mesa](Guides/10_Graphics.md)

### Runtime

- [One project, two backends](Guides/11_Runtime.md)
- [The app object and callbacks](Guides/12_Callbacks.md)
- [Renaming safely](Guides/13_Renaming.md)
- [Moving from 7.7](Guides/14_Migration.md)
- [Export and distribute](Guides/15_Export.md)

### Python UI

- [Build directly with UI](Guides/16_Direct.md)
- [Layout and configuration](Guides/17_Direct_Layout.md)
- [Shared layout widgets in Python](Guides/17_Workspace.md)
- [Input, events and timers](Guides/18_Bind.md)
- [Native windows and browser tabs](Guides/19_Backends.md)

### UI reference

- [Class and method index](Guides/20_Reference.md)

## Edit and rebuild

Guides live in `Docs/Guides`. Keep the numeric order and the first heading in the format `# Section | Group | Title`. Reference examples are in `Docs/Components.py`. Shared method and option descriptions are in `Docs/Notes.json`. The builder collects actual public signatures and defaults in separate TK and WB interpreters. Put screenshots in `Docs/Images`. The shared HTML, CSS and JavaScript live in `Docs/Theme`.

Run the following in the repository root with the application dependencies installed.

```powershell
python -m pip install -r Docs/requirements.txt
python -B Docs/Build_Help.py
```

Open `Help/index.html` locally and check the affected links, examples and search results. To distribute the offline manual, copy all of `Help` together. See [contributor checks](../CONTRIBUTING.md).
