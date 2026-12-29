"""Build d2cc and compile guest programs."""

from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess
import sys

from paths import BUILD, ROOT

NATIVE_BUILD = BUILD / "compiler"
D2CC = NATIVE_BUILD / "bin" / ("d2cc.exe" if os.name == "nt" else "d2cc")
CLANG = os.environ.get("CLANG", "clang")
EXTENSIONS = [
    ROOT / part for part in os.getenv("D2_SDK_EXTENSIONS", "").split(os.pathsep) if part
]
BARE_SDK = NATIVE_BUILD / ("d2-sdk" if EXTENSIONS else "sdk")


def configure(source=ROOT / "core/compiler", output=NATIVE_BUILD, *, extended=True):
    cmake = ["cmake", "-S", source, "-B", output, "-DCMAKE_BUILD_TYPE=Release"]
    extra = ";".join(p.as_posix() for p in EXTENSIONS) if extended else ""
    cmake.append(f"-DD2_SDK_EXTENSIONS={extra}")
    if (
        os.name != "nt"
        and "CMAKE_GENERATOR" not in os.environ
        and shutil.which("ninja")
        and not (output / "CMakeCache.txt").exists()
    ):
        cmake.extend(["-G", "Ninja"])
    if clang := shutil.which(CLANG):
        cmake.append(f"-DD2_CLANG:FILEPATH={clang}")
    paths = [ROOT / ".local/llvm/lib/cmake/llvm"]
    brew = shutil.which("brew")
    if brew:
        opt = (
            Path(subprocess.check_output([brew, "--prefix"], text=True).strip()) / "opt"
        )
        paths.extend(opt / name / "lib/cmake/llvm" for name in ("llvm@21", "llvm"))
        if "CMAKE_PREFIX_PATH" not in os.environ and (opt / "zstd").is_dir():
            cmake.append(f"-DCMAKE_PREFIX_PATH={opt / 'zstd'}")
    llvm_dir = os.getenv("LLVM_DIR") or next(
        (p for p in paths if (p / "LLVMConfig.cmake").is_file()), None
    )
    if llvm_dir:
        cmake.append(f"-DLLVM_DIR={llvm_dir}")
    subprocess.run(cmake, check=True)


@lru_cache(maxsize=1)
def build_compiler(reconfigure=False):
    if (
        reconfigure
        or not (NATIVE_BUILD / "CMakeCache.txt").exists()
        or not D2CC.is_file()
    ):
        configure()
    build_native(NATIVE_BUILD)
    return D2CC


def build_native(output):
    subprocess.run(
        [
            "cmake",
            "--build",
            output,
            "--config",
            "Release",
            "--target",
            "d2cc",
            "--parallel",
            os.getenv("CMAKE_BUILD_PARALLEL_LEVEL") or "4",
        ],
        check=True,
    )


def install_sdk(output, dest):
    subprocess.run(
        ["cmake", "--install", output, "--config", "Release", "--prefix", dest],
        check=True,
    )
    return dest / "bin" / D2CC.name


def compiler(*args):
    return [build_compiler(), *args]


def main():
    BUILD.mkdir(exist_ok=True)
    command, *args = sys.argv[1:]
    if command == "setup":
        subprocess.run([build_compiler(reconfigure=True), "--version"], check=True)
    elif command in ("d2-cc", "d2-lua", "d2-sdk"):
        cc = build_compiler()
        if command == "d2-sdk":
            install_sdk(NATIVE_BUILD, BUILD / "d2-sdk")
        elif command == "d2-cc":
            subprocess.run([cc, "--sdk", BARE_SDK, *args], check=True)
        else:
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    ROOT / "core/lua/d2lua.py",
                    "--cc",
                    cc,
                    "--sdk",
                    BARE_SDK,
                    *args,
                ],
                check=True,
            )
    elif command == "cc":
        subprocess.run(compiler(*args), check=True)
    else:
        raise SystemExit("Неизвестный режим")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
    except FileNotFoundError as exc:
        sys.exit(f"Файл или инструмент не найден {exc.filename}")
