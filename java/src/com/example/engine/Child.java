package com.example.engine;
    
/**
 * Implementation of the Base class for the child DLL.
 * The DLL's exported name is derived from this package, class and method:
 * Java_com_example_engine_Child_nativeRun. Renaming any of them breaks the link.
 */
public class Child extends Base {
    
    public Child(String dllPath)
    {
        super(dllPath);
    }

    private native double[] nativeRun(double[] input);

    @Override
    public double[] run(double[] input)
    {
        if (input.length != 8) throw new IllegalArgumentException("expected 8 inputs, got " + input.length);
        return nativeRun(input);
    }
}
