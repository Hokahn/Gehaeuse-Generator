"""Simulated user in the browser interface (no real browser needed)."""
import asyncio
import sys
import zipfile

from nicegui import ui
from nicegui.testing import User

from enclosure_gen.settings import output_dir


def S():
    return sys.modules["enclosure_gen.app"].S


async def wait_for(cond, timeout=60.0):
    t = 0.0
    while not cond():
        await asyncio.sleep(0.2)
        t += 0.2
        assert t < timeout, "timeout"


async def test_page_shows_tabs_and_builds_preview(user: User):
    await user.open("/")
    for label in ("Gehäuse", "Module", "Ausschnitte", "Lüftung", "Montage", "Prüfung", "Einstellungen"):
        await user.should_see(label)
    await wait_for(lambda: S().result is not None and not S().busy)
    assert S().files
    await user.should_see("Aussenmass")


async def test_load_example_check_and_export(user: User):
    await user.open("/")
    user.find("Neu").click()
    user.find(marker="example:Beispiel Zero Hutschiene").click()
    await user.open("/")
    assert S().project.name == "Beispiel Zero Hutschiene"
    await wait_for(lambda: S().result is not None and not S().busy)
    user.find("Exportieren").click()
    await wait_for(lambda: (output_dir() / "beispiel_zero_hutschiene").exists() and
                   len(list((output_dir() / "beispiel_zero_hutschiene").glob("*.stl"))) == 3, 120)
    assert S().checks and not any(c.level == "error" for c in S().checks)


async def test_add_module_and_auto_place(user: User):
    await user.open("/")
    n = len(S().project.modules)
    sys.modules["enclosure_gen.app"].add_module("Raspberry Pi Pico")   # same as choosing it and pressing +
    assert len(S().project.modules) == n + 1
    await user.should_see("Raspberry Pi Pico")
    user.find("Automatisch platzieren").click()
    await wait_for(lambda: not S().busy and S().result is not None and
                   len(S().result.modules) == n + 1)


async def test_android_hands_folder_over_as_zip(user: User, monkeypatch, tmp_path):
    """On Android app files are private, so "open folder" must download them."""
    await user.open("/")
    app_module = sys.modules["enclosure_gen.app"]
    sent = []
    monkeypatch.setattr(app_module, "ANDROID", True)
    monkeypatch.setattr(app_module.ui.download, "file", sent.append)
    (tmp_path / "box").mkdir()
    (tmp_path / "box" / "a.stl").write_text("x")
    app_module.open_folder(tmp_path / "box")
    assert zipfile.ZipFile(sent[0]).namelist() == ["a.stl"]
