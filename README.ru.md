<h1 align="center">D2</h1>

<p align="center"><a href="README.md">English</a> · Русский</p>

D2 - виртуальная машина для встраивания в приложения на LuaJIT. Гостевая программа выполняется до возврата, обращения к порту или исчерпания лимита инструкций. Что подключить к каждому порту, решает автор приложения.

Для [примера из четырёх инструкций](examples/d2/quickstart.lua) достаточно LuaJIT 2.1 с FFI.

```sh
luajit examples/d2/quickstart.lua
```

Хост передаёт через порт 7 число `12`. Программа возвращает `144`.

## Программа на C

[guest.c](examples/d2/guest.c) считывает показание датчика и задаёт мощность двигателя. [host.lua](examples/d2/host.lua) запускает один образ дважды с разными показаниями. У каждого экземпляра своя память.

```sh
task cc -- examples/d2/guest.c -o build/guest.d2
luajit examples/d2/host.lua build/guest.d2
```

Для сборки [компилятора](docs/ru/D2CC.md) нужны Python 3.10+, [Task](https://taskfile.dev/), CMake 3.20+, компилятор C++17, LLVM и Clang 21. Рядом есть [та же программа на Lua](examples/d2/guest.lua).

[Как встроить D2](core/README.ru.md) · [SDK](core/compiler/README.ru.md) · [D2IR](docs/ru/D2IR.md) · [Лицензия](LICENSE)
