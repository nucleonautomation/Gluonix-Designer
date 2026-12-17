# Designer | Build screens | Place, resize and align
The artboard shows one screen at a time. The selected screen's **Width** and **Height** are the design dimensions. Zoom changes how you see those pixels.

## Position a widget

Drag from Toolbox to put a widget near the pointer. Clicking a toolbox item inserts it near the center. Click the body of a widget or container to select it. Drag the four-way grip on the selection rectangle to move it. Drag a corner to resize. The outline follows during the drag. Press Esc to cancel. Type exact **Left**, **Top**, **Width** and **Height** values for precise positioning.

**Snap** rounds movement in four-pixel increments. To nudge a selection, give the design surface focus and press an arrow key. Hold Shift for ten pixels. Move carefully near a parent's edge because children can be clipped.

![A frame selected with its move grip above the outline and four resize handles](../Images/selection.png)

## Work with frames

Insert a Frame and then click a toolbox item with the Frame selected. You can also drop a control onto the frame. Explorer indents the child. The child's Left and Top are offsets from the parent. Moving the parent moves the children. Renaming the frame updates those parent references.

Copying or duplicating a frame [preserves its child names](05_Parent_Child.md). Only a conflicting name under the destination parent changes. The copied controls retain their event mappings. Check callbacks that refer to the original controls by name before using both copies.

## Copy between screens

Right-click a selected widget or container and choose **Copy** or **Cut**. Switch screens, then right-click the destination container or blank screen and choose **Paste**. The same commands work for a group. Ctrl+C, Ctrl+X and Ctrl+V work with the design surface focused. Right-click also offers Undo, Redo, Duplicate, Delete and Templates.

![Context menu for two selected buttons with a shared move grip](../Images/context-menu.png)

## Delete a widget or container

Select one or more controls and press **Delete**. A container includes all its children. Designer removes unused, unchanged handler stubs and starter handlers along with the controls. **Cut** keeps the Python available for Paste.

If you edited a handler or template class, review the names and files in the dialog. **Delete controls and code** removes the listed code. **Delete controls only** keeps the Python. Press **Esc** to cancel.

![Delete Add dialog listing the edited Add_Glass handler and Screens/Main.py](../Images/delete-controls.png)

Designer keeps handlers used by other controls, shortcuts or recognizable Python calls. It warns about remaining widget references and leaves those lines for you to edit. Check names constructed at runtime yourself. Unfinished or ambiguous definitions are left in place.

Designer keeps the project entry point and screen files. An extra script can be removed when the deleted code was its only content and no other use was found. **Save** updates the project folder. One **Undo** restores the controls and removed Python together. If you already saved, save again after Undo to restore the files on disk.

## Choose a layout

| Mode | How Designer positions the control |
| --- | --- |
| Place | Uses your pixel coordinates. This is the starting mode for inserted controls. |
| Flow | Stacks Flow siblings vertically in insertion order with 12 pixels of inset and an 8-pixel gap. |

Find **Mode** in Properties and use the arrow to switch. Dragging a Flow item switches it to Place. Avoid overlapping placed controls with the flow column. Direct UI also has its own layout behavior. [See direct layout](17_Direct_Layout.md).

## Align and zoom

Hold Ctrl and drag with the left mouse button from empty space in a container or on the screen. Surround sibling widgets or containers in the same pane. Use the shared move grip to move them together. Only fully enclosed, visible, unlocked children are added. Hold Ctrl or Shift to keep the current selection. Ctrl-click or Shift-click individual controls on the canvas or in Explorer to toggle them. On the canvas, Ctrl+A selects unlocked siblings in the current pane. Esc clears the selection.

The last selection has a violet outline. The other controls have teal outlines. Choose **Align** to match the reference's left, right, top, bottom, horizontal center, vertical center, both centers, width, height or size. Controls with different sizes keep their dimensions during alignment. **Arrange** also lets you group, lock, change stacking order, center the selection within its parent or remove gaps. Use at least three controls to distribute equal gaps between the two outer controls. One Undo reverses the arrangement. While dragging, watch the alignment guides and the status bar for distances to nearby siblings. Groups keep their spacing at the parent's edge.

Use Place mode and choose visible siblings in the same pane. Return to Design size before arranging them. A message in Output explains when a change would clip a control or leave too little room.

Hold Ctrl and roll the mouse wheel over the design to zoom around the pointer. Drag the dotted background to pan. **Fit** or Ctrl+0 on the canvas recenters it. **Zoom to selection** frames all visible selected controls. These operations preserve screen size, widget geometry and project history. In the code editor, Ctrl+wheel changes only the editing font and Ctrl+0 resets it to 15 px.
