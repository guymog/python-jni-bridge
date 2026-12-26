package com.example.engine;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * Long-lived worker: reads one request line from stdin, writes one reply line to stdout (UTF-8).
 *
 * Requests:
 *   LOAD path         load a DLL (absolute path); replaces the current one
 *   RUN v1,v2,...     run the loaded DLL on these values
 * Replies:
 *   READY dllName    the DLL was loaded
 *   OK v1,v2,...      the result of RUN
 *   ERR message       the request failed; the process keeps running
 * The process exits when stdin is closed.
 */
public class Main
{

    /** The loaded DLL, or null if there is none. */
    private static Base base = null;

    public static void main(String[] args) throws IOException
    {
        // Keep stdout for replies; anything else that prints from Java goes to stderr.
        // 'out' stays open until the process exits, so it is never closed explicitly (Windows cleans it up when the process exits, so this is harmless).
        @SuppressWarnings("resource")
        OutputStream out = new FileOutputStream(FileDescriptor.out); // FileDescriptor.out is the process's actual stdout.
        System.setOut(System.err); // System.out is what Java code normally prints to; we make it print to stderr instead (to not interfere with the protocol on stdout).

        BufferedReader reader = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String inputLine;

        while ((inputLine = reader.readLine()) != null)
        {
            String reply;
            try
            {
                reply = handle(inputLine);  // Note: main's try-catch covers every failure in one place (no need to implement try-catches in the methods called by handle()).
            }
            catch (Exception | LinkageError e)
            {
                // LinkageError includes UnsatisfiedLinkError: the DLL cannot be loaded, or does not export the expected function.
                // A rejected input (IllegalArgumentException, which includes NumberFormatException) is expected,
                // and its ERR reply says enough: printing its stack trace too would flood the console in a long run.
                if (!(e instanceof IllegalArgumentException))
                {
                    e.printStackTrace();  // unexpected: print the details to stderr for debugging, but do not crash the process.
                }
                // for stdout (one line: exception type and message, not the stack trace).
                // A reply must stay on one line, whatever an error message contains.
                reply = ("ERR " + e).replaceAll("[\\r\\n]+", " ");
            }
            out.write((reply + "\n").getBytes(StandardCharsets.UTF_8));
            out.flush();
        }
    }

    private static String handle(String inputLine)
    {
        // Split at the first space only (separation between directive and argument), because a path may contain spaces.
        String[] parts = inputLine.split(" ", 2);
        String argument = parts.length == 2 ? parts[1] : "";
        switch (parts[0])  // parts[0] is the directive (LOAD or RUN), argument is the rest of the line (path or values).
        {
            case "LOAD":
                return load(argument);
            case "RUN":
                return run(argument);
            default:
                return "ERR unknown command: " + parts[0];
        }
    }

    private static String load(String dllPath)
    {
        // If loading fails, RUN must not silently use the previous DLL.
        // Note: DLLs loaded in Java stay loaded until the process exits/restarts, so we cannot unload them.
        base = null;  // forget the previous DLL, if any, so RUN will fail until a new one is loaded successfully.

        File dllFile = new File(dllPath);
        if (!dllFile.isFile())
        {
            return "ERR DLL file does not exist: " + dllPath;
        }
        String dllName = dllFile.getName();
        switch (dllName)
        {
            case "engine.dll":
                base = new Child(dllPath);
                break;
            // add more cases here for other DLLs if needed (with different implementations of Base)
            default:
                return "ERR unsupported DLL file: " + dllName;
        }
        return "READY " + dllName;
    }

    private static String run(String values)
    {
        if (base == null)
        {
            return "ERR DLL not loaded yet";
        }
        double[] outputValues = base.run(parse(values));
        if (outputValues == null)
        {
            return "ERR the DLL returned null";
        }
        return "OK " + format(outputValues);
    }

    private static double[] parse(String values)
    {
        if (values.isEmpty())
        {
            return new double[0];
        }
        String[] inputs = values.split(",", -1);  // The -1 keeps trailing empty values, so "1,2," or "1,,2" is an error and not two values.
        double[] inputValues = new double[inputs.length];
        for (int i = 0; i < inputs.length; i++)
        {
            inputValues[i] = Double.parseDouble(inputs[i]);
        }
        return inputValues;
    }

    private static String format(double[] values)
    {
        StringBuilder outputLine = new StringBuilder();
        for (int i = 0; i < values.length; i++)
        {
            if (i > 0)
            {
                outputLine.append(",");
            }
            outputLine.append(values[i]);
        }
        return outputLine.toString();
    }
}
