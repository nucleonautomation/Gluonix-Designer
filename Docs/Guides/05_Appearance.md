# Designer | Build screens | Automatic light and dark themes
New projects start in **Auto**. A native application follows the computer's application color setting. A web application follows each browser's preferred color scheme. Two people can open the same web application in different themes. The controls change in place, including screens currently hidden.

![Project notes following a dark browser preference](../Images/ProjectDark.png)

![The same project and selection after changing to a light preference](../Images/ProjectLight.png)

## Change the Designer theme

Use **Settings** > **Appearance** and choose **Light** or **Dark**. This changes the editor workspace. Choose **Application themes** to change the saved project.

![Appearance in Designer with the dark theme selected](../Images/Designer_Appearance.png)

## Enable Auto on an existing project

1. Open **Studio +**, then **Application themes**.
2. Choose **Use Auto**. Save the project.
3. Run it as Native or Web app. Change the device's application colors or the browser's preferred color scheme. The running application updates without restarting.
4. To ship a fixed choice, select **Use Light** or **Use Dark** and save again.

Auto uses a light canvas in Designer so the design preview stays consistent across computers. To preview the dark palette in Designer, choose Use Dark and return to Use Auto before saving. The workspace theme switch affects Designer independently.

Older projects keep their saved choice until you opt in. A project with no theme setting opens in Light. Projects imported from the older database format keep their original colors. Auto requires palettes named **Light** and **Dark**. A custom palette already named Auto remains a fixed palette. Rename that palette to make the automatic option available.

![Automatic, light and dark palette previews](../Images/Application_Themes.png)

## Decide which colors change

Open **Application themes** and select **Bindings and defaults**.

**Adapt standard colors** covers standard backgrounds, text, borders, editor styles and other built-in colors. It is enabled by default for new projects. Use **Use bound colors only** to keep the original literal colors and update just the properties you explicitly bind to theme values.

Bindings take priority. Use [Application themes](05_Components.md) to bind a screen's Background to Background, a label's Foreground to Foreground or a heading's Font_Size to Font_Title. For a custom palette, keep the same token names in both palettes. Review custom color pairs and artwork in both modes. A color matching a built-in default can be treated as a standard color.

## Offer a switch inside your app

Add three buttons named **Light**, **Dark** and **Auto** and connect their On_Click events to the same handler.

```python
def Change(Root, Widget, Event):
    Root.Set_Theme(Widget.Name)
```

The choice applies to this running session. A fixed choice pauses automatic changes until the user selects Auto again. It does not rewrite the project. Read the chosen mode and displayed palette separately.

```python
Info = Root.Inspect()
Mode = Info["Theme_Mode"]
Palette = Info["Theme"]
```

## Update controls created by your code

Use **Root.Theme** for controls your own Python creates. The optional On_Theme_Change handler runs after the displayed palette changes. Initialize custom styles in On_Ready too. This example assumes a Caption label on Main.

```python
def On_Ready(Root):
    Root.Main.Caption.Config(Foreground=Root.Theme.Primary)

def On_Theme_Change(Root):
    Root.Main.Caption.Config(Foreground=Root.Theme.Primary)
```

## Platform support

On Windows, Auto reads the user's app color preference. On macOS it checks the system appearance. On Linux it checks GTK_THEME or the GNOME interface color scheme. Native apps check for changes about every two seconds. Web apps use the browser preference, even when the server runs on another platform. If no supported preference is available, Auto uses Light.
