"""Пути сборки относительно корня проекта, который подключил D2."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
