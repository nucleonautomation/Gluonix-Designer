# Designer | Build screens | Panes, tabs and command search
Find the **Workspace** group in Toolbox or search by widget name. Splitter, Dock, Tabs and Accordion contain other controls. Command_Palette displays searchable actions.

![Five shared controls in a running Gluonix application](../Images/containers.png)

## Build a two-pane application

1. Start a new project. Search for **Splitter** and insert it. In Properties, set **Width** to 480 and **Height** to 320. Enter `40%` in **Split**. Choose **Apply changes**.
2. Select the splitter in Explorer. Click **Label** in Toolbox. It becomes a child in **First**. Set **Value** to `Navigation`.
3. Select the splitter again, then add **Entry**. Use the arrow beside its **Pane** property to choose **Second**. Set **Left** and **Top** to 12. You can also drag a control from Toolbox into the destination pane.
4. Run the app. Drag the divider. Click it and press the arrow keys for ten-pixel steps. Hold Shift for a one-pixel adjustment. Try **Vertical** in **Orientation** to stack the panes.
5. Save and reopen the project. The saved **Split** setting defines the next starting position. To remember an end user's changes, handle **On_Change** and persist the reported size in your own application.

Each control's position is relative to its pane. Explorer shows the container as its parent. Pane names do not add another level to the runtime widget path. For example, `Root.Main.Splitter_1.Entry_1` refers to the entry in this example. Names must be unique among children of the same container, including children on different pages. For repeated names, place a separate named Frame on each page.

## Choose the right container

| Widget | Controls to try |
| --- | --- |
| Splitter | **First** and **Second** share the space. **Minimum** and **Other_Minimum** reserve room on either side. |
| Dock | Choose **Left**, **Right**, **Top** or **Bottom** for **Side**. Put tools in **Panel** and content in **Main**. Click the grip in a running app to collapse or restore the panel. |
| Tabs | Enter comma-separated page names in **Choices**. Click a tab in Designer or change **Active**. Assign each child to its **Pane**. Drag a tab at runtime to reorder it. |
| Accordion | Set **Choices** and **Active** as for Tabs. Turn on **Multiple** to allow several open sections. Click the headings in the running app. |

In Designer, changing **Active** chooses the initial page. A rename in **Choices** can update the corresponding child pane at the same list position. Move children out of a page before removing it. Turning on **Closable** allows a running Tabs control to delete a page and its contents. Leave it off for forms that hold unsaved data.

## Add command search

1. Add **Command_Palette**. Set **Title**, **Placeholder** and **Choices**. Try `Open, Save, Help`.
2. Select **Events** and create an **On_Change** handler. Keep the generated function name and parameters. In the body, check `Event.value` to identify the chosen command.
3. Run the app. Type `sav`, press Enter and inspect Output. Arrow keys change the highlighted command. Esc hides the palette. Call `Widget.Show()` and `Widget.Focus()` from another action to reopen it.

```python
def Command_Palette_1_On_Change(Root, Widget, Event):
    if Event.value == "Save":
        print("Save requested")
```

A command label alone does not perform file operations. Connect it to your own handler. For dynamic search, custom callbacks and direct layout examples, see [Shared layout widgets in Python](17_Workspace.md).

## Check both targets

Give the container a **Responsive layout** rule such as **Stretch both**. Then open **Studio +** and [Child layout](05_Components.md). Choose **Direct children inherit** to follow that rule one level down or **All descendants inherit** to include nested items. Existing rules stay in effect until you clear their overrides.

Use **Preview size** to check the result. Percentage splits share the available space. Children measure percentages from their own pane. End-user resizing, switching and collapse affect the running instance. They leave the saved design intact.
