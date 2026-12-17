# Designer | Write Python | Development tools
Open **Studio** with Ctrl+Shift+P and search for any command below. Browser Designer runs development commands on the computer hosting Gluonix. Keep the Designer address private. Review projects, interpreters, packages and Git hooks before running them.

## Work with code

- **Complete Python name** suggests parsed project definitions, parameters, local assignments and annotated names matching the typed prefix. Keep Ctrl+Space for the widget picker.
- **Parameter hints and type** writes a declared signature or a simple inferred type to Output. An unfinished file can limit the available results.
- **Rename local variable** changes an ordinary local assignment and its uses in one function. It preserves comments, strings and same-named locals in other functions. Nested scopes, parameters, global names and conflicting identifiers require review. **F2** previews statically resolved uses. Inspect the proposed changes and check dynamic uses separately. Choose **Rename identifier by spelling** only when every scope should change.
- **Project files** lists scripts, screens and assets. Create a file such as Helpers/Colors.py to add a nested script folder. Open an additional script to rename or remove it. The asset manager handles image imports and replacements.
- **Search panel** keeps matches beside your editor. **Context help** or F1 searches the offline SDK for the current word or control. Click a result to read its text, then choose **Manual** for the illustrated guide.

## Review and edit Python

Open **Settings** > **Editor** or choose **Editor preferences** in Studio to set **Minimum characters** from 1 to 12 for general completion and automatic project search. The default is 3. Member suggestions still appear on a dot. **Lightweight editor** skips extra diagnostics and hover hints. Trimming trailing spaces on save is optional. **Editor shortcuts** assigns Ctrl+Alt and a letter to a command.

Use **File symbols** or **Project symbols** to jump by name. **Call hierarchy** lists matching calls by name. **TODO and FIXME** lists reminders. **Code complexity** counts branches. Use these lists as starting points when reviewing code.

**Quick fixes** suggests changes for the current line. Studio can extract a variable or function from a selection, inline a local literal, move a top-level function, organize imports and format a selection. In a class, try **Generate constructor**, **Generate property** or **Override method**. Inspect the diff before choosing **Apply changes**. Check execution order and references when moving functions.

Use **Column selection** to edit a rectangular range. **Expand selection** and **Shrink selection** follow Python expressions. **Editor display** opens views for folding, whitespace, bracket colors, type hints and a minimap. Click a source line to edit it. To work with hidden blocks, fold a block and choose **Edit folded**. Keep the folded markers intact and in order. **Apply** restores the hidden text and makes one undoable edit. **Cancel** leaves the source alone. **Compare code side by side** shows saved and current code. **Git line history** requests author information for a saved line in a repository.

## Personalize the editor

![Editor preferences with font, color scheme, search, save and formatting controls](../Images/Editor_Preferences.png)

In **Editor preferences**, choose a font and color scheme and press **Save**. Turn on **Live code map and scope** for a clickable overview beside the main editor when space permits. Select an identifier to see a short type hint or a paused value on the map. Click **Fold block** to collapse a block inside the editor. **Fold here** and **Fold all inline** are also available in **Editor display**. You can edit visible text immediately. Leave the protected line ranges in place. **Unfold** shows the full file. Source navigation returns to full line numbers. **File tab actions** pins a tab, switches to a recent file or closes other tabs. Bulk closes keep pinned files. Click the **P** on a pinned tab to unpin it.

**Automatic save** starts off. Set an interval from 10 to 3600 seconds to save the active project at the next periodic check after the interval. Enter 0 to turn it off. It requires an existing save location, observes the external edit check and skips preview restarts. Recovery drafts remain separate. **Format active file with Ruff on save** requires Ruff. If formatting fails, Designer reports the problem in Output and continues saving.

## Review structural edits

**Extract constant** moves a selected literal to a new module name. **Move class** and **Move function** transfer a top-level definition to another shared script. **Change signature** reorders plain required parameters of a shared function. It uses keywords at direct calls to preserve argument evaluation order. Avoid changing callbacks, externally called functions or code accessed by name. Review the proposed differences and run tests after applying.

When renaming a script, Designer can update direct imports and preserve the local name using an alias. Review the affected files before applying. Check dynamic imports, package paths and strings manually. Changes to the source since the preview invalidate the proposed edit.

## Python language server

Python language intelligence is **on by default** in Native and Web Designer. Open **Code** to start basedpyright in a separate process. You can keep typing during startup. Designer reuses the process across files and sends incremental edits. Choose **Python language server** in Studio to see its state or turn it off. The setting is saved with the workspace. If the process exits unexpectedly, Designer attempts to restart it. Built-in completions and widget hints remain available if the server cannot start.

Standard Designer requirements include basedpyright on supported 64-bit platforms. If you have an older environment, use **Tools & Dependencies** to review the **Python language server** group. Web Designer can use the fixed local analyzer without terminal access. Using a separate executable on PATH in Web Designer still requires a trusted host with developer commands enabled. Exported applications do not require the language server.

The service analyzes a private copy of shared Python, with template classes handled separately. It supplements suggestions and publishes type findings to **Problems**. Light editor mode and very large snapshots skip automatic analysis. Try **Python documentation**, **Python signature**, **Python references**, **Python definition**, **Python semantic rename** or **Python auto imports** at the caret. Review edits before applying. Library symbols outside the snapshot and dynamically generated names can require manual review.

## Check Python types

**Check Python types** uses an optional Pyright or basedpyright executable on the Designer host's PATH. Web Designer requires a trusted host with developer commands enabled. The checker works on a temporary snapshot. It combines shared scripts in project order and checks templates separately. Select findings in **Problems**. Run again after editing. Generated runtime names and imports can need review.

## Run saved project tests

Choose **Discover test cases** to scan saved test files without importing them. Select a function or method in **Tests** to review its source, run it, debug it or toggle selection. Choose **Run selected** for a batch. Use **Run failed tests** to retry matching cases from the latest results. **Run history** keeps ten runs in this session. Repeat discovery after moving or renaming tests. Generated and parameterized cases may be grouped under one function.

Individual unittest modules must be importable from the project root. Install pytest in your selected interpreter for pytest and mixed selections. The optional **Python test tools** group in **Tools & Dependencies** targets Designer Python. **Run independent tests in parallel** uses pytest-xdist. Keep tests that share files or external state in a serial run. **Debug test** opens Pdb in Terminal at the first test statement. Use n to step over, s to step in, c to continue and q to quit. Pdb can execute arbitrary Python. Only debug trusted projects.

Save first. Choose **Project tests** and select a saved file or a directory containing `test*.py` files under `Test`, `Tests`, `tests` or `Scripts`. Check the interpreter and location before choosing **Run saved tests**. This runs Python on the host. Use only trusted projects. Browser execution requires the same host permission as the terminal.

**Run with coverage** requires the optional `coverage` package in the selected interpreter. **Coverage report** reopens the last report from this session. Select a missed line to visit it. Amber gutter indicators show missed lines while the measured source is unchanged. Run the tests again after editing.

## Resolve missing imports

The editor underlines an unresolved module in red. Amber marks uncertain imports, including optional imports under a condition or exception handler. Open **Problems** or **Studio → Resolve imports** to jump to the import, switch Python environments, review a package or ignore the name for the project. Reset ignored names from the same menu.

![Two missing modules and one conditional import in the editor](../Images/Import_Checks.png)

For example, `from PIL import Image` needs Pillow. Check the distribution and publisher before installing. This static check searches module paths without importing your program. Relative imports, custom import hooks, dynamically loaded dependencies, platform-specific modules and individual attributes may need manual verification. An incomplete Python statement can temporarily suspend checks. Run the application in its intended environment after resolving problems.

**Run Bandit** scans saved Python files with the optional Bandit package. **Keyboard shortcuts** lists common commands. Tools that install packages or start builds in Web Designer require a trusted local host with `GLUONIX_ALLOW_TERMINAL=1`. This also permits host terminal access.

## Select an environment

Save the project first. In **Python environment**, choose an absolute path to a trusted Python executable or create a virtual environment. A new environment lives in the local Temp folder. Choose **Install Gluonix runtime** and review the package before running a project. List packages or install a trusted package by name, optionally using a version such as PackageName==1.2. This changes the selected environment. **Use Designer Python** restores the default.

## Environment health

Use **Environment health** to check installed dependencies with pip, list outdated packages or review installed versions for the selected interpreter. Checking for outdated packages contacts the configured indexes. **Create requirements.txt** writes the listed versions to the saved project folder only if the file is absent. The list covers the entire environment. Check for unrelated packages before sharing it.

## Local extensions

**Python extensions** lists local Python files in the displayed Extensions folder. Choose an extension, then select **Run isolated** or **Run on host** and type RUN to execute it once. Check the file first. The host option can access your files and network. The extension receives the active file name and unsaved code as JSON on standard input. It must return a JSON object containing a code string on standard output within 15 seconds. Review the resulting differences before applying. There is no automatic execution when opening a project.

## Use multiple terminals

Choose **Terminal** in the bottom panel and pick a shell. Before the first save, shells start in the Designer projects folder (normally `Projects`). Each tab keeps its own sessions. After **Save** or **Save As**, new shells start in the saved project folder. Existing shells keep their working directory.

Set your default shell under **Settings** > **Terminal**. The plus button opens another default shell. The arrow opens **New terminal**. Pick an installed shell or use **Custom and default shells** to set the default or enter an executable path. Windows offers Command Prompt and Windows PowerShell, plus PowerShell 7, WSL or Git Bash when available. On Linux choose Bash or the system shell. The Python profile uses the project interpreter.

![Python running in the bottom panel](../Images/Project_Terminal.png)

- Click a session name to return to it. Choose **…** for all sessions, Rename, Interrupt, Clear screen or Stop. The split button opens a second shell beside the active one. Click inside either pane to type.
- Press Ctrl+J to toggle the bottom panel. Ctrl+grave toggles Terminal. Ctrl+Shift+grave opens a new shell and Ctrl+Shift+5 splits it. Browser and system shortcuts may take priority. Drag the upper divider to resize, or use the square button to maximize and restore.
- Use Up and Down for shell history. Drag to select, Ctrl+Shift+C to copy, Ctrl+V to paste as one line, or Ctrl+C with no selection to interrupt. Commands and history belong to the shell. The wheel scrolls the screen buffer.
- Hiding the panel keeps sessions alive. Closing a project ends its shells. They are never relaunched from saved layouts. **Output** and **Preview input** still handle a running application.
- The [Terminal widget](../../Help/html/ui-terminal.html) stays idle in the visual editor. In an application, bind an explicit action to Start. Install the current requirements for pseudo-terminal support.

### Host permissions

The shell has the permissions of the host account. On Windows desktop, selecting an administrator profile requests Windows approval for a separate system console. Closing or declining that request leaves the project unchanged. Gluonix never asks for an administrator password. Use the operating system's sudo command where configured.

The browser runs commands on the host. Web terminals are disabled unless the host process starts with GLUONIX_ALLOW_TERMINAL=1. Enable this only for trusted local sessions. Anyone able to use that terminal can run host commands. The web menu omits administrator profiles. This setting controls the terminal, not other development commands or your application's Python.

## Source Control

Open **Git** in the bottom panel or press Ctrl+Shift+G. Ctrl+Alt+G opens **Graph**. Drag the top edge to resize the panel. The square maximizes or restores it. Ctrl+J hides or shows the panel. Open Studio with Ctrl+Shift+P and search for a command such as **Git merge**. The same commands are available in **Actions**.

![Find a Git command in Studio](../Images/Git_Search.png)

### Set up a project

Without Git, you can still create, save, compare and run applications and use **Local history**. Native Designer offers **Locate Git** and a download link under **Actions**. A saved project outside a repository offers **Initialize**. **Clone** accepts a trusted HTTPS repository address without credentials and uses a new folder.

The first inspection happens when you ask for Git. After that, Designer checks local status while Git or Terminal is visible. **Refresh** checks saved files, branch and tracking information. **Fetch** contacts a remote. A saved project may be a subfolder of a larger repository. Check the repository root before any branch or history change.

### Review changes and commit

![Staged, modified and untracked files](../Images/Source_Control.png)

1. Save edits first. **Changes** groups conflicts, staged changes, working changes and untracked files in the project. A file edited again after staging can appear twice. Select a file for a side-by-side review. **Prev** and **Next** move between diff sections. **Patch** opens the unified diff.
2. Use **+** to stage and **−** to unstage. The three-dot menu offers file actions. **Stage all** includes saved project changes and new files. **Review staged changes** includes every staged path in the repository.
3. **Commit** accepts a summary and additional lines. Cancel keeps the draft for the current project during the session. A commit includes staged files outside the project. Hooks may run. **Commit all project changes** stages the project first. **Amend commit** replaces the last commit. **Commit and push** contacts the configured upstream after a successful commit.
4. Check **Output** inside Git for recent operations, exit codes, elapsed time and short messages. If a multi-step action fails, inspect status before repeating it. Earlier steps may already have succeeded.

### Explore the graph

![Branches, tags and merge parents in the Git panel](../Images/Git_History.png)

Read from newest to oldest. Colored paths connect commits to parents. Labels show HEAD, local and remote branches and tags. **All** selects a scope. **Find** filters loaded rows by date, author, summary, label or hash. Use **More** to load another 100 commits. With focus in the Git panel, the arrow keys scroll the list, Enter opens the top visible commit and Escape closes its diff or details. File history and text filters hide connecting lines because intermediate parents can be absent.

Select a commit for its message and changed project files. The counts compare against its first parent. Choose a file to inspect the patch. Open the commit menu with **…** and choose **Select for comparison**, then choose **Compare commits** on another row. **Compare designs** opens the historical screen beside the active design without switching branches. The revision needs compatible project files at the same path. Review archives are limited to 128 MiB extracted.

![A single position change in a generated screen](../Images/Git_Diff.png)

### Work with branches and conflicts

Choose the branch button to switch or create a branch. Save open edits and commit or stash changes first. **Stashes** lists repository entries. Choose one to review, apply, pop, create a branch or drop it. The Git commands in Studio include normal, no-commit and squash merges, rebase, cherry-pick, revert, tags, upstream settings and remotes. Review the confirmation carefully. Hard reset and discard can destroy edits. Force push with lease can replace published history.

![Editing a merge result beside both input files](../Images/Git_Conflict.png)

Select a text conflict to compare the current file, common ancestor and incoming version. Check both sides carefully during a rebase. Use **Previous** and **Next** to select a section, then choose **Ours**, **Theirs**, **Both** or **Base**. Base requires an inline ancestor section. You can also edit the result directly. Remove all markers and review the whole file before choosing **Save and stage**. Resolve binary files, large conflicts, missing sides and interdependent design conflicts in an external tool.

**Pull** requires a fast-forward. **Pull with rebase** replays local commits. **Push** publishes HEAD to origin and sets upstream. **Sync** pulls with fast-forward only and then pushes. Check other open projects that share the same repository after a working tree change.

For a saved project, **Project terminal** starts in the project folder. **Git repository terminal** starts at the root. **Git insert terminal command** places a suggested command in a new shell and waits for Enter. You can also type Git commands directly in a shell. Browser terminals require explicit host enablement as described above.

### Sign in

**Sign in** separates the author name and email for local commits from authentication with a remote. Use **Set commit name** and **Set commit email** to update only the current repository. Local history and local Git operations do not require a hosting account.

For a GitHub HTTPS origin, Designer checks for a locally saved Git Credential Manager account when available. A saved account does not guarantee access to a repository. An unverified status can also mean another provider, SSH, or a missing helper. On native Designer select **Sign in with GitHub** to use Git Credential Manager's browser flow, or **Check GitHub CLI login** to query GitHub with an installed CLI. From a host terminal you can run gh auth login --web followed by gh auth setup-git. Browser Designer users should complete sign-in on the host separately. For other hosts, follow the provider's credential helper or SSH instructions. Never paste a password or token into a Designer dialog. Refresh after signing in.

## Performance and background work

Open **View Performance** in Studio to inspect queue times, worker processes and recent UI timer delays. The p95 figure is the delay that 95 percent of samples stayed within. A timer measures scheduling delay. Display refresh and network latency also affect what you see. Designer uses psutil for CPU and memory samples and to pause previews. In older installations, use **Tools & Dependencies** → **Performance monitoring** to check for psutil.

**Performance settings** offers Battery saver, Balanced, Performance, Maximum build and a custom CPU limit. Interactive work takes priority over queued analysis. Up to four background workers handle large batches. The memory threshold recycles a worker after it finishes its task. **Tasks** reports progress and offers cancellation where supported.

For the current editor the Performance panel also shows up to 240 recent samples. Native measures from a key event to an idle callback. Web measures from input to the next browser frame callback. Neither includes the full time until pixels reach the display. Compare them with UI timer delay and job duration to locate a slowdown.

**Design references**, **Screen navigation**, **Check responsive layouts** and **Find in open projects** use background processes. **Build → Options → Rebuild without cached files** skips the bytecode, PyCeler and Cython caches. Use it when changing native libraries or compilers outside Designer.

## Project workspaces and file history

Open **Project workspaces** in Studio to save the paths of all open, saved projects under one name. Opening a set keeps your current tabs and edits. Forgetting the set removes its local list of paths. Web projects must stay under the workspace folder. **Find in open projects** searches unsaved buffers too. Enter at least three characters. Choose a matching line to open that tab. The list is limited to 500 lines.

Choose **File history** to compare the active Python file with earlier versions in the latest 100 local project checkpoints. Restore just that file in one undo step. Renamed files are matched by their current path. Use **Local history** to recover a whole project.

## Inspect the design

**Design references** lists direct Python references and bound handlers. Select a widget to review a rename and its Python changes before applying it. Check dynamic attribute names, strings and generated code separately. A label with no direct references may still be visible and useful.

**Screen navigation** connects direct screen calls to their targets. Select the filename to jump to the call, or a screen name to open its design. Shared functions can have multiple callers. Dynamic destinations may be unknown.

**Check responsive layouts** tests visible widget bounds at mobile, tablet, laptop and desktop sizes. Choose an overflow to inspect its parent at that size. Return to **Design size** to edit. Check text clipping and intentional overlap visually.

## Environment and extensions

**Dependency lock** compares the selected interpreter's installed distributions with exact package versions in requirements.lock. Create the file in a saved project after reviewing the list. To install differences, review the changes and type INSTALL. This uses configured package indexes and binary wheels without resolving extra dependencies. Extras remain installed. Pins do not verify hashes or ensure compatibility on a different system.

For an isolated extension run, install the python:3.11-trixie image in local Linux Docker first. On Windows use the desktop-linux context. This mode sends the extension and current file text to a disposable, resource-limited container with networking disabled, no project mount and a read-only root. A failed run never retries directly on the host. Review the proposed changes before applying. Only run trusted tools and avoid sharing sensitive buffers.

## Run configurations

Save the project and choose **Settings** > **Run & Debug** > **Run configurations**. Choose **New profile**, enter a name and select TK or WB. Leave the executable and working directory empty to inherit the usual interpreter and preview folder, or supply absolute paths. Separate arguments with commas. Quote an argument containing a comma, as in `--name,"Jones, Sam"`. Enter environment names in their own field, separated by commas. Values entered at launch are visible and apply only to that process. Avoid secrets in saved arguments and prompts. Turn on **Save the project before running** if needed and choose **Save profile**.

**Run** and **Debug** use the primary preview. **Run another instance** starts a separate ordinary preview. Use **Running previews** to inspect its output or stop it. Run only trusted projects and interpreters.

## Keep a preview running

Choose **Live properties** and run a trusted project. Apply changes to position, dimensions, colors, font or supported values. The preview polls visual changes while keeping the current application state. Undo sends the prior value back. Restart for added or deleted controls, hierarchy changes, event bindings, structural code changes and layout rules. Responsive layout and application code may override live values. In **Debug preview** > **Settings** > **Debug settings**, turn off **Restart preview on save** if you want state to survive saving.

## Recover work

**Recovery drafts** lists local snapshots for this workspace. Open a snapshot and review it before using Save as. Backups run about every four seconds and when switching projects. After a pause in typing, Designer also records changes to the active file. Recovery replays verified entries and stops at a damaged or incomplete entry. It can restore the active file, cursor positions, pins, breakpoints and supported design and code window layouts. A crash can still lose changes that have not reached disk. Saved history is available through **Local history**.
