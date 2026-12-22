// Stand-in for the real DLL: returns each input value multiplied by two.
#include <jni.h>

#include <vector>

extern "C" JNIEXPORT jdoubleArray JNICALL
Java_com_example_engine_Child_nativeRun(JNIEnv *env, jobject, jdoubleArray input) {
    const jsize length = env->GetArrayLength(input);
    std::vector<jdouble> values(static_cast<size_t>(length));
    env->GetDoubleArrayRegion(input, 0, length, values.data());

    for (jdouble &value : values) {
        value *= 2.0;
    }

    jdoubleArray output = env->NewDoubleArray(length);
    if (output == nullptr) {
        return nullptr;  // Java already has a pending OutOfMemoryError.
    }
    env->SetDoubleArrayRegion(output, 0, length, values.data());
    return output;
}
