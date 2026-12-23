# python-jni-bridge

Python starts one long-lived Java process and sends it any number of inputs over stdin.
Java passes each input to a function in a JNI DLL and writes the result to stdout.
Starting Java once, instead of for every input, avoids the JVM's start-up time on each call.

```
python/      the app: main.py (entry point), engine_client.py (talks to Java), config.py (file locations)
java/src/    the Java process (packed into engine.jar)
native/      stub DLL source, for testing without the real DLLs
installer/   Inno Setup script
downloads/   everything needed to build offline (JDK 8, g++, Inno Setup, VS Code extensions)
build/       generated, see below
```

## The app folder (build/stage)

All builds go into `build/stage`, which has the same layout as the installed app:

```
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
- The JDK 8 and WinLibs g++ in `downloads` (their folder names are written in
  `.vscode/tasks.json`, `.vscode/settings.json` and `.vscode/c_cpp_properties.json`;
  update them there when changing versions).
- Python 3.14.11 with a project virtual environment that has PyInstaller:
  ```powershell
  py -3.14 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r python\requirements-build.txt
  ```
  Offline, install from wheels downloaded beforehand into `downloads\wheels`:
  ```powershell
  .venv\Scripts\python.exe -m pip download -r python\requirements-build.txt -d downloads\wheels
  .venv\Scripts\python.exe -m pip install --no-index --find-links downloads\wheels -r python\requirements-build.txt
  ```
  The first command runs on a PC with internet, the second on the PC without it.
- VS Code with the extensions listed in `.vscode/extensions.json`. VS Code offers to install
  missing ones; to see them, type `@recommended` in the Extensions view. Offline, install the
  `.vsix` files from `downloads/vscode extensions` (Extensions view, ⋯ → Install from VSIX…),
  Language Support for Java first.

## Code style

Python is checked and formatted by Ruff (rules in `ruff.toml`): VS Code formats each file and
sorts its imports on save, and shows rule violations as you type. Pylance checks types.

## Building (VS Code tasks)

Run tasks from Terminal → Run Task… (build tasks also from Ctrl+Shift+B).

| Task | When | Result |
|---|---|---|
| Set up stage (Java runtime) | Once, or after deleting `build` | `build/stage/engine/` and `build/stage/runtime/` |
| Build engine JAR | After changing Java code | `build/stage/engine/engine.jar` |
| Build App.exe | After changing Python code | `build/stage/App.exe` and `build/stage/lib/` |
| Build stub DLL | Only when testing with the stub | `build/stage/engine/engine.dll` |

The real DLLs are already compiled: copy them into `build/stage/engine` by hand.

**Build engine JAR** packs what VS Code has already compiled into `build/classes`.
Saving a `.java` file only compiles what changed, so after deleting `build` (or if the JAR is
missing classes), run **Rebuild All** from the Java Projects view's ⋯ menu first.

**Build App.exe** runs the PyInstaller task first, into `build/work`, then copies `App.exe` and
`lib` into `build/stage` and deletes `build/work`.
Close the app before building: a running `App.exe` cannot be replaced.

### Running

- From source: `.venv\Scripts\python.exe python\main.py` (uses the JAR, DLLs and runtime in
  `build/stage`, so Python changes need no build).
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

- `EngineRequestError`: Java or the DLL rejected that request (an `ERR` reply). Java keeps
  running, so the client can still be used.
- `RuntimeError`, `OSError` or `ValueError`: Java stopped or broke the protocol. The client is
  closed; create a new one.

## Protocol

One UTF-8 line each way:

| Python sends | Java replies |
|---|---|
| `LOAD <absolute DLL path>` | `READY <dll name>` |
| `RUN v1,v2,...` | `OK v1,v2,...` |
| (anything that fails) | `ERR <message>` |
| closes stdin | Java exits |

## Adding a real DLL

Each DLL gets its own subclass of `Base` in `java/src/com/example/engine`, like `Child`:

1. Its `native` method must match the DLL's exported function:
   `Java_<package>_<class>_<method>`, with dots replaced by underscores,
   e.g. `Java_com_example_engine_Child_nativeRun`.
2. Its `run` checks the number of inputs and calls the native method.
3. Add a `case "<file name>.dll":` for it in `Main.load`.

The DLL must be 64-bit and work with Java 8. Any DLLs it depends on must also go in `engine/`.
It must not print to stdout, which carries the replies; Java cannot redirect native output.

## Installer

`installer/app.iss` packs all of `build/stage` into `build/installer/AppSetup.exe`.
It is not yet part of the workflow: install Inno Setup (from `downloads`) and compile the
script with it. Before the first release, set the app name, version and a new `AppId` in it.
