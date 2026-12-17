# Designer | Get started | Tour the workspace
The water tracker is an editable starter application. **Play** opens a separate preview and preserves the Designer window.

![The starter project with Toolbox, artboard, Explorer, Properties and Output](../Images/workspace.png)

Click the Gluonix logo for [Studio commands and split view](03_Studio.md). Use **Layout** in the search box to find panel controls and responsive options.

## Open Settings

Click the **Settings** gear beside **Help** on the top bar. Choose a section on the left to see its controls. You can open Settings before saving a project.

![Designer Settings with ten sections and the General preferences](../Images/Designer_Settings.png)

| Section | What you can change |
| --- | --- |
| General | Import warnings, Scene visibility, update checks, background Git refresh and panel layout |
| Appearance | Designer colors and a link to [application themes](05_Appearance.md) |
| Editor | Font, color scheme, automatic saving, suggestions and formatting |
| Application | Project title, icon, executable name, target and window behavior |
| Python Environment | Interpreter and packages for a saved project |
| Tools & Dependencies | Optional Designer packages, installation reviews and diagnostics |
| Terminal | Default shell for new sessions |
| Run & Debug | Native or web preview, watches, exceptions, restart on save and [run configurations](10_Development.md) |
| Performance | CPU profile and worker memory threshold |
| Keyboard Shortcuts | Find a command by name or key combination, or assign an editor shortcut |

General switches, the Designer theme and the default shell take effect immediately. On forms, choose **Save** or **Apply settings** to keep edits. If you switch sections with unapplied edits, choose **Keep editing** or **Discard**. Save the project to store changes to Application settings on disk.

## Play and pause a preview

Open **Settings** → **Run & Debug**. Under **Play preview as**, choose **Native** for a desktop window or **Web app** for a browser tab. Choose **Save**. Hover over the triangle at the top right to check the target before you press **Play**.

![Run and Debug settings with Web app selected for Play](../Images/Preview_Target.png)

Designer remembers the choice locally for each saved project. For an unsaved project, the choice stays with the tab until you save the project. The application's launch setting in **Settings** → **Application** stays unchanged. A [run configuration](10_Development.md) can choose a different target for one launch.

Press **Pause** to suspend the preview's Python process. A native window may stop responding while paused. The browser and any separate processes keep running. Press **Play** again to resume the same session. The red **Stop** square appears only during a preview. Use it to end the session before trying another target.

## Switch between light and dark

Click the moon on the top bar to switch to dark mode. Click the sun to return to light mode. Choose **Settings** → **Appearance** to preview both themes. Compare has its own copy beside **Done**.

![Dark Designer surrounding the unchanged water tracker preview](../Images/workspace-dark.png)

The setting applies to every project tab, dialog and code editor in this window. It leaves your application colors, swatches and exports unchanged. Help opens in the selected theme and has its own switch.

Native and Web Designer remember the most recent choice for this project folder on the host. Other open windows keep their current theme. Clearing the local preferences under Temp resets the default to light.

## Try a complete edit

1. Type **Title** into **Search project** above Properties. Expand **Pages** and **Main** if needed. Choose **Title**, then clear the search with ×. Use + and − beside Explorer to expand or collapse all branches.
2. In Properties, set **Value** to `My water tracker`. Press **Apply changes**.
3. In **Settings** → **Run & Debug**, select **Native** and save. Press **Play**. Press **Add a glass** once. The display should move from three to four glasses and show 50%.
4. Choose **Stop**, switch to **Web app** in the same settings, save and press **Play** again. Each new preview starts with the original count.
5. Choose **Save** and name your project. Reopen it from **Open**.

## Read the workspace

| Area | What to do there |
| --- | --- |
| Top bar | Create, open, save, export or run a project. The gear beside Help opens **Settings**. The hammer opens **Build**. In a narrow window use **Studio → Build application**. Switch project tabs or open the numbered project list. A dot indicates changes. |
| Edit bar | Undo, redo, copy, paste, duplicate, delete, align, [compare designs](09_Compare.md), snap and zoom. |
| Toolbox | Search widgets and templates together. Click a widget to insert it or drag a result to preview its size. |
| Tabs | Design shows screens, Code shows Python files and Split shows both side by side. Use + beside the screen tabs to add a screen. Close a view with ×. |
| Artboard | Arrange live UI controls. Select a control to reveal a move grip and four resize handles. |
| Explorer | Expand Pages, Files and Assets. Use the arrows beside a folder or container to collapse it. Search project keeps matching items and their parents visible. |
| Properties and Events | Edit the selection or connect a callback. Use Tab and Shift+Tab to move through properties. |
| Output | Read recent messages from the editor and the running process. Clear resets the visible history. |
| Terminal and Git | Open [project shells and Source Control](10_Development.md) in the bottom panel. |
| Status bar | Check the backend, interpreter folder, selection and coordinates. Click Git or the last refreshed branch to open Source Control. |

Widgets, Templates, Explorer, Properties and Events each scroll continuously. Roll the wheel over the list you want to move or drag its scrollbar. Search fields stay visible while you scroll.

## Give Explorer and Properties more room

Choose **Split** beside **Events** to put Explorer and Properties side by side. Drag the edge to the left of Explorer to resize Explorer. Drag the divider between the two panels to resize Properties. Choose **Stack** to put Explorer above Properties again. Designer remembers your setting and stacks the panels temporarily if the window is too narrow.

![Full-height Explorer and Properties with separate vertical dividers](../Images/inspector-columns.png)

Click any screenshot in this manual to enlarge it. Press Escape to return to the guide.

## Find a nested item

Search for **Count** in Explorer. Its parents show which screen and frame own it. Hover over a result for its full path. Clearing the search restores the branches you had open. Use the mouse wheel or drag the scrollbar to reach more results.

![Search showing the path from Pages through Main and Summary to Count](../Images/explorer-search.png)
