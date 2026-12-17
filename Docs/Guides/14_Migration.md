# Runtime | Names and compatibility | Import a 7.7 design or runtime
Open the entire old project folder to create a separate, editable Gluonix 10.1.0 project. Keep the working original until you have tested both targets. The importer reads the layout database and parses Python without launching the old app.

## What to select

| Original project | Folder contents |
| --- | --- |
| 7.7 design | The `.ng` marker and `Data/NGD.dll`. Keep `Data/File` for images. |
| 7.7 Python runtime | The entry `.py` file and `Nucleon/Data/NGD.dll`. Keep `Nucleon/Data/File` and any local icons. |

The old `NGD.dll` is a SQLite database. A marker, Python file or packaged executable alone cannot supply the layout. A folder with several entry scripts may require selecting a specific Python file from the command line.

## Create a copy

1. Save and close the old project. Save any work in the current Designer.
2. Choose **Open** and **Import 7.x folder**. Select the folder that contains the marker or the runtime script. Web Designer transfers that folder to the Designer host. Use Native Designer for large folders or projects containing private files you do not want to transfer.
3. Keep the proposed dimensions, choose **Use this screen**, or type a target width and height in pixels.
4. Choose **Create editable copy**. Designer opens the new Python folder under Projects. Repeated imports get numbered names. Keep the `Assets` folder with Main.py and the Screens and Scripts folders.
5. Open **Code** and read `Import_Notes.py`. Inspect `Main.py` and every helper before selecting **Play**. Only run trusted projects. Imported Python executes on the host for both targets.

![Importing a 1280 by 720 Login runtime at 960 by 540](../Images/import.png)

## How sizing works

Designer uses the saved display width and height as the original canvas. For an old display specified in percentages, it uses the current desktop or browser dimensions as a reference. Use `--reference` below if you know the original monitor dimensions.

A 1280 × 720 design imported at 960 × 540 scales by 0.75. A control at (80, 40) becomes (60, 30). A width of 200 becomes 150. The horizontal and vertical scales are independent. Fonts, borders and corner radii use the smaller scale. Keeping the original aspect ratio usually gives the closest result.

Nested percentage values use the immediate parent. An input at 25% of a 400-pixel panel starts 100 pixels inside that panel. Scaling happens once during import. The resulting coordinates are editable pixels. Changing the preview window size later does not automatically recalculate them. Check custom resize logic and hard-coded positions in Python.

## Review behavior

| Old feature | Result in the new project |
| --- | --- |
| `from Nucleon.Runner import *` and `Root.Start()` | Designer supplies the event loop. Translated startup code runs in `On_Start(Root)`. |
| `Root.Login.User.Value.Get()` | `Root.Main.Login.User.Value.Get()` when the names are available. Check indirect references and aliases after a rename. |
| Repeated child names | Each frame has its own children. Use [parent and child paths](05_Parent_Child.md). |
| Group, Canvas and Scroll | Editable frames. Check group positions, stacking, scroll behavior and drawing. Some canvas shapes become labels. |
| Extra windows | Separate screens. Connect them using `Root.Show` or recreate a separate window. |
| Dedicated flowchart canvas | Node, edge, change and common node menu calls are translated. Check callback data and styling. |
| Dedicated Editor or Viewport | The canvas becomes an Editor. Review the editable shape adapter in Scripts and check the copied property rows. |
| Program startup modules | The importer recognizes the simple Variable and Main loader with local side-effect imports. Check the combined code in Main.py. A neutral menu overlay replaces a desktop capture. |
| Local Player | A dedicated canvas becomes an Image. The generated player script decodes video with OpenCV. Playback is silent. Volume and mute only change control state. |
| Missing images or unsupported controls | Review the warnings, reconnect local assets and replace placeholders. |
| Incompatible startup code | `Legacy_Source.py` contains commented source. Port the required parts into Code and restore external modules from the original. |

The importer recognizes common startup calls, bindings, timers and local images. Arbitrary Python, local packages, custom editor tools and media players may require manual work. Check the names and signatures in [the runtime guide](12_Callbacks.md). Test typing, clicks, focus, timed behavior, navigation and the exported copy in both Native and Web app.

## Check the 7.7 examples

Choose the folder for one example at a time. For **Editor**, keep Image.png beside the script and try changing a shape and its thickness. For **Github**, keep the Program folder and try the File and Edit menus. For **Flowchart**, right-click a node and compare the commands for Source and Filter.

The archived **Player** refers to Video.mp4 but the original folder lacks that file. Put a local MP4 beside Player.py before importing. A relative MP4 file of up to 64 MiB is copied to Assets when the startup script uses the dedicated player. A missing clip leaves the project editable and shows a message when you press Play. For larger clips, edit the media path after import and supply the file on each runtime host.

## Command line

From the Gluonix directory, run a conversion without launching the editor. The command prints the new filename and review messages.

```text
python -B Designer.py "D:\Old\Login\Login.py" --convert --size 960x540
python -B Designer.py "D:\Old\Panel\Panel.ng" --convert --reference 1920x1080
```

Omit `--convert` to open the converted copy in Designer. Use `--base WB` for Web Designer. Choose another destination outside the old project with `--projects`. The command line uses 1920 × 1080 as the default reference for percentage displays. Pixel displays use the stored size.
