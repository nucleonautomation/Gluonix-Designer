# Python UI | Start in Python | Build directly with UI
Use UI directly when you want to write the whole interface in Python. Designer is optional. Both approaches use the same UI classes.

## Make the package available

After [installing Gluonix](02_Install.md), use `from Gluonix import UI` in your own scripts. To work directly from source, copy the entire `UI` directory beside your script. Keep the folder name UI. Install the dependencies from requirements.txt. To try a ready-made example from the repository root use one of these commands.

```powershell
python -B Program/Counter.py --base TK
python -B Program/Counter.py --base WB
```

## Create a complete application

Save this as counter.py and run it with the Python environment where you installed Gluonix. If you copied the UI folder beside your script, change the import to `import UI`. Relative image and icon paths such as `Assets/logo.png` are looked up beside the entry script. For your own file reads use `Path(__file__).resolve().parent` from pathlib. To switch to the browser, change Base to WB and start the script in a fresh process. Open the address printed in the terminal.

```python
from Gluonix import UI
Root = UI.GUI(Base='TK', Title='Counter', Width=360, Height=230, IP='127.0.0.1', Port=17792, HTTPS=False)

def _Build():
    Count = 0
    Label = UI.Label(Root, Left=60, Top=30, Width=230, Height=46, Value='0', Font_Size=22).Create()
    Button = UI.Button(Root, Left=60, Top=98, Width=230, Height=48, Value='Add one', Background='#5146DE', Foreground='#FFFFFF').Create()

    def _Increment(Event):
        nonlocal Count
        Count += 1
        Label.Set(str(Count))
    Button.Bind(On_Click=_Increment)
Root.Page(_Build)
Root.Start()
```

## Follow the window theme

Set `Theme_Mode="Auto"` on a direct UI window to follow the desktop or each browser's preference. Omit the option to keep the original widget defaults. A theme change updates existing controls. You can keep the same editor, text and selection while the colors change.

```python
from Gluonix import UI

Root = UI.GUI(Base="TK", Title="Colors", Width=380, Height=200, Theme_Mode="Auto")

def _Build():
    UI.Entry(Root, Left=20, Top=25, Width=310, Height=36, Value="Keep this text").Create()
    Button = UI.Button(Root, Left=20, Top=85, Width=160, Height=38, Value="Switch theme",
                       Theme_Tokens={"Background":"Primary"}, Foreground="#FFFFFF").Create()
    Button.Bind(On_Click=lambda Event: Root.Set_Theme("Light" if Root.Inspect()["Theme"]=="Dark" else "Dark"))

Root.Page(_Build)
Root.Start()
```

Use `Root.Set_Theme("Auto")` to follow the system again. `Root.Inspect()["Theme_Mode"]` reports the requested mode and `Root.Inspect()["Theme"]` reports the resolved palette. Read individual colors through `Root.Theme.Primary` or `Root.Theme.Background`.

A color you supply to a control stays fixed unless you bind that property with `Theme_Tokens`. Set `Theme_Defaults=False` to change only bound colors. Pass `Theme_Palettes` as a dictionary of palette names mapped to color dictionaries. Include `Background`, `Surface`, `Foreground`, `Primary` and every token you reference. Automatic mode needs both Light and Dark. A custom palette named Auto keeps its own meaning.

Pass `On_Ready=Handler` for work after the page is built or `On_Theme_Change=Handler` to repaint custom artwork on a palette change. Both callbacks receive the current GUI. A first dark palette can resolve before the page is built, so create controls in the page function.

## Compare the two workflows

| Task | Designer project | Direct UI script |
| --- | --- | --- |
| Create widgets | Drag from Toolbox | Call UI.Label, UI.Button and Create |
| Access a widget | Root.Main.Count | A local variable or a named child |
| Handle a click | Function taking Root, Widget and Event | Function passed to Bind, normally taking event |
| Keep local state | Root.State | Variables inside build or an instance created there |
| Start the loop | Run or the exported Main.py | Root.Start() |

Choose [GUI](../../Help/html/ui-gui.html) to see backend-specific configuration and methods. Every class page has an example with a complete Python window.

## Name children in Python

Inside your UI window setup function, give a frame and its entry a Name. Names register on the immediate parent. A second frame may also contain an Email entry.

```python
def Build_Form(Root):
    Form = UI.Frame(Root, Name="Form", Width=300, Height=140).Create()
    UI.Entry(Form, Name="Email", Width=220, Height=32).Create()
    Root.Form.Email.Set("user@example.com")
    Root.Form.Email.Config(Name="Address")
    return Root.Form.Address.Get()
```

For standard controls, Name, Parent, Children, Root and Path provide navigation. Some direct UI classes already use those names for methods, such as Tree.Parent and Compound.Path. In a Designer callback use Widget.Control to access those underlying methods.
