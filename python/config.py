"""Locations of the files the app needs, all inside one app folder.

The layout is the same in development and when installed:

    <app folder>/
        App.exe                 (only when packaged with PyInstaller)
        engine/engine.jar
        engine/engine.dll
        runtime/bin/java.exe    (the bundled Java 8 runtime)

The app folder is:
    - packaged with PyInstaller: the folder that contains the exe;
    - run from source: build/stage, next to this project's python folder.
"""

import sys
from pathlib import Path


def _find_app_dir() -> Path:
    """Return the app folder: see the module docstring."""
    if getattr(sys, "frozen", False):
        # PyInstaller sets sys.frozen; sys.executable is then the app's own exe.
        return Path(sys.executable).resolve().parent
    # __file__ == config.py
    # This file is in python/, so the project folder is one level up.
    return Path(__file__).resolve().parent.parent / "build" / "stage"


APP_DIR = _find_app_dir()
JAVA_EXE = APP_DIR / "runtime" / "bin" / "java.exe"
ENGINE_JAR = APP_DIR / "engine" / "engine.jar"
ENGINE_DLL = APP_DIR / "engine" / "engine.dll"


if __name__ == "__main__":
    print(_find_app_dir())
