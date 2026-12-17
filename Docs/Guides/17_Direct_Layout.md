# Python UI | Start in Python | Layout and configuration
Choose a parent, configure the control, then call Create. Most control constructors accept property keywords. Config updates supported values later. Config_Get returns the settings known to that control.

## Place children

Coordinates in a Frame use the frame's top-left corner. A percent string such as `"80%"` resolves against the parent for ordinary placed widgets. Direct placement also supports Right and Bottom offsets. Prefer one edge per axis.

```python
def _Build_Form(Root, Ui):
    Panel = Ui.Frame(Root, Left=20, Top=20, Width='80%', Height=180, Background='#EFF2FA').Create()
    Label = Ui.Label(Panel, Name='Caption', Left=16, Top=18, Width=210, Value='Name', Align='left').Create()
    Field = Ui.Entry(Panel, Left=16, Top=56, Width='80%').Create()
    Panel.Caption.Config(Foreground='#5146DE')
    print(Label.Config_Get('Left', 'Top'))
    return Field
```

Call this helper inside build with `build_form(root, UI)`. Direct UI assigns named children to the parent. Avoid names that shadow methods, other children or instance fields. A local Python variable is unaffected when the Name option changes.

## Size and flow

With no positional edges and Mode set to Flow, ordinary controls can participate in a parent layout. Use Pack or Place only on classes that list them. The Designer runtime computes its own vertical Flow coordinates before creating controls, so use Place for matching explicit positions by hand.

## Read and change values

- Use **Config** for styles or bounds and **Set** for content when supported.
- Use **Config_Get** for configuration and **Get** for the current input or selection.
- Use **Hide** and **Show** to retain controls between views. **Delete** removes the native control. Recreate it before further use.
- Use the reference page's filter to look up the exact spelling of a property. An unsupported keyword may be ignored.
