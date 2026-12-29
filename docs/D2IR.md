# The .d2 file format

English · [Русский](https://github.com/PekaProject/D2/blob/main/docs/ru/D2IR.md)

A D2IR image contains functions with typed registers. The order in [isa.lua](https://github.com/PekaProject/D2/blob/main/core/vm/isa.lua) assigns each opcode its number, starting at 1. Version 2 defines opcodes 1-53, version 3 adds 54-57 and version 4 adds 58-70.

## Header and data

Numbers are little-endian. File and memory offsets start at zero. Function, instruction and register indices start at one.

| Offset | Type | Field |
| --- | --- | --- |
| 0 | 4 bytes | ASCII `D2IR` |
| 4 | u8 | Version 2, 3 or 4 |
| 5 | u16 | Function count N |
| 7 | u16 | Entry function index |
| 9 | u32 | Minimum RAM in bytes |
| 13 | u32 | Length L of initial data |
| 17 | L bytes | Data copied to address 0 |
| 17 + L | N records | Consecutive functions |

The rest of RAM starts at zero. The entry must exist and the data must fit. The decoder rejects version 1, instructions newer than the declared format and any bytes after the last function. The encoder selects the earliest version that covers every instruction.

Each function stores its register count R (u8), parameter count P (u8), result type (`i` or `d`), instruction count M (u16), R type characters without a trailing NUL and M instructions. The first P registers take the arguments. Each call clears the remaining registers. Every function returns one value. The C compiler uses 0 for `void`.

A one-byte opcode precedes the fields in schema order. For example, `addi` is opcode 15 with schema `iik` and takes seven bytes in total.

| Field | Type | Meaning |
| --- | --- | --- |
| i, d, r | u8 | Register of type i32, f64 or either |
| k | i32 | Integer constant |
| n | f64 | Finite IEEE 754 value, including signed zero |
| p | u16 | Absolute instruction index in the current function |
| f | u16 | Function index in the image |

## Instructions

| Group | Operation |
| --- | --- |
| `iconst`, `dconst`, `mov` | Load a constant or copy a register of the same type |
| `add sub mul div rem` | Store the result of the last two operands in the first. Signed division truncates toward zero |
| `udiv urem mulh mulhu` | Unsigned quotient and remainder, high 32 bits of signed and unsigned products |
| `band bor bxor shl shr sar` | Bitwise operations, left shift, logical and arithmetic right shift. Shift counts wrap modulo 32 |
| `addi muli andi shli shri sari` | Use an integer literal as the third operand |
| `dadd dsub dmul ddiv sqrt` | LuaJIT f64 arithmetic, including NaN and infinity |
| `fround fbits fvalue` | v4. Round a `d` to binary32 in a `d`, pack it into an `i` or unpack 32 bits to a `d`. Round ties to even and preserve signed zero. `fbits` encodes NaN as `0x7fc00000` |
| `sin cos tan atan floor ceil` | v4. Input and output use `d`. Angles are in radians |
| `atan2 dst y x`, `pow dst x y` | v4. Two `d` arguments and a `d` result. The host LuaJIT supplies the math functions |
| `capture dst address` | v4. Check 528 bytes of RAM, store depth and `fid * 65536 + pc` as two f64 values, then save frame registers as f64. Return zero in `dst` |
| `unwind address value` | v4. Check depth, function and `capture` index. Restore the frame and resume after `capture` with `value` in its `dst`, replacing zero with one |
| `itod dtoi` | Convert between signed i32 and f64. Conversion to i32 truncates and checks the range |
| `load8 load8s load16 load16s load32` | Read from `r[b] + k` into the first register. The `s` suffix sign-extends |
| `store8 store16 store32` | Write the low bits of the first register to `r[b] + k` |
| `loadf64 storef64` | v3. Same address rule as `load32`. Check and transfer all eight IEEE 754 bytes. Store NaN as `0x7ff8000000000000` |
| `fill dst value count` | Three registers. Fill with the low byte of the value |
| `move dst src count` | Three registers. Copy bytes with `memmove` overlap semantics |
| `beq bne blt bge bltu bgeu` | Compare two registers and branch to the third operand on success. The `u` suffix compares unsigned i32 values |
| `jmp p` | Unconditional branch |
| `call dst f first` | Copy P consecutive registers starting at `first`, call `f` and store the result in `dst` |
| `calli dst id first proto` | Read the function number from `id`. Its arguments and result must match `proto` |
| `ret r` | Return a value to the caller or finish the program |
| `out r` | Yield an i32. The next run starts at the following instruction |
| `halt code` | v3. Stop at any call depth with the exit code in an `i` register |
| `trap k` | v3. Stop with `fault / trap`. Inspect the instruction for `k`. d2cc uses 0 for `unreachable`, 1 for `llvm.trap` and 2 for an indirect call with no matching signature |
| `sys dst port arg` | Send register `arg` to port 0-65535 and wait for a host reply |

Signed i32 arithmetic wraps modulo 2³², even when dividing the smallest i32 by -1. Signed remainder is `x - trunc(x/y)*y`. Addresses never wrap. Memory accesses may be unaligned and must fit in full. An empty range may start one byte past the end. Functions must end with `ret` or `jmp`, or with `halt` or `trap` from v3 onward.

## Stops and budgets

`cpu:run(n)` returns the state, cost and event value. `cpu:slice(n)` may yield before the next block. A runnable instance with a positive budget makes at least one unit of progress.

| State | Result |
| --- | --- |
| `budget` | Schedule the next slice |
| `out` | Read the i32 and call `run` again |
| `wait` | Port number. Read `cpu.argument` and call `cpu:resume(i32)` |
| `halt` | Entry result or `halt` code |
| `fault` | `memory`, `division`, `conversion`, `stack`, `signature`, `context` or `trap`. The top frame still points at the failing instruction |

An ordinary instruction costs one unit, even on failure. A move or fill costs `max(1, ceil(count / 64))`. The VM checks the full range before the first write. If interrupted, `cpu.progress` holds the number of bytes processed. Calling a waiting, faulted or halted instance costs zero. Wall-clock limits are soft. The host checks time between slices.

## Implementation limits

| Resource | Limit |
| --- | --- |
| Image | 4 MiB |
| RAM per instance | 1 byte to 64 MiB |
| Functions | 4,096 |
| Registers per function | 64 |
| Instructions | 4,096 per function, 262,144 total |
| VM stack frames | 128 by default, up to 1,024 |
| Budget per call | 67,108,864 |

## Encoding a program in Lua

```lua
package.path = "core/?.lua;" .. package.path
local vm = require("d2").new()
local bytes = vm.encode({{
    types="ii", params=0, result="i",
    code={
        {"iconst",1,40},
        {"addi",2,1,2},
        {"ret",2},
    }
}}, {ram=4096, entry=1})
local cpu = vm.prepare(bytes):spawn()
local state, cost, result = cpu:run(10)
assert(state=="halt" and cost==3 and result==42)
```

`vm.prepare(bytes,"ref")` selects the reference interpreter. `vm.loader(bytes)` returns a function that advances the loader one step. Each call returns `nil` and the current stage until it returns the image and `ready`. Keep the validated image immutable and out of reach of untrusted Lua code.
