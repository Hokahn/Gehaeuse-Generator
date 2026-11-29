"""Folders, app settings (printer, language, theme) and the editable data tables."""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel

PACKAGE_DIR = Path(__file__).parent
DATA_DIR = PACKAGE_DIR / "data"
FROZEN = getattr(sys, "frozen", False)          # True inside the .exe


def _documents() -> Path:
    return Path(os.environ.get("USERPROFILE", Path.home())) / "Documents"


def work_dir() -> Path:
    """Where projects, exports and the user library live.

    From source: the repository folder. As .exe: Documents/Gehaeuse-Generator.
    ENCLOSURE_HOME overrides both (used by the tests).
    """
    if os.environ.get("ENCLOSURE_HOME"):
        return Path(os.environ["ENCLOSURE_HOME"])
    if FROZEN:
        return _documents() / "Gehaeuse-Generator"
    return PACKAGE_DIR.parents[1]


def config_dir() -> Path:
    base = Path(os.environ.get("APPDATA", Path.home() / ".config"))
    if os.environ.get("ENCLOSURE_HOME"):
        base = Path(os.environ["ENCLOSURE_HOME"])
    d = base / "GehaeuseGenerator"
    d.mkdir(parents=True, exist_ok=True)
    return d


def output_dir() -> Path:
    return work_dir() / "Ausgabe"


def projects_dir() -> Path:
    return work_dir() / "Projekte"


def user_library_dir() -> Path:
    return work_dir() / "Meine Module"


TABLES = ("fasteners.yaml", "materials.yaml", "printers.yaml", "cutout_templates.yaml")


def tables_dir() -> Path:
    """Editable copies of the data tables. A file there overrides the built-in one."""
    return config_dir() / "Tabellen"


def table_path(name: str) -> Path:
    user = tables_dir() / name
    return user if user.exists() else DATA_DIR / name


def copy_tables() -> Path:
    """Copy the built-in tables into the editable folder (existing files are kept)."""
    d = tables_dir()
    d.mkdir(parents=True, exist_ok=True)
    for name in TABLES:
        if not (d / name).exists():
            (d / name).write_bytes((DATA_DIR / name).read_bytes())
    return d


def reload_tables() -> None:
    for f in (materials, printers, cutout_templates):
        f.cache_clear()
    from .fasteners import table
    table.cache_clear()


def _load_yaml(name: str) -> dict:
    return yaml.safe_load(table_path(name).read_text(encoding="utf-8"))


@lru_cache
def materials() -> dict[str, dict]:
    return _load_yaml("materials.yaml")


@lru_cache
def printers() -> dict[str, list[float]]:
    return _load_yaml("printers.yaml")


@lru_cache
def cutout_templates() -> dict[str, dict]:
    return _load_yaml("cutout_templates.yaml")


class AppSettings(BaseModel):
    language: str = "de"
    theme: str = "light"
    printer: str = "Bambu Lab A1"
    custom_printer: list[float] = [256, 256, 256]
    library_url: str = "https://raw.githubusercontent.com/Hokahn/Gehaeuse-Generator/main/library"

    def build_volume(self) -> tuple[float, float, float]:
        v = printers().get(self.printer, self.custom_printer)
        return float(v[0]), float(v[1]), float(v[2])

    @classmethod
    def load(cls) -> "AppSettings":
        f = config_dir() / "settings.yaml"
        if f.exists():
            try:
                return cls.model_validate(yaml.safe_load(f.read_text(encoding="utf-8")) or {})
            except Exception:
                pass
        return cls()

    def save(self) -> None:
        (config_dir() / "settings.yaml").write_text(
            yaml.safe_dump(self.model_dump(), allow_unicode=True), encoding="utf-8")
