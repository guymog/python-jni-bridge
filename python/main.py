"""The app's entry point: the script that PyInstaller packages into App.exe.

Starts Java with the engine DLL loaded and runs the DLL's function on several inputs,
printing each result. An input the DLL rejects is reported and skipped; Java is closed at
the end, even after an error. The file locations come from config.py.

Run from source:
    python python/main.py
"""

from config import ENGINE_DLL, ENGINE_JAR
from engine_client import EngineClient, EngineRequestError

if __name__ == "__main__":
    client = EngineClient(str(ENGINE_JAR), str(ENGINE_DLL))
    inputs = (list(range(8)), [1, 2])
    try:
        for values in inputs:
            try:
                print(client.run(*values))
            except EngineRequestError as error:  # Java and the DLL are still usable
                print(f"Skipped {values}: {error}")  # report it and continue
    finally:
        client.close()
