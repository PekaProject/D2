# Embedding D2

English · [Русский](https://github.com/PekaProject/D2/blob/main/core/README.ru.md)

Run this from the repository root or the unpacked runtime with LuaJIT 2.1 and FFI.

```sh
luajit examples/d2/quickstart.lua
```

```text
D2 VM   12 * 12 = 144
```

The guest reads a number from port 7, squares it and returns. Change `cpu:resume(12)` in [quickstart.lua](https://github.com/PekaProject/D2/blob/main/examples/d2/quickstart.lua) to feed it another number. Remember to change the assertion as well.

## Running a .d2 file

Copy `core/d2.lua`, `core/d2/` and `core/vm/` into your application. Read the file in binary mode into `bytes`.

```lua
package.path = "core/?.lua;" .. package.path
local vm = require("d2").new()
local image = vm.prepare(bytes)
local cpu = image:spawn()
local state, used, value = cpu:run(4096)
```

`prepare` validates the program once. Call `image:spawn()` again to run a fresh copy. Each instance has its own memory, registers and stack.

| State | What the host does next |
| --- | --- |
| `budget` | Charge `used` units and schedule another slice |
| `wait` | Handle port `value` and argument `cpu.argument`. Pass a signed i32 to `cpu:resume(reply)` |
| `out` | Read `value` and continue |
| `halt` | Read the exit code from `value` |
| `fault` | Stop the instance. `value` tells you why |

The host defines the ports. Use `cpu:read(address, size)` and `cpu:write(address, data)` to exchange data. Check each request and its permissions before calling an external API. Budget host work separately.

## Inspecting a guest

At a yield, `require("vm.debugger").inspect(cpu)` returns the register stack, current instruction and status. The parent frames show the call site and the return address. Use `cpu:read(offset, size)` for a range or `cpu:snapshot()` for all guest RAM and registers. A grant of one advances one budget unit. A large `move` or `fill` may stop partway through.

Build with `--listing program.lst`. Parse the file with `debugger.listing(text)` and pass the result to `debugger.check(image, map, digest)` with the lowercase SHA-256 of the .d2 file. Pass the checked map to `debugger.inspect(cpu, map)` for names and source positions.

To profile a single CPU, create `local p = require("vm.profiler").new(false)`. Call `p:begin(cpu, budget)` to get the next grant, run it, then call `p:finish(cpu, elapsed_ms)`. Read `p:report(map)` at the end. Use `new(true)` to count work per function exactly. This shortens execution slices and changes timing.

## Memory and scheduling

`new()` uses LuaJIT FFI by default. To run without FFI, supply an adapter to `new(memory)`.

- `memory.allocate(size)` returns a zeroed object with `bytes[0..size-1]`.
- Its `:fill(start, length, byte)` and `:move(from, to, length)` methods use **one-based** indices. Moves can overlap.
- `memory.read(object, address, length)` and `memory.write(object, address, string)` use **zero-based** addresses.

`cpu:run` spends up to the exact budget. `cpu:slice` may stop before the next whole block. For large files, call the function returned by `vm.loader(bytes)` repeatedly until the image is ready. Pass `"ref"` as the second argument to `prepare` to run the reference interpreter.

[Image format](https://github.com/PekaProject/D2/blob/main/docs/D2IR.md) · [Instruction table](https://github.com/PekaProject/D2/blob/main/core/vm/isa.lua) · [C and Lua SDK](https://github.com/PekaProject/D2/blob/main/core/compiler/README.md)
