"""Run functions in a JNI DLL through a long-lived Java process.

Starting Java takes far longer than one call to the DLL,
so the process is started once and then receives any number of inputs.
Python and Java exchange one UTF-8 line each way:

    LOAD <path>       ->  READY <dll name>
    RUN v1,v2,...     ->  OK v1,v2,...
    (any failure)     ->  ERR <message>

Example:
    client = EngineClient(jar_path, dll_path)
    result = client.run(1, 2, 3, 4, 5, 6, 7, 8)
    client.close()
"""

import logging
import math
from contextlib import suppress
from subprocess import PIPE, Popen, TimeoutExpired  # CREATE_NO_WINDOW, DEVNULL
from typing import IO

from config import JAVA_EXE

logger = logging.getLogger(__name__)


class EngineRequestError(RuntimeError):
    """Java rejected one request (an "ERR" reply), e.g. the DLL rejected the input.

    Java keeps running, so the client can still be used. Every other error means Java stopped
    or could not be reached, and the client is closed.
    """


class EngineClient:
    """A running Java process with one DLL loaded.

    Create one object, call run() as often as needed, then call close().
    An "ERR" reply leaves the process running, so run() can be called again.
    Only one thread may use an object at a time.
    """

    def __init__(self, absolute_jar_path: str, absolute_dll_path: str):
        """Start Java and load the DLL.

        Args:
            absolute_jar_path: Full path of the JAR to run (engine.jar).
            absolute_dll_path: Full path of the DLL for Java to load.

        Raises:
            OSError: Java (config.JAVA_EXE) could not be started, or exited before the DLL path
                was sent.
            EngineRequestError: Java could not load the DLL.
            RuntimeError: Java stopped or replied unexpectedly.
            Either way, Java is closed.
        """
        self._java_process: Popen[str] = Popen(
            args=[str(JAVA_EXE), "-jar", absolute_jar_path],
            stdin=PIPE,  # protocol stream: Python sends requests
            stdout=PIPE,  # protocol stream: Java replies, which must never reach the console
            stderr=None,  # Java will use the same stderr as the Python app (which is the console)
            encoding="utf-8",
            # No CREATE_NO_WINDOW: Java joins the app's console (no new window opens).
            # A --windowed app has no console: without the flag, Java opens a console of its own.
            # creationflags=CREATE_NO_WINDOW,
        )
        assert self._java_process.stdin is not None
        assert self._java_process.stdout is not None
        self._stdin: IO[str] = self._java_process.stdin
        self._stdout: IO[str] = self._java_process.stdout
        logger.info("Started Java process with PID %s", self._java_process.pid)
        try:
            self._load(absolute_dll_path)
        except BaseException:  # LOAD failed, close Java
            self.close()
            raise  # re-raise the error currently being handled

    def _send_line(self, line: str) -> str:
        r"""Send one request line to Java and wait for its reply.

        Args:
            line: The complete request, ending in a newline, e.g. "RUN 1,2,3\n".

        Returns:
            The body of Java's reply, without its status word, e.g. "2.0,4.0,6.0".

        Raises:
            EngineRequestError: Java replied "ERR". Java keeps running.
            RuntimeError: Java stopped or replied unexpectedly.
            OSError: Java had already exited when the request was sent.
            ValueError: Java's reply could not be decoded as UTF-8, or the object is closed.
            For RuntimeError, OSError and ValueError, Java is closed.
        """
        try:
            self._stdin.write(line)
            self._stdin.flush()
            reply = self._stdout.readline()  # Optional: add timeout for hung DLLs
        # OSError: Java has exited, so writing to it failed.
        # ValueError: Java's reply is not valid UTF-8 (UnicodeDecodeError),
        # or the object was used after close().
        except OSError, ValueError:
            self.close()
            raise
        if not reply.startswith(("OK ", "READY ", "ERR ")):
            self.close()  # Java stopped (empty reply '') or replied out of turn
            raise RuntimeError(f"Unexpected reply from Java: {reply!r}")
        status, _, body = reply.rstrip("\n").partition(" ")
        if status == "ERR":
            raise EngineRequestError(body)
        return body

    def _load(self, absolute_dll_path: str) -> None:
        """Ask Java to load the DLL, which then becomes the one run() uses.

        Args:
            absolute_dll_path: Full path of the DLL.

        Raises:
            EngineRequestError: The DLL could not be loaded. Java keeps running, with no DLL loaded.
            Others: See _send_line(); for those, Java is closed.
        """
        logger.info("Loaded %s", self._send_line(f"LOAD {absolute_dll_path}\n"))

    def run(self, *args: float) -> list[float]:
        """Run the loaded DLL's function on the given values.

        Args:
            *args: The input values, as separate arguments (what the DLL expects).
                Example: client.run(1, 2, 3), or with a list: client.run(*values).

        Returns:
            The values the DLL returned; an empty list if it returned none.

        Raises:
            EngineRequestError: The input was rejected: by Python, before sending, if a value is
                NaN or infinite; otherwise by Java or the DLL. Java keeps running, so run() can
                be called again.
            TypeError: A value is not a number (nothing is sent; Java keeps running).
            RuntimeError: Java stopped or replied unexpectedly.
            OSError, ValueError: Java had exited, its reply could not be decoded, or the object
                was already closed.
            For RuntimeError, OSError and ValueError, Java is closed; create a new object.
        """
        if not all(map(math.isfinite, args)):
            raise EngineRequestError(f"non-finite input argument: {args}")
        output_line = self._send_line(f"RUN {','.join(map(str, args))}\n")
        return [float(value) for value in output_line.split(",")] if output_line else []

    def close(self) -> None:
        """End the Java process, whatever state it's in.

        Closing Java's input makes it exit; if it has not exited after 5 seconds, it is killed.
        Safe to call more than once. The object cannot be used afterwards.
        """
        with suppress(OSError):  # OSError: Java has already exited
            self._stdin.close()  # Java sees the end of its input and exits
        try:
            self._java_process.wait(timeout=5)
        except TimeoutExpired:
            self._java_process.kill()  # Java is stuck, so force it to end
            self._java_process.wait()
        self._stdout.close()
