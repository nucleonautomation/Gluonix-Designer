# Designer | Build screens | Edit properties and images
Select a widget in Explorer to see its properties. Roll the mouse wheel over a label or field, or drag the scrollbar to move through the list. The Properties and Events tabs stay visible. In Properties, **Apply changes** stays at the bottom while you scroll.

Use **Tab** for the next property and **Shift+Tab** for the previous one. The list scrolls to keep the focused field in view. Tab on the last field returns to the first. Shift+Tab on the first goes to the last. Press **Space** on a focused True or False button to toggle it. Moving between fields keeps your typed edits until you apply them.

Click a color swatch to open the spectrum and hex field. The [picker fields](06_Pickers.md) also have a Pick button or swatch beside Value.

For a Tree, see [Tree rows and tooltips](06_Tree.md) to display a hint for each item and reload branches from Python.

## Change a value

Enter text and press Enter or **Apply changes** before switching selection. Read Output if validation fails. Toggle a Boolean property using its True or False button. Fields such as Align, Font Weight and Mode have a small cycling arrow.

| Property | How to use it |
| --- | --- |
| Name | A Python identifier unique under this parent. Use `Submit` or `EmailAddress`. |
| Value or Text | The initial contents or caption. Rename the caption without changing Python references. |
| Background, Foreground | Use the swatch or enter a six-digit color such as `#5146DE`. |
| Width, Height | Whole pixels between 1 and 8192. |
| Font Size | Whole number between 1 and 200 where supported. |
| Choices | Comma-separated entries for List and Select. |
| Progress | A value from 0 to 100 for Bar. |
| Display, Disable | The artboard keeps controls visible and selectable. Check their runtime state with Run. |

## Include an image

1. Insert Image, Compound, Dynamic or Editor.
2. Choose **Pick** next to Path. Select an image supported by Pillow.
3. Designer copies the file into Assets and sets a relative path. Use **Apply changes** if you typed a path manually.
4. Save and export. Confirm the exported assets directory contains the image.

A browser file picker transfers the image to the local Python host. If a file is missing, pick it again. For an image assigned from your own Python logic, include the file in your deployment yourself.

## Change the Python name

Changing Name is different from editing visible text. Designer can update common Python references, but computed names need review. [See what a rename updates](13_Renaming.md).
