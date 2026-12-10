### C1 Integer Overflow and Signed/Unsigned Conversion

- Check implicit sign conversions: before assigning a signed integer to an unsigned type, first check whether it is negative; before assigning `size_t` to `int`, check for length truncation.
- For addition, subtraction, and multiplication, perform saturation checks before the operation or use a safe integer library, to prevent unsigned wraparound and the undefined behavior of signed overflow.
- Pay special attention to `malloc` or index arithmetic involving `size_t`; confirm the computed value will not become extremely small due to overflow, which would subsequently under-allocate the buffer.
- Implicit conversions with no actual effect may use the implicit type directly; do not write redundant explicit casts.

### C2 Memory Allocation and Release

- Strictly check whether `malloc`/`free`, `new`/`delete`, `new[]`/`delete[]` (or custom allocation interfaces) are paired correctly.
- Ensure that memory allocated on exception paths (`goto`, `return`, `throw`) is released, eliminating memory leaks.
- Prefer RAII or smart pointers to manage ownership, and clearly define the ownership and lifetime of each block of memory.

### C3 Array, String, and Buffer Boundaries

- In addition to conventional out-of-bounds indexing, focus on reviewing string and formatting functions; the use of dangerous functions without the `_n` variants (`strcpy`, `strcat`, `sprintf`, `gets`) is prohibited.
- Mandate the use of length-limited interfaces such as `strncpy` (note that it does not automatically append `\0`), `snprintf`, and `strlcpy`.
- Check whether the return value of `snprintf` is handled: the return value may be larger than the buffer size, which means truncation occurred.
- Format strings must not come from external input, to prevent format string vulnerabilities.

### C4 Pointer Validity

- Check for null (`nullptr`/`NULL`) before dereferencing a pointer.
- Immediately set the original pointer to null after memory or an object is released, to prevent dangling pointers from being misused by subsequent logic.
- Check whether a function returns the address of a stack-local variable.
- Review smart pointer usage to avoid memory leaks caused by `std::shared_ptr` circular references.

### C5 Strict Aliasing, Alignment, and Endianness

- Reading memory through pointer casts (for example, casting `uint8_t*` to `uint32_t*`) is prohibited; this violates strict aliasing rules and causes undefined behavior at high optimization levels.
- Communication protocol packets must not be `memcpy`'d directly into struct fields; explicit byte-order conversion functions or macros must be used.
- Check whether structs are packed as needed (`#pragma pack`), and pay attention to padding holes produced by alignment.
- Comparing structs that cross a network or storage boundary directly with `memcmp` is prohibited; garbage values in padding holes will cause misjudgment.

### C6 C/C++-Specific Pitfalls

- Inserting or deleting elements while iterating an STL container invalidates iterators; after deletion, the returned new iterator must be received and used instead.
- Before using `vector::operator[]`, ensure the index is less than `size()`, or use `at()` instead.
- Beware of initialization order problems for global/static objects across translation units; they must not depend on each other.
- Allocating oversized local variables on the stack is prohibited; use heap allocation or static storage instead to prevent stack overflow.
- Signal handlers and interrupt service routines must not call non-async-signal-safe functions (such as `printf`, `malloc`, `new`, locking); global flags modified by an interrupt from a signal should use `volatile sig_atomic_t`.
