"""Архивы поставки с постоянным порядком и временем файлов."""

import hashlib
from pathlib import Path
import re
import shutil
import zipfile

from paths import ROOT

DIST = ROOT / "dist"


def archive_files(target, files):
    target.parent.mkdir(exist_ok=True, parents=True)
    names = set()
    for name, path in files.items():
        if (
            name.casefold() in names
            or Path(name).is_absolute()
            or "\\" in name
            or any(not part or part.startswith(".") for part in name.split("/"))
            or path.is_symlink()
            or not path.is_file()
        ):
            raise ValueError(f"Недопустимый файл в архиве {name}")
        names.add(name.casefold())
    with zipfile.ZipFile(target, "w") as archive:
        for name, path in files.items():
            entry = zipfile.ZipInfo(name, date_time=(2026, 12, 18, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            with path.open("rb") as src, archive.open(entry, "w") as dest:
                shutil.copyfileobj(src, dest)
    with zipfile.ZipFile(target) as archive:
        if archive.namelist() != list(files) or any(
            archive.read(name) != path.read_bytes() for name, path in files.items()
        ):
            raise SystemExit("Содержимое архива отличается от сборки")
    print(
        f"Архив {target}   файлов {len(files)}   SHA-256 {hashlib.sha256(target.read_bytes()).hexdigest()}"
    )
    return target


def select(*patterns):
    files = {}
    for pattern in patterns:
        paths = sorted(ROOT.glob(pattern))
        if not paths:
            raise FileNotFoundError(pattern)
        for path in paths:
            rel = path.relative_to(ROOT)
            if path.is_file() and not any(p.startswith(".") or p=="__pycache__" for p in rel.parts):
                files[rel.as_posix()] = path
    return files


def pack(title, version, files, readme):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}", version):
        raise ValueError(f"Неверная версия {title} {version}")
    contents = {"README.md": ROOT / readme, "LICENSE": ROOT / "LICENSE", **files}
    return archive_files(DIST / f"{title}-{version}.zip", dict(sorted(contents.items())))
