# Designer | Get started | Agent access with MCP

An MCP client can inspect the current project and navigate the open Designer on TK or WB. Give it edit access to build screens and write Python in the same tabs you use. Access starts **off**.

## Connect a client

1. For a source checkout, install the [standard requirements](02_Install.md) and run `python -m pip install "mcp>=1.23,<3"` with the Python interpreter the client will use. For a published release, use `python -m pip install "GluonixDesigner[agent]==10.1.0"`. The normal Designer and exported apps do not require MCP.
2. Open the project in Designer. Choose **Studio + → Agent access** and select a permission level. Check the MCP indicator in the lower left.
3. In your agent client, add a local **stdio** server. Use an absolute Python executable, the Gluonix source folder as the working directory and the arguments shown below. Replace the example paths for your installation. The client launches the server. No URL or browser sign-in is required.
4. Ask the agent to inspect the open screen, explain its controls and select one by name. Check the selection and the operation name in Output before granting more access.

```json
{
  "mcpServers": {
    "gluonix": {
      "command": "C:/Example/Python/python.exe",
      "cwd": "C:/Example/Gluonix",
      "args": ["-B", "-m", "App.A_MCP"]
    }
  }
}
```

Clients use different configuration formats. For a Designer installation built with the `agent` extra, use the installed `GluonixAgent` command with no arguments. Keep the client and Designer on the same computer and operating system account.

## Choose access

| Level | What a connected client can do |
| --- | --- |
| Inspect and navigate | Read project screens, properties and unsaved Python, list widget options, check design issues, select widgets and open Design, Code or Split. |
| Edit | Also open a new project tab, add screens, add or edit controls, remove unlocked leaf controls, edit bindings and replace Python source. Normal recovery and configured autosave still apply. |
| Edit and save | Also save through Designer. A new project creates a new folder under the configured projects folder. A name collision or external change requires review in Designer. |

**Use only trusted local clients.** While access is enabled, processes that can read the current account's `~/.gluonix/agent.json` can connect to the local Designer. Keep this temporary access file private. The most recently enabled window receives connections. An agent provider may receive any project data its client reads. To work without sharing existing sources, start with an empty project and disable independent file and shell access in the client.

Select the **MCP** indicator and choose **Disconnect agent** to revoke access. Switching to a different project manually or closing Designer also ends access. A new project created by the agent becomes its active tab. Reconnect explicitly to work on another existing project.

## Build and check

Try asking the agent to create a counter with an Add button, a Reset button and a label. Ask it to inspect and audit the result before saving. Each accepted screen edit appears on the canvas and creates one undo step. Updates use the revision returned by Designer. If you edit during a request, ask the agent to inspect again before retrying. Finish any open dialog or pending property edit first.

Use **Live property updates** for supported visual changes in an explicitly started [preview](10_Debug.md). New widgets, structural changes and Python require a fresh Run. Agent saves do not restart your preview. Review generated Python before you run it.

The server has no shell, package installation, source-tree browsing, Git, build, deployment or Run tool. It cannot simulate runtime clicks. The design audit checks static references, handlers and layout bounds. Exercise the app to check behavior.

## Tool reference

| Tool | Purpose |
| --- | --- |
| `inspect_designer` | Read the current revision and screen. Request an exact source name to read its Python. |
| `widget_catalog` | List available kinds or inspect defaults and editable fields. |
| `navigate` | Open a screen and optionally select a widget by full path. |
| `new_app` | Open a blank Main screen in another tab. |
| `edit_screen` | Apply one batch of properties, widgets, events and optional screen Python. Create parent paths first. Removing a widget keeps its Python. |
| `edit_source` | Replace one listed Python buffer after a syntax check. |
| `audit_design` | Review routes, missing handlers and potential clipping at different window sizes. |
| `undo_edit` | Reverse the last agent edit if no other edit intervened. |
| `save_app` | Save the active project with explicit save access. |
