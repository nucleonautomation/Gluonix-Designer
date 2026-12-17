# Runtime | How it works | One project, two backends
Designer and the applications it produces use the same UI package. The launch command determines how Designer opens. Choose **Settings** → **Run & Debug** → **Play preview as** to select a preview target. Save the choice and press **Play** on the top bar.

## Choose the target

| Designer | Native target | Web app target |
| --- | --- | --- |
| TK desktop | A new native process opens. | A second Python process starts a local server and opens a browser tab. |
| WB browser | A desktop window opens on the Python host. | A separate server hosts the app in a browser tab. |

**Stop** terminates the preview. Stopping can interrupt in-progress application work. Save application data explicitly if it must persist across runs.

## What happens on Run

1. Designer collects all Python files, applies property fields and checks each file for syntax errors.
2. It writes a private preview under Temp and launches the selected backend in a new Python process.
3. The runtime loads Main.py and [additional files](08_Python_Files.md) in order, resolves image paths, builds every screen and connects event functions by name.
4. It shows the first screen and calls On_Start if defined.
5. UI dispatches input to your Python handlers. Errors and printed messages appear in Output.

The design surface uses the same rendering code, with scaling and selection aids. It does not run your project handlers. Fonts, browser controls, graphics drivers and native file pickers can differ. Test both targets.

## State and trust

Each application instance gets its own Root.State dictionary and widget tree. A browser tab runs its UI callbacks in the server process. Files, imported modules and databases can still be shared. Never expose this development server publicly. Run only trusted projects. Python handlers have the host user's permissions.
