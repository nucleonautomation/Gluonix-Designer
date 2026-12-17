# Designer | Get started | Reusable templates
Add a working panel to an existing screen. A template includes a Frame, its editable children, and a Python class. Choose **Templates** just below the toolbox search field. For a complete starter application, see [Python examples](03_Templates.md).

![Loading panel layout, class members and insertion actions](../Images/Template_Preview.png)

Choose **Manage templates** in Studio to see the gallery. Filter **Library** by template name or category and select a preview. Switch to **Manage** to create, import or edit a template. **Edit information** lets you update the metadata together and save it in one undo step.

![Template library with previews, filter and Manage tab](../Images/Template_Gallery.png)

## Add a loading panel

1. Open a blank screen or select the parent frame in Explorer. Choose **Templates** and search for **Loading Panel**.
2. Click the result to inspect the layout, events and methods. Select **Layout** to choose Studio (432 px), Compact (354 px) or Touch (504 px). The frame keeps its design size. Choose a layout that fits the destination.
3. Choose **Insert copy**. Drag a result to a screen or container to see a preview that follows the pointer. Release to insert or press Esc to cancel. For a second copy at the same level, select the parent again before inserting.
4. In Properties, set **Message** and apply. Open **Events** to add an On_Cancel handler. Use **Templates** > **Manage** > **Open selected class** to inspect or change its behavior.
5. In **Settings** → **Run & Debug**, choose **Native** or **Web app** and save. Press **Play** on the top bar. In a web preview, Output shows the address. **Stop** ends the preview.

The **Favorite** pin keeps a template in Favorites. The menu below Templates filters by collection, recent use or your own library. **Widgets** takes you back to individual controls. You can reach the same library from **Studio +**.

## Independent and linked designs

**Insert copy** gives the panel its own script and editable children. **Link** shares the layout and Python class between insertions of the same linked design in one project. Each instance has its own runtime state. To customize a single linked panel, detach it in Components before updating. Both modes store the Python inside your project. Your exported application can run without the template library.

[Deleting a template frame](05_Layout.md) removes its unchanged built-in script when the last use is gone. If you changed the class, Designer offers a choice. A script containing additional work stays in the project. Deleting an instance leaves your template library and reusable component definitions intact.

## Create or customize

Open **Templates** > **Manage** > **New template** to start with a button and an event, or select **Customize** on a built-in design. A separate project tab opens. Switch to **Widgets** to add controls inside the template frame. Keep one screen and one top-level frame. To start from an existing group of widgets, select its Frame and choose **Save frame as template**. Review references to objects outside that frame and any shared imports or helper functions.

Use **Templates** > **Manage** > **Edit class** for behavior and **Edit information** for description, author, category, template version, license and dependencies. Use a version such as 1.1.0. This version belongs to your template. **Test template** runs the current tab. The test view keeps a dismissed loading panel visible so you can start it again. Inside an application it hides when dismissed.

**Save** stores the editable Python folder in Template_Library under the projects directory. Use **Save as** with a new name to keep multiple versions. Reopen a saved design in **My library** with **Edit**.

## Exchange and review

Built-in templates use the MIT License and carry the license notice in their Python class scripts. Preserve that notice when sharing copies. Set licensing information for your own template in **Edit information**.

Use **Templates** > **Manage** > **Export template** to create a .gxt file in a folder you choose. The browser also offers it as a download. This ZIP contains the Python project files and referenced images. Keep images in Assets. Packages can have up to 256 entries and 32 MiB of uncompressed content.

Choose **Import template** and select a .gxt file. On the desktop you can also choose Main.py inside a template folder. Use the package in a browser so all the source files travel together. Imports install side by side. Select the existing instance, open a different version of the same class, then choose **Review** to compare layout and Python. **Update** replaces the selected independent copy after confirmation. Check the result and use Undo if necessary.

Designer reads declarations without executing template code. Dependencies are information for the reader and are never installed automatically. **Play** executes Python on the host computer with your permissions. Check all files from other authors before typing RUN. The review prompt is not a sandbox.

See the [built-in catalog](04_Template_Catalog.md) and [Python class guide](04_Template_Code.md).
