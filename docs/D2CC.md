# d2cc

English · [Русский](ru/D2CC.md)

d2cc compiles C to [D2IR](D2IR.md). Clang reads the source. The `d2_backend` library takes over at LLVM IR, so you can also supply your own modules.

## Building the compiler

Use CMake 3.20+, a C++17 compiler and LLVM 21+ with headers and the Core, IRReader, Linker, TransformUtils and BitWriter libraries. Use the same major version of Clang for libc and your C files.

- Set `CLANG` if `clang` isn't on your `PATH`.
- Set `LLVM_DIR` to the directory containing `LLVMConfig.cmake`. Task also checks `.local/llvm/lib/cmake/llvm`, the Homebrew installations of `llvm@21` and `llvm` and the CMake search path.

From the repository root, build and run the [sensor example](../examples/d2/guest.c).

```sh
task build
task cc -- examples/d2/guest.c -o build/guest.d2 --listing build/guest.txt --ir build/guest.ll
luajit examples/d2/host.lua build/guest.d2
```

### Building without Task

These commands work in the repository or the unpacked [D2 SDK](../core/compiler/README.md).

```sh
cmake -S core/compiler -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --config Release --target d2cc --parallel 4
cmake --install build/native --config Release --prefix build/d2-sdk
build/d2-sdk/bin/d2cc examples/d2/guest.c -o build/guest.d2
luajit examples/d2/host.lua build/guest.d2
```

On Windows the executable is `d2cc.exe`. CMake puts the compiler in `bin/` and `d2_vm.h`, `include/`, `libc.bc` and `libc-int.bc` in the adjacent `sdk/` directory. Pass `--sdk path` to use another SDK. When preparing LLVM IR yourself, define `__D2CC__=1` as the C driver does, so the headers can reserve device buffers.

Set the CMake variable `D2_SDK_EXTENSIONS` to add headers and I/O implementations. Each installation includes the base SDK. The shared libraries you need depend on your LLVM build. Install Clang separately.

## Linking modules

Mix C, LLVM IR (`.ll`) and bitcode (`.bc`) in one command. For C, the driver accepts `-I`, `-D`, `-U`, `--clang` and `-O0` to `-O3`. The default is `-O1`. Clang vectorization, loop unrolling and floating-point contraction are disabled.

```sh
task cc -- -c examples/d2/guest.c -o build/guest.bc
task cc -- build/guest.bc -o build/guest.d2 --listing build/guest.txt
```

| Option | Effect |
| --- | --- |
| `-c` | Write one translation unit as bitcode. Only the final link needs `main` and external definitions. The driver reads `.ll` and `.bc` directly |
| `--ir` | Save linked LLVM IR before lowering, even if D2IR translation fails |
| `--listing` | Write the SHA-256 of the .d2 file, functions, register types, instructions and available source locations. Use the same name with a .lst extension for automatic lookup in Standalone |
| `-nostdlib` | Skip the final import of required definitions from the selected SDK's `libc.bc` |
| `--ram`, `--stack` | Set guest RAM and reserved C stack space in bytes |
| `--no-printf-float` | Link `libc-int.bc` to save space if `printf` only needs text and integers. Float and double arithmetic still work |

The driver forwards `-fcommon`, `-fwrapv`, `-fno-strict-aliasing` and `-Wno-error=implicit-int` on request. Use `-ffile-prefix-map=from=to` to remove local paths from `__FILE__` and debug data.

Input and output paths must be distinct. The driver writes each output to a temporary file before replacing the destination. A failed translation leaves your previous `.d2` in place.

## Inside the backend

Clang uses `i386-unknown-none` for C type sizes and alignment. The backend reads the module through the LLVM C++ API.

| Source | Responsibility |
| --- | --- |
| [Driver](../core/compiler/src/main.cpp) | Parse options, invoke Clang directly, read IR and bitcode, check external types, link with `llvm::Linker` and write files |
| [API](../core/compiler/include/d2cc/backend.hpp) and [preparation](../core/compiler/src/backend.cpp) | `d2cc::compile(llvm::Module&, Options)` takes a mutable module and returns bytes, a listing and counters. It verifies the module, drops unreachable blocks and promotes eligible locals |
| [Layout](../core/compiler/src/data.cpp) | Assign addresses with `llvm::DataLayout`, apply relocations and reserve zeroed data, device buffers and stack |
| [Lowering](../core/compiler/src/lower.cpp) | Resolve labels and branches. Read all PHI sources on an edge before overwriting any of them, including cyclic swaps |
| [Scalars](../core/compiler/src/scalar.cpp), [i32 pairs](../core/compiler/src/wide.cpp), [memory](../core/compiler/src/memory.cpp), [calls](../core/compiler/src/calls.cpp) | Translate operations and calls. Diagnostics identify the function and unsupported instruction |
| [Registers](../core/compiler/src/registers.cpp) | Compute liveness to a fixed point, build the interference graph, coalesce copies, reserve contiguous arguments and remove redundant jumps |
| [Spills](../core/compiler/src/spills.cpp) | Estimate access cost with loop weights, allocate frame slots, insert loads and stores and retarget jumps |
| [Encoding](../core/compiler/src/encode.cpp) | Check operands, signatures and limits, then write little-endian bytes and a listing. [CMake](../core/compiler/cmake/ISA.cmake) reads opcodes and fields from [isa.lua](../core/vm/isa.lua) |

Only compile trusted IR and bitcode. The VM validates the resulting image independently at load time.

## Numeric conversions and indirect calls

[D2IR v4](D2IR.md) adds instructions used by `float`, math functions and `setjmp`. Float arithmetic rounds after each operation. Loads and stores use `fvalue` and `fbits`. C promotes floats passed through `...` to double.

For a scalar `llvm.is.fpclass` with a constant mask, d2cc emits comparisons using the normal range of the source type. The sign of a reciprocal distinguishes signed zero when needed. The VM canonicalizes NaN and cannot distinguish signaling NaNs.

`fptosi.sat` and `fptoui.sat` up to 32 bits clamp to the destination range and map NaN to zero. Ordinary conversions retain the `dtoi` range check.

If only a branch or `select` uses an `icmp` or `fcmp`, the compiler can branch directly. It swaps outcomes as needed for unordered comparisons, including `i64` selections. A `switch` with ten or more cases uses a tree of unsigned comparisons and preserves PHI moves.

For a single access, the backend can fold a signed 30-bit constant offset into a load or store. `load8s` and `load16s` sign-extend to 32 bits. The VM checks the address.

An indirect call needs a matching function signature in the linked image. If no implementation exists, the backend emits `trap 2` at the call site. This lets a program keep an unused pointer to an optional driver. A missing direct call fails at link time.
