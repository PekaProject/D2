"""Проверка направления зависимостей без запуска сборки и игры."""

import ast
from graphlib import CycleError, TopologicalSorter
import re

from paths import ROOT


def imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module.split(".")[0]


def check_tools():
    files = {path.stem: path for path in (ROOT / "tools").glob("*.py")}
    graph = {name: set(imports(path)) & files.keys() for name, path in files.items()}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        raise SystemExit(
            "Цикл импортов в tools/ " + " -> ".join(error.args[1])
        ) from None


def check_lua(folder, prefixes):
    for path in (ROOT / folder).rglob("*.lua"):
        for line, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for name in re.findall(
                r"""\brequire\s*\(?\s*["']([^"']+)["']""", text.split("--", 1)[0]
            ):
                if name != "bit" and not name.startswith(prefixes):
                    raise SystemExit(
                        f"{path.relative_to(ROOT)}:{line}  Недопустимый импорт {name}"
                    )


if __name__ == "__main__":
    check_tools()
    check_lua("core/vm", ("vm.",))
    check_lua("computer/machine", ("vm.", "machine."))
    print("Проверены импорты инструментов, D2 VM и Peka Computer")
