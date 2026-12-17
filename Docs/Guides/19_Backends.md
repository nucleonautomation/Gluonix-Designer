# Python UI | Backends | Native windows and browser tabs
UI selects a backend once per Python process. TK is the default. Set the backend before importing concrete toolkit modules, creating controls or inspecting class attributes that resolve a backend.

## Native window

```python
import UI
Root = UI.GUI(Base='TK', Title='Desktop', Width=640, Height=420)
Root.Page(lambda: UI.Label(Root, Left=20, Top=20, Value='Ready').Create())
Root.Start()
```

Tkinter needs a graphical desktop. Window decoration and font metrics depend on the operating system.

## Browser window

```python
import UI
Root = UI.GUI(Base='WB', Title='Web', IP='127.0.0.1', Port=0, HTTPS=False, Width='100%', Height='100%', Use_Client_Area=True)

def _Build():
    Field = UI.Entry(Root, Left=20, Top=20, Width=250).Create()
    Field.Set('This tab has its own input')
Root.Page(_Build)
Root.Start()
```

Port 0 chooses a free port. Open the printed URL in two tabs and type in one field. The other tab should retain its initial text. Page creates a fresh widget tree for each client. Keep per-tab variables inside build. WB runs Python callbacks on the server and sends drawing updates to the browser.

## Files and sessions

GUI.File returns a path on the Python host. In WB the browser supplies file contents and UI stages a local copy. Move data you need to keep to a persistent application folder. Use session APIs for deliberately shared browser-session state. A session can span more than one tab. Keep private tab state in the builder or an application instance.

## Private JSON session files

Browser sessions stay in memory by default. For a WB app that needs persistence across restarts, set `Storage_Path` on UI.GUI to a private directory outside your repository. Use one directory per application. Each session has a separate file in `WebappSessions`. Keep session data JSON-compatible. The files contain user data and token hashes. Restrict access and exclude them from Git, backups shared with others and public exports.

On first use, an existing `WebappSessions.sqlite3` can supply active records. The database stays untouched. The new store writes JSON only. Keep the `WebappSessions.migrated` marker beside the old file to prevent reimport. To start empty, set `Storage_Clear_On_Start=True`. That setting clears stored sessions every time the server starts. A browser must still supply a valid cookie to resume a session.

## Backend settings

On [UI.GUI](../../Help/html/ui-gui.html), switch between TK and WB to inspect available methods and defaults. The reference lists configuration keys as declared, including compatibility settings. An option appearing on both backends does not guarantee identical operating-system behavior. Use_Client_Area is enabled for Gluonix WB windows to measure the browser view without native window decorations.
