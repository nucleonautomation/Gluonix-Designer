# Contributing to Gluonix

Follow [setup](README.md) and activate your environment. Describe the behavior you changed, steps to reproduce the problem, affected backends and how you verified it. Keep personal projects and test captures out of the repository.

## Source map

| Directory | Responsibility |
| --- | --- |
| App | Designer workspace, panels, canvas, properties and file actions |
| Lib | Project documents, history, shared renderer, previews, source exports and version |
| UI | Native TK and browser WB controls |
| Program | Editable sample projects and direct Python examples |
| Docs | Maintained guides, reference examples and manual generator |
| Help | Offline manual generated from Docs and UI |
| Test | Repeatable Python and browser checks |

Use Title_Snake_Case for new Python names. Prefix internal functions and stored instance fields with an underscore. Preserve public UI signatures, Python protocol names, serialized project keys and compatible event handlers. Keep app logic independent of the editor. Avoid shipping local directories, credentials and machine-specific paths.

## Check the affected behavior

Run these from the repository root in separate processes. The TK checks require an interactive desktop. Leave the native window unobstructed during pointer checks. The foreground test uses real window handles and substitutes the foreground query.

```powershell
python -B -m unittest discover -s Test -v
python -B Test/T_Native.py
python -B Test/T_Launches.py
python -B Test/T_Pickers.py TK
python -B Test/T_Snippets.py TK
python -B Test/T_Snippets.py WB
```

Browser checks use Node.js and Playwright's Chromium headless shell. Install the matching shell again after updating Playwright. PYTHON selects the interpreter for the browser fixtures. The Fieldwork WB check uses Python Playwright and needs its own matching shell via `python -m playwright install --only-shell chromium`.

Leave BROWSER_CHANNEL unset for routine checks. An explicit channel selects a full browser. On Windows, repeated fresh profiles in some Edge and Chrome versions can cause failed local sign-ins and lock the account. Run channel-specific checks in an isolated test environment.

```powershell
npm install --no-save --package-lock=false playwright
npx playwright install --only-shell chromium
node Test/T_Browser.cjs
node Test/T_Pickers.cjs
node Test/T_Help.cjs
```

For changes to the runtime, check a fresh export in both modes. Change main.py in that export and import it back into Designer. UI example checks omit Scene, Explorer and Network. Check those separately with suitable graphics, disposable data and a controlled service.

Update [the documentation](Docs/README.md) in the same change. Rebuild Help and include both source and output. Keep the existing version for ordinary contributions. Gluonix uses `MAJOR.MINOR.PATCH` and updates it once per approved batch of fixes or upgrades.
