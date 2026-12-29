# D2

Виртуальная машина на LuaJIT. Хост сам выбирает устройства, обрабатывает запросы гостя через порты и ограничивает число инструкций. Одну загруженную программу можно запустить несколько раз с разными данными.

Для первого запуска достаточно LuaJIT 2.1 с FFI.

```sh
luajit examples/d2/quickstart.lua
```

В примере программа получает число 12 от хоста и возвращает квадрат. В [описании VM](core/README.md) показано, как передать свои данные.

## Программа на C

Понадобятся Python 3.10+, [Task](https://taskfile.dev/), CMake 3.20+, компилятор C++17, LLVM и Clang 21. Если CMake не видит LLVM, укажите каталог с LLVMConfig.cmake в LLVM_DIR.

```sh
task cc -- examples/d2/guest.c -o build/guest.d2
luajit examples/d2/host.lua build/guest.d2
```

Хост передаёт показания двух датчиков. В соседнем файле [guest.lua](examples/d2/guest.lua) тот же расчёт на Lua.

[Компилятор](docs/D2CC.md) · [SDK для C и Lua](core/compiler/README.md) · [D2IR](docs/D2IR.md) · [Плата M1](https://github.com/PekaProject/Computer)
