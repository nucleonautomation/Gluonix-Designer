# Designer | Troubleshooting | Debug a running project
Choose **Problems** in the lower panel. Click a diagnostic to open the affected file and line. **F8** and **Shift+F8** move between findings. The list combines project syntax problems with active file diagnostics and the latest type check. Choose **Check all files** for background Python checks. **Project validation** also checks images and named handlers. Static checks can miss dynamic references.

![Web Designer showing line two selected in Code after opening a syntax error in Problems](../Images/Workbench_Problems.png)

## Follow a button click

1. Open the handler in **Code**. Click the line number beside an executable statement, or place the caret there and press **F9**. A red dot marks the breakpoint. Click again to remove it. For a condition, choose **Breakpoint options** in Studio and enter a comparison such as `Count >= 3`. **Break from hit** skips earlier hits. **Log message** prints your message and the hit count and lets execution continue.
2. Choose **Debug** and open **Debug controls**. Choose **Settings** and **Debug settings**. **Watch expressions** accepts comma-separated names and indexes such as `Count, Items[0], Root.State["Total"]`. **Break on exceptions** can pause even when your program catches the exception.
3. Stop an ordinary preview. In **Settings** → **Run & Debug**, choose **Native** or **Web app** and save. Press **F5** or open the lower **Debug** panel and choose **Start debugging**. Click the button in the preview. Designer opens the file and pauses before the marked statement runs.
4. Select a stack frame to see its variables. Click a list, tuple or dictionary to inspect entries. In **Debug console**, enter a name, index or comparison. An assignment such as `Count = 4` changes an existing local to a Python literal where supported by the interpreter. A change affects the running program. Calls and arbitrary statements are unavailable.
5. **F10** steps over a statement. **F11** follows a project call. **Shift+F11** returns to the caller. **F5** continues. **Stop** ends the process.

In Web Designer you can press **F5** as soon as the workspace opens. You do not need to click inside Code first. Close Settings or any other open dialog before starting the debugger.

While paused, use the buttons at the top of the **Debug** panel to continue, step or run to the cursor. In a narrow panel, open **Debug controls** for the full list. The triangle at the top right also continues a breakpoint. The **Pause** button on a running preview suspends the whole preview process. Resume it before using the debugger.

![Designer stopped on line 7 with Count equal to 3 and stepping controls in the Debug panel](../Images/Debugger_Breakpoint.png)

In **Debug controls** → **Settings**, **Function breakpoints** accepts comma-separated Python function names. **Exception filter** limits exception stops to the given exception class names. While paused, put the caret on an executable line and choose **Run to cursor**. An earlier breakpoint or exception can interrupt the run.

The paused line shows a short value preview. An asterisk marks a value that changed since the previous inspection of that stack. **Debug** also shows thread snapshots. Stepping controls the traced preview thread.

You can change breakpoints and watches during the run. Line numbers still refer to the launch snapshot. Restart after editing source. Use one browser tab for debugging. The first session attaches to the debugger and a pause blocks the preview's UI thread. Use Studio commands if a browser reserves a function key.

## Monitor a running preview

Choose **Profiler** and **Monitor preview** after starting the app. Read process CPU, tracked Python allocations and cumulative time inside project functions. Select a function to open its source. Timings include nested calls and pauses. Tracing adds overhead, so turn it off with **Stop monitoring** when finished.

Open **Events log** for recent callbacks and their durations. Click a control in the preview and open **State** to inspect the selected widget, its available properties, application state and screen state. **Show picked widget in Design** locates that control. A click still runs its usual handler. Long values and large collections are shortened.

## Attach to a running preview

From the project that owns an ordinary preview, set breakpoints and choose **Attach debugger** in the **Debug** panel or Studio. Only code that runs after attachment can stop. To debug **On_Start**, stop the current preview and launch with **F5**. For another Designer instance of the project, stop the main preview and choose **Running previews**, then **Attach** beside the instance. It becomes the main preview. Attachment takes over standard input. Use this with previews that are not waiting for console input.

The debugger traces the preview thread and new Python threads. A pause shows the process ID, the paused thread and available project frames on other threads. Select a snapshot to visit its source. Stepping applies to the paused thread. Other threads can continue and a second breakpoint may wait for the first to resume. Existing worker threads, arbitrary external processes and child processes created by project code are outside this attachment.

## Update running code

Use **Inspect selected widget** to open live values in State for a widget selected in Design. Monitoring adds overhead. Stop it after inspection.

Choose **Reload Python functions** in an ordinary preview and confirm **Apply current Python**. This includes unsaved changes. Only body edits to ordinary, top-level functions can be applied. Designer checks the update before changing registered functions. Future calls use the replacement bodies. Existing calls may finish with the previous code. Startup code stays untouched and state is retained. Restart for changed parameters, decorators, classes, template code, new functions or file changes. Check Output for a rejected request. Restart before debugging if your editor and preview line numbers differ.

## Output and input

Use **Output** to return to printed messages. Click a highlighted traceback location to open that project file. In an ordinary preview **Input** in Output or **Preview input** in Studio sends one line to the running application's standard input, for example to answer `input()`. The debugger uses that input channel in debug mode.

**Restart preview on save** replaces the current project's preview with a fresh run on save. Unsaved runtime state ends with that process. Use it only for a trusted project. Review imported Python first. Converted database projects ask you to type RUN before the first execution in that tab.
