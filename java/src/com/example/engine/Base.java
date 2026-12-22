package com.example.engine;

/**
 * Base class for different DLL implementations.
 * Each DLL should have its own subclass of Base that implements the run method.
 */
public abstract class Base
{
    /** Loads the DLL. The path must be absolute. */
    public Base(String absoluteDllPath)
    {
        System.load(absoluteDllPath);
    }

    /**
     * Runs the DLL's function on the input.
     * If the DLL needs a fixed number of inputs, check input.length before calling it and throw
     * IllegalArgumentException if it is wrong: native code may crash the whole process instead.
     */
    public abstract double[] run(double[] input);
}
