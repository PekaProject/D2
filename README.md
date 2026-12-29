<h1 align="center">D2</h1>

<p align="center">English · <a href="README.ru.md">Русский</a></p>

D2 is a virtual machine you can embed in a LuaJIT application. The guest runs until it returns, asks the host for something on a port, or uses up its instruction budget. You decide what to plug into each port.

Try the [four-instruction example](examples/d2/quickstart.lua) with LuaJIT 2.1 and FFI.

```sh
luajit examples/d2/quickstart.lua
```

The host sends `12` on port 7. The guest returns `144`.

## Running a C program

[guest.c](examples/d2/guest.c) reads a sensor and sets the power of a motor. [host.lua](examples/d2/host.lua) runs the same image twice with different readings. Each instance has its own memory.

```sh
task cc -- examples/d2/guest.c -o build/guest.d2
luajit examples/d2/host.lua build/guest.d2
```

Building the [compiler](docs/D2CC.md) takes Python 3.10+, [Task](https://taskfile.dev/), CMake 3.20+, a C++17 compiler, LLVM and Clang 21. There's also a [Lua version](examples/d2/guest.lua) of the same program.

[Embedding D2](core/README.md) · [SDK](core/compiler/README.md) · [D2IR](docs/D2IR.md) · [License](LICENSE)
