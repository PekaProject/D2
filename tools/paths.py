"""Пути в дереве исходников и в распакованном SDK"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
DEMO = ROOT / "tests/fixtures/boot.d2"
