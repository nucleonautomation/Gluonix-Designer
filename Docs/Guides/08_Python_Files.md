# Designer | Build screens | Python tabs, Find and Replace
Choose **Code** on the Main screen to open `Screens/Main.py`. The tabs now switch Python files. **Design** shows screen tabs. **Split** puts the screen tabs above the canvas and file tabs above the editor in one row. The **+** beside **Files** adds Python, and the **+** beside the screen tabs adds a screen.

![Find and Replace in the Main screen’s Python file](../Images/editor.png)

For shortcuts, references, formatting, snippets and the folded outline, see [Studio commands](03_Studio.md). To inspect running code see [Debug a running project](10_Debug.md).

## Organize your project

- Choose **Explorer → Files → Main.py** for shared code and startup. The project starts from this file even if you rename the first screen.
- Expand **Screens** to see each screen’s file. New widget handlers go here. For example, a button on Settings gets its handler in `Screens/Settings.py` even if you were editing a helper.
- To add a helper, type a name such as `Helpers` or `Helpers.py`. Start each part with an English letter and use letters, numbers or underscores. Use a slash to group scripts, as in `Shared/Helpers.py`.
- An orange dot marks a file that differs from the saved project. **Save** or **Ctrl+S** saves all files together inside the [project folder](09_Projects.md). Recovery also includes the active edit.
- Click **×** to close any file tab, including Main.py. Closing the last file returns to Design. Its code stays in the project and still runs. Reopen files in Explorer or the **Files** popup. Click once to select a row, then choose **Open**, press Enter or double-click the row. Right-click an additional file in Explorer for rename and delete actions. Deleting a file requires confirmation. Check for handlers and functions that other files still use.
- Click a tab to return to its last selection. Use the arrows to reach more tabs in a narrow window. **−** and **+** on the toolbar change the font size. The bottom bar displays the line, column, selection length and character count.

## Read and check Python

Choose **Dark** or **Light** in the [top bar](03_Tour.md) to switch the whole workspace, including the code editor. The shared UI.Code widget colors Python keywords, definitions, calls, built-ins, decorators, comments, numbers and strings. Type a colon at the end of an if statement and press Enter to start the indented block. Select several lines and use Tab or Shift+Tab to move them together.

![Dark editor with highlighted Python in the water tracker](../Images/editor-dark.png)

**Check syntax** checks every tab without running the application. It opens the first file with a syntax error, selects the line and reports the location in Output. A successful check cannot detect missing names or mistakes in the application logic.

## Choose a Python name

Type three characters, for example `Cus`, to see matching variables, functions and classes in the current scope and other project files. Use the detail and file name to distinguish similar names. Move with the arrow keys and press Tab to insert a choice, click a row, or press Esc to dismiss the list.

![Choosing between Customer and Customer_Name in a linked code window](../Images/Editor_Choices.png)

Type a dot after a known instance, class or `self` for immediate members, including inherited methods. For example, after `Active = Customer()`, enter `Active.` on the next line. Opening a call can show its signature. Try `Root.` for screens and `Root.Main.` for widgets. Recognized calls offer options and events. Use **Ctrl+Shift+Space** to request suggestions early or **Ctrl+Space** for the widget picker.

Designer reads Python source without running your application. The first index of a large project can take a few seconds. Keep editing while it runs. The status bar shows indexing progress and the number of reusable files is available in **Background tasks**. Later edits reuse unchanged files. Dynamic attributes, ambiguous names and unfinished statements can limit results.

## Find and replace text

Click the magnifying glass beside **+** or use a shortcut. Drag the dotted grip to move the popup. Switching between Find, Replace and Go to line replaces the previous popup. The editor and Output keep their full height.

1. Select a string to search for, or place the cursor where the search should start. Press **Ctrl+F** to find or **Ctrl+H** to replace.
2. Type the exact text. Punctuation such as `.` and `*` is literal. Use **Aa** for a case-sensitive match and **Word** to avoid matching part of a longer name. With both enabled, `Glasses` skips `glasses` and `Glasses_Total`.
3. Use the up and down arrows beside the result count, **F3** or **Shift+F3**. The search wraps at each end. Enter and Shift+Enter work in the Find field.
4. Use **Replace** to change the selected match and move to the next. If no match is selected, the first click selects one. Leave the replacement empty to remove the matching text.
5. **Replace all** changes every match in the active file, including matches in comments and quoted text. Use the toolbar **Undo** to reverse the operation in one step. For a widget name change, use [Name in Properties](13_Renaming.md) so Designer can update references across files.
6. Press **Escape** to close the popup. **Ctrl+G** jumps to a line number, starting at 1.

Choose **Find all** or press **Alt+Enter** in the popup to list the current file's matches in **Search**. Gold ticks beside the vertical scrollbar mark matches. Orange marks the current one. Click a tick to jump. Blue and green indicate changed and added lines. Red marks errors.

## Search and replace across files

1. Press **Ctrl+Shift+F** to search or **Ctrl+Shift+H** to replace. The bottom **Search** tab uses the current project, including unsaved edits. Automatic project search starts at three characters. Press Enter for a shorter query. Searching just the active file works immediately.
2. For a long search, check the progress bar and elapsed time. Use **Cancel** to stop it or type a different query to replace the search. Expand a file and click a result to select its text. Each occurrence has its own line and column, even when a line has several matches. Use the arrows to move backward and forward across files.
3. Open **Project ...** or **...** to change scope, search within previous result lines, filter paths or recall a recent search. For example, `*.py, !Screens/*` skips screen files. Choose **Comments**, **Code** or **Skip comments** to limit the search. Code skips both strings and comments.
4. Select **Aa** for case, **Word** for whole words or `.*` for Python regular expressions. **Multiline** accepts `\n` for a line break in literal text. **Preserve case** adapts replacement text to the match. A regular expression that exceeds two seconds stops. Narrow the search before retrying.
5. Use **Replace** for the current match. For several files, clear the boxes beside any files or matches to keep. Choose **Replace all**, inspect the proposed text and count, then choose **Apply selected**. In a narrow window the buttons read **One**, **All…** and **Apply**. Undo reverses the batch together. Save to keep the changes.

![Reviewing selected replacements across two files before applying them](../Images/Editor_Review.png)

## Share a helper between files

In the water tracker, add `Helpers.py` and enter this function.

```python
def Format_Total(Glasses):
    return f"{Glasses} of 8 glasses"
```

In `Screens/Main.py`, replace the existing `Update` function with this version. Earlier copies of the water tracker may have it in `Main.py`. Edit it where it already lives.

```python
def Update(Root, Glasses):
    Root.State["count"] = Glasses
    Root.Main.Summary.Count.Set(Format_Total(Glasses))
    Root.Main.Summary.Percent.Set(f"{Glasses / 8:.0%}")
    Root.Main.Summary.Meter.Set(100 * Glasses / 8)
```

Run the project and click **Add a glass**. The screen's `Update` function calls the helper in `Helpers.py`. No import is needed.

The runtime checks syntax in every file first. It executes the custom section of `Main.py`, then the helpers in **Files** order, then the custom section of each screen in screen order. All tabs share a namespace, so use unique function names. Put code that needs fully initialized widgets or helpers in [On_Start or a handler](08_Events.md). A top-level statement in an earlier file cannot call a function defined later.

**On_Start** and **Open handler** find existing functions across files. A new `On_Start` goes in `Main.py`. Opening an older project leaves existing functions in place. Use [Widget code and Show widget](08_Events.md) to follow an event in either direction. [Export](15_Export.md) writes the extra files to the `Scripts` directory.

## Performance on larger projects

Large batches of new or changed Python files use a separate parser process. The active file goes first. Designer keeps reusable symbol summaries in a local cache under Temp, pruned to about 64 MB. It checks file content before reuse. Changed code gets a fresh analysis. Above 24,000 characters, syntax coloring uses a window around the visible lines. A multiline string that starts far above the window may temporarily show approximate colors. For very long lines the coloring pass stops after 64,000 characters. Web also limits unwrapped line numbers to the current viewport in documents over 1,500 lines. Large edit histories may keep fewer undo steps to limit memory use.

Above 250,000 characters Designer reduces built-in diagnostics and change markers. Automatic Python language server analysis and suggestions can still run for files up to one million characters. For projects of two million characters or more, automatic requests focus on the active file. The project index still supplies cross-file names. Explicit semantic operations can take longer.

In **Editor preferences**, **Search memory (MiB)** sets the search result budget. The default estimate is 128 MiB. If a search exceeds the budget, narrow the query or file filter and retry. Designer discards the oversized result so Replace All cannot operate on an incomplete list.
