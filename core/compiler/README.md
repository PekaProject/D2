# D2 SDK

English · [Русский](https://github.com/PekaProject/D2/blob/main/core/compiler/README.ru.md)

The [C](https://github.com/PekaProject/D2/blob/main/examples/d2/guest.c) and [Lua](https://github.com/PekaProject/D2/blob/main/examples/d2/guest.lua) examples read a sensor on port 256, subtract the reading from 100 and send the difference to port 257.

## Building the examples

Install CMake 3.20+, a C++17 compiler, LLVM 21+ with its CMake configuration and a matching major version of Clang. Use LuaJIT 2.1 for the host and Python 3.10+ for the Lua packager.

Run these commands from the root of the unpacked SDK. If CMake cannot find LLVM, add `-DLLVM_DIR=path/to/lib/cmake/llvm` to the first command. On Windows, use a C++ developer shell, replace `python3` with `python` and append `.exe` to `d2cc` if needed.

```sh
cmake -S core/compiler -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --parallel 4
cmake --install build --config Release --prefix tools
tools/bin/d2cc examples/d2/guest.c -o build/guest.d2
luajit examples/d2/host.lua build/guest.d2
python3 core/lua/d2lua.py --cc tools/bin/d2cc examples/d2/guest.lua --bindings examples/d2/bindings.c -o build/script.d2
luajit examples/d2/host.lua build/script.d2
```

The host runs each image twice. A reading of 23 gives 77 and a reading of 91 gives 9. Pass `--stats` after the image name for instruction counts.

## Ports and libc

[`d2_vm.h`](https://github.com/PekaProject/D2/blob/main/core/sdk/d2_vm.h) declares the operations available to a guest.

- `d2_sys` sends one i32 to a constant port between 0 and 65535 and returns an i32.
- `d2_sys_buffer(port, address, bytes)` reserves a fixed range outside global data and the heap. Use a constant address of at least 4096 and a constant size. The call becomes one `sys` instruction with the address.
- `d2_move` and `d2_fill` operate on guest memory.

Ports 256 and 257 belong to this example. The output library writes one byte at a time to port 1. A negative reply signals an error.

The base library covers memory, strings, numbers, math, formatting, `stdout` and `stderr`. It has no access to host files or environment variables. Use `-nostdlib` to omit it. A host can provide its own devices and file operations.

## Lua

`d2lua.py` embeds the script source in a guest interpreter with the base, string, table and math libraries. An optional C module can register functions in `void d2_open(lua_State *L)`. Its bindings compile to D2IR. Scripts cannot import files, use host FFI or load external Lua bytecode.

Startup includes interpreter initialization and parsing. For frequent events, keep the instance running and wait on a port. You can move tight loops into C.

This SDK ships as source. Check which LLVM libraries your build includes before distributing a compiled toolchain.

[Embedding D2](https://github.com/PekaProject/D2/blob/main/core/README.md) · [Compiler options](https://github.com/PekaProject/D2/blob/main/docs/D2CC.md) · [Lua license](https://github.com/PekaProject/D2/blob/main/core/lua/COPYRIGHT)
