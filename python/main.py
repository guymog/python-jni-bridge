"""The app's entry point: the script that PyInstaller packages into App.exe.

Starts Java with the engine DLL loaded and runs the DLL's function on several inputs,
printing each result. An input the DLL rejects is reported and skipped; Java is closed at
the end, even after an error. The file locations come from config.py.

Run from source:
    python python/main.py
"""

import logging
import sys

from config import ENGINE_DLL, ENGINE_JAR
from engine_client import EngineClient, EngineRequestError

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    # Set up logging here, not at import time, so importing this module changes nothing.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stdout,  # the default is stderr, which shows in the same console
    )
    client = EngineClient(str(ENGINE_JAR), str(ENGINE_DLL))
    inputs = (list(range(8)), [1, 2])
    try:
        for values in inputs:
            try:
                print(client.run(*values))  # the results are the program's output
            except EngineRequestError as error:  # Java and the DLL are still usable
                logger.warning("Skipped %s: %s", values, error)  # report it and continue
    finally:
        client.close()
