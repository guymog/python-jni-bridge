# python-jni-bridge

Python starts one long-lived Java process and sends it any number of inputs over stdin.
Java passes each input to a function in a JNI DLL and writes the result to stdout.
Starting Java once, instead of for every input, avoids the JVM's start-up time on each call.

```text
python/      the app: main.py (entry point), engine_client.py (talks to Java), config.py (file locations)
java/src/    the Java process (packed into engine.jar)
native/      stub DLL source, for testing without the real DLLs
installer/   Inno Setup script
assets/      app.ico: the icon of App.exe (and its shortcut and taskbar button) and of the installer
downloads/   everything needed to build offline: JDK 8, g++, Inno Setup,
             python/ (installer and wheels), vscode/ (installer and extensions)
build/       generated, see below
```

## The app folder (build/stage)

All builds go into `build/stage`, which has the same layout as the installed app:

```text
build/stage/
    App.exe, lib/          the Python app (PyInstaller)
    engine/engine.jar      the Java code
    engine/*.dll           the DLLs Java loads
    runtime/               the Java 8 runtime (copied from the JDK in downloads)
```

`config.py` finds these files relative to `App.exe`, or, when run from source, in `build/stage`.
Neither needs Java to be installed.

## Requirements

- 64-bit Windows.
- The JDK 8 and WinLibs g++ in `downloads` (their folder names are written in `.vscode/tasks.json`, `.vscode/settings.json` and `.vscode/c_cpp_properties.json`; update them there when changing versions).
- Python 3.14.11 with a project virtual environment that has PyInstaller:
  
  ```powershell
  py -3.14 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r python\requirements-build.txt
  ```

  Offline, install from wheels downloaded beforehand into `downloads\python\wheels`:
  
  ```powershell
  .venv\Scripts\python.exe -m pip download -r python\requirements-build.txt -d downloads\python\wheels
  .venv\Scripts\python.exe -m pip install --no-index --find-links downloads\python\wheels -r python\requirements-build.txt
  ```

  The first command runs on a PC with internet, the second on the PC without it. `downloads\python` also has the Python installer and a `README.txt` with the offline commands.
- Inno Setup 7, installed for all users from `downloads` (its compiler is expected at `C:\Program Files\Inno Setup 7\ISCC.exe`, set in `.vscode/settings.json`).
- VS Code with the extensions listed in `.vscode/extensions.json`. VS Code offers to install missing ones; to see them, type `@recommended` in the Extensions view. Offline, install the `.vsix` files from `downloads/vscode/extensions` (Extensions view, ⋯ → Install from VSIX…), Language Support for Java first.

## Code style

Python is checked and formatted by Ruff (rules in `ruff.toml`): VS Code formats each file and sorts its imports on save, and shows rule violations as you type. Pylance checks types.

## Building (VS Code tasks)

Run tasks from Terminal → Run Task… (build tasks also from Ctrl+Shift+B).

| Task                        | When                                          | Result                                           |
| --------------------------- | --------------------------------------------- | ------------------------------------------------ |
| Set up stage (Java runtime) | Once, or after deleting `build`               | `build/stage/engine/` and `build/stage/runtime/` |
| Build engine JAR            | After changing Java code                      | `build/stage/engine/engine.jar`                  |
| Build App.exe               | After changing Python code                    | `build/stage/App.exe` and `build/stage/lib/`     |
| Build stub DLL              | Only when testing with the stub               | `build/stage/engine/engine.dll`                  |
| innosetup: compile script   | To make the installer, after the builds above | `build/installer/AppSetup.exe`                   |

The real DLLs are already compiled: copy them into `build/stage/engine` by hand.

**Build engine JAR** packs what VS Code has already compiled into `build/classes`. Saving a `.java` file only compiles what changed, so after deleting `build` (or if the JAR is missing classes), run **Rebuild All** from the Java Projects view's ⋯ menu first.

**Build App.exe** runs the PyInstaller task first, into `build/work`, then copies `App.exe` and `lib` into `build/stage` and deletes `build/work`. Close the app before building: a running `App.exe` cannot be replaced.

### Running

- From source: `.venv\Scripts\python.exe python\main.py` (uses the JAR, DLLs and runtime in `build/stage`, so Python changes need no build).
- Packaged: `build\stage\App.exe`.

## Using the engine from Python

```python
from config import ENGINE_DLL, ENGINE_JAR
from engine_client import EngineClient, EngineRequestError

client = EngineClient(str(ENGINE_JAR), str(ENGINE_DLL))
try:
    try:
        result = client.run(1, 2, 3, 4, 5, 6, 7, 8)  # -> list[float]
    except EngineRequestError as error:
        print(f"Input rejected: {error}")  # the client can still be used
finally:
    client.close()
```

- `EngineRequestError`: the request was rejected, so the client can still be used. Either Python
  rejected it before sending (a value is NaN or infinite), or Java or the DLL did (an `ERR` reply).
- `TypeError`: a value is not a number; nothing was sent, and the client can still be used.
- `RuntimeError`, `OSError` or `ValueError`: Java stopped or broke the protocol. The client is closed; create a new one.

### Messages and the console

- `engine_client` reports through `logging` (`logging.getLogger(__name__)`) and never sets it
  up; the app does, once at start-up (`logging.basicConfig` in `main.py`), and so decides where
  messages go and which levels are shown.
- Java writes its errors to the app's console (`stderr=None` in `Popen`). Stack traces appear
  only for unexpected errors: a rejected input (`IllegalArgumentException`) only gets its `ERR`
  reply, so a long run with many rejected inputs does not flood the console.
- Java has no window of its own: it joins the app's console. A `--windowed` build (no console)
  must put `creationflags=CREATE_NO_WINDOW` back, and should send Java's stderr to a log file.

## Protocol

One UTF-8 line each way:

| Python sends               | Java replies       |
| -------------------------- | ------------------ |
| `LOAD <absolute DLL path>` | `READY <dll name>` |
| `RUN v1,v2,...`            | `OK v1,v2,...`     |
| (anything that fails)      | `ERR <message>`    |
| closes stdin               | Java exits         |

## Adding a real DLL

Each DLL gets its own subclass of `Base` in `java/src/com/example/engine`, like `Child`:

1. Its `native` method must match the DLL's exported function:
   `Java_<package>_<class>_<method>`, with dots replaced by underscores,
   e.g. `Java_com_example_engine_Child_nativeRun`.
2. Its `run` checks the input and calls the native method. It rejects bad input (such as the
   wrong number of values) by throwing `IllegalArgumentException`: that input then gets an `ERR`
   reply without a stack trace. Any other exception also prints its stack trace to the console,
   for every input it happens to.
3. Add a `case "<file name>.dll":` for it in `Main.load`.

The DLL must be 64-bit and work with Java 8. Any DLLs it depends on must also go in `engine/`.
It must not print to stdout, which carries the replies; Java cannot redirect native output.

## Installer

`installer/app.iss` packs all of `build/stage` into `build/installer/AppSetup.exe`, so build everything the app needs first (the stage must be complete, including the real DLLs).

**innosetup: compile script** comes from the Inno Setup extension, so the project has no task of its own for it.
Run it from Terminal → Run Task…, Ctrl+Shift+B, or Shift+Alt+B; errors and warnings in `app.iss` are shown in the editor.
It always compiles `installer/app.iss`, whichever file is open (the `innosetup.scriptPath` setting).

The installer:

- installs for the current user by default (no admin rights), into `%LOCALAPPDATA%\Programs\<app name>`; it asks at the start, and all users (in Program Files) needs admin rights;
- adds a Start menu folder with the app and its uninstaller; the app starts in its install folder;
- on uninstall, deletes the install folder and the Start menu folder completely, including files created after installation, so nothing of the app is left.
- If the app ever stores settings or logs elsewhere (AppData, the registry), add them to `[UninstallDelete]` too.

For each release, raise `AppVersion` in `app.iss`. Never change its `AppId`: Windows uses it to recognize the installed app for upgrades and uninstall.
