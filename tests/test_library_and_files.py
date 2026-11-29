"""Library, import, online library, project files, translations."""
import re
from pathlib import Path

import pytest
import yaml
from build123d import Box, Cylinder, Pos, export_step, export_stl

from enclosure_gen import library
from enclosure_gen.examples import EXAMPLES
from enclosure_gen.model import ModuleDef, MountType, Project
from enclosure_gen.settings import AppSettings, copy_tables, printers, table_path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "src" / "enclosure_gen"

REQUIRED = ["Raspberry Pi 3B", "Raspberry Pi 4B", "Raspberry Pi 5", "Raspberry Pi Zero 2 W", "Raspberry Pi Pico",
            "Arduino Uno R3", "Arduino Nano", "ESP32 DevKitC V4"]


def test_builtin_library_is_complete_and_consistent():
    mods = library.all_modules()
    for name in REQUIRED:
        m = mods[name]
        assert m.source, name
        for h in m.holes:
            assert 0 < h.x < m.length and 0 < h.y < m.width, name
        for pt in m.ports:
            edge = m.length if pt.side in ("-y", "+y") else m.width
            assert 0 < pt.a < edge, (name, pt.name)


def test_library_index_lists_every_module_file():
    lib = PKG / "data" / "library"
    index = yaml.safe_load((lib / "index.yaml").read_text(encoding="utf-8"))["modules"]
    assert sorted(index) == sorted(f.name for f in lib.glob("*.yaml") if f.name != "index.yaml")


def test_own_modules_are_saved_and_override():
    md = ModuleDef(name="Mein Sensor", length=30, width=20, height=8)
    f = library.save_user_module(md)
    assert f.exists()
    assert library.all_modules()["Mein Sensor"].length == 30
    assert library.delete_user_module("Mein Sensor")
    assert "Mein Sensor" not in library.all_modules()


def test_step_import_detects_board_and_holes(tmp_path):
    board = Box(60, 40, 1.6, align=None)
    for x, y in ((3.5, 3.5), (56.5, 3.5), (3.5, 36.5), (56.5, 36.5)):
        board -= Pos(x, y, -1) * Cylinder(1.35, 5, align=None)
    board += Pos(20, 10, 1.6) * Box(15, 10, 6, align=None)
    board = Pos(100, 50, 7) * board            # arbitrary position in the file
    f = tmp_path / "sensor.step"
    export_step(board, str(f))
    md = library.import_cad(f, "Sensor")
    assert (md.length, md.width, md.height) == pytest.approx((60, 40, 7.6), abs=0.05)
    found = [v for h in sorted((h.x, h.y) for h in md.holes) for v in h]
    assert found == pytest.approx([3.5, 3.5, 3.5, 36.5, 56.5, 3.5, 56.5, 36.5], abs=0.05)
    assert md.hole_diameter == pytest.approx(2.7, abs=0.05) and md.thread == "M2.5"
    assert library.model_path(md) is not None


def test_stl_import_reads_the_size(tmp_path):
    f = tmp_path / "block.stl"
    export_stl(Box(30, 20, 5), str(f))
    md = library.import_cad(f)
    assert (md.length, md.width, md.height) == pytest.approx((30, 20, 5), abs=0.05)


def test_online_library_downloads_only_valid_files(monkeypatch):
    files = {
        "https://example.test/lib/index.yaml": b"modules: [good.yaml, ../evil.yaml]",
        "https://example.test/lib/good.yaml": b"name: Online Board\nlength: 40\nwidth: 20\nheight: 5\n",
    }
    monkeypatch.setattr(library, "_fetch", lambda url: files[url])
    names = library.update_online_library("https://example.test/lib/")
    assert names == ["Online Board"]
    assert library.all_modules()["Online Board"].origin == "online"


def test_project_file_roundtrip(tmp_path):
    p = EXAMPLES["Beispiel ESP32 Sechseck"]()
    p.modules[0].mount = MountType.HEX_NUT
    f = tmp_path / "p.yaml"
    p.save(f)
    assert Project.load(f) == p
    assert "format_version" in f.read_text(encoding="utf-8")


def test_example_files_in_repository_load():
    files = list((ROOT / "Beispiele").glob("*.yaml"))
    assert len(files) >= len(EXAMPLES)
    for f in files:
        Project.load(f)


def test_tables_can_be_copied_and_override(tmp_path):
    d = copy_tables()
    assert (d / "fasteners.yaml").exists()
    assert table_path("fasteners.yaml") == d / "fasteners.yaml"
    assert AppSettings().build_volume() == tuple(float(v) for v in printers()["Bambu Lab A1"])


def test_translations_have_the_same_keys_and_cover_the_code():
    de = yaml.safe_load((PKG / "locales" / "de.yaml").read_text(encoding="utf-8"))
    en = yaml.safe_load((PKG / "locales" / "en.yaml").read_text(encoding="utf-8"))
    assert set(de) == set(en)
    used = set()
    for f in PKG.glob("*.py"):
        src = f.read_text(encoding="utf-8")
        used |= set(re.findall(r'\bt\("([a-z_+\-]+)"\s*[,)]', src))
        used |= set(re.findall(r'["\'](check_[a-z_]+|err_[a-z_]+)["\']', src)) - {"check_circle"}
    missing = sorted(k for k in used if k not in de)
    assert missing == []
