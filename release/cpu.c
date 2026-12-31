/* Ends with 3 when the processor has everything clang's -march=x86-64-v3 may use and Windows keeps the wide registers.
 * setup.py builds and runs it before it builds the game; Windows itself has no question for FMA, BMI, LZCNT and MOVBE. */
#include <cpuid.h>
#include <immintrin.h>

__attribute__((target("xsave"))) static unsigned os(void) { return (unsigned)_xgetbv(0); }

int main(void)
{
    unsigned a, b, c, d;
    const unsigned need = 1u << 0 | 1u << 9 | 1u << 12 | 1u << 13 | 1u << 19 | 1u << 20 | 1u << 22 | 1u << 23
                        | 1u << 27 | 1u << 28 | 1u << 29;    /* SSE3, SSSE3, FMA, CX16, SSE4.1, 4.2, MOVBE, POPCNT, OSXSAVE, AVX, F16C */
    if (!__get_cpuid(1, &a, &b, &c, &d) || (c & need) != need || (os() & 6) != 6) return 0;
    if (!__get_cpuid_count(7, 0, &a, &b, &c, &d) || (b & 0x128) != 0x128) return 0;     /* BMI1, AVX2, BMI2 */
    if (!__get_cpuid(0x80000001, &a, &b, &c, &d) || (c & 0x21) != 0x21) return 0;       /* LAHF, LZCNT */
    return 3;
}
