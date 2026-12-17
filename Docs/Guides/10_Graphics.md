# Designer | Get started | Native graphics and Mesa
Only native **Scene** needs OpenGL 3.3 or newer. You can build ordinary interfaces without downloading a graphics pack. The design canvas shows a placeholder. In **Web app**, Scene uses the browser's WebGL 2 support.

## Choose a renderer

Open **Studio** with Ctrl+Shift+P, search for **Graphics manager** and choose **Check**. The result describes the renderer available on the Designer host. Selections apply to the next native application or preview you start.

![Graphics manager showing a successful LLVMpipe check and two cached packs](../Images/Graphics.png)

| Mode | What it does |
| --- | --- |
| Automatic | Try the system OpenGL driver first. If that check fails, try a matching verified Mesa pack. |
| Hardware | Require the system driver and skip the optional Mesa download. |
| Software | Select the managed Mesa LLVMpipe renderer. It uses the CPU and may be slower on large scenes. |

First choose **Studio → Tools & Dependencies** and select **Native Scene** for OpenGL, SciPy and trimesh or **Web Scene** for SciPy and trimesh with WebGL 2. Install in each Python environment where you need the feature. Designer directs unavailable Scene insertion to setup. You can hide unavailable Scene in Preferences. Existing designs keep their Scene data.

If the system renderer is unavailable, **Download Mesa** installs the matching pack on supported hosts. The Graphics manager preference controls whether native apps offer setup. A missing renderer or missing Scene packages can leave a placeholder. Application code that calls 3D methods needs a working Scene.

## Prepare an offline app

Use **Export → Offline Mesa**. The choice is independent of the UI and runtime choice. Choose **Both** when the same folder will travel between platforms. Packs stay compressed during transfer. On demand, the app verifies the matching architecture and files before preparing the driver locally.

| Target | Download | Host requirements |
| --- | --- | --- |
| Windows | About 67 MB | Windows x64, 64-bit Python and the system tar.exe with 7-Zip support |
| Linux | About 59 MB | x86-64 glibc desktop, X11 or XWayland, GLVND with GLX, current X11, XCB, DRM, zstd and C++ runtime libraries |

Use the exported requirements file to install Python dependencies first. An offline Mesa pack covers graphics only. Allow space for the archives and unpacked libraries. Linux testing used Debian 13 with X11. The Linux pack targets desktop installations. Minimal containers may lack the desktop libraries. ARM, 32-bit Python and macOS have no managed pack.

## Cache and updates

Packs are stored in `Gluonix/Graphics` under your user folder or `GLUONIX_HOME/Graphics` when set. **Update** fetches the version pinned by the current Gluonix release. **Remove** asks for confirmation and clears the selected cached version. Stop native applications first if files are in use. Exports retain their own files.

Gluonix checks SHA-256 digests before using downloaded libraries. Windows builds come from [mesa-dist-win](https://github.com/pal1000/mesa-dist-win/releases) and Linux builds from [conda-forge](https://anaconda.org/conda-forge/mesa-llvmpipe). Keep the complete Graphics folder, including Sources.txt, license archives, original dependency packages and any accompanying source archives, when sharing an export. Review the licenses for your distribution.

An existing Windows `NATIVE_MESA` override or a manually installed `Graphics/Mesa` under the Python environment takes precedence in Automatic and Software modes. To use managed packs, remove that override before launching. If setup fails, check Designer Output or the app terminal, then retry the download. A failed check leaves system drivers unchanged.
