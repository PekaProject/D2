"""Сборка переносимых комплектов VM и SDK."""

from archives import ROOT, pack, select


def runtime():
    return select("core/VERSION", "core/d2.lua", "core/d2/*.lua", "core/vm/*.lua",
                  "examples/d2/quickstart.lua", "docs/D2IR.md")


def d2():
    version = (ROOT / "core/VERSION").read_text().strip()
    files = runtime()
    vm = pack("D2-Runtime", version, files, "core/README.md")
    files.update(select("core/compiler/CMakeLists.txt", "core/compiler/cmake/*.cmake",
                        "core/compiler/src/*.cpp", "core/compiler/src/*.hpp", "core/compiler/include/**/*.hpp",
                        "core/sdk/**/*.h", "core/sdk/**/*.inc", "core/sdk/standalone/libc.c",
                        "core/lua/**/*.c", "core/lua/**/*.h", "core/lua/COPYRIGHT", "core/lua/d2lua.py",
                        "examples/d2/*.c", "examples/d2/*.lua", "core/README.md"))
    return vm, pack("D2-SDK", version, files, "core/compiler/README.md")


if __name__ == "__main__":
    d2()
